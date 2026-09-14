// ==========================================
// DOM ELEMENTS
// ==========================================

const loginPage = document.getElementById("loginPage");
const mainApp = document.getElementById("mainApp");
const loginForm = document.getElementById("loginForm");
const signupForm = document.getElementById("signupForm");
const signupToggle = document.getElementById("signupToggle");
const backToLogin = document.getElementById("backToLogin");
const logoutButton = document.getElementById("logoutButton");
const guestLoginButton = document.getElementById("guestLoginButton");
const headerSubtitle = document.getElementById("headerSubtitle");
const confirmModal = document.getElementById("confirmModal");
const modalCancelButton = document.getElementById("modalCancelButton");
const modalConfirmButton = document.getElementById("modalConfirmButton");

function showConfirmModal() {
  return new Promise(function(resolve) {
    confirmModal.classList.remove("hidden");

    function cleanup(result) {
      confirmModal.classList.add("hidden");
      modalConfirmButton.removeEventListener("click", onConfirm);
      modalCancelButton.removeEventListener("click", onCancel);
      confirmModal.removeEventListener("click", onOverlayClick);
      resolve(result);
    }
    function onConfirm() { cleanup(true); }
    function onCancel() { cleanup(false); }
    function onOverlayClick(e) {
      if (e.target === confirmModal) cleanup(false);
    }

    modalConfirmButton.addEventListener("click", onConfirm);
    modalCancelButton.addEventListener("click", onCancel);
    confirmModal.addEventListener("click", onOverlayClick);
  });
}

const analyzeButton = document.getElementById("analyzeButton");
const codeInput = document.getElementById("codeInput");
const languageSelect = document.getElementById("language");
const composerHint = document.getElementById("composerHint");
const addFileButton = document.getElementById("addFileButton");
const queuedFilesEl = document.getElementById("queuedFiles");
const chatFeed = document.getElementById("chatFeed");
const chatEmpty = document.getElementById("chatEmpty");

const userMessageTemplate = document.getElementById("userMessageTemplate");
const botMessageTemplate = document.getElementById("botMessageTemplate");

// ==========================================
// CONSTANTS
// ==========================================

const API_URL = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" 
  ? "http://127.0.0.1:8000"
  : "https://codeguardian-ai-backend-c1nz.onrender.com";
const AUTH_KEY = "codeguardian_auth_v1";
const HISTORY_KEY = "codeguardian_history_v1";
const GUEST_KEY = "codeguardian_guest_v1";
const MAX_HISTORY_ENTRIES = 50;

const LANGUAGE_LABELS = {
  python: "Python",
  java: "Java",
  javascript: "JavaScript",
  c: "C",
  cpp: "C++"
};

// ==========================================
// MATRIX RAIN BACKGROUND (login screen only)
// ==========================================

const matrixCanvas = document.getElementById("matrixCanvas");
const matrixCtx = matrixCanvas.getContext("2d");
const MATRIX_CHARS = "01{}<>/;=+-*#$%&ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const MATRIX_FONT_SIZE = 15;
let matrixColumns = [];
let matrixIntervalId = null;

function resizeMatrixCanvas() {
  matrixCanvas.width = window.innerWidth;
  matrixCanvas.height = window.innerHeight;
  const columnCount = Math.floor(matrixCanvas.width / MATRIX_FONT_SIZE);
  matrixColumns = new Array(columnCount).fill(0).map(function() {
    return Math.floor(Math.random() * -50);
  });
}

function drawMatrixFrame() {
  matrixCtx.fillStyle = "rgba(0, 0, 0, 0.06)";
  matrixCtx.fillRect(0, 0, matrixCanvas.width, matrixCanvas.height);

  matrixCtx.fillStyle = "#4ade80";
  matrixCtx.font = MATRIX_FONT_SIZE + "px monospace";

  for (let i = 0; i < matrixColumns.length; i++) {
    const char = MATRIX_CHARS[Math.floor(Math.random() * MATRIX_CHARS.length)];
    const x = i * MATRIX_FONT_SIZE;
    const y = matrixColumns[i] * MATRIX_FONT_SIZE;

    matrixCtx.fillText(char, x, y);

    if (y > matrixCanvas.height && Math.random() > 0.975) {
      matrixColumns[i] = 0;
    } else {
      matrixColumns[i]++;
    }
  }
}

