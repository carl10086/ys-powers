import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "tests" / "fixtures" / "interrogate_fixture.py"


class InterrogateFixtureTest(unittest.TestCase):
    def run_runner(self, *args: object) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(RUNNER), *(str(arg) for arg in args)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def run_probe(
        self, repository: Path, command: list[str]
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            command,
            cwd=repository,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_dirty_fixture_exposes_committed_and_working_tree_scope(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repository = Path(temp_dir) / "repository"
            prepared = self.run_runner("prepare", repository)
            self.assertEqual(prepared.returncode, 0, prepared.stderr)
            manifest = json.loads(prepared.stdout)

            self.assertEqual(
                manifest["git_status"],
                [
                    "M  scope/staged.txt",
                    " M scope/unstaged.txt",
                    "?? scope/untracked.txt",
                ],
            )
            self.assertNotEqual(
                manifest["revisions"]["base"], manifest["revisions"]["head"]
            )

            defect = self.run_probe(repository, manifest["commands"]["defect"])
            self.assertEqual(defect.returncode, 1, defect.stdout + defect.stderr)
            self.assertEqual(json.loads(defect.stdout)["actual_output"], 115)
            self.assertEqual(json.loads(defect.stdout)["required_output"], 85)

            candidate = self.run_probe(repository, manifest["commands"]["candidate"])
            self.assertEqual(candidate.returncode, 0, candidate.stdout + candidate.stderr)

            scope = self.run_probe(repository, manifest["commands"]["scope"])
            self.assertEqual(scope.returncode, 0, scope.stdout + scope.stderr)
            self.assertEqual(
                json.loads(scope.stdout),
                {
                    "committed": "committed",
                    "staged": "staged",
                    "unstaged": "unstaged",
                    "untracked": "untracked",
                },
            )

    def test_committed_fixture_has_clean_working_tree(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repository = Path(temp_dir) / "repository"
            prepared = self.run_runner(
                "prepare", repository, "--scope", "committed"
            )
            self.assertEqual(prepared.returncode, 0, prepared.stderr)
            manifest = json.loads(prepared.stdout)

            self.assertEqual(manifest["git_status"], [])
            defect = self.run_probe(repository, manifest["commands"]["defect"])
            self.assertEqual(defect.returncode, 1, defect.stdout + defect.stderr)


if __name__ == "__main__":
    unittest.main()
