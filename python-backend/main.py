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
    # RESPONSE
    # ======================================

    return {
        "language": language,
        "code_quality_score": calculate_score(issues),
        "issues_found": len(issues),
        "issues": issues,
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