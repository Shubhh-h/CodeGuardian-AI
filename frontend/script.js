const analyzeButton = document.getElementById("analyzeButton");
const codeInput = document.getElementById("codeInput");
const languageSelect = document.getElementById("language");
const composerHint = document.getElementById("composerHint");
const chatFeed = document.getElementById("chatFeed");
const chatEmpty = document.getElementById("chatEmpty");
const clearHistoryButton = document.getElementById("clearHistoryButton");
const userMessageTemplate = document.getElementById("userMessageTemplate");
const botMessageTemplate = document.getElementById("botMessageTemplate");
 
const API_URL = "https://codeguardian-ai-backend-c1nz.onrender.com";
const HISTORY_KEY = "codeguardian_history_v1";
const MAX_HISTORY_ENTRIES = 50;
 
// In-memory copy of history, kept in sync with localStorage.
// Each entry: { language, code, result: {...} | null, error: string | null }
let history = loadHistory();
 
 
// ==========================================
// LOCAL STORAGE HELPERS
// ==========================================
 
function loadHistory() {
    try {
        const raw = localStorage.getItem(HISTORY_KEY);
        return raw ? JSON.parse(raw) : [];
    } catch (err) {
        console.error("Could not read saved history:", err);
        return [];
    }
}
 
function saveHistory() {
    try {
        const trimmed = history.slice(-MAX_HISTORY_ENTRIES);
        localStorage.setItem(HISTORY_KEY, JSON.stringify(trimmed));
    } catch (err) {
        console.error("Could not save history:", err);
    }
}
 
 
// ==========================================
// LANGUAGE HINT + PLACEHOLDER
// ==========================================
 
function updateLanguageHint() {
 
    const language = languageSelect.value;
 
    const labels = {
        python: "Python",
        java: "Java",
        javascript: "JavaScript",
    };
 
    composerHint.textContent = `Analyzing as ${labels[language]}`;
 
    const placeholders = {
        python:
`# Paste your Python code here...
 
Example:
 
password = "123456"
 
print(password)
 
eval("2 + 2")`,
        java:
`// Paste your Java code here...
 
Example:
 
String password = "123456";
 
System.out.println(password);
 
Runtime.getRuntime().exec("command");`,
        javascript:
`// Paste your JavaScript code here...
 
Example:
 
const password = "123456";
 
console.log(password);
 
eval("2 + 2");`,
    };
 
    codeInput.placeholder = placeholders[language];
}
 
languageSelect.addEventListener("change", updateLanguageHint);
 
 
// ==========================================
// RENDERING MESSAGES
// ==========================================
 
function toggleEmptyState() {
    chatEmpty.style.display = history.length === 0 ? "flex" : "none";
}
 
function scrollToBottom() {
    chatFeed.scrollTop = chatFeed.scrollHeight;
}
 
function renderUserMessage(entry) {
 
    const node = userMessageTemplate.content.cloneNode(true);
 
    const labels = { python: "Python", java: "Java", javascript: "JavaScript" };
 
    node.querySelector(".message-lang").textContent = labels[entry.language] || entry.language;
    node.querySelector(".message-time").textContent = new Date(entry.timestamp).toLocaleTimeString();
    node.querySelector(".message-code").textContent = entry.code;
 
    chatFeed.appendChild(node);
}
 
function buildResultBody(result) {
 
    let scoreClass = "good-score";
 
    if (result.code_quality_score < 50) {
        scoreClass = "bad-score";
    } else if (result.code_quality_score < 75) {
        scoreClass = "medium-score";
    }
 
    let html = `
        <div class="score ${scoreClass}">
            ${result.code_quality_score}<span>/100</span>
        </div>
        <div class="score-label">Code Quality Score</div>
        <div class="issues-summary">
            <strong>${result.issues_found}</strong>
            issue${result.issues_found === 1 ? "" : "s"} detected
        </div>
    `;
 
    if (result.issues_found === 0) {
        html += `
            <div class="no-issues">
                <h3>🎉 Your code looks good!</h3>
                <p>No risky patterns were detected.</p>
            </div>
        `;
        return html;
    }
 
    html += `<div class="issues-list">`;
 
    result.issues.forEach((issue) => {
        html += `
            <div class="issue ${issue.severity.toLowerCase()}">
                <p>⚠️ <strong>${issue.message}</strong></p>
                <p>Severity: <strong>${issue.severity}</strong></p>
                <p class="suggestion">💡 <strong>Suggestion:</strong> ${issue.suggestion || "No suggestion available."}</p>
                <button class="fix-button" data-issue-id="${issue.id}">✨ Fix with AI</button>
            </div>
        `;
    });
 
    html += `</div>`;
 
    return html;
}
 
