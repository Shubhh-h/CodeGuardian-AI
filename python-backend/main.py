import os
import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# ==========================================
# APP SETUP
# ==========================================

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# AI EXPLAINER SETUP
# ==========================================
# This calls Anthropic's real Claude API to explain results and answer
# follow-up questions in plain language. It needs an ANTHROPIC_API_KEY
# environment variable set on your server (e.g. in Render's dashboard
# under Environment). If it's missing, the /explain endpoint replies
# with a friendly message instead of crashing.

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
EXPLAIN_MODEL = "claude-sonnet-5"

try:
    from anthropic import Anthropic
    anthropic_client = Anthropic(api_key=ANTHROPIC_API_KEY) if ANTHROPIC_API_KEY else None
except ImportError:
    anthropic_client = None


# ==========================================
# REQUEST MODELS
# ==========================================

class CodeRequest(BaseModel):
    code: str
    language: str


class FixRequest(BaseModel):
    code: str
    language: str
    issue_id: str


class ExplainRequest(BaseModel):
    code: str
    language: str
    issues: list = []
    question: str | None = None


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def add_issue(
    issues,
    issue_id,
    message,
    severity,
    suggestion
):
    issues.append({
        "id": issue_id,
        "message": message,
        "severity": severity,
        "suggestion": suggestion,
    })


def calculate_score(issues):

    penalties = {
        "High": 30,
        "Medium": 15,
        "Low": 5,
    }

    total_penalty = sum(
        penalties.get(issue["severity"], 0)
        for issue in issues
    )

    return max(0, 100 - total_penalty)


def ensure_python_import(code, module_name):

    pattern = (
        rf"^\s*"
        rf"(import\s+{re.escape(module_name)}\b"
        rf"|from\s+{re.escape(module_name)}\s+import\b)"
    )

    if re.search(pattern, code, re.MULTILINE):
        return code

    return f"import {module_name}\n\n{code}"


def check_bracket_balance(code, language):
    """
    Walks through the code character by character, skipping over strings
    and comments, and makes sure every ( { [ has a matching ) } ].
    Returns None if everything matches, or a dict describing the first
    problem found.
    """

    pairs = {"(": ")", "{": "}", "[": "]"}
    closing_to_opening = {v: k for k, v in pairs.items()}

    stack = []

    in_string = False
    string_char = ""
    in_line_comment = False
    in_block_comment = False

    line_number = 1
    i = 0
    length = len(code)

    while i < length:

        ch = code[i]
        nxt = code[i + 1] if i + 1 < length else ""

        if ch == "\n":
            line_number += 1
            in_line_comment = False

        if in_line_comment:
            i += 1
            continue

        if in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                i += 2
                continue
            i += 1
            continue

        if in_string:
            if ch == "\\":
                i += 2
                continue
            if ch == string_char:
                in_string = False
            i += 1
            continue

        if ch == "#" and language == "python":
            in_line_comment = True
            i += 1
            continue

        if ch == "/" and nxt == "/" and language in ("java", "javascript", "c", "cpp"):
            in_line_comment = True
            i += 2
            continue

        if ch == "/" and nxt == "*" and language in ("java", "javascript", "c", "cpp"):
            in_block_comment = True
            i += 2
            continue

        if ch in ("'", '"'):
            in_string = True
            string_char = ch
            i += 1
            continue

        if ch in pairs:
            stack.append((ch, line_number))
            i += 1
            continue

        if ch in closing_to_opening:
            if not stack or stack[-1][0] != closing_to_opening[ch]:
                return {
                    "line": line_number,
                    "message": (
                        f"There's a stray '{ch}' on line {line_number} "
                        "that doesn't match any open bracket before it."
                    ),
                }
            stack.pop()
            i += 1
            continue

        i += 1

    if stack:
        unclosed_char, unclosed_line = stack[-1]
        return {
            "line": unclosed_line,
            "message": (
                f"A '{unclosed_char}' opened on line {unclosed_line} "
                "is never closed."
            ),
        }

    return None


