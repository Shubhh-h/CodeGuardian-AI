// ==========================================
// CONFIG & CONSTANTS
// ==========================================

// Automatically resolve backend API URL
const API_URL = (function () {
    const protocol = window.location.protocol;
    const port = window.location.port;
    const hostname = window.location.hostname;

    // Local development
    if (
        protocol === "file:" ||
        hostname === "localhost" ||
        hostname === "127.0.0.1"
    ) {
        return "http://127.0.0.1:8000";
    }

    // Production
    return "https://codeguardian-ai-backend-c1nz.onrender.com";
})();

// v2 auth key — different from v1 so stale localStorage data is ignored
const AUTH_KEY      = "codeguardian_auth_v2";
const HISTORY_KEY   = "codeguardian_history_v2";
const GUEST_KEY     = "codeguardian_guest_v2";
const MAX_HISTORY   = 50;

const LANGUAGE_LABELS = {
  python: "Python", java: "Java", javascript: "JavaScript", c: "C", cpp: "C++"
};

// ==========================================
// DOM ELEMENTS
// ==========================================

const loginPage       = document.getElementById("loginPage");
const mainApp         = document.getElementById("mainApp");
const loginForm       = document.getElementById("loginForm");
const signupForm      = document.getElementById("signupForm");
const loginSubmitBtn  = document.getElementById("loginSubmitBtn");
const signupSubmitBtn = document.getElementById("signupSubmitBtn");
const signupToggle    = document.getElementById("signupToggle");
const backToLogin     = document.getElementById("backToLogin");
const logoutButton    = document.getElementById("logoutButton");
const guestLoginButton = document.getElementById("guestLoginButton");

const headerSubtitle  = document.getElementById("headerSubtitle");
const confirmModal    = document.getElementById("confirmModal");
const modalCancelButton  = document.getElementById("modalCancelButton");
const modalConfirmButton = document.getElementById("modalConfirmButton");
const analyzeButton   = document.getElementById("analyzeButton");
const codeInput       = document.getElementById("codeInput");
const languageSelect  = document.getElementById("language");
const composerHint    = document.getElementById("composerHint");
const addFileButton   = document.getElementById("addFileButton");
const queuedFilesEl   = document.getElementById("queuedFiles");
const chatFeed        = document.getElementById("chatFeed");
const chatEmpty       = document.getElementById("chatEmpty");
const loginErrorEl    = document.getElementById("loginError");
const signupErrorEl   = document.getElementById("signupError");
const googleWrapper   = document.getElementById("googleSignInWrapper");

const userMessageTemplate = document.getElementById("userMessageTemplate");
const botMessageTemplate  = document.getElementById("botMessageTemplate");

// ==========================================
// MATRIX RAIN BACKGROUND
// ==========================================

const matrixCanvas = document.getElementById("matrixCanvas");
const matrixCtx    = matrixCanvas.getContext("2d");
const MATRIX_CHARS = "01{}<>/;=+-*#$%&ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const MATRIX_FONT  = 15;
let   matrixColumns = [];
let   matrixTimer   = null;

function resizeMatrixCanvas() {
  matrixCanvas.width  = window.innerWidth;
  matrixCanvas.height = window.innerHeight;
  const cols = Math.floor(matrixCanvas.width / MATRIX_FONT);
  matrixColumns = Array.from({length: cols}, () => Math.floor(Math.random() * -50));
}

function drawMatrixFrame() {
  matrixCtx.fillStyle = "rgba(0,0,0,0.06)";
  matrixCtx.fillRect(0, 0, matrixCanvas.width, matrixCanvas.height);
  matrixCtx.fillStyle = "#4ade80";
  matrixCtx.font = MATRIX_FONT + "px monospace";
  for (let i = 0; i < matrixColumns.length; i++) {
    const ch = MATRIX_CHARS[Math.floor(Math.random() * MATRIX_CHARS.length)];
    matrixCtx.fillText(ch, i * MATRIX_FONT, matrixColumns[i] * MATRIX_FONT);
    if (matrixColumns[i] * MATRIX_FONT > matrixCanvas.height && Math.random() > 0.975)
      matrixColumns[i] = 0;
    else matrixColumns[i]++;
  }
}

function startMatrixRain() {
  matrixCanvas.classList.remove("hidden");
  if (!matrixTimer) matrixTimer = setInterval(drawMatrixFrame, 45);
}

function stopMatrixRain() {
  matrixCanvas.classList.add("hidden");
  if (matrixTimer) { clearInterval(matrixTimer); matrixTimer = null; }
}

resizeMatrixCanvas();
window.addEventListener("resize", resizeMatrixCanvas);

// ==========================================
// AUTH STORAGE HELPERS
// ==========================================

