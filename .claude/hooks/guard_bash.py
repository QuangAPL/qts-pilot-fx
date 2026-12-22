#!/usr/bin/env python3
"""HK-02 - PreToolUse (Bash). LAB-06 06.6.6.

All roles: block force push, push to protected branches or tags, gh pr
merge/review, gh release, gh workflow run, mutating gh api calls, Git identity
changes, --no-verify, reads of secret files, piping downloads into a shell,
and shell writes to governed paths.

independent-qa / security-reviewer additionally: block mutating Git commands
(commit, push, reset, checkout other than the candidate SHA, ...), package
installs, and shell writes outside .evidence-out/.

spec-analyst / solution-architect / documentation-engineer (ADR-0004 §3): a
strict grammar (SEC-FCP-0.2.1). One plain command, no shell syntax ($, backtick, backslash, !
anywhere; newline only inside quotes; ; & | < > ( ) { } * ? [ ] ~ # = outside quotes), no paths
outside the project, no secret files; every program, git/gh subcommand, and
option on an allowlist: read-only inspection; branch creation, add, commit -m,
and push of the current branch only on the role's own branch class; gh issue
view/list/comment and gh pr create/view/list/checks/status/diff.

This is command-text analysis: a strong first barrier, not a guarantee.
LAB-07 (identities, rulesets, required checks) is the backstop.
"""
import fnmatch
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
        self.doc = role in fc.DOC_ROLE_BRANCHES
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


SECRET_EXT = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".env", ".tfvars", ".ppk")
SECRET_NAMES = (".env", ".env.local", ".env.production", ".envrc", ".netrc", "id_rsa", "id_dsa", "id_ed25519",
                "id_ecdsa", "credentials.json", ".pypirc", ".npmrc", ".git-credentials", ".pgpass",
                "service-account.json", "settings.local.json")
SECRET_DIRS = ("/secrets/", "/.ssh/", "/.aws/", "/.config/gh/", "/.gnupg/", "/.docker/", "/.kube/", "/.local/")


def is_secret_path(tok):
    """Case-insensitive with Unicode case folding (macOS file systems are case-insensitive:
    .ENV opens .env). SEC-FCP-0.2.1 R-03, T-05."""
    t = tok.lstrip("<>").strip("'\"").casefold()
    if not t:
        return False
    if "=" in t and not t.startswith("="):
        # --body-file=.env, --file=key.pem (S-06)
        if is_secret_path(t.split("=", 1)[1]):
            return True
    if ":" in t and not t.startswith(("http:", "https:")):
        # git object paths such as HEAD:.env or :secrets/x (R-03)
        if is_secret_path(t.split(":", 1)[1]):
            return True
    norm = "/" + t.replace("\\", "/")
    if any(m in norm.rstrip("/") + "/" for m in SECRET_DIRS):
        return True  # checked before the safe suffixes: secrets/a.example is still secret (T-05)
    parts = [x for x in norm.split("/") if x]
    if any(x.startswith(".env") for x in parts[:-1]):
        return True  # .env.d/x (T-05)
    base = parts[-1] if parts else ""
    if base.endswith(SAFE_ENV_SUFFIXES):
        return False
    if base.startswith(".env") or base.endswith(SECRET_EXT) or base in SECRET_NAMES:
        return True
    return any(c in t for c in "*?[") and any(fnmatch.fnmatchcase(n, base) for n in SECRET_NAMES)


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
    if ctx.doc:
        if t != "/dev/null":
            ctx.deny("role '%s' may not write files from the shell (target: %s); use Write/Edit (ADR-0004)"
                     % (ctx.role, t))
        return
    rel = fc.rel_path(t, ctx.root)
    if rel is not None and fc.is_governed(rel):
        ctx.deny("shell write to governed path '%s' (LAB-06 06.8.3)" % rel)
    if rel is not None and fc.match_any(rel, fc.APPROVABLE):
        # first barrier only; the gatekeeper refuses lifecycle documents in task PRs (SEC-FCP-0.2.1 W-01)
        ctx.deny("shell write to lifecycle document '%s'; documents change only through Write/Edit by their "
                 "document role (ADR-0004)" % rel)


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


