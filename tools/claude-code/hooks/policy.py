#!/usr/bin/env python3
"""SessionStart hook: brief the agent on the active guard policy.

Without this, the agent discovers the rules by getting blocked, then often
retries variants of the blocked command - wasting the session and hammering the
guard. Telling it the rules up front prevents that entirely.

This text is a safe default. If you tune the guard's rule tables, update this
briefing to match so the agent's mental model stays in sync with what the guard
actually enforces.
"""
import json

POLICY = """\
SAFETY GUARD ACTIVE - a PreToolUse hook inspects every command before it runs.
Know these rules up front; do NOT discover them by trial and error, and NEVER
retry a command after it is blocked - switch approach or hand it to the user.

DELETIONS: only regenerable artifacts may be deleted automatically
(node_modules, build, dist, caches, *.pyc, temp files). Every other deletion is
blocked. Use a reversible staging tool (e.g. stage-delete) - it moves files to a
dated staging folder instead of destroying them.

ALWAYS BLOCKED - hand these to the user: sudo/su/doas and other privilege
escalation, rm on home or system paths, dd/mkfs/disk formatting,
shutdown/reboot, killall/pkill, git force-push (including a '+' or ':' refspec),
git reset --hard, rebase, filter-branch, reflog expire, clean -f, git rm,
git restore, checkout that discards changes, curl/wget that SEND data, and any
access to .env files, SSH keys, cloud credentials, or system directories.

ALSO BLOCKED - destruction that does not name a delete command: redirection
that overwrites a protected path (> ~/.zshrc), rsync --delete, recursive
chmod/chown, docker/podman prune, kubectl delete, and inline interpreter code
(sh -c, python -c) whose payload would do any of the above.

NOTE ON PATHS: '..' traversal does not bypass a rule - paths are normalized
before they are checked. Do not attempt to reach a protected location that way.

When a command is blocked, the message states what matched and what to do
instead. Follow it. Do not rephrase and retry.\
"""

print(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": POLICY,
    }
}))
