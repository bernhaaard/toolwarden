# MCP servers worth considering

[MCP](https://modelcontextprotocol.io) (Model Context Protocol) lets a coding
agent call external tools through a uniform interface. All four harnesses in this
repo support it (see each `tools/<name>/README.md` for the config key).

Every entry below is a **public** server. The **Risk** column is the thing to read
first — it tells you which bucket the tool falls in and therefore how tightly to
gate it. Default everything to "ask"; auto-allow only the read-only ones you
trust.

## Read-only — safe to lean on

| Server | Why | Notes |
|---|---|---|
| **filesystem** (read scope) | Let the agent read project files through a controlled root | Scope it to the project directory; the write side is state-changing — see below |
| **git** (read subset) | `git log`, `diff`, `blame`, `status` without mutating | The read subcommands are safe; keep write/history ops behind the guard |
| **fetch** | Retrieve a URL's content for the agent to read | Returns **untrusted web content** — keep the consuming agent read-only |
| **web search** (e.g. a search MCP) | Find current information | Read-only, but again untrusted content; treat results as data |
| **sqlite / postgres (read-only role)** | Query a database | Connect with a **read-only** DB role, not an admin one |
| **docs / reference servers** (language, framework, API docs) | Authoritative lookups instead of guesswork | Read-only; prefer official docs servers |

## State-changing — keep on "ask", scope the credential

| Server | Why | The caution |
|---|---|---|
| **filesystem (write scope)** | Agent writes/edits files via MCP | Scope to the project root; your harness's edit permission still applies |
| **git (write)** | Commit, branch, push | The command firewall already blocks force-push and history rewrites; keep push behind review |
| **github / gitlab** | PRs, issues, releases | Use a token scoped to **read** unless you need writes; a write token can delete branches and releases |
| **database (write role)** | Migrations, inserts, deletes | A `DROP`/`DELETE` here is real and immediate — never auto-allow; use a scoped role |
| **cloud provider (AWS/GCP/Azure)** | Infra actions | Highest blast radius. Read-only credentials for inspection; require explicit approval for any mutation; never auto-allow |
| **browser automation** (Playwright/Puppeteer MCP) | Drive a real browser | Reaches the live web **and** acts — the dangerous both-at-once combination. Keep the driving agent isolated and read-only elsewhere |
| **email / messaging / calendar** | Send and schedule | Sending is irreversible and outward-facing; always require approval |
| **payment / billing** | Anything that spends money | Never auto-allow, full stop |

## How to decide, per server

1. Which bucket is it — read-only or state-changing?
2. If it reaches the internet, is the agent that will consume its output
   read-only? (It must be.)
3. Can you scope the credential down (read-only role, minimal token scopes)
   before you even wire it up?
4. Start it on "ask". Watch a few real calls. Promote to auto-allow only if it's
   read-only and you trust it.

If a server is both internet-reaching and state-changing, the answer is almost
always: keep it on "ask" permanently, and give it its own tightly-scoped
credential.