function isGuestSession() { return sessionStorage.getItem(GUEST_KEY) === "1"; }
function activeStorage()  { return isGuestSession() ? sessionStorage : localStorage; }

/** Returns { token, user: {id, email, full_name} } or null */
function checkAuth() {
  try {
    const raw = activeStorage().getItem(AUTH_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch { return null; }
}

function saveAuth(data) { activeStorage().setItem(AUTH_KEY, JSON.stringify(data)); }
function clearAuth()    { activeStorage().removeItem(AUTH_KEY); }

/** Build Authorization header if a token is stored. */
function authHeaders() {
  const auth = checkAuth();
  const headers = { "Content-Type": "application/json" };
  if (auth && auth.token) headers["Authorization"] = "Bearer " + auth.token;
  return headers;
}

// ==========================================
// MODAL CONFIRM
// ==========================================

function showConfirmModal() {
  return new Promise(function(resolve) {
    confirmModal.classList.remove("hidden");
    function cleanup(result) {
      confirmModal.classList.add("hidden");
      modalConfirmButton.removeEventListener("click", onConfirm);
      modalCancelButton.removeEventListener("click", onCancel);
      confirmModal.removeEventListener("click", onOverlay);
      resolve(result);
    }
    function onConfirm() { cleanup(true); }
    function onCancel()  { cleanup(false); }
    function onOverlay(e) { if (e.target === confirmModal) cleanup(false); }
    modalConfirmButton.addEventListener("click", onConfirm);
    modalCancelButton.addEventListener("click", onCancel);
    confirmModal.addEventListener("click", onOverlay);
  });
}

// ==========================================
// PAGE TRANSITIONS
// ==========================================

function showLogin() {
  loginPage.classList.remove("hidden");
  mainApp.classList.add("hidden");
  signupForm.classList.add("hidden");
  loginForm.classList.remove("hidden");
  startMatrixRain();
}

function showApp() {
  loginPage.classList.add("hidden");
  mainApp.classList.remove("hidden");
  const auth = checkAuth();
  headerSubtitle.textContent = isGuestSession()
    ? "Guest session — nothing is saved after this tab closes."
    : (auth && auth.user && auth.user.full_name)
      ? "Welcome back, " + auth.user.full_name.split(" ")[0] + "."
      : "Secure code analysis with AI-powered insights.";
  stopMatrixRain();
}

function showFormError(el, msg) {
  el.textContent = msg;
  el.classList.remove("hidden");
}
function clearFormError(el) { el.classList.add("hidden"); }

// ==========================================
// ==========================================
// SERVER CONFIG & GOOGLE AUTH
// ==========================================

let serverConfig = { google_client_id: "", github_app_configured: false, llm_enabled: false };
const googleSignInButton = document.getElementById("googleSignInButton");

async function loadServerConfig() {
  try {
    const resp = await fetch(API_URL + "/config");
    if (!resp.ok) return;
    serverConfig = await resp.json();

    // If a Google Client ID is configured, initialize GIS in background
    if (serverConfig.google_client_id && serverConfig.google_client_id.trim()) {
      function tryInitGoogle() {
        if (window.google && window.google.accounts && window.google.accounts.id) {
          window.google.accounts.id.initialize({
            client_id: serverConfig.google_client_id,
            callback: window.handleGoogleCredential,
          });
          const container = document.getElementById("googleBtnContainer");
          if (container) {
            window.google.accounts.id.renderButton(container, {
              theme: "filled_black",
              size: "large",
              shape: "rectangular",
              text: "signin_with",
              width: 320,
            });
          }
        } else {
          setTimeout(tryInitGoogle, 150);
        }
      }
      tryInitGoogle();
    }
  } catch {
    // Server unreachable at page load
  }
}

if (googleSignInButton) {
  googleSignInButton.addEventListener("click", function() {
    clearFormError(loginErrorEl);

    if (!serverConfig.google_client_id || !serverConfig.google_client_id.trim()) {
      showFormError(
        loginErrorEl,
        "Google Sign-In is not configured yet. Add GOOGLE_CLIENT_ID to your python-backend/.env file to activate it."
      );
      return;
    }

    // If GIS button was rendered into hidden container, click it; else prompt
    const container = document.getElementById("googleBtnContainer");
    const iframeBtn = container ? container.querySelector("div[role=button]") : null;
    if (iframeBtn) {
      iframeBtn.click();
    } else if (window.google && window.google.accounts && window.google.accounts.id) {
      window.google.accounts.id.prompt();
    }
  });
}

// Called by the Google GIS SDK after a successful sign-in
window.handleGoogleCredential = async function(response) {
  try {
    const resp = await fetch(API_URL + "/auth/google", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ credential: response.credential })
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || "Google login failed");
    saveAuth({ token: data.access_token, user: data.user });
    history = loadHistory();
    renderFullHistory();
    showApp();

  } catch (err) {
    showFormError(loginErrorEl, "Google sign-in failed: " + err.message);
  }
};

