# Defense in depth

One wall can be climbed. The idea behind defense in depth is that several
independent, overlapping layers are far harder to get past than any single one —
because a gap in one layer is covered by the next. ToolWarden is built this way,
and so is any setup it helps you create.

## The layers

1. **The command firewall.** A hook that inspects every shell command *before* it
   runs and blocks anything destructive. This is the intelligent layer — see
   [02-four-invariants](02-four-invariants.md) for how it decides.

2. **The policy briefing.** A session-start message that tells the agent the rules
   up front, so it obeys them instead of discovering them by getting blocked (and
   then wastefully retrying variants). Cheap, and it removes most friction.

3. **Reversible actions.** Deletions move to a dated staging area with a manifest
   instead of being destroyed; files are backed up before edits. If something
   slips past layer 1, layer 3 means you can still get it back. See
   [04-reversibility](04-reversibility.md).

4. **Capability separation for helper agents.** Sub-agents that can read the web
   cannot write or run commands, and agents that can change state cannot read the
   web. This severs the path from "a poisoned web page" to "a damaged machine".
   See [03-capability-separation](03-capability-separation.md).

5. **The harness's own permission engine.** Every harness already has an
   allow/ask/deny mechanism. ToolWarden layers *on top of* it, not instead of it,
   so even if the hook is misconfigured the built-in gates still apply.

## Why layers instead of one perfect wall

No single check catches everything. The command firewall is deliberately
incomplete (it *has* to be — see [02-four-invariants](02-four-invariants.md) on
Rice's theorem). Reversibility exists precisely because the firewall will miss
things. Capability separation exists because a firewall on shell commands does
nothing about a prompt-injected agent. Each layer covers a different failure mode
the others can't.

## The load-bearing default

The layer that carries the most weight is the cheapest one: **when in doubt,
ask a human.** Anything the firewall doesn't recognize is routed to you rather
than run. That single default is what makes the *whole* system safe despite every
individual layer being imperfect. Defense in depth is not "many strong walls" — it
is "many overlapping walls, and a safe default underneath all of them."

## For a beginner vs. an advanced user

- **New to this?** You don't have to build all five layers at once. The firewall
  plus the policy briefing plus reversible deletion is a complete, strong setup.
  Start there; add the rest when you want.
- **Experienced?** The value is in the *independence* of the layers. Audit each
  one separately: can this layer be bypassed, and if so, which other layer
  catches the bypass? If the answer is "none", that's the gap to close next.