def find_bare_print_arguments(code, print_pattern):
    """
    Looks for calls like print(hi) or console.log(hi) where "hi" is a
    single bare word - not a string, not a number, not True/False/None -
    and that word is never assigned a value anywhere in the code. That
    usually means the person forgot to put quotes around it.
    """

    findings = []

    keywords = {"True", "False", "None", "null", "undefined", "this"}

    for match in re.finditer(print_pattern, code):

        name = match.group(1)

        if name in keywords:
            continue

        assigned_pattern = re.compile(
            rf"\b{re.escape(name)}\b\s*(\[[^\]]*\])?\s*="
        )

        if assigned_pattern.search(code):
            # it's used somewhere as a real variable, leave it alone
            continue

        line_number = code.count("\n", 0, match.start()) + 1

        findings.append((name, line_number))

    return findings


def find_missing_semicolons(code):
    """
    A rough (not perfect) check for Java/JavaScript-style lines that look
    like a finished statement but don't end in a semicolon, brace, colon,
    or comment. This is a heuristic, not a real compiler, so it can
    occasionally flag a fine line or miss a real one.
    """

    flagged = []

    for idx, raw_line in enumerate(code.splitlines(), start=1):

        line = raw_line.strip()

        if not line:
            continue

        if line.startswith(("//", "/*", "*", "@")):
            continue

        if line.endswith((";", "{", "}", ":", "*/", ",")):
            continue

        # lines that are just a control-flow header (if/for/while/else/try)
        # are allowed to end without a semicolon
        if re.match(r"^(if|for|while|switch|else|try|finally|do)\b", line):
            continue

        # class/method signatures often wrap onto the next line
        if re.match(
            r"^(public|private|protected|static|class|interface|package|import)\b",
            line,
        ):
            continue

        flagged.append(idx)

    return flagged


# ==========================================
# HOME
# ==========================================

@app.get("/")
def home():

    return {
        "message": "CodeGuardian AI backend is running!"
    }


# ==========================================
# ANALYZE CODE
# ==========================================