// ==========================================
// REAL AUTH — LOGIN & SIGNUP HANDLERS
// ==========================================

async function handleLogin() {
  clearFormError(loginErrorEl);

  const emailEl    = document.getElementById("email");
  const passwordEl = document.getElementById("password");
  const email      = emailEl ? emailEl.value.trim() : "";
  const password   = passwordEl ? passwordEl.value : "";
  const btn        = loginSubmitBtn || (loginForm ? loginForm.querySelector(".login-button") : null);

  if (!email || !password) {
    showFormError(loginErrorEl, "Please enter your email and password.");
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.textContent = "Signing in…";
  }

  try {
    const resp = await fetch(API_URL + "/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    const data = await resp.json();

    if (!resp.ok) {
      showFormError(loginErrorEl, data.detail || "Login failed. Check your credentials.");
      return;
    }

    saveAuth({ token: data.access_token, user: data.user });
    if (loginForm) loginForm.reset();
    history = loadHistory();
    renderFullHistory();
    showApp();
  } catch (err) {
    showFormError(loginErrorEl, "Cannot connect to server. Is the backend running?");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = 'Sign In <span class="button-arrow">➜</span>';
    }
  }
}

async function handleSignup() {
  clearFormError(signupErrorEl);

  const emailEl    = document.getElementById("signup-email");
  const nameEl     = document.getElementById("fullname");
  const passwordEl = document.getElementById("signup-password");
  const confirmEl  = document.getElementById("confirm-password");

  const email    = emailEl ? emailEl.value.trim() : "";
  const fullName = nameEl ? nameEl.value.trim() : "";
  const password = passwordEl ? passwordEl.value : "";
  const confirm  = confirmEl ? confirmEl.value : "";
  const btn      = signupSubmitBtn || (signupForm ? signupForm.querySelector(".login-button") : null);

  if (!email || !fullName || !password) {
    showFormError(signupErrorEl, "Please fill in all fields.");
    return;
  }
  if (password !== confirm) {
    showFormError(signupErrorEl, "Passwords don't match!");
    return;
  }
  if (password.length < 8) {
    showFormError(signupErrorEl, "Password must be at least 8 characters.");
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.textContent = "Creating account…";
  }

  try {
    const resp = await fetch(API_URL + "/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, full_name: fullName, password })
    });
    const data = await resp.json();

    if (!resp.ok) {
      showFormError(signupErrorEl, data.detail || "Registration failed.");
      return;
    }

    saveAuth({ token: data.access_token, user: data.user });
    if (signupForm) signupForm.reset();
    history = [];
    renderFullHistory();
    showApp();
  } catch (err) {
    showFormError(signupErrorEl, "Cannot connect to server. Is the backend running?");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = 'Create Account <span class="button-arrow">➜</span>';
    }
  }
}

// Wire up login triggers
if (loginSubmitBtn) {
  loginSubmitBtn.addEventListener("click", handleLogin);
}
if (loginForm) {
  loginForm.addEventListener("submit", function(e) {
    e.preventDefault();
    handleLogin();
  });
}
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
if (emailInput) {
  emailInput.addEventListener("keydown", function(e) { if (e.key === "Enter") handleLogin(); });
}
if (passwordInput) {
  passwordInput.addEventListener("keydown", function(e) { if (e.key === "Enter") handleLogin(); });
}

// Wire up signup triggers
if (signupSubmitBtn) {
  signupSubmitBtn.addEventListener("click", handleSignup);
}
if (signupForm) {
  signupForm.addEventListener("submit", function(e) {
    e.preventDefault();
    handleSignup();
  });
}
const confirmInput = document.getElementById("confirm-password");
if (confirmInput) {
  confirmInput.addEventListener("keydown", function(e) { if (e.key === "Enter") handleSignup(); });
}

// ==========================================
// GUEST LOGIN
// ==========================================


guestLoginButton.addEventListener("click", function() {
  sessionStorage.setItem(GUEST_KEY, "1");
  sessionStorage.removeItem(HISTORY_KEY);
  const guestUser = { email: "guest", id: "guest-" + Date.now(), guest: true };
  saveAuth({ token: null, user: guestUser });
  history = [];
  renderFullHistory();
  showApp();
});

// ==========================================
// FORM TOGGLES
// ==========================================

signupToggle.addEventListener("click", function(e) {
  e.preventDefault();
  clearFormError(loginErrorEl);
  loginForm.classList.add("hidden");
  signupForm.classList.remove("hidden");
});

