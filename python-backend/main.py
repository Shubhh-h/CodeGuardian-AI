from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


app = FastAPI()


# Allow frontend to communicate with backend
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


@app.get("/")
def home():
    return {
        "message": "CodeGuardian AI backend is running!"
    }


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
                "message": "Debug print statement found.",
                "severity": "Low",
                "suggestion": "Remove the print statement or use proper logging."
            })

        if "password" in code.lower():
            issues.append({
                "message": "Possible hardcoded password or sensitive information.",
                "severity": "High",
                "suggestion": "Store sensitive values in environment variables."
            })

        if "eval(" in code:
            issues.append({
                "message": "eval() can execute dangerous code.",
                "severity": "High",
                "suggestion": "Avoid eval() and use safer alternatives."
            })

        if "exec(" in code:
            issues.append({
                "message": "exec() can execute arbitrary code.",
                "severity": "High",
                "suggestion": "Avoid exec() unless absolutely necessary."
            })

        if "except:" in code:
            issues.append({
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
                "message": "Debug System.out.println statement found.",
                "severity": "Low",
                "suggestion": "Remove debug output or use a logging framework."
            })

        if "password" in code.lower():
            issues.append({
                "message": "Possible hardcoded password detected.",
                "severity": "High",
                "suggestion": "Use environment variables or secure secret storage."
            })

        if "Runtime.getRuntime().exec" in code:
            issues.append({
                "message": "System command execution detected.",
                "severity": "High",
                "suggestion": "Avoid executing system commands directly."
            })

        if "catch (Exception" in code:
            issues.append({
                "message": "Overly broad Exception catch block found.",
                "severity": "Medium",
                "suggestion": "Catch specific exception types."
            })

        if "e.printStackTrace()" in code:
            issues.append({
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
                "message": "Debug console.log statement found.",
                "severity": "Low",
                "suggestion": "Remove console.log statements before production."
            })

        if "eval(" in code:
            issues.append({
                "message": "eval() can execute dangerous code.",
                "severity": "High",
                "suggestion": "Avoid eval() and use safer alternatives."
            })

        if "innerHTML" in code:
            issues.append({
                "message": "innerHTML usage detected.",
                "severity": "Medium",
                "suggestion": "Validate user input to prevent XSS attacks."
            })

        if "password" in code.lower():
            issues.append({
                "message": "Possible hardcoded password or sensitive information.",
                "severity": "High",
                "suggestion": "Store secrets in environment variables."
            })

        if "document.write" in code:
            issues.append({
                "message": "document.write() detected.",
                "severity": "Medium",
                "suggestion": "Use modern DOM manipulation methods instead."
            })

        if "==" in code and "===" not in code:
            issues.append({
                "message": "Loose equality operator detected.",
                "severity": "Low",
                "suggestion": "Prefer === instead of == for safer comparisons."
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


    # ==========================================
    # RETURN RESULT
    # ==========================================

    return {
        "language": language,
        "code_quality_score": score,
        "issues_found": len(issues),
        "issues": issues
    }