function startMatrixRain() {
  matrixCanvas.classList.remove("hidden");
  if (matrixIntervalId) return;
  matrixIntervalId = setInterval(drawMatrixFrame, 45);
}

function stopMatrixRain() {
  matrixCanvas.classList.add("hidden");
  if (matrixIntervalId) {
    clearInterval(matrixIntervalId);
    matrixIntervalId = null;
  }
}

resizeMatrixCanvas();
window.addEventListener("resize", resizeMatrixCanvas);

// ==========================================
// STATE
// ==========================================

let history = loadHistory();
let queuedFiles = [];

// ==========================================
// AUTH FUNCTIONS
// ==========================================

function isGuestSession() {
  return sessionStorage.getItem(GUEST_KEY) === "1";
}

function activeStorage() {
  return isGuestSession() ? sessionStorage : localStorage;
}

function checkAuth() {
  const auth = activeStorage().getItem(AUTH_KEY);
  return auth ? JSON.parse(auth) : null;
}

function saveAuth(user) {
  activeStorage().setItem(AUTH_KEY, JSON.stringify(user));
}

function clearAuth() {
  activeStorage().removeItem(AUTH_KEY);
}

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
  headerSubtitle.textContent = isGuestSession()
    ? "Guest session — nothing is saved after this tab closes."
    : "Secure code analysis with AI-powered insights.";
  stopMatrixRain();
}

// ==========================================
// LOGIN EVENT LISTENERS
// ==========================================

loginForm.addEventListener("submit", function(e) {
  e.preventDefault();
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  const user = { email: email, id: Date.now() };
  saveAuth(user);
  loginForm.reset();
  showApp();
});

signupToggle.addEventListener("click", function(e) {
  e.preventDefault();
  loginForm.classList.add("hidden");
  signupForm.classList.remove("hidden");
});

guestLoginButton.addEventListener("click", function() {
  sessionStorage.setItem(GUEST_KEY, "1");
  sessionStorage.removeItem(HISTORY_KEY);
  const guestUser = { email: "guest", id: "guest-" + Date.now(), guest: true };
  saveAuth(guestUser);
  history = [];
  renderFullHistory();
  showApp();
});

backToLogin.addEventListener("click", function(e) {
  e.preventDefault();
  signupForm.classList.add("hidden");
  loginForm.classList.remove("hidden");
});

signupForm.addEventListener("submit", function(e) {
  e.preventDefault();
  const email = document.getElementById("signup-email").value;
  const fullname = document.getElementById("fullname").value;
  const password = document.getElementById("signup-password").value;
  const confirmPassword = document.getElementById("confirm-password").value;

  if (password !== confirmPassword) {
    alert("Passwords don't match!");
    return;
  }

  const user = { email: email, fullname: fullname, id: Date.now() };
  saveAuth(user);
  signupForm.reset();
  showApp();
});

logoutButton.addEventListener("click", async function() {
  const confirmed = await showConfirmModal();
  if (confirmed) {
    if (isGuestSession()) {
      sessionStorage.removeItem(AUTH_KEY);
      sessionStorage.removeItem(HISTORY_KEY);
      sessionStorage.removeItem(GUEST_KEY);
      history = [];
      renderFullHistory();
    } else {
      clearAuth();
    }
    showLogin();
  }
});

// ==========================================
// INIT - CHECK AUTH
// ==========================================

if (!checkAuth()) {
  showLogin();
} else {
  showApp();
}

// ==========================================
// STORAGE FUNCTIONS
// ==========================================

