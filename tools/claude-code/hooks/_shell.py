#!/usr/bin/env python3
# Claude Code shell. Reads a PreToolUse event on stdin; emits Claude Code's
# decision format. Relies on the inlined core for classify()/decide_event().
#
# Claude Code contract:
#   BLOCK  -> exit 2, reason on stderr (shown to the model)
#   ALLOW  -> print {"hookSpecificOutput":{...,"permissionDecision":"allow"}}, exit 0
#   DEFER  -> exit 0 with no output (normal permission prompt continues)
def main():
    import json
    import sys

    try:
        event = json.load(sys.stdin)
    except Exception:
        return 0          # unparseable event -> defer, never brick the harness

    decision, reason = decide_event(event)

    if decision == BLOCK:
        sys.stderr.write("BLOCKED: %s\n" % reason)
        sys.stderr.write(
            "This command is banned by your guard policy. Do NOT retry it or "
            "rephrase it. Use the reversible staging tool for deletions, or "
            "hand the exact command to a human to run.\n"
        )
        return 2
    if decision == ALLOW:
        json.dump({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "allow",
                "permissionDecisionReason": reason,
            }
        }, sys.stdout)
        sys.stdout.write("\n")
        return 0
    return 0              # DEFER -> normal permission prompt


if __name__ == "__main__":
    raise SystemExit(main())
