# How hooks work (start here)

You do not need to know anything about hooks to use ToolWarden — the setup prompt
handles it. But if you want the mental model, it takes five minutes.

## A hook is just a small program your agent runs automatically

Not magic, not AI — an ordinary script. Your coding agent (Claude Code, Codex,
opencode, Antigravity) pauses at a fixed moment, runs your script, looks at the
answer, and continues or stops based on it. That's the whole idea. All the power
is in **which moment** it runs.

## The moment that matters for safety

Every harness has several moments a hook can attach to — when a session starts,
when it ends, before the agent uses a tool, after it uses one. The one that
provides *safety* is **before a tool is used**, because that is the only moment
where stopping something is still possible. Afterwards, the file is already gone.

Each harness names this event a little differently, but the idea is identical:

| Harness | The "before a command runs" hook |
|---|---|
| Claude Code | `PreToolUse` |
| Codex CLI | `PreToolUse` (also `PermissionRequest`) |
| opencode | `tool.execute.before` (a plugin hook) |
| Antigravity | `PreToolUse` |

ToolWarden attaches its command firewall to exactly this moment on each.

## The three answers a guard can give

When the guard sees a proposed command, it returns one of three verdicts:

- **Block** — no, this is dangerous; refuse it.
- **Allow** — yes, this is plainly safe; run it without asking.
- **Ask (defer)** — show the human a prompt and let them decide.

The most important design choice is the **default** — what happens to a command
that matches nothing. ToolWarden's default is **ask**. That way a command nobody
anticipated still stops for a human instead of being auto-run. Safety comes from
the *default being safe*, not from having a perfect list of bad commands.

## Why the guard reads text but never runs it

The guard is a **pure function**: a command string goes in, a verdict comes out,
and nothing is touched. That single property is what lets it be tested against
hundreds of dangerous commands without ever running one — feeding it the string
`"rm -rf /"` is exactly as safe as feeding it `"hello"`, because in both cases it
is only *examining text*. This is why you should be suspicious of any "guard" that
tests itself by actually running dangerous commands. See
[`concepts/05-verify-without-executing.md`](concepts/05-verify-without-executing.md).

## Where hooks live

Each harness stores its config in its own place (`~/.claude/settings.json`,
`~/.codex/config.toml`, `opencode.json`, `~/.gemini/config/hooks.json`). The
per-tool README under `tools/<name>/` tells you exactly where and how to wire it.

## Next

- The five short concept docs in [`concepts/`](concepts/) explain *why* the guard
  is built the way it is — one idea each.
- To just install it, go to your harness's folder under
  [`../tools/`](../tools/) and follow its README, or paste its setup prompt.
