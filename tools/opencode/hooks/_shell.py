#!/usr/bin/env python3
# opencode shell. opencode plugins are TypeScript/JavaScript, so the guard
# cannot be Python end-to-end. To keep ONE canonical decision engine (this core)
# instead of a parallel JS classifier that could drift, the opencode plugin
# (plugin/guard.js) shells out to THIS helper and reads its verdict.
#
# Contract (kept deliberately language-neutral):
#   stdin  = either the raw command text, or JSON {"command": "..."}
#   stdout = one line: "<DECISION>\t<reason>"  where DECISION is BLOCK/ALLOW/DEFER
#   exit   = 2 on BLOCK, 0 otherwise (so the plugin can check either signal)
def main():
    import json
    import sys

    raw = sys.stdin.read()
    command = raw
    stripped = raw.strip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict) and isinstance(obj.get("command"), str):
                command = obj["command"]
        except Exception:
            command = raw          # not JSON after all -> treat as raw command

    decision, reason = classify(command)
    sys.stdout.write("%s\t%s\n" % (decision.upper(), reason))
    return 2 if decision == BLOCK else 0


if __name__ == "__main__":
    raise SystemExit(main())