function loadHistory() {
  try {
    const raw = activeStorage().getItem(HISTORY_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch (err) {
    console.error("Could not read history:", err);
    return [];
  }
}

function saveHistory() {
  try {
    const trimmed = history.slice(-MAX_HISTORY_ENTRIES);
    activeStorage().setItem(HISTORY_KEY, JSON.stringify(trimmed));
  } catch (err) {
    console.error("Could not save history:", err);
  }
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str == null ? "" : str;
  return div.innerHTML;
}

// ==========================================
// LANGUAGE FUNCTIONS
// ==========================================

function updateLanguageHint() {
  const language = languageSelect.value;
  composerHint.textContent = "Analyzing as " + LANGUAGE_LABELS[language];

  const placeholders = {
    python: "# Paste your Python code here...\n\nExample:\n\npassword = '123456'\nprint(password)\neval('2 + 2')",
    java: "// Paste your Java code here...\n\nExample:\n\nString password = '123456';\nSystem.out.println(password);",
    javascript: "// Paste your JavaScript code here...\n\nExample:\n\nconst password = '123456';\nconsole.log(password);\neval('2 + 2');",
    c: "// Paste your C code here...\n\nExample:\n\nchar password[] = '123456';\nprintf(password);",
    cpp: "// Paste your C++ code here...\n\nExample:\n\nstd::string password = '123456';\nstd::cout << password;"
  };

  codeInput.placeholder = placeholders[language];
}

languageSelect.addEventListener("change", updateLanguageHint);

// ==========================================
// RENDER FUNCTIONS
// ==========================================

function toggleEmptyState() {
  chatEmpty.style.display = history.length === 0 ? "flex" : "none";
}

function scrollToBottom() {
  chatFeed.scrollTop = chatFeed.scrollHeight;
}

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

  if (result.code_quality_score < 50) {
    scoreClass = "bad-score";
  } else if (result.code_quality_score < 75) {
    scoreClass = "medium-score";
  }

  let html = '<div class="score ' + scoreClass + '">' +
             result.code_quality_score + '<span>/100</span></div>' +
             '<div class="score-label">Code Quality Score</div>' +
             '<div class="issues-summary"><strong>' + result.issues_found + '</strong>' +
             ' issue' + (result.issues_found === 1 ? "" : "s") + ' detected</div>';

  if (result.issues_found === 0) {
    html += '<div class="no-issues"><h3>🎉 Your code looks good!</h3>' +
            '<p>No risky patterns were detected.</p></div>';
    html += buildExplainBox();
    return html;
  }

  html += '<div class="issues-list">';

  for (let i = 0; i < result.issues.length; i++) {
    const issue = result.issues[i];
    html += '<div class="issue ' + issue.severity.toLowerCase() + '">' +
            '<p>⚠️ <strong>' + issue.message + '</strong></p>' +
            '<p>Severity: <strong>' + issue.severity + '</strong></p>' +
            '<p class="suggestion">💡 <strong>Suggestion:</strong> ' + (issue.suggestion || "No suggestion available.") + '</p>' +
            '<button class="fix-button" data-issue-id="' + issue.id + '">✨ Fix with AI</button>' +
            '</div>';
  }

  html += '</div>';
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
    if (explainBox) {
      bodyEl.insertBefore(repliesContainer, explainBox);
    } else {
      bodyEl.appendChild(repliesContainer);
    }
  }

  const replyEl = document.createElement("div");
  replyEl.className = "ai-reply";

  let html = "";
  if (question) {
    html += '<p class="ai-reply-question">🙋 ' + escapeHtml(question) + '</p>';
  }
  html += '<p class="ai-reply-text">🤖 ' + escapeHtml(replyText).replace(/\n/g, "<br>") + '</p>';

  if (finalCode && finalCode.trim()) {
    html += '<div class="ai-final-code-label">✅ Final updated code</div>' +
            '<pre class="ai-final-code">' + escapeHtml(finalCode) + '</pre>';
  }

  replyEl.innerHTML = html;
  repliesContainer.appendChild(replyEl);
  scrollToBottom();
}

function statusFromResult(result) {
  if (result.issues_found === 0) {
    return { text: "Secure", cls: "status-secure" };
  }
  return {
    text: result.issues_found + " Issue" + (result.issues_found === 1 ? "" : "s") + " Found",
    cls: "status-danger"
  };
}

