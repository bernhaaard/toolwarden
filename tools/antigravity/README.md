# ToolWarden for Google Antigravity

Defense-in-depth guardrails for [Google Antigravity](https://antigravity.google).

Antigravity has a real `PreToolUse` hook that runs before a tool executes, reads
JSON on stdin, and returns a decision of `deny` / `allow` / `ask`. ToolWarden
registers a hook on the shell tool (`run_command`) that classifies the proposed
command with the shared engine and denies the dangerous ones.

> **Verification status (read this).** Antigravity launched late 2025 and is
> fast-moving. Confirmed from `antigravity.google/docs/hooks`: the Hooks feature
> exists, `PreToolUse` fires before execution, hooks read stdin JSON and return a
> decision with values `deny`/`allow`/`ask`. **Not** byte-confirmed from raw
> docs: the exact `hooks.json` structure and the exact field that carries the
> command string. The guard shell therefore probes several likely field names and
> **falls back to `ask`** (human decides) if it can't read a command — it never
> fails open. Also note a reported upstream reliability bug where allow-listed
> commands still prompt; a *deny* is what matters for safety and is what this
> guard emits. Verify against your installed version and open an issue if the
> schema differs.

## What's here

| Path | What it is |
|---|---|
| `hooks/guard.py` | The command firewall (generated from `core/` — do not edit here) |
| `hooks.example.json` | The `PreToolUse` wiring for `~/.gemini/config/hooks.json` or `.agents/hooks.json` |
| `rules.example.md` | A `GEMINI.md`-style policy briefing for the agent |
| `SETUP.md` | A paste-able guided-setup prompt for Antigravity |

## Install

Requirements: Antigravity and `python3`.

1. Open `hooks.example.json`, replace `<ABSOLUTE_PATH_TO>` with the real path to
   this repo, and place it at `~/.gemini/config/hooks.json` (global) or
   `.agents/hooks.json` (workspace). If a hooks file already exists, merge the
   `PreToolUse` entry into it.
2. Copy the body of `rules.example.md` into your `~/.gemini/GEMINI.md` (or a
   `.agents/rules/` file) so the agent knows the policy up front.
3. Also set Antigravity's own permission posture as a second layer: a **Deny**
   list for `command(sudo)`, `command(rm -rf)`, etc., and "Request Review" as the
   terminal execution policy. `Deny > Ask > Allow` in Antigravity's engine.

## Test it without running anything

```bash
echo '{"tool_input":{"command":"git push --force origin main"}}' | python3 hooks/guard.py
# -> {"decision": "deny", "reason": "ToolWarden: git force-push (overwrites remote history)"}
echo '{"tool_input":{"command":"mkdir -p src/new"}}' | python3 hooks/guard.py
# -> {"decision": "allow"}
```

The command is a string handed to the classifier — nothing executes.

## MCP and the permissions engine

Antigravity gates MCP tools through the same permissions engine (default: Ask).
See the repo's [`docs/catalog/`](../../docs/catalog/) for which MCP servers are
safe to allow and which deserve to stay on Ask.

## The engine

`hooks/guard.py` is generated from [`../../core/guard_core.py`](../../core/guard_core.py).
Edit the core and run `python3 ../../scripts/sync_from_core.py`.
