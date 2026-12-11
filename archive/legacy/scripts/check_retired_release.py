"""Run the public regressions for the retired one-shot tooling at its Git pin."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from replay_historical import ENV, git, snapshot


RELEASE_PIN = "14ec23da688e1609ecc7da4d38cf9264e0e0bee0"
MODULES = (
    "test_dev_adapter", "test_prediction_bridge", "test_score_release",
    "test_unresolved_controls", "test_defensive_inputs", "test_score_typed",
)
PATHS = (
    "app.py", "audit.py", "dev_adapter.py", "evaluation.py", "evidence.py", "fixtures.py",
    "florida.py", "historical.py", "prediction_bridge.py", "retrieval.py",
    "score_release.py", "score_typed.py", "typed_policy.py", "versions.py",
    "policy", "tests",
)


def main():
    git_dir = git("rev-parse", "--absolute-git-dir").decode().strip()
    with TemporaryDirectory(prefix="transfer-retired-") as scratch:
        root = Path(scratch)
        snapshot(RELEASE_PIN, root, PATHS)
        env = {**ENV, "GIT_DIR": git_dir, "GIT_WORK_TREE": scratch, "TMPDIR": scratch}
        loader = 'import sys, unittest; sys.path[:0] = [".", "tests"]; unittest.main(module=None)'
        return subprocess.run([sys.executable, "-I", "-B", "-c", loader, *MODULES], cwd=root, env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