backToLogin.addEventListener("click", function(e) {
  e.preventDefault();
  clearFormError(signupErrorEl);
  signupForm.classList.add("hidden");
  loginForm.classList.remove("hidden");
});

// ==========================================
// LOGOUT
// ==========================================

logoutButton.addEventListener("click", async function() {
  const confirmed = await showConfirmModal();
  if (!confirmed) return;
  if (isGuestSession()) {
    sessionStorage.removeItem(AUTH_KEY);
    sessionStorage.removeItem(HISTORY_KEY);
    sessionStorage.removeItem(GUEST_KEY);
    history = [];
    renderFullHistory();
  } else {
    clearAuth();
    localStorage.removeItem(HISTORY_KEY);
  }
  showLogin();
});

// ==========================================
// INIT — CHECK AUTH
// ==========================================

(function init() {
  loadServerConfig();  // async — doesn't block render
  if (!checkAuth()) {
    showLogin();
  } else {
    showApp();
  }
})();

// ==========================================
// STORAGE — HISTORY (browser cache, not DB)
// ==========================================

function loadHistory() {
  try {
    const raw = activeStorage().getItem(HISTORY_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch { return []; }
}

function saveHistory() {
  try {
    activeStorage().setItem(HISTORY_KEY, JSON.stringify(history.slice(-MAX_HISTORY)));
  } catch {}
}

// ==========================================
// STATE & APP TABS
// ==========================================

let history     = loadHistory();
let queuedFiles = [];
let currentMode = "beginner";   // beginner | interview | senior
let currentTab  = "scanner";    // scanner | copilot
let copilotHistory = [];

const tabScanner = document.getElementById("tabScanner");
const tabCopilot = document.getElementById("tabCopilot");
const copilotPrompts = document.getElementById("copilotPrompts");

function setAppTab(tab) {
  currentTab = tab;
  if (tab === "copilot") {
    tabCopilot.classList.add("active");
    tabScanner.classList.remove("active");
    if (copilotPrompts) copilotPrompts.classList.remove("hidden");
    analyzeButton.innerHTML = 'Ask Copilot <span class="button-arrow">➜</span>';
    updateLanguageHint();
  } else {
    tabScanner.classList.add("active");
    tabCopilot.classList.remove("active");
    if (copilotPrompts) copilotPrompts.classList.add("hidden");
    analyzeButton.innerHTML = 'Send <span class="button-arrow">➜</span>';
    updateLanguageHint();
  }
}

if (tabScanner) tabScanner.addEventListener("click", () => setAppTab("scanner"));
if (tabCopilot) tabCopilot.addEventListener("click", () => setAppTab("copilot"));

// Copilot quick prompt chips
document.querySelectorAll(".prompt-chip").forEach(function(chip) {
  chip.addEventListener("click", function() {
    const promptPrefix = this.dataset.prompt;
    const existing = codeInput.value.trim();
    if (existing) {
      codeInput.value = promptPrefix + "\n\n" + existing;
    } else {
      codeInput.value = promptPrefix + " ";
    }
    codeInput.focus();
  });
});

// ==========================================
// MODE SELECTOR
// ==========================================

document.querySelectorAll(".mode-btn").forEach(function(btn) {
  btn.addEventListener("click", function() {
    document.querySelectorAll(".mode-btn").forEach(b => b.classList.remove("active"));
    this.classList.add("active");
    currentMode = this.dataset.mode;
    updateLanguageHint();
  });
});

// ==========================================
// LANGUAGE HINT
// ==========================================

function updateLanguageHint() {
  const language = languageSelect.value;
  const modeLabel = { beginner: "🎓 Beginner", interview: "💼 Interview", senior: "⚡ Senior" }[currentMode];

  if (currentTab === "copilot") {
    composerHint.textContent = "🤖 Asking CodeGuardian Copilot · " + LANGUAGE_LABELS[language] + " Context";
    codeInput.placeholder = `# Ask a programming question or paste code for debugging/optimization...\n\nExamples:\n- "Explain the time & space complexity of Dijkstra vs A*"\n- "Write unit tests covering edge cases for this function"\n- "Refactor this code to follow clean architecture principles"`;
  } else {
    composerHint.textContent = "Analyzing as " + LANGUAGE_LABELS[language] + " · " + modeLabel;
    const placeholders = {
      python:     "# Paste your Python code here...\n\nExample:\n\npassword = '123456'\nprint(password)\neval('2 + 2')",
      java:       "// Paste your Java code here...\n\nExample:\n\nString password = '123456';\nSystem.out.println(password);",
      javascript: "// Paste your JavaScript code here...\n\nExample:\n\nconst password = '123456';\nconsole.log(password);\neval('2 + 2');",
      c:          "// Paste your C code here...\n\nExample:\n\nchar password[] = '123456';\nprintf(password);",
      cpp:        "// Paste your C++ code here...\n\nExample:\n\nstd::string password = '123456';\nstd::cout << password;"
    };
    codeInput.placeholder = placeholders[language];
  }
}

languageSelect.addEventListener("change", updateLanguageHint);


// ==========================================
// UTILITIES
// ==========================================

function escapeHtml(str) {
  const d = document.createElement("div");
  d.textContent = str == null ? "" : String(str);
  return d.innerHTML;
}

function toggleEmptyState() {
  chatEmpty.style.display = history.length === 0 ? "flex" : "none";
}

function scrollToBottom() {
  chatFeed.scrollTop = chatFeed.scrollHeight;
}

// ==========================================
// RENDER HELPERS
// ==========================================

function renderUserMessage(entry) {
  const node = userMessageTemplate.content.cloneNode(true);
  node.querySelector(".message-lang").textContent = LANGUAGE_LABELS[entry.language] || entry.language;
  node.querySelector(".message-time").textContent = new Date(entry.timestamp).toLocaleTimeString();
  node.querySelector(".message-code").textContent = entry.code;
  chatFeed.appendChild(node);
}

function buildExplainBox() {
  return '<div class="explain-box">' +
         '<button type="button" class="explain-all-button">💬 Explain these results</button>' +
         '<div class="ask-row">' +
         '<input type="text" class="ask-input" placeholder="Ask a question about this code...">' +
         '<button type="button" class="ask-button">Ask</button>' +
         '</div></div>';
}

function buildResultBody(result) {
  let scoreClass = "good-score";
  if (result.code_quality_score < 50)      scoreClass = "bad-score";
  else if (result.code_quality_score < 75) scoreClass = "medium-score";

  let html =
    '<div class="score ' + scoreClass + '">' + result.code_quality_score + '<span>/100</span></div>' +
    '<div class="score-label">Code Quality Score</div>';

  // Mode badge
  const modeBadges = { beginner: "🎓 Beginner", interview: "💼 Interview", senior: "⚡ Senior" };
  if (result.mode) {
    html += '<div class="mode-badge">' + (modeBadges[result.mode] || result.mode) + ' mode</div>';
  }

  html += '<div class="issues-summary"><strong>' + result.issues_found + '</strong> issue' +
          (result.issues_found === 1 ? "" : "s") + ' detected</div>';

  // LLM explanation (v2 — shown prominently if available)
  if (result.llm_explanation) {
    html += '<div class="llm-explanation">' +
            '<div class="llm-explanation-header">🤖 AI Analysis</div>' +
            '<div class="llm-explanation-body">' +
            escapeHtml(result.llm_explanation).replace(/\n/g, "<br>") +
            '</div></div>';
  }

  if (result.issues_found === 0) {
    html += '<div class="no-issues"><h3>🎉 Your code looks good!</h3><p>No risky patterns were detected.</p></div>';
    html += buildExplainBox();
    return html;
  }

  // Core issues (v1 rule-based)
  if (result.issues && result.issues.length > 0) {
    html += '<div class="issues-list">';
    result.issues.forEach(function(issue) {
      html += '<div class="issue ' + issue.severity.toLowerCase() + '">' +
              '<p>⚠️ <strong>' + escapeHtml(issue.message) + '</strong></p>' +
              '<p>Severity: <strong>' + issue.severity + '</strong></p>' +
              '<p class="suggestion">💡 <strong>Suggestion:</strong> ' + escapeHtml(issue.suggestion || "") + '</p>' +
              '<button class="fix-button" data-issue-id="' + issue.id + '">✨ Fix with AI</button>' +
              '</div>';
    });
    html += '</div>';
  }

  // Linter issues (v2 static analysis — shown as collapsible section)
  if (result.linter_issues && result.linter_issues.length > 0) {
    html += '<details class="linter-section">' +
            '<summary>🔬 Static Analysis (' + result.linter_issues.length + ' finding' +
            (result.linter_issues.length === 1 ? "" : "s") + ')</summary>' +
            '<div class="linter-issues">';
    result.linter_issues.forEach(function(issue) {
      const src = issue.source ? ' <span class="issue-source">' + issue.source + '</span>' : "";
      html += '<div class="linter-issue ' + issue.severity.toLowerCase() + '">' +
              '<p>🔍 <strong>' + escapeHtml(issue.message) + '</strong>' + src + '</p>' +
              '<p class="suggestion">💡 ' + escapeHtml(issue.suggestion || "") + '</p>' +
              '</div>';
    });
    html += '</div></details>';
  }

  html += buildExplainBox();
  return html;
}

function appendAiReply(bubble, replyText, question, finalCode) {
  const bodyEl = bubble.querySelector(".message-body");
  let repliesContainer = bodyEl.querySelector(".ai-replies");
  if (!repliesContainer) {
    repliesContainer = document.createElement("div");
    repliesContainer.className = "ai-replies";
    const explainBox = bodyEl.querySelector(".explain-box");
    if (explainBox) bodyEl.insertBefore(repliesContainer, explainBox);
    else            bodyEl.appendChild(repliesContainer);
  }

  const replyEl = document.createElement("div");
  replyEl.className = "ai-reply";
  let html = "";
  if (question) html += '<p class="ai-reply-question">🙋 ' + escapeHtml(question) + '</p>';
  html += '<p class="ai-reply-text">🤖 ' + escapeHtml(replyText).replace(/\n/g, "<br>") + '</p>';
  if (finalCode && finalCode.trim()) {
    html += '<div class="ai-final-code-label">✅ Updated code</div>' +
            '<pre class="ai-final-code">' + escapeHtml(finalCode) + '</pre>';
  }
  replyEl.innerHTML = html;
  repliesContainer.appendChild(replyEl);
  scrollToBottom();
}

function statusFromResult(result) {
  if (result.issues_found === 0) return { text: "Secure", cls: "status-secure" };
  return {
    text: result.issues_found + " Issue" + (result.issues_found === 1 ? "" : "s") + " Found",
    cls: "status-danger"
  };
}

function renderBotMessage(entry, historyIndex) {
  const node    = botMessageTemplate.content.cloneNode(true);
  const bubble  = node.querySelector(".message-bubble");
  const statusEl = node.querySelector(".message-status");
  const bodyEl  = node.querySelector(".message-body");

  bubble.dataset.historyIndex = historyIndex;

  if (entry.error) {
    statusEl.textContent = "● Backend Offline";
    statusEl.className   = "message-status status-danger";
    bodyEl.innerHTML = '<p class="error-text">❌ ' + escapeHtml(entry.error) + '</p>';
  } else if (entry.result) {
    const status = statusFromResult(entry.result);
    statusEl.textContent = "● " + status.text;
    statusEl.className   = "message-status " + status.cls;
    bodyEl.innerHTML = buildResultBody(entry.result);
  } else {
    statusEl.textContent = "● Scanning…";
    statusEl.className   = "message-status status-scanning";
    bodyEl.innerHTML = '<p>🔍 Running static analysis and AI review…</p>';
  }

  chatFeed.appendChild(node);
  return chatFeed.lastElementChild;
}

function renderFullHistory() {
  chatFeed.innerHTML = "";
  toggleEmptyState();
  history.forEach(function(entry, i) {
    if (entry.type === "analysis") {
      renderUserMessage(entry);
      renderBotMessage(entry, i);
    }
  });
  scrollToBottom();
}

// ==========================================
// FILE QUEUE & UPLOAD
// ==========================================

const filePicker = document.getElementById("filePicker");

function detectLanguageFromFileName(name) {
  const ext = name.split(".").pop().toLowerCase();
  const extMap = {
    py: "python",
    js: "javascript",
    jsx: "javascript",
    ts: "javascript",
    tsx: "javascript",
    java: "java",
    c: "c",
    h: "c",
    cpp: "cpp",
    hpp: "cpp",
    cc: "cpp",
    cxx: "cpp"
  };
  return extMap[ext] || languageSelect.value || "python";
}

function renderQueuedFiles() {
  if (queuedFiles.length === 0) {
    queuedFilesEl.classList.remove("has-files");
    queuedFilesEl.innerHTML = "";
    return;
  }
  queuedFilesEl.classList.add("has-files");
  queuedFilesEl.innerHTML = queuedFiles.map(function(f, i) {
    const langLabel = LANGUAGE_LABELS[f.language] || f.language;
    const label = f.name ? `📄 ${escapeHtml(f.name)} (${langLabel})` : langLabel;
    return '<div class="file-chip">' + label +
           '<button class="remove-file-chip" data-index="' + i + '">×</button></div>';
  }).join("");
}

function processUploadedFiles(files) {
  Array.from(files).forEach(function(file) {
    const reader = new FileReader();
    reader.onload = function(e) {
      const content = e.target.result;
      const detectedLang = detectLanguageFromFileName(file.name);
      
      // If codeInput is empty and no files are queued, load directly into textarea & update select
      if (!codeInput.value.trim() && queuedFiles.length === 0) {
        codeInput.value = content;
        languageSelect.value = detectedLang;
        updateLanguageHint();
      } else {
        queuedFiles.push({
          name: file.name,
          language: detectedLang,
          code: content
        });
        renderQueuedFiles();
      }
    };
    reader.readAsText(file);
  });
}

addFileButton.addEventListener("click", function() {
  if (filePicker) {
    filePicker.click();
  }
});

if (filePicker) {
  filePicker.addEventListener("change", function(e) {
    if (e.target.files && e.target.files.length > 0) {
      processUploadedFiles(e.target.files);
      filePicker.value = ""; // reset for re-selecting same file
    }
  });
}

// Drag & drop support on textarea
codeInput.addEventListener("dragover", function(e) {
  e.preventDefault();
  codeInput.classList.add("drag-over");
});
codeInput.addEventListener("dragleave", function(e) {
  e.preventDefault();
  codeInput.classList.remove("drag-over");
});
codeInput.addEventListener("drop", function(e) {
  e.preventDefault();
  codeInput.classList.remove("drag-over");
  if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
    processUploadedFiles(e.dataTransfer.files);
  }
});

queuedFilesEl.addEventListener("click", function(e) {
  if (!e.target.classList.contains("remove-file-chip")) return;
  queuedFiles.splice(Number(e.target.dataset.index), 1);
  renderQueuedFiles();
});


// ==========================================
// SEND MESSAGE (core analysis flow)
// ==========================================

async function sendMessage(code, language) {
  const entry = {
    type: "analysis",
    timestamp: Date.now(),
    language,
    code,
    result: null,
    error: null
  };

  history.push(entry);
  const idx = history.length - 1;

  renderUserMessage(entry);
  const botEl = renderBotMessage(entry, idx);
  toggleEmptyState();
  scrollToBottom();

  try {
    const resp = await fetch(API_URL + "/analyze", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ code, language, mode: currentMode })
    });

    if (!resp.ok) {
      if (resp.status === 401) {
        // Token expired — show re-auth notice but don't crash
        entry.error = "Session expired. Please sign in again.";
      } else {
        throw new Error("Server error: " + resp.status);
      }
    } else {
      entry.result = await resp.json();
    }
  } catch (err) {
    entry.error = err.message;
  }

  saveHistory();

  const freshBotEl = renderBotMessage(entry, idx);
  botEl.replaceWith(freshBotEl);
  scrollToBottom();
}

