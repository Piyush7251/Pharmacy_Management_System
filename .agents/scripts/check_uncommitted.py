"""
Antigravity Stop Lifecycle Hook for TQM Pharm Enterprise.
Checks for uncommitted changes at the end of a completed turn and prompts the
agent once per turn to verify tests, commit with a Conventional Commit message,
and push to GitHub (origin main).
"""

import json
import os
import shutil
import subprocess
import sys


def _find_git() -> str:
    """Resolve a working Git executable on Windows/Unix."""
    preferred = r"C:\Program Files\Git\cmd\git.exe"
    if os.path.exists(preferred):
        return preferred
    fallback = shutil.which("git")
    return fallback or "git"


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return 0

    reason = payload.get("terminationReason", "")
    fully_idle = bool(payload.get("fullyIdle", True))
    continuation_active = bool(payload.get("continuationActive", False))

    # Fire at most once per completed non-errored user turn
    if reason != "NO_TOOL_CALL" or not fully_idle or continuation_active:
        print(json.dumps({"decision": "allow"}))
        return 0

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    git_exe = _find_git()

    try:
        proc = subprocess.run(
            [git_exe, "status", "--porcelain"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            print(
                json.dumps(
                    {
                        "decision": "continue",
                        "reason": (
                            "Auto-Commit Policy: Uncommitted workspace changes were detected after completing "
                            "this task. Verify tests pass, commit all intended feature changes with a clear "
                            'Conventional Commit message using "C:\\Program Files\\Git\\cmd\\git.exe", '
                            "and push to origin main before finishing."
                        ),
                    }
                )
            )
            return 0
    except Exception:
        pass

    print(json.dumps({"decision": "allow"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
