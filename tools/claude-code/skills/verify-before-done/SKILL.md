---
name: verify-before-done
description: Use before claiming any work is complete, fixed, passing, or working, and before committing. Requires executed evidence — real command output from this session — next to the claim. Trigger on "done", "fixed", "complete", "it works", "tests pass", or any success statement about code with a runtime surface.
---

# Verify before "done"

A success claim without executed evidence is a guess. This skill is a hard gate:
before you say something is done, fixed, complete, passing, or works, you must
have run a verification command **this session** and be quoting its real output.

## The rule

**No "done / fixed / complete / passing / works" without fresh, executed
evidence.** Evidence = command output, a test run, a diff, or an artifact listing
produced *after* your last change — never reasoning about what the code *should*
do.

## Checklist

1. **Run the thing.** Tests, the build, the actual command, the app. Not a
   syntax check standing in for a run.
2. **Read the real output.** If tests fail, say so and quote the failure. If a
   step was skipped, say that.
3. **Quote the evidence next to the claim.** "Tests pass (42 passed in 3.1s)"
   beats "tests should pass now".
4. **Count, don't recall, for completion reports.** Diff what you delivered
   against what was asked — every item needs an artifact that exists.
5. **Label the untestable.** If you genuinely cannot verify something from here
   (needs hardware, a long-running job, another machine), mark the deliverable
   `UNVERIFIED — needs: <exact test>` and give the exact steps. Never dress
   unverified work in "done" language.

## Why

Overclaiming is worse than the gap it hides: it makes the user trust a result
that was never checked. A blocked or failed command reported honestly is more
useful than a confident "it works" that isn't true.
