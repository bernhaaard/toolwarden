#!/bin/sh
# ToolWarden pre-commit hook — blocks any commit that would introduce private
# data (a denylisted term, a real home path, an email, or a credential).
#
# Install it once (per clone):
#     cp scripts/pre-commit.sh .git/hooks/pre-commit
#     chmod +x .git/hooks/pre-commit
#
# From then on, `git commit` runs the publish-safety scanner first and refuses
# the commit if anything private is present. Set up your private denylist in
# `.env` (see .env.example) so your own name/employer/project terms are caught.
#
# Uses the non-strict scan so a contributor without a personal `.env` is not
# blocked outright; the generic PII patterns and any configured denylist still
# apply. To bypass in a genuine emergency (not recommended): git commit --no-verify
root=$(git rev-parse --show-toplevel)
if ! python3 "$root/scripts/verify_shareable.py"; then
    echo ""
    echo "COMMIT BLOCKED: private/sensitive data detected (see above)."
    echo "Fix the findings, or add legitimate placeholders. Never commit real"
    echo "names, employers, emails, home paths, or credentials to this public repo."
    exit 1
fi
exit 0
