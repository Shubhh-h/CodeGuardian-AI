"""
Analysis router — the core of CodeGuardian AI.

POST /analyze  — run all checks + LLM, save result to DB if authenticated
POST /explain  — ask a follow-up question about a result
POST /fix      — apply an auto-fix to a specific issue
"""
import json
import os
import re
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth_utils import get_optional_user
from database import Submission, User, get_db
from linters import run_all_linters
from llm import generate_fallback_explanation, generate_llm_response
from prompts import (
    get_analysis_prompt,
    get_coding_agent_prompt,
    get_explain_prompt,
)

router = APIRouter(tags=["analysis"])


# ==========================================
# REQUEST MODELS
# ==========================================

class CodeRequest(BaseModel):
    code: str
    language: str
    mode: str = "beginner"   # beginner | interview | senior


class FixRequest(BaseModel):
    code: str
    language: str
    issue_id: str


class ExplainRequest(BaseModel):
    code: str
    language: str
    issues: list = []
    question: Optional[str] = None
    mode: str = "beginner"


class AgentChatRequest(BaseModel):
    message: str
    code_context: Optional[str] = ""
    language: Optional[str] = "python"
    history: Optional[list] = []



# ==========================================
# CORE ANALYSIS HELPERS (preserved from v1)
# ==========================================

def _add_issue(issues, issue_id, message, severity, suggestion, source="custom"):
    issues.append({
        "id": issue_id,
        "message": message,
        "severity": severity,
        "suggestion": suggestion,
        "source": source,
    })


def _calculate_score(issues: list) -> float:
    penalties = {"High": 30, "Medium": 15, "Low": 5}
    total = sum(penalties.get(i["severity"], 0) for i in issues)
    return max(0.0, 100.0 - total)


def _check_bracket_balance(code: str, language: str) -> Optional[dict]:
    """Return the first bracket mismatch found, or None if balanced."""
    pairs = {"(": ")", "{": "}", "[": "]"}
    closing_to_opening = {v: k for k, v in pairs.items()}
    stack = []
    in_string = False
    string_char = ""
    in_line_comment = False
    in_block_comment = False
    line_number = 1
    i = 0

    while i < len(code):
        ch = code[i]
        nxt = code[i + 1] if i + 1 < len(code) else ""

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
                return {"line": line_number, "message": f"Stray '{ch}' on line {line_number}"}
            stack.pop()
            i += 1
            continue

        i += 1

    if stack:
        unclosed, unclosed_line = stack[-1]
        return {
            "line": unclosed_line,
            "message": f"Bracket '{unclosed}' opened on line {unclosed_line} is never closed.",
        }
    return None


def _apply_single_fix(code: str, language: str, issue_id: str) -> str:
    """Apply a deterministic auto-fix for the given issue_id."""
    if issue_id == "debug_print":
        return "\n".join(l for l in code.splitlines() if "print(" not in l)

    if issue_id == "console_log":
        return "\n".join(l for l in code.splitlines() if "console.log(" not in l)

    if issue_id == "dangerous_eval":
        if language == "python":
            return re.sub(r"\beval\s*\(", "ast.literal_eval(", code)
        if language == "javascript":
            return re.sub(r"\beval\s*\(", "JSON.parse(", code)

    if issue_id == "weak_equality":
        # Replace == with === but avoid touching !== and ===
        return re.sub(r"(?<![=!<>])==(?!=)", "===", code)

    if issue_id == "var_declaration":
        return re.sub(r"\bvar\b", "let", code)

    return code


def _apply_all_fixes(code: str, language: str, issues: list) -> str:
    fixed = code
    for issue in issues:
        iid = issue.get("id") if isinstance(issue, dict) else None
        if iid and iid != "unmatched_bracket":
            fixed = _apply_single_fix(fixed, language, iid)
    return fixed


def _categorize_issues(issues: list) -> dict:
    """Map issues to dashboard categories."""
    cats = {"bug": 0, "style": 0, "security": 0, "other": 0}
    security_ids = {"dangerous_eval", "xss_innerHTML", "hardcoded_secret", "unvalidated_input",
                    "settimeout_string", "document_write"}
    style_ids = {"debug_print", "console_log", "weak_equality", "var_declaration",
                 "bare_except", "undefined_check", "var_declaration"}
    bug_ids = {"unmatched_bracket", "mutable_default_arg"}

    for issue in issues:
        iid = issue.get("id", "")
        src = issue.get("source", "")
        if iid in security_ids or src == "bandit":
            cats["security"] += 1
        elif iid in style_ids or src in ("pylint", "js_analyzer"):
            cats["style"] += 1
        elif iid in bug_ids:
            cats["bug"] += 1
        else:
            cats["other"] += 1
    return cats


