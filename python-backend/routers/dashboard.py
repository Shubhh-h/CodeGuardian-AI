"""
Skill-Growth Dashboard router.
GET /dashboard/stats  — aggregated analysis metrics for the logged-in user
GET /dashboard/history — paginated list of past submissions
"""
import json
from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth_utils import get_current_user
from database import Submission, User, get_db

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Return all the numbers needed by the dashboard charts:
    - score trend (last 30 submissions)
    - issue category totals (bug / style / security / other)
    - language breakdown
    - streak (consecutive calendar days with at least one submission)
    """
    submissions: List[Submission] = (
        db.query(Submission)
        .filter(Submission.user_id == current_user.id)
        .order_by(Submission.created_at.asc())
        .all()
    )

    if not submissions:
        return {
            "total_submissions": 0,
            "avg_score": 0,
            "latest_score": 0,
            "score_trend": [],
            "issue_categories": {"bug": 0, "style": 0, "security": 0, "other": 0},
            "language_breakdown": {},
            "streak": 0,
            "top_issue_type": None,
        }

    # --- Score trend (last 30) ---
    recent = submissions[-30:]
    score_trend = [
        {
            "date": s.created_at.strftime("%b %d"),
            "score": round(s.score, 1),
            "language": s.language,
        }
        for s in recent
    ]

    # --- Averages ---
    avg_score = round(sum(s.score for s in submissions) / len(submissions), 1)
    latest_score = round(submissions[-1].score, 1)

    # --- Issue categories (cumulative totals) ---
    totals = {"bug": 0, "style": 0, "security": 0, "other": 0}
    for s in submissions:
        if s.issues_json:
            try:
                cats = json.loads(s.issues_json)
                for k, v in cats.items():
                    totals[k] = totals.get(k, 0) + v
            except (json.JSONDecodeError, TypeError):
                pass

    # --- Language breakdown ---
    lang_counts: dict = {}
    for s in submissions:
        lang_counts[s.language] = lang_counts.get(s.language, 0) + 1

    # --- Top issue type ---
    top_issue = max(totals, key=totals.get) if any(totals.values()) else None

    # --- Day streak ---
    streak = 0
    check_date = datetime.utcnow().date()
    days_with_subs = {s.created_at.date() for s in submissions}
    while check_date in days_with_subs:
        streak += 1
        check_date -= timedelta(days=1)

    return {
        "total_submissions": len(submissions),
        "avg_score": avg_score,
        "latest_score": latest_score,
        "score_trend": score_trend,
        "issue_categories": totals,
        "language_breakdown": lang_counts,
        "streak": streak,
        "top_issue_type": top_issue,
    }


@router.get("/history")
def get_history(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return recent submission records in reverse chronological order."""
    subs = (
        db.query(Submission)
        .filter(Submission.user_id == current_user.id)
        .order_by(Submission.created_at.desc())
        .limit(min(limit, 100))  # max 100
        .all()
    )
    return [
        {
            "id": s.id,
            "language": s.language,
            "score": round(s.score, 1),
            "issues_count": s.issues_count,
            "mode": s.mode,
            "created_at": s.created_at.isoformat(),
        }
        for s in subs
    ]
