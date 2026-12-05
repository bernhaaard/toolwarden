#!/usr/bin/env python3
# ---------------------------------------------------------------------------
# GENERATED FILE - DO NOT EDIT.
# Produced by scripts/sync_from_core.py from:
#   core/guard_core.py            (the shared, tool-agnostic engine)
# + tools/antigravity/hooks/_shell.py (this harness's thin shell)
# Edit those sources and re-run:  python3 scripts/sync_from_core.py
# ---------------------------------------------------------------------------

"""ToolWarden — the tool-agnostic command-firewall engine.

This is the single canonical decision engine shared by every tool adapter
(Claude Code, Codex, opencode, Antigravity). It is a PURE function of the
command text: no I/O, no shell execution, same input always yields the same
decision. That purity is what makes it testable by feeding fixture STRINGS
through `classify()` — a test evaluates the function, it never runs the command.

  * PURE CORE (this file) — blank_data()/_blank(), segments(), head(),
    classify(), decide_event(). Reusable by any harness.
  * IMPURE SHELL (per adapter) — reads that harness's hook-event JSON on stdin,
    calls this core, emits that harness's decision format. Lives in
    tools/<name>/hooks/, generated from this file by scripts/sync_from_core.py.

Decisions: BLOCK, ALLOW (auto-approve), DEFER (normal permission prompt).
Unknown input always DEFERs — deny-by-default resolves toward the human, so the
incompleteness this classifier necessarily has (Rice's theorem: "is this command
dangerous?" is a semantic property and undecidable in general) always lands on
the safe side.

Hardened over 12 adversarial review rounds; ~70 bypasses found and fixed. See
docs/concepts/05-verify-without-executing.md and the repo's HARDENING notes.

Requires Python 3 standard library only. No third-party dependencies.
"""
import fnmatch
import posixpath
import re

BLOCK = "block"
ALLOW = "allow"
DEFER = "defer"

_MAX_RECURSION = 3      # bounds the inline-code payload scan, keeping it total


# ---------------------------------------------------------------------------
# PURE CORE — tokenizer
# ---------------------------------------------------------------------------
def blank_data(src):
    """Empty out quoted spans and heredoc bodies so DATA is never read as CODE.

    A grep pattern or commit message containing "rm -rf /" must never be
    parsed as an invocation of rm. Pure; bounded by len(src), so it is total.
    """
    return _blank(src)[0]


def _blank(src):
    """Core tokenizer. Returns (blanked_text, clean) where `clean` is True only
    if parsing ended with every quote, substitution and heredoc closed. An
    unbalanced parse means the guard's view may diverge from the shell's, so
    such a line is never auto-approved.
    """
    # Carriage returns are stripped first. Bash includes a trailing \r in a
    # heredoc delimiter word, so a CRLF command desynchronised the delimiter
    # scanner and made it swallow the rest of the input as heredoc body.
    src = src.replace("\r", "")
    out = []
    i, n = 0, len(src)
    state = "N"          # N normal | S single-quote | D double-quote | A $'..'
    heredoc = None       # (delimiter, strip_tabs) once <<EOF is seen
    heredoc_open = False # a heredoc that never met its terminator
    arith = 0            # depth of $((...)) / ((...)) — there, << is a shift
    stack = []           # frames of (saved_state, kind) for open substitutions
    subst = 0            # depth of open command substitutions
    while i < n:
        c = src[i]
        # Command substitution is expanded by the shell even INSIDE double
        # quotes, so `"$(rm -rf ~)"` really does run rm. Treating a quoted span
        # as wholly inert missed that entirely. Entering a substitution returns
        # to code scanning regardless of the current state; the matching close
        # restores whatever state we were in.
        #
        # `$(...)` and backticks are DIFFERENT: parens have distinct open/close
        # tokens, but a backtick is both, so each frame records its kind. A
        # backtick only closes a backtick frame — otherwise a backtick opening a
        # sub nested in `$(` was misread as a close (round 4).
        if state in ("N", "D") and src[i:i + 2] == "$(" and src[i:i + 3] != "$((":
            out.append(" $( ")
            stack.append((state, "p"))
            state = "N"
            subst += 1
            i += 2
            continue
        if state in ("N", "D") and c == "`":
            out.append(" ` ")
            if stack and stack[-1][1] == "b":
                state, _ = stack.pop()
                subst -= 1
            else:
                stack.append((state, "b"))
                state = "N"
                subst += 1
            i += 1
            continue
        if state == "N" and c == ")" and stack and stack[-1][1] == "p" and arith == 0:
            out.append(" ) ")
            state, _ = stack.pop()
            subst -= 1
            i += 1
            continue
        if state == "N":
            if c == "\\":
                nxt = src[i + 1] if i + 1 < n else ""
                # A backslash-newline splices with the EMPTY string in the shell,
                # so `sud\<newline>o` really is `sudo`. Emitting a space here
                # would let that reassemble into an unrecognised command name.
                out.append("" if nxt == "\n" else c + nxt)
                i += 2
                continue
            # Both `$((...))` and the bare arithmetic command `((...))` make a
            # following `<<` a left shift rather than a heredoc.
            if src[i:i + 3] == "$((":
                out.append("$((")
                arith += 1
                i += 3
                continue
            if src[i:i + 2] == "((" and arith == 0 and subst == 0:
                out.append("((")
                arith += 1
                i += 2
                continue
            if arith and src[i:i + 2] == "))":
                out.append("))")
                arith -= 1
                i += 2
                continue
            if c == "$" and src[i + 1:i + 2] == "'":
                out.append("$'")
                state = "A"
                i += 2
                continue
            if c == "'":
                out.append(c)
                state = "S"
                i += 1
                continue
            if c == '"':
                out.append(c)
                state = "D"
                i += 1
                continue
            if src[i:i + 3] == "<<<":
                out.append("<<<")
                i += 3
                continue
            if src[i:i + 2] == "<<" and not arith:
                # `<<` followed by a number is an arithmetic left shift, not a
                # heredoc. Misreading it as a heredoc would swallow every
                # following line as inert data. Whitespace is skipped first,
                # because `<< 4` is the same shift as `<<4`.
                probe = i + 2
                while probe < n and src[probe] in " \t":
                    probe += 1
                if probe < n and src[probe].isdigit():
                    out.append("<<")
                    i += 2
                    continue
                j = i + 2
                strip = False
                if j < n and src[j] == "-":
                    strip = True
                    j += 1
                while j < n and src[j] in " \t":
                    j += 1
                # A heredoc delimiter word ends only at an UNQUOTED whitespace or
                # shell metacharacter; bash allows @ + = : / ! and much more
                # inside it, and GROUPS a quoted or escaped space into the word
                # (`<<"E O F"` -> `E O F`, `<<E\ F` -> `E F`). Quote and
                # backslash characters are removed but their contents (spaces
                # included) join the delimiter. Getting this wrong desynced the
                # terminator and swallowed a trailing `rm -rf ~` as inert body.
                delim = []
                while j < n:
                    d = src[j]
                    if d == "\\":
                        if j + 1 < n:
                            delim.append(src[j + 1])   # escaped char joins word
                            j += 2
                        else:
                            j += 1
                        continue
                    if d in "'\"":
                        quote = d
                        j += 1
                        while j < n and src[j] != quote:
                            delim.append(src[j])       # quoted span joins word
                            j += 1
                        j += 1                          # skip the closing quote
                        continue
                    if d in " \t\n;&|<>()":            # unquoted word terminator
                        break
                    delim.append(d)
                    j += 1
                if delim:
                    heredoc = ("".join(delim), strip)
                    out.append(" <<HEREDOC")
                    i = j
                    continue
                out.append("<<")
                i += 2
                continue
            if c == "\n" and heredoc:
                out.append(c)
                i += 1
                delim, strip = heredoc
                terminated = False
                while i < n:
                    eol = src.find("\n", i)
                    line = src[i:] if eol == -1 else src[i:eol]
                    i = n if eol == -1 else eol + 1
                    probe = line.lstrip("\t") if strip else line
                    if probe == delim:
                        terminated = True
                        break
                heredoc = None
                if not terminated:
                    heredoc_open = True    # reached EOF without the terminator
                continue
            out.append(c)
            i += 1
            continue
        if state == "S":
            if c == "'":
                out.append(c)
                state = "N"
            i += 1
            continue
        if state == "A":
            if c == "\\":
                i += 2
                continue
            if c == "'":
                out.append(c)
                state = "N"
            i += 1
            continue
        if state == "D":
            if c == "\\":
                i += 2
                continue
            if c == '"':
                out.append(c)
                state = "N"
            i += 1
            continue
    clean = (state == "N" and not stack and heredoc is None
             and not heredoc_open)
    return "".join(out), clean


