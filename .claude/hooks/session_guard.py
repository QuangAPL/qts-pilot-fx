#!/usr/bin/env python3
"""HK-01 - SessionStart. LAB-06 06.6.6.

Records role, branch, head SHA, and FCP version in the audit log, and warns
when the session starts on a protected branch.

For independent-qa / security-reviewer (D5) it verifies that HEAD is detached
and equals the candidate SHA named by the task, and records the result in
.claude/logs/qa-context-<session_id>.json. HK-02 and HK-03 deny every tool
call in a review session unless that record says VALID and HEAD is unchanged.

The candidate SHA is taken from the environment variable FACTORY_CANDIDATE_SHA
or, if unset, from the file .evidence-out/candidate-sha written by the person
or workflow that prepared the QA clone.

SessionStart cannot block tool use, so this hook is advisory on its own.
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # keep .claude/hooks free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factory_common as fc  # noqa: E402


def candidate_sha(root):
    sha = os.environ.get("FACTORY_CANDIDATE_SHA", "").strip()
    if not sha:
        try:
            with open(os.path.join(root, ".evidence-out", "candidate-sha"), encoding="utf-8") as fh:
                sha = fh.read().strip()
        except OSError:
            sha = ""
    return sha.lower()


def emit(context):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}))


def main():
    data = fc.read_input() or {}
    root = fc.project_dir(data)
    role, known = fc.resolve_role(data)
    branch = fc.current_branch(root)
    head = fc.head_sha(root)
    notes = ["QuantumSky_Lab factory session: role=%s, branch=%s, head=%s, FCP=%s"
             % (role, branch or "(detached)", head[:12] or "?", fc.fcp_version(root))]

    if not known:
        notes.append("WARNING: unknown agent_type '%s'. Write and Bash tools will be denied (fail closed)." % role)
    if branch in fc.PROTECTED_BRANCHES:
        notes.append("WARNING: this session is on protected branch '%s'. Create a task branch "
                     "(ep-NNNN/task-NNNN-slug) before changing anything." % branch)

    if role in fc.REVIEW_ROLES:
        sha = candidate_sha(root)
        reason = ""
        if not re.fullmatch(r"[0-9a-f]{40}", sha or ""):
            reason = "candidate SHA not provided as a full 40-character SHA"
        elif branch:
            reason = "HEAD is on branch '%s', not detached at the candidate SHA" % branch
        elif head != sha:
            reason = "HEAD %s does not equal candidate SHA %s" % (head, sha)
        status = "QA_CONTEXT_INVALID" if reason else "VALID"
        record = {"status": status, "reason": reason, "role": role,
                  "candidate_sha": sha, "head_sha": head, "session_id": data.get("session_id")}
        try:
            path = fc.qa_context_path(root, data.get("session_id"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(record, fh)
        except OSError as exc:
            status, reason = "QA_CONTEXT_INVALID", "cannot record QA context: %s" % exc
        if status == "VALID":
            notes.append("Review context VALID: detached HEAD equals candidate SHA %s." % sha)
        else:
            notes.append("QA_CONTEXT_INVALID: %s. All tools are denied in this session. "
                         "Record the outcome INCONCLUSIVE and stop." % reason)
        fc.audit(data, event="SessionStart", decision=status, reason=reason or None)
    else:
        fc.audit(data, event="SessionStart", decision="start")

    emit(" ".join(notes))
    sys.exit(0)


if __name__ == "__main__":
    main()
