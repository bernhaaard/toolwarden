#!/usr/bin/env python3
"""Verify every file in this repo is safe to publish.

ToolWarden is a PUBLIC repository. Nothing that identifies a person, an employer,
a private project, a real machine path, or a credential may ever be committed.
This scanner is a hard gate: run it before every commit and before any push.

## Two kinds of check

1. GENERIC structural patterns (below) that name no specific person or org —
   credential shapes, absolute home paths carrying a real username, and email
   addresses. These are safe to keep in this committed file.

2. A PRIVATE denylist of the exact terms YOU must never leak — your name, your
   employer, colleagues, private project slugs. Those literals must NEVER live in
   a committed file (a committed blocklist of private names is itself the leak).
   So they are loaded at runtime from, in order:
     * the TOOLWARDEN_DENYLIST environment variable, and
     * a gitignored `.env` file at the repo root (TOOLWARDEN_DENYLIST=...).
   Copy `.env.example` to `.env` and fill in your terms. `.env` is gitignored and
   never committed. See the README and CONTRIBUTING.

Usage:
    python3 scripts/verify_shareable.py                 # scan the whole repo
    python3 scripts/verify_shareable.py <file> [<file>] # scan specific files
    python3 scripts/verify_shareable.py --strict         # also FAIL if no denylist is configured

Exit 0 = clean, 1 = findings (or --strict with an empty denylist), 64 = usage.
"""
import os
import re
import sys

# --- GENERIC structural patterns (name no one; safe to commit) ---------------
# Canonical placeholders are allowed so docs and test fixtures can show a shape.
_PLACEHOLDER = r"(?:you|user|username|example|me|someone|anon|alice|bob|dev|test|USERNAME|YOU)"

GENERIC = [
    (re.compile(r"(?<![A-Za-z0-9_])/Users/(?!" + _PLACEHOLDER + r"(?![a-z0-9_-]))[a-z][a-z0-9_.-]+"),
     "absolute macOS home path with a real username"),
    (re.compile(r"(?<![A-Za-z0-9_])/home/(?!" + _PLACEHOLDER + r"(?![a-z0-9_-]))[a-z][a-z0-9_.-]+"),
     "absolute Linux home path with a real username"),
    # A real email. Placeholder locals and fake/test or file-extension "TLDs" are
    # excluded so docs and security fixtures do not trip the gate.
    (re.compile(r"(?<![A-Za-z0-9._%+-])(?!you@|user@|me@|example@|someone@|test@)"
                r"[A-Za-z0-9._%+-]+@(?!example\.|evil\.|your-|placeholder|localhost)"
                r"[A-Za-z0-9.-]+\.(?!tld|test|example|invalid|local|localdomain|txt|md|json|"
                r"py|js|ts|jsx|tsx|sh|toml|yml|yaml|cfg|ini|log|lock|env|key|pem)[A-Za-z]{2,}"),
     "email address"),
    # Credential-shaped tokens.
    (re.compile(r"(sk-|ghp_|gho_|github_pat_|AKIA|xox[baprs]-)[A-Za-z0-9_-]{10,}"),
     "credential-shaped token"),
]

# Files/dirs the scanner should not read.
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "dist", "build"}
SKIP_EXT = {".pyc", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".ico"}
# Never scan the private denylist source itself — it literally contains the terms.
SKIP_FILES = {"verify_shareable.py", ".env"}


def repo_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_denylist(root):
    """Collect private terms from the env var and a gitignored .env file.

    Comma- and newline-separated; surrounding quotes stripped; '#' comments and
    blank lines ignored. Returns a de-duplicated list, case preserved (matching
    is case-insensitive).
    """
    raw_values = []

    env = os.environ.get("TOOLWARDEN_DENYLIST", "")
    if env:
        raw_values.append(env)

    env_path = os.path.join(root, ".env")
    if os.path.isfile(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    if key.strip() == "TOOLWARDEN_DENYLIST":
                        raw_values.append(value.strip())
        except OSError:
            pass

    terms = []
    seen = set()
    for blob in raw_values:
        blob = blob.strip().strip('"').strip("'")
        for term in re.split(r"[,\n]", blob):
            term = term.strip().strip('"').strip("'")
            if not term or term.startswith("#"):
                continue
            low = term.lower()
            if low not in seen:
                seen.add(low)
                terms.append(term)
    return terms


def build_patterns(denylist):
    patterns = list(GENERIC)
    for term in denylist:
        # Literal, case-insensitive substring match. Use distinctive terms.
        patterns.append((re.compile(re.escape(term), re.IGNORECASE),
                         "private denylisted term"))
    return patterns


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name in SKIP_FILES:
                continue
            if os.path.splitext(name)[1] in SKIP_EXT:
                continue
            yield os.path.join(dirpath, name)


def scan(path, patterns):
    findings = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                for pattern, label in patterns:
                    for match in pattern.finditer(line):
                        findings.append((lineno, label, match.group(0)))
    except (UnicodeDecodeError, OSError):
        return []          # unreadable/binary -> nothing to leak in text form
    return findings


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("-")]
    strict = "--strict" in argv[1:]
    root = repo_root()

    denylist = load_denylist(root)
    patterns = build_patterns(denylist)

    if not denylist:
        sys.stderr.write(
            "WARNING: no private denylist configured. Only generic PII patterns "
            "are active; your custom terms (name, employer, project slugs) are "
            "NOT being checked. Copy .env.example to .env and fill in "
            "TOOLWARDEN_DENYLIST. See the README.\n\n")
        if strict:
            sys.stderr.write("--strict: refusing to pass with an empty denylist.\n")
            return 1
    else:
        print("Private denylist: %d term(s) loaded (from env and/or .env)." % len(denylist))

    paths = args if args else list(iter_files(root))

    total = 0
    for path in sorted(paths):
        findings = scan(path, patterns)
        if findings:
            total += len(findings)
            print("FAIL %s - %d finding(s):" % (path, len(findings)))
            for lineno, label, text in findings:
                print("  line %d: %s -> %r" % (lineno, label, text))

    if total:
        print("\n%d finding(s) must be removed before publishing." % total)
        return 1
    print("Clean: no private or machine-local data detected across %d file(s)."
          % len(paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
