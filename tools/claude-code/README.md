# ToolWarden for Claude Code

Defense-in-depth guardrails and reference templates for [Claude Code](https://claude.com/claude-code).
This is the flagship, fully-working adapter.

## Two ways to use it

**A. Paste the prompt (guided, zero prerequisites).**
Open [`SETUP-GUARDS.md`](SETUP-GUARDS.md), copy the whole file, paste it into a
fresh Claude Code session. It interviews you, installs a guard tuned to how you
actually work, and teaches you hooks from zero — never changing a file until you
approve a written plan. It is fully self-contained (the guard code is embedded),
so it works even without this repo.

**B. Install the templates directly (DIY).**
If you know what you want, wire the pieces in yourself — see *Install* below.

## What's here

| Path | What it is |
|---|---|
| `SETUP-GUARDS.md` | The self-contained, paste-able setup prompt |
| `hooks/guard.py` | The command firewall (generated from `core/` — do not edit here) |
| `hooks/policy.py` | `SessionStart` briefing so the agent knows the rules up front |
| `hooks/notify.py` | *(optional)* desktop/terminal notification |
| `hooks/format-on-save.py` | *(optional)* auto-format an edited file |
| `tools/stage-delete` | Reversible deletion — moves targets to a dated staging dir |
| `agents/*.md` | Hardened, least-privilege agent templates (capability-separated) |
| `skills/*/SKILL.md` | Starter skill templates |
| `settings.example.json` | Commented hook wiring to merge into your settings |

## Install (path B)

Everything is invoked through `python3`, so no execute bit is needed on the
Python hooks. Requirements: Claude Code and `python3`. No `jq`, no packages.

1. **The guard + policy (the safety core).** Open `settings.example.json`,
   replace `<ABSOLUTE_PATH_TO>` with the real path to this repo on your machine,
   and **merge** the `hooks` block into `~/.claude/settings.json`. Do not
   overwrite an existing `hooks` section — add alongside it.
   - `PreToolUse` with an empty `matcher` is the firewall; it must see every call.
   - `SessionStart` runs `policy.py`.

2. **Reversible deletion.** Put `tools/stage-delete` on your `PATH` and make it
   executable:
   ```bash
   cp tools/stage-delete ~/.local/bin/stage-delete
   chmod +x ~/.local/bin/stage-delete
   ```

3. **Agents (optional but recommended).** Copy the templates you want into
   `~/.claude/agents/`. They follow capability separation — verify any agent set
   with:
   ```bash
   python3 ../../core/check_agents.py ~/.claude/agents/*.md
   ```

4. **Skills (optional).** Copy a skill directory into `~/.claude/skills/`.

5. **Quality-of-life hooks (optional).** The `Notification`, `Stop`, and
   `PostToolUse` blocks in `settings.example.json`. Delete any you don't want.

## Test the guard without running anything

The guard is a pure function: it examines a command, it never runs it. Feed it a
test event and read the verdict (exit 2 = blocked):

```bash
echo '{"tool_name":"Bash","tool_input":{"command":"rm -rf /"}}' | python3 hooks/guard.py; echo "exit=$?"
```

Nothing is executed — `rm -rf /` here is a *string* handed to the classifier.

## Uninstall

Remove the `hooks` entries you added from `~/.claude/settings.json`. If the setup
prompt made a backup (it always does before mutating), restore from
`~/.claude/backups/<timestamp>/`.

## Where the guard logic lives

`hooks/guard.py` is **generated** from the shared engine in
[`../../core/guard_core.py`](../../core/guard_core.py) plus this adapter's thin
shell (`hooks/_shell.py`). Edit the core, then run
`python3 ../../scripts/sync_from_core.py`. The same engine is hardened over 12
adversarial rounds — see the repo root [README](../../README.md).
