const analyzeButton = document.getElementById("analyzeButton");
const codeInput = document.getElementById("codeInput");
const languageSelect = document.getElementById("language");
const composerHint = document.getElementById("composerHint");
const addFileButton = document.getElementById("addFileButton");
const queuedFilesEl = document.getElementById("queuedFiles");
const chatFeed = document.getElementById("chatFeed");
const chatEmpty = document.getElementById("chatEmpty");
const clearHistoryButton = document.getElementById("clearHistoryButton");
const userMessageTemplate = document.getElementById("userMessageTemplate");
const botMessageTemplate = document.getElementById("botMessageTemplate");
 
const API_URL = "https://codeguardian-ai-backend-c1nz.onrender.com";
const HISTORY_KEY = "codeguardian_history_v1";
const MAX_HISTORY_ENTRIES = 50;
 
const LANGUAGE_LABELS = {
    python: "Python",
    java: "Java",
    javascript: "JavaScript",
    c: "C",
    cpp: "C++",
};
 
// In-memory copy of history, kept in sync with localStorage.
// Two kinds of entries:
//   { type: "analysis", timestamp, language, code, result, error }
//   { type: "explain", timestamp, question, reply, error, sourceIndex }
let history = loadHistory();
 
// Files queued up to send together as one batch (multi-file support).
// Each item: { language, code }
let queuedFiles = [];
 
 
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
 
function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : str;
    return div.innerHTML;
}
 
 
// ==========================================
// LANGUAGE HINT + PLACEHOLDER
// ==========================================
 
function updateLanguageHint() {
 
    const language = languageSelect.value;
 
    composerHint.textContent = `Analyzing as ${LANGUAGE_LABELS[language]}`;
 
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
        c:
`// Paste your C code here...
 
Example:
 
char password[] = "123456";
 
printf(password);
 
system("rm -rf /");`,
        cpp:
`// Paste your C++ code here...
 
Example:
 
std::string password = "123456";
 
std::cout << password;
 
system("rm -rf /");`,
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
 
    node.querySelector(".message-lang").textContent = LANGUAGE_LABELS[entry.language] || entry.language;
    node.querySelector(".message-time").textContent = new Date(entry.timestamp).toLocaleTimeString();
    node.querySelector(".message-code").textContent = entry.code;
 
    chatFeed.appendChild(node);
}
 
function buildExplainBox() {
    return `
        <div class="explain-box">
            <button type="button" class="explain-all-button">💬 Explain these results</button>
            <div class="ask-row">
                <input
                    type="text"
                    class="ask-input"
                    placeholder="Ask a question about this code..."
                />
                <button type="button" class="ask-button">Ask</button>
            </div>
        </div>
    `;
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
        bodyEl.innerHTML = `<p class="error-text">❌ ${escapeHtml(entry.error)}</p>`;
    } else if (entry.result) {
        const status = statusFromResult(entry.result);
        statusEl.textContent = `● ${status.text}`;
        statusEl.className = `message-status ${status.cls}`;
        bodyEl.innerHTML = buildResultBody(entry.result) + buildExplainBox();
    } else {
        statusEl.textContent = "● Scanning...";
        statusEl.className = "message-status status-scanning";
        bodyEl.innerHTML = `<p>🔍 Checking for security issues and risky code patterns…</p>`;
    }
 
    chatFeed.appendChild(node);
 
    return chatFeed.lastElementChild;
}
 
function renderQuestionMessage(entry) {
 
    const html = `
        <div class="message message-user message-question">
            <div class="message-avatar">🧑‍💻</div>
            <div class="message-bubble">
                <div class="message-meta">
                    <span class="message-time">${new Date(entry.timestamp).toLocaleTimeString()}</span>
                </div>
                <p class="message-text">${escapeHtml(entry.question)}</p>
            </div>
        </div>
    `;
 
    chatFeed.insertAdjacentHTML("beforeend", html);
}
 
function renderExplainReply(entry, historyIndex) {
 
    let statusText = "● Thinking...";
    let statusCls = "status-scanning";
    let bodyHtml = `<p>🧠 Thinking this through…</p>`;
 
    if (entry.error) {
        statusText = "● Explainer Offline";
        statusCls = "status-danger";
        bodyHtml = `<p class="error-text">❌ ${escapeHtml(entry.error)}</p>`;
    } else if (entry.reply) {
        statusText = "● AI Explanation";
        statusCls = "status-secure";
        bodyHtml = `<p class="message-text">${escapeHtml(entry.reply)}</p>`;
    }
 
    const html = `
        <div class="message message-bot message-explain-reply">
            <div class="message-avatar">🧠</div>
            <div class="message-bubble" data-history-index="${historyIndex}">
                <div class="message-meta">
                    <span class="message-status ${statusCls}">${statusText}</span>
                </div>
                <div class="message-body">${bodyHtml}</div>
            </div>
        </div>
    `;
 
    chatFeed.insertAdjacentHTML("beforeend", html);
 
    return chatFeed.lastElementChild;
}
 
