# ToolWarden for opencode

Defense-in-depth guardrails for [opencode](https://opencode.ai).

opencode plugins are JavaScript/TypeScript, so the guard can't be Python
end-to-end. To keep **one** canonical decision engine instead of a parallel JS
classifier that could drift, the plugin shells out to the shared Python core.

Two layers, both verified against opencode's API
(`opencode.ai/docs/plugins`, `/docs/permissions`, and `packages/plugin/src/index.ts`):

1. **The plugin** (`plugin/guard.js`) — the intelligent layer. It hooks
   `tool.execute.before`, reads the proposed bash command at `output.args.command`,
   forwards it to the Python engine, and **throws to abort** on a dangerous
   verdict. That throw is the block.
2. **Declarative `permission.bash`** (`opencode.example.json`) — a second,
   independent line of defense and the allow/ask convenience the plugin
   deliberately leaves to config.

## What's here

| Path | What it is |
|---|---|
| `plugin/guard.js` | The opencode plugin (blocks dangerous bash) |
| `hooks/guard.py` | The Python engine it calls (generated from `core/`) |
| `opencode.example.json` | `permission` + plugin guidance to merge into your config |
| `agents/reviewer.example.md` | A hardened, capability-separated agent template |
| `SETUP.md` | A paste-able guided-setup prompt for opencode |

## Install

Requirements: opencode, `python3`, and Node (opencode's own runtime).

1. Copy `plugin/guard.js` to `~/.config/opencode/plugin/guard.js` (global) or
   `.opencode/plugin/guard.js` (project). A plugin file is auto-loaded by
   presence.
2. Set the environment variable `TOOLWARDEN_GUARD_PY` to the absolute path of
   `tools/opencode/hooks/guard.py` in this repo. (The plugin reads it; keeping the
   path in the environment keeps it out of the committed file.)
3. Merge the `permission` block from `opencode.example.json` into your
   `opencode.json`.

## Test it without running anything

The Python helper takes a command string and prints a verdict line:

```bash
printf 'sudo rm -rf /' | python3 hooks/guard.py; echo "exit=$?"
# -> BLOCK<TAB>privilege escalation (sudo)   exit=2
printf 'git status'     | python3 hooks/guard.py; echo "exit=$?"
# -> DEFER                                    exit=0
```

Nothing is executed — the command is a string handed to the classifier.

## Fail-safe behavior

If the Python helper can't be reached (e.g. `python3` missing), the plugin
**defers** rather than blocking every command or silently allowing — opencode's
declarative `permission.bash` still applies. Confirm the helper runs at install
time so the intelligent layer is actually active.

## The engine

`hooks/guard.py` is generated from [`../../core/guard_core.py`](../../core/guard_core.py).
Edit the core and run `python3 ../../scripts/sync_from_core.py`.