@app.post("/analyze")
def analyze_code(request: CodeRequest):

    issues = []

    code = request.code
    language = request.language.lower().strip()


    # ======================================
    # PYTHON
    # ======================================

    if language == "python":

        # REAL SYNTAX CHECK (uses Python's own parser, not a guess)

        try:
            compile(code, "<user_code>", "exec")
        except SyntaxError as syntax_error:

            add_issue(
                issues,
                "syntax_error",
                (
                    f"Python can't even read this code - line "
                    f"{syntax_error.lineno}: {syntax_error.msg}."
                ),
                "High",
                "Fix this first. Common causes: a missing colon (:) "
                "after if/for/while/def, or a bracket/quote that "
                "was never closed."
            )

        # POSSIBLE MISSING QUOTES

        bare_print_pattern = r"print\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"

        for index, (name, line_number) in enumerate(
            find_bare_print_arguments(code, bare_print_pattern)
        ):

            add_issue(
                issues,
                f"missing_quotes_{index}",
                (
                    f"Line {line_number}: print({name}) - '{name}' is "
                    "never given a value anywhere, so this will crash "
                    "when it runs. Did you forget quotes?"
                ),
                "Medium",
                f'If you meant to print the word itself, write: print("{name}")',
            )

        # DEBUG PRINT

                # Detect incorrect capitalization of Python print()
        if re.search(r"\bPrint\s*\(", code):
            add_issue(
                issues,
                "invalid_print",
                "Print() is not defined in Python.",
                "Medium",
                "Python is case-sensitive. Replace Print() with print()."
            )


        # HARDCODED PASSWORD

        password_pattern = (
            r"^\s*"
            r"(password|passwd|pwd)"
            r"\s*="
            r"\s*['\"][^'\"]+['\"]"
            r"\s*$"
        )

        if re.search(
            password_pattern,
            code,
            re.IGNORECASE | re.MULTILINE
        ):

            add_issue(
                issues,
                "hardcoded_password",
                "Possible hardcoded password or sensitive information.",
                "High",
                "Store sensitive values in environment variables."
            )


        # DANGEROUS EVAL

        if re.search(
            r"(?<![\w.])eval\s*\(",
            code
        ):

            add_issue(
                issues,
                "dangerous_eval",
                "eval() can execute dangerous code.",
                "High",
                "Use ast.literal_eval() when possible."
            )


        # DANGEROUS EXEC

        if re.search(
            r"(?<![\w.])exec\s*\(",
            code
        ):

            add_issue(
                issues,
                "dangerous_exec",
                "exec() can execute arbitrary code.",
                "High",
                "Avoid exec() unless absolutely necessary."
            )


        # BARE EXCEPT

        if re.search(
            r"^\s*except\s*:\s*$",
            code,
            re.MULTILINE
        ):

            add_issue(
                issues,
                "bare_except",
                "Bare except block found.",
                "Medium",
                "Catch a specific exception instead."
            )


    # ======================================
    # JAVA
    # ======================================

    elif language == "java":

        # BRACKET BALANCE CHECK

        bracket_problem = check_bracket_balance(code, "java")

        if bracket_problem:

            add_issue(
                issues,
                "unbalanced_brackets",
                bracket_problem["message"],
                "High",
                "Count your { } ( ) [ ] pairs - one of them is missing "
                "its partner."
            )

        # MISSING SEMICOLONS (heuristic - not a real compiler)

        missing_semicolon_lines = find_missing_semicolons(code)

        if missing_semicolon_lines:

            lines_text = ", ".join(str(n) for n in missing_semicolon_lines[:5])

            add_issue(
                issues,
                "missing_semicolon",
                (
                    f"Line(s) {lines_text} look like they're missing a "
                    "semicolon (;) at the end."
                ),
                "Medium",
                "Java statements normally need to end with a semicolon. "
                "(This is a best-guess check, not a real compiler, so "
                "double-check it yourself too.)",
            )

        # POSSIBLE MISSING QUOTES

        bare_println_pattern = (
            r"System\.out\.println\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"
        )

        for index, (name, line_number) in enumerate(
            find_bare_print_arguments(code, bare_println_pattern)
        ):

            add_issue(
                issues,
                f"missing_quotes_{index}",
                (
                    f"Line {line_number}: System.out.println({name}) - "
                    f"'{name}' is never declared anywhere. Did you forget "
                    "quotes?"
                ),
                "Medium",
                f'If you meant to print the word itself, write: '
                f'System.out.println("{name}")',
            )

        # DEBUG PRINT

        if "System.out.println" in code:

            add_issue(
                issues,
                "java_debug_print",
                "Debug System.out.println statement found.",
                "Low",
                "Remove debug output or use a logging framework."
            )


        # PASSWORD

        password_pattern = (
            r"^\s*"
            r"(String\s+)?"
            r"(password|passwd|pwd)"
            r"\s*="
            r"\s*\"[^\"]+\""
            r"\s*;?\s*$"
        )

        if re.search(
            password_pattern,
            code,
            re.IGNORECASE | re.MULTILINE
        ):

            add_issue(
                issues,
                "hardcoded_password",
                "Possible hardcoded password detected.",
                "High",
                "Use environment variables or secure secret storage."
            )


        # SYSTEM COMMAND

        if "Runtime.getRuntime().exec" in code:

            add_issue(
                issues,
                "runtime_exec",
                "System command execution detected.",
                "High",
                "Avoid executing system commands directly."
            )


        # BROAD EXCEPTION

        if "catch (Exception" in code:

            add_issue(
                issues,
                "broad_exception",
                "Overly broad Exception catch block found.",
                "Medium",
                "Catch specific exception types."
            )


        # STACK TRACE

        if "e.printStackTrace()" in code:

            add_issue(
                issues,
                "print_stack_trace",
                "printStackTrace() found.",
                "Medium",
                "Use a proper logging framework."
            )


    # ======================================
    # JAVASCRIPT
    # ======================================

    elif language == "javascript":

        # BRACKET BALANCE CHECK

        bracket_problem = check_bracket_balance(code, "javascript")

        if bracket_problem:

            add_issue(
                issues,
                "unbalanced_brackets",
                bracket_problem["message"],
                "High",
                "Count your { } ( ) [ ] pairs - one of them is missing "
                "its partner."
            )

        # POSSIBLE MISSING QUOTES
        # (Note: no semicolon check here on purpose - JavaScript allows
        # leaving semicolons off, so a heuristic check would misfire a lot.)

        bare_log_pattern = r"console\.log\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"

        for index, (name, line_number) in enumerate(
            find_bare_print_arguments(code, bare_log_pattern)
        ):

            add_issue(
                issues,
                f"missing_quotes_{index}",
                (
                    f"Line {line_number}: console.log({name}) - '{name}' "
                    "is never given a value anywhere. Did you forget quotes?"
                ),
                "Medium",
                f'If you meant to print the word itself, write: '
                f'console.log("{name}")',
            )

        # CONSOLE LOG

        if "console.log(" in code:

            add_issue(
                issues,
                "console_log",
                "Debug console.log statement found.",
                "Low",
                "Remove console.log statements before production."
            )


        # EVAL

        if re.search(
            r"(?<![\w.])eval\s*\(",
            code
        ):

            add_issue(
                issues,
                "dangerous_eval",
                "eval() can execute dangerous code.",
                "High",
                "Avoid eval() and use safer alternatives."
            )


        # INNER HTML

        if "innerHTML" in code:

            add_issue(
                issues,
                "inner_html",
                "innerHTML usage detected.",
                "Medium",
                "Validate user input to prevent XSS attacks."
            )


        # PASSWORD

        password_pattern = (
            r"^\s*"
            r"(const|let|var)?"
            r"\s*"
            r"(password|passwd|pwd)"
            r"\s*="
            r"\s*['\"][^'\"]+['\"]"
            r"\s*;?\s*$"
        )

        if re.search(
            password_pattern,
            code,
            re.IGNORECASE | re.MULTILINE
        ):

            add_issue(
                issues,
                "hardcoded_password",
                "Possible hardcoded password or sensitive information.",
                "High",
                "Store secrets in environment variables."
            )


        # DOCUMENT WRITE

        if "document.write" in code:

            add_issue(
                issues,
                "document_write",
                "document.write() detected.",
                "Medium",
                "Use modern DOM manipulation methods instead."
            )


    # ======================================
    # C / C++
    # ======================================

    elif language in ("c", "cpp", "c++"):

        # BRACKET BALANCE CHECK

        bracket_problem = check_bracket_balance(code, "c")

        if bracket_problem:

            add_issue(
                issues,
                "unbalanced_brackets",
                bracket_problem["message"],
                "High",
                "Count your { } ( ) [ ] pairs - one of them is missing "
                "its partner."
            )

        # MISSING SEMICOLONS (heuristic - not a real compiler)

        missing_semicolon_lines = find_missing_semicolons(code)

        if missing_semicolon_lines:

            lines_text = ", ".join(str(n) for n in missing_semicolon_lines[:5])

            add_issue(
                issues,
                "missing_semicolon",
                (
                    f"Line(s) {lines_text} look like they're missing a "
                    "semicolon (;) at the end."
                ),
                "Medium",
                "C and C++ statements normally need to end with a "
                "semicolon. (This is a best-guess check, not a real "
                "compiler, so double-check it yourself too.)",
            )

        # POSSIBLE MISSING QUOTES

        bare_printf_pattern = r"printf\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"

        for index, (name, line_number) in enumerate(
            find_bare_print_arguments(code, bare_printf_pattern)
        ):

            add_issue(
                issues,
                f"missing_quotes_{index}",
                (
                    f"Line {line_number}: printf({name}) - '{name}' is "
                    "never declared anywhere. Did you forget quotes?"
                ),
                "Medium",
                f'If you meant to print the word itself, write: printf("{name}")',
            )

        # DANGEROUS / UNSAFE FUNCTIONS

        dangerous_functions = {
            "gets(": (
                "dangerous_gets",
                "gets() has no way to limit how much input it reads, so "
                "it can overflow the buffer it's writing into.",
                "High",
                "Use fgets() instead - it lets you set a maximum length.",
            ),
            "strcpy(": (
                "dangerous_strcpy",
                "strcpy() can overflow the destination if the source "
                "string is longer than expected.",
                "High",
                "Use strncpy() or snprintf() and always check the size.",
            ),
            "strcat(": (
                "dangerous_strcat",
                "strcat() can overflow the destination the same way "
                "strcpy() can.",
                "High",
                "Use strncat() and check buffer sizes.",
            ),
            "sprintf(": (
                "dangerous_sprintf",
                "sprintf() doesn't limit how much it writes, which can "
                "overflow the buffer.",
                "Medium",
                "Use snprintf() instead - it takes a size limit.",
            ),
            "system(": (
                "dangerous_system",
                "system() runs a command through the shell, which is "
                "risky if any part of the command comes from user input.",
                "High",
                "Avoid system() calls, especially with untrusted input.",
            ),
        }

        for snippet, (issue_id, message, severity, suggestion) in dangerous_functions.items():

            if snippet in code:

                add_issue(
                    issues,
                    issue_id,
                    message,
                    severity,
                    suggestion
                )

        # HARDCODED PASSWORD

        password_pattern = (
            r"(password|passwd|pwd)"
            r"\s*(\[\s*\]\s*)?"
            r"=\s*\"[^\"]+\""
        )

        if re.search(
            password_pattern,
            code,
            re.IGNORECASE
        ):

            add_issue(
                issues,
                "hardcoded_password",
                "Possible hardcoded password or sensitive information.",
                "High",
                "Store secrets outside the source code (e.g. environment "
                "variables or a config file that isn't committed to git)."
            )


    # ======================================
    # RESPONSE
    # ======================================

    return {
        "language": language,
        "code_quality_score": calculate_score(issues),
        "issues_found": len(issues),
        "issues": issues,
    }


