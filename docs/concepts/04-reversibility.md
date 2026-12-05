# Reversibility beats correctness

No guard catches everything — [02-four-invariants](02-four-invariants.md) explains
why that's not fixable in principle. So the second line of defense is not a better
filter; it's making actions **undoable**. A system you can recover from is worth
more than one you merely believe is perfect.

## The two habits

1. **Stage, don't delete.** Instead of `rm`, move the target into a dated staging
   directory with a manifest recording where each thing came from. Nothing is
   destroyed; restoring is a `mv` away. The guard blocks `rm` on anything that
   isn't a regenerable cache precisely so this path is used for everything that
   matters.

2. **Back up before you mutate.** Before editing or overwriting an existing file,
   copy it to a timestamped backup first. Every change becomes a one-step revert.
   ToolWarden's setup prompts do this before touching any config.

## The staging tool

`tools/claude-code/tools/stage-delete` is a small, dependency-free script that
implements habit 1:

```bash
stage-delete path/to/thing        # moves it to ~/.guard-staging-YYYY-MM-DD/
cat ~/.guard-staging-$(date +%F)/MANIFEST.tsv   # see what went where
mv <staged-path> <original-path>  # restore
```

It refuses to stage a protected path (your home directory, system roots), and it
never deletes — only moves. You empty the staging directory yourself, when you're
sure. It's shown under the Claude Code adapter but it's just a POSIX shell script;
it works from any harness.

## Why this is the layer that saves you

The command firewall is probabilistic in effect: it blocks the dangerous commands
it recognizes, and asks about the rest. Reversibility is *deterministic*: if an
action was staged or backed up, you can undo it, full stop — no matter how it got
through. When the firewall and reversibility are both present, a mistake costs you
a `mv`, not a project.

## The deeper reason it matters

The thing that makes a deletion hard to reason about is *shared, mutable state* —
once bytes are gone, no amount of local checking brings them back, and any
reasoning you did about "this is safe" is now unfalsifiable. Snapshotting before
you mutate removes that irreversibility: the old state still exists, so a wrong
decision is recoverable and your reasoning stays checkable. That's why "back up
first" is not mere caution — it's what keeps the whole system's guarantees from
depending on the guard being perfect.

## For a beginner vs. an advanced user

- **New to this?** The one habit worth adopting immediately: never let an agent
  run a bare `rm` on anything you'd be sad to lose. Route deletions through
  staging. It costs nothing and it has saved many afternoons.
- **Experienced?** Make reversibility a *precondition*, not an afterthought:
  before any batch or destructive operation, verify a backup or snapshot exists,
  and verify the state after. A command that exited 0 is not proof the operation
  was correct.
