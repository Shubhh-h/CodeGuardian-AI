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

        if "print(" in code:
            issues.append({
                "id": "debug_print",
                "message": "Debug print statement found.",
                "severity": "Low",
                "suggestion": "Remove the print statement or use proper logging."
            })

        if "password" in code.lower():
            issues.append({
                "id": "hardcoded_password",
                "message": "Possible hardcoded password or sensitive information.",
                "severity": "High",
                "suggestion": "Store sensitive values in environment variables."
            })

        if "eval(" in code:
            issues.append({
                "id": "dangerous_eval",
                "message": "eval() can execute dangerous code.",
                "severity": "High",
                "suggestion": "Avoid eval() and use safer alternatives."
            })

        if "exec(" in code:
            issues.append({
                "id": "dangerous_exec",
                "message": "exec() can execute arbitrary code.",
                "severity": "High",
                "suggestion": "Avoid exec() unless absolutely necessary."
            })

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

        if "password" in code.lower():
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

        if "password" in code.lower():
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


    # REMOVE PYTHON PRINT
    if issue_id == "debug_print":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if "print(" not in line
        ]

        fixed_code = "\n".join(lines)


    # REMOVE JAVASCRIPT CONSOLE LOG
    elif issue_id == "console_log":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if "console.log(" not in line
        ]

        fixed_code = "\n".join(lines)


    # REPLACE BARE EXCEPT
    elif issue_id == "bare_except":

        fixed_code = fixed_code.replace(
            "except:",
            "except Exception:"
        )


    # REMOVE EVAL
    elif issue_id == "dangerous_eval":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if "eval(" not in line
        ]

        fixed_code = "\n".join(lines)


    # REMOVE EXEC
    elif issue_id == "dangerous_exec":

        lines = fixed_code.split("\n")

        lines = [
            line
            for line in lines
            if "exec(" not in line
        ]

        fixed_code = "\n".join(lines)


    # HARDCODED PASSWORD
    elif issue_id == "hardcoded_password":

        lines = fixed_code.split("\n")

        updated_lines = []

        for line in lines:

            if "password" in line.lower() and "=" in line:

                if request.language.lower() == "python":

                    updated_lines.append(
                        'password = os.getenv("PASSWORD")'
                    )

                elif request.language.lower() == "javascript":

                    updated_lines.append(
                        'const password = process.env.PASSWORD;'
                    )

                elif request.language.lower() == "java":

                    updated_lines.append(
                        'String password = System.getenv("PASSWORD");'
                    )

            else:

                updated_lines.append(line)


        fixed_code = "\n".join(updated_lines)


    return {
        "fixed_code": fixed_code,
        "message": "Issue fix applied successfully."
    }