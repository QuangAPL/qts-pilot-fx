#!/usr/bin/env python3
"""HK-03 - PreToolUse (Edit, Write, NotebookEdit). LAB-06 06.6.6.

Enforces the write-scope matrix of LAB-06 06.4.3 by agent_type
(default: orchestrator) and always denies governed paths (06.8.3).
Fails closed on malformed input, unknown roles, and unresolvable paths.
"""
import os
import sys

sys.dont_write_bytecode = True  # keep .claude/hooks free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import factory_common as fc  # noqa: E402
except Exception as exc:  # fail closed even if onFailure is not honored
    sys.stderr.write("QuantumSky_Lab factory control: hook library unavailable (%s); blocked\n" % exc)
    sys.exit(2)

PATH_KEYS = ("file_path", "notebook_path", "path")


def main():
    data = fc.read_input()
    if data is None:
        fc.deny("malformed hook input (fail closed)")
    tool = data.get("tool_name") or ""
    role, known = fc.resolve_role(data)
    if not known:
        fc.deny("unknown agent_type '%s' (fail closed)" % role, data, tool_name=tool)

    root = fc.project_dir(data)
    if role in fc.REVIEW_ROLES:
        ok, why = fc.qa_context_valid(root, data.get("session_id"))
        if not ok:
            fc.deny(why + "; all tools are denied in this review session", data, tool_name=tool)

    tin = data.get("tool_input")
    if not isinstance(tin, dict):
        fc.deny("tool_input missing (fail closed)", data, tool_name=tool)
    target = next((tin[k] for k in PATH_KEYS if isinstance(tin.get(k), str) and tin.get(k)), None)
    if not target:
        fc.deny("no target path in tool_input (fail closed)", data, tool_name=tool)

    rel = fc.rel_path(target, root)
    if rel is None:
        fc.deny("'%s' is outside the project directory" % target, data, tool_name=tool)
    if fc.is_governed(rel):
        fc.deny("'%s' is a governed path; it changes only through a human-reviewed pull request (LAB-06 06.8.3)" % rel,
                data, tool_name=tool)
    if not fc.in_write_scope(role, rel):
        fc.deny("role '%s' may not write '%s' (write scope, LAB-06 06.4.3)" % (role, rel), data, tool_name=tool)

    new_content = tin.get("content") or tin.get("new_string") or tin.get("new_source") or ""
    if fc.is_approved_document(rel, root, new_content):
        fc.deny("'%s' is an approved document (or would be marked approved); approved specifications and "
                "architecture change only through a change request (SK-04)" % rel, data, tool_name=tool)

    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # fail closed (LAB-06 06.6.6)
        sys.stderr.write("QuantumSky_Lab factory control: hook error (%s); blocked\n" % exc)
        sys.exit(2)
