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
            local_rule = project / ".agents" / "rules" / "code.md"
            self.assertTrue(local_rule.is_file())
            self.assertEqual(
                local_rule.read_text(encoding="utf-8"),
                (ROOT / "rules" / "code.md").read_text(encoding="utf-8"),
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
            self.assertFalse((project / ".agents" / "rules" / "code.md").exists())

    def test_local_uninstall_removes_synced_rules_and_keeps_custom(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "project"
            omp_skill = project / ".omp" / "skills" / "code-review" / "SKILL.md"
            omp_skill.parent.mkdir(parents=True)
            omp_skill.write_text("installed\n", encoding="utf-8")
            synced_rule = project / ".agents" / "rules" / "code.md"
            custom_rule = project / ".agents" / "rules" / "custom.md"
            synced_rule.parent.mkdir(parents=True)
            synced_rule.write_text("synced\n", encoding="utf-8")
            custom_rule.write_text("keep local\n", encoding="utf-8")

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
            self.assertFalse(synced_rule.exists())
            self.assertEqual(custom_rule.read_text(encoding="utf-8"), "keep local\n")

    def test_global_install_uses_shared_agents_and_cleans_legacy_profile(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            home = temp / "home"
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
            env["HOME"] = str(home)
            env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
            rule = agent_dir / "rules" / "code.md"
            command = agent_dir / "commands" / "build.md"
            legacy_skill = agent_dir / "skills" / "code-review" / "SKILL.md"
            native_only = agent_dir / "skills" / "native-only" / "SKILL.md"
            rule.parent.mkdir(parents=True)
            command.parent.mkdir(parents=True)
            legacy_skill.parent.mkdir(parents=True)
            native_only.parent.mkdir(parents=True)
            rule.write_text("user OMP rule\n", encoding="utf-8")
            command.write_text("user OMP command\n", encoding="utf-8")
            legacy_skill.write_text("old copy\n", encoding="utf-8")
            native_only.write_text("keep native\n", encoding="utf-8")

            shared_skills = home / ".agents" / "skills"
            unrelated = shared_skills / "unrelated" / "SKILL.md"
            unrelated.parent.mkdir(parents=True)
            unrelated.write_text("keep shared\n", encoding="utf-8")
            skill_lock = home / ".agents" / ".skill-lock.json"
            skill_lock.write_text("{}\n", encoding="utf-8")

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
            installed = shared_skills / "code-review" / "SKILL.md"
            self.assertTrue(installed.is_file())
            self.assertFalse(legacy_skill.exists())
            self.assertEqual(native_only.read_text(encoding="utf-8"), "keep native\n")
            self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep shared\n")
            self.assertEqual(skill_lock.read_text(encoding="utf-8"), "{}\n")
            self.assertEqual(rule.read_text(encoding="utf-8"), "user OMP rule\n")
            self.assertEqual(command.read_text(encoding="utf-8"), "user OMP command\n")
            self.assertTrue((agent_dir / "APPEND_SYSTEM.md").is_file())
            expected_rule = (ROOT / "rules" / "code.md").read_text(encoding="utf-8")
            self.assertEqual(
                (home / ".agents" / "rules" / "code.md").read_text(encoding="utf-8"),
                expected_rule,
            )
            self.assertEqual(
                (home / ".gemini" / "config" / "rules" / "code.md").read_text(encoding="utf-8"),
                expected_rule,
            )

    def test_global_uninstall_removes_shared_and_legacy_skills(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            home = temp / "home"
            agent_dir = temp / "agent"
            bin_dir = temp / "bin"
            bin_dir.mkdir()
            fake_omp = bin_dir / "omp"
            fake_omp.write_text(
                "#!/usr/bin/env python3\n"
                "import sys\n"
                "assert sys.argv[1:] == ['config', 'path']\n"
                f"print({str(agent_dir)!r})\n",
                encoding="utf-8",
            )
            fake_omp.chmod(0o755)

            env = os.environ.copy()
            env["HOME"] = str(home)
            env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
            shared_skill = home / ".agents" / "skills" / "code-review" / "SKILL.md"
            shared_only = home / ".agents" / "skills" / "shared-only" / "SKILL.md"
            legacy_skill = agent_dir / "skills" / "code-review" / "SKILL.md"
            native_only = agent_dir / "skills" / "native-only" / "SKILL.md"
            for path, content in (
                (shared_skill, "shared\n"),
                (shared_only, "keep shared\n"),
                (legacy_skill, "legacy\n"),
                (native_only, "keep native\n"),
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            append_system = agent_dir / "APPEND_SYSTEM.md"
            append_system.write_text(
                (ROOT / "install" / "omp_system.md").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            shared_rule = home / ".agents" / "rules" / "code.md"
            shared_custom_rule = home / ".agents" / "rules" / "custom.md"
            agy_rule = home / ".gemini" / "config" / "rules" / "code.md"
            agy_custom_rule = home / ".gemini" / "config" / "rules" / "custom.md"
            for path, content in (
                (shared_rule, "synced\n"),
                (shared_custom_rule, "keep custom omp\n"),
                (agy_rule, "synced\n"),
                (agy_custom_rule, "keep custom agy\n"),
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(INSTALLER), "uninstall", "global"],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(shared_skill.exists())
            self.assertFalse(legacy_skill.exists())
            self.assertEqual(shared_only.read_text(encoding="utf-8"), "keep shared\n")
            self.assertEqual(native_only.read_text(encoding="utf-8"), "keep native\n")
            self.assertFalse(append_system.exists())
            self.assertFalse(shared_rule.exists())
            self.assertFalse(agy_rule.exists())
            self.assertEqual(shared_custom_rule.read_text(encoding="utf-8"), "keep custom omp\n")
            self.assertEqual(agy_custom_rule.read_text(encoding="utf-8"), "keep custom agy\n")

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
