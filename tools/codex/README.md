# ToolWarden for OpenAI Codex CLI

Defense-in-depth guardrails for the [Codex CLI](https://github.com/openai/codex).

Codex exposes a real pre-execution hook (`PreToolUse`) that can **deny** a shell
command before it runs, with the *same* event shape Claude Code uses
(`tool_name` + `tool_input.command`). So ToolWarden's shared engine decides Codex
commands with the same battle-tested logic — only the thin shell differs.

> Sourced from OpenAI's official Codex docs (`learn.chatgpt.com/docs/hooks`,
> `/docs/config-file/config-advanced`). One detail is **unverified**: whether the
> hook payload arrives on stdin or argv. The shell reads stdin and falls back to
> `argv[1]`, and defers on any parse failure, so a wrong assumption fails safe
> (a human still sees the command), never open. Confirm on your installed Codex
> version and open an issue if it differs.

## What's here

| Path | What it is |
|---|---|
| `hooks/guard.py` | The command firewall (generated from `core/` — do not edit here) |
| `config.example.toml` | The `[[hooks.PreToolUse]]` wiring to merge into `~/.codex/config.toml` |
| `agents/pr-explorer.example.toml` | A hardened read-only sub-agent template |
| `SETUP.md` | A paste-able guided-setup prompt for Codex |

## Install

Requirements: Codex CLI and `python3`.

1. Open `config.example.toml`, replace `<ABSOLUTE_PATH_TO>` with the real path to
   this repo, and merge the `[[hooks.PreToolUse]]` block into `~/.codex/config.toml`
   (or the JSON equivalent in `~/.codex/hooks.json`).
2. Codex records trust against the hook script's hash and will ask you to review
   it on first run. That is expected — review it and approve.
3. Optionally add the declarative execution-policy rules shown in
   `config.example.toml` as a second, hook-independent layer.

## Test it without running anything

```bash
echo '{"tool_name":"Bash","tool_input":{"command":"sudo rm -rf /"}}' | python3 hooks/guard.py; echo "exit=$?"
```

Expect a `permissionDecision: deny` JSON line and exit 2. The command is a
string handed to the classifier — nothing executes.

## Sub-agents

Codex sub-agents are TOML files in `~/.codex/agents/`. `pr-explorer.example.toml`
shows the capability-separation pattern: a read-only explorer with
`sandbox_mode = "read-only"` so it cannot mutate state. Give web-exposed agents
read-only sandboxes; give state-changing agents no network.

## The engine

`hooks/guard.py` is generated from [`../../core/guard_core.py`](../../core/guard_core.py).
Edit the core and run `python3 ../../scripts/sync_from_core.py`.
