const analyzeButton = document.getElementById("analyzeButton");
const codeInput = document.getElementById("codeInput");
const languageSelect = document.getElementById("language");
const results = document.getElementById("results");
const languageLabel = document.getElementById("languageLabel");
const statusBadge = document.getElementById("statusBadge");

const API_URL = "https://codeguardian-ai-backend-c1nz.onrender.com";


// ==========================================
// UPDATE LANGUAGE LABEL
// ==========================================

function updateLanguageLabel() {

    const language = languageSelect.value;

    if (language === "python") {
        languageLabel.textContent = "Python";
    }

    else if (language === "java") {
        languageLabel.textContent = "Java";
    }

    else if (language === "javascript") {
        languageLabel.textContent = "JavaScript";
    }

}


languageSelect.addEventListener(
    "change",
    updateLanguageLabel
);


// ==========================================
// ANALYZE CODE
// ==========================================

analyzeButton.addEventListener(
    "click",
    async () => {

        const code = codeInput.value;
        const language = languageSelect.value;


        // EMPTY CODE CHECK

        if (!code.trim()) {

            results.innerHTML = `
                <div class="empty-state">

                    <div class="empty-icon">
                        ⚠️
                    </div>

                    <h3>No code found</h3>

                    <p>
                        Please paste some code before running the analysis.
                    </p>

                </div>
            `;

            return;
        }


        // LOADING STATE

        analyzeButton.disabled = true;

        analyzeButton.innerHTML = `
            <span class="button-icon">🔄</span>
            Analyzing...
        `;


        statusBadge.textContent = "● Scanning";
        statusBadge.className = "status-badge scanning";


        results.innerHTML = `

            <div class="empty-state">

                <div class="empty-icon">
                    🔍
                </div>

                <h3>Scanning your code...</h3>

                <p>
                    CodeGuardian AI is checking for security issues
                    and risky code patterns.
                </p>

            </div>

        `;


        try {

            const response = await fetch(
                `${API_URL}/analyze`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        code: code,
                        language: language
                    })
                }
            );


            if (!response.ok) {

                throw new Error(
                    `Server error: ${response.status}`
                );

            }


            const data = await response.json();


            // SCORE COLOR

            let scoreClass = "good-score";

            if (data.code_quality_score < 50) {

                scoreClass = "bad-score";

            }

            else if (data.code_quality_score < 75) {

                scoreClass = "medium-score";

            }


            // RESULTS HEADER

            let output = `

                <div class="score ${scoreClass}">

                    ${data.code_quality_score}

                    <span>/100</span>

                </div>


                <div class="score-label">

                    Code Quality Score

                </div>


                <div class="issues-summary">

                    <strong>
                        ${data.issues_found}
                    </strong>

                    issue${data.issues_found === 1 ? "" : "s"}
                    detected

                </div>

            `;


            // NO ISSUES

            if (data.issues_found === 0) {

                output += `

                    <div class="no-issues">

                        <div class="success-icon">
                            🎉
                        </div>

                        <h3>
                            Your code looks good!
                        </h3>

                        <p>
                            No risky patterns were detected.
                        </p>

                    </div>

                `;

            }


            // SHOW ISSUES

            else {

                output += `
                    <div class="issues-list">
                `;


                data.issues.forEach(
                    (issue) => {

                        output += `

                            <div class="issue ${issue.severity.toLowerCase()}">

                                <div class="issue-header">

                                    <span class="issue-icon">
                                        ⚠️
                                    </span>

                                    <strong>
                                        ${issue.message}
                                    </strong>

                                </div>


                                <div class="severity-row">

                                    <span>
                                        Severity
                                    </span>

                                    <strong>
                                        ${issue.severity}
                                    </strong>

                                </div>


                                <p class="suggestion">

                                    💡

                                    <strong>
                                        Suggestion:
                                    </strong>

                                    ${
                                        issue.suggestion ||
                                        "No suggestion available."
                                    }

                                </p>


                                <button
                                    class="fix-button"
                                    data-issue-id="${issue.id}"
                                >

                                    ✨ Fix with AI

                                </button>

                            </div>

                        `;

                    }
                );


                output += `
                    </div>
                `;

            }


            results.innerHTML = output;


            // UPDATE STATUS

            if (data.issues_found === 0) {

                statusBadge.textContent = "● Secure";
                statusBadge.className =
                    "status-badge secure";

            }

            else {

                statusBadge.textContent =
                    `● ${data.issues_found} Issue${data.issues_found === 1 ? "" : "s"}`;

                statusBadge.className =
                    "status-badge warning";

            }


        }


        catch (error) {

            console.error(
                "Analysis error:",
                error
            );


            statusBadge.textContent =
                "● Error";

            statusBadge.className =
                "status-badge error";


            results.innerHTML = `

                <div class="empty-state">

                    <div class="empty-icon">
                        ❌
                    </div>

                    <h3>
                        Backend connection failed
                    </h3>

                    <p>
                        ${error.message}
                    </p>

                </div>

            `;

        }


        finally {

            analyzeButton.disabled = false;

            analyzeButton.innerHTML = `

                <span class="button-icon">
                    🤖
                </span>

                Analyze Code

            `;

        }

    }
);


// ==========================================
// FIX CODE
// ==========================================

results.addEventListener(
    "click",
    async (event) => {

        if (
            !event.target.classList.contains(
                "fix-button"
            )
        ) {
            return;
        }


        const fixButton = event.target;

        const issueId =
            fixButton.dataset.issueId;

        const code =
            codeInput.value;

        const language =
            languageSelect.value;


        // FIXING STATE

        fixButton.disabled = true;

        fixButton.innerHTML =
            "🔄 Fixing...";


        try {

            const response = await fetch(
                `${API_URL}/fix`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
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


            const data =
                await response.json();


            // PUT FIXED CODE BACK

            codeInput.value =
                data.fixed_code;


            // SUCCESS

            fixButton.innerHTML =
                "✅ Fixed!";


            // ANALYZE AGAIN

            setTimeout(
                () => {

                    analyzeButton.click();

                },
                700
            );


        }


        catch (error) {

            console.error(
                "Fix error:",
                error
            );


            fixButton.disabled = false;

            fixButton.innerHTML =
                "❌ Fix Failed";


            alert(
                "Could not fix the code: " +
                error.message
            );

        }

    }
);


// ==========================================
// INITIAL SETUP
// ==========================================

updateLanguageLabel();