def _git_sub(args):
    i = 0
    while i < len(args):
        a = args[i]
        if a in GIT_OPTS_WITH_VALUE:
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            return a, args[i + 1:], args[:i]
    return None, [], args


# ---------------------------------------------------------------- document roles (ADR-0004 §3)
# Strict grammar (SEC-FCP-0.2.1 S-01 ... S-06): instead of parsing shell and blocking dangerous
# patterns, a document-role command must be ONE simple command made of plain words and quoted
# strings, and every program, subcommand, and option must be on an allowlist. Anything else is
# refused. With the characters below banned, shlex and bash split the command identically.

DOC_ALWAYS_FORBIDDEN = set("$`\\!\r\x00")        # special even inside double quotes
DOC_UNQUOTED_FORBIDDEN = set(";&|<>(){}*?[]~#=^\t")  # special only outside quotes (^: zsh EXTENDED_GLOB, U-05)

# Document roles read files with the Read, Grep, and Glob tools (governed by the Read deny rules),
# never from the shell: every shell read program turned out to read more than its arguments
# (grep -r, diff -N <dir>, grep -e clusters, symlinks; SEC-FCP-0.2.1 R-01, T-01, T-02).
DOC_GIT_INFO = {
    # subcommand -> allowed options; no positional arguments, no file contents in the output
    "status": {"-s", "-b", "-sb", "--short", "--branch", "--porcelain"},
    "diff": {"--stat", "--cached", "--staged", "--name-only", "--name-status"},
    "log": {"--oneline", "--decorate", "--graph", "-n"},
}
DOC_GIT_ARG = re.compile(r"^[A-Za-z0-9._/-]+$")
DOC_TEXT_OPTS = {"-m", "--title", "-t", "--body", "-b"}
DOC_GH_NUMBERED = {("issue", "view"), ("issue", "comment"), ("pr", "view"), ("pr", "checks")}
DOC_GH_OPTS = {
    ("issue", "view"): {"--comments"},
    ("issue", "list"): {"--state", "-s", "--label", "-l", "--limit", "-L"},
    ("issue", "comment"): {"--body", "-b"},
    ("pr", "create"): {"--title", "-t", "--body", "-b", "--base", "-B", "--head", "-H", "--draft", "-d"},
    ("pr", "view"): {"--comments"},
    ("pr", "list"): {"--state", "-s", "--limit", "-L"},
    ("pr", "checks"): set(),
    ("pr", "status"): set(),
}
DOC_GH_FLAGS = {"--comments", "--draft", "-d"}  # options without a value


def _doc_scan(cmd):
    """Characters that bash would treat as syntax. Backslash is refused, so quoting is exact:
    inside '...' nothing is special, inside "..." only $ ` \\ ! are."""
    bad, state = set(), None
    for c in cmd:
        if c in DOC_ALWAYS_FORBIDDEN:
            bad.add(c)
        elif state is None:
            if c == "\n":
                bad.add(c)  # a newline outside quotes separates commands; inside quotes it is text
            elif c in ("'", '"'):
                state = c
            elif c in DOC_UNQUOTED_FORBIDDEN:
                bad.add(c)
        elif c == state:
            state = None
    return bad, state


