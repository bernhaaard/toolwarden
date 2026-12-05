#!/usr/bin/env python3
"""Generate each tool adapter's self-contained guard from the shared core.

A hook file has to be a SINGLE file a user can drop into their config dir — it
cannot `import` a package that isn't installed. So each adapter ships a
standalone `hooks/guard.py` that is the pure engine (`core/guard_core.py`)
inlined, followed by a thin, tool-specific shell.

To keep the classification logic from ever diverging between adapters, those
standalone files are GENERATED here rather than hand-maintained:

    generated guard.py  =  core/guard_core.py  +  tools/<name>/hooks/_shell.py

The `_shell.py` template supplies only the harness-specific `main()` (reading
that harness's event format, emitting its decision format). It may rely on
everything the core defines: `classify`, `decide_event`, `is_secret_path`, and
the `BLOCK` / `ALLOW` / `DEFER` constants.

Usage:
    python3 scripts/sync_from_core.py           # regenerate all adapters
    python3 scripts/sync_from_core.py --check    # exit 1 if any is stale
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(ROOT, "core", "guard_core.py")

GENERATED_HEADER = (
    "#!/usr/bin/env python3\n"
    "# ---------------------------------------------------------------------------\n"
    "# GENERATED FILE - DO NOT EDIT.\n"
    "# Produced by scripts/sync_from_core.py from:\n"
    "#   core/guard_core.py            (the shared, tool-agnostic engine)\n"
    "# + tools/%(tool)s/hooks/_shell.py (this harness's thin shell)\n"
    "# Edit those sources and re-run:  python3 scripts/sync_from_core.py\n"
    "# ---------------------------------------------------------------------------\n"
)


def strip_shebang(text):
    lines = text.splitlines(keepends=True)
    if lines and lines[0].startswith("#!"):
        lines = lines[1:]
    return "".join(lines)


def render(tool, core_src, shell_src):
    header = GENERATED_HEADER % {"tool": tool}
    body = strip_shebang(core_src).rstrip("\n")
    shell = strip_shebang(shell_src).strip("\n")
    return "%s\n%s\n\n\n%s\n" % (header, body, shell)


def main(argv):
    check_only = "--check" in argv
    with open(CORE, "r", encoding="utf-8") as fh:
        core_src = fh.read()

    shells = sorted(glob.glob(os.path.join(ROOT, "tools", "*", "hooks", "_shell.py")))
    if not shells:
        print("no _shell.py templates found under tools/*/hooks/")
        return 0

    stale = []
    for shell_path in shells:
        tool = shell_path.split(os.sep)[-3]
        with open(shell_path, "r", encoding="utf-8") as fh:
            shell_src = fh.read()
        target = os.path.join(os.path.dirname(shell_path), "guard.py")
        new = render(tool, core_src, shell_src)
        old = ""
        if os.path.exists(target):
            with open(target, "r", encoding="utf-8") as fh:
                old = fh.read()
        rel = os.path.relpath(target, ROOT)
        if new == old:
            print("OK    %s" % rel)
            continue
        if check_only:
            stale.append(rel)
            print("STALE %s" % rel)
            continue
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(new)
        print("WROTE %s" % rel)

    if check_only and stale:
        print("\n%d generated guard(s) are stale. Run: python3 scripts/sync_from_core.py"
              % len(stale))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
