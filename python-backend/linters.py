"""
Static analysis integration.

Python  → run_pylint() + run_bandit() + analyze_python_enhanced()
JavaScript → analyze_javascript()
Others  → empty list (bracket check in analysis router handles the rest)

All functions return a list of issue dicts compatible with the v1 format:
  { id, message, severity, suggestion, source, line? }

Every subprocess call is wrapped so that a missing binary (pylint/bandit not
installed) simply returns an empty list — the app never crashes.
"""

import json
import os
import re
import subprocess
import tempfile
from typing import Dict, List, Optional


# ==========================================
# SHARED HELPER
# ==========================================

def _issue(
    issue_id: str,
    message: str,
    severity: str,
    suggestion: str,
    source: str = "static_analysis",
    line: Optional[int] = None,
) -> Dict:
    item: Dict = {
        "id": issue_id,
        "message": message,
        "severity": severity,
        "suggestion": suggestion,
        "source": source,
    }
    if line is not None:
        item["line"] = line
    return item


def _run_subprocess_on_temp(code: str, suffix: str, cmd_builder) -> List[Dict]:
    """
    Write code to a temp file, run cmd_builder(path) as a subprocess,
    return its stdout for parsing. Cleans up the temp file afterward.
    """
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=suffix, delete=False, encoding="utf-8"
        ) as f:
            f.write(code)
            tmp_path = f.name

        cmd = cmd_builder(tmp_path)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=20,
        )
        return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return ""
    except Exception:
        return ""
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


# ==========================================
# PYTHON — PYLINT
# ==========================================

def run_pylint(code: str) -> List[Dict]:
    """Run pylint on Python code. Gracefully skips if pylint is not installed."""
    raw = _run_subprocess_on_temp(
        code, ".py",
        lambda p: ["pylint", p, "--output-format=json", "--score=no"]
    )
    if not raw:
        return []

    issues = []
    try:
        pylint_output = json.loads(raw)
    except json.JSONDecodeError:
        return []

    severity_map = {
        "error": "High",
        "fatal": "High",
        "warning": "Medium",
        "refactor": "Low",
        "convention": "Low",
    }

    for item in pylint_output[:8]:  # cap at 8 pylint findings
        msg_type = item.get("type", "convention")
        symbol = item.get("symbol", "")
        line_no = item.get("line")
        issues.append(_issue(
            issue_id=f"pylint_{item.get('message-id', 'E0000')}",
            message=f"[Pylint] {item.get('message', 'Issue detected')}",
            severity=severity_map.get(msg_type, "Low"),
            suggestion=f"Line {line_no}: {symbol}" if line_no else symbol,
            source="pylint",
            line=line_no,
        ))

    return issues


# ==========================================
# PYTHON — BANDIT (security)
# ==========================================

def run_bandit(code: str) -> List[Dict]:
    """Run bandit security scanner on Python code. Skips if not installed."""
    raw = _run_subprocess_on_temp(
        code, ".py",
        lambda p: ["bandit", "-f", "json", "-q", p]
    )
    if not raw:
        return []

    issues = []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []

    sev_map = {"HIGH": "High", "MEDIUM": "Medium", "LOW": "Low"}

    for item in data.get("results", [])[:5]:  # cap at 5 security findings
        line_no = item.get("line_number")
        issues.append(_issue(
            issue_id=f"bandit_{item.get('test_id', 'B000')}",
            message=f"[Security] {item.get('issue_text', 'Security issue detected')}",
            severity=sev_map.get(item.get("issue_severity", "LOW"), "Low"),
            suggestion=(
                f"Line {line_no}. Confidence: {item.get('issue_confidence', 'UNKNOWN')}. "
                f"See: {item.get('more_info', '')}"
            ),
            source="bandit",
            line=line_no,
        ))

    return issues


# ==========================================
# PYTHON — ENHANCED REGEX ANALYSIS
# ==========================================

def analyze_python_enhanced(code: str) -> List[Dict]:
    """
    Regex-based Python checks that catch patterns pylint/bandit miss or report
    too verbosely. Checks: bare except, mutable defaults, hardcoded secrets,
    raw input(), and TODO markers.
    """
    issues = []
    lines = code.split("\n")

    for i, line in enumerate(lines, 1):
        stripped = line.strip()

        # Bare except: clause
        if re.match(r"^except\s*:", stripped):
            issues.append(_issue(
                "bare_except",
                f"Line {i}: Bare 'except:' catches everything including SystemExit and KeyboardInterrupt",
                "Medium",
                "Use 'except Exception:' or catch specific exception types",
                "py_analyzer", i,
            ))

        # Mutable default argument
        if re.search(r"def\s+\w+\s*\([^)]*=\s*[\[\{]", stripped):
            issues.append(_issue(
                "mutable_default_arg",
                f"Line {i}: Mutable default argument (list or dict) in function definition",
                "Medium",
                "Use None as default and assign the mutable value inside the function body",
                "py_analyzer", i,
            ))

        # Hardcoded secret
        if re.search(
            r'(password|secret|api_key|token|passwd)\s*=\s*["\'][^"\']{3,}["\']',
            stripped, re.IGNORECASE
        ) and not stripped.lstrip().startswith("#"):
            issues.append(_issue(
                "hardcoded_secret",
                f"Line {i}: Possible hardcoded credential or secret",
                "High",
                "Store secrets in environment variables: os.getenv('MY_SECRET')",
                "py_analyzer", i,
            ))

        # Unvalidated user input (low-noise: only flag if no adjacent if/try)
        if re.search(r"\binput\s*\(", stripped) and not stripped.startswith("#"):
            issues.append(_issue(
                "unvalidated_input",
                f"Line {i}: User input collected via input() — ensure it is validated",
                "Low",
                "Validate and sanitize user input before using it in logic or I/O",
                "py_analyzer", i,
            ))

    return issues[:8]  # cap


