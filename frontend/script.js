const analyzeButton =
    document.getElementById("analyzeButton");

const codeInput =
    document.getElementById("codeInput");

const languageSelect =
    document.getElementById("language");

const languageLabel =
    document.getElementById("languageLabel");

const results =
    document.getElementById("results");

const statusBadge =
    document.getElementById("statusBadge");

const resizeDivider =
    document.getElementById("resizeDivider");

const appMain =
    document.getElementById("appMain");


const API_URL =
    "https://codeguardian-ai-backend-c1nz.onrender.com";


// ==========================================
// LANGUAGE LABEL
// ==========================================

function updateLanguageLabel() {

    const language =
        languageSelect.value;

    if (language === "python") {

        languageLabel.textContent =
            "Python";

        codeInput.placeholder =
`# Paste your Python code here...

Example:

password = "123456"

print(password)

eval("2 + 2")`;

    }

    else if (language === "java") {

        languageLabel.textContent =
            "Java";

        codeInput.placeholder =
`// Paste your Java code here...

Example:

String password = "123456";

System.out.println(password);

Runtime.getRuntime().exec("command");`;

    }

    else if (language === "javascript") {

        languageLabel.textContent =
            "JavaScript";

        codeInput.placeholder =
`// Paste your JavaScript code here...

Example:

const password = "123456";

console.log(password);

eval("2 + 2");`;

    }

}


languageSelect.addEventListener(
    "change",
    updateLanguageLabel
);


// ==========================================
// STATUS BADGE
// ==========================================

function setStatus(
    text,
    type = "ready"
) {

    statusBadge.textContent =
        `● ${text}`;

    statusBadge.className =
        `status-badge ${type}`;

}


// ==========================================
// ANALYZE CODE
// ==========================================

