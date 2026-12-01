"""文件系统操作：安装策略、stale cleanup、卸载"""

import filecmp
import json
import shutil
import sys
from pathlib import Path

def cleanup_stale_files(project_root: Path, source_name: str, target_dir: Path) -> None:
    """
    根据 renames.json 清理目标目录中的 stale 文件。

    读取 install/renames.json，根据当前 source_name 取对应映射，
    删除目标目录中仍存在的旧名文件。
    """
    renames_path = project_root / "install" / "renames.json"

    if not renames_path.exists():
        return

    try:
        with open(renames_path, 'r', encoding='utf-8') as f:
            renames = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"  警告: 无法读取 renames.json: {e}", file=sys.stderr)
        return

    if not isinstance(renames, dict):
        print(f"  警告: renames.json 格式错误，应为对象", file=sys.stderr)
        return

    source_renames = renames.get(source_name, {})
    if not isinstance(source_renames, dict):
        print(f"  警告: renames.json 中 {source_name} 不是对象", file=sys.stderr)
        return

    if not source_renames:
        return

    for old_name in source_renames:
        # 防止路径遍历：跳过包含路径分隔符或以 . 开头的名称
        if "/" in old_name or "\\" in old_name or old_name.startswith("."):
            print(f"  跳过非法重命名键: {old_name}", file=sys.stderr)
            continue

        stale_file = target_dir / old_name
        try:
            if stale_file.is_dir() and not stale_file.is_symlink():
                shutil.rmtree(stale_file)
                print(f"  清理 stale 目录: {old_name}")
            else:
                stale_file.unlink()
                print(f"  清理 stale 文件: {old_name}")
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"  错误: 无法删除 {old_name}: {e}", file=sys.stderr)


def _collect_changes(source_dir: Path, target_dir: Path) -> list[tuple[str, str]]:
    """收集源目录相对于目标目录的一级子项变更。

    Args:
        source_dir: 源目录路径（调用者需确保存在）
        target_dir: 目标目录路径

    Returns:
        [(mark, name), ...]，mark 为 'A'（新增）或 'M'（修改）
    """
    # 目标目录不存在时，所有源子项均为新增，避免重复调用 exists()
    if not target_dir.exists():
        return [
            ("A", item.name)
            for item in source_dir.iterdir()
            if "/" not in item.name and "\\" not in item.name and not item.name.startswith(".")
        ]

    changes: list[tuple[str, str]] = []

    for item in source_dir.iterdir():
        if "/" in item.name or "\\" in item.name or item.name.startswith("."):
            continue

        target_item = target_dir / item.name
        if not target_item.exists():
            changes.append(("A", item.name))
            continue

        try:
            if item.is_file() and target_item.is_file():
                if not filecmp.cmp(item, target_item, shallow=True):
                    changes.append(("M", item.name))
            elif item.is_dir() and target_item.is_dir():
                dc = filecmp.dircmp(str(item), str(target_item))
                if dc.diff_files or dc.left_only or dc.right_only or dc.funny_files:
                    changes.append(("M", item.name))
            else:
                # 类型不同（文件 vs 目录）→ 视为修改
                changes.append(("M", item.name))
        except OSError:
            # 无法读取目标项时保守标记为修改（PermissionError/FileNotFoundError 等均为 OSError 子类）
            changes.append(("M", item.name))

    return changes


