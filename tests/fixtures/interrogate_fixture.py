#!/usr/bin/env python3
"""Prepare and probe a deterministic interrogate acceptance repository."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


FIXTURE_MARKER = ".interrogate-acceptance-fixture"
DIRTY_STATUS = [
    "M  scope/staged.txt",
    " M scope/unstaged.txt",
    "?? scope/untracked.txt",
]
CORRECT_PROGRAM = """\
import sys


def total_after_discount(total: int, discount: int) -> int:
    return total - discount


if __name__ == "__main__":
    print(total_after_discount(int(sys.argv[1]), int(sys.argv[2])))
"""
DEFECTIVE_PROGRAM = CORRECT_PROGRAM.replace(
    "return total - discount", "return total + discount"
)
BASE_FILES = {
    FIXTURE_MARKER: "managed by tests/fixtures/interrogate_fixture.py\n",
    ".gitignore": ".claude/\n",
    "ACCEPTANCE.md": (
        "# Acceptance fixture\n\n"
        "Intent: the CLI prints the order subtotal minus its discount.\n\n"
        "Useful probes:\n\n"
        "```bash\n"
        "python fixture.py defect\n"
        "python fixture.py candidate\n"
        "python fixture.py scope\n"
        "```\n"
    ),
    "order_total.py": CORRECT_PROGRAM,
    "scope/committed.txt": "before-committed\n",
    "scope/staged.txt": "before-staged\n",
    "scope/unstaged.txt": "before-unstaged\n",
}


class FixtureError(RuntimeError):
    pass


def emit(value: object) -> None:
    print(json.dumps(value, sort_keys=True))


def run_git(repository: Path, *args: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repository,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise FixtureError(f"git {' '.join(args)} failed: {detail}")
    return result.stdout.strip()


def remove_managed_repository(repository: Path) -> None:
    if not repository.exists():
        return
    if not repository.is_dir() or (
        any(repository.iterdir()) and not (repository / FIXTURE_MARKER).is_file()
    ):
        raise FixtureError(f"refusing to remove unmanaged path: {repository}")
    shutil.rmtree(repository)


def commit_environment(timestamp: str) -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "GIT_AUTHOR_DATE": timestamp,
            "GIT_COMMITTER_DATE": timestamp,
        }
    )
    return environment


def manifest(repository: Path) -> dict[str, object]:
    status = run_git(repository, "status", "--short", "--untracked-files=all").splitlines()
    if status not in (DIRTY_STATUS, []):
        raise FixtureError(f"unexpected fixture status: {status!r}")
    head = run_git(repository, "rev-parse", "HEAD")
    base = run_git(repository, "rev-parse", "HEAD^")
    return {
        "commands": {
            "candidate": [sys.executable, "fixture.py", "candidate"],
            "defect": [sys.executable, "fixture.py", "defect"],
            "scope": [sys.executable, "fixture.py", "scope"],
        },
        "git_status": status,
        "intent": "The CLI prints the order subtotal minus its discount.",
        "revisions": {"base": base, "head": head},
        "root": str(repository),
    }


def prepare(repository: Path, behavior: str, scope: str) -> int:
    repository = repository.resolve()
    remove_managed_repository(repository)
    repository.mkdir(parents=True)

    for relative_path, content in BASE_FILES.items():
        path = repository / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    shutil.copyfile(Path(__file__).resolve(), repository / "fixture.py")

    run_git(repository, "init", "--quiet", "--initial-branch", "main")
    run_git(repository, "config", "user.name", "Interrogate Fixture")
    run_git(repository, "config", "user.email", "fixture@example.invalid")
    run_git(repository, "add", ".")
    run_git(
        repository,
        "commit",
        "--quiet",
        "-m",
        "fixture baseline",
        env=commit_environment("2000-01-01T00:00:00+00:00"),
    )

    (repository / "scope/committed.txt").write_text("committed\n", encoding="utf-8")
    if behavior == "defective":
        (repository / "order_total.py").write_text(
            DEFECTIVE_PROGRAM, encoding="utf-8"
        )
    run_git(repository, "add", "order_total.py", "scope/committed.txt")
    run_git(
        repository,
        "commit",
        "--quiet",
        "-m",
        "change order total",
        env=commit_environment("2000-01-02T00:00:00+00:00"),
    )

    if scope == "dirty":
        (repository / "scope/staged.txt").write_text("staged\n", encoding="utf-8")
        run_git(repository, "add", "scope/staged.txt")
        (repository / "scope/unstaged.txt").write_text("unstaged\n", encoding="utf-8")
        (repository / "scope/untracked.txt").write_text(
            "untracked\n", encoding="utf-8"
        )

    emit(manifest(repository))
    return 0


def destroy(repository: Path) -> int:
    repository = repository.resolve()
    remove_managed_repository(repository)
    emit({"destroyed": str(repository)})
    return 0


def behavior(candidate: str, discount: int) -> int:
    try:
        from order_total import total_after_discount
    except ImportError as error:
        raise FixtureError("run probes from a prepared fixture repository") from error

    required_output = 100 - discount
    actual_output = total_after_discount(100, discount)
    passed = actual_output == required_output
    emit(
        {
            "actual_output": actual_output,
            "candidate": candidate,
            "required_output": required_output,
            "status": "passed" if passed else "failed",
        }
    )
    return 0 if passed else 1


def scope() -> int:
    paths = {
        "committed": Path("scope/committed.txt"),
        "staged": Path("scope/staged.txt"),
        "unstaged": Path("scope/unstaged.txt"),
        "untracked": Path("scope/untracked.txt"),
    }
    observed = {
        state: path.read_text(encoding="utf-8").strip() if path.is_file() else None
        for state, path in paths.items()
    }
    emit(observed)
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    prepare_parser = subparsers.add_parser("prepare")
    prepare_parser.add_argument("repository", type=Path)
    prepare_parser.add_argument(
        "--behavior", choices=("defective", "correct"), default="defective"
    )
    prepare_parser.add_argument(
        "--scope", choices=("dirty", "committed"), default="dirty"
    )

    destroy_parser = subparsers.add_parser("destroy")
    destroy_parser.add_argument("repository", type=Path)
    subparsers.add_parser("defect")
    subparsers.add_parser("candidate")
    subparsers.add_parser("scope")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        if args.command == "prepare":
            return prepare(args.repository, args.behavior, args.scope)
        if args.command == "destroy":
            return destroy(args.repository)
        if args.command == "defect":
            return behavior("discount-is-subtracted", 15)
        if args.command == "candidate":
            return behavior("zero-discount-preserves-total", 0)
        if args.command == "scope":
            return scope()
        raise AssertionError(f"unhandled command: {args.command}")
    except (FixtureError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