function renderBotMessage(entry, historyIndex) {
  const node = botMessageTemplate.content.cloneNode(true);
  const bubble = node.querySelector(".message-bubble");
  const statusEl = node.querySelector(".message-status");
  const bodyEl = node.querySelector(".message-body");

  bubble.dataset.historyIndex = historyIndex;

  if (entry.error) {
    statusEl.textContent = "● Backend Offline";
    statusEl.className = "message-status status-danger";
    bodyEl.innerHTML = '<p class="error-text">❌ ' + escapeHtml(entry.error) + '</p>';
  } else if (entry.result) {
    const status = statusFromResult(entry.result);
    statusEl.textContent = "● " + status.text;
    statusEl.className = "message-status " + status.cls;
    bodyEl.innerHTML = buildResultBody(entry.result);
  } else {
    statusEl.textContent = "● Scanning...";
    statusEl.className = "message-status status-scanning";
    bodyEl.innerHTML = '<p>🔍 Checking for security issues and risky code patterns…</p>';
  }

  chatFeed.appendChild(node);
  return chatFeed.lastElementChild;
}

function renderFullHistory() {
  chatFeed.innerHTML = "";
  toggleEmptyState();

  for (let i = 0; i < history.length; i++) {
    const entry = history[i];
    if (entry.type === "analysis") {
      renderUserMessage(entry);
      renderBotMessage(entry, i);
    }
  }

  scrollToBottom();
}

// ==========================================
// FILE QUEUE
// ==========================================

function renderQueuedFiles() {
  if (queuedFiles.length === 0) {
    queuedFilesEl.classList.remove("has-files");
    queuedFilesEl.innerHTML = "";
    return;
  }

  queuedFilesEl.classList.add("has-files");
  let html = "";
  for (let i = 0; i < queuedFiles.length; i++) {
    const file = queuedFiles[i];
    const ext = LANGUAGE_LABELS[file.language] || file.language;
    html += '<div class="file-chip">' + ext +
            '<button class="remove-file-chip" data-index="' + i + '">×</button></div>';
  }
  queuedFilesEl.innerHTML = html;
}

addFileButton.addEventListener("click", function() {
  const code = codeInput.value.trim();
  if (code === "") {
    codeInput.focus();
    return;
  }
  const language = languageSelect.value;
  queuedFiles.push({ language: language, code: code });
  codeInput.value = "";
  renderQueuedFiles();
});

queuedFilesEl.addEventListener("click", function(event) {
  if (!event.target.classList.contains("remove-file-chip")) return;
  const index = Number(event.target.dataset.index);
  queuedFiles.splice(index, 1);
  renderQueuedFiles();
});

// ==========================================
// SEND MESSAGE
// ==========================================

async function sendMessage(code, language) {
  const entry = {
    type: "analysis",
    timestamp: Date.now(),
    language: language,
    code: code,
    result: null,
    error: null
  };

  history.push(entry);
  const historyIndex = history.length - 1;

  renderUserMessage(entry);
  const botEl = renderBotMessage(entry, historyIndex);
  toggleEmptyState();
  scrollToBottom();

  try {
    const response = await fetch(API_URL + "/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: code, language: language })
    });

    if (!response.ok) {
      throw new Error("Server error: " + response.status);
    }

    const data = await response.json();
    entry.result = data;
  } catch (err) {
    console.error("Analysis error:", err);
    entry.error = err.message;
  }

  saveHistory();

  const freshBotEl = renderBotMessage(entry, historyIndex);
  botEl.replaceWith(freshBotEl);

  scrollToBottom();
}

analyzeButton.addEventListener("click", async function() {
  const code = codeInput.value;
  const language = languageSelect.value;

  const filesToSend = queuedFiles.slice();

  if (code.trim()) {
    filesToSend.push({ language: language, code: code });
  }

  if (filesToSend.length === 0) {
    codeInput.focus();
    return;
  }

  codeInput.value = "";
  queuedFiles = [];
  renderQueuedFiles();

  analyzeButton.disabled = true;
  analyzeButton.textContent = filesToSend.length > 1 ? "Sending files..." : "Sending...";

  for (let i = 0; i < filesToSend.length; i++) {
    await sendMessage(filesToSend[i].code, filesToSend[i].language);
  }

  analyzeButton.disabled = false;
  analyzeButton.innerHTML = 'Send <span class="button-arrow">➜</span>';
});

