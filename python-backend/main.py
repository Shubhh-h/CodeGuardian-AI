from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# Create FastAPI app
app = FastAPI(
    title="CodeGuardian AI API",
    description="AI-powered code review and security analysis API",
    version="1.0.0"
)


# Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request model
class CodeRequest(BaseModel):
    code: str
    language: str


# Test route
@app.get("/")
def home():
    return {
        "message": "CodeGuardian AI backend is running!"
    }


# Health check
@app.get("/health")
def health():
    return {
        "status": "healthy",
        "message": "CodeGuardian backend is running"
    }


# Analyze code
@app.post("/analyze")
def analyze_code(request: CodeRequest):

    issues = []

    code = request.code
    language = request.language.lower()

    # -------------------------
    # PYTHON ANALYSIS
    # -------------------------

    if language == "python":

        if "print(" in code:
            issues.append({
                "message": "Debug print statement found.",
                "severity": "Low",
                "suggestion": "Remove the print statement or replace it with proper logging."
            })

        if "password" in code.lower():
            issues.append({
                "message": "Possible hardcoded password or sensitive information.",
                "severity": "High",
                "suggestion": "Store passwords and sensitive values in environment variables instead of hardcoding them."
            })

        if "eval(" in code:
            issues.append({
                "message": "eval() can execute dangerous code.",
                "severity": "High",
                "suggestion": "Avoid eval(). Use safer alternatives such as parsing or validation."
            })

        if "except:" in code:
            issues.append({
                "message": "Bare except block found. Specify the exception type.",
                "severity": "Medium",
                "suggestion": "Catch specific exceptions, for example: except ValueError:"
            })

    # -------------------------
    # JAVA ANALYSIS
    # -------------------------

    elif language == "java":

        if "System.out.println" in code:
            issues.append({
                "message": "Debug System.out.println statement found.",
                "severity": "Low",
                "suggestion": "Remove debug output or use a proper logging framework."
            })

        if "password" in code.lower():
            issues.append({
                "message": "Possible hardcoded password or sensitive information.",
                "severity": "High",
                "suggestion": "Store passwords and sensitive values in environment variables instead of hardcoding them."
            })

        if "Runtime.getRuntime().exec" in code:
            issues.append({
                "message": "Runtime command execution can create security risks.",
                "severity": "High",
                "suggestion": "Avoid executing system commands directly. Validate input and use safer APIs."
            })

        if "catch (Exception" in code:
            issues.append({
                "message": "Overly broad Exception catch block found.",
                "severity": "Medium",
                "suggestion": "Catch specific exception types instead of Exception."
            })

        if "Thread.sleep(" in code:
            issues.append({
                "message": "Thread.sleep() found. Avoid blocking threads unnecessarily.",
                "severity": "Low",
                "suggestion": "Avoid unnecessary Thread.sleep() calls or use asynchronous scheduling."
            })

        if "e.printStackTrace()" in code:
            issues.append({
                "message": "printStackTrace() found. Use proper logging instead.",
                "severity": "Medium",
                "suggestion": "Use a proper logging framework instead of printStackTrace()."
            })

        if '== "' in code or '=="' in code:
            issues.append({
                "message": "String comparison using == found. Use .equals() instead.",
                "severity": "Medium",
                "suggestion": "Use .equals() to compare String values in Java."
            })

        if "public static" in code and "password" in code.lower():
            issues.append({
                "message": "Possible sensitive data stored in a static variable.",
                "severity": "High",
                "suggestion": "Do not store passwords in static variables. Use environment variables or secure secret management."
            })

    # -------------------------
    # SCORE CALCULATION
    # -------------------------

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