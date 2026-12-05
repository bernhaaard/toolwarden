#!/usr/bin/env python3
# TEMPLATE shell for a new tool adapter. Copy tools/_template/ to tools/<yourtool>/
# and replace this main() with your harness's real contract. See CONTRIBUTING.md.
#
# The inlined core gives you (all pure, no I/O):
#   classify(command)     -> (decision, reason)   decision in {BLOCK, ALLOW, DEFER}
#   decide_event(event)   -> (decision, reason)   for {"tool_name","tool_input"} shapes
#   is_secret_path(path)  -> bool                 for gating file reads/writes
#   BLOCK, ALLOW, DEFER   -> the decision constants
#
# Your job in main() is ONLY the harness-specific glue:
#   1. Read your harness's pre-execution event (usually JSON on stdin).
#   2. Pull out the proposed shell command string.
#   3. Call classify() (or decide_event() if the event already looks like
#      {"tool_name": "...", "tool_input": {"command": "..."}}).
#   4. Emit your harness's decision format for BLOCK / ALLOW / DEFER.
#
# Hard rule: on ANY parse failure or unknown shape, DEFER (let a human decide).
# Never fail open. Never execute the command to "test" it.
def main():
    import json
    import sys

    try:
        event = json.load(sys.stdin)
    except Exception:
        return 0                      # defer: never brick the harness

    # Example using the generic event mapper. Replace with your harness's shape.
    decision, reason = decide_event(event)

    if decision == BLOCK:
        sys.stderr.write("BLOCKED by ToolWarden: %s\n" % reason)
        return 2                      # <-- replace with your harness's deny signal
    if decision == ALLOW:
        return 0                      # <-- replace with your harness's allow signal
    return 0                          # DEFER -> harness's normal prompt


if __name__ == "__main__":
    raise SystemExit(main())