# ==========================================
# EXPLAIN / ASK A QUESTION (real AI, via Claude)
# ==========================================

@app.post("/explain")
def explain_code(request: ExplainRequest):

    if not anthropic_client:

        return {
            "reply": (
                "The AI explainer isn't set up on this server yet - "
                "add an ANTHROPIC_API_KEY environment variable and "
                "install the 'anthropic' package to turn this on."
            ),
            "available": False,
        }

    if request.issues:

        issues_summary = "\n".join(
            f"- {issue.get('message', '')} (severity: {issue.get('severity', 'unknown')})"
            for issue in request.issues
        )

    else:

        issues_summary = "No issues were detected by the automated checks."

    if request.question:

        prompt = (
            f"A student is looking at this {request.language} code:\n\n"
            f"{request.code}\n\n"
            f"An automated checker found:\n{issues_summary}\n\n"
            f"The student asks: {request.question}\n\n"
            "Answer clearly and simply, like explaining to someone new "
            "to programming. Keep it under 150 words unless the "
            "question genuinely needs more."
        )

    else:

        prompt = (
            f"A student is looking at this {request.language} code:\n\n"
            f"{request.code}\n\n"
            f"An automated checker found:\n{issues_summary}\n\n"
            "In plain, simple language, explain what these issues mean "
            "and why they matter. Keep it under 150 words."
        )

    try:

        response = anthropic_client.messages.create(
            model=EXPLAIN_MODEL,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )

        reply_text = "".join(
            block.text
            for block in response.content
            if block.type == "text"
        )

    except Exception as error:

        return {
            "reply": f"Sorry, the AI explainer ran into a problem: {error}",
            "available": True,
        }

    return {
        "reply": reply_text,
        "available": True,
    }