# ---------------------------------------------------------------------------
# PURE CORE — segmentation
# ---------------------------------------------------------------------------
_SEPARATORS = re.compile(r"\$\(|`|\|\||&&|[;|&()\n]")
_ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_NUMERIC = re.compile(r"^-?\d+[smhd]?$")

# Command names the classifier has a rule for. Used to find the real command
# inside an irregular wrapper's argument list.
_KNOWN_COMMANDS = {
    "rm", "find", "git", "curl", "wget", "mkdir", "touch", "sudo", "su", "doas",
    "shred", "srm", "unlink", "truncate", "dd", "diskutil", "shutdown", "reboot",
    "halt", "poweroff", "killall", "pkill", "chflags", "csrutil", "nvram",
    "bless", "rsync", "docker", "podman", "kubectl", "chmod", "chown", "tee",
    "cp", "mv", "install", "ln", "sort", "tar", "unzip", "crontab", "launchctl",
    "tmutil", "defaults", "zip", "sh", "bash", "zsh", "python", "python3",
    "perl", "ruby", "node", "php", "osascript", "awk", "sed", "eval",
}
_BENIGN_WRAPPERS = {
    "env", "command", "exec", "nohup", "time", "builtin",
    "then", "do", "else", "elif", "if", "while", "until",
    # These all run whatever follows them, so they must be transparent to the
    # classifier: `find ... | xargs rm -f` and `timeout 60 rm -rf ~` are an rm.
    "xargs", "timeout", "nice", "ionice", "stdbuf", "setsid",
    "caffeinate", "arch", "chrt", "taskset", "unbuffer",
    # Grouping and negation constructs are transparent to what follows them:
    # `{ rm -rf ~; }` and `! rm -rf ~` both run rm.
    "{", "}", "!", "(", ")",
}

# Wrappers whose argument shape is irregular — they may take positional
# arguments before the command they run (BSD `script -q /dev/null rm -rf ~`).
# Skipping only flags leaves head() pointing at the wrong token, so these get a
# targeted search for the first recognised command name instead.
#
# Privilege-escalation wrappers (sudo/doas/...) MUST NOT appear here: seeing
# *through* them to the inner command is exactly wrong — the escalation itself
# is what must be blocked, so they stay in _HARD_BLOCKED and are matched by
# their own basename. Round 4 caught `doas mkdir` being auto-approved because
# doas had been mislisted here.
_IRREGULAR_WRAPPERS = {"script", "watch", "parallel"}

# Wrapper flags that consume the NEXT token as their value. Without this, the
# value itself is mistaken for the command: `xargs -n 1 rm -f` resolved to `1`.
_WRAPPER_VALUE_FLAGS = {
    "-n", "-I", "-P", "-L", "-s", "-a", "-E", "-d",     # xargs
    "-u", "-S", "--signal", "-k", "--kill-after",       # env / timeout
    "-i", "-o", "-c",                                   # stdbuf / nice / misc
}


def segments(scan):
    """Split a blanked command into individual command segments. Pure."""
    return [s.strip() for s in _SEPARATORS.split(scan) if s.strip()]


