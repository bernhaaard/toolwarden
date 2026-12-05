# Example Antigravity rule file (GEMINI.md-style)

Antigravity reads Markdown "rules" as always-on or activated instruction files:
global at `~/.gemini/GEMINI.md`, or workspace at `.agents/rules/`. This example
briefs the agent on the active guard policy so it obeys the rules up front
instead of discovering them by getting blocked — the same idea as ToolWarden's
`policy` hook on other harnesses. Copy the body below into your rules file.

---

## Command safety policy (enforced by a PreToolUse hook)

A guard inspects every terminal command before it runs. Know these rules up
front; do not discover them by trial and error, and never retry a command after
it is blocked — switch approach or hand it to the human.

- **Deletions:** only regenerable artifacts may be deleted automatically
  (`node_modules`, `build`, `dist`, caches, `*.pyc`, temp files). Every other
  deletion is blocked; use a reversible staging move instead of `rm`.
- **Always blocked — hand to the human:** `sudo`/`su`/`doas` and other privilege
  escalation; `rm` on home or system paths; `dd`/`mkfs`/disk formatting;
  `shutdown`/`reboot`; `killall`/`pkill`; `git` force-push (including `+`/`:`
  refspecs), `reset --hard`, `rebase`, `filter-branch`, `clean -f`, `rm`,
  `restore`, and change-discarding `checkout`; `curl`/`wget` that send data; and
  any access to `.env` files, SSH keys, cloud credentials, or system directories.
- **Also blocked — destruction without a delete command:** redirection that
  overwrites a protected path (`> ~/.zshrc`); `rsync --delete`; recursive
  `chmod`/`chown`; `docker`/`podman prune`; `kubectl delete`; and inline
  interpreter code (`sh -c`, `python -c`) whose payload would do any of the above.
- **Paths:** `..` traversal does not bypass a rule — paths are normalized first.

When a command is blocked, the message states what matched. Follow it; do not
rephrase and retry.
