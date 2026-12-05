#!/usr/bin/env python3
"""Prove every generated adapter guard still passes the full corpus.

`sync_from_core.py` guarantees the generated `tools/*/hooks/guard.py` files are
byte-identical (in their core section) to `core/guard_core.py`. This goes one
step further and *executes the corpus against the generated file itself* — so we
know the engine that actually ships in each adapter classifies exactly as the
tested core does. What ships is what is tested.

Each generated `guard.py` inlines the whole engine, so it exposes `classify`,
`blank_data`, `decide_event`, etc. We copy it into a temp dir as `guard_core.py`
(the module name the corpus imports) alongside the corpus, and run it.

Usage: python3 scripts/verify_embedded.py
Exit 0 = all adapters pass, 1 = a failure.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE_DIR = os.path.join(ROOT, "core")
SUITES = ["test_guard.py", "test_check_agents.py"]


def main():
    guards = sorted(glob.glob(os.path.join(ROOT, "tools", "*", "hooks", "guard.py")))
    if not guards:
        print("no generated guards found under tools/*/hooks/guard.py")
        return 0

    failed = False
    for guard in guards:
        tool = guard.split(os.sep)[-3]
        workdir = tempfile.mkdtemp(prefix="tw-embedded-%s-" % tool)
        try:
            # The generated guard inlines the engine; expose it under the module
            # name the corpus imports.
            shutil.copy(guard, os.path.join(workdir, "guard_core.py"))
            # test_guard imports check_agents indirectly? No — but keep both
            # suites self-contained by copying the real check_agents alongside.
            shutil.copy(os.path.join(CORE_DIR, "check_agents.py"),
                        os.path.join(workdir, "check_agents.py"))
            for suite in SUITES:
                shutil.copy(os.path.join(CORE_DIR, suite),
                            os.path.join(workdir, suite))

            # Sanity: the generated file must at least compile.
            with open(guard, "r", encoding="utf-8") as fh:
                try:
                    compile(fh.read(), guard, "exec")
                except SyntaxError as exc:
                    print("FAIL %s does not compile: %s" % (tool, exc))
                    failed = True
                    continue

            ok = True
            for suite in SUITES:
                proc = subprocess.run(
                    [sys.executable, suite],
                    cwd=workdir, capture_output=True, text=True,
                )
                if proc.returncode != 0:
                    ok = False
                    failed = True
                    print(proc.stdout[-1500:])
                    print(proc.stderr[-1500:])
            print("%s %-14s (corpus run against generated guard)"
                  % ("PASS" if ok else "FAIL", tool))
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    if failed:
        print("\nAt least one adapter's embedded engine failed. Do not ship.")
        return 1
    print("\nEvery adapter's embedded engine passes the full corpus.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