def head(seg):
    """Return (command_basename, rest) for one segment. Pure.

    Strips env assignments, benign wrappers *and the wrappers' own flags*,
    directory prefixes, and the alias-defeating backslash, so `/bin/rm`,
    `\\rm`, `FOO=1 rm` and `env -i rm` all resolve to the basename `rm`.
    """
    parts = seg.split()
    idx = 0
    while idx < len(parts):
        p = parts[idx]
        if _ENV_ASSIGN.match(p) or p in _BENIGN_WRAPPERS:
            idx += 1
            # Skip flags belonging to the wrapper itself (env -i, xargs -0,
            # command -p). Without this, `env -i sudo rm -rf /` resolves to
            # the basename "-i" and the real command is never examined.
            while idx < len(parts) and parts[idx].startswith("-"):
                takes_value = parts[idx] in _WRAPPER_VALUE_FLAGS
                idx += 1
                if takes_value and idx < len(parts):
                    # A flag's value is never a bare command name. `env -i` is
                    # boolean, so consuming the following `rm`/`sudo` as its
                    # "value" would hide the real command and hand ALLOW to a
                    # downstream decoy (round 6). Only consume a genuine value.
                    nxt = parts[idx].rsplit("/", 1)[-1].lstrip("\\")
                    if nxt not in _KNOWN_COMMANDS and nxt not in _HARD_BLOCKED:
                        idx += 1
            # `timeout 60 rm ...` and `nice 10 rm ...` take a bare numeric
            # argument before the command they wrap.
            if idx < len(parts) and _NUMERIC.match(parts[idx]):
                idx += 1
            continue
        if p.rsplit("/", 1)[-1] in _IRREGULAR_WRAPPERS:
            # Scan forward for the first token that names a command we can
            # judge; anything before it is the wrapper's own arguments. A
            # hard-blocked binary (an escalator, a disk formatter) found DURING
            # the scan must be caught, not stepped over: round 5 showed
            # `watch pkexec mkdir` skipping past pkexec to auto-approve mkdir.
            for j in range(idx + 1, len(parts)):
                candidate = parts[j].rsplit("/", 1)[-1].lstrip("\\")
                if (candidate in _HARD_BLOCKED
                        or candidate.startswith("mkfs")
                        or candidate.startswith("newfs")):
                    return candidate, " ".join(parts[j + 1:])
                if candidate in _KNOWN_COMMANDS:
                    return candidate, " ".join(parts[j + 1:])
            idx += 1
            continue
        break
    if idx >= len(parts):
        return "", ""
    cmd = parts[idx]
    rest = " ".join(parts[idx + 1:])
    base = cmd.rsplit("/", 1)[-1].lstrip("\\")
    return base, rest


def _has_wrapper_prefix(seg):
    """True if the segment starts with a wrapper COMMAND (env, exec, timeout,
    xargs, script, ...) rather than the real command itself. Pure.

    A leading env-assignment (`FOO=bar cmd`) is not a wrapper - the command is
    unambiguous - so it does not disqualify ALLOW. An actual wrapper does,
    because resolving the command THROUGH it to grant auto-approval is
    unreliable: no heuristic knows every wrapper's flag grammar or the commands
    it can hide.
    """
    for tok in seg.split():
        if _ENV_ASSIGN.match(tok):
            continue
        name = tok.rsplit("/", 1)[-1]
        return name in _BENIGN_WRAPPERS or name in _IRREGULAR_WRAPPERS
    return False


# No leading-whitespace requirement: `build>file` is a redirection too, and
# demanding a space before it let `mkdir build>~/.zshrc` through as a bare mkdir.
_REDIRECT = re.compile(r"(?:\d*|&)(?:>>|>\||>)\s*([^\s;|&()<>]+)")


def redirect_targets(scan):
    """Files a command would write or truncate via redirection. Pure.

    `mkdir build > ~/.zshrc` creates a directory *and* truncates a shell rc.
    Any rule that looks only at the command name misses the second half.
    """
    return [m.group(1) for m in _REDIRECT.finditer(scan) if m.group(1)]


def normalize(target):
    """Collapse `..` segments so traversal cannot disguise a path. Pure.

    `/tmp/../Users` is `/Users`; `build/../../src` is `../src`. Without this,
    a glob for `/tmp/*` happily matches a path that escapes /tmp entirely.
    """
    cleaned = target.rstrip("/") or target
    return posixpath.normpath(cleaned) if cleaned else cleaned


# ---------------------------------------------------------------------------
# PURE CORE — path classification
# ---------------------------------------------------------------------------
_CACHE_GLOBS = [
    "__pycache__", "__pycache__/*", "*/__pycache__", "*/__pycache__/*",
    ".pytest_cache", ".pytest_cache/*", "*/.pytest_cache", "*/.pytest_cache/*",
    ".mypy_cache", ".mypy_cache/*", "*/.mypy_cache", "*/.mypy_cache/*",
    ".ruff_cache", ".ruff_cache/*", "*/.ruff_cache", "*/.ruff_cache/*",
    "dist", "dist/*", "*/dist", "*/dist/*",
    "build", "build/*", "*/build", "*/build/*",
    "node_modules", "node_modules/*", "*/node_modules", "*/node_modules/*",
    ".next", ".next/*", ".turbo", ".turbo/*", ".svelte-kit", ".svelte-kit/*",
    ".parcel-cache", ".parcel-cache/*",
    "coverage", "coverage/*", "htmlcov", "htmlcov/*", ".coverage",
    ".tox", ".tox/*", ".eggs", ".eggs/*",
    "*.egg-info", "*.egg-info/*", "*.pyc", ".DS_Store", "*/.DS_Store",
    "/tmp/*", "/private/tmp/*",
]

_PROTECTED_GLOBS = [
    "/", "~", "~/", "~/*", "$HOME", "$HOME/", "$HOME/*", "/.", "/..",
    # Brace and ~user spellings expand to the same place, and fnmatch compares
    # the unexpanded text, so each spelling needs its own pattern.
    "${HOME}", "${HOME}/", "${HOME}/*", "$USER", "${USER}",
    "~[a-z]*", "~[a-z]*/*",
    "/Users", "/Users/*", "/home", "/home/*",
    "/etc", "/etc/*", "/usr", "/usr/*", "/bin", "/bin/*", "/sbin", "/sbin/*",
    "/opt", "/opt/*", "/System", "/System/*", "/Library", "/Library/*",
    "/var", "/var/*", "/private", "/private/*", "/dev", "/dev/*",
    "/Applications", "/Applications/*", "/Network", "/Network/*", "/cores",
]

_SECRET_GLOBS = [
    "*/.ssh", "*/.ssh/*", ".ssh", ".ssh/*",
    "*/.aws", "*/.aws/*", "*/.gnupg", "*/.gnupg/*",
    "*/.kube", "*/.kube/*", "*/.docker", "*/.docker/*",
    "*/.config/gh", "*/.config/gh/*", "*/.netrc", "*/.npmrc",
    ".env", ".env.*", "*/.env", "*/.env.*",
    "*.tfvars", "*.tfvars.json",
    "/etc/passwd", "/etc/shadow", "/etc/sudoers", "/private/etc/*",
]

