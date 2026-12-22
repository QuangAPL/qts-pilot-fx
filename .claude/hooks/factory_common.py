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

# Documents that become governed once marked approved (LAB-06 06.8.3; Project Charter: ADR-0004).
APPROVABLE = ("docs/specs/**", "docs/architecture/**", "docs/adr/**", "docs/charter/**")

# Document roles with a restricted Bash allowance (ADR-0004 §3). Each role may commit and push only
# on the branch classes listed here; everything else in its shell is read-only (guard_bash, HK-02).
TASK_BRANCH = r"^ep-[0-9]{4}/task-[0-9]{4}-[a-z0-9-]+$"
DOC_ROLE_BRANCHES = {
    "spec-analyst": (r"^ep-[0-9]{4}/spec-[a-z0-9-]+$",),
    "solution-architect": (r"^ep-[0-9]{4}/arch-[a-z0-9-]+$",),
    "documentation-engineer": (r"^charter/[a-z0-9-]+$", TASK_BRANCH),
}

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



# Canonical front matter (SEC-FCP-0.2.1 V-01). A lifecycle document's status is read ONLY from
# front matter in this narrow form, so no YAML feature (quotes, escapes, anchors, tags, block
# scalars, comments, merge keys, flow style) can produce a status. The same definition is in
# factory-config/.claude/hooks/factory_common.py (HK-03) and tools/factory-checks/fcheck/common.py
# (gatekeeper); keep them identical.
CANON_KEY = re.compile(r"^([a-z][a-z0-9_]*):(?: (.*))?$")
CANON_EXTRA = set(" ._,()/+<>=-\u2013\u2014@&")  # besides letters and digits; – and — are common in titles


def _canon_value_ok(v):
    """A YAML plain scalar that every YAML reader takes literally: starts with a letter, digit or '(',
    then letters, digits (any script) and a few punctuation marks; no quotes, backslash, '#', ':',
    control or line-separator characters (SEC-FCP-0.2.1 V-01; CT-21L usability)."""
    if not v:
        return True
    if not (v[0].isalnum() or v[0] == "("):
        return False
    return all(c.isalnum() or c in CANON_EXTRA for c in v) and not v.endswith(" ")


def canonical_problem(text):
    """None if the front matter is canonical with a lower-case word as status, else the reason."""
    if not isinstance(text, str) or not text.startswith("---\n"):
        return "the text must start with a line '---'"
    keys = {}
    for n, line in enumerate(text.split("\n")[1:42], start=2):
        if line == "---":
            status = keys.get("status")
            if status is None:
                return "the front matter has no 'status:' line"
            if not re.match(r"^[a-z]+$", status):
                return "line 'status: %s' must be one lower-case word, e.g. 'status: draft'" % status
            return None
        m = CANON_KEY.match(line)
        if not m:
            return "line %d %r is not 'key: value' (lower-case key, one space after ':')" % (n, line[:60])
        if m.group(1) in keys:
            return "line %d repeats the key %r" % (n, m.group(1))
        if not _canon_value_ok(m.group(2) or ""):
            return ("line %d %r: values are plain text: start with a letter or digit; no quotes, ':', '#', "
                    "or backslash" % (n, line[:60]))
        keys[m.group(1)] = m.group(2) or ""
    return "no closing '---' line within 40 lines"


def canonical_status(text):
    """The lower-case status of a document whose front matter is canonical, else None.
    Canonical: the text starts with '---\\n'; then up to 40 lines 'key: value' (lower-case key,
    plain value, unique keys) until a line '---'; one 'status' key whose value is a lower-case
    word; no carriage returns or BOM."""
    if canonical_problem(text) is not None:
        return None
    for line in text.split("\n")[1:42]:
        if line == "---":
            break
        if line.startswith("status: "):
            return line[len("status: "):]
    return None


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

def git_raw(args, cwd):
    """Like git() but the output is not stripped (for -z listings). None on failure."""
    try:
        out = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True, timeout=10)
    except Exception:
        return None
    return out.stdout if out.returncode == 0 else None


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
    """Glob match where a trailing '/**' covers the directory and everything below.
    Case-insensitive: macOS file systems are, so docs/GOVERNANCE is docs/governance (SEC-FCP-0.2.1 U-01)."""
    rel, pattern = rel.casefold(), pattern.casefold()
    if pattern.endswith("/**"):
        base = pattern[:-3]
        return rel == base or rel.startswith(base + "/")
    return fnmatch.fnmatchcase(rel, pattern)


def match_any(rel, patterns):
    return any(match(rel, p) for p in patterns)


GIT_CONTROL = (".git", ".gitattributes", ".gitmodules")
AGENT_CONTROL_DIRS = (".claude", ".github")
AGENT_CONTROL_NAMES = ("claude.md", "claude.local.md", "agents.md", ".mcp.json", "codeowners")


def is_governed(rel):
    """Governed paths, plus at any depth: Git control files (a .gitattributes can re-encode or filter
    what is committed, SEC-FCP-0.2.1 V-02), .claude/.github folders and agent instruction files that
    Claude Code or GitHub would load (Z-01, Z-02, Z-03)."""
    parts = rel.casefold().split("/")
    if any(x in GIT_CONTROL or x in AGENT_CONTROL_DIRS for x in parts):
        return True
    if parts and parts[-1] in AGENT_CONTROL_NAMES:
        return True
    return match_any(rel, GOVERNED)


def approvable_violation(rel, root, result):
    """For a write to an approvable document: None if allowed, else the reason. The existing file
    must be a canonical draft (not approved, not unreadable), and the resulting text must be a
    canonical document whose status is not 'approved' (SEC-FCP-0.2.1 U-02, V-01, V-04, V-08)."""
    if not match_any(rel, APPROVABLE):
        return None
    try:
        with open(os.path.join(root, rel), encoding="utf-8", errors="strict", newline="") as fh:
            current = fh.read()
    except FileNotFoundError:
        current = None
    except (OSError, UnicodeDecodeError):
        return "its current content cannot be read as UTF-8 text"
    if current:
        status = canonical_status(current)
        if status is None:
            return "its front matter is not in the canonical form, so its status cannot be verified"
        if status == "approved":
            return "it is approved; approved documents change only through a change request (SK-04)"
    if result is None:
        return "the result of the edit cannot be determined exactly"
    problem = canonical_problem(result)
    if problem:
        return ("its front matter is not canonical: %s. Use '---', 'status: draft', other 'key: value' lines "
                "with plain values, '---'" % problem)
    status = canonical_status(result)
    if status == "approved":
        return "only the Human Owner sets 'status: approved' (AP-1, AP-2)"
    return None


def doc_branch_allowed(role, branch):
    """True if a document role may commit or push on this branch (ADR-0004 §3)."""
    return bool(branch) and any(re.match(p, branch) for p in DOC_ROLE_BRANCHES.get(role, ()))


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