function renderFullHistory() {
    chatFeed.querySelectorAll(".message").forEach((el) => el.remove());
 
    history.forEach((entry, index) => {
        if (entry.type === "explain") {
            renderQuestionMessage(entry);
            renderExplainReply(entry, index);
        } else {
            renderUserMessage(entry);
            renderBotMessage(entry, index);
        }
    });
 
    toggleEmptyState();
    scrollToBottom();
}
 
 
// ==========================================
// QUEUED FILES (multi-file batches)
// ==========================================
 
function renderQueuedFiles() {
 
    if (queuedFiles.length === 0) {
        queuedFilesEl.innerHTML = "";
        queuedFilesEl.classList.remove("has-files");
        return;
    }
 
    queuedFilesEl.classList.add("has-files");
 
    queuedFilesEl.innerHTML = queuedFiles.map((file, index) => `
        <span class="file-chip">
            File ${index + 1} · ${LANGUAGE_LABELS[file.language] || file.language}
            <button type="button" class="remove-file-chip" data-index="${index}">×</button>
        </span>
    `).join("");
}
 
addFileButton.addEventListener("click", () => {
 
    const code = codeInput.value;
 
    if (!code.trim()) {
        codeInput.focus();
        return;
    }
 
    queuedFiles.push({ language: languageSelect.value, code });
    codeInput.value = "";
    renderQueuedFiles();
});
 
queuedFilesEl.addEventListener("click", (event) => {
 
    if (!event.target.classList.contains("remove-file-chip")) {
        return;
    }
 
    const index = Number(event.target.dataset.index);
    queuedFiles.splice(index, 1);
    renderQueuedFiles();
});
 
 
// ==========================================
// SENDING A MESSAGE (ANALYZE)
// ==========================================
 
async function sendMessage(code, language) {
 
    const entry = {
        type: "analysis",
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
}
 
analyzeButton.addEventListener("click", async () => {
 
    const code = codeInput.value;
    const language = languageSelect.value;
 
    const filesToSend = [...queuedFiles];
 
    if (code.trim()) {
        filesToSend.push({ language, code });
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
 
    // Send one at a time so they appear in order, like separate
    // messages in the same conversation.
    for (const file of filesToSend) {
        await sendMessage(file.code, file.language);
    }
 
    analyzeButton.disabled = false;
    analyzeButton.innerHTML = `Send <span class="button-arrow">➜</span>`;
});
 
// Allow Ctrl/Cmd+Enter to send, like a chat app.
codeInput.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        analyzeButton.click();
    }
});
 
 
// ==========================================
// ASK / EXPLAIN (real AI, via the backend)
// ==========================================
 
async function askAboutEntry(triggerEl, question) {
 
    const bubble = triggerEl.closest(".message-bubble");
    const historyIndex = Number(bubble.dataset.historyIndex);
    const sourceEntry = history[historyIndex];
 
    if (!sourceEntry || !sourceEntry.result) {
        return;
    }
 
    const entry = {
        type: "explain",
        timestamp: Date.now(),
        question: question || "Explain these results in plain language",
        reply: null,
        error: null,
        sourceIndex: historyIndex,
    };
 
    history.push(entry);
    const newIndex = history.length - 1;
 
    renderQuestionMessage(entry);
    const replyEl = renderExplainReply(entry, newIndex);
    scrollToBottom();
 
    try {
 
        const response = await fetch(`${API_URL}/explain`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                code: sourceEntry.code,
                language: sourceEntry.language,
                issues: sourceEntry.result.issues || [],
                question: question || null,
            }),
        });
 
        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }
 
        const data = await response.json();
        entry.reply = data.reply;
 
    } catch (err) {
        console.error("Explain error:", err);
        entry.error = err.message;
    }
 
    saveHistory();
 
    const freshReplyEl = renderExplainReply(entry, newIndex);
    replyEl.replaceWith(freshReplyEl);
    scrollToBottom();
}
 
 
// ==========================================
// FIX BUTTON + EXPLAIN/ASK (delegated, works for history too)
// ==========================================
 
chatFeed.addEventListener("click", async (event) => {
 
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
 
        return;
    }
 
    if (event.target.classList.contains("explain-all-button")) {
        askAboutEntry(event.target, null);
        return;
    }
 
    if (event.target.classList.contains("ask-button")) {
 
        const bubble = event.target.closest(".message-bubble");
        const input = bubble.querySelector(".ask-input");
        const question = input.value.trim();
 
        if (!question) {
            input.focus();
            return;
        }
 
        input.value = "";
        askAboutEntry(event.target, question);
        return;
    }
});
 
chatFeed.addEventListener("keydown", (event) => {
 
    if (event.target.classList.contains("ask-input") && event.key === "Enter") {
        event.preventDefault();
        const bubble = event.target.closest(".message-bubble");
        bubble.querySelector(".ask-button").click();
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
 