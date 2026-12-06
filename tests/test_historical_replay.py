import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import replay_historical as replay


class ArchiveGuardsTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.protected = "docs/evidence.txt"
        self.payload = b"historical evidence"
        self.digest = replay.sha256(self.payload).hexdigest()

    def test_index_rejects_dropped_entries_in_worktree_and_commit(self):
        original = (ROOT / replay.INDEX_PATH).read_bytes()
        index = json.loads(original)
        index["sha256"].pop(next(iter(index["sha256"])))
        one_missing = json.dumps(index).encode()
        index["sha256"].clear()
        all_missing = json.dumps(index).encode()
        for altered in (one_missing, all_missing):
            for include_worktree in (False, True):
                with self.subTest(include_worktree=include_worktree, bytes=len(altered)):
                    with patch.object(replay, "read_git_file", return_value=altered):
                        with patch.object(replay, "read_worktree_file", return_value=original):
                            with self.assertRaisesRegex(RuntimeError, "archive index SHA-256 mismatch"):
                                replay.load_index("candidate", include_worktree)

    def test_default_mode_checks_worktree_index_even_when_commit_matches(self):
        original = (ROOT / replay.INDEX_PATH).read_bytes()
        with patch.object(replay, "read_git_file", return_value=original):
            with patch.object(replay, "read_worktree_file", return_value=b"{}"):
                with self.assertRaisesRegex(RuntimeError, "worktree archive index SHA-256 mismatch"):
                    replay.load_index("candidate", True)

    def test_worktree_rejects_symlinks_to_identical_bytes(self):
        actual = self.root / "actual"
        actual.mkdir()
        (actual / "evidence.txt").write_bytes(self.payload)
        docs = self.root / "docs"
        docs.symlink_to(actual, target_is_directory=True)
        with patch.object(replay, "ROOT", self.root):
            with self.assertRaisesRegex(RuntimeError, "symlink.*docs"):
                replay.read_worktree_file(self.protected)
            docs.unlink()
            docs.mkdir()
            (docs / "evidence.txt").symlink_to(actual / "evidence.txt")
            with self.assertRaisesRegex(RuntimeError, "symlink.*evidence.txt"):
                replay.read_worktree_file(self.protected)

    def test_git_rejects_nonregular_mode_even_when_blob_bytes_match(self):
        def local_git(*args, data=None):
            return subprocess.run(["git", *args], cwd=self.root, env=replay.ENV,
                                  input=data, capture_output=True, check=True).stdout

        local_git("init", "--quiet", "--template=")
        oid = local_git("hash-object", "-w", "--stdin", data=self.payload).decode().strip()
        for mode in ("100644", "120000"):
            with self.subTest(mode=mode):
                local_git("update-index", "--add", "--cacheinfo", f"{mode},{oid},{self.protected}")
                tree = local_git("write-tree").decode().strip()
                with patch.object(replay, "git", side_effect=local_git):
                    if mode == "100644":
                        self.assertEqual(replay.read_git_file(tree, self.protected), self.payload)
                    else:
                        with self.assertRaisesRegex(RuntimeError, "non-regular Git mode 120000"):
                            replay.read_git_file(tree, self.protected)
        local_git("update-index", "--force-remove", "--", self.protected)
        local_git("update-index", "--add", "--cacheinfo", f"120000,{oid},docs")
        tree = local_git("write-tree").decode().strip()
        with patch.object(replay, "git", side_effect=local_git):
            with self.assertRaisesRegex(RuntimeError, "missing at .*docs/evidence.txt"):
                replay.read_git_file(tree, self.protected)

    def test_snapshot_rejects_links_and_path_traversal(self):
        for name, member_type in (("../escaped", tarfile.REGTYPE), ("docs", tarfile.SYMTYPE),
                                  ("alias", tarfile.LNKTYPE), ("/absolute", tarfile.REGTYPE)):
            with self.subTest(name=name):
                buffer = io.BytesIO()
                with tarfile.open(fileobj=buffer, mode="w") as archive:
                    member = tarfile.TarInfo(name)
                    member.type = member_type
                    archive.addfile(member)
                with patch.object(replay, "git", return_value=buffer.getvalue()):
                    with self.assertRaisesRegex(RuntimeError, "unsafe archive member"):
                        replay.snapshot("candidate", self.root / "snapshot")
