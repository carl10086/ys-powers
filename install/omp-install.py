#!/usr/bin/env python3
"""将 ys-powers skills 安装到 OMP 原生目录。"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from install import do_install, do_uninstall, get_project_root, _validate_uninstall


def get_omp_agent_dir(profile: str | None = None) -> Path:
    """通过 OMP CLI 获取当前 profile 的 agent directory。"""
    command = ["omp"]
    if profile:
        command.extend(["--profile", profile])
    command.extend(["config", "path"])

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
        )
    except FileNotFoundError as error:
        raise RuntimeError("找不到 omp executable，无法解析 global 安装目录") from error
    except subprocess.CalledProcessError as error:
        detail = error.stderr.strip() or error.stdout.strip() or str(error)
        raise RuntimeError(f"omp config path 执行失败: {detail}") from error

    output = result.stdout.strip()
    agent_dir = Path(output).expanduser() if output else None
    if agent_dir is None or not agent_dir.is_absolute():
        raise RuntimeError(f"omp config path 返回了无效路径: {output!r}")
    return agent_dir


def get_target_dir(
    scope: str,
    target: Path | None = None,
    profile: str | None = None,
) -> Path:
    """返回 OMP 配置根目录。"""
    if scope == "global":
        return get_omp_agent_dir(profile)
    if target:
        return target / ".omp"
    return Path.cwd() / ".omp"


def get_skills_target_dir(scope: str, target_dir: Path) -> Path:
    """全局 skills 使用跨 profile 的 Agents 共享目录。"""
    if scope == "global":
        return Path.home() / ".agents"
    return target_dir


def get_rules_target_dirs(scope: str, target_dir: Path) -> list[Path]:
    """返回需要同步 rules/*.md 的目标目录（同时覆盖 OMP 与 AGY）。"""
    if scope == "global":
        return [
            Path.home() / ".agents" / "rules",
            Path.home() / ".gemini" / "config" / "rules",
        ]
    return [target_dir.parent / ".agents" / "rules"]


def unlink_legacy_skills_root(target_dir: Path) -> bool:
    """删除 legacy skills 根链接，但绝不进入链接目标。"""
    skills_root = target_dir / "skills"
    if not skills_root.is_symlink():
        return False
    skills_root.unlink()
    print(f"  已移除 legacy OMP skills 软链接: {skills_root}")
    return True


def cleanup_legacy_global_skills(project_root: Path, agent_dir: Path) -> bool:
    """清理旧 profile 内的 ys-powers skills，保留其他用户能力。"""
    if unlink_legacy_skills_root(agent_dir):
        return True
    return do_uninstall(
        project_root,
        agent_dir,
        "global",
        cleanup_legacy=False,
    )


OMP_SYSTEM_SOURCE = "install/omp_system.md"
OMP_SYSTEM_TARGET = "APPEND_SYSTEM.md"
RULES_SOURCE_DIR = "rules"


def _sync_rules_to_dir(rule_files: list[Path], rule_dir: Path, *, remove: bool) -> None:
    if remove:
        for src in rule_files:
            target = rule_dir / src.name
            if target.is_symlink() or target.is_file():
                target.unlink()
                print(f"  已移除规则: {target}")
        return

    rule_dir.mkdir(parents=True, exist_ok=True)
    for src in rule_files:
        target = rule_dir / src.name
        if target.is_symlink():
            target.unlink()
        shutil.copy2(src, target)
        print(f"  已同步规则: {RULES_SOURCE_DIR}/{src.name} → {target}")


def sync_rules(project_root: Path, rule_dirs: list[Path], *, remove: bool) -> bool:
    """同步 repo 的 rules/*.md 到目标规则目录，卸载时只删同名文件。"""
    source_dir = project_root / RULES_SOURCE_DIR
    if not source_dir.is_dir():
        return True
    rule_files = sorted(
        p for p in source_dir.glob("*.md") if p.is_file() and not p.name.startswith(".")
    )
    if not rule_files:
        return True

    try:
        for rule_dir in rule_dirs:
            _sync_rules_to_dir(rule_files, rule_dir, remove=remove)
        return True
    except OSError as error:
        print(f"✗ 同步 rules 失败: {error}", file=sys.stderr)
        return False


def sync_omp_system(project_root: Path, target_dir: Path, *, remove: bool) -> bool:
    """把 repo 维护的 omp_system 同步为 OMP 的 APPEND_SYSTEM.md。

    uninstall 时只在目标内容与 repo 源文件一致时才删除，保留用户自行修改过的版本。
    """
    source = project_root / OMP_SYSTEM_SOURCE
    target = target_dir / OMP_SYSTEM_TARGET

    if not source.is_file():
        print(f"✗ 缺少源文件: {OMP_SYSTEM_SOURCE}", file=sys.stderr)
        return False

    try:
        if remove:
            if target.is_file() and target.read_text(encoding="utf-8") == source.read_text(
                encoding="utf-8"
            ):
                target.unlink()
                print(f"  已移除 {target}")
            return True

        target_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        print(f"  已同步 {OMP_SYSTEM_SOURCE} → {target}")
        return True
    except OSError as error:
        print(f"✗ 同步 {OMP_SYSTEM_TARGET} 失败: {error}", file=sys.stderr)
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="ys-powers OMP installer")
    parser.add_argument(
        "action",
        choices=["install", "update", "uninstall"],
        help="install, update, or uninstall",
    )
    parser.add_argument(
        "scope",
        choices=["global", "local"],
        help="global (~/.agents/) or local (./.omp/)",
    )
    parser.add_argument(
        "-p",
        "--target",
        type=Path,
        default=None,
        help="target project directory (local scope only)",
    )
    parser.add_argument(
        "--profile",
        default=None,
        help="OMP profile for APPEND_SYSTEM.md and legacy skill cleanup",
    )
    args = parser.parse_args()

    if args.scope == "global" and args.target is not None:
        parser.error("--target is only valid with local scope")
    if args.scope == "local" and args.profile is not None:
        parser.error("--profile is only valid with global scope")

    project_root = get_project_root()
    guard_file = (
        project_root
        / "skills"
        / "matt"
        / "engineering"
        / "setup-matt-pocock-skills"
        / "SKILL.md"
    )
    if not guard_file.exists():
        print(f"✗ 无法定位 Matt skills source tree: {project_root}", file=sys.stderr)
        print("  请确保从 ys-powers 仓库内运行此脚本。", file=sys.stderr)
        return 1

    try:
        target_dir = get_target_dir(args.scope, args.target, args.profile)
    except RuntimeError as error:
        print(f"✗ {error}", file=sys.stderr)
        return 1
    skills_target_dir = get_skills_target_dir(args.scope, target_dir)
    rules_target_dirs = get_rules_target_dirs(args.scope, target_dir)
    print(f"项目根目录: {project_root}")
    print(f"OMP 配置根目录: {target_dir}")
    print(f"Skills 目标根目录: {skills_target_dir}")
    print(f"Rules 目标目录: {', '.join(str(d) for d in rules_target_dirs)}")
    print()

    if args.action in ("install", "update"):
        if args.scope == "local":
            unlink_legacy_skills_root(target_dir)
        success = do_install(
            project_root,
            skills_target_dir,
            args.scope,
            cleanup_legacy=False,
        )
        if success and args.scope == "global":
            success = cleanup_legacy_global_skills(project_root, target_dir)
    elif args.scope == "global":
        if not (skills_target_dir / "skills").exists() and not (
            target_dir / "skills"
        ).exists() and not (target_dir / "skills").is_symlink():
            print("⚠ 未检测到 ys-powers 的 OMP skills 安装痕迹", file=sys.stderr)
            return 1
        success = do_uninstall(
            project_root,
            skills_target_dir,
            args.scope,
            cleanup_legacy=False,
        )
        legacy_success = cleanup_legacy_global_skills(project_root, target_dir)
        success = legacy_success and success
    elif unlink_legacy_skills_root(target_dir):
        success = True
    else:
        if not _validate_uninstall(target_dir, args.scope):
            return 1
        success = do_uninstall(
            project_root,
            target_dir,
            args.scope,
            cleanup_legacy=False,
        )

    if success:
        success = sync_omp_system(
            project_root,
            target_dir,
            remove=args.action == "uninstall",
        )
    if success:
        success = sync_rules(
            project_root,
            rules_target_dirs,
            remove=args.action == "uninstall",
        )

    print()
    if success:
        print(f"✓ OMP 操作完成: {args.action} {args.scope}")
        print("  重开 OMP session 以刷新 skills。")
        return 0

    print(f"✗ OMP 操作失败: {args.action} {args.scope}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
