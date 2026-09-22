"""
Database setup — SQLAlchemy with SQLite (default) or PostgreSQL.
Switch to PostgreSQL by setting DATABASE_URL env var.
"""
import datetime
import os

from pathlib import Path
from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime, ForeignKey, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

_DEFAULT_DB_PATH = Path(__file__).resolve().parent / "codeguardian.db"
_DEFAULT_DB_URL = f"sqlite:///{_DEFAULT_DB_PATH.as_posix()}"
DATABASE_URL = os.getenv("DATABASE_URL", _DEFAULT_DB_URL)

# SQLite needs check_same_thread=False; PostgreSQL does not
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ==========================================
# MODELS
# ==========================================

class User(Base):
    """Registered user — can sign up with email/password or Google OAuth."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=True)   # null for Google-only accounts
    google_id = Column(String(255), unique=True, nullable=True)
    github_token = Column(Text, nullable=True)              # encrypted GitHub OAuth token
    github_username = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    submissions = relationship("Submission", back_populates="user", cascade="all, delete-orphan")


class Submission(Base):
    """
    Persisted record of every code analysis for an authenticated user.
    Powers the Skill-Growth Dashboard.
    """
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    language = Column(String(50), nullable=False)
    code_snippet = Column(Text, nullable=False)             # capped at 1000 chars
    score = Column(Float, nullable=False)
    issues_count = Column(Integer, nullable=False, default=0)
    # JSON string: {"bug": 1, "style": 2, "security": 0, "other": 0}
    issues_json = Column(Text, nullable=True)
    mode = Column(String(50), default="beginner")           # beginner / interview / senior
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="submissions")


# ==========================================
# HELPERS
# ==========================================

def get_db():
    """FastAPI dependency — yields a DB session and closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables. Called once on app startup."""
    Base.metadata.create_all(bind=engine)


# Auto-initialize tables immediately
init_db()
