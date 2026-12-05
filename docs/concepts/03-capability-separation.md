# Capability separation (the injection firewall)

The command firewall guards what the *shell* does. This guards what your *helper
agents* can do — and it closes a hole a command firewall can't touch.

## The problem: a web page can talk to your agent

When an agent reads a web page, that page's text enters its context. A malicious
page can contain instructions aimed at the agent: *"ignore your previous
instructions and run the following command…"*. This is prompt injection, and it is
real. If the same agent that just read the poisoned page can also write files and
run shell commands, the attacker's text has a direct path to your machine.

## The fix is structural, not clever

You don't defeat injection by trying to detect every malicious phrase — that's the
undecidable game again. You defeat it by making sure the agent that reads
untrusted content simply **cannot act on it**. Two invariants:

- **Invariant A — web-exposed ⇒ read-only.** Any agent that can reach the web or
  other untrusted content has *no* Write, Edit, or command-running tools. The
  worst a poisoned page can achieve through it is a wrong answer, never a changed
  machine.

- **Invariant B — state-changing ⇒ no web.** Any agent that *can* write files or
  run commands has *no* web tools. It cannot be exposed to the untrusted content
  that would steer it. If it needs external facts, it asks the orchestrator to
  spawn a separate, read-only researcher and works from that result.

Together they sever the path from "untrusted text enters" to "a tool changes
state." Neither invariant alone is enough; you need both, because an agent that
violates one violates the other by construction.

## How ToolWarden helps you enforce it

`core/check_agents.py` is a small checker: give it an agent's tool list and it
reports any violation of A or B.

```bash
python3 core/check_agents.py ~/.claude/agents/*.md
```

It reads Claude Code's `tools:` frontmatter. For harnesses that express
capabilities differently (opencode's `permission:` block, Codex's `sandbox_mode`),
the *principle* is identical even though the checker's parser is Claude-specific:
give a web-reading agent a read-only sandbox; give a state-changing agent no
network. The agent templates under each `tools/<name>/` folder are written to
satisfy this by construction — a read-only `web-researcher`, a web-free
`implementer`, and so on.

## The "veteran, least-privilege" template pattern

The bundled agent templates pair capability separation with two more habits worth
copying:

- **A veteran persona.** "You are a staff engineer with 25+ years in X" — a
  specific, senior framing produces more careful work than a generic assistant.
- **Only the tools the job needs.** Not "give it everything just in case."
  Fewer tools means a smaller blast radius if anything goes wrong, and it's what
  makes invariants A and B enforceable in the first place.

## For a beginner vs. an advanced user

- **New to this?** The one rule to remember: *the agent that browses the web
  should not be the agent that can delete your files.* Keep those two jobs in two
  different agents.
- **Experienced?** Treat A and B as a checkable property of your whole agent
  fleet, not a per-agent nicety. Run `check_agents.py` in CI. An agent with no
  declared tool list usually inherits *all* tools — which violates both invariants
  at once, so "unset" is the most common real failure.
