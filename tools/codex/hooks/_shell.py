#!/usr/bin/env python3
# Codex CLI shell. Codex delivers a PreToolUse event whose shape matches Claude
# Code's (`tool_name`, `tool_input.command` for Bash), so the same core decides
# it. Codex reads the verdict as JSON on stdout with permissionDecision
# "deny"/"allow"; a deny may also be signalled by exit code 2.
#
# Verified against OpenAI's Codex docs (learn.chatgpt.com/docs/hooks). The one
# unverified detail is the payload's delivery channel; the docs describe the
# JSON fields but do not state stdin-vs-argv explicitly. This shell reads stdin
# and falls back to argv[1], and defers on anything it cannot parse, so a wrong
# assumption fails safe (a human still sees the command) rather than open.
def main():
    import json
    import sys

    raw = sys.stdin.read()
    if not raw.strip() and len(sys.argv) > 1:
        raw = sys.argv[1]
    try:
        event = json.loads(raw)
    except Exception:
        return 0          # unparseable -> defer, never brick the harness

    decision, reason = decide_event(event)

    if decision == BLOCK:
        json.dump({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }, sys.stdout)
        sys.stdout.write("\n")
        sys.stderr.write("BLOCKED by ToolWarden: %s\n" % reason)
        return 2          # belt-and-suspenders: Codex also honours exit 2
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
    return 0              # DEFER -> Codex's normal approval flow decides


if __name__ == "__main__":
    raise SystemExit(main())
