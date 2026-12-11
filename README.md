# ToolWarden

**Defense-in-depth guardrails and battle-tested templates for AI coding agents.**

*Battle-tested* here means: the design comes from a guard-hook setup that has run
in the author's daily agent work since March 2026, and every rule in this repo is
tested through the classifier — commands go in as text, none is executed. That
local setup keeps evolving and may be ahead of this repo; an idea moves over only
after a critical review of how it is best implemented.

Give your coding agent a firewall: a hook that inspects **every** shell command
*before* it runs and hard-blocks anything that could destroy your data, leak your
secrets, or wreck your machine — plus the reference templates (agents, skills,
hooks, config) to build the best setup for how *you* work.

One hardened decision engine, four coding tools, and a clear path to add more.

```bash
# Test the guard — nothing is executed, the command is only examined:
echo '{"tool_name":"Bash","tool_input":{"command":"sudo rm -rf /"}}' \
  | python3 tools/claude-code/hooks/guard.py
# -> blocked: "privilege escalation (sudo)"
```

## Why this exists

A capable coding agent with shell access can, in a single mistaken or
prompt-injected command, delete a project, force-push over history, or read your
SSH key. The usual answers are "approve every command by hand" (exhausting) or
"let it run" (dangerous). ToolWarden is the third option: an intelligent guard
that blocks the genuinely destructive, auto-allows the plainly safe, and asks you
about everything in between — so you keep your flow *and* your files.

## Supported tools

| Tool | Pre-exec hook | Status |
|---|---|---|
| **[Claude Code](tools/claude-code/)** | `PreToolUse` | ✅ Complete — self-contained setup prompt + full template set |
| **[Codex CLI](tools/codex/)** | `PreToolUse` | ✅ Verified adapter — hook, config, sub-agent, setup prompt |
| **[opencode](tools/opencode/)** | `tool.execute.before` | ✅ Verified adapter — JS plugin over the shared engine + config |
| **[Antigravity](tools/antigravity/)** | `PreToolUse` | ✅ Verified adapter — hook + rules + setup prompt (see its caveats) |
| *your tool* | — | ➕ [Add one](CONTRIBUTING.md) via `tools/_template/` |

Every adapter was built from **primary-source research** of that harness's real
hook API — no invented config keys. Where a detail couldn't be byte-confirmed
(noted honestly in that adapter's README), the shell **fails safe to "ask"**,
never open.

## Two ways to use it

**A — Paste the setup prompt (guided, zero prerequisites).**
Each tool has a paste-able prompt (`tools/<tool>/SETUP-GUARDS.md` or `SETUP.md`).
Drop it into a fresh session of that agent. It interviews you, installs a guard
tuned to how you actually work, teaches you hooks from zero, and never changes a
file until you approve a written plan. Claude Code's is fully self-contained (the
guard code is embedded).

**B — Install the templates directly (DIY).**
Know what you want? Each `tools/<tool>/README.md` shows exactly how to wire the
hook and copy the templates. Requirements are just that tool and `python3`.

## What's in the box

```
core/            The shared, tool-agnostic engine — classify() + agent checker + the corpus
docs/
  how-hooks-work.md    5-minute mental model
  concepts/            Why it's built this way — one idea per file
  catalog/             Which MCP servers, CLIs, and plugins to expose, and how safely
tools/
  claude-code/   Flagship: self-contained prompt, guard, policy, agents, skills, QoL hooks
  codex/  opencode/  antigravity/   Verified per-harness adapters
  _template/     Skeleton for adding a new tool
scripts/         Leak scanner, core→adapter sync, and embedded-corpus verifier
```

- **`core/`** holds the one decision engine. "Is this command dangerous?" has the
  same answer whichever harness asks, so the logic lives in exactly one place.
- **`tools/<name>/`** is the *only* per-harness part: how that tool registers a
  hook, its config format, and its agent/skill/config templates.
- Each adapter's `guard.py` is **generated** from the core, and a verifier proves
  the generated copy still passes the full test corpus — so nothing drifts.

## How the guard is built

Five defense-in-depth layers ([the concept](docs/concepts/01-defense-in-depth.md)):
the command firewall, a session policy briefing, reversible deletion + backups,
capability separation for helper agents, and the harness's own permission engine
underneath. The firewall itself rests on four ideas
([the invariants](docs/concepts/02-four-invariants.md)): deny-by-default, a pure
classifier you can test without executing, ask-don't-guess, and honesty about the
undecidability limit (Rice's theorem).

## How it was hardened

The engine went through **12 rounds of adversarial review** — an agent whose only
job was to find command strings the guard would wrongly allow. The rounds reported
**72 bypasses** (18, 21, 11, 4, 3, then single digits). Each was verified by
evaluating the string through the pure classifier — *never* by running it. Every
one that was still open was fixed and pinned in the test corpus, until a full
round found nothing. The
round-by-round record is in [HARDENING-LOG.md](HARDENING-LOG.md); the corpus in
[`core/test_guard.py`](core/test_guard.py) is that history made executable.

**The honest limit:** this is strong evidence, not proof. No program can decide in
general whether a command is dangerous. What covers the bypasses never found is
the load-bearing default — anything unrecognized is routed to a human, never
auto-run. See [verify-without-executing](docs/concepts/05-verify-without-executing.md).

## Verify it yourself

```bash
cd core && python3 test_guard.py && python3 test_check_agents.py   # the corpus
python3 scripts/verify_embedded.py     # every adapter's engine passes the corpus
python3 scripts/verify_shareable.py    # no private data anywhere in the tree
```

Every fixture is a **string** handed to the classifier. No command in the corpus
is ever executed — including the destructive ones. That's the whole point.

## Keeping the repo publish-safe (do this before you fork/commit)

This repo is public, so it must never contain your name, employer, colleagues,
private project names, real home paths, or credentials. Two safeguards:

1. **Generic PII patterns** (credential shapes, real home paths, emails) are
   always on in `scripts/verify_shareable.py`.
2. **Your private denylist** — the exact terms *you* must never leak — lives in a
   **gitignored `.env`**, never in a committed file. (A committed list of private
   names would itself be the leak.) Set it up once:

   ```bash
   cp .env.example .env
   # edit .env: put your name, employer, private slugs in TOOLWARDEN_DENYLIST
   python3 scripts/verify_shareable.py --strict   # fails if the tree contains any of them
   ```

   `.env` is gitignored; `.env.example` holds only placeholders. To enforce it
   automatically, install the pre-commit hook so no commit can slip past:
   ```bash
   cp scripts/pre-commit.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
   ```
   Every `git commit` then runs the scanner first and refuses anything private.


## Contributing

Adding a coding tool is designed to be cheap — write one thin shell, reuse the
whole engine. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). Use it, change it, share it.
