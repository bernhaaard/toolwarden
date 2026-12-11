# Hardening log

The decision engine in [`core/guard_core.py`](core/guard_core.py) is not a first
draft. On 20 July 2026 it went through **12 rounds of adversarial review**. In each
round a read-only agent had one job: find command strings the guard would
auto-approve (ALLOW) or wave through (DEFER) although they destroy data, escalate
privilege, exfiltrate secrets or rewrite history.

Every reported bypass was **verified empirically** before any fix: the string was
evaluated through `classify()`, never executed. Then it was fixed and pinned in
the test corpus. No dangerous command was run at any point.

**Where this record comes from.** The numbers and descriptions below are taken
from the commit messages written during that session and from the log written at
its end. The rounds ran on the engine before it was split into `core/` and the
per-tool adapters; the corpus file [`core/test_guard.py`](core/test_guard.py) is
unchanged since then apart from one import line. The review agents' transcripts
are not part of this repository.

## Findings per round

| Round | Findings | What it found | Outcome |
|---|---|---|---|
| 1 | 18 | Missing rules. Four were auto-approved outright: an arithmetic `<<` misread as a heredoc that swallowed the real command, path traversal escaping the cache globs, and redirection truncating a file behind a safe-looking command. | Fixed. ALLOW now needs a single, fully recognised segment with no redirection and no inline code. |
| 2 | 21 | A crash that made the hook **fail open**: one malformed `git clean` argument raised an exception, and every rule after it was skipped. Also interpreter payloads arriving by heredoc, pipe or `eval`, quoted secret paths, and write destinations passed as arguments (`tee`, `cp`, `dd of=`). | Fixed. `classify()` turns any unexpected exception into DEFER; a fuzz suite keeps it that way. |
| 3 | 11 | A tokenizer correctness bug, not a missing rule: bash expands `$(...)` and backticks inside double quotes, but the guard treated a quoted span as inert, so a `mkdir` with a destructive substitution in its quoted argument was auto-approved. | Fixed. The tokenizer tracks a state stack. |
| 4 | 4 | Three were a regression from round 3: privilege-escalation wrappers had become see-through, so the inner command was judged instead of the escalation. One nested-backtick misparse. | Fixed. Escalators are blocked outright, never seen through. |
| 5 | 3 | A deeper layer of the same wrapper regression, and `awk`/`sed` shelling out from inside their own program. | Fixed. |
| 6 | 2 | A boolean wrapper flag (`env -i`) treated as value-taking swallowed the real command. | Fixed for the whole wrapper class. |
| 7 | 1 | The opposite horn: a value-taking flag (`env -u`) anchored the guard on a decoy command while bash ran something else. | Fixed at class level: the ALLOW gate rejects a hidden command name in `mkdir`/`touch` arguments. |
| 8 | 6 | More wrapper-hidden commands. | All six were already closed by the fix made after round 7. Fixtures added. |
| 9 | 3 | Quoted variants of the same gadget. | All three were already closed by the wrapper-prefix cap. Fixtures added. |
| 10 | 1 | A heredoc delimiter with a bash-legal character the scanner did not accept; the real terminator never matched and the rest of the input was swallowed as inert body. | Fixed. |
| 11 | 2 | Quoted or escaped spaces inside a heredoc delimiter. | Both were already routed to the human by the unbalanced-parse cap; the root parse was fixed as well, so they now block. |
| 12 | **0** | Clean: no construct was found that yields ALLOW while bash runs a dangerous command. | – |

**72 findings in total.** Nine of them (rounds 8 and 9) needed no new fix, and the
two from round 11 were already capped at "ask" before their root cause was
repaired. The finding rate converged: 18 → 21 → 11 → 4 → 3 → 2 → 1 → … → 0.

Two more gaps were found by separate probes between the rounds, not by the review
agent: `touch` and `mkdir` at a protected or secret path were auto-approved, and
a line that ended with an open quote or an unterminated heredoc could reach
ALLOW. The second was not exploitable in bash, but auto-approving a malformed
line relied on the guard's quote state matching the shell's exactly. Both are
fixed; the second one became invariant 2 below.

Over-blocking was tested as well. After round 3 a false-positive suite was added:
40 everyday commands that must never be blocked. A guard that interrupts routine
work gets switched off, and a switched-off guard protects nothing.

## The lesson in the shape of the findings

Rounds 4 to 9 were **all one class**: resolving a command *through* a wrapper
(`env`, `timeout`, `xargs`, …) in order to auto-approve it. For several rounds it
was chased with point fixes and lists of command names, and each patch opened the
next hole: first the two horns of `env -i` (boolean) versus `env -u`
(value-taking), then a name list that could never be complete. The class only
closed when the fix moved from *symptom* to *structure*.

The ALLOW gate now rests on three **structural invariants**, not on an
enumeration of bad inputs:

1. **A wrapper prefix disqualifies ALLOW.** Seeing through a wrapper to
   auto-approve is inherently unreliable, so it is never attempted.
2. **An unbalanced parse disqualifies ALLOW.** If the tokenizer ends with any
   quote, substitution or heredoc still open, its view may differ from the
   shell's, so the line is never auto-approved. This covers desyncs that have not
   been discovered yet.
3. **Only a direct, single-segment, clean `mkdir`/`touch`/cache-`rm`** with no
   redirect and no inline code can reach an ALLOW decision at all.

Everything else goes to DEFER (a human decides) or BLOCK. Safety comes from the
*complement* being safe, the deny-by-default idea made load-bearing, not from
catching every attack.

## The honest limit

Twelve rounds and a clean final pass are **strong evidence, not proof**. Rice's
theorem says no program can decide in general whether a command is dangerous. An
adversarial round can only *fail to find* a bypass; it cannot certify that none
exists. All twelve rounds ran within a single working session, so they say
nothing about attacks the reviewer did not think of that day.

What covers the bypasses that were never found is invariant 2 and the
deny-by-default base: an unrecognised or ambiguous command is routed to the
human and never auto-approved. That is why the guard is safe to use *despite*
being provably incomplete.
