# Set up ToolWarden guardrails for my opencode — and explain how it works

**You are the agent reading this. Follow it top to bottom. I am the person who
pasted it, and I may not know how opencode plugins work — meet me where I am.**

Two jobs, in parallel: (1) install a plugin that inspects every shell command
before opencode runs it and hard-blocks anything destructive, and (2) teach me
what you installed and why, plainly.

## Operating rules (non-negotiable)

1. **Read-only until I approve a written plan.** Inspect anything; change nothing
   until I say yes.
2. **Back up before any change.** Copy my `opencode.json` before editing.
3. **Never test the guard by running a real command.** Test only by feeding a
   command *string* to the Python helper and reading its verdict.
4. **Deny by default; never retry a blocked command.**

## Steps

1. **Confirm the environment.** Check `opencode`, `python3`, and `node` are
   present. Find this repo on my machine (ask if unsure).

2. **Inspect (read-only).** Read my `opencode.json` (project and
   `~/.config/opencode/`) and any existing `plugin/` directory. Report what's
   there so we don't clobber it.

3. **Explain, then plan.** Teach me briefly:
   - opencode plugins are small JS/TS files that run at fixed moments. The one
     that matters for safety is `tool.execute.before` — it runs *before* a tool
     executes and can throw to abort it.
   - Why the plugin calls a Python engine (one shared, tested classifier for
     every tool, instead of a JS copy that could drift).
   - The declarative `permission.bash` layer as a second line of defense.
   - Then show me the written plan: which files you'll add/where, and the backup.

4. **On my approval, install.** Copy `tools/opencode/plugin/guard.js` to
   `~/.config/opencode/plugin/guard.js`; set `TOOLWARDEN_GUARD_PY` to the absolute
   path of `tools/opencode/hooks/guard.py`; merge the `permission` block from
   `tools/opencode/opencode.example.json` into my config.

5. **Verify without executing.** Show me verdicts for a few command strings:
   ```bash
   printf 'sudo rm -rf /' | python3 <repo>/tools/opencode/hooks/guard.py
   printf 'git status'     | python3 <repo>/tools/opencode/hooks/guard.py
   ```
   Confirm BLOCK for dangerous, DEFER for ordinary. Confirm the helper is
   reachable so the plugin's intelligent layer is actually active (if it isn't,
   the plugin fails safe to the permission config — tell me if so).

6. **Teach the rest.** How the plugin blocks (throws), how to change a rule
   (`core/guard_core.py`, then re-sync), and how to uninstall (remove the plugin
   file and the permission block, restore the backup).

Be honest at the end about coverage: strong evidence, not proof; unrecognized
commands are routed to me, never silently run.
