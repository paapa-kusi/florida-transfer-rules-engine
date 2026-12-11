"""Check that historical replay dependencies are in the checkout's full history."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from check_retired_release import RELEASE_PIN  # noqa: E402
from replay_historical import BASELINE, replay_jobs  # noqa: E402

# Historical adapter sources read directly by unittest.
LEGACY_SOURCES = "8fcf2aff8cb727527562e14239196c514efced57"


def main():
    history = subprocess.check_output(
        ["git", "--no-replace-objects", "rev-list", "HEAD"], cwd=ROOT, text=True
    )
    pins = {BASELINE, LEGACY_SOURCES, RELEASE_PIN}
    for revision, _, _, _, engine in replay_jobs():
        pins.add(revision)
        if engine is not None:
            pins.add(engine)

    missing = sorted(pins.difference(history.splitlines()))
    if missing:
        sys.exit(
            "Pinned replay commits missing from HEAD history:\n" + "\n".join(missing)
        )

    print(f"Verified {len(pins)} historical commit pins in HEAD history.")


if __name__ == "__main__":
    main()
