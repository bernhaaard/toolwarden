#!/usr/bin/env python3
"""Auto-format hook (quality-of-life, optional).

Runs a formatter on a file the agent just wrote or edited, so the codebase stays
consistent without the agent having to remember. Wire it to the PostToolUse
event with a matcher of "Edit|Write" in settings.json.

It only ever runs a formatter on the SINGLE file that was just edited, picked by
extension, and only if that formatter is installed. It never runs on protected
paths and never touches anything outside the edited file. Reads the event JSON
on stdin. This is a convenience, not a safety control.
"""
import json
import os
import shutil
import subprocess
import sys

# extension -> formatter command (as a list; the file path is appended).
# Add your own; keep each to a real, installed, single-file formatter.
FORMATTERS = {
    ".py": ["ruff", "format"],
    ".js": ["prettier", "--write"],
    ".jsx": ["prettier", "--write"],
    ".ts": ["prettier", "--write"],
    ".tsx": ["prettier", "--write"],
    ".json": ["prettier", "--write"],
    ".css": ["prettier", "--write"],
    ".md": ["prettier", "--write"],
    ".go": ["gofmt", "-w"],
    ".rs": ["rustfmt"],
}


def main():
    try:
        event = json.load(sys.stdin)
    except Exception:
        return 0
    path = (event.get("tool_input") or {}).get("file_path", "")
    if not path or not os.path.isfile(path):
        return 0
    ext = os.path.splitext(path)[1]
    cmd = FORMATTERS.get(ext)
    if not cmd or not shutil.which(cmd[0]):
        return 0
    try:
        subprocess.run(cmd + [path], timeout=30, check=False,
                       capture_output=True)
    except Exception:
        pass                # a formatter failure must never break the session
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