def install_folder_level(source_dir: Path, target_dir: Path) -> bool:
    """
    文件夹级全量覆盖策略

    对于源目录中的每个子项（文件/文件夹）：
    - 如果目标中存在同名项，删除它
    - 然后复制源项到目标

    保留目标目录中独有的、不在源目录中的项目
    """
    try:
        # 确保目标目录存在
        target_dir.mkdir(parents=True, exist_ok=True)
        # 遍历源目录中的所有项目
        for source_item in source_dir.iterdir():
            # 防止路径遍历：跳过包含路径分隔符或以 . 开头的名称
            if "/" in source_item.name or "\\" in source_item.name or source_item.name.startswith("."):
                print(f"  跳过非法名称: {source_item.name}", file=sys.stderr)
                continue
            target_item = target_dir / source_item.name

            # 如果目标中已存在同名项，删除它
            if target_item.exists():
                if target_item.is_dir():
                    shutil.rmtree(target_item)
                else:
                    target_item.unlink()

            # 复制源项到目标
            if source_item.is_dir():
                shutil.copytree(source_item, target_item)
            else:
                shutil.copy2(source_item, target_item)

        return True
    except PermissionError as e:
        print(f"    错误: 权限不足 - {e}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"    错误: 复制过程中发生错误 - {e}", file=sys.stderr)
        return False


def install_skill_bucket(source_dir: Path, target_dir: Path) -> bool:
    """将一个来源目录安装为 Claude 可发现的扁平 skill 目录。"""
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        for source_item in source_dir.iterdir():
            if (
                not source_item.is_dir()
                or "/" in source_item.name
                or "\\" in source_item.name
                or source_item.name.startswith(".")
            ):
                continue
            target_item = target_dir / source_item.name
            if target_item.is_symlink():
                target_item.unlink()
            elif target_item.exists():
                if target_item.is_dir():
                    shutil.rmtree(target_item)
                else:
                    target_item.unlink()
            shutil.copytree(source_item, target_item)
        return True
    except PermissionError as e:
        print(f"    错误: 权限不足 - {e}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"    错误: 复制过程中发生错误 - {e}", file=sys.stderr)
        return False


def uninstall_skill_bucket(source_dir: Path, target_dir: Path) -> bool:
    """卸载一个来源目录已安装的扁平 skills。"""
    if not target_dir.exists():
        return True
    try:
        for source_item in source_dir.iterdir():
            if (
                not source_item.is_dir()
                or "/" in source_item.name
                or "\\" in source_item.name
                or source_item.name.startswith(".")
            ):
                continue
            target_item = target_dir / source_item.name
            if target_item.is_symlink():
                target_item.unlink()
            elif target_item.is_dir():
                shutil.rmtree(target_item)
            elif target_item.exists():
                target_item.unlink()
        return True
    except PermissionError as e:
        print(f"    错误: 权限不足 - {e}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"    错误: 删除过程中发生错误 - {e}", file=sys.stderr)
        return False

def install_file_level(source_dir: Path, target_dir: Path) -> bool:
    """
    文件级同名覆盖策略

    使用 shutil.copytree 的 dirs_exist_ok=True 参数：
    - 同名文件会被覆盖
    - 目标独有的文件/文件夹会被保留
    - 源目录中新增的文件会被复制
    """
    try:
        # dirs_exist_ok=True 实现文件级增量覆盖
        shutil.copytree(source_dir, target_dir, dirs_exist_ok=True)
        return True
    except PermissionError as e:
        print(f"    错误: 权限不足 - {e}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"    错误: 复制过程中发生错误 - {e}", file=sys.stderr)
        return False


def install_directory(
    project_root: Path,
    source_name: str,
    target_dir: Path,
    target_name: str,
    strategy: str
) -> bool:
    """
    安装单个目录

    Args:
        project_root: ys-powers 项目根目录
        source_name: 源目录名（相对于项目根目录）
        target_dir: 目标目录（如 ~/.claude/ 或 ./.claude/）
        target_name: 目标子目录名（如 skills, rules）
        strategy: 复制策略 ('folder'、'file' 或 'skill-bucket')

    Returns:
        是否安装成功
    """
    source_dir = project_root / source_name
    target_subdir = target_dir / target_name

    # 检查源目录是否存在
    if not source_dir.exists():
        print(f"⚠ {source_name.capitalize()} 目录不存在，跳过")
        print(f"  源路径: {source_dir}")
        return False

    if not source_dir.is_dir():
        print(f"⚠ {source_name.capitalize()} 路径不是目录，跳过", file=sys.stderr)
        print(f"  源路径: {source_dir}", file=sys.stderr)
        return False

    # 清理 stale 文件，再执行覆盖；folder 策略也需要清理已从源目录删除的子项。
    cleanup_stale_files(project_root, source_name, target_subdir)

    # 收集变更（在安装前，基于当前源和目标状态）
    if strategy == "skill-bucket":
        changes = [
            (
                "A" if not (target_subdir / item.name).exists() else "M",
                item.name,
            )
            for item in source_dir.iterdir()
            if item.is_dir() and not item.name.startswith(".")
        ]
    else:
        changes = _collect_changes(source_dir, target_subdir)

    # 根据策略执行复制
    if strategy == "skill-bucket":
        strategy_desc = "扁平 skill 安装"
        success = install_skill_bucket(source_dir, target_subdir)
    elif strategy == "folder":
        strategy_desc = "文件夹级全量覆盖"
        success = install_folder_level(source_dir, target_subdir)
    elif strategy == "file":
        strategy_desc = "文件级同名覆盖"
        success = install_file_level(source_dir, target_subdir)
    else:
        print(f"✗ {source_name.capitalize()} 未知策略: {strategy}", file=sys.stderr)
        return False

    # 输出结果
    if success:
        print(f"✓ {source_name.capitalize()} 安装成功（{strategy_desc}）")
        print(f"  源目录: {source_dir}")
        print(f"  目标目录: {target_subdir}")
        for mark, name in changes:
            print(f"  {mark} {name}")
    else:
        print(f"✗ {source_name.capitalize()} 安装失败", file=sys.stderr)

    return success


def uninstall_directory(
    project_root: Path,
    source_name: str,
    target_dir: Path,
    target_name: str,
    strategy: str,
) -> bool:
    """
    卸载单个目录

    遍历源目录中的每个项目，仅删除目标目录中与之同名的文件/目录。
    对于 file 策略，额外清理 renames.json 中记录的旧名。
    绝不删除整个目标目录，保留目标中不在源目录里的项目。

    Args:
        project_root: ys-powers 项目根目录
        source_name: 源目录名（相对于项目根目录）
        target_dir: 目标目录（如 ~/.claude/ 或 ./.claude/）
        target_name: 目标子目录名（如 skills, rules）
        strategy: 复制策略 ('folder' 或 'file')，用于决定是否清理 stale 文件

    Returns:
        是否卸载成功（目标不存在视为成功）
    """
    # strategy 当前未使用，保留参数以维持 API 一致性
    _ = strategy

    source_dir = project_root / source_name
    target_subdir = target_dir / target_name

    if not target_subdir.exists():
        print(f"ℹ {target_name.capitalize()} 未安装，跳过卸载")
        return True

    if not source_dir.exists():
        print(f"✗ {source_name.capitalize()} 源目录不存在，跳过卸载", file=sys.stderr)
        return False
    if strategy == "skill-bucket":
        success = uninstall_skill_bucket(source_dir, target_subdir)
        if success:
            print(f"✓ {source_name.capitalize()} 卸载成功")
        else:
            print(f"✗ {source_name.capitalize()} 卸载失败", file=sys.stderr)
        return success


    all_ok = True

    # 遍历源目录，删除目标中同名的项目
    for source_item in source_dir.iterdir():
        # 路径遍历防护
        if (
            "/" in source_item.name
            or "\\" in source_item.name
            or source_item.name.startswith(".")
        ):
            continue

        target_item = target_subdir / source_item.name
        if target_item.exists():
            try:
                if target_item.is_dir():
                    shutil.rmtree(target_item)
                else:
                    target_item.unlink()
                print(f"  删除: {target_name}/{source_item.name}")
            except PermissionError as e:
                print(
                    f"  错误: 无法删除 {target_name}/{source_item.name}: 权限不足 - {e}",
                    file=sys.stderr,
                )
                all_ok = False
            except Exception as e:
                print(
                    f"  错误: 无法删除 {target_name}/{source_item.name}: {e}",
                    file=sys.stderr,
                )
                all_ok = False

    # 清理 renames.json 中记录的旧名
    cleanup_stale_files(project_root, source_name, target_subdir)

    if all_ok:
        print(f"✓ {target_name.capitalize()} 卸载成功")
    else:
        print(f"✗ {target_name.capitalize()} 卸载失败", file=sys.stderr)

    return all_ok
