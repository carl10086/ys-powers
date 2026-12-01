import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "install" / "omp-install.py"


class OmpInstallerTest(unittest.TestCase):
    def test_local_install_replaces_claude_symlink_with_native_copy(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "project"
            claude_skill = Path(temp_dir) / "claude" / "skills" / "code-review"
            claude_skill.mkdir(parents=True)
            (claude_skill / "SKILL.md").write_text("old\n", encoding="utf-8")

            omp_skill = project / ".omp" / "skills" / "code-review"
            omp_skill.parent.mkdir(parents=True)
            omp_skill.symlink_to(claude_skill, target_is_directory=True)

            unrelated = project / ".omp" / "skills" / "unrelated" / "SKILL.md"
            unrelated.parent.mkdir(parents=True)
            unrelated.write_text("keep me\n", encoding="utf-8")

            legacy_named = project / ".omp" / "skills" / "deep-review" / "SKILL.md"
            legacy_named.parent.mkdir(parents=True)
            legacy_named.write_text("user OMP skill\n", encoding="utf-8")

            result = subprocess.run(
                [
                    sys.executable,
                    str(INSTALLER),
                    "install",
                    "local",
                    "--target",
                    str(project),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(omp_skill.is_symlink())
            self.assertTrue((omp_skill / "SKILL.md").is_file())
            self.assertNotEqual(
                (omp_skill / "SKILL.md").read_text(encoding="utf-8"),
                "old\n",
            )
            self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep me\n")
            self.assertEqual(
                legacy_named.read_text(encoding="utf-8"),
                "user OMP skill\n",
            )

    def test_local_install_replaces_root_symlink_without_touching_claude(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "project"
            claude_skill = project / ".claude" / "skills" / "code-review"
            claude_skill.mkdir(parents=True)
            claude_file = claude_skill / "SKILL.md"
            claude_file.write_text("claude sentinel\n", encoding="utf-8")
            omp_root = project / ".omp" / "skills"
            omp_root.parent.mkdir(parents=True)
            omp_root.symlink_to(project / ".claude" / "skills", target_is_directory=True)

            result = subprocess.run(
                [
                    sys.executable,
                    str(INSTALLER),
                    "install",
                    "local",
                    "--target",
                    str(project),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(omp_root.is_symlink())
            self.assertTrue((omp_root / "code-review" / "SKILL.md").is_file())
            self.assertEqual(claude_file.read_text(encoding="utf-8"), "claude sentinel\n")

    def test_local_uninstall_unlinks_root_without_touching_claude(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "project"
            claude_skill = project / ".claude" / "skills" / "code-review"
            claude_skill.mkdir(parents=True)
            claude_file = claude_skill / "SKILL.md"
            claude_file.write_text("claude sentinel\n", encoding="utf-8")
            omp_root = project / ".omp" / "skills"
            omp_root.parent.mkdir(parents=True)
            omp_root.symlink_to(project / ".claude" / "skills", target_is_directory=True)

            result = subprocess.run(
                [
                    sys.executable,
                    str(INSTALLER),
                    "uninstall",
                    "local",
                    "--target",
                    str(project),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(omp_root.is_symlink())
            self.assertFalse(omp_root.exists())
            self.assertEqual(claude_file.read_text(encoding="utf-8"), "claude sentinel\n")

    def test_local_uninstall_removes_broken_skill_symlink(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "project"
            omp_skill = project / ".omp" / "skills" / "code-review"
            omp_skill.parent.mkdir(parents=True)
            omp_skill.symlink_to(project / ".claude" / "skills" / "code-review")

            result = subprocess.run(
                [
                    sys.executable,
                    str(INSTALLER),
                    "uninstall",
                    "local",
                    "--target",
                    str(project),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(omp_skill.is_symlink())

    def test_global_install_uses_active_omp_profile_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            agent_dir = temp / "profiles" / "work" / "agent"
            bin_dir = temp / "bin"
            bin_dir.mkdir()
            fake_omp = bin_dir / "omp"
            fake_omp.write_text(
                "#!/usr/bin/env python3\n"
                "import sys\n"
                "assert sys.argv[1:] == ['--profile', 'work', 'config', 'path']\n"
                f"print({str(agent_dir)!r})\n",
                encoding="utf-8",
            )
            fake_omp.chmod(0o755)

            env = os.environ.copy()
            env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
            rule = agent_dir / "rules" / "code.md"
            command = agent_dir / "commands" / "build.md"
            rule.parent.mkdir(parents=True)
            command.parent.mkdir(parents=True)
            rule.write_text("user OMP rule\n", encoding="utf-8")
            command.write_text("user OMP command\n", encoding="utf-8")

            result = subprocess.run(
                [
                    sys.executable,
                    str(INSTALLER),
                    "install",
                    "global",
                    "--profile",
                    "work",
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            installed = agent_dir / "skills" / "code-review" / "SKILL.md"
            self.assertTrue(installed.is_file())
            self.assertNotIn(".claude", str(installed))
            self.assertEqual(rule.read_text(encoding="utf-8"), "user OMP rule\n")
            self.assertEqual(command.read_text(encoding="utf-8"), "user OMP command\n")

    def test_make_local_targets_accept_project_paths_with_spaces(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "project with spaces"
            for target, runtime_dir in (
                ("local-install", ".claude"),
                ("omp-local-install", ".omp"),
            ):
                project = root / target
                result = subprocess.run(
                    [
                        "make",
                        target,
                        f"project-dir={project}",
                        f"PYTHON={sys.executable}",
                    ],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue(
                    (project / runtime_dir / "skills" / "code-review" / "SKILL.md").is_file()
                )


if __name__ == "__main__":
    unittest.main()
