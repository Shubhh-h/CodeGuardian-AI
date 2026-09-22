"""
CodeGuardian AI v2 — FastAPI application entry point.

What changed from v1:
  - Real database (SQLite, swappable to PostgreSQL)
  - Real JWT authentication
  - Static analysis via pylint/bandit
  - Gemini LLM integration (with graceful fallback)
  - Skill-growth dashboard
  - Multi-mode feedback (beginner / interview / senior)
  - GitHub PR auto-review webhook
  - Clean router structure (analysis / auth / dashboard / github)

Run locally:
  cd python-backend
  uvicorn main:app --reload --port 8000
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Load .env before any other imports that read env vars
load_dotenv()

from database import init_db  # noqa: E402
from routers import analysis, dashboard, github  # noqa: E402
from routers import auth as auth_router  # noqa: E402

# ==========================================
# PATHS
# ==========================================

# Works whether you run from python-backend/ or from the project root
_HERE = Path(__file__).parent
FRONTEND_DIR = (_HERE.parent / "frontend").resolve()
if not FRONTEND_DIR.exists():
    FRONTEND_DIR = (_HERE / "frontend").resolve()


# ==========================================
# APP
# ==========================================

app = FastAPI(
    title="CodeGuardian AI",
    description="AI-powered code review and mentorship platform",
    version="2.0.0",
)

# CORS — allow all origins in dev; tighten in production via environment variable
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# STARTUP
# ==========================================

@app.on_event("startup")
def startup():
    init_db()
    _log = lambda msg: print(msg)  # noqa: E731
    _log("[INFO] CodeGuardian AI v2.0 started")
    _log(f"   Database:  {os.getenv('DATABASE_URL', 'sqlite:///./codeguardian.db')}")
    _log(f"   Gemini:    {'[ENABLED]' if os.getenv('GEMINI_API_KEY') else '[NOT CONFIGURED - FALLBACK MODE]'}")
    _log(f"   Google:    {'[ENABLED]' if os.getenv('GOOGLE_CLIENT_ID') else '[NOT CONFIGURED]'}")
    _log(f"   GitHub:    {'[ENABLED]' if os.getenv('GITHUB_APP_ID') else '[NOT CONFIGURED]'}")
    _log(f"   Frontend:  {FRONTEND_DIR}")


# ==========================================
# ROUTERS
# ==========================================

app.include_router(auth_router.router)
app.include_router(analysis.router)
app.include_router(dashboard.router)
app.include_router(github.router)


# ==========================================
# STATIC FILES
# ==========================================

if FRONTEND_DIR.exists():
    try:
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
    except Exception as exc:
        print(f"[WARN] Could not mount static files: {exc}")


def _serve(filename: str, media_type: str = "text/html"):
    """Try to serve a file from the frontend directory."""
    candidates = [
        FRONTEND_DIR / filename,
        Path("frontend") / filename,
        Path(filename),
    ]
    for path in candidates:
        if path.exists():
            return FileResponse(str(path), media_type=media_type)
    return {"error": f"{filename} not found"}


# ==========================================
# FRONTEND ROUTES
# ==========================================

@app.get("/")
def serve_index():
    return _serve("index.html")


@app.get("/dashboard")
def serve_dashboard():
    return _serve("dashboard.html")


@app.get("/style.css")
def serve_css():
    return _serve("style.css", "text/css")


@app.get("/script.js")
def serve_js():
    return _serve("script.js", "application/javascript")


@app.get("/logo.svg")
def serve_logo():
    return _serve("logo.svg", "image/svg+xml")


# ==========================================
# UTILITY ROUTES
# ==========================================

@app.get("/health")
def health():
    """Quick health-check for uptime monitors."""
    return {
        "status": "ok",
        "version": "2.0.0",
        "llm_enabled": bool(os.getenv("GEMINI_API_KEY")),
        "github_enabled": bool(os.getenv("GITHUB_APP_ID")),
    }


@app.get("/config")
def get_config():
    """
    Return public configuration values the frontend needs.
    Never include secrets here — only public-facing IDs.
    """
    return {
        "google_client_id": os.getenv("GOOGLE_CLIENT_ID", ""),
        "github_app_configured": bool(os.getenv("GITHUB_APP_ID")),
        "llm_enabled": bool(os.getenv("GEMINI_API_KEY")),
    }


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)