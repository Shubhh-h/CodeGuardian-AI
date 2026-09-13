import os
import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel


# App Setup
app = FastAPI()

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
try:
    if Path("frontend").exists():
        app.mount("/static", StaticFiles(directory="frontend"), name="static")
    elif Path("index.html").exists():
        app.mount("/static", StaticFiles(directory="."), name="static")
except Exception as e:
    print(f"Warning: Could not mount static files: {e}")

# Anthropic API Setup
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
EXPLAIN_MODEL = "claude-sonnet-5"

try:
    from anthropic import Anthropic
    anthropic_client = Anthropic(api_key=ANTHROPIC_API_KEY) if ANTHROPIC_API_KEY else None
except ImportError:
    anthropic_client = None


# Request Models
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
    question: str = None


# Helper Functions
def add_issue(issues, issue_id, message, severity, suggestion):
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


def check_bracket_balance(code, language):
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
                    "message": f"Stray '{ch}' on line {line_number}",
                }
            stack.pop()
            i += 1
            continue

        i += 1

    if stack:
        unclosed_char, unclosed_line = stack[-1]
        return {
            "line": unclosed_line,
            "message": f"Bracket '{unclosed_char}' opened on line {unclosed_line} is never closed.",
        }

    return None


# Routes
@app.get("/")
def serve_index():
    if Path("frontend/index.html").exists():
        return FileResponse("frontend/index.html")
    elif Path("index.html").exists():
        return FileResponse("index.html")
    return {"message": "CodeGuardian AI backend is running!"}


@app.get("/style.css")
def serve_css():
    if Path("frontend/style.css").exists():
        return FileResponse("frontend/style.css", media_type="text/css")
    elif Path("style.css").exists():
        return FileResponse("style.css", media_type="text/css")
    return {"message": "style.css not found"}


@app.get("/script.js")
def serve_js():
    if Path("frontend/script.js").exists():
        return FileResponse("frontend/script.js", media_type="application/javascript")
    elif Path("script.js").exists():
        return FileResponse("script.js", media_type="application/javascript")
    return {"message": "script.js not found"}


@app.post("/analyze")
def analyze_code(request: CodeRequest):
    issues = []
    code = request.code
    language = request.language.lower().strip()

    # Check brackets
    bracket_error = check_bracket_balance(code, language)
    if bracket_error:
        add_issue(
            issues,
            "unmatched_bracket",
            bracket_error["message"],
            "High",
            "Check all brackets match correctly."
        )

    # Python specific checks
    if language == "python":
        if "print(" in code:
            add_issue(
                issues,
                "debug_print",
                "Debug print statement found in code",
                "Low",
                "Remove print() statements before deploying to production"
            )

        if "eval(" in code:
            add_issue(
                issues,
                "dangerous_eval",
                "Using eval() is dangerous",
                "High",
                "Use ast.literal_eval() or json.loads() instead"
            )

    # JavaScript checks
    if language == "javascript":
        if "console.log(" in code:
            add_issue(
                issues,
                "console_log",
                "console.log found in code",
                "Low",
                "Remove console.log() statements"
            )

        if "eval(" in code:
            add_issue(
                issues,
                "dangerous_eval",
                "Using eval() is dangerous",
                "High",
                "Use JSON.parse() instead"
            )

    return {
        "language": language,
        "code_quality_score": calculate_score(issues),
        "issues_found": len(issues),
        "issues": issues,
    }


@app.post("/explain")
def explain_code(request: ExplainRequest):
    if not anthropic_client:
        return {
            "reply": "AI explainer not available - set ANTHROPIC_API_KEY",
            "available": False,
        }

    try:
        issues_summary = "\n".join(
            f"- {issue.get('message', '')}"
            for issue in request.issues
        ) if request.issues else "No issues found"

        prompt = (
            f"Explain this {request.language} code issue:\n\n"
            f"Code:\n{request.code}\n\n"
            f"Issues:\n{issues_summary}\n\n"
            f"Question: {request.question or 'What is wrong?'}"
        )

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

        return {
            "reply": reply_text,
            "available": True,
        }

    except Exception as error:
        return {
            "reply": f"Error: {str(error)}",
            "available": True,
        }


@app.post("/fix")
def fix_code(request: FixRequest):
    fixed_code = request.code
    issue_id = request.issue_id
    language = request.language.lower().strip()

    if issue_id == "debug_print":
        fixed_code = "\n".join(
            line for line in fixed_code.splitlines()
            if "print(" not in line
        )

    elif issue_id == "console_log":
        fixed_code = "\n".join(
            line for line in fixed_code.splitlines()
            if "console.log(" not in line
        )

    elif issue_id == "dangerous_eval":
        if language == "python":
            fixed_code = re.sub(r"eval\s*\(", "ast.literal_eval(", fixed_code)
        elif language == "javascript":
            fixed_code = re.sub(r"eval\s*\(", "JSON.parse(", fixed_code)

    return {
        "fixed_code": fixed_code,
        "message": "Fix applied successfully."
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
