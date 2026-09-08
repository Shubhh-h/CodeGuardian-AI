import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CodeRequest(BaseModel):
    code: str
    language: str


class FixRequest(BaseModel):
    code: str
    language: str
    issue_id: str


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
    language = request.language.lower()


    # ==========================================
    # PYTHON ANALYSIS
    # ==========================================

    if language == "python":

        # Debug print
        if "print(" in code:
            issues.append({
                "id": "debug_print",
                "message": "Debug print statement found.",
                "severity": "Low",
                "suggestion": "Remove the print statement or use proper logging."
            })


        # Detect only a password assigned directly to a string literal.
        # This will NOT flag: password = os.getenv("PASSWORD")
        hardcoded_password_pattern = (
            r"^\s*(?:password|passwd|pwd)\s*=\s*['\"][^'\"]+['\"]\s*$"
        )

        if re.search(
            hardcoded_password_pattern,
            code,
            re.IGNORECASE | re.MULTILINE
        ):
            issues.append({
                "id": "hardcoded_password",
                "message": "Possible hardcoded password or sensitive information.",
                "severity": "High",
                "suggestion": "Store sensitive values in environment variables."
            })


        # Dangerous eval
        if "eval(" in code:
            issues.append({
                "id": "dangerous_eval",
                "message": "eval() can execute dangerous code.",
                "severity": "High",
                "suggestion": "Avoid eval() and use safer alternatives."
            })


        # Dangerous exec
        if "exec(" in code:
            issues.append({
                "id": "dangerous_exec",
                "message": "exec() can execute arbitrary code.",
                "severity": "High",
                "suggestion": "Avoid exec() unless absolutely necessary."
            })


        # Bare except
        if "except:" in code:
            issues.append({
                "id": "bare_except",
                "message": "Bare except block found.",
                "severity": "Medium",
                "suggestion": "Catch specific exceptions such as ValueError."
            })


    # ==========================================
    # JAVA ANALYSIS
    # ==========================================

    elif language == "java":

        if "System.out.println" in code:
            issues.append({
                "id": "java_debug_print",
                "message": "Debug System.out.println statement found.",
                "severity": "Low",
                "suggestion": "Remove debug output or use a logging framework."
            })


        # Detect only a password assigned directly to a string literal.
        java_password_pattern = (
            r"^\s*(?:String\s+)?(?:password|passwd|pwd)\s*=\s*\"[^\"]+\"\s*;?\s*$"
        )

        if re.search(
            java_password_pattern,
            code,
            re.IGNORECASE | re.MULTILINE
        ):
            issues.append({
                "id": "hardcoded_password",
                "message": "Possible hardcoded password detected.",
                "severity": "High",
                "suggestion": "Use environment variables or secure secret storage."
            })


        if "Runtime.getRuntime().exec" in code:
            issues.append({
                "id": "runtime_exec",
                "message": "System command execution detected.",
                "severity": "High",
                "suggestion": "Avoid executing system commands directly."
            })


        if "catch (Exception" in code:
            issues.append({
                "id": "broad_exception",
                "message": "Overly broad Exception catch block found.",
                "severity": "Medium",
                "suggestion": "Catch specific exception types."
            })


        if "e.printStackTrace()" in code:
            issues.append({
                "id": "print_stack_trace",
                "message": "printStackTrace() found.",
                "severity": "Medium",
                "suggestion": "Use a proper logging framework."
            })


    # ==========================================
    # JAVASCRIPT ANALYSIS
    # ==========================================

    elif language == "javascript":

        if "console.log(" in code:
            issues.append({
                "id": "console_log",
                "message": "Debug console.log statement found.",
                "severity": "Low",
                "suggestion": "Remove console.log statements before production."
            })


        if "eval(" in code:
            issues.append({
                "id": "dangerous_eval",
                "message": "eval() can execute dangerous code.",
                "severity": "High",
                "suggestion": "Avoid eval() and use safer alternatives."
            })


        if "innerHTML" in code:
            issues.append({
                "id": "inner_html",
                "message": "innerHTML usage detected.",
                "severity": "Medium",
                "suggestion": "Validate user input to prevent XSS attacks."
            })


        # Detect only a password assigned directly to a string literal.
        # This will NOT flag: const password = process.env.PASSWORD;
        javascript_password_pattern = (
            r"^\s*(?:const|let|var)?\s*(?:password|passwd|pwd)\s*=\s*['\"][^'\"]+['\"]\s*;?\s*$"
        )

        if re.search(
            javascript_password_pattern,
            code,
            re.IGNORECASE | re.MULTILINE
        ):
            issues.append({
                "id": "hardcoded_password",
                "message": "Possible hardcoded password or sensitive information.",
                "severity": "High",
                "suggestion": "Store secrets in environment variables."
            })


        if "document.write" in code:
            issues.append({
                "id": "document_write",
                "message": "document.write() detected.",
                "severity": "Medium",
                "suggestion": "Use modern DOM manipulation methods instead."
            })


    # ==========================================
    # SCORE CALCULATION
    # ==========================================

    score = 100

    for issue in issues:

        if issue["severity"] == "High":
            score -= 30

        elif issue["severity"] == "Medium":
            score -= 15

        elif issue["severity"] == "Low":
            score -= 5


    score = max(0, score)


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
    # REPLACE BARE EXCEPT
    # ==========================================

    elif issue_id == "bare_except":

        fixed_code = fixed_code.replace(
            "except:",
            "except Exception:"
        )


    # ==========================================
    # REMOVE EVAL
    # ==========================================

    elif issue_id == "dangerous_eval":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if "eval(" not in line
        ]

        fixed_code = "\n".join(lines)


    # ==========================================
    # REMOVE EXEC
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
    # FIX HARDCODED PASSWORD
    # ==========================================

    elif issue_id == "hardcoded_password":

        if language == "python":

            # Replace hardcoded password
            pattern = (
                r"^\s*((?:password|passwd|pwd)\s*=\s*)"
                r"['\"][^'\"]+['\"]\s*$"
            )

            fixed_code = re.sub(
                pattern,
                r'\1os.getenv("PASSWORD")',
                fixed_code,
                flags=re.IGNORECASE | re.MULTILINE
            )

            # Add import os if it doesn't exist
            if not re.search(
                r'^\s*(import os|from os import)',
                fixed_code,
                re.MULTILINE
            ):
                fixed_code = (
                    "import os\n\n"
                    + fixed_code
                )


        elif language == "javascript":

            pattern = (
                r'((?:const|let|var)?\s*'
                r'(?:password|passwd|pwd)\s*=\s*)'
                r'[\'"][^\'"]+[\'"]'
            )

            fixed_code = re.sub(
                pattern,
                r'const password = process.env.PASSWORD',
                fixed_code,
                flags=re.IGNORECASE
            )


        elif language == "java":

            pattern = (
                r'((?:String\s+)?'
                r'(?:password|passwd|pwd)\s*=\s*)'
                r'"[^"]+"'
            )

            fixed_code = re.sub(
                pattern,
                r'String password = System.getenv("PASSWORD")',
                fixed_code,
                flags=re.IGNORECASE
            )


    return {
        "fixed_code": fixed_code,
        "message": "Issue fix applied successfully."
    }