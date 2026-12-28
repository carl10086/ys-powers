import importlib.util
import pathlib
import sys
import tempfile
import unittest

VERIFY_PATH = pathlib.Path(__file__).resolve().parents[1] / "skills/local/sync-matt/verify.py"
SPEC = importlib.util.spec_from_file_location("sync_matt_verify", VERIFY_PATH)
assert SPEC and SPEC.loader
VERIFY = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VERIFY
SPEC.loader.exec_module(VERIFY)


class SyncMattVerifyTest(unittest.TestCase):
    def _write(self, root: pathlib.Path, rel: str, content: bytes) -> None:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def test_passes_when_synced_and_allowed_exceptions_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._write(root, "README.md", b"local sync record")
            self._write(root, "engineering/implement/SKILL.md", b"updated\n")
            self._write(root, "engineering/setup-matt-pocock-skills/SKILL.md", b"local-cn\n")

            upstream_files = {
                "engineering/implement/SKILL.md": b"updated\n",
                "engineering/setup-matt-pocock-skills/SKILL.md": b"upstream\n",
                "productivity/teach/SKILL.md": b"excluded\n",
            }
            upstream_tree = {k: VERIFY.git_blob_sha1(v) for k, v in upstream_files.items()}
            baseline = VERIFY.sha256_hex(b"local-cn\n")

            res = VERIFY.verify_sync(
                local_root=root,
                upstream_tree=upstream_tree,
                fetch_file=lambda rel: upstream_files[rel],
                synced_files=["engineering/implement/SKILL.md"],
                protected_hashes={"engineering/setup-matt-pocock-skills/SKILL.md": baseline},
                allowed_diffs={"engineering/setup-matt-pocock-skills/SKILL.md"},
            )

            self.assertTrue(res.ok)
            self.assertEqual(res.matched_count, 1)
            self.assertEqual(res.total_local, 2)
            self.assertEqual(len(res.allowed_diffs), 1)
            self.assertEqual(res.upstream_only, ["productivity/teach/SKILL.md"])

    def test_fails_on_unexpected_diff_or_protected_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._write(root, "engineering/implement/SKILL.md", b"drifted\n")
            self._write(root, "engineering/setup-matt-pocock-skills/SKILL.md", b"mutated\n")

            upstream_files = {
                "engineering/implement/SKILL.md": b"upstream\n",
                "engineering/setup-matt-pocock-skills/SKILL.md": b"upstream\n",
            }
            upstream_tree = {k: VERIFY.git_blob_sha1(v) for k, v in upstream_files.items()}

            res = VERIFY.verify_sync(
                local_root=root,
                upstream_tree=upstream_tree,
                fetch_file=lambda rel: upstream_files[rel],
                synced_files=["engineering/implement/SKILL.md"],
                protected_hashes={
                    "engineering/setup-matt-pocock-skills/SKILL.md": VERIFY.sha256_hex(b"original\n")
                },
                allowed_diffs={"engineering/setup-matt-pocock-skills/SKILL.md"},
            )

            self.assertFalse(res.ok)
            self.assertEqual(len(res.unexpected_diffs), 1)
            self.assertEqual(len(res.synced_mismatches), 1)
            self.assertEqual(len(res.protected_mismatches), 1)


if __name__ == "__main__":
    unittest.main()