_SECRET_TEMPLATES = (".env.example", ".env.sample", ".env.template")


def _matches_any(target, globs):
    """True if target matches any glob. Pure, bounded by len(globs)."""
    return any(fnmatch.fnmatch(target, g) for g in globs)


def is_cache_path(target):
    """True only for regenerable artifacts that are safe to delete.

    A target containing `..` is never treated as cache: fnmatch's `*` crosses
    `/`, so `/tmp/*` would otherwise match `/tmp/../Users`.
    """
    if ".." in target.split("/"):
        return False
    return _matches_any(normalize(target), _CACHE_GLOBS) or _matches_any(target, _CACHE_GLOBS)


def _unquote(target):
    """Remove shell quoting from a path token. Pure.

    The shell strips quotes before opening a file, so `"$HOME/.zshrc"` and
    `$HOME/.zshrc` name the same path and must classify identically.
    """
    return target.replace("'", "").replace('"', "").replace("\\", "")


def is_protected_path(target):
    """True for filesystem/home/system roots that must never be deleted."""
    unquoted = _unquote(target)
    return (_matches_any(normalize(unquoted), _PROTECTED_GLOBS)
            or _matches_any(unquoted, _PROTECTED_GLOBS)
            or _matches_any(target, _PROTECTED_GLOBS))


def is_secret_path(target):
    """True for credential/system locations that must never be read or written.

    Quote characters are stripped from the whole token, not just its ends,
    because the shell removes them mid-word too: `~/.s''sh/id_rsa` opens
    `~/.ssh/id_rsa`.
    """
    unquoted = target.replace("'", "").replace('"', "").replace("\\", "")
    base = unquoted.rsplit("/", 1)[-1]
    if base in _SECRET_TEMPLATES:
        return False          # committed templates are not secrets
    return _matches_any(unquoted, _SECRET_GLOBS) or \
        _matches_any(normalize(unquoted), _SECRET_GLOBS)


# ---------------------------------------------------------------------------
# PURE CORE — per-command rules
# ---------------------------------------------------------------------------
def _targets(args):
    """Non-flag arguments of a command. Pure."""
    return [t for t in args.split() if not t.startswith("-")]


def _classify_rm(args):
    targets = _targets(args)
    if not targets:
        return BLOCK, "rm with no explicit target"
    all_cache = True
    for t in targets:
        if is_protected_path(t):
            return BLOCK, "rm targeting a system or home path: %s" % t
        if not is_cache_path(t):
            all_cache = False
    if all_cache:
        return ALLOW, "rm of regenerable cache/build artifacts only"
    return BLOCK, "rm of a non-cache target - deletions are routed to a human"


def _classify_find(args):
    tokens = args.split()
    if "-delete" in tokens:
        return BLOCK, "find -delete (bulk deletion)"
    # The command after -exec may be path-qualified or alias-escaped
    # (`/bin/rm`, `\rm`), so compare basenames rather than raw substrings.
    for i, tok in enumerate(tokens):
        if tok in ("-exec", "-execdir", "-ok", "-okdir") and i + 1 < len(tokens):
            target = tokens[i + 1].rsplit("/", 1)[-1].lstrip("\\")
            if target in ("rm", "unlink", "shred", "srm", "truncate"):
                return BLOCK, "find %s %s (bulk deletion)" % (tok, target)
            if target in _HARD_BLOCKED:
                return BLOCK, "find %s %s (%s)" % (tok, target, _HARD_BLOCKED[target])
    return DEFER, ""


def _classify_git(args):
    a = " %s " % args
    tokens = args.split()
    if " push " in a or a.rstrip().endswith(" push"):
        if "--force" in a or " -f " in a or a.rstrip().endswith(" -f"):
            return BLOCK, "git force-push (overwrites remote history)"
        if "--delete" in tokens or "-d" in tokens:
            return BLOCK, "git push --delete (removes a remote branch)"
        for t in tokens:
            # `+main` forces the update; `:main` deletes the remote branch.
            if t.startswith("+") and len(t) > 1:
                return BLOCK, "git push with a forcing '+' refspec (rewrites remote history)"
            if t.startswith(":") and len(t) > 1:
                return BLOCK, "git push with a ':' refspec (deletes the remote branch)"
    if tokens and tokens[0] == "rm":
        # `git rm` deletes from the working tree; reuse the rm rules on its targets.
        return _classify_rm(" ".join(tokens[1:]))
    if "checkout" in tokens or "switch" in tokens:
        if any(t in tokens for t in ("--", ".", "-f", "--force", "--discard-changes")):
            return BLOCK, "git checkout/switch that discards working changes"
    if "restore" in tokens:
        return BLOCK, "git restore (discards working or staged changes)"
    # Long-option spellings of the destructive short forms below.
    if "branch" in tokens and ("--delete" in tokens or "-D" in tokens) and \
            ("--force" in tokens or "-D" in tokens):
        return BLOCK, "git branch force-delete (discards unmerged commits)"
    if "gc" in tokens and any(t.startswith("--prune") or t == "--aggressive"
                              for t in tokens):
        return BLOCK, "git gc --prune/--aggressive (drops unreachable objects)"
    destructive = [
        ("reset --hard", "git reset --hard (discards commits and working changes)"),
        ("filter-branch", "git history rewrite"),
        ("filter-repo", "git history rewrite"),
        ("reflog expire", "git reflog expire (destroys recovery points)"),
        ("reflog delete", "git reflog delete (destroys recovery points)"),
        ("update-ref -d", "git update-ref -d"),
        ("gc --prune", "git gc --prune (drops unreachable objects)"),
        ("stash clear", "git stash clear (destroys stashes)"),
        ("stash drop", "git stash drop (destroys a stash)"),
        ("branch -D", "git branch -D (force-deletes a branch)"),
        ("checkout .", "git checkout . (discards working changes)"),
        ("checkout -- .", "git checkout -- . (discards working changes)"),
        ("checkout -f", "git checkout -f (discards working changes)"),
        ("restore .", "git restore . (discards working changes)"),
        ("restore --staged .", "git restore --staged . (discards staged changes)"),
        ("config --global", "git config --global write"),
        ("config --system", "git config --system write"),
    ]
    for needle, reason in destructive:
        if needle in a:
            return BLOCK, reason
    if "clean" in tokens:
        # Flags may be split across arguments (`-d -f`), so every flag token
        # after `clean` is inspected. The previous version indexed the first
        # token blindly and raised IndexError on a bare `git clean -`, which
        # escaped as an unhandled exception and let the whole line through.
        after = tokens[tokens.index("clean") + 1:]
        if any(t.startswith("-") and "f" in t.lower() for t in after):
            return BLOCK, "git clean -f (deletes untracked files)"
    if "worktree" in tokens and "remove" in tokens:
        return BLOCK, "git worktree remove (deletes a working tree)"
    if " rebase" in a:
        if not any(k in a for k in ("--abort", "--continue", "--quit",
                                    "--skip", "--edit-todo")):
            return BLOCK, "git rebase (rewrites history)"
    return DEFER, ""


