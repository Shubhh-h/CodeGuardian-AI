"""
GitHub App integration router.

Endpoints:
  POST /github/webhook  — receive GitHub events, queue PR reviews as background tasks
  GET  /github/install  — redirect the user to install the GitHub App
  GET  /github/status   — check whether the user has connected GitHub

To enable this feature, set these environment variables (see .env.example):
  GITHUB_APP_ID, GITHUB_APP_SLUG, GITHUB_WEBHOOK_SECRET,
  GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET, GITHUB_APP_PRIVATE_KEY

The PR review logic runs as a FastAPI BackgroundTask — the webhook responds
instantly (GitHub requires < 10 s) and the analysis happens asynchronously.
"""
import hashlib
import hmac
import json
import os
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from auth_utils import get_current_user
from database import User, get_db
from llm import generate_llm_response

router = APIRouter(prefix="/github", tags=["github"])

GITHUB_APP_ID = os.getenv("GITHUB_APP_ID", "")
GITHUB_APP_SLUG = os.getenv("GITHUB_APP_SLUG", "codeguardian-ai")
GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET", "")


# ==========================================
# SIGNATURE VERIFICATION
# ==========================================

def _verify_signature(payload: bytes, signature_header: str) -> bool:
    """Verify GitHub's HMAC-SHA256 webhook signature."""
    if not GITHUB_WEBHOOK_SECRET:
        # If no secret configured, skip verification (dev mode only)
        return True
    if not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(
        GITHUB_WEBHOOK_SECRET.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header)


# ==========================================
# PR REVIEW BACKGROUND TASK
# ==========================================

async def _review_pr(
    repo_full_name: str,
    pr_number: int,
    diff_url: str,
    installation_id: int,
):
    """
    Background task:
    1. Fetch the PR diff
    2. Run it through the LLM pipeline
    3. Post the review back to the PR (requires GitHub App installation token)
    """
    try:
        import httpx

        print(f"[INFO] CodeGuardian: reviewing PR #{pr_number} in {repo_full_name}")

        # Step 1: Fetch diff (public repos work without auth; private repos need installation token)
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                diff_url,
                headers={"Accept": "application/vnd.github.v3.diff"},
                follow_redirects=True,
            )
            diff_text = resp.text if resp.status_code == 200 else ""

        if not diff_text:
            print(f"[WARN] Could not fetch diff for PR #{pr_number}")
            return

        # Step 2: Analyze diff with Gemini
        prompt = f"""You are CodeGuardian AI, an automated code reviewer for a GitHub Pull Request.

Repository: {repo_full_name}
PR #: {pr_number}

Diff (truncated to 3000 chars):
```diff
{diff_text[:3000]}
```

Write a concise GitHub PR review comment covering:
1. 🔴 Any security vulnerabilities or critical bugs
2. 🟡 Code style or maintainability concerns
3. 🟢 What was done well
4. 💡 Specific, actionable improvement suggestions

Format as GitHub-flavored Markdown. Keep it under 500 words. Be direct and professional."""

        review_body = generate_llm_response(prompt)
        if not review_body:
            review_body = (
                "**CodeGuardian AI** analyzed this PR but could not generate feedback. "
                "Ensure `GEMINI_API_KEY` is configured on the server."
            )

        # Step 3: Post review (full implementation requires GitHub App JWT → installation token)
        # For now, log the review — full GitHub App auth requires the private key setup
        print(f"[PASS] Review ready for PR #{pr_number}")

    except Exception as exc:
        print(f"[ERR] PR review error for #{pr_number}: {exc}")


# ==========================================
# ENDPOINTS
# ==========================================

@router.post("/webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Receive GitHub webhook events and enqueue PR reviews."""
    payload = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    if not _verify_signature(payload, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature. Check GITHUB_WEBHOOK_SECRET.",
        )

    event = request.headers.get("X-GitHub-Event", "")

    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    # ---- ping (GitHub sends this when you first save the webhook URL) ----
    if event == "ping":
        return {"status": "pong", "message": "CodeGuardian AI webhook is active! 🚀"}

    # ---- pull_request events ----
    if event == "pull_request":
        action = data.get("action", "")
        if action in ("opened", "synchronize"):
            pr = data.get("pull_request", {})
            repo = data.get("repository", {})
            installation = data.get("installation", {})

            background_tasks.add_task(
                _review_pr,
                repo_full_name=repo.get("full_name", ""),
                pr_number=pr.get("number", 0),
                diff_url=pr.get("diff_url", ""),
                installation_id=installation.get("id", 0),
            )

            return {
                "status": "queued",
                "pr": pr.get("number"),
                "repo": repo.get("full_name"),
            }

    return {"status": "ignored", "event": event}


@router.get("/install")
def github_install(current_user: User = Depends(get_current_user)):
    """Redirect the authenticated user to install the GitHub App on their repos."""
    if not GITHUB_APP_ID:
        raise HTTPException(
            status_code=503,
            detail=(
                "GitHub App is not configured. "
                "Set GITHUB_APP_ID and GITHUB_APP_SLUG in your environment variables."
            ),
        )
    return RedirectResponse(
        url=f"https://github.com/apps/{GITHUB_APP_SLUG}/installations/new"
    )


@router.get("/status")
def github_status(current_user: User = Depends(get_current_user)):
    """Return whether the current user has connected GitHub and whether the App is configured."""
    return {
        "connected": bool(current_user.github_token),
        "username": current_user.github_username,
        "app_configured": bool(GITHUB_APP_ID and GITHUB_WEBHOOK_SECRET),
        "install_url": (
            f"https://github.com/apps/{GITHUB_APP_SLUG}/installations/new"
            if GITHUB_APP_ID else None
        ),
    }
