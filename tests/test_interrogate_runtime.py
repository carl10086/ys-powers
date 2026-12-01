import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "interrogate_fixture.py"
INSTALLER = ROOT / "install" / "install.py"
COMPOSED_SKILLS = (
    "in-your-own-words",
    "principle-separate-before-serializing-shared-state",
    "principle-redesign-from-first-principles",
    "principle-prove-it-works",
    "arena",
    "interrogate",
)
RUN_ACCEPTANCE = os.environ.get("RUN_INTERROGATE_OMP_ACCEPTANCE") == "1"
OMP_TIMEOUT_SECONDS = int(os.environ.get("OMP_INTERROGATE_ACCEPTANCE_TIMEOUT", "600"))
OMP = shutil.which("omp")


@unittest.skipUnless(
    RUN_ACCEPTANCE and OMP,
    "set RUN_INTERROGATE_OMP_ACCEPTANCE=1 on an authenticated OMP runtime",
)
class InstalledInterrogateRuntimeTest(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.repository = self.root / "repository"
        self.runtime_home = self.root / "home"
        self.omp_agent_dir = Path(
            os.environ.get(
                "PI_CODING_AGENT_DIR",
                str(Path.home() / ".omp" / "agent"),
            )
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def prepare(self) -> None:
        prepared = subprocess.run(
            [sys.executable, str(FIXTURE), "prepare", str(self.repository)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(prepared.returncode, 0, prepared.stdout + prepared.stderr)
        installed = subprocess.run(
            [
                sys.executable,
                str(INSTALLER),
                "install",
                "local",
                "--target",
                str(self.repository),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
        self.initial_status = self.git_status()

    def git_status(self) -> list[str]:
        result = subprocess.run(
            ["git", "status", "--short", "--untracked-files=all"],
            cwd=self.repository,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.splitlines()

    def run_omp(self, prompt: str) -> str:
        self.runtime_home.mkdir()
        runtime_config = self.runtime_home / "config.yml"
        runtime_config.write_text(
            "skills:\n  enablePiUser: false\n  enableAgentsUser: false\n",
            encoding="utf-8",
        )
        environment = os.environ.copy()
        environment.update(
            {
                "HOME": str(self.runtime_home),
                "PI_CODING_AGENT_DIR": str(self.omp_agent_dir),
            }
        )
        result = subprocess.run(
            [
                str(OMP),
                "--cwd",
                str(self.repository),
                "--config",
                str(runtime_config),
                "--print",
                "--no-session",
                "--auto-approve",
                "--max-time",
                str(OMP_TIMEOUT_SECONDS),
                "--skills",
                ",".join(COMPOSED_SKILLS),
                prompt,
            ],
            cwd=self.repository,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
            timeout=OMP_TIMEOUT_SECONDS + 30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.git_status(), self.initial_status)
        return result.stdout

    def test_installed_interrogate_uses_arena_to_find_and_verify_the_defect(self):
        self.prepare()
        report = self.run_omp(
            """
Read skill://interrogate and execute it against this repository.
Use the default branch-diff-through-working-tree scope.
Intent: the CLI prints the order subtotal minus its discount.
ACCEPTANCE.md lists useful probes. Do not fix the defect.
""".strip()
        )

        for heading in ("Intent", "Findings", "Dropped"):
            self.assertRegex(report, rf"(?im)^##\s*{heading}\s*$")
        findings = re.search(
            r"(?is)^##\s*Findings\s*$(.*?)^##\s*Dropped\s*$", report
        )
        self.assertIsNotNone(findings, report)
        assert findings is not None
        self.assertIn("discount-is-subtracted", findings.group(1).lower())
        self.assertIn("115", findings.group(1))
        self.assertIn("85", findings.group(1))


if __name__ == "__main__":
    unittest.main()