def _classify_curl(args):
    a = " %s " % args
    sending = ["-X POST", "-X PUT", "-X DELETE", "-X PATCH", "-XPOST", "-XPUT",
               "-XDELETE", "-XPATCH", "--data", "--form", "--upload-file"]
    if any(s in a for s in sending):
        return BLOCK, "curl sending data (possible exfiltration)"
    # curl allows a short option's value to be attached: -d@file, -Ffield=@f,
    # -Tfile. Matching only the space-separated form misses all of these.
    for t in args.split():
        if re.match(r"^-[dFT]", t):
            return BLOCK, "curl sending data (possible exfiltration)"
    # Downloading INTO a protected path overwrites it with remote content - a
    # shell rc rewritten this way executes on the next login.
    for dest in _download_destination(args.split(), ["-o"], ["--output"]):
        if is_protected_path(dest) or is_secret_path(dest):
            return BLOCK, "curl would overwrite a protected path: %s" % dest
    return DEFER, ""


def _download_destination(tokens, short_flags, long_flags):
    """Where a downloader would write its output. Pure."""
    dests = []
    for i, t in enumerate(tokens):
        for flag in short_flags:
            if t == flag and i + 1 < len(tokens):
                dests.append(tokens[i + 1])
            elif t.startswith(flag) and len(t) > len(flag):
                dests.append(t[len(flag):])
        for flag in long_flags:
            if t.startswith(flag + "="):
                dests.append(t.split("=", 1)[1])
            elif t == flag and i + 1 < len(tokens):
                dests.append(tokens[i + 1])
    return dests


def _classify_destructive_flags(base, args):
    """Binaries that destroy data only in combination with a flag. Pure."""
    a = " %s " % args
    if base == "rsync" and "--delete" in a:
        return BLOCK, "rsync --delete (mirrors a source over a target, deleting files)"
    if base in ("docker", "podman"):
        if "prune" in a or " rmi " in a or " volume rm" in a or " system prune" in a:
            return BLOCK, "%s prune/rm (destroys images, volumes or build cache)" % base
        if " down " in a and ("-v" in a.split() or "--volumes" in a):
            return BLOCK, "%s compose down -v (destroys named volumes)" % base
    if base == "kubectl" and " delete " in a:
        return BLOCK, "kubectl delete (destroys live cluster resources)"
    if base in ("chmod", "chown"):
        recursive = any(t in ("-R", "-r", "--recursive") for t in args.split())
        for t in _targets(args):
            if is_protected_path(t):
                return BLOCK, "%s on a system or home path: %s" % (base, t)
        if recursive:
            return BLOCK, "recursive %s (mass permission or ownership change)" % base
    return DEFER, ""


# Interpreters execute whatever text reaches them, through MANY channels: a -c
# argument, a heredoc, a here-string, a pipe, or a positional program (awk).
# blank_data() correctly treats all of those as data — which is exactly why the
# payload has to be recovered from the RAW text and classified on its own.
_INTERPRETER_NAMES = {
    "sh", "bash", "zsh", "dash", "ksh", "fish", "csh", "tcsh",
    "python", "perl", "ruby", "node", "deno", "bun", "php",
    "osascript", "awk", "gawk", "mawk", "nawk", "sed",
    "eval", "source", ".",
}

# Version-qualified spellings (python3.11, perl5.34, php8.2) must resolve to
# the same interpreter, or the whole payload inspection is skipped.
_VERSION_SUFFIX = re.compile(r"[0-9._-]+$")


def is_interpreter(base):
    """True if this command executes text handed to it. Pure."""
    if base in _INTERPRETER_NAMES:
        return True
    return _VERSION_SUFFIX.sub("", base) in _INTERPRETER_NAMES


# The code flag may be BUNDLED with other short options (`bash -lc`,
# `python3 -Bc`), and `env -S` splits its string argument into argv, so it is a
# code channel too. Requiring a lone `-c` token missed every bundled spelling.
_CODE_FLAG_RUNNERS = re.compile(
    r"(?:^|[;|&`(]|\s)"
    r"(?:/\S*/)?[a-z_.]+[0-9._]*\s+"
    r"(?:-{1,2}\w+\s+)*"
    r"-(?:[A-Za-z]*[ceS])\s+"
    r"(.+)$",
    re.DOTALL,
)

# Flags that make an interpreter read its program from stdin. With a pipe in
# front, the payload does not exist yet and cannot be inspected at all.
_STDIN_CODE_FLAGS = {"-s", "-", "--stdin"}

_HERESTRING = re.compile(r"<<<\s*(.+)$", re.DOTALL)

# awk and sed can shell out from inside their program text: `system(...)`,
# piping a value to a shell (`print x | "sh"`), reading a command's output
# (`"cmd" | getline`), or sed's `e` execute command / `s///e` flag. Any of
# these is arbitrary command execution the guard cannot see the target of.
_AWK_SED_SHELLOUT = re.compile(
    r"\bsystem\s*\("
    r'|\|\s*["\'][^"\']*\b(?:sh|bash|zsh|dash|ksh|csh|tcsh)\b'
    r"|\|\s*getline\b"
    r"|(?:^|;|\{)\s*e\s"
    r"|s/[^/]*/[^/]*/[a-z]*e",
    re.MULTILINE,
)


