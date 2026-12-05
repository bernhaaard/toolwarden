---
name: reversible-delete
description: Use whenever a file or directory needs to be deleted. Instead of running rm (which the guard blocks for anything that is not a regenerable cache), stage the target reversibly so it can be restored. Trigger on "delete", "remove", "clean up", "get rid of", when a real rm is blocked, or before any lossy removal.
---

# Reversible delete

The guard blocks `rm` on anything that is not a regenerable build/cache artifact.
That is not an obstacle to route around — it is the policy. The sanctioned way to
remove something is to **stage** it: move it into a dated staging directory with a
manifest, so nothing is ever destroyed and everything can be restored.

## How to do it

Use the `stage-delete` tool (ship it on your PATH from `tools/stage-delete`):

```bash
stage-delete path/to/thing            # one target
stage-delete a.txt b/ c.log           # several at once
```

Each target moves to `~/.guard-staging-YYYY-MM-DD/` and a line is appended to
that directory's `MANIFEST.tsv` recording the original path and where it went.

## Restoring

Read the manifest and move it back:

```bash
cat ~/.guard-staging-$(date +%F)/MANIFEST.tsv
mv <staged-path> <original-path>
```

## Purging

Nothing auto-deletes the staging directory. When you are certain you no longer
need anything in it, you (the human) empty it yourself. The agent never purges
staging.

## What NOT to do

- Do not try `\rm`, `/bin/rm`, `find -delete`, or a redirect to work around a
  blocked deletion — the guard catches those too, and it is the wrong instinct.
- Do not stage a regenerable cache (`node_modules`, `build`, `dist`, `__pycache__`,
  `/tmp/*`) — the guard already auto-allows deleting those with plain `rm`.