def doc_tokens(ctx, cmd):
    """Parse a document-role command under the strict grammar, or deny."""
    bad, open_quote = _doc_scan(cmd)
    if bad:
        shown = " ".join(repr(c)[1:-1] for c in sorted(bad))
        ctx.deny("role '%s' may run only one plain command without shell syntax; refused: %s "
                 "(no pipes, redirects, substitution, variables, globs, or comments; put text in quotes "
                 "and use several -m options for a commit message) (ADR-0004, SEC-FCP-0.2.1)" % (ctx.role, shown))
    if open_quote:
        ctx.deny("command could not be parsed (unbalanced quotes) for role '%s'" % ctx.role)
    tokens = shlex.split(cmd, comments=False, posix=True)
    if not tokens:
        ctx.deny("empty command")
    text_value = False
    for t in tokens:
        if text_value:  # a commit message, title, or body is text, not a path (U-08)
            text_value = False
            continue
        if t in DOC_TEXT_OPTS:
            text_value = True
            continue
        if t.startswith("/") or ".." in t.split("/"):
            ctx.deny("role '%s' may not refer to paths outside the project (%s)" % (ctx.role, t))
        if is_secret_path(t):
            ctx.deny("reading or handling secret files is not permitted (%s)" % t)
    return tokens


def doc_add_path(ctx, arg):
    """git add: one existing regular file, inside the project, without symlinks, within the role's
    write scope, not a secret (SEC-FCP-0.2.1 T-04: 'git add .' staged untracked secrets)."""
    if arg.startswith("-") or not DOC_GIT_ARG.match(arg):
        ctx.deny("'git add' takes file paths only for role '%s' (refused: %s)" % (ctx.role, arg))
    full = os.path.join(ctx.root, arg)
    real = os.path.realpath(full)
    if os.path.normcase(real) != os.path.normcase(os.path.abspath(full)) or os.path.islink(full):
        ctx.deny("role '%s' may not add a symbolic link or a path through one (%s)" % (ctx.role, arg))
    if not real.startswith(ctx.root.rstrip(os.sep) + os.sep):
        ctx.deny("role '%s' may not add paths outside the project (%s)" % (ctx.role, arg))
    rel = os.path.relpath(real, ctx.root).replace(os.sep, "/")
    if not os.path.isfile(real):
        ctx.deny("'git add' takes existing files, not directories or patterns, for role '%s' (%s)" % (ctx.role, arg))
    if is_secret_path(rel) or not fc.in_write_scope(ctx.role, rel):
        ctx.deny("role '%s' may add only files in its own write scope (%s)" % (ctx.role, arg))


def doc_non_text(tokens):
    """The tokens without the values of text options (-m, --title, --body), which are prose (V-06)."""
    out, skip = [], False
    for t in tokens:
        if skip:
            skip = False
            continue
        if t in DOC_TEXT_OPTS:
            skip = True
            continue
        out.append(t)
    return out


def _doc_opts(ctx, what, args, allowed, takes_value=()):
    """Check options against an allowlist; return the non-option arguments. Options in
    takes_value consume the next token as their value."""
    rest, i = [], 0
    while i < len(args):
        a = args[i]
        if a.startswith("-"):
            ok = a in allowed if isinstance(allowed, set) else bool(re.match(allowed, a))
            if not ok:
                ctx.deny("option '%s' of '%s' is not permitted for role '%s'" % (a, what, ctx.role))
            if a in takes_value:
                i += 1
                if i >= len(args) or args[i].startswith("-"):
                    ctx.deny("option '%s' of '%s' needs a value that does not start with '-'" % (a, what))
                if a == "-n" and not re.match(r"^[0-9]+$", args[i]):
                    ctx.deny("option -n of '%s' takes a number" % what)
        else:
            rest.append(a)
        i += 1
    return rest


