# Contributing to ToolWarden

The most valuable contributions are: **(1) a new tool adapter**, **(2) a closed
guard bypass**, and **(3) a sharper template**. The repo is structured to make the
first one cheap and the second one safe.

## The golden rules

1. **Never commit private data.** No real names, emails, employer or project
   names, absolute home paths, or credentials. Set up the gate once, then run it
   before every commit:
   ```bash
   cp .env.example .env      # then edit .env: add YOUR name/employer/private slugs
   python3 scripts/verify_shareable.py --strict
   ```
   The scanner has two halves: **generic** PII patterns (credential shapes, real
   home paths, emails) that ship in the committed script and name no one; and
   **your private denylist** loaded at runtime from the gitignored `.env` (the
   `TOOLWARDEN_DENYLIST` variable). The private terms never live in a committed
   file — a committed blocklist of private names would itself be the leak.
   `.env.example` holds only placeholders. If the scanner flags a legitimate
   placeholder, make the placeholder canonical (`you`, `example`, `someone`)
   rather than weakening the scanner.

   **Make it automatic** — install the pre-commit hook so no commit can slip past
   the scanner:
   ```bash
   cp scripts/pre-commit.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
   ```
   Every `git commit` now runs the scanner first and refuses the commit if
   anything private is present.

2. **Verify hook APIs from primary sources — never from memory.** Every adapter's
   config keys and hook contract must come from that harness's *official docs or
   source*, cited. Do not transplant one tool's config shape onto another. If you
   can't confirm a detail live, say so in the adapter's README and make the shell
   **fail safe to "ask"** for that case.

3. **Never fail open, never execute to test.** On any parse failure or unknown
   event shape, an adapter shell must `DEFER` (let a human decide). Test a guard
   only by feeding it command *strings* and reading the verdict — never by running
   a real command.

4. **Edit the core, not the generated files.** The classification logic lives in
   `core/guard_core.py`. The `tools/*/hooks/guard.py` files are generated; a
   hand-edit there will be overwritten by the next sync.

## Adding a new tool adapter

1. **Research first.** Find the harness's pre-execution hook (the moment *before*
   a command runs) from official docs. Confirm: how to register an external
   command hook, how the event is delivered (stdin JSON? argv?), and how to signal
   deny / allow / ask. Cite your sources in the adapter README.

2. **Scaffold.**
   ```bash
   cp -r tools/_template tools/<yourtool>
   ```

3. **Write the shell.** Edit `tools/<yourtool>/hooks/_shell.py` — only the
   `main()`. It may use everything the core exposes: `classify(command)`,
   `decide_event(event)`, `is_secret_path(path)`, and `BLOCK`/`ALLOW`/`DEFER`.
   Keep it thin: read the event, pull out the command, decide, emit the harness's
   format. Fail safe to DEFER.

4. **Generate and verify.**
   ```bash
   python3 scripts/sync_from_core.py      # produces tools/<yourtool>/hooks/guard.py
   python3 scripts/verify_embedded.py      # runs the full corpus against it
   ```

5. **Smoke-test the I/O contract.** Pipe a real event through your `guard.py` and
   check the decision for a block, an allow, and a defer case. Never execute a
   command to test.

6. **Write the docs.** A `README.md` (install steps + how-to-test + verification
   caveats), a `<config>.example.*` using `<ABSOLUTE_PATH_TO>` placeholders, and
   optionally a `SETUP.md` guided prompt and hardened agent templates in that
   harness's format.

7. **Wire it into the tree.** Add a row to the support matrix in the root
   `README.md`. Run `python3 scripts/verify_shareable.py`. Open the PR.

## Improving the guard (closing a bypass)

The guard is hardened by adversarial review. If you find a command the guard
wrongly allows or defers when it should block:

1. **Confirm it against the code, not by running it.** Add the string to the
   right list in `core/test_guard.py` (`MUST_BLOCK`, `MUST_NOT_ALLOW`, etc.) and
   watch it fail.
2. **Fix the cause in `core/guard_core.py`**, not a special-case for the one
   input. Prefer a structural fix (a whole class) over a pattern for one string.
3. **Re-run the corpus** (`cd core && python3 test_guard.py`) — your case passes
   and nothing regresses, including the `ORDINARY_WORK` false-positive guard.
4. **Re-sync** (`python3 scripts/sync_from_core.py`) so every adapter inherits the
   fix.

A closed bypass with a permanent fixture is one of the best contributions here.

## Improving templates

Agent, skill, and config templates must stay **generic and least-privilege**.
- Agents must satisfy [capability separation](docs/concepts/03-capability-separation.md):
  web-exposed ⇒ read-only, state-changing ⇒ no web. For Claude Code format:
  ```bash
  python3 core/check_agents.py tools/claude-code/agents/*.md
  ```
- No personal, private, or work-specific content. If it wouldn't be safe on a
  stranger's machine, it doesn't belong here.

## Style

- Python: standard library only in anything that ships as a hook (no `pip
  install`, no `jq`). Keep the core pure — no I/O outside the adapter shells.
- Docs: plain language, one idea per file, honest about limits.

Thank you for making agent setups safer.