// Markdown formatter for Copilot responses (renders ```code``` and `inline` and **bold**)
function formatMarkdown(text) {
  if (!text) return "";
  let escaped = escapeHtml(text);
  
  // Format code blocks ```lang ... ```
  escaped = escaped.replace(/```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g, function(match, lang, code) {
    return '<pre class="copilot-code-block"><code class="language-' + lang + '">' + code + '</code></pre>';
  });
  
  // Format inline code `code`
  escaped = escaped.replace(/`([^`]+)`/g, '<code>$1</code>');
  
  // Format bold **text**
  escaped = escaped.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  
  // Format linebreaks
  escaped = escaped.replace(/\n/g, '<br>');
  return escaped;
}

async function sendCopilotMessage(userMessage, language) {
  // Render User bubble
  const node = userMessageTemplate.content.cloneNode(true);
  node.querySelector(".message-lang").textContent = "Question";
  node.querySelector(".message-time").textContent = new Date().toLocaleTimeString();
  node.querySelector(".message-code").textContent = userMessage;
  chatFeed.appendChild(node);

  // Render Bot thinking bubble
  const botNode = botMessageTemplate.content.cloneNode(true);
  const statusEl = botNode.querySelector(".message-status");
  const bodyEl = botNode.querySelector(".message-body");
  statusEl.textContent = "● Thinking…";
  statusEl.className = "message-status status-scanning";
  bodyEl.innerHTML = '<p>🤖 Analyzing coding query & synthesizing solution…</p>';
  chatFeed.appendChild(botNode);
  
  toggleEmptyState();
  scrollToBottom();

  copilotHistory.push({ role: "user", content: userMessage });

  try {
    const resp = await fetch(API_URL + "/agent/chat", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({
        message: userMessage,
        language: language,
        history: copilotHistory
      })
    });

    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || "Server error: " + resp.status);

    copilotHistory.push({ role: "assistant", content: data.reply });

    statusEl.textContent = "● CodeGuardian Copilot";
    statusEl.className = "message-status status-secure";
    bodyEl.innerHTML = '<div class="copilot-tag">AI Coding Copilot</div>' +
                       '<div class="copilot-response">' + formatMarkdown(data.reply) + '</div>';
  } catch (err) {
    statusEl.textContent = "● Request Failed";
    statusEl.className = "message-status status-danger";
    bodyEl.innerHTML = '<p class="error-text">❌ ' + escapeHtml(err.message) + '</p>';
  }

  scrollToBottom();
}

