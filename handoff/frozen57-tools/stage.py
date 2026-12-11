"""Stage only the reviewed runnable files and the Git objects used by their pin checks."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path.cwd()
RUNNER = Path("research/fresh_policy_eval/runner")
CFG = json.loads((RUNNER / "runner_config.json").read_text())
ADD = json.loads(Path(CFG["addendum"]).read_text())
PUBLIC = RUNNER.parent
FILES = {
    str(RUNNER / name)
    for name in ("fresh_runner.py", "runner_config.json", "runner_pin.json", "gemini_adapter.py", "heldout_adapter.py")
}
FILES.update(CFG["reused_code"])
FILES.update((CFG["addendum"], "typed_policy.py", "evidence.py", ".gitignore"))
FILES.update(str(PUBLIC / name) for name in ("freeze.json", "authority.json", "evidence.jsonl", "questions.jsonl"))


def git(*args, cwd=ROOT, input_bytes=None):
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args], cwd=cwd, input=input_bytes, stderr=subprocess.PIPE
    )


def selected_objects(head):
    refs = {head: FILES}
    for role in ("r1", "v1", "v2"):
        entry = ADD[role]
        refs.setdefault(entry["commit"], set()).update([entry["path"], *entry.get("dependencies", {})])
    objects = set()
    for ref, paths in refs.items():
        objects.add(ref)
        objects.add(git("rev-parse", f"{ref}^{{tree}}").decode().strip())
        objects.update(line.split()[2] for line in git("ls-tree", "-rt", ref).decode().splitlines()
                       if line.startswith("040000 "))
        objects.update(git("rev-parse", f"{ref}:{p}").decode().strip() for p in paths)
    return refs, objects


def main():
    if git("status", "--porcelain"):
        raise ValueError("capsule requires a clean reviewed source checkout")
    head = git("rev-parse", "HEAD").decode().strip()
    dest = ROOT / "build" / "runtime-preflight" / ("capsule-" + head[:8])
    dest.mkdir(mode=0o700)
    git("init", "--quiet", cwd=dest)
    refs, objects = selected_objects(head)
    payload = git("pack-objects", "--stdout", input_bytes=("\n".join(sorted(objects)) + "\n").encode())
    git("index-pack", "--stdin", cwd=dest, input_bytes=payload)
    (dest / ".git/shallow").write_text("\n".join(sorted(refs)) + "\n")
    (dest / ".git/HEAD").write_text(head + "\n")
    for relative in sorted(FILES):
        data = (ROOT / relative).read_bytes()
        source = dest / relative
        source.parent.mkdir(exist_ok=True, parents=True)
        source.write_bytes(data)
    git("add", "--", *sorted(FILES), cwd=dest)
    if git("status", "--porcelain", "--", *sorted(FILES), cwd=dest):
        raise ValueError("staged source differs from the reviewed revision")
    os.umask(0o077)
    archive = Path(shutil.make_archive(str(dest), "gztar", dest))
    print(f"{archive} {hashlib.sha256(archive.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
