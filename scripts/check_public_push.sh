#!/bin/sh
# Pre-push guard (pre-commit sets the env): only main goes to the public repo.
# Unfinished work lives on feature branches, pushed to the private repo only.
case "$PRE_COMMIT_REMOTE_URL" in
    *grunde73/flycastsim.git | *grunde73/flycastsim) ;;
    *) exit 0 ;;
esac
[ "$PRE_COMMIT_REMOTE_BRANCH" = "refs/heads/main" ] && exit 0
echo "refused: only main goes to the public repository, not ${PRE_COMMIT_REMOTE_BRANCH:-?}" >&2
exit 1
