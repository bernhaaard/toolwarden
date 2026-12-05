# `_template/` — adapter skeleton for a new tool

Copy this directory to `tools/<yourtool>/` to add ToolWarden support for another
coding harness. The shared engine in `core/` does the thinking; your adapter only
supplies the harness-specific glue.

## What an adapter needs

| File | Purpose |
|---|---|
| `hooks/_shell.py` | **The only code you write.** A thin `main()` that reads your harness's pre-exec event and emits its decision format. Edit the copy here. |
| `hooks/guard.py` | **Generated** — do not write by hand. `sync_from_core.py` produces it from `core/guard_core.py` + your `_shell.py`. |
| `README.md` | Install guide: where the config lives, how to wire the hook, how to test. |
| `<config>.example.*` | A minimal example config that registers `hooks/guard.py`, using `<ABSOLUTE_PATH_TO>` placeholders. |
| `SETUP.md` *(optional)* | A paste-able guided-setup prompt for that harness. |
| `agents/*.example.*` *(optional)* | Hardened, capability-separated agent templates in that harness's format. |

## Steps

1. `cp -r tools/_template tools/<yourtool>`
2. Rewrite `hooks/_shell.py`'s `main()` for your harness. It may use everything
   the core defines: `classify(command) -> (decision, reason)`,
   `decide_event(event)`, `is_secret_path(path)`, and `BLOCK`/`ALLOW`/`DEFER`.
   **Hard rule:** on any parse failure or unknown shape, `DEFER` (let a human
   decide). Never fail open. Never execute the command to test it.
3. Regenerate the standalone guard:
   ```bash
   python3 scripts/sync_from_core.py
   ```
4. Prove the embedded engine still passes the full corpus:
   ```bash
   python3 scripts/verify_embedded.py
   ```
5. Smoke-test your shell's I/O contract by piping a real event through it and
   checking the decision — never by executing a command.
6. Write the `README.md` and a `<config>.example.*`. Run the leak gate:
   ```bash
   python3 scripts/verify_shareable.py
   ```
7. Add your tool to the support matrix in the root `README.md`.

See `CONTRIBUTING.md` for the full contract and the primary-source rule (never
invent a harness's config keys from memory — verify them from official docs).
