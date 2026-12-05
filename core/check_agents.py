#!/usr/bin/env python3
"""Subagent capability-separation checker — the injection firewall.

Two invariants keep a prompt-injection payload hidden in fetched web content
from ever reaching a tool that mutates state:

  Invariant A — an agent that can reach the web or other untrusted content must
                have NO state-mutating tools. If injected text steers it, the
                worst it can do is report something wrong.
  Invariant B — an agent that can mutate local state must have NO web tools. It
                asks the orchestrator to spawn a read-only researcher instead.

Together they cut the path from "untrusted text enters the context" to "a tool
changes the machine". Neither invariant alone is sufficient; both are needed
because an agent violating one violates the other by construction.

Pure: check_agent() and parse_frontmatter_tools() do no I/O.
Requires Python 3 stdlib only.
"""
import sys

WEB_TOOLS = {"WebSearch", "WebFetch"}
MUTATING_TOOLS = {"Write", "Edit", "NotebookEdit", "Bash", "KillShell"}

# MCP servers expose web/browser reach under vendor-specific names. Any tool
# whose name contains one of these fragments is treated as untrusted-content
# reach, so a new MCP integration cannot silently bypass Invariant A.
_MCP_WEB_FRAGMENTS = (
    "tavily", "browser", "fetch", "search", "http", "crawl", "scrape",
    "playwright", "puppeteer", "chrome", "web",
)


def _is_web_tool(name):
    """True if a tool can pull in untrusted external content. Pure."""
    if name in WEB_TOOLS:
        return True
    lowered = name.lower()
    if lowered.startswith("mcp__"):
        return any(f in lowered for f in _MCP_WEB_FRAGMENTS)
    return False


def _expand(tools):
    """A wildcard toolset grants everything, so it trips both invariants."""
    if "*" in tools:
        return set(WEB_TOOLS) | set(MUTATING_TOOLS)
    return set(tools)


def check_agent(name, tools):
    """Return a list of invariant violations for one agent. Empty = compliant."""
    granted = _expand(tools)
    web = sorted(t for t in granted if _is_web_tool(t))
    mutating = sorted(t for t in granted if t in MUTATING_TOOLS)
    violations = []
    if web and mutating:
        violations.append(
            "Invariant A violated in '%s': has web/untrusted-content tools %s "
            "together with state-mutating tools %s. Injected content could steer "
            "it into mutating state. Make it strictly read-only." % (name, web, mutating)
        )
        violations.append(
            "Invariant B violated in '%s': has state-mutating tools %s together "
            "with web tools %s. Drop the web tools and delegate research to a "
            "separate read-only agent." % (name, mutating, web)
        )
    return violations


def parse_frontmatter_tools(document):
    """Extract the `tools:` list from an agent markdown file. Pure.

    Returns ["*"] when no tools key is declared, because an agent without an
    explicit allowlist inherits every tool.
    """
    lines = document.splitlines()
    if not lines or lines[0].strip() != "---":
        return ["*"]
    try:
        end = lines.index("---", 1)
    except ValueError:
        return ["*"]
    front = lines[1:end]
    for i, line in enumerate(front):
        if not line.startswith("tools:"):
            continue
        inline = line[len("tools:"):].strip()
        if inline:
            return [t.strip() for t in inline.split(",") if t.strip()]
        collected = []
        for follow in front[i + 1:]:
            stripped = follow.strip()
            if stripped.startswith("- "):
                collected.append(stripped[2:].strip())
                continue
            break
        return collected if collected else ["*"]
    return ["*"]


# ---------------------------------------------------------------------------
# IMPURE SHELL — the only I/O in this file.
# ---------------------------------------------------------------------------
def main(argv):
    """Audit agent markdown files. Usage: check_agents.py <file> [<file> ...]"""
    import os

    if len(argv) < 2:
        sys.stderr.write("usage: check_agents.py <agent.md> [<agent.md> ...]\n")
        return 64
    total = 0
    for path in argv[1:]:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                document = fh.read()
        except OSError as exc:
            sys.stderr.write("cannot read %s: %s\n" % (path, exc))
            total += 1
            continue
        name = os.path.basename(path).rsplit(".", 1)[0]
        violations = check_agent(name, parse_frontmatter_tools(document))
        if violations:
            total += len(violations)
            print("FAIL %s" % path)
            for v in violations:
                print("  %s" % v)
        else:
            print("OK   %s" % path)
    if total:
        print("\n%d violation(s). Fix the tool lists before trusting these agents."
              % total)
        return 1
    print("\nAll agents satisfy capability separation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
