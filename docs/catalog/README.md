# Tool catalog — what to give your coding agent, and how safely

A coding agent is more useful when it can reach the right tools: MCP servers,
plugins, and CLIs. It is also more *dangerous* the more it can reach. This
catalog is a curated, opinionated starting list of well-known **public** tools
worth considering, each tagged with how much trust it needs.

This is a catalog of *recommendations and cautions* — not config files. Wire
anything you choose up through your harness's own MCP/plugin config (see the
per-tool READMEs), and apply the security rules below.

## The one mental model: read-only vs. state-changing

Before you expose any tool to an agent, put it in one of two buckets:

- **Read-only** (safe by default): it only *reads* — search, fetch, list, query
  without writes. Worst case if the agent misuses it or is prompt-injected: it
  learns something wrong. Examples: web search, docs fetch, read-only DB query.
- **State-changing** (needs care): it can *write, delete, deploy, send, or spend*.
  Worst case: real damage or data leaving your control. Examples: a git-write
  server, a cloud-deploy server, an email/send server, a database with write
  access.

Then combine this with [capability separation](../concepts/03-capability-separation.md):
a **web-exposed agent must stay read-only**, and a **state-changing agent must
stay off the web**. An MCP server that both reaches the internet *and* changes
state is the highest-risk combination — keep those on "ask", never "always
allow".

## Five rules for exposing tools safely

1. **Default a new tool to "ask", not "allow".** Promote it to auto-allow only
   after you've watched what it does and trust it.
2. **Prefer the read-only variant.** Many servers offer a read-only mode or a
   scope flag — use the narrowest one that does the job (e.g. a GitHub token with
   `read:*` scopes, not `repo` write, unless you need writes).
3. **Never commit a secret.** API keys, tokens, and connection strings go in
   environment variables or your harness's secret store — never in a config file
   you commit. ToolWarden's guard blocks reading `.env`, `~/.ssh`, `~/.aws`, and
   friends for exactly this reason.
4. **Untrusted content is untrusted even from an MCP server.** A fetch/scrape
   server returns web content — treat it as a prompt-injection surface and keep
   the agent that consumes it read-only.
5. **Least privilege on the token, not just the tool.** The safest deletion is one
   the credential can't perform. Scope the API token down before you scope the
   agent down.

## The lists

- [MCP servers](mcp-servers.md) — servers worth considering, bucketed by risk.
- [CLI tools & plugins](cli-tools-and-plugins.md) — command-line tools and
  editor/agent plugins, and which ones your guard should watch closely.

Everything here is a public, general-purpose tool. Add your own to a private,
uncommitted note — never to a shared repo.