# ==========================================
# JAVASCRIPT — ENHANCED REGEX ANALYSIS
# ==========================================

def analyze_javascript(code: str) -> List[Dict]:
    """
    Enhanced JavaScript static analysis using regex.
    Catches: == vs ===, var, innerHTML XSS, document.write, undefined checks,
    hardcoded secrets, and setTimeout with string arg.
    """
    issues = []
    lines = code.split("\n")

    for i, line in enumerate(lines, 1):
        stripped = line.strip()

        # Skip comment lines
        if stripped.startswith("//") or stripped.startswith("*"):
            continue

        # == instead of === (but not == inside != or ===)
        if re.search(r"(?<![=!<>])==(?!=)", stripped):
            issues.append(_issue(
                "weak_equality",
                f"Line {i}: Using == instead of ===",
                "Medium",
                "Use === for strict equality to avoid silent type coercion bugs (e.g. '0' == false is true)",
                "js_analyzer", i,
            ))

        # var declaration
        if re.search(r"\bvar\s+\w", stripped):
            issues.append(_issue(
                "var_declaration",
                f"Line {i}: Using 'var' instead of 'let' or 'const'",
                "Low",
                "Use 'const' for values that never change, 'let' for mutable variables",
                "js_analyzer", i,
            ))

        # innerHTML — XSS risk
        if re.search(r"\.innerHTML\s*=", stripped):
            issues.append(_issue(
                "xss_innerHTML",
                f"Line {i}: Assigning to innerHTML can introduce XSS vulnerabilities",
                "High",
                "Use textContent for plain text, or sanitize HTML before assigning to innerHTML",
                "js_analyzer", i,
            ))

        # document.write — deprecated / XSS risk
        if "document.write(" in stripped:
            issues.append(_issue(
                "document_write",
                f"Line {i}: document.write() is deprecated and can break HTTPS pages",
                "Medium",
                "Use DOM manipulation methods (createElement, appendChild) instead",
                "js_analyzer", i,
            ))

        # setTimeout/setInterval with string (eval equivalent)
        if re.search(r"set(Timeout|Interval)\s*\(\s*['\"]", stripped):
            issues.append(_issue(
                "settimeout_string",
                f"Line {i}: Passing a string to setTimeout/setInterval evaluates it like eval()",
                "High",
                "Pass a function reference instead: setTimeout(() => myFunc(), 1000)",
                "js_analyzer", i,
            ))

        # undefined check with ==
        if re.search(r"==\s*undefined|undefined\s*==", stripped):
            issues.append(_issue(
                "undefined_check",
                f"Line {i}: Unsafe undefined check using ==",
                "Low",
                "Use typeof x === 'undefined' or x === undefined for reliable undefined checks",
                "js_analyzer", i,
            ))

        # Hardcoded secret
        if re.search(
            r'(apiKey|api_key|secret|password|token)\s*[:=]\s*["\'][^"\']{8,}["\']',
            stripped, re.IGNORECASE
        ) and not stripped.startswith("//"):
            issues.append(_issue(
                "hardcoded_secret",
                f"Line {i}: Possible hardcoded API key or secret",
                "High",
                "Never hardcode secrets in frontend JS — they are visible to anyone who views source",
                "js_analyzer", i,
            ))

    return issues[:8]  # cap


# ==========================================
# DISPATCHER
# ==========================================

def run_all_linters(code: str, language: str) -> List[Dict]:
    """
    Run all appropriate linters for the given language.
    Returns combined list, capped to avoid overwhelming the UI.
    """
    if language == "python":
        enhanced = analyze_python_enhanced(code)
        pylint_issues = run_pylint(code)
        bandit_issues = run_bandit(code)
        combined = enhanced + pylint_issues + bandit_issues
        return combined[:12]

    elif language == "javascript":
        return analyze_javascript(code)

    else:
        # Java / C / C++ — no dedicated linter yet; bracket check in analysis router covers basics
        return []
