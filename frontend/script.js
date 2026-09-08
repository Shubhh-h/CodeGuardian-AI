const analyzeButton = document.getElementById("analyzeButton");
const codeInput = document.getElementById("codeInput");
const languageSelect = document.getElementById("language");
const results = document.getElementById("results");


analyzeButton.addEventListener("click", async () => {

    const code = codeInput.value;
    const language = languageSelect.value;


    // CHECK EMPTY CODE

    if (!code.trim()) {

        results.innerHTML = `
            <p style="color: #ff6b6b;">
                ⚠️ Please enter some code first.
            </p>
        `;

        return;
    }


    // LOADING STATE

    analyzeButton.disabled = true;

    analyzeButton.innerHTML = "🔄 Analyzing...";

    results.innerHTML = `
        <p>
            🔍 CodeGuardian is analyzing your code...
        </p>
    `;


    try {

        const response = await fetch(
            "https://codeguardian-ai-7r1b.onrender.com/analyze",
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


        let output = `

            <div class="score">

                ${data.code_quality_score}/100

            </div>


            <p>

                <strong>
                    Issues Found: ${data.issues_found}
                </strong>

            </p>


            <h3>Detected Issues</h3>

        `;


        // NO ISSUES

        if (data.issues_found === 0) {

            output += `

                <div class="no-issues">

                    🎉 No issues found!

                    <br>

                    Your code looks good.

                </div>

            `;

        }


        // DISPLAY ISSUES

        else {

            data.issues.forEach((issue) => {

                output += `

                    <div class="issue ${issue.severity.toLowerCase()}">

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

                            ${issue.suggestion}

                        </p>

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

            <p>

                ${error.message}

            </p>

        `;

    }


    // RESTORE BUTTON

    finally {

        analyzeButton.disabled = false;

        analyzeButton.innerHTML = "🤖 Analyze Code";

    }

});