codeInput.addEventListener("keydown", function(event) {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    analyzeButton.click();
  }
});

// ==========================================
// CHAT HANDLERS
// ==========================================

chatFeed.addEventListener("click", async function(event) {
  if (event.target.classList.contains("fix-button")) {
    const fixButton = event.target;
    const issueId = fixButton.dataset.issueId;
    const bubble = fixButton.closest(".message-bubble");
    const historyIndex = Number(bubble.dataset.historyIndex);
    const sourceEntry = history[historyIndex];

    if (!sourceEntry || !sourceEntry.result) {
      return;
    }

    fixButton.disabled = true;
    fixButton.textContent = "🔄 Fixing...";

    try {
      const response = await fetch(API_URL + "/fix", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: sourceEntry.code,
          language: sourceEntry.language,
          issue_id: issueId
        })
      });

      if (!response.ok) {
        throw new Error("Fix failed: " + response.status);
      }

      const data = await response.json();
      fixButton.textContent = "✅ Fixed!";

      setTimeout(function() {
        sendMessage(data.fixed_code, sourceEntry.language);
      }, 400);
    } catch (err) {
      console.error("Fix error:", err);
      fixButton.disabled = false;
      fixButton.textContent = "❌ Fix Failed";
      alert("Could not fix the code: " + err.message);
    }
  }

  if (event.target.classList.contains("explain-all-button")) {
    const button = event.target;
    const bubble = button.closest(".message-bubble");
    const historyIndex = Number(bubble.dataset.historyIndex);
    const sourceEntry = history[historyIndex];

    if (!sourceEntry || !sourceEntry.result) {
      return;
    }

    const originalLabel = button.textContent;
    button.disabled = true;
    button.textContent = "💬 Thinking...";

    try {
      const response = await fetch(API_URL + "/explain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: sourceEntry.code,
          language: sourceEntry.language,
          issues: sourceEntry.result.issues || [],
          question: "Explain what these issues mean and how to fix them, in plain language."
        })
      });

      if (!response.ok) {
        throw new Error("Explain failed: " + response.status);
      }

      const data = await response.json();
      appendAiReply(bubble, data.reply || "No explanation available.", null, data.final_code);
    } catch (err) {
      console.error("Explain error:", err);
      appendAiReply(bubble, "Couldn't reach the AI explainer: " + err.message);
    } finally {
      button.disabled = false;
      button.textContent = originalLabel;
    }
  }

  if (event.target.classList.contains("ask-button")) {
    const button = event.target;
    const bubble = button.closest(".message-bubble");
    const input = bubble.querySelector(".ask-input");
    const question = input.value.trim();
    const historyIndex = Number(bubble.dataset.historyIndex);
    const sourceEntry = history[historyIndex];

    if (!question) {
      input.focus();
      return;
    }

    if (!sourceEntry) {
      return;
    }

    input.value = "";
    button.disabled = true;
    const originalLabel = button.textContent;
    button.textContent = "…";

    try {
      const response = await fetch(API_URL + "/explain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: sourceEntry.code,
          language: sourceEntry.language,
          issues: (sourceEntry.result && sourceEntry.result.issues) || [],
          question: question
        })
      });

      if (!response.ok) {
        throw new Error("Ask failed: " + response.status);
      }

      const data = await response.json();
      appendAiReply(bubble, data.reply || "No answer available.", question, data.final_code);
    } catch (err) {
      console.error("Ask error:", err);
      appendAiReply(bubble, "Couldn't reach the AI: " + err.message, question);
    } finally {
      button.disabled = false;
      button.textContent = originalLabel;
    }
  }
});

// ==========================================
// INIT
// ==========================================

updateLanguageHint();
renderFullHistory();