# ==========================================
# FIX CODE
# ==========================================

@app.post("/fix")
def fix_code(request: FixRequest):

    fixed_code = request.code

    issue_id = request.issue_id

    language = request.language.lower().strip()


    # ======================================
    # REMOVE PYTHON PRINT
    # ======================================

    if issue_id == "debug_print":

        fixed_code = "\n".join(
            line
            for line in fixed_code.splitlines()
            if "print(" not in line
        )


    # ======================================
    # REMOVE JAVASCRIPT CONSOLE LOG
    # ======================================

    elif issue_id == "console_log":

        fixed_code = "\n".join(
            line
            for line in fixed_code.splitlines()
            if "console.log(" not in line
        )


    # ======================================
    # FIX BARE EXCEPT
    # ======================================

    elif issue_id == "bare_except":

        fixed_code = re.sub(
            r"^(\s*)except\s*:\s*$",
            r"\1except Exception:",
            fixed_code,
            flags=re.MULTILINE
        )


    # ======================================
    # FIX PYTHON EVAL
    # ======================================

    elif (
        issue_id == "dangerous_eval"
        and language == "python"
    ):

        fixed_code = re.sub(
            r"(?<![\w.])eval\s*\(",
            "ast.literal_eval(",
            fixed_code
        )

        fixed_code = ensure_python_import(
            fixed_code,
            "ast"
        )


    # ======================================
    # FIX JAVASCRIPT EVAL
    # ======================================

    elif (
        issue_id == "dangerous_eval"
        and language == "javascript"
    ):

        fixed_code = re.sub(
            r"(?<![\w.])eval\s*\(",
            "JSON.parse(",
            fixed_code
        )


    # ======================================
    # REMOVE EXEC
    # ======================================

    elif issue_id == "dangerous_exec":

        fixed_code = "\n".join(
            line
            for line in fixed_code.splitlines()
            if not re.search(
                r"(?<![\w.])exec\s*\(",
                line
            )
        )


    # ======================================
    # FIX PASSWORD
    # ======================================

    elif issue_id == "hardcoded_password":


        # PYTHON

        if language == "python":

            pattern = (
                r"^(\s*"
                r"(?:password|passwd|pwd)"
                r"\s*=\s*)"
                r"['\"][^'\"]+['\"]"
                r"\s*$"
            )

            fixed_code = re.sub(
                pattern,
                r'\1os.getenv("PASSWORD")',
                fixed_code,
                flags=re.IGNORECASE | re.MULTILINE
            )

            fixed_code = ensure_python_import(
                fixed_code,
                "os"
            )


        # JAVASCRIPT

        elif language == "javascript":

            pattern = (
                r"^(\s*"
                r"(?:const|let|var)?"
                r"\s*"
                r"(?:password|passwd|pwd)"
                r"\s*=\s*)"
                r"['\"][^'\"]+['\"]"
                r"\s*;?\s*$"
            )

            fixed_code = re.sub(
                pattern,
                r"\1process.env.PASSWORD;",
                fixed_code,
                flags=re.IGNORECASE | re.MULTILINE
            )


        # JAVA

        elif language == "java":

            pattern = (
                r"^(\s*"
                r"(?:String\s+)?"
                r"(?:password|passwd|pwd)"
                r"\s*=\s*)"
                r"\"[^\"]+\""
                r"\s*;?\s*$"
            )

            fixed_code = re.sub(
                pattern,
                r'\1System.getenv("PASSWORD");',
                fixed_code,
                flags=re.IGNORECASE | re.MULTILINE
            )


    # ======================================
    # RESPONSE
    # ======================================

    return {
        "fixed_code": fixed_code,
        "message": "Issue fix applied successfully."
    }