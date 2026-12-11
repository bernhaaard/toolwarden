# Security policy

ToolWarden is a guard for AI coding agents, so a way around it is a security bug.
Reports are welcome.

## Reporting a vulnerability

Please report privately through GitHub's private vulnerability reporting: the
**Report a vulnerability** button on this repository's security page. Do not open
a public issue for a bypass.

A useful report contains:

- the exact command string,
- the adapter it went through (Claude Code, Codex CLI, opencode, Antigravity) or
  `core/` directly,
- what the guard did with it and what you expected.

Test the way this project does: hand the string to the classifier and read the
result. Do not execute the command.

## What counts

- A command string the guard auto-allows although it destroys data, escalates
  privileges, rewrites history, leaks secrets or switches the guard off.
- A way to make an adapter fail open, so that a command runs although the engine
  did not allow it.
- Private or machine-local data in this repository that the leak scanner missed.

Not a vulnerability: a dangerous command that is routed to the human ("ask").
That is the designed floor for everything the classifier does not recognise. A
safe command that gets blocked is a false positive; open a normal issue for it.

## What to expect

One person maintains this in spare time. You get an acknowledgement, then a fix
or an explanation. Fixed bypasses are pinned in the test corpus and, if you
want, credited in [HARDENING-LOG.md](HARDENING-LOG.md). There is no bounty.

## Supported versions

Only the latest commit on `main`.
