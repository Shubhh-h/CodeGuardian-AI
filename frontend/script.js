const analyzeButton = document.getElementById("analyzeButton");
const codeInput = document.getElementById("codeInput");
const languageSelect = document.getElementById("language");
const results = document.getElementById("results");

const API_URL = "https://codeguardian-ai-backend-c1nz.onrender.com";


// ==========================================
// ANALYZE CODE
// ==========================================

analyzeButton.addEventListener("click", async () => {

    const code = codeInput.value;
    const language = languageSelect.value;

    if (!code.trim()) {
        results.innerHTML = `
            <p style="color: #ff6b6b;">
                ⚠️ Please enter some code first.
            </p>
        `;
        return;
    }

    analyzeButton.disabled = true;
    analyzeButton.innerHTML = "🔄 Analyzing...";

    results.innerHTML = `
        <p>🔍 CodeGuardian is analyzing your code...</p>
    `;

    try {

        const response = await fetch(`${API_URL}/analyze`, {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                code: code,
                language: language
            })
        });

        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }

        const data = await response.json();

        let output = `
            <div class="score">
                ${data.code_quality_score}/100
            </div>

            <p>
                <strong>Issues Found: ${data.issues_found}</strong>
            </p>

            <h3>Detected Issues</h3>
        `;


        if (data.issues_found === 0) {

            output += `
                <div class="no-issues">
                    🎉 No issues found! Your code looks good.
                </div>
            `;

        } else {

            data.issues.forEach((issue) => {

    output += `
        <div class="issue ${issue.severity.toLowerCase()}">

            <p>
                ⚠️ <strong>${issue.message}</strong>
            </p>

            <p>
                Severity:
                <strong>${issue.severity}</strong>
            </p>

            <p class="suggestion">
                💡 <strong>Suggestion:</strong>
                ${issue.suggestion || "No suggestion available."}
            </p>

            <button
                class="fix-button"
                data-issue-id="${issue.id}"
            >
                ✨ Fix with AI
            </button>

        </div>
    `;
});
        }

        results.innerHTML = output;

    } catch (error) {

        console.error(error);

        results.innerHTML = `
            <p style="color: #ff6b6b;">
                ❌ Backend connection failed.
            </p>

            <p>${error.message}</p>
        `;

    } finally {

        analyzeButton.disabled = false;
        analyzeButton.innerHTML = "🤖 Analyze Code";
    }
});


// ==========================================
// FIX CODE
// ==========================================

results.addEventListener("click", async (event) => {

    if (!event.target.classList.contains("fix-button")) {
        return;
    }

    const fixButton = event.target;
    const issueId = fixButton.dataset.issueId;
    const code = codeInput.value;
    const language = languageSelect.value;

    fixButton.disabled = true;
    fixButton.innerHTML = "🔄 Fixing...";

    try {

        const response = await fetch(`${API_URL}/fix`, {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                code: code,
                language: language,
                issue_id: issueId
            })
        });

        if (!response.ok) {
            throw new Error(`Fix failed: ${response.status}`);
        }

        const data = await response.json();

        codeInput.value = data.fixed_code;

        fixButton.innerHTML = "✅ Fixed!";

        setTimeout(() => {
            analyzeButton.click();
        }, 700);

    } catch (error) {

        console.error(error);

        fixButton.disabled = false;
        fixButton.innerHTML = "❌ Fix Failed";

        alert("Could not fix the issue: " + error.message);
    }
});
// ==========================================
// FIX CODE BUTTON
// ==========================================

results.addEventListener("click", async (event) => {

    if (!event.target.classList.contains("fix-button")) {
        return;
    }

    const fixButton = event.target;

    const issueId = fixButton.dataset.issueId;

    const code = codeInput.value;
    const language = languageSelect.value;


    fixButton.disabled = true;
    fixButton.innerHTML = "🔄 Fixing...";


    try {

        const response = await fetch(
            "https://codeguardian-ai-backend-c1nz.onrender.com/fix",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    code: code,
                    language: language,
                    issue_id: issueId
                })
            }
        );


        if (!response.ok) {
            throw new Error(
                `Fix failed: ${response.status}`
            );
        }


        const data = await response.json();


        // PUT FIXED CODE BACK INTO EDITOR
        codeInput.value = data.fixed_code;


        // SHOW SUCCESS
        fixButton.innerHTML = "✅ Fixed!";


        // AUTOMATICALLY ANALYZE AGAIN
        setTimeout(() => {

            analyzeButton.click();

        }, 500);


    } catch (error) {

        console.error("Fix error:", error);

        fixButton.innerHTML = "❌ Fix Failed";

        alert(
            "Could not fix the code: " +
            error.message
        );

    }

});