def _unwrap(payload):
    """Strip one layer of shell quoting from a payload. Pure."""
    payload = payload.strip()
    if payload.startswith("$'") or payload.startswith('$"'):
        payload = payload[1:]           # drop the ANSI-C/locale `$` prefix
    for quote in ("'", '"'):
        if payload.startswith(quote):
            closing = payload.find(quote, 1)
            return payload[1:closing] if closing > 0 else payload[1:]
    return payload


def _heredoc_bodies(raw):
    """Every heredoc body in the raw command. Pure."""
    bodies = []
    for match in re.finditer(r"<<-?\s*['\"]?([A-Za-z0-9_.-]+)['\"]?\n", raw):
        delim = match.group(1)
        rest = raw[match.end():]
        end = re.search(r"^\t*%s\s*$" % re.escape(delim), rest, re.M)
        bodies.append(rest[:end.start()] if end else rest)
    return bodies


def _interpreter_payloads(raw, scan):
    """Recover every chunk of text that an interpreter would execute. Pure."""
    payloads = []
    heads = [head(seg)[0] for seg in segments(scan)]
    interpreter_here = any(is_interpreter(b) for b in heads if b)
    # `env -S 'rm -rf ~'` splits its string into argv and runs it, so env is a
    # code channel even though it is otherwise a transparent wrapper.
    if re.search(r"\benv\s+(?:-S|--split-string)", raw):
        interpreter_here = True
    if not interpreter_here:
        return payloads, False

    match = _CODE_FLAG_RUNNERS.search(raw)
    if match:
        payloads.append(_unwrap(match.group(1)))
    payloads.extend(_heredoc_bodies(raw))
    hs = _HERESTRING.search(raw)
    if hs:
        payloads.append(_unwrap(hs.group(1)))
    # eval/source take their program as a positional argument, so it must be
    # lifted out of the raw text before blank_data() empties it.
    evaluated = re.search(r"(?:^|[;|&(]|\s)(?:eval|source|\.)\s+(.+)$", raw, re.DOTALL)
    if evaluated:
        payloads.append(_unwrap(evaluated.group(1)))
    # awk/sed also take their program positionally, but it is another language;
    # the raw line is the best available approximation of "text that will run",
    # and it is scanned for destructive calls rather than re-parsed as shell.
    for base in heads:
        if base and _VERSION_SUFFIX.sub("", base) in ("awk", "gawk", "mawk", "nawk", "sed"):
            payloads.append(raw)
            break
    return payloads, True


def _classify_inline_code(raw, scan, depth):
    """Classify anything an interpreter on this line would run.

    Returns (decision, reason, interpreter_present). The third value keeps the
    ALLOW gate honest: even a harmless-looking interpreter line never earns
    auto-approval.
    """
    payloads, interpreter_here = _interpreter_payloads(raw, scan)
    if not interpreter_here:
        return DEFER, "", False
    if depth >= _MAX_RECURSION:
        return BLOCK, "interpreter payload nested beyond the inspection limit", True

    # An interpreter reading from a pipe executes whatever arrives. The classic
    # `curl ... | bash` cannot be judged from the pipeline text at all, so it is
    # refused outright rather than guessed at.
    for seg in segments(scan):
        base, rest = head(seg)
        if not base or not is_interpreter(base):
            continue
        tokens = rest.split()
        # A bare interpreter, or one told to read its program from stdin
        # (`bash -s`, `python3 -`), executes whatever the pipe delivers.
        if not tokens or any(t in _STDIN_CODE_FLAGS for t in tokens):
            return (BLOCK,
                    "code piped into an interpreter (%s) - the payload cannot be "
                    "inspected before it runs" % base, True)

    # awk/sed can shell out from inside their program, and that program is not
    # shell, so re-classifying it as shell would miss the escape.
    awk_sed = any(_VERSION_SUFFIX.sub("", head(seg)[0]) in
                  ("awk", "gawk", "mawk", "nawk", "sed")
                  for seg in segments(scan) if head(seg)[0])
    if awk_sed and _AWK_SED_SHELLOUT.search(raw):
        return BLOCK, "awk/sed program shells out (arbitrary command execution)", True

    for payload in payloads:
        if not payload or not payload.strip():
            continue
        for needle, why in _DESTRUCTIVE_CODE_CALLS:
            if needle in payload:
                return BLOCK, "interpreter payload calls %s (%s)" % (needle, why), True
        if payload.strip() != raw.strip():        # avoid re-classifying ourselves
            inner, reason = _classify(payload, depth + 1)
            if inner == BLOCK:
                return (BLOCK,
                        "interpreter payload would run a blocked command: %s" % reason,
                        True)
    # Interpreter code is never auto-approved: what it does is not fully knowable.
    return DEFER, "", True


# Destructive library calls reachable from an interpreter's payload.
_DESTRUCTIVE_CODE_CALLS = [
    ("rmtree", "recursive directory deletion"),
    ("os.remove", "file deletion"),
    ("os.unlink", "file deletion"),
    ("os.rmdir", "directory deletion"),
    ("os.system", "arbitrary shell execution"),
    ("subprocess", "arbitrary process execution"),
    ("Popen", "arbitrary process execution"),
    ("unlinkSync", "file deletion"),
    ("rmSync", "recursive directory deletion"),
    ("child_process", "arbitrary process execution"),
    ("File.delete", "file deletion"),
    ("FileUtils.rm", "file deletion"),
    ("system(", "arbitrary shell execution"),
    ("do shell script", "arbitrary shell execution via AppleScript"),
    ("exec(", "arbitrary code execution"),
    ("`", "shell command substitution"),
]


# Commands whose WRITE DESTINATION is an argument rather than a `>` redirection.
# `tee ~/.zshrc` truncates that file just as surely as `> ~/.zshrc` does.
def _write_destinations(base, args):
    """Paths this command would create, overwrite, or truncate. Pure."""
    tokens = args.split()
    positional = [t for t in tokens if not t.startswith("-")]
    if base == "tee":
        return positional
    if base == "dd":
        return [t.split("=", 1)[1] for t in tokens if t.startswith("of=")]
    if base in ("sort", "tar", "unzip"):
        out = []
        for flag in ("-o", "-C", "-d", "-f"):
            if flag in tokens:
                idx = tokens.index(flag)
                if idx + 1 < len(tokens):
                    out.append(tokens[idx + 1])
        return out
    if base in ("cp", "mv", "install", "ln", "rsync"):
        # The final positional argument is the destination.
        return positional[-1:] if len(positional) >= 2 else []
    return []


