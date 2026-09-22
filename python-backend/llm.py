"""
Gemini API wrapper with transparent fallback.
If GEMINI_API_KEY is not set, all calls return None and the analysis router
falls back to the same hardcoded explanations as v1 — so the app always works.
"""
import os
from typing import Optional

_GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
_model = None  # lazy-initialized to avoid import-time side effects


def _get_model():
    global _model
    if _model is None and _GEMINI_API_KEY:
        try:
            import google.generativeai as genai
            genai.configure(api_key=_GEMINI_API_KEY)
            _model = genai.GenerativeModel("gemini-1.5-flash")
        except Exception as e:
            print(f"[WARN] Could not initialize Gemini model: {e}")
    return _model


def generate_llm_response(prompt: str) -> Optional[str]:
    """
    Call Gemini Flash with the given prompt.
    Returns the response text, or None if the API is unavailable.
    Callers should handle None by using fallback logic.
    """
    model = _get_model()
    if not model:
        return None
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"[WARN] Gemini API error: {e}")
        return None


# ==========================================
# FALLBACK EXPLANATIONS (no API key needed)
# — Kept from v1 so the app is always demo-able
# ==========================================

_FALLBACK: dict = {
    "unmatched_bracket": (
        "Your code has a bracket, parenthesis, or brace that isn't properly closed or matched. "
        "This causes a syntax error and stops the code from running. "
        "Check the reported line and ensure every opening bracket has a matching closing bracket."
    ),
    "debug_print": (
        "There's a print() statement left in the code. These are handy while developing, "
        "but in production they clutter logs and can leak internal details. "
        "Remove them or replace with a proper logging library (import logging)."
    ),
    "console_log": (
        "There's a console.log() statement left in the code. "
        "It shouldn't ship in production JavaScript as it can expose internal details. "
        "Remove it before deploying."
    ),
    "dangerous_eval": (
        "eval() runs any string as live code, including strings from user input. "
        "If untrusted input reaches eval(), it lets attackers run arbitrary code. "
        "Use ast.literal_eval() or json.loads() in Python, JSON.parse() in JavaScript."
    ),
    "weak_equality": (
        "Using == instead of === in JavaScript performs type coercion, causing subtle bugs. "
        "For example: '0' == false is true. Use === for strict, type-safe equality."
    ),
    "var_declaration": (
        "var has function-level scope, which can lead to unexpected variable sharing across blocks. "
        "Use let for mutable variables and const for constants to get predictable block scope."
    ),
    "xss_innerHTML": (
        "Assigning to innerHTML with user-controlled content enables XSS attacks. "
        "An attacker can inject <script> tags. Use textContent for plain text, "
        "or sanitize HTML with DOMPurify before assigning to innerHTML."
    ),
    "hardcoded_secret": (
        "Hardcoded passwords or API keys are visible to anyone who reads the source code, "
        "including in version control history. Use environment variables instead: os.getenv('MY_KEY')."
    ),
    "bare_except": (
        "A bare except: clause catches every exception including SystemExit and KeyboardInterrupt, "
        "which makes it impossible to Ctrl+C the program. Always catch specific exception types "
        "or at minimum use except Exception:."
    ),
    "mutable_default_arg": (
        "Python evaluates default arguments once at function definition time, not at each call. "
        "This means a mutable default like [] or {} is shared across all calls. "
        "Use None as the default and assign the mutable value inside the function body."
    ),
}


def generate_fallback_explanation(issues: list, question: Optional[str] = None) -> str:
    """Generate a formatted explanation without the LLM, using the hardcoded knowledge base."""
    if not issues:
        base = (
            "No issues were detected in your code. It looks clean based on our checks: "
            "bracket matching, debug statements, unsafe eval() usage, and code style patterns."
        )
        return f'You asked: "{question}"\n\n{base}' if question else base

    parts = []
    if question:
        parts.append(f'You asked: "{question}"')

    for issue in issues:
        message = issue.get("message", "Issue detected")
        explanation = _FALLBACK.get(
            issue.get("id"),
            issue.get("suggestion", "Review this before deploying to production."),
        )
        parts.append(f"**{message}**\n{explanation}")

    return "\n\n".join(parts)
