#!/usr/bin/env python3
"""将 ys-powers skills 安装到 OMP 原生目录。"""

import argparse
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
    """返回 OMP 的 user 或 project 配置根目录。"""
    if scope == "global":
        return get_omp_agent_dir(profile)
    if target:
        return target / ".omp"
    return Path.cwd() / ".omp"

def unlink_legacy_skills_root(target_dir: Path) -> bool:
    """删除 legacy skills 根链接，但绝不进入链接目标。"""
    skills_root = target_dir / "skills"
    if not skills_root.is_symlink():
        return False
    skills_root.unlink()
    print(f"  已移除 legacy OMP skills 软链接: {skills_root}")
    return True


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
        help="global ($(omp config path)/) or local (./.omp/)",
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
        help="OMP profile for global scope",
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
    print(f"项目根目录: {project_root}")
    print(f"OMP 目标根目录: {target_dir}")
    print()

    if args.action in ("install", "update"):
        unlink_legacy_skills_root(target_dir)
        success = do_install(
            project_root,
            target_dir,
            args.scope,
            cleanup_legacy=False,
        )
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

    print()
    if success:
        print(f"✓ OMP 操作完成: {args.action} {args.scope}")
        print("  在现有 OMP session 中运行 /reload-plugins 以刷新 skills。")
        return 0

    print(f"✗ OMP 操作失败: {args.action} {args.scope}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
