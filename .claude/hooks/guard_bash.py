#!/usr/bin/env python3
"""HK-02 - PreToolUse (Bash). LAB-06 06.6.6.

All roles: block force push, push to protected branches or tags, gh pr
merge/review, gh release, gh workflow run, mutating gh api calls, Git identity
changes, --no-verify, reads of secret files, piping downloads into a shell,
and shell writes to governed paths.

independent-qa / security-reviewer additionally: block mutating Git commands
(commit, push, reset, checkout other than the candidate SHA, ...), package
installs, and shell writes outside .evidence-out/.

This is command-text analysis: a strong first barrier, not a guarantee.
LAB-07 (identities, rulesets, required checks) is the backstop.
"""
import os
import re
import shlex
import sys

sys.dont_write_bytecode = True  # keep .claude/hooks free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import factory_common as fc  # noqa: E402
except Exception as exc:  # fail closed even if onFailure is not honored
    sys.stderr.write("QuantumSky_Lab factory control: hook library unavailable (%s); blocked\n" % exc)
    sys.exit(2)

WRAPPERS = {"sudo", "env", "command", "exec", "nohup", "time", "nice", "xargs", "builtin"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
REVIEW_GIT_MUTATING = {
    "commit", "push", "reset", "switch", "rebase", "merge", "cherry-pick", "revert",
    "am", "apply", "stash", "tag", "branch", "restore", "clean", "rm", "mv", "pull",
    "add", "notes", "replace", "update-ref", "filter-branch", "gc", "worktree",
}
INSTALLERS = [
    ("pip", "install"), ("pip3", "install"), ("pipx", "install"), ("uv", "pip"), ("uv", "add"),
    ("uv", "sync"), ("poetry", "add"), ("poetry", "install"), ("npm", "install"), ("npm", "i"),
    ("npm", "ci"), ("npm", "add"), ("yarn", "add"), ("yarn", "install"), ("pnpm", "add"),
    ("pnpm", "install"), ("pnpm", "i"), ("gem", "install"), ("go", "install"), ("go", "get"),
    ("cargo", "install"), ("cargo", "add"), ("brew", "install"), ("apt", "install"),
    ("apt-get", "install"), ("conda", "install"), ("mamba", "install"),
]
WRITE_ALL_ARGS = {"rm", "rmdir", "touch", "mkdir", "truncate", "chmod", "chown", "ln", "unlink", "tee"}
WRITE_LAST_ARG = {"cp", "mv", "install", "rsync"}
SAFE_ENV_SUFFIXES = (".example", ".sample", ".template", ".dist")
REVIEW_WRITABLE_ABS = ("/tmp/", "/private/tmp/", "/dev/null", "/dev/stdout", "/dev/stderr")

PIPE_TO_SHELL = re.compile(
    r"\b(curl|wget|fetch)\b[^\n;&]*\|\s*(sudo\s+)?(env\s+)?((ba|z|da|k)?sh|python[0-9.]*|perl|ruby|node)\b"
)
PROCESS_SUB_SHELL = re.compile(r"\b(ba|z|da|k)?sh\s+<\(\s*(curl|wget)\b")
GIT_IDENTITY_ENV = re.compile(r"\bGIT_(AUTHOR|COMMITTER)_(NAME|EMAIL)\s*=")
REDIRECT = re.compile(r"(?:^|[^<>&0-9])(?:[0-9]?>>?|&>>?)\s*([^\s;&|<>]+)")
SEPARATORS = re.compile(r"\|\||&&|;|\||\n|\$\(|`|\)")


class Ctx:
    def __init__(self, data, role, root):
        self.data, self.role, self.root = data, role, root
        self.review = role in fc.REVIEW_ROLES
        self.candidate = ""

    def deny(self, reason):
        fc.deny(reason, self.data, tool_name="Bash")


# ---------------------------------------------------------------- helpers

def split_segments(cmd):
    return [s.strip() for s in SEPARATORS.split(cmd) if s.strip()]


def tokenize(seg):
    try:
        return shlex.split(seg, posix=True)
    except ValueError:
        return seg.split()


def strip_prefix(tokens):
    """Drop leading VAR=value assignments and wrappers (sudo, env, xargs, ...)."""
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            i += 1
        elif os.path.basename(t) in WRAPPERS:
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
        else:
            break
    return tokens[i:]


def nonflags(args):
    return [a for a in args if a and not a.startswith("-")]


def is_secret_path(tok):
    t = tok.lstrip("<>").strip("'\"")
    if not t:
        return False
    base = os.path.basename(t.rstrip("/"))
    if base == ".env" or (base.startswith(".env.") and not base.endswith(SAFE_ENV_SUFFIXES)):
        return True
    norm = "/" + t.replace("\\", "/")
    markers = ("/secrets/", "/.ssh/", "/.aws/", "/.config/gh/", "/.gnupg/")
    if any(m in norm + "/" for m in markers):
        return True
    return base in {".netrc", "id_rsa", "id_ed25519", "id_ecdsa", "credentials.json", ".pypirc"}


def check_write_target(ctx, target):
    t = target.strip("'\"")
    if not t or t.startswith("&") or t.startswith("$"):
        return
    if ctx.review:
        if t.startswith(REVIEW_WRITABLE_ABS) or t in ("/dev/null",):
            return
        rel = fc.rel_path(t, ctx.root)
        if rel is None or not fc.match(rel, ".evidence-out/**"):
            ctx.deny("review roles may write only to .evidence-out/ (target: %s)" % t)
        return
    rel = fc.rel_path(t, ctx.root)
    if rel is not None and fc.is_governed(rel):
        ctx.deny("shell write to governed path '%s' (LAB-06 06.8.3)" % rel)


# ---------------------------------------------------------------- command checks

def check_git(ctx, args):
    i, sub = 0, None
    while i < len(args):
        a = args[i]
        if a in GIT_OPTS_WITH_VALUE:
            if a == "-c" and i + 1 < len(args) and re.match(r"user\.", args[i + 1], re.I):
                ctx.deny("changing the Git identity is not permitted (D3)")
            i += 2
            continue
        if a.startswith("--") and "=" in a:
            i += 1
            continue
        if a.startswith("-"):
            i += 1
            continue
        sub = a
        break
    if sub is None:
        return
    rest = args[i + 1:]

    if "--no-verify" in rest:
        ctx.deny("--no-verify is not permitted")

    if sub == "config":
        if any(re.search(r"\buser\.(name|email|signingkey)\b", a, re.I) for a in rest):
            ctx.deny("changing the Git identity is not permitted (D3)")
    if sub == "commit" and any(a == "--author" or a.startswith("--author=") for a in rest):
        ctx.deny("overriding the commit author is not permitted (D3)")

    if sub == "push":
        check_push(ctx, rest)

    if ctx.review:
        if sub in REVIEW_GIT_MUTATING:
            ctx.deny("'git %s' is not permitted in a review session (D5)" % sub)
        if sub == "checkout":
            targets = [a for a in nonflags(rest)]
            if "--" in rest or not targets or not all(
                ctx.candidate and len(t) >= 7 and ctx.candidate.startswith(t) for t in targets
            ):
                ctx.deny("review sessions may only check out the candidate SHA (D5)")
    else:
        if sub in ("rm", "mv"):
            for a in nonflags(rest):
                check_write_target(ctx, a)


def check_push(ctx, rest):
    force_flags = ("--force", "-f", "--force-with-lease", "--force-if-includes", "--mirror")
    for a in rest:
        if a in force_flags or a.startswith("--force"):
            ctx.deny("force push is not permitted")
        if a in ("--delete", "-d", "--tags", "--all", "--prune"):
            ctx.deny("'git push %s' is not permitted for agents" % a)
    refs = nonflags(rest)[1:]  # first non-flag argument is the remote
    if any(r.startswith("+") for r in refs):
        ctx.deny("force push (+refspec) is not permitted")
    if not refs:
        branch = fc.current_branch(ctx.root)
        if branch in fc.PROTECTED_BRANCHES or not branch:
            ctx.deny("push from '%s' is not permitted; push only task branches" % (branch or "detached HEAD"))
        return
    for r in refs:
        dst = r.split(":", 1)[1] if ":" in r else r
        if dst in ("HEAD", "@"):
            dst = fc.current_branch(ctx.root)
        dst = re.sub(r"^refs/heads/", "", dst)
        if dst.startswith("refs/tags/") or re.match(r"^v[0-9]", dst):
            ctx.deny("pushing tags is reserved to the Human Owner and the release workflow (R-TAG)")
        if dst in fc.PROTECTED_BRANCHES or dst == "":
            ctx.deny("push to protected branch '%s' is not permitted" % (dst or r))


def check_gh(ctx, args):
    a = nonflags(args)
    if not a:
        return
    if a[0] == "pr" and len(a) > 1 and a[1] in ("merge", "review"):
        ctx.deny("'gh pr %s' is reserved to the Human Owner (AP-6)" % a[1])
    if a[0] == "release":
        ctx.deny("'gh release' is reserved to the Human Owner and the release workflow (AP-8)")
    if a[0] == "workflow" and len(a) > 1 and a[1] == "run":
        ctx.deny("'gh workflow run' is not permitted for agents")
    if a[0] in ("auth", "secret", "variable", "ruleset"):
        ctx.deny("'gh %s' is not permitted for agents" % a[0])
    if a[0] == "api":
        for i, t in enumerate(args):
            m = None
            if t in ("-X", "--method") and i + 1 < len(args):
                m = args[i + 1]
            elif t.startswith("--method="):
                m = t.split("=", 1)[1]
            elif t.startswith("-X") and len(t) > 2:
                m = t[2:]
            if m and m.upper() != "GET":
                ctx.deny("mutating 'gh api' calls are not permitted for agents")
        if any(t in ("-f", "-F", "--field", "--raw-field", "--input") or t.startswith(("--field=", "--raw-field="))
               for t in args):
            ctx.deny("'gh api' with request fields (implicit POST) is not permitted for agents")


def check_segment(ctx, seg, depth=0):
    for target in REDIRECT.findall(seg):
        check_write_target(ctx, target)
    tokens = strip_prefix(tokenize(seg))
    if not tokens:
        return
    for t in tokens:
        if is_secret_path(t):
            ctx.deny("reading or handling secret files is not permitted (%s)" % t)
    prog = os.path.basename(tokens[0])
    args = tokens[1:]

    if prog in SHELLS and "-c" in args and depth < 3:
        idx = args.index("-c")
        if idx + 1 < len(args):
            for s in split_segments(args[idx + 1]):
                check_segment(ctx, s, depth + 1)
    if prog == "eval" and depth < 3:
        for s in split_segments(" ".join(args)):
            check_segment(ctx, s, depth + 1)

    if prog == "git":
        check_git(ctx, args)
    elif prog == "gh":
        check_gh(ctx, args)

    if prog in WRITE_ALL_ARGS:
        for a in nonflags(args):
            check_write_target(ctx, a)
    elif prog in WRITE_LAST_ARG and nonflags(args):
        # mv and rsync --remove-source-files also change their sources
        targets = nonflags(args) if (prog == "mv" or "--remove-source-files" in args) else nonflags(args)[-1:]
        for a in targets:
            check_write_target(ctx, a)
    elif prog in ("sed", "perl") and any(a == "-i" or (a.startswith("-") and "i" in a[1:] and not a.startswith("--"))
                                          for a in args):
        if ctx.review:
            ctx.deny("in-place file edits are not permitted in a review session")
        for a in nonflags(args)[1:]:
            check_write_target(ctx, a)

    if ctx.review:
        for p, s in INSTALLERS:
            if prog == p and s in args[:2]:
                ctx.deny("package installation is not permitted in a review session")
        if prog in ("python", "python3") and args[:2] == ["-m", "pip"] and "install" in args:
            ctx.deny("package installation is not permitted in a review session")


def main():
    data = fc.read_input()
    if data is None:
        fc.deny("malformed hook input (fail closed)")
    role, known = fc.resolve_role(data)
    if not known:
        fc.deny("unknown agent_type '%s' (fail closed)" % role, data, tool_name="Bash")
    tin = data.get("tool_input")
    cmd = tin.get("command") if isinstance(tin, dict) else None
    if not isinstance(cmd, str):
        fc.deny("no command in tool_input (fail closed)", data, tool_name="Bash")

    root = fc.project_dir(data)
    ctx = Ctx(data, role, root)
    if ctx.review:
        ok, why = fc.qa_context_valid(root, data.get("session_id"))
        if not ok:
            ctx.deny(why + "; all tools are denied in this review session")
        ctx.candidate = fc.head_sha(root)

    flat = " ".join(cmd.split())
    if PIPE_TO_SHELL.search(flat) or PROCESS_SUB_SHELL.search(flat):
        ctx.deny("piping a download into an interpreter is not permitted")
    if GIT_IDENTITY_ENV.search(flat):
        ctx.deny("overriding the Git identity through environment variables is not permitted (D3)")

    for seg in split_segments(cmd):
        check_segment(ctx, seg)
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # fail closed (LAB-06 06.6.6)
        sys.stderr.write("QuantumSky_Lab factory control: hook error (%s); blocked\n" % exc)
        sys.exit(2)
