# Set up ToolWarden guardrails for my Antigravity — and explain how it works

**You are the agent reading this. Follow it top to bottom. I am the person who
pasted it, and I may not know how Antigravity hooks work — meet me where I am.**

Two jobs, in parallel: (1) install a `PreToolUse` hook that inspects every
terminal command before Antigravity runs it and hard-blocks anything
destructive, and (2) teach me what you installed and why, plainly.

## Operating rules (non-negotiable)

1. **Read-only until I approve a written plan.**
2. **Back up before any change.** Copy any hooks/rules file before editing.
3. **Never test the guard by running a real command** — feed a command *string*
   to the guard and read its verdict.
4. **Deny by default; never retry a blocked command.**
5. **Be honest that Antigravity is new** — verify the hook schema against my
   installed version before relying on it, and tell me what you could and could
   not confirm.

## Steps

1. **Confirm the environment.** Check `python3` is available and locate this repo
   (ask me if unsure). Confirm my Antigravity version.

2. **Inspect (read-only).** Look for existing hooks (`~/.gemini/config/hooks.json`
   or `.agents/hooks.json`), rules (`~/.gemini/GEMINI.md`, `.agents/rules/`), and
   my permission settings. Report what's there.

3. **Verify the hook schema.** Before trusting the example, check my installed
   Antigravity's hook format (its docs or config) and reconcile it with
   `tools/antigravity/hooks.example.json`. If the field carrying the command
   differs from what the guard shell probes, tell me — the guard fails safe to
   "ask", but I'd rather it read the command correctly.

4. **Explain, then plan.** Teach me: a hook is a small program Antigravity runs
   before a tool; `PreToolUse` can return deny/allow/ask; "ask" is the safe
   default. Then show me the written plan and the backup.

5. **On my approval, install.** Merge the `PreToolUse` block from
   `hooks.example.json` (real absolute path to `hooks/guard.py`) into my hooks
   file; copy the `rules.example.md` policy into my `GEMINI.md`; and set a
   **Deny** list in Antigravity's own permissions (`command(sudo)`,
   `command(rm -rf)`, ...) as a second layer.

6. **Verify without executing.** Show me verdicts for command strings:
   ```bash
   echo '{"tool_input":{"command":"git push --force origin main"}}' | python3 <repo>/tools/antigravity/hooks/guard.py
   ```
   Confirm deny for dangerous, allow/ask for ordinary.

7. **Teach the rest.** Reversible deletion, how to change a rule
   (`core/guard_core.py`, then re-sync), how to uninstall.

Close honestly: strong evidence, not proof; unrecognized commands are routed to
me; and Antigravity's newness means the schema is worth re-checking over time.