analyzeButton.addEventListener("click", async function() {
  const code = codeInput.value;
  const language = languageSelect.value;

  // Handle Copilot Tab
  if (currentTab === "copilot") {
    if (!code.trim()) { codeInput.focus(); return; }
    codeInput.value = "";
    analyzeButton.disabled = true;
    analyzeButton.textContent = "Thinking…";
    await sendCopilotMessage(code, language);
    analyzeButton.disabled = false;
    analyzeButton.innerHTML = 'Ask Copilot <span class="button-arrow">➜</span>';
    return;
  }

  // Handle Scanner Tab
  const filesToSend = queuedFiles.slice();
  if (code.trim()) filesToSend.push({ language, code });
  if (filesToSend.length === 0) { codeInput.focus(); return; }

  codeInput.value = "";
  queuedFiles = [];
  renderQueuedFiles();

  analyzeButton.disabled = true;
  analyzeButton.textContent = filesToSend.length > 1 ? "Sending files…" : "Sending…";

  for (const file of filesToSend) {
    await sendMessage(file.code, file.language);
  }

  analyzeButton.disabled = false;
  analyzeButton.innerHTML = 'Send <span class="button-arrow">➜</span>';
});


codeInput.addEventListener("keydown", function(e) {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") analyzeButton.click();
});

