# The four invariants the guard is built on

The command firewall isn't a pile of pattern-matches. It's built on four ideas
that, taken together, are one instrument: *how much can you trust a local check on
one command to guarantee a global property ("nothing irreversible happens
unreviewed")?* You don't need these to use ToolWarden — but if you want to know
*why* it's built the way it is, this is the spine.

## 1. Deny-by-default is what makes the guarantee hold

The guard's promise is: "no irreversible action runs without a human's review."
For that to be true, it isn't enough to block the dangerous commands you *thought
of* — the promise has to survive the *next, unforeseen* command too. The rule that
makes it survive is **"anything not proven safe is routed to a human."** That
single conjunct turns a leaky list of bad commands into a property that holds for
every possible input, including the ones nobody enumerated. In the guard, `ALLOW`
is deliberately hard to earn; everything else is `DEFER` or `BLOCK`.

## 2. The guard is a pure function — which is why you can test it safely

The classifier takes a command *string* and returns a verdict, touching nothing.
Because it has no side effects, testing it is just *evaluating a function*: you
hand it `"rm -rf /"` and check that it says "block", which is exactly as safe as
handing it `"hello"`. This is why a destruction-blocker can be tested exhaustively
without any risk of destruction. It also forces a clean architecture: a pure
decision core, wrapped by a thin shell that does the actual reading and writing.
The dangerous command is never a command — it is only ever text under
examination. See [05-verify-without-executing](05-verify-without-executing.md).

## 3. Ask, don't guess — the loop that prevents drift

A setup process (or an agent mid-task) accumulates ambiguity: the gap between what
you want and what it thinks you want. Left alone, that gap grows silently until
the result is wrong. The fix is a feedback loop: when unsure, **stop and ask**,
and don't proceed until it's resolved. ToolWarden's setup prompts are built this
way — read-only until you approve a written plan, one scoped question at a time,
never installing ahead of consent. The same instinct is why the guard *asks* on
the unknown rather than guessing: asking is the negative-feedback that keeps the
system from diverging under pressure.

## 4. You cannot decide danger perfectly — so be honest about the limit

"Is this command dangerous?" is a question about what the command would *do* — a
semantic property. A foundational result (Rice's theorem) says no program can
decide every non-trivial semantic property of arbitrary code. So **no guard can be
simultaneously general, always-correct, complete, and terminating — you pick
three.** ToolWarden picks general + correct + terminating and *gives up
completeness*: it over-approximates danger, which means it sometimes asks about a
command that was actually safe. That false-positive is not a bug — it is the
*price* of a guarantee, and it's why the guard errs toward asking.

The way it ducks the impossibility is the standard one: instead of deciding the
undecidable semantic question ("will this destroy data?"), it decides a
**syntactic proxy** it *can* decide ("does this command, once parsed, invoke `rm`
on a non-cache path?"). That's also the reason there is no LLM judgment in the hot
path: an LLM asked "is this dangerous?" is attempting the undecidable question
directly — unbounded and unsound. A deterministic parser deciding a syntactic
proxy is fast, offline, and honest about what it does and doesn't cover.

## The one honest sentence

The guard is a fast, deterministic, deliberately incomplete syntactic proxy for
an undecidable question, made safe by resolving everything it can't decide toward
a human. It is strong evidence, never a proof — and the "route the unknown to a
human" default is exactly what covers the cases the evidence missed.