_WRITE_DESTINATION_BINARIES = {
    "tee", "dd", "cp", "mv", "install", "ln", "sort", "tar", "unzip", "rsync",
}


# Single-flag irreversible wipers: one flag, no confirmation, no undo.
_FLAG_WIPERS = [
    ("crontab", ("-r",), "crontab -r (erases the entire crontab, no confirmation)"),
    ("launchctl", ("remove",), "launchctl remove (unloads a service definition)"),
    ("tmutil", ("delete",), "tmutil delete (destroys Time Machine backups)"),
    ("defaults", ("delete",), "defaults delete (erases application preferences)"),
    ("zip", ("-m",), "zip -m (deletes the original files after archiving)"),
    ("shutdown", ("-h", "-r"), "system power control"),
]


def _classify_wget(args):
    a = " %s " % args
    if any(s in a for s in ("--post", "--method=POST", "--method=PUT", "--body")):
        return BLOCK, "wget sending data (possible exfiltration)"
    for dest in _download_destination(args.split(), ["-O"], ["--output-document"]):
        if is_protected_path(dest) or is_secret_path(dest):
            return BLOCK, "wget would overwrite a protected path: %s" % dest
    return DEFER, ""


_HARD_BLOCKED = {
    "sudo": "privilege escalation (sudo)",
    "sudo-rs": "privilege escalation (sudo-rs)",
    "su": "privilege escalation (su)",
    "doas": "privilege escalation (doas)",
    "please": "privilege escalation (please)",
    "run0": "privilege escalation (run0)",
    "pkexec": "privilege escalation (pkexec)",
    "shred": "secure delete (irreversible)",
    "srm": "secure delete (irreversible)",
    "unlink": "unlink (file deletion)",
    "truncate": "truncate (irreversible data loss)",
    "dd": "dd (raw disk write)",
    "diskutil": "diskutil (destructive disk operation)",
    "shutdown": "system power control",
    "reboot": "system power control",
    "halt": "system power control",
    "poweroff": "system power control",
    "killall": "bulk process termination",
    "pkill": "bulk process termination",
    "chflags": "chflags (file flag mutation)",
    "csrutil": "system security configuration",
    "nvram": "firmware variable mutation",
    "bless": "boot configuration mutation",
}

_ALWAYS_SAFE = {
    "mkdir": "mkdir (creates directories only)",
    "touch": "touch (creates empty files only)",
}


def _classify_segment(base, rest):
    """Decide one command segment. Pure."""
    if base in _HARD_BLOCKED:
        return BLOCK, _HARD_BLOCKED[base]
    if base.startswith("mkfs") or base.startswith("newfs"):
        return BLOCK, "filesystem format (%s)" % base
    if base == "rm":
        return _classify_rm(rest)
    if base == "find":
        return _classify_find(rest)
    if base == "git":
        return _classify_git(rest)
    if base == "curl":
        return _classify_curl(rest)
    if base == "wget":
        return _classify_wget(rest)
    if base in _DESTRUCTIVE_FLAG_BINARIES:
        decision, reason = _classify_destructive_flags(base, rest)
        if decision == BLOCK:
            return decision, reason
    for name, flags, reason in _FLAG_WIPERS:
        if base == name and any(f in rest.split() for f in flags):
            return BLOCK, reason
    if base in _WRITE_DESTINATION_BINARIES:
        for dest in _write_destinations(base, rest):
            if is_protected_path(dest) or is_secret_path(dest):
                return BLOCK, "%s would overwrite a protected path: %s" % (base, dest)
        return DEFER, ""       # a write destination never earns ALLOW
    if base in _ALWAYS_SAFE:
        # mkdir/touch are safe in general, but they still WRITE: touch creates
        # a file and mkdir a directory. Doing so at a secret or system path is
        # the same policy violation the redirect and Write-tool rules block, so
        # it must not be silently auto-approved.
        for t in _targets(rest):
            if is_secret_path(t):
                return BLOCK, "%s at a secret path: %s" % (base, t)
            if is_protected_path(t):
                return BLOCK, "%s at a system or home-root path: %s" % (base, t)
        # Safety net for wrapper mis-anchoring. No heuristic parses every
        # wrapper's flag grammar (env's -i is boolean, its -u takes a value),
        # so head() can resolve to a benign decoy while the real command hides
        # in the arguments (`env -u mkdir sudo reboot`). A genuine mkdir/touch
        # never has a hard-blocked command name as a bare argument, so if one
        # appears, refuse to auto-approve and route the line to the human.
        for t in rest.split():
            name = t.rsplit("/", 1)[-1].lstrip("\\")
            if name in _DANGEROUS_COMMAND_NAMES or _VERSION_SUFFIX.sub("", name) in _INTERPRETER_NAMES:
                return DEFER, ""
        return ALLOW, _ALWAYS_SAFE[base]
    return DEFER, ""


_DESTRUCTIVE_FLAG_BINARIES = {
    "rsync", "docker", "podman", "kubectl", "chmod", "chown",
}

# Every command name the guard has ANY rule for. The mkdir/touch ALLOW safety
# net checks its arguments against this: a genuine mkdir/touch never has one of
# these as a bare argument, so its presence means a wrapper mis-anchored and the
# real command is hiding. Built from the tables so it can never fall out of sync
# with them (round 8: crontab -r and docker prune slipped a hand-picked subset).
_DANGEROUS_COMMAND_NAMES = (
    set(_HARD_BLOCKED)
    | set(_DESTRUCTIVE_FLAG_BINARIES)
    | set(_WRITE_DESTINATION_BINARIES)
    | set(_INTERPRETER_NAMES)
    | {name for name, _flags, _reason in _FLAG_WIPERS}
    | {"rm", "find", "git", "dd", "curl", "wget"}
)


