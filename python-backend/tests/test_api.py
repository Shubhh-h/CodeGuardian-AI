import os
import sys

# Support UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_full_pipeline():
    # 1. Health check
    res = client.get("/health")
    assert res.status_code == 200
    print("[PASS] Health check passed:", res.json())

    # 2. Auth - Register & Login
    reg_res = client.post("/auth/register", json={
        "email": "demo_user@codeguardian.ai",
        "full_name": "Demo Dev",
        "password": "securepassword123"
    })
    assert reg_res.status_code in (201, 409)
    if reg_res.status_code == 409:
        # Already registered, log in
        login_res = client.post("/auth/login", json={
            "email": "demo_user@codeguardian.ai",
            "password": "securepassword123"
        })
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
    else:
        token = reg_res.json()["access_token"]
    print("[PASS] Auth (JWT) verified successfully.")

    # 3. Analyze - Python Code with Security & Style Issues
    code_snippet = (
        "def compute_total(items=[]):\n"
        "    password = 'hardcoded_secret_123'\n"
        "    print(password)\n"
        "    try:\n"
        "        val = eval('2 + 2')\n"
        "    except:\n"
        "        pass\n"
        "    return val\n"
    )
    analyze_res = client.post(
        "/analyze",
        json={"code": code_snippet, "language": "python", "mode": "interview"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert analyze_res.status_code == 200
    data = analyze_res.json()
    print(f"[PASS] Analysis completed. Score: {data['code_quality_score']}/100, Core issues: {len(data['issues'])}, Linter issues: {len(data['linter_issues'])}")
    assert len(data["linter_issues"]) > 0 or len(data["issues"]) > 0

    # 4. Explain Endpoint
    explain_res = client.post(
        "/explain",
        json={
            "code": code_snippet,
            "language": "python",
            "issues": data["issues"] + data["linter_issues"],
            "question": "How do I fix the eval and hardcoded password?",
            "mode": "senior"
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert explain_res.status_code == 200
    print("[PASS] Explanation endpoint verified.")

    # 5. Fix Endpoint
    fix_res = client.post(
        "/fix",
        json={"code": code_snippet, "language": "python", "issue_id": "debug_print"}
    )
    assert fix_res.status_code == 200
    assert "print(" not in fix_res.json()["fixed_code"]
    print("[PASS] Auto-fix endpoint verified.")

    # 6. Dashboard Stats
    dash_res = client.get("/dashboard/stats", headers={"Authorization": f"Bearer {token}"})
    assert dash_res.status_code == 200
    stats = dash_res.json()
    assert stats["total_submissions"] >= 1
    print(f"[PASS] Dashboard stats aggregated: Total Submissions = {stats['total_submissions']}, Avg Score = {stats['avg_score']}")

    # 7. GitHub Webhook Ping
    hook_res = client.post(
        "/github/webhook",
        json={"zen": "Non-blocking is better than blocking."},
        headers={"X-GitHub-Event": "ping"}
    )
    assert hook_res.status_code == 200
    print("[PASS] GitHub webhook ping verified.")

    print("\n==============================================")
    print("ALL V2 CODEGUARDIAN INTEGRATION TESTS PASSED!")
    print("==============================================")

if __name__ == "__main__":
    test_full_pipeline()