analyzeButton.addEventListener(
    "click",
    async () => {

        const code =
            codeInput.value;

        const language =
            languageSelect.value;


        // EMPTY CODE

        if (!code.trim()) {

            results.innerHTML = `

                <div class="empty-state">

                    <div class="empty-icon">
                        ⚠️
                    </div>

                    <h3>
                        No code found
                    </h3>

                    <p>
                        Please paste some code before
                        running the analysis.
                    </p>

                </div>

            `;

            setStatus(
                "Waiting for code",
                "warning"
            );

            return;

        }


        // LOADING

        analyzeButton.disabled =
            true;

        analyzeButton.innerHTML = `
            <span class="button-icon">
                🔄
            </span>

            Analyzing...
        `;


        setStatus(
            "Scanning...",
            "scanning"
        );


        results.innerHTML = `

            <div class="empty-state">

                <div class="empty-icon">
                    🔍
                </div>

                <h3>
                    Scanning your code...
                </h3>

                <p>
                    CodeGuardian AI is checking
                    for security issues and
                    risky code patterns.
                </p>

            </div>

        `;


        try {

            const response =
                await fetch(
                    `${API_URL}/analyze`,
                    {

                        method:
                            "POST",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body:
                            JSON.stringify({

                                code:
                                    code,

                                language:
                                    language

                            })

                    }
                );


            if (!response.ok) {

                throw new Error(
                    `Server error: ${response.status}`
                );

            }


            const data =
                await response.json();


            // SCORE CLASS

            let scoreClass =
                "good-score";


            if (
                data.code_quality_score < 50
            ) {

                scoreClass =
                    "bad-score";

            }

            else if (
                data.code_quality_score < 75
            ) {

                scoreClass =
                    "medium-score";

            }


            // OUTPUT

            let output = `

                <div class="score ${scoreClass}">

                    ${data.code_quality_score}

                    <span>
                        /100
                    </span>

                </div>


                <div class="score-label">
                    Code Quality Score
                </div>


                <div class="issues-summary">

                    <strong>
                        ${data.issues_found}
                    </strong>

                    issue${
                        data.issues_found === 1
                            ? ""
                            : "s"
                    }

                    detected

                </div>

            `;


            // NO ISSUES

            if (
                data.issues_found === 0
            ) {

                output += `

                    <div class="no-issues">

                        <h3>
                            🎉 Your code looks good!
                        </h3>

                        <p>
                            No risky patterns were detected.
                        </p>

                    </div>

                `;

            }


            // ISSUES

            else {

                output += `
                    <div class="issues-list">
                `;


                data.issues.forEach(
                    (issue) => {

                        output += `

                            <div
                                class="issue
                                ${issue.severity.toLowerCase()}"
                            >

                                <p>

                                    ⚠️

                                    <strong>
                                        ${issue.message}
                                    </strong>

                                </p>


                                <p>

                                    Severity:

                                    <strong>
                                        ${issue.severity}
                                    </strong>

                                </p>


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


            results.innerHTML =
                output;


            // UPDATE STATUS

            if (
                data.issues_found === 0
            ) {

                setStatus(
                    "Secure",
                    "secure"
                );

            }

            else {

                setStatus(
                    `${data.issues_found} Issue${
                        data.issues_found === 1
                            ? ""
                            : "s"
                    } Found`,
                    "danger"
                );

            }

        }


        catch (error) {

            console.error(
                "Analysis error:",
                error
            );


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


            setStatus(
                "Backend Offline",
                "danger"
            );

        }


        finally {

            analyzeButton.disabled =
                false;


            analyzeButton.innerHTML = `

                <span class="button-icon">
                    🤖
                </span>

                Analyze Code

                <span class="button-arrow">
                    →
                </span>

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


        const fixButton =
            event.target;


        const issueId =
            fixButton.dataset.issueId;


        const code =
            codeInput.value;


        const language =
            languageSelect.value;


        fixButton.disabled =
            true;


        fixButton.innerHTML =
            "🔄 Fixing...";


        try {

            const response =
                await fetch(
                    `${API_URL}/fix`,
                    {

                        method:
                            "POST",

                        headers: {

                            "Content-Type":
                                "application/json"

                        },

                        body:
                            JSON.stringify({

                                code:
                                    code,

                                language:
                                    language,

                                issue_id:
                                    issueId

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


            // UPDATE CODE

            codeInput.value =
                data.fixed_code;


            // SUCCESS

            fixButton.innerHTML =
                "✅ Fixed!";


            // RE-ANALYZE

            setTimeout(
                () => {

                    analyzeButton.click();

                },
                600
            );

        }


        catch (error) {

            console.error(
                "Fix error:",
                error
            );


            fixButton.disabled =
                false;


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
// DRAGGABLE PANEL DIVIDER
// ==========================================

let isResizing =
    false;


resizeDivider.addEventListener(
    "mousedown",
    () => {

        isResizing =
            true;


        document.body.style.cursor =
            "col-resize";


        document.body.style.userSelect =
            "none";


        resizeDivider.classList.add(
            "active"
        );

    }
);


document.addEventListener(
    "mousemove",
    (event) => {

        if (!isResizing) {

            return;

        }


        const mainRect =
            appMain.getBoundingClientRect();


        const dividerWidth =
            10;


        const minPanelWidth =
            350;


        let newEditorWidth =
            event.clientX -
            mainRect.left;


        const maxEditorWidth =
            mainRect.width -
            minPanelWidth -
            dividerWidth;


        newEditorWidth =
            Math.max(
                minPanelWidth,

                Math.min(
                    newEditorWidth,
                    maxEditorWidth
                )
            );


        appMain.style.gridTemplateColumns =
            `${newEditorWidth}px ${dividerWidth}px 1fr`;

    }
);


document.addEventListener(
    "mouseup",
    () => {

        if (!isResizing) {

            return;

        }


        isResizing =
            false;


        document.body.style.cursor =
            "";


        document.body.style.userSelect =
            "";


        resizeDivider.classList.remove(
            "active"
        );

    }
);


// ==========================================
// INITIAL SETUP
// ==========================================

updateLanguageLabel();

setStatus(
    "Ready",
    "ready"
);