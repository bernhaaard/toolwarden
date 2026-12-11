# Verify without executing

The most important safety property of ToolWarden's guard is also the least
obvious: **it is tested against hundreds of dangerous commands, and not one of
them is ever run.** Here is why that's possible, and why it matters.

## A guard is a pure function

The classifier's whole job is: take a command *string*, return a verdict. It reads
the text, it decides, it returns. It does **not** run the command, spawn a shell,
or touch the filesystem. Same input always produces the same output, with no side
effects. That's what "pure function" means.

## Therefore testing it is just evaluating a function

Because the classifier has no side effects, checking that it blocks `rm -rf /` is
nothing more than calling `classify("rm -rf /")` and asserting the answer is
`BLOCK`. The string `"rm -rf /"` sitting in a test file is exactly as inert as the
string `"hello"`. **A destruction-blocker can be tested exhaustively without any
risk of destruction**, because the destructive command is never a command — it is
only ever data being examined.

This is the single rule that makes safe testing possible, and ToolWarden's setup
prompts state it as non-negotiable: *never test a guard by running a real command
to "see if the block works."* You test by feeding the string through the
classifier and reading the verdict. If a tool asks you to actually run `rm -rf`
to prove its guard, distrust it.

## What the tests actually contain

The corpus in `core/test_guard.py` is a set of labelled *strings*:

- **must-block** — dangerous commands that have to be refused, including evasion
  attempts (`\rm`, `/bin/rm`, quoted decoys, heredocs, chained `&&`/`;`/`$()`,
  wrapper prefixes like `env -u mkdir sudo reboot`).
- **must-allow** — a tiny set of plainly-safe commands.
- **must-defer** — ordinary commands that should reach the normal prompt, plus
  decoys (`grep 'rm -rf /' notes.txt` is a *search*, not a deletion, and must not
  be blocked).
- **must-not-allow** — commands that need not be blocked but must never be
  *auto-approved*.
- **ordinary-work** — everyday commands that must never be blocked, so the guard
  stays usable. (An over-blocking guard gets switched off, and a switched-off
  guard protects nothing.)

Every entry runs through `classify()`. Nothing executes.

## How the guard was hardened this way

The engine was put through repeated **adversarial review**: an agent whose only
job was to find command strings the guard would wrongly allow or wave through. It
found bypasses; each was verified by evaluating it through `classify()` (never by
running it), fixed, and added to the corpus as a permanent fixture. This repeated
until a full round found nothing — 72 reported bypasses across twelve rounds (the
round-by-round record is in [HARDENING-LOG.md](../../HARDENING-LOG.md)). Two
properties made that safe and honest:

- **Safe**, because every "attack" was a string through a pure function.
- **Honest**, because finding no bypass in a round is *evidence of exhaustion, not
  proof of it* — you cannot prove no bypass exists (that's the undecidability
  again). What covers the bypasses never found is the deny-by-default floor: an
  unrecognized command is routed to a human, so an unfound gap lands on the safe
  side.

## The habit to take away

Whenever you can express a safety check as a pure function of its input, do — and
then test it by evaluating it, not by triggering the thing it's meant to prevent.
It's faster, it's exhaustive, and it can never be the cause of the harm it's
guarding against.
