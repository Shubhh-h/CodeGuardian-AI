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


# Free, local explanations for each issue type -- no external API needed
ISSUE_EXPLANATIONS = {
    "unmatched_bracket": (
        "Your code has a bracket, parenthesis, or brace that isn't properly "
        "closed or matched. This causes a syntax error and stops the code from "
        "running at all. Check the reported line and make sure every opening "
        "bracket has exactly one matching closing bracket."
    ),
    "debug_print": (
        "There's a print() statement left in the code. These are handy while "
        "developing, but in production they clutter logs and can leak internal "
        "details. Remove them once you're done debugging, or swap them for a "
        "proper logging library."
    ),
    "console_log": (
        "There's a console.log() statement left in the code. It's useful for "
        "debugging in the browser console, but it shouldn't ship in production "
        "JavaScript since it can expose internal details and adds noise. Remove "
        "it before deploying."
    ),
    "dangerous_eval": (
        "eval() runs any string as live code, including strings that come from "
        "user input. If untrusted input ever reaches eval(), it lets an attacker "
        "run arbitrary code on your system. Use a safer alternative that only "
        "parses data instead of executing it: ast.literal_eval() or json.loads() "
        "in Python, JSON.parse() in JavaScript."
    ),
}


def apply_single_fix(code, language, issue_id):
    fixed_code = code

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
            fixed_code = re.sub(r"\beval\s*\(", "ast.literal_eval(", fixed_code)
        elif language == "javascript":
            fixed_code = re.sub(r"\beval\s*\(", "JSON.parse(", fixed_code)

    return fixed_code


def apply_all_fixes(code, language, issues):
    fixed_code = code
    for issue in issues:
        issue_id = issue.get("id") if isinstance(issue, dict) else None
        if issue_id and issue_id != "unmatched_bracket":
            fixed_code = apply_single_fix(fixed_code, language, issue_id)
    return fixed_code


def generate_explanation(request):
    issues = request.issues or []

    if not issues:
        base = (
            "Nice — no issues were found in this code. It looks clean based on "
            "the checks we run: bracket matching, leftover debug statements, "
            "and unsafe eval() usage."
        )
        if request.question:
            return f'You asked: "{request.question}"\n\n{base}'
        return base

    parts = []
    if request.question:
        parts.append(f'You asked: "{request.question}"')

    for issue in issues:
        message = issue.get("message", "Issue detected")
        explanation = ISSUE_EXPLANATIONS.get(
            issue.get("id"),
            issue.get("suggestion", "Review this and fix it before deploying.")
        )
        parts.append(f"**{message}**\n{explanation}")

    return "\n\n".join(parts)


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


@app.get("/logo.svg")
def serve_logo():
    if Path("frontend/logo.svg").exists():
        return FileResponse("frontend/logo.svg", media_type="image/svg+xml")
    elif Path("logo.svg").exists():
        return FileResponse("logo.svg", media_type="image/svg+xml")
    return {"message": "logo.svg not found"}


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

        if re.search(r"\beval\s*\(", code):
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

        if re.search(r"\beval\s*\(", code):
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
    reply_text = generate_explanation(request)
    final_code = apply_all_fixes(request.code, request.language, request.issues or [])

    return {
        "reply": reply_text,
        "final_code": final_code,
        "available": True,
    }


@app.post("/fix")
def fix_code(request: FixRequest):
    fixed_code = apply_single_fix(request.code, request.language.lower().strip(), request.issue_id)

    return {
        "fixed_code": fixed_code,
        "message": "Fix applied successfully."
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)