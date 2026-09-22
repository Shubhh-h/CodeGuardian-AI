# CodeGuardian AI (v2.0)

> **AI-Powered Code Review & Mentorship Platform**  
> Hybrid Static Analysis + Generative LLM Mentorship + Skill Growth Analytics + GitHub PR Auto-Review.

---

## 🌟 Overview & Key Features

CodeGuardian AI v2 transforms traditional code analysis into a comprehensive developer mentorship platform:

1. **Deterministic Static Analysis + Generative AI Feedback**
   - Combines rule-based syntax validation with **Pylint** and **Bandit** (Python security analysis) and specialized JavaScript pattern checking.
   - Summarizes and explains complex technical findings through **Google Gemini 1.5 Flash**.

2. **Multi-Mode Mentorship**
   - 🎓 **Beginner**: Friendly, jargon-free explanations using intuitive real-world analogies.
   - 💼 **Interview Prep**: Rigorous technical critique framing problems as FAANG interview questions with model answers.
   - ⚡ **Senior Dev**: Terse, production-oriented code reviews highlighting security risks (CWE/OWASP) and algorithmic complexity.

3. **Secure Authentication & Persistent History**
   - Multi-user authentication layer using **JWT session tokens** and **bcrypt** password hashing.
   - Built-in support for **Google Sign-In** via Google Identity Services (GIS).
   - Instant **Guest Session** mode for zero-friction evaluations.

4. **Skill-Growth Analytics Dashboard**
   - Dynamic interactive charts (powered by Chart.js) tracking quality score trends over time.
   - Breakdown of issue distributions (Bugs, Style, Security) and language proficiency.
   - Daily activity streak counter to encourage consistent code health improvement.

5. **GitHub App Pull Request Integration**
   - Webhook endpoint (`POST /github/webhook`) listening for `pull_request` events with HMAC-SHA256 signature verification.
   - Asynchronous background PR review pipeline analyzing diffs and generating actionable code comments.

---

## 🏗️ Architecture & Tech Stack

```
CodeGuardian-AI/
├── frontend/
│   ├── index.html          # Interactive code analysis & chat interface
│   ├── dashboard.html      # Skill analytics dashboard (Chart.js)
│   ├── script.js           # Client-side state, auth flow & API interactions
│   ├── style.css           # Modern dark-mode UI & Matrix-rain animations
│   └── logo.svg            # Platform logo
├── python-backend/
│   ├── main.py             # FastAPI entrypoint & router orchestration
│   ├── database.py         # SQLAlchemy models (User, Submission)
│   ├── auth_utils.py       # JWT creation, decoding & bcrypt verification
│   ├── llm.py              # Gemini 1.5 Flash client with fallback engine
│   ├── prompts.py          # Mode-specific LLM system prompts
│   ├── linters.py          # Pylint, Bandit, and enhanced AST/regex scanners
│   ├── routers/
│   │   ├── auth.py         # /auth (login, register, Google OAuth, /me)
│   │   ├── analysis.py     # /analyze, /explain, /fix
│   │   ├── dashboard.py    # /dashboard/stats, /dashboard/history
│   │   └── github.py       # /github/webhook, /github/install, /github/status
│   ├── requirements.txt    # Python backend dependencies
│   └── .env.example        # Environment variable configuration template
└── README.md
```

---

## 🚀 Quickstart & Local Setup

### 1. Prerequisites
- Python 3.10+
- (Optional) Google Gemini API Key: [Get a Free Gemini API Key](https://aistudio.google.com/app/apikey)

### 2. Backend Setup

```bash
# Navigate to the backend directory
cd python-backend

# Create and activate a virtual environment
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create your environment file from the template
cp .env.example .env
```

Edit `.env` to configure your keys:
```env
SECRET_KEY=generate-a-secure-random-key
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Run the Application

```bash
uvicorn main:app --reload --port 8000
```

Open your browser at **`http://localhost:8000`** to access CodeGuardian AI!

---

## ⚙️ Environment Variables Reference

| Variable | Required | Description |
|---|:---:|---|
| `SECRET_KEY` | **Yes** | Secret key used for signing JWT session tokens. |
| `GEMINI_API_KEY` | Recommended | Google Gemini API key for AI reviews (gracefully falls back if omitted). |
| `DATABASE_URL` | No | SQLAlchemy connection string (defaults to `sqlite:///./codeguardian.db`). |
| `GOOGLE_CLIENT_ID` | No | Google OAuth 2.0 Web Client ID for "Sign in with Google". |
| `GITHUB_APP_ID` | No | GitHub App ID for pull request auto-reviews. |
| `GITHUB_APP_SLUG` | No | Slug identifier for your GitHub App. |
| `GITHUB_WEBHOOK_SECRET` | No | Secret string for HMAC-SHA256 signature verification. |

---

## 🤖 GitHub App Setup (Optional)

To enable automatic Pull Request reviews:
1. Create a new GitHub App at [GitHub Settings > Developer settings > GitHub Apps](https://github.com/settings/apps/new).
2. Set the **Webhook URL** to: `https://<your-domain>/github/webhook`.
3. Set a **Webhook secret** and add it to `GITHUB_WEBHOOK_SECRET` in `.env`.
4. Grant the following Permissions:
   - **Pull requests**: Read & Write
   - **Contents**: Read-only
5. Subscribe to the **Pull request** event.
