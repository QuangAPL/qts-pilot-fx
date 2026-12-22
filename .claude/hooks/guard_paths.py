#!/usr/bin/env python3
"""HK-03 - PreToolUse (Edit, MultiEdit, Write, NotebookEdit). LAB-06 06.6.6.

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



TOOL_KEYS = {
    # tool -> (path key, keys allowed in tool_input); anything else fails closed (SEC-FCP-0.2.1 V-07)
    "Write": ("file_path", {"file_path", "content"}),
    "Edit": ("file_path", {"file_path", "old_string", "new_string", "replace_all"}),
    "MultiEdit": ("file_path", {"file_path", "edits"}),
    "NotebookEdit": ("notebook_path", {"notebook_path", "new_source", "cell_id", "cell_type", "edit_mode",
                                       "cell_number"}),
}


def resulting_content(root, rel, tool, tin):
    """The exact text the file will hold after this call, or None if it cannot be determined
    (an old_string that does not occur exactly; NotebookEdit). SEC-FCP-0.2.1 U-02, V-04."""
    if tool == "Write":
        return tin.get("content") if isinstance(tin.get("content"), str) else None
    if tool not in ("Edit", "MultiEdit"):
        return None
    try:
        with open(os.path.join(root, rel), encoding="utf-8", errors="strict", newline="") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError):
        return None
    edits = tin.get("edits") if tool == "MultiEdit" else [tin]
    if not isinstance(edits, list) or not edits:
        return None
    for e in edits:
        if not isinstance(e, dict):
            return None
        old, new = e.get("old_string"), e.get("new_string")
        if not isinstance(old, str) or not isinstance(new, str) or not old or old not in text:
            return None
        text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return text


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
    if tool not in TOOL_KEYS:
        fc.deny("tool '%s' is not handled by HK-03 (fail closed)" % tool, data, tool_name=tool)
    path_key, allowed_keys = TOOL_KEYS[tool]
    extra = sorted(k for k in tin if k not in allowed_keys)
    if extra:
        fc.deny("unexpected tool_input keys for %s: %s (fail closed)" % (tool, ", ".join(extra)), data, tool_name=tool)
    target = tin.get(path_key)
    if not isinstance(target, str) or not target:
        fc.deny("no target path in tool_input (fail closed)", data, tool_name=tool)

    rel = fc.rel_path(target, root)
    if rel is None:
        fc.deny("'%s' is outside the project directory" % target, data, tool_name=tool)
    if fc.is_governed(rel):
        fc.deny("'%s' is a governed path; it changes only through a human-reviewed pull request (LAB-06 06.8.3)" % rel,
                data, tool_name=tool)
    if not fc.in_write_scope(role, rel):
        fc.deny("role '%s' may not write '%s' (write scope, LAB-06 06.4.3)" % (role, rel), data, tool_name=tool)

    if fc.match_any(rel, fc.APPROVABLE):
        why = fc.approvable_violation(rel, root, resulting_content(root, rel, tool, tin))
        if why:
            fc.deny("'%s' may not be written: %s" % (rel, why), data, tool_name=tool)

    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # fail closed (LAB-06 06.6.6)
        sys.stderr.write("QuantumSky_Lab factory control: hook error (%s); blocked\n" % exc)
        sys.exit(2)