// ==========================================
// CHAT EVENT HANDLERS (fix / explain / ask)
// ==========================================

chatFeed.addEventListener("click", async function(event) {

  // --- Fix button ---
  if (event.target.classList.contains("fix-button")) {
    const fixButton = event.target;
    const issueId   = fixButton.dataset.issueId;
    const bubble    = fixButton.closest(".message-bubble");
    const srcEntry  = history[Number(bubble.dataset.historyIndex)];
    if (!srcEntry || !srcEntry.result) return;

    fixButton.disabled = true;
    fixButton.textContent = "🔄 Fixing…";

    try {
      const resp = await fetch(API_URL + "/fix", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ code: srcEntry.code, language: srcEntry.language, issue_id: issueId })
      });
      if (!resp.ok) throw new Error("Fix failed: " + resp.status);
      const data = await resp.json();
      fixButton.textContent = "✅ Fixed!";
      setTimeout(() => sendMessage(data.fixed_code, srcEntry.language), 400);
    } catch (err) {
      fixButton.disabled = false;
      fixButton.textContent = "❌ Fix Failed";
    }
  }

  // --- Explain all button ---
  if (event.target.classList.contains("explain-all-button")) {
    const btn      = event.target;
    const bubble   = btn.closest(".message-bubble");
    const srcEntry = history[Number(bubble.dataset.historyIndex)];
    if (!srcEntry || !srcEntry.result) return;

    const original = btn.textContent;
    btn.disabled = true;
    btn.textContent = "💬 Thinking…";

    try {
      const resp = await fetch(API_URL + "/explain", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
          code: srcEntry.code,
          language: srcEntry.language,
          issues: srcEntry.result.issues || [],
          question: "Explain what these issues mean and how to fix them.",
          mode: currentMode
        })
      });
      if (!resp.ok) throw new Error("Explain failed: " + resp.status);
      const data = await resp.json();
      appendAiReply(bubble, data.reply || "No explanation available.", null, data.final_code);
    } catch (err) {
      appendAiReply(bubble, "Could not reach the AI explainer: " + err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = original;
    }
  }

  // --- Ask button ---
  if (event.target.classList.contains("ask-button")) {
    const btn      = event.target;
    const bubble   = btn.closest(".message-bubble");
    const input    = bubble.querySelector(".ask-input");
    const question = input.value.trim();
    const srcEntry = history[Number(bubble.dataset.historyIndex)];
    if (!question) { input.focus(); return; }
    if (!srcEntry) return;

    input.value = "";
    const original = btn.textContent;
    btn.disabled = true;
    btn.textContent = "…";

    try {
      const resp = await fetch(API_URL + "/explain", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
          code: srcEntry.code,
          language: srcEntry.language,
          issues: (srcEntry.result && srcEntry.result.issues) || [],
          question,
          mode: currentMode
        })
      });
      if (!resp.ok) throw new Error("Ask failed: " + resp.status);
      const data = await resp.json();
      appendAiReply(bubble, data.reply || "No answer available.", question, data.final_code);
    } catch (err) {
      appendAiReply(bubble, "Could not reach the AI: " + err.message, question);
    } finally {
      btn.disabled = false;
      btn.textContent = original;
    }
  }
});

// ==========================================
// INIT
// ==========================================

updateLanguageHint();
renderFullHistory();