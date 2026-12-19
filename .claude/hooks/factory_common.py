"""Shared helpers for QuantumSky_Lab FCP hooks (LAB-06 06.6.6).

Standard library only. No network access. Every helper is deterministic.
Hooks import this module from their own directory; if it is missing, the
importing hook crashes and `onFailure: "block"` blocks the tool call.
"""
import datetime
import fnmatch
import json
import os
import re
import subprocess
import sys

FCP_VERSION_FALLBACK = "unknown"

ROLES = (
    "orchestrator",
    "spec-analyst",
    "solution-architect",
    "developer",
    "test-engineer",
    "independent-qa",
    "security-reviewer",
    "release-manager",
    "documentation-engineer",
)

# Roles that run under D5 (separate clone, candidate SHA, evidence-only output).
REVIEW_ROLES = ("independent-qa", "security-reviewer")

DEFAULT_ROLE = "orchestrator"  # LAB-06 06.4.3: fail-safe default when no --agent

# Governed paths (LAB-06 06.8.3). Never writable by any agent.
GOVERNED = (
    "CLAUDE.md",
    ".claude/**",
    ".github/**",
    ".factory/**",
    "docs/governance/**",
)

# Documents that become governed once marked approved (LAB-06 06.8.3).
APPROVABLE = ("docs/specs/**", "docs/architecture/**", "docs/adr/**")

# Write-scope matrix (LAB-06 06.4.3). Each entry: (allow globs, deny globs).
WRITE_SCOPE = {
    "orchestrator": (["docs/plans/**"], []),
    "spec-analyst": (["docs/specs/**"], []),
    "solution-architect": (["docs/architecture/**", "docs/adr/**"], []),
    "developer": (["src/**", "tests/unit/**", "docs/selftest/**"], []),
    "test-engineer": (["tests/**", "docs/test/**"], ["tests/unit/**"]),
    "independent-qa": ([".evidence-out/**"], []),
    "security-reviewer": ([".evidence-out/**"], []),
    "release-manager": (["docs/releases/**", "CHANGELOG.md"], []),
    "documentation-engineer": (
        ["docs/**"],
        ["docs/specs/**", "docs/architecture/**", "docs/adr/**", "docs/governance/**"],
    ),
}

PROTECTED_BRANCHES = ("main", "master", "factory/evidence")

APPROVED_STATUS = re.compile(
    r"^\s*(status\s*:\s*approved\b|\|\s*status\s*\|\s*approved\b)",
    re.IGNORECASE | re.MULTILINE,
)


# ---------------------------------------------------------------- input / output

def read_input():
    """Read and validate the hook JSON from stdin. Malformed input -> None."""
    try:
        data = json.load(sys.stdin)
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def project_dir(data=None):
    d = os.environ.get("CLAUDE_PROJECT_DIR") or (data or {}).get("cwd") or os.getcwd()
    return os.path.realpath(d)


def resolve_role(data):
    """Return (role, known). Missing agent_type -> orchestrator (fail-safe)."""
    raw = data.get("agent_type")
    if raw is None or raw == "":
        return DEFAULT_ROLE, True
    role = str(raw).split(":")[-1].strip()
    return role, role in ROLES


def deny(reason, data=None, event="PreToolUse", tool_name=None):
    """Block a PreToolUse call: record it, explain on stderr, exit 2."""
    audit(data or {}, event=event, tool_name=tool_name, decision="deny", reason=reason)
    sys.stderr.write("QuantumSky_Lab factory control: " + reason + "\n")
    sys.exit(2)


def allow(data=None, event="PreToolUse", tool_name=None):
    sys.exit(0)


# ---------------------------------------------------------------- git helpers

def git(args, cwd):
    try:
        out = subprocess.run(
            ["git"] + list(args), cwd=cwd, capture_output=True, text=True, timeout=10
        )
    except Exception:
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def head_sha(cwd):
    return git(["rev-parse", "HEAD"], cwd) or ""


def current_branch(cwd):
    b = git(["symbolic-ref", "--quiet", "--short", "HEAD"], cwd)
    return b or ""  # empty when detached


def fcp_version(cwd):
    lock = os.path.join(cwd, ".claude", "factory.lock")
    try:
        with open(lock, encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r'\s*"?fcp_version"?\s*[:=]\s*"?([0-9A-Za-z.\-+]+)', line)
                if m:
                    return m.group(1)
    except OSError:
        pass
    return FCP_VERSION_FALLBACK


# ---------------------------------------------------------------- paths

def rel_path(path, root):
    """Project-relative POSIX path, or None if outside the project root."""
    if not path:
        return None
    p = path if os.path.isabs(path) else os.path.join(root, path)
    p = os.path.realpath(p)
    if p != root and not p.startswith(root + os.sep):
        return None
    rel = os.path.relpath(p, root)
    return rel.replace(os.sep, "/")


def match(rel, pattern):
    """Glob match where a trailing '/**' covers the directory and everything below."""
    if pattern.endswith("/**"):
        base = pattern[:-3]
        return rel == base or rel.startswith(base + "/")
    return fnmatch.fnmatchcase(rel, pattern)


def match_any(rel, patterns):
    return any(match(rel, p) for p in patterns)


def is_governed(rel):
    return match_any(rel, GOVERNED)


def is_approved_document(rel, root, new_content=None):
    if not match_any(rel, APPROVABLE):
        return False
    if new_content and APPROVED_STATUS.search(new_content):
        return True
    try:
        with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as fh:
            return bool(APPROVED_STATUS.search(fh.read(20000)))
    except OSError:
        return False


def in_write_scope(role, rel):
    allow_globs, deny_globs = WRITE_SCOPE[role]
    return match_any(rel, allow_globs) and not match_any(rel, deny_globs)


# ---------------------------------------------------------------- QA context (HK-01)

def qa_context_path(root, session_id):
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id or "nosession")
    return os.path.join(root, ".claude", "logs", "qa-context-" + safe + ".json")


def qa_context_valid(root, session_id):
    """True only if HK-01 recorded VALID for this session and HEAD is unchanged."""
    try:
        with open(qa_context_path(root, session_id), encoding="utf-8") as fh:
            ctx = json.load(fh)
    except Exception:
        return False, "no valid QA context recorded by HK-01 for this session"
    if ctx.get("status") != "VALID":
        return False, "QA_CONTEXT_INVALID: " + str(ctx.get("reason", ""))
    if head_sha(root) != ctx.get("candidate_sha"):
        return False, "HEAD no longer equals the candidate SHA recorded at session start"
    return True, ""


# ---------------------------------------------------------------- audit (A-09)

def audit(data, event=None, tool_name=None, decision=None, reason=None):
    """Append one JSON line to .claude/logs/audit-<date>.jsonl. Never raises."""
    try:
        root = project_dir(data)
        logs = os.path.join(root, ".claude", "logs")
        os.makedirs(logs, exist_ok=True)
        now = datetime.datetime.now(datetime.timezone.utc)
        role, _ = resolve_role(data) if data else (DEFAULT_ROLE, True)
        rec = {
            "timestamp": now.isoformat(),
            "session_id": data.get("session_id") if data else None,
            "agent_type": role,
            "event": event or (data.get("hook_event_name") if data else None),
            "tool_name": tool_name or (data.get("tool_name") if data else None),
            "decision": decision,
            "reason": reason,
            "head_sha": head_sha(root),
            "fcp_version": fcp_version(root),
        }
        path = os.path.join(logs, "audit-" + now.strftime("%Y-%m-%d") + ".jsonl")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass
