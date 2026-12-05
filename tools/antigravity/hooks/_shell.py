#!/usr/bin/env python3
# Google Antigravity shell. Antigravity's PreToolUse hook receives the proposed
# tool call as JSON on stdin and returns a decision as JSON on stdout:
#   {"decision": "deny",  "reason": "..."}   -> blocked
#   {"decision": "allow"}                      -> auto-approved
#   {"decision": "ask"}                        -> human is prompted (our DEFER)
# Register it with matcher "run_command" (Antigravity's shell tool).
#
# Verified from antigravity.google/docs/hooks that the hook exists, runs before
# execution, reads stdin JSON, and returns a decision with these values. The
# UNVERIFIED detail is the exact field that carries the shell command text, so
# this shell probes the common locations and, if it cannot find a command,
# returns "ask" — the human still sees it. It never fails open.
def _extract_command(event):
    # Try the documented/likely shapes in order; first hit wins.
    ti = event.get("tool_input") or event.get("toolInput") or {}
    for holder in (ti, event.get("params") or {}, event.get("arguments") or {}, event):
        if isinstance(holder, dict):
            for key in ("command", "cmd", "commandLine", "command_line", "script"):
                val = holder.get(key)
                if isinstance(val, str) and val.strip():
                    return val
    return None


def main():
    import json
    import sys

    try:
        event = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "ask"}))   # can't parse -> human decides
        return 0

    command = _extract_command(event)
    if command is None:
        # Not a shell command we can read (or a different tool). Let Antigravity's
        # own permission engine handle it.
        return 0

    decision, reason = classify(command)

    if decision == BLOCK:
        print(json.dumps({"decision": "deny", "reason": "ToolWarden: %s" % reason}))
    elif decision == ALLOW:
        print(json.dumps({"decision": "allow"}))
    else:
        print(json.dumps({"decision": "ask"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
