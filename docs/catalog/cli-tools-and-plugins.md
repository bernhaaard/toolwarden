# CLI tools & plugins worth considering

Beyond MCP, a coding agent gets more capable when the right command-line tools are
installed and the right editor/agent plugins are enabled. This is a curated list
of **public** tooling, tagged by how closely your command firewall should watch
it.

## CLI tools the agent benefits from — mostly read-only, low-friction

| Tool | Why | Guard note |
|---|---|---|
| **ripgrep (`rg`)** | Fast code search | Read-only; auto-allow freely |
| **fd** | Fast file finding | Read-only; auto-allow |
| **jq / yq** | Parse JSON/YAML in pipelines | Read-only in normal use; watch for `> file` redirects (the guard already does) |
| **fzf** | Fuzzy finding | Read-only |
| **bat / eza** | Nicer read/list | Read-only |
| **gh / glab** (read subset) | `pr view`, `ci status`, `issue list` | Read subcommands are safe; the mutating ones (`merge`, `delete`, `api`) deserve review |
| **httpie / curl** (GET) | Fetch a URL | A plain GET is read-only; the guard blocks the data-*sending* forms (`-d`, `-F`, `-X POST`) |
| **tree-sitter, ast-grep (`sg`)** | Structural code queries | Read-only |

## CLI tools that change state — keep them behind the guard

| Tool | Why it's useful | Why to watch it |
|---|---|---|
| **git** (write side) | Core workflow | Force-push, `reset --hard`, `rebase`, `clean -f`, `restore` are history/working-tree destroyers — the firewall blocks these by default |
| **docker / podman** | Build and run | `system prune`, `rmi`, `down -v` destroy images and volumes — blocked by default |
| **kubectl** | Cluster ops | `delete` is immediate and remote — blocked by default |
| **package managers** (npm, pip, cargo, brew, apt) | Install deps | Lifecycle scripts run arbitrary code; uninstalls and cache-cleans can delete more than you expect. Keep on "ask" |
| **terraform / pulumi** | Infra as code | `destroy`/`apply` are high blast radius — always review |
| **rsync** | Sync files | `--delete` is an `rm -rf` in disguise — blocked by default |
| **cloud CLIs** (aws, gcloud, az) | Cloud actions | Read to inspect; require approval for any mutation |

The firewall in `core/guard_core.py` already recognizes the destructive modes of
most of these. If you install a state-changing tool it doesn't yet know about,
that's a good contribution — add its dangerous verbs to the rule tables (see
[CONTRIBUTING](../../CONTRIBUTING.md)).

## Plugins & extensions

Editor/agent plugins vary per harness, but the same rule applies: a plugin that
can reach the web should not also be able to write or run commands, and vice
versa ([capability separation](../concepts/03-capability-separation.md)). When
you add a plugin, ask what it can *do*, not just what it can *see*.

- **Formatters / linters** (prettier, ruff, gofmt, rustfmt) — safe, useful;
  ToolWarden ships an optional auto-format hook for Claude Code.
- **Notification plugins** — safe; a convenience, never a safety control.
- **Anything that auto-commits, auto-deploys, or auto-sends** — treat as
  state-changing; require a human in the loop.

## Adding your own

Keep your personal, private, or work-specific tools in an **uncommitted** local
note, never in a shared repo. The `core/guard_core.py` rule tables are the right
place to teach the *guard* about a new dangerous command; a public catalog entry
is the right place to recommend a *public* tool to others.
