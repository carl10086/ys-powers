import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPOSED_SKILLS = (
    "in-your-own-words",
    "principle-separate-before-serializing-shared-state",
    "principle-redesign-from-first-principles",
    "principle-prove-it-works",
    "arena",
    "interrogate",
)


class InterrogateSkillTest(unittest.TestCase):
    def install(
        self, target: Path, action: str = "install"
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(ROOT / "install" / "install.py"),
                action,
                "local",
                "--target",
                str(target),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def assert_same_tree(self, expected: Path, actual: Path) -> None:
        expected_files = {
            path.relative_to(expected): path.read_bytes()
            for path in expected.rglob("*")
            if path.is_file()
        }
        actual_files = {
            path.relative_to(actual): path.read_bytes()
            for path in actual.rglob("*")
            if path.is_file()
        }
        self.assertEqual(actual_files, expected_files)

    def test_installed_composition_is_manual_only_and_preserves_pstack_source(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "target"
            result = self.install(target)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            for name in COMPOSED_SKILLS:
                source = ROOT / "skills" / "pstack" / name
                installed = target / ".claude" / "skills" / name
                self.assert_same_tree(source, installed)
                prompt = (installed / "SKILL.md").read_text(encoding="utf-8")
                metadata = (installed / "agents" / "openai.yaml").read_text(
                    encoding="utf-8"
                )
                self.assertIn("disable-model-invocation: true", prompt, name)
                self.assertIn("allow_implicit_invocation: false", metadata, name)

            attribution = (ROOT / "skills" / "pstack" / "README.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("https://github.com/cursor/plugins.git", attribution)
            self.assertIn("pstack/skills/", attribution)
            self.assertIn("License: MIT", attribution)

    def test_install_removes_deep_review_and_keeps_matt_code_review_unchanged(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "target"
            installed_skills = target / ".claude" / "skills"
            deep_review = installed_skills / "deep-review"
            deep_review.mkdir(parents=True)
            (deep_review / "SKILL.md").write_text("stale wrapper\n", encoding="utf-8")

            result = self.install(target, action="update")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            self.assertFalse(deep_review.exists())
            matt_source = ROOT / "skills" / "matt" / "engineering" / "code-review"
            matt_installed = installed_skills / "code-review"
            self.assert_same_tree(matt_source, matt_installed)
            self.assertNotIn(
                "interrogate",
                (matt_installed / "SKILL.md").read_text(encoding="utf-8"),
            )

if __name__ == "__main__":
    unittest.main()
