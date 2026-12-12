"""The pre-push guard: only main goes to the public repository (``architecture`` spec)."""
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_public_push.sh"
PUBLIC = ["git@github.com:grunde73/flycastsim.git", "https://github.com/grunde73/flycastsim"]
PRIVATE = "git@github.com:grunde73/flycastsim-dev.git"


def _push(url, branch):
    env = {"PRE_COMMIT_REMOTE_URL": url, "PRE_COMMIT_REMOTE_BRANCH": branch}
    return subprocess.run([str(SCRIPT)], check=False, env=env,
                          capture_output=True, text=True)


@pytest.mark.parametrize("url", PUBLIC)
@pytest.mark.parametrize("branch", ["refs/heads/feature/fem", "refs/heads/dev",
                                    "refs/tags/v1"])
def test_refuses_other_branch(url, branch):
    out = _push(url, branch)
    assert out.returncode == 1
    assert branch in out.stderr


def test_allows_main_and_private():
    for url in PUBLIC:
        assert _push(url, "refs/heads/main").returncode == 0
    for branch in ("refs/heads/feature/fem", "refs/heads/dev", "refs/heads/main"):
        assert _push(PRIVATE, branch).returncode == 0
