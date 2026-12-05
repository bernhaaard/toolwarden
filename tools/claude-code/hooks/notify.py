#!/usr/bin/env python3
"""Notification hook (quality-of-life, optional).

Fires a desktop/terminal notification when the agent needs your input or has
finished. Wire it to the Notification and/or Stop events in settings.json.

Cross-platform and dependency-free: uses macOS `osascript` if available, else a
terminal bell + stderr line. Reads the hook event JSON on stdin.

This is a convenience, not a safety control - it never blocks anything.
"""
import json
import shutil
import subprocess
import sys


def notify(title, message):
    # macOS native notification.
    if shutil.which("osascript"):
        script = 'display notification %s with title %s' % (
            json.dumps(message), json.dumps(title))
        try:
            subprocess.run(["osascript", "-e", script], timeout=5, check=False)
            return
        except Exception:
            pass
    # Linux native notification.
    if shutil.which("notify-send"):
        try:
            subprocess.run(["notify-send", title, message], timeout=5, check=False)
            return
        except Exception:
            pass
    # Fallback: terminal bell + a line on stderr (does not disturb stdout).
    sys.stderr.write("\a[%s] %s\n" % (title, message))


def main():
    try:
        event = json.load(sys.stdin)
    except Exception:
        event = {}
    hook = event.get("hook_event_name", "")
    if hook == "Stop":
        notify("Agent finished", "The agent has stopped and is waiting for you.")
    else:
        notify("Agent needs input", "The agent is waiting for your response.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
