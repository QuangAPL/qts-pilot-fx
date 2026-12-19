#!/usr/bin/env python3
"""HK-05 - SubagentStop. LAB-06 06.6.6. Advisory.

developer:       the Self-Test Report for the current task exists with the four
                 mandatory sections (LAB-06 06.13.4).
independent-qa:  an evidence manifest and QA verdict exist in .evidence-out/.

Missing items are returned so the agent continues. Mandatory enforcement is
factory/self-test and factory/qa-decision (LAB-07, Layer B).
"""
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # keep .claude/hooks free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factory_common as fc  # noqa: E402

SECTIONS = ("SIZE", "CLEANUP", "HAPPY PATH", "EDGE CASES")
BRANCH = re.compile(r"^ep-([0-9]{4})/task-([0-9]{4})-[a-z0-9-]+$")


def sections(text):
    found, current = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            current = m.group(1).strip().upper()
            found[current] = []
        elif current:
            found[current].append(line)
    return {k: "\n".join(v).strip() for k, v in found.items()}


def check_developer(root):
    branch = fc.current_branch(root)
    m = BRANCH.match(branch or "")
    if not m:
        return ["the branch '%s' does not follow A-01 (ep-NNNN/task-NNNN-slug)" % branch]
    task = "TASK-" + m.group(2)
    reports = glob.glob(os.path.join(root, "docs", "selftest", "*", task + ".md"))
    if not reports:
        return ["Self-Test Report docs/selftest/<EP-ID>/%s.md is missing (SK-07)" % task]
    with open(reports[0], encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    missing = []
    if not re.search(r"^Commit:\s*[0-9a-f]{40}\s*$", text, re.M):
        missing.append("Self-Test Report has no 'Commit: <full SHA>' line")
    sec = sections(text)
    for name in SECTIONS:
        if not sec.get(name):
            missing.append("Self-Test Report section '## %s' is missing or empty" % name)
    for name in ("HAPPY PATH", "EDGE CASES"):
        if sec.get(name) and not re.search(r"```|\|\s*[^|]+\|\s*`?[^|]+`?\s*\|", sec[name]):
            missing.append("section '## %s' has no executed command with observed result" % name)
    return missing


def check_qa(root):
    missing = []
    if not glob.glob(os.path.join(root, ".evidence-out", "**", "manifest.yaml"), recursive=True):
        missing.append("evidence manifest .evidence-out/.../manifest.yaml is missing (SK-11)")
    if not glob.glob(os.path.join(root, ".evidence-out", "**", "qa-verdict.json"), recursive=True):
        missing.append("QA verdict .evidence-out/.../qa-verdict.json is missing (SK-10)")
    return missing


def main():
    data = fc.read_input()
    if not data or data.get("stop_hook_active"):
        sys.exit(0)
    role, _ = fc.resolve_role(data)
    root = fc.project_dir(data)
    if role == "developer":
        missing = check_developer(root)
    elif role == "independent-qa":
        missing = check_qa(root)
    else:
        sys.exit(0)
    fc.audit(data, event="SubagentStop", decision="incomplete" if missing else "complete",
             reason="; ".join(missing) or None)
    if missing:
        print(json.dumps({"decision": "block",
                          "reason": "Deliverable incomplete: " + "; ".join(missing) + "."}))
    sys.exit(0)


if __name__ == "__main__":
    main()
