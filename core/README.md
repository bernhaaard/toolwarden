# `core/` — the tool-agnostic engine

Everything here is **shared by every tool adapter** and knows nothing about any
particular harness. "Is this shell command dangerous?" has the same answer
whether Claude Code, Codex, opencode, or Antigravity is asking, so the logic
lives in exactly one place.

| File | Responsibility |
|---|---|
| `guard_core.py` | The pure command classifier: `classify(command) -> (decision, reason)`. No I/O, no `main()`. |
| `check_agents.py` | Capability-separation checker for sub-agent tool lists (Invariants A & B). |
| `test_guard.py` | The red-team corpus — must-block / must-allow / must-defer / must-not-allow / ordinary-work fixtures. |
| `test_check_agents.py` | Fixtures for the agent checker. |

## The one rule that makes this safe to test

`classify()` is a **pure function**: text in, verdict out, nothing touched. So a
test evaluates it on the *string* `"rm -rf /"` — which is exactly as safe as
evaluating it on `"hello"`. **No fixture is ever executed by a shell.** This is
what lets a destruction-blocker be tested exhaustively without any risk of
destruction. See `docs/concepts/05-verify-without-executing.md`.

## Run the tests

```bash
cd core
python3 test_guard.py
python3 test_check_agents.py
```

Python 3 standard library only — no `pip install`, no `jq`, no external deps.

## How adapters use this

Each `tools/<name>/hooks/guard.py` is a **self-contained** file: the pure core
inlined, wrapped in a thin shell that reads that harness's event JSON and emits
its decision format. Those files are **generated** from `guard_core.py` by
`scripts/sync_from_core.py`, and `scripts/verify_embedded.py` proves the
generated copies still pass this exact corpus. Edit the logic here, never in the
generated copies.

## The decision model

| Decision | Meaning |
|---|---|
| `BLOCK` | Hard-denied. Destructive, irreversible, privilege-escalating, or secret-touching. |
| `ALLOW` | Auto-approved with no prompt. Granted **only** to a direct, single, fully-parsed `mkdir` / `touch` / cache-only `rm` — a deliberately tiny surface. |
| `DEFER` | Routed to the human's normal permission prompt. **The default for everything not proven safe.** |

Safety comes from the *complement* being safe: anything unrecognized, ambiguous,
wrapped, or unbalanced falls to `DEFER`, never `ALLOW`. That is deny-by-default
made load-bearing.