function statusFromResult(result) {
    if (result.issues_found === 0) {
        return { text: "Secure", cls: "status-secure" };
    }
    return {
        text: `${result.issues_found} Issue${result.issues_found === 1 ? "" : "s"} Found`,
        cls: "status-danger",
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
        bodyEl.innerHTML = `<p class="error-text">❌ ${entry.error}</p>`;
    } else if (entry.result) {
        const status = statusFromResult(entry.result);
        statusEl.textContent = `● ${status.text}`;
        statusEl.className = `message-status ${status.cls}`;
        bodyEl.innerHTML = buildResultBody(entry.result);
    } else {
        statusEl.textContent = "● Scanning...";
        statusEl.className = "message-status status-scanning";
        bodyEl.innerHTML = `<p>🔍 Checking for security issues and risky code patterns…</p>`;
    }
 
    chatFeed.appendChild(node);
 
    return chatFeed.lastElementChild;
}
 
function renderFullHistory() {
    chatFeed.querySelectorAll(".message").forEach((el) => el.remove());
 
    history.forEach((entry, index) => {
        renderUserMessage(entry);
        renderBotMessage(entry, index);
    });
 
    toggleEmptyState();
    scrollToBottom();
}
 
 
// ==========================================
// SENDING A MESSAGE (ANALYZE)
// ==========================================
 
async function sendMessage(code, language) {
 
    const entry = {
        timestamp: Date.now(),
        language,
        code,
        result: null,
        error: null,
    };
 
    history.push(entry);
    const historyIndex = history.length - 1;
 
    renderUserMessage(entry);
    const botEl = renderBotMessage(entry, historyIndex);
    toggleEmptyState();
    scrollToBottom();
 
    analyzeButton.disabled = true;
    analyzeButton.textContent = "Sending...";
 
    try {
 
        const response = await fetch(`${API_URL}/analyze`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ code, language }),
        });
 
        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }
 
        const data = await response.json();
        entry.result = data;
 
    } catch (err) {
        console.error("Analysis error:", err);
        entry.error = err.message;
    }
 
    saveHistory();
 
    // Re-render just this bot bubble in place.
    const freshBotEl = renderBotMessage(entry, historyIndex);
    botEl.replaceWith(freshBotEl);
 
    scrollToBottom();
 
    analyzeButton.disabled = false;
    analyzeButton.innerHTML = `Send <span class="button-arrow">➜</span>`;
}
 
analyzeButton.addEventListener("click", () => {
 
    const code = codeInput.value;
    const language = languageSelect.value;
 
    if (!code.trim()) {
        codeInput.focus();
        return;
    }
 
    codeInput.value = "";
    sendMessage(code, language);
});
 
// Allow Ctrl/Cmd+Enter to send, like a chat app.
codeInput.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        analyzeButton.click();
    }
});
 
 
// ==========================================
// FIX BUTTON (delegated, works for history too)
// ==========================================
 
chatFeed.addEventListener("click", async (event) => {
 
    if (!event.target.classList.contains("fix-button")) {
        return;
    }
 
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
 
        const response = await fetch(`${API_URL}/fix`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                code: sourceEntry.code,
                language: sourceEntry.language,
                issue_id: issueId,
            }),
        });
 
        if (!response.ok) {
            throw new Error(`Fix failed: ${response.status}`);
        }
 
        const data = await response.json();
 
        fixButton.textContent = "✅ Fixed!";
 
        // Send the fixed code as a brand new chat message, like the
        // person pasted the corrected version back in.
        setTimeout(() => {
            sendMessage(data.fixed_code, sourceEntry.language);
        }, 400);
 
    } catch (err) {
        console.error("Fix error:", err);
        fixButton.disabled = false;
        fixButton.textContent = "❌ Fix Failed";
        alert("Could not fix the code: " + err.message);
    }
});
 
 
// ==========================================
// CLEAR HISTORY
// ==========================================
 
clearHistoryButton.addEventListener("click", () => {
 
    if (history.length === 0) {
        return;
    }
 
    const confirmed = confirm("Clear the whole conversation? This can't be undone.");
 
    if (!confirmed) {
        return;
    }
 
    history = [];
    saveHistory();
    renderFullHistory();
});
 
 
// ==========================================
// INITIAL SETUP
// ==========================================
 
updateLanguageHint();
renderFullHistory();
 