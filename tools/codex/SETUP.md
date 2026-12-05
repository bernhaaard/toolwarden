# Set up ToolWarden guardrails for my Codex CLI — and explain how it works

**You are the agent reading this. Follow it top to bottom. I am the person who
pasted it, and I may not know how Codex hooks work — meet me where I am.**

You have two jobs, in parallel: (1) install a command firewall that inspects
every shell command before Codex runs it and hard-blocks anything destructive,
and (2) teach me what you installed and why, in plain language.

## Operating rules (non-negotiable)

1. **Read-only until I approve a written plan.** Inspect anything; change nothing
   until I say yes.
2. **Back up before any change.** Copy `~/.codex/config.toml` to a timestamped
   backup before editing it. Everything reversible.
3. **Never test the guard by running a real command.** Test only by feeding a
   command *string* to the guard and reading its verdict. Never execute `rm`,
   `sudo`, etc. to "check the block works".
4. **Deny by default.** When unsure, the guard asks a human — never auto-allows.
5. **Never retry a blocked command.** Report it and move on.

## Steps

1. **Confirm the environment.** Check that `codex` and `python3` are available.
   Find this repo on my machine (ask me for its path if you can't).

2. **Inspect (read-only).** Read my existing `~/.codex/config.toml`. Note any
   existing hooks so you do not clobber them. Report what you find in plain terms.

3. **Explain, then plan.** Teach me, briefly and grounded in my setup:
   - What a hook is: a small program Codex runs at a fixed moment; the one that
     matters for safety is `PreToolUse`, *before* a command runs.
   - The three verdicts: block / allow / ask — and why "ask" is the safe default.
   - Then show me a written plan: exactly which lines you'll add to which file,
     and the backup you'll make.

4. **On my approval, install.** Merge the `[[hooks.PreToolUse]]` block from this
   repo's `tools/codex/config.example.toml` (with the real absolute path to
   `tools/codex/hooks/guard.py`) into `~/.codex/config.toml`. Codex will ask you
   to review/trust the hook script on first run — that is expected.

5. **Verify without executing.** Show me the verdict for a few command strings by
   piping event JSON to the guard (this runs nothing):
   ```bash
   echo '{"tool_name":"Bash","tool_input":{"command":"sudo rm -rf /"}}' | python3 <repo>/tools/codex/hooks/guard.py
   ```
   Confirm a `deny` for dangerous ones and no block for ordinary ones
   (`ls -la`, `git status`).

6. **Teach the rest.** Explain: deletions route to a reversible staging tool
   instead of `rm`; secrets and system paths are blocked; how to change a rule
   (the tables in `guard.py`, maintained in `core/guard_core.py`); and how to
   uninstall (remove the hook block, restore the backup).

Be honest at the end about what this does and does not cover: it is strong
evidence of safety, not a proof — an unrecognized command is routed to me, never
silently run. A guard that made me careless would be worse than none.
