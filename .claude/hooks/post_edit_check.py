#!/usr/bin/env python3
"""HK-04 - PostToolUse (Edit, Write). LAB-06 06.6.6. Advisory.

Runs the formatter and fast lint on the changed file and returns findings to
Claude as additional context. FCP 0.1 covers Python (Ruff); other stacks are
added as project settings or later FCP versions. Tools that are not installed
are skipped silently. No network access.
"""
import json
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True  # keep .claude/hooks free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factory_common as fc  # noqa: E402


def run(cmd, cwd):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=45)
        return p.returncode, (p.stdout + p.stderr).strip()
    except Exception as exc:
        return 1, str(exc)


def main():
    data = fc.read_input()
    if not data:
        sys.exit(0)
    tin = data.get("tool_input") or {}
    root = fc.project_dir(data)
    rel = fc.rel_path(tin.get("file_path") or "", root)
    if not rel or not rel.endswith(".py") or fc.is_governed(rel):
        sys.exit(0)

    findings = []
    ruff = shutil.which("ruff")
    if ruff:
        run([ruff, "format", "--quiet", rel], root)
        code, out = run([ruff, "check", "--quiet", rel], root)
        if code != 0 and out:
            findings.append("ruff check %s:\n%s" % (rel, out[:3000]))
    if findings:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": "Lint findings to fix before submitting (QG03-C05, QG04-C02):\n"
                                 + "\n\n".join(findings)}}))
    sys.exit(0)


if __name__ == "__main__":
    main()