def check_doc_strict(ctx, tokens):
    prog, args = tokens[0], tokens[1:]
    if prog == "git":
        if not args or args[0].startswith("-"):
            ctx.deny("git global options are not permitted for role '%s'" % ctx.role)
        sub, rest = args[0], args[1:]
        branch = fc.current_branch(ctx.root)
        if sub in DOC_GIT_INFO:
            pos = _doc_opts(ctx, "git " + sub, rest, DOC_GIT_INFO[sub], takes_value=("-n",))
            if pos:
                ctx.deny("'git %s' takes no paths or revisions for role '%s'; read files with the Read tool"
                         % (sub, ctx.role))
            return
        if sub == "branch":
            if all(a in ("--show-current", "--list", "-v", "-vv") for a in rest):
                return
            ctx.deny("'git branch %s' is not permitted; create branches with 'git switch -c'" % " ".join(rest))
        if sub == "switch":
            if len(rest) == 2 and rest[0] in ("-c", "--create"):
                target = rest[1]
                exists = any(fc.git(["rev-parse", "--verify", "--quiet", r + target], ctx.root)
                             for r in ("refs/heads/", "refs/remotes/origin/"))
                if exists:
                    ctx.deny("branch '%s' already exists; role '%s' may only create a new branch from the "
                             "current commit (SEC-FCP-0.2.1 T-03)" % (target, ctx.role))
            elif rest == ["main"]:
                return
            elif len(rest) == 1 and not rest[0].startswith("-"):
                target = rest[0]
                if not fc.git(["rev-parse", "--verify", "--quiet", "refs/heads/" + target], ctx.root):
                    ctx.deny("role '%s' may switch only to its own local branches, not to '%s' from a remote "
                             "(SEC-FCP-0.2.1 T-03)" % (ctx.role, target))
            else:
                ctx.deny("'git switch %s' is not permitted (use 'git switch -c <branch>')" % " ".join(rest))
            if not DOC_GIT_ARG.match(target) or not fc.doc_branch_allowed(ctx.role, target):
                ctx.deny("role '%s' may not use branch '%s' (ADR-0004: %s)"
                         % (ctx.role, target, " or ".join(fc.DOC_ROLE_BRANCHES[ctx.role])))
            return
        if sub in ("add", "commit", "push") and not fc.doc_branch_allowed(ctx.role, branch):
            ctx.deny("'git %s' on branch '%s' is not permitted for role '%s'; switch to its own branch first"
                     % (sub, branch or "detached HEAD", ctx.role))
        if sub == "add":
            if not rest:
                ctx.deny("'git add' needs file paths")
            for a in rest:
                doc_add_path(ctx, a)
            return
        if sub == "commit":
            if not rest:
                ctx.deny("'git commit' needs -m messages for role '%s'" % ctx.role)
            i = 0
            while i < len(rest):
                if rest[i] != "-m" or i + 1 >= len(rest):
                    ctx.deny("'git commit' accepts only -m '<message>' options for role '%s' (refused: %s)"
                             % (ctx.role, rest[i]))
                i += 2
            # Git reads trailers only from the last paragraph: the last -m must be the trailer block,
            # and it must name this role (CT-21L: separate -m paragraphs lost the Agent-Role trailer).
            block = [l.strip() for l in rest[-1].strip().split("\n")]
            roles = [l.split(":", 1)[1].strip() for l in block if l.lower().startswith("agent-role:")]
            if not all(re.match(r"^[A-Za-z][A-Za-z0-9-]*: \S", l) for l in block) or roles != [ctx.role]:
                ctx.deny("the last -m must be the trailer block with 'Agent-Role: %s' and only 'Key: value' lines, "
                         "e.g. git commit -m 'docs: draft spec' -m 'Agent-Role: %s\nEP-ID: EP-XXX-0001' "
                         "(one -m, lines separated by newlines inside the quotes)" % (ctx.role, ctx.role))
            raw = fc.git_raw(["diff", "--cached", "--raw", "--no-renames", "--no-ext-diff", "-z"], ctx.root)
            if raw is None:
                ctx.deny("could not read the index before the commit (fail closed)")
            fields = raw.split("\x00")
            entries = list(zip(fields[0::2], fields[1::2]))  # (":old new sha sha status", path), verbatim (X-01)
            for meta, path in entries:
                if not meta:
                    continue
                new_mode = meta.split()[1] if len(meta.split()) > 1 else ""
                if new_mode not in ("100644", "000000"):
                    ctx.deny("the index holds '%s' with mode %s; role '%s' commits plain files only "
                             "(SEC-FCP-0.2.1 V-03)" % (path, new_mode or "?", ctx.role))
                if fc.match_any(path, fc.APPROVABLE) and new_mode == "100644":
                    staged = fc.git(["show", ":" + path], ctx.root)
                    if staged is None or fc.canonical_status(staged + "\n") in (None, "approved"):
                        ctx.deny("the index holds '%s' as an approved or non-canonical document; only the Human "
                                 "Owner approves (SEC-FCP-0.2.1 W-04)" % path)
                if fc.is_governed(path) or is_secret_path(path) or not fc.in_write_scope(ctx.role, path):
                    ctx.deny("the index holds '%s', which role '%s' may not commit; it changes only through its "
                             "own write scope (SEC-FCP-0.2.1 U-07)" % (path, ctx.role))
            return
        if sub == "push":
            if rest in (["origin", branch], ["-u", "origin", branch], ["--set-upstream", "origin", branch]):
                merge = fc.git(["config", "--get", "branch.%s.merge" % branch], ctx.root) or ""
                if fc.git(["config", "--get-all", "remote.origin.push"], ctx.root) or \
                        merge not in ("", "refs/heads/" + branch):
                    ctx.deny("the Git configuration would push '%s' to another branch (%s); refused (U-04)"
                             % (branch, merge or "remote.origin.push"))
                return
            ctx.deny("role '%s' may push only its current branch: 'git push -u origin %s'"
                     % (ctx.role, branch or "<branch>"))
        ctx.deny("'git %s' is not permitted for role '%s'" % (sub, ctx.role))
    if prog == "gh":
        branch = fc.current_branch(ctx.root)
        pair = tuple(args[:2])
        if pair not in DOC_GH_OPTS:
            ctx.deny("'gh %s' is not permitted for role '%s'" % (" ".join(args[:2]), ctx.role))
        allowed = DOC_GH_OPTS[pair]
        value_opts = tuple(o for o in allowed if o not in DOC_GH_FLAGS)
        pos = _doc_opts(ctx, "gh " + " ".join(pair), args[2:], allowed, takes_value=value_opts)
        if pair in DOC_GH_NUMBERED:
            if len(pos) != 1 or not re.match(r"^[0-9]+$", pos[0]):
                ctx.deny("'gh %s' takes one issue or pull request number of this repository (R-05)" % " ".join(pair))
        elif pos:
            ctx.deny("'gh %s' takes no positional arguments for role '%s' (R-05)" % (" ".join(pair), ctx.role))
        rest = args[2:]
        for i, o in enumerate(rest[:-1]):
            if o in ("--head", "-H") and pair == ("pr", "create") and rest[i + 1] != branch:
                ctx.deny("'gh pr create %s' must name the current branch '%s' (R-05)" % (o, branch))
            if o in ("--base", "-B") and rest[i + 1] != "main":
                ctx.deny("'gh pr create %s' must be 'main' (R-05)" % o)
        return
    ctx.deny("command '%s' is not permitted for role '%s': only git and gh workflow commands run in the shell; "
             "read files with the Read, Grep, and Glob tools and write them with Write or Edit "
             "(ADR-0004, SEC-FCP-0.2.1)" % (prog, ctx.role))


def check_segment(ctx, seg, depth=0):
    for target in REDIRECT.findall(seg):
        check_write_target(ctx, target)
    check_tokens(ctx, tokenize(seg), depth)


def check_tokens(ctx, tokens, depth=0):
    tokens = strip_prefix(tokens)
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

    if ctx.doc:
        cwd = data.get("cwd")
        if not isinstance(cwd, str) or not os.path.isabs(cwd) or os.path.realpath(cwd) != root:
            ctx.deny("role '%s' runs commands only from the project root (cwd %r; SEC-FCP-0.2.1 U-03)"
                     % (role, cwd))
        # Document roles: strict grammar and allowlist (SEC-FCP-0.2.1), then the generic checks.
        tokens = doc_tokens(ctx, cmd)
        check_doc_strict(ctx, tokens)
        check_tokens(ctx, doc_non_text(tokens))
        sys.exit(0)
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
