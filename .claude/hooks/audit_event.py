#!/usr/bin/env python3
"""HK-06 - ConfigChange, SessionEnd. LAB-06 06.6.6. Advisory (audit).

Appends an audit record (JSON lines, A-09) to .claude/logs/audit-<date>.jsonl.
CI uploads the logs (LAB-07 H-09).
"""
import os
import sys

sys.dont_write_bytecode = True  # keep .claude/hooks free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factory_common as fc  # noqa: E402


def main():
    data = fc.read_input() or {}
    event = data.get("hook_event_name") or "unknown"
    detail = None
    if event == "ConfigChange":
        detail = "configuration changed: %s" % (data.get("source") or data.get("file_path") or "unspecified")
    elif event == "SessionEnd":
        detail = "session ended: %s" % (data.get("reason") or "unspecified")
    fc.audit(data, event=event, decision="record", reason=detail)
    sys.exit(0)


if __name__ == "__main__":
    main()