# ==========================================
# ENDPOINTS
# ==========================================

@router.post("/analyze")
def analyze_code(
    request: CodeRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Full analysis pipeline:
    1. Custom rule checks (bracket balance, eval, console.log)
    2. Static linter analysis (pylint, bandit, enhanced JS checks)
    3. LLM explanation via Gemini (falls back gracefully if no API key)
    4. Persist result to DB if the user is authenticated
    """
    code = request.code
    language = request.language.lower().strip()
    mode = request.mode if request.mode in ("beginner", "interview", "senior") else "beginner"
    issues = []

    # --- Step 1: Custom rule checks (v1, preserved) ---
    bracket_err = _check_bracket_balance(code, language)
    if bracket_err:
        _add_issue(issues, "unmatched_bracket", bracket_err["message"], "High",
                   "Check all brackets match correctly.")

    if language == "python":
        if "print(" in code:
            _add_issue(issues, "debug_print", "Debug print() statement found", "Low",
                       "Remove print() calls before deploying to production")
        if re.search(r"\beval\s*\(", code):
            _add_issue(issues, "dangerous_eval", "Using eval() is dangerous", "High",
                       "Use ast.literal_eval() or json.loads() instead")

    if language == "javascript":
        if "console.log(" in code:
            _add_issue(issues, "console_log", "console.log() found in code", "Low",
                       "Remove console.log() statements before deploying")
        if re.search(r"\beval\s*\(", code):
            _add_issue(issues, "dangerous_eval", "Using eval() is dangerous", "High",
                       "Use JSON.parse() instead of eval()")

    # --- Step 2: Static analysis (v2 new) ---
    linter_issues = run_all_linters(code, language)
    all_issues = issues + linter_issues
    score = _calculate_score(all_issues)

    # --- Step 3: LLM explanation (v2 new) ---
    prompt = get_analysis_prompt(code, language, all_issues, mode)
    llm_explanation = generate_llm_response(prompt)
    # llm_explanation is None when no API key is set — frontend handles this gracefully

    # --- Step 4: Persist to DB ---
    if current_user:
        categories = _categorize_issues(all_issues)
        db.add(Submission(
            user_id=current_user.id,
            language=language,
            code_snippet=code[:1000],
            score=score,
            issues_count=len(all_issues),
            issues_json=json.dumps(categories),
            mode=mode,
        ))
        db.commit()

    return {
        "language": language,
        "code_quality_score": round(score),
        "issues_found": len(all_issues),
        "issues": issues,              # core rule-based issues (v1 compatible)
        "linter_issues": linter_issues,  # static analysis (v2)
        "mode": mode,
        "llm_explanation": llm_explanation,  # None if no API key (v2)
    }


@router.post("/explain")
def explain_code(
    request: ExplainRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Answer a follow-up question about a previous analysis result."""
    all_issues = request.issues or []
    mode = request.mode if request.mode in ("beginner", "interview", "senior") else "beginner"
    question = request.question or "Explain what these issues mean and how to fix them."

    prompt = get_explain_prompt(request.code, request.language, all_issues, question, mode)
    reply = generate_llm_response(prompt)

    if reply is None:
        reply = generate_fallback_explanation(all_issues, request.question)

    final_code = _apply_all_fixes(request.code, request.language, all_issues)

    return {
        "reply": reply,
        "final_code": final_code,
        "available": True,
    }


@router.post("/fix")
def fix_code(request: FixRequest):
    """Apply a single deterministic auto-fix and return the patched code."""
    fixed_code = _apply_single_fix(
        request.code,
        request.language.lower().strip(),
        request.issue_id,
    )
    return {
        "fixed_code": fixed_code,
        "message": "Fix applied successfully.",
    }


@router.post("/agent/chat")
def agent_chat(
    request: AgentChatRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Dedicated AI Coding Agent endpoint.
    Strictly restricted to programming, debugging, algorithms, architecture, and tests.
    """
    prompt = get_coding_agent_prompt(
        user_message=request.message,
        code_context=request.code_context or "",
        language=request.language or "python",
        conversation_history=request.history or [],
    )
    reply = generate_llm_response(prompt)
    if reply is None:
        reply = (
            "🤖 **CodeGuardian Copilot** is active!\n\n"
            "To activate live generative code assistance, add your free `GEMINI_API_KEY` to `python-backend/.env`.\n\n"
            "You can still use the **Code Scanner** tab for automated static vulnerability & syntax checks in the meantime!"
        )

    return {
        "reply": reply,
        "language": request.language,
        "llm_available": bool(os.getenv("GEMINI_API_KEY")),
    }