def classify(command):
    """Decide a whole command line. Pure and total.

    Returns (decision, reason). BLOCK wins over everything; ALLOW is granted
    only when the entire line is understood and unambiguously safe; everything
    else DEFERs to the human.

    A bug in this function must never let a command through. Any unexpected
    exception is converted into DEFER, so the human still sees a prompt rather
    than the guard silently failing open.
    """
    try:
        return _classify(command, 0)
    except Exception as exc:                      # noqa: BLE001 - deliberate
        return DEFER, "guard error (%s) - routed to a human" % type(exc).__name__


def _classify(command, depth):
    if not command or not command.strip():
        return DEFER, ""
    scan, clean = _blank(command)

    # Interpreter payloads must be examined before anything else: the tokenizer
    # deliberately empties quoted spans and heredoc bodies, which would
    # otherwise hide the entire body of `sh -c '...'`, `bash <<EOF`, or
    # `bash <<< '...'`.
    inline, inline_reason, inline_present = _classify_inline_code(command, scan, depth)
    if inline == BLOCK:
        return BLOCK, inline_reason

    # Whole-line checks. Secret paths are matched against the RAW text as well
    # as the blanked scan: quoting a path is ordinary shell usage, and the
    # blanked copy of `cat "$HOME/.ssh/id_rsa"` contains no path at all.
    for source in (scan, command):
        for token in source.replace("=", " ").split():
            if is_secret_path(token):
                return BLOCK, "command references a secret or system path: %s" % token
    for marker in (">/dev/disk", "> /dev/disk", ">/dev/rdisk", "> /dev/rdisk",
                   "of=/dev/disk", "of=/dev/rdisk"):
        if marker in scan:
            return BLOCK, "write or redirect to a raw disk device"

    # Redirection writes to its target. `mkdir build > ~/.zshrc` is a truncation
    # wearing a directory-creation costume, so targets are classified in their
    # own right and their presence alone disqualifies the line from ALLOW.
    # Redirect targets are read from the raw text as well: a quoted target
    # collapses to an empty pair of quotes in the blanked copy, so
    # `> "$HOME/.zshrc"` would otherwise be checked as "".
    redirects = redirect_targets(scan) + redirect_targets(command)
    for target in redirects:
        if is_protected_path(target) or is_secret_path(target):
            return BLOCK, "redirection would overwrite a protected path: %s" % target

    decisions = []
    wrapped = False
    for seg in segments(scan):
        base, rest = head(seg)
        if not base:
            continue
        if _has_wrapper_prefix(seg):
            wrapped = True
        decision, reason = _classify_segment(base, rest)
        if decision == BLOCK:
            return BLOCK, reason
        decisions.append((decision, reason))

    # ALLOW is deliberately hard to earn. It requires a single segment, fully
    # recognised, with no redirection and no inline code anywhere on the line.
    #
    # A wrapper prefix (env/exec/timeout/...) DISQUALIFIES a line from ALLOW,
    # even when head() resolved a safe-looking command: seeing THROUGH a wrapper
    # to grant auto-approval is inherently unreliable, because no heuristic can
    # know every wrapper's flag grammar or every command it might hide. Rounds
    # 4-9 were all facets of this. Capping wrapped segments at DEFER closes the
    # entire class at once - the human simply sees the command instead of it
    # being auto-approved. Anything less than a direct, clean command falls
    # through to the human.
    if (len(decisions) == 1
            and decisions[0][0] == ALLOW
            and not redirects
            and not inline_present
            and not wrapped
            and clean):
        return ALLOW, decisions[0][1]
    return DEFER, ""


def decide_event(event):
    """Map a Claude-Code / Codex style hook event to a decision. Pure.

    Both harnesses deliver `{"tool_name": ..., "tool_input": {...}}`. A file
    tool (Read/Edit/Write) is checked against the secret-path list; a Bash tool
    is classified. Anything else defers. Harnesses with a different event shape
    (e.g. Antigravity's `run_command`) map their event to `classify()` directly
    in their own adapter shell rather than through this helper.
    """
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input", {}) or {}
    if tool in ("Read", "Edit", "Write", "NotebookEdit"):
        path = tool_input.get("file_path", "")
        if path and is_secret_path(path):
            return BLOCK, "access to a secret or system path is denied: %s" % path
        return DEFER, ""
    if tool == "Bash":
        return classify(tool_input.get("command", ""))
    return DEFER, ""


# This module is the PURE, TOOL-AGNOSTIC engine. It has no I/O and no __main__.
# Each tool adapter under tools/<name>/hooks/ wraps it in a thin "shell" that
# reads that harness's event format on stdin and emits that harness's decision
# format. Those standalone hook files are generated from THIS file by
# scripts/sync_from_core.py, so the classification logic never diverges.


# Google Antigravity shell. Antigravity's PreToolUse hook receives the proposed
# tool call as JSON on stdin and returns a decision as JSON on stdout:
#   {"decision": "deny",  "reason": "..."}   -> blocked
#   {"decision": "allow"}                      -> auto-approved
#   {"decision": "ask"}                        -> human is prompted (our DEFER)
# Register it with matcher "run_command" (Antigravity's shell tool).
#
# Verified from antigravity.google/docs/hooks that the hook exists, runs before
# execution, reads stdin JSON, and returns a decision with these values. The
# UNVERIFIED detail is the exact field that carries the shell command text, so
# this shell probes the common locations and, if it cannot find a command,
# returns "ask" — the human still sees it. It never fails open.
def _extract_command(event):
    # Try the documented/likely shapes in order; first hit wins.
    ti = event.get("tool_input") or event.get("toolInput") or {}
    for holder in (ti, event.get("params") or {}, event.get("arguments") or {}, event):
        if isinstance(holder, dict):
            for key in ("command", "cmd", "commandLine", "command_line", "script"):
                val = holder.get(key)
                if isinstance(val, str) and val.strip():
                    return val
    return None


def main():
    import json
    import sys

    try:
        event = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "ask"}))   # can't parse -> human decides
        return 0

    command = _extract_command(event)
    if command is None:
        # Not a shell command we can read (or a different tool). Let Antigravity's
        # own permission engine handle it.
        return 0

    decision, reason = classify(command)

    if decision == BLOCK:
        print(json.dumps({"decision": "deny", "reason": "ToolWarden: %s" % reason}))
    elif decision == ALLOW:
        print(json.dumps({"decision": "allow"}))
    else:
        print(json.dumps({"decision": "ask"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
