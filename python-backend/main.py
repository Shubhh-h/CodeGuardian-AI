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
# REQUEST MODELS
# ==========================================

class CodeRequest(BaseModel):
    code: str
    language: str


class FixRequest(BaseModel):
    code: str
    language: str
    issue_id: str


# ==========================================
# HOME ROUTE
# ==========================================

@app.get("/")
def home():
    return {
        "message": "CodeGuardian AI backend is running!"
    }


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def calculate_score(issues):

    score = 100

    for issue in issues:

        if issue["severity"] == "High":
            score -= 30

        elif issue["severity"] == "Medium":
            score -= 15

        elif issue["severity"] == "Low":
            score -= 5

    return max(0, score)


def add_issue(issues, issue_id, message, severity, suggestion):

    issues.append({
        "id": issue_id,
        "message": message,
        "severity": severity,
        "suggestion": suggestion
    })


# ==========================================
# ANALYZE CODE
# ==========================================

@app.post("/analyze")
def analyze_code(request: CodeRequest):

    issues = []

    code = request.code
    language = request.language.lower()


    # ==========================================
    # PYTHON ANALYSIS
    # ==========================================

    if language == "python":

        # ------------------------------------------
        # DEBUG PRINT
        # ------------------------------------------

        if "print(" in code:

            add_issue(
                issues,
                "debug_print",
                "Debug print statement found.",
                "Low",
                "Remove the print statement or use proper logging."
            )


        # ------------------------------------------
        # HARDCODED SECRETS
        # Detect:
        # password = "123"
        # api_key = "abc"
        # token = "xyz"
        #
        # Does NOT detect:
        # password = os.getenv("PASSWORD")
        # ------------------------------------------

        hardcoded_secret_pattern = (
            r'^\s*'
            r'(?:password|passwd|pwd|secret|api_key|apikey|token)'
            r'\s*=\s*'
            r'["\'][^"\']+["\']'
            r'\s*$'
        )


        if re.search(
            hardcoded_secret_pattern,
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


        # ------------------------------------------
        # DANGEROUS EVAL
        # ------------------------------------------

        if "eval(" in code:

            add_issue(
                issues,
                "dangerous_eval",
                "eval() can execute dangerous code.",
                "High",
                "Avoid eval() and use safer alternatives."
            )


        # ------------------------------------------
        # DANGEROUS EXEC
        # ------------------------------------------

        if "exec(" in code:

            add_issue(
                issues,
                "dangerous_exec",
                "exec() can execute arbitrary code.",
                "High",
                "Avoid exec() unless absolutely necessary."
            )


        # ------------------------------------------
        # BARE EXCEPT
        # ------------------------------------------

        if re.search(
            r'^\s*except\s*:',
            code,
            re.MULTILINE
        ):

            add_issue(
                issues,
                "bare_except",
                "Bare except block found.",
                "Medium",
                "Catch specific exceptions instead of using a bare except."
            )


        # ------------------------------------------
        # DANGEROUS SUBPROCESS
        # ------------------------------------------

        if (
            "subprocess" in code
            and re.search(
                r'shell\s*=\s*True',
                code
            )
        ):

            add_issue(
                issues,
                "dangerous_subprocess",
                "subprocess with shell=True can allow command injection.",
                "High",
                "Avoid shell=True and pass commands as a list."
            )


        # ------------------------------------------
        # DANGEROUS PICKLE
        # ------------------------------------------

        if re.search(
            r'pickle\.loads\s*\(',
            code
        ):

            add_issue(
                issues,
                "dangerous_pickle",
                "pickle.loads() can execute malicious code from untrusted data.",
                "High",
                "Avoid pickle for untrusted data. Use safer formats such as JSON."
            )


        # ------------------------------------------
        # POSSIBLE SQL INJECTION
        # ------------------------------------------

        sql_pattern = (
            r'(SELECT|INSERT|UPDATE|DELETE)'
        )


        sql_found = re.search(
            sql_pattern,
            code,
            re.IGNORECASE
        )


        dangerous_sql_construction = (
            "+" in code
            or ".format(" in code
            or 'f"' in code
            or "f'" in code
        )


        if sql_found and dangerous_sql_construction:

            add_issue(
                issues,
                "possible_sql_injection",
                "Possible SQL query constructed using string interpolation.",
                "High",
                "Use parameterized queries instead of string concatenation."
            )


        # ------------------------------------------
        # ASSERT USED
        # ------------------------------------------

        if re.search(
            r'^\s*assert\s+',
            code,
            re.MULTILINE
        ):

            add_issue(
                issues,
                "assert_in_production",
                "assert statement found.",
                "Low",
                "Do not rely on assert statements for important security checks."
            )


    # ==========================================
    # JAVA ANALYSIS
    # ==========================================

    elif language == "java":

        # DEBUG PRINT

        if "System.out.println" in code:

            add_issue(
                issues,
                "java_debug_print",
                "Debug System.out.println statement found.",
                "Low",
                "Remove debug output or use a logging framework."
            )


        # HARDCODED PASSWORD / SECRET

        java_secret_pattern = (
            r'^\s*'
            r'(?:String\s+)?'
            r'(?:password|passwd|pwd|secret|api_key|apikey|token)'
            r'\s*=\s*'
            r'"[^"]+"'
            r'\s*;?\s*$'
        )


        if re.search(
            java_secret_pattern,
            code,
            re.IGNORECASE | re.MULTILINE
        ):

            add_issue(
                issues,
                "hardcoded_password",
                "Possible hardcoded password or sensitive information.",
                "High",
                "Use environment variables or secure secret storage."
            )


        # SYSTEM COMMAND EXECUTION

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


        # PRINT STACK TRACE

        if "printStackTrace()" in code:

            add_issue(
                issues,
                "print_stack_trace",
                "printStackTrace() found.",
                "Medium",
                "Use a proper logging framework."
            )


    # ==========================================
    # JAVASCRIPT ANALYSIS
    # ==========================================

    elif language == "javascript":

        # CONSOLE LOG

        if "console.log(" in code:

            add_issue(
                issues,
                "console_log",
                "Debug console.log statement found.",
                "Low",
                "Remove console.log statements before production."
            )


        # DANGEROUS EVAL

        if "eval(" in code:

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
                "Validate and sanitize user input to prevent XSS attacks."
            )


        # HARDCODED SECRET

        javascript_secret_pattern = (
            r'^\s*'
            r'(?:const|let|var)?\s*'
            r'(?:password|passwd|pwd|secret|api_key|apikey|token)'
            r'\s*=\s*'
            r'["\'][^"\']+["\']'
            r'\s*;?\s*$'
        )


        if re.search(
            javascript_secret_pattern,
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


    # ==========================================
    # CALCULATE SCORE
    # ==========================================

    score = calculate_score(issues)


    # ==========================================
    # RETURN RESULT
    # ==========================================

    return {
        "language": language,
        "code_quality_score": score,
        "issues_found": len(issues),
        "issues": issues
    }


# ==========================================
# FIX CODE
# ==========================================

@app.post("/fix")
def fix_code(request: FixRequest):

    fixed_code = request.code
    issue_id = request.issue_id
    language = request.language.lower()


    # ==========================================
    # REMOVE PYTHON PRINT
    # ==========================================

    if issue_id == "debug_print":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if "print(" not in line
        ]

        fixed_code = "\n".join(lines)


    # ==========================================
    # REMOVE JAVASCRIPT CONSOLE LOG
    # ==========================================

    elif issue_id == "console_log":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if "console.log(" not in line
        ]

        fixed_code = "\n".join(lines)


    # ==========================================
    # FIX BARE EXCEPT
    # ==========================================

    elif issue_id == "bare_except":

        fixed_code = re.sub(
            r'^\s*except\s*:',
            "except Exception:",
            fixed_code,
            flags=re.MULTILINE
        )


    # ==========================================
    # FIX EVAL
    # ==========================================

    elif issue_id == "dangerous_eval":

        if language == "python":

            fixed_code = fixed_code.replace(
                "eval(",
                "ast.literal_eval("
            )

            if not re.search(
                r'^\s*import ast\s*$',
                fixed_code,
                re.MULTILINE
            ):

                fixed_code = (
                    "import ast\n\n"
                    + fixed_code
                )

        else:

            lines = fixed_code.split("\n")

            lines = [
                line
                for line in lines
                if "eval(" not in line
            ]

            fixed_code = "\n".join(lines)


    # ==========================================
    # FIX EXEC
    # ==========================================

    elif issue_id == "dangerous_exec":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if "exec(" not in line
        ]

        fixed_code = "\n".join(lines)


    # ==========================================
    # FIX HARDCODED PASSWORD / SECRET
    # ==========================================

    elif issue_id == "hardcoded_password":

        # ------------------------------------------
        # PYTHON
        # ------------------------------------------

        if language == "python":

            pattern = (
                r'^\s*'
                r'(?P<variable>'
                r'password|passwd|pwd|secret|api_key|apikey|token'
                r')'
                r'\s*=\s*'
                r'["\'][^"\']+["\']'
                r'\s*$'
            )


            def python_secret_replacement(match):

                variable = match.group("variable")

                environment_name = variable.upper()

                return (
                    f'{variable} = '
                    f'os.getenv("{environment_name}")'
                )


            fixed_code = re.sub(
                pattern,
                python_secret_replacement,
                fixed_code,
                flags=re.IGNORECASE | re.MULTILINE
            )


            # Add import os if needed

            if not re.search(
                r'^\s*(import os|from os import)',
                fixed_code,
                re.MULTILINE
            ):

                fixed_code = (
                    "import os\n\n"
                    + fixed_code
                )


        # ------------------------------------------
        # JAVASCRIPT
        # ------------------------------------------

        elif language == "javascript":

            pattern = (
                r'^\s*'
                r'(?:(?:const|let|var)\s+)?'
                r'(?P<variable>'
                r'password|passwd|pwd|secret|api_key|apikey|token'
                r')'
                r'\s*=\s*'
                r'["\'][^"\']+["\']'
                r'\s*;?'
                r'\s*$'
            )


            def javascript_secret_replacement(match):

                variable = match.group("variable")

                environment_name = variable.upper()

                return (
                    f'const {variable} = '
                    f'process.env.{environment_name};'
                )


            fixed_code = re.sub(
                pattern,
                javascript_secret_replacement,
                fixed_code,
                flags=re.IGNORECASE | re.MULTILINE
            )


        # ------------------------------------------
        # JAVA
        # ------------------------------------------

        elif language == "java":

            pattern = (
                r'^\s*'
                r'(?:String\s+)?'
                r'(?P<variable>'
                r'password|passwd|pwd|secret|api_key|apikey|token'
                r')'
                r'\s*=\s*'
                r'"[^"]+"'
                r'\s*;?'
                r'\s*$'
            )


            def java_secret_replacement(match):

                variable = match.group("variable")

                environment_name = variable.upper()

                return (
                    f'String {variable} = '
                    f'System.getenv("{environment_name}");'
                )


            fixed_code = re.sub(
                pattern,
                java_secret_replacement,
                fixed_code,
                flags=re.IGNORECASE | re.MULTILINE
            )


    # ==========================================
    # FIX DANGEROUS SUBPROCESS
    # ==========================================

    elif issue_id == "dangerous_subprocess":

        if language == "python":

            fixed_code = re.sub(
                r'shell\s*=\s*True',
                "shell=False",
                fixed_code
            )


    # ==========================================
    # FIX DANGEROUS PICKLE
    # ==========================================

    elif issue_id == "dangerous_pickle":

        if language == "python":

            fixed_code = fixed_code.replace(
                "pickle.loads(",
                "json.loads("
            )


            if not re.search(
                r'^\s*import json\s*$',
                fixed_code,
                re.MULTILINE
            ):

                fixed_code = (
                    "import json\n\n"
                    + fixed_code
                )


    # ==========================================
    # SQL INJECTION
    # ==========================================

    elif issue_id == "possible_sql_injection":

        # SQL queries often require application-specific
        # context, so automatic replacement could break code.

        return {
            "fixed_code": fixed_code,
            "message": (
                "Automatic SQL injection fixing requires "
                "application-specific context. Use parameterized queries."
            )
        }


    # ==========================================
    # ASSERT
    # ==========================================

    elif issue_id == "assert_in_production":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if not line.strip().startswith("assert ")
        ]

        fixed_code = "\n".join(lines)


    # ==========================================
    # RETURN FIXED CODE
    # ==========================================

    return {
        "fixed_code": fixed_code,
        "message": "Issue fix applied successfully."
    }