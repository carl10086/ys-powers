#!/usr/bin/env python3
"""Read-only hash-level verifier for syncing skills/matt/ from upstream."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import pathlib
import subprocess
import sys
from dataclasses import dataclass
from typing import Callable

DEFAULT_REPO = "mattpocock/skills"
DEFAULT_LOCAL_ROOT = pathlib.Path("skills/matt")
UPSTREAM_PREFIXES = ("skills/engineering/", "skills/productivity/")
DEFAULT_ALLOWED_DIFFS = (
    "engineering/ask-matt/SKILL.md",
    "engineering/setup-matt-pocock-skills/SKILL.md",
    "productivity/README.md",
)


@dataclass(frozen=True)
class VerifyResult:
    matched_count: int
    total_local: int
    allowed_diffs: list[tuple[str, str, str]]
    unexpected_diffs: list[tuple[str, str, str]]
    extra_local: list[str]
    upstream_only: list[str]
    synced_ok: list[tuple[str, str]]
    synced_mismatches: list[tuple[str, str, str]]
    protected_ok: list[tuple[str, str]]
    protected_mismatches: list[tuple[str, str, str]]

    @property
    def ok(self) -> bool:
        return not (
            self.unexpected_diffs
            or self.extra_local
            or self.synced_mismatches
            or self.protected_mismatches
        )


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("utf-8")
    return hashlib.sha1(header + data).hexdigest()


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_upstream_tree(repo: str, ref: str) -> dict[str, str]:
    raw = subprocess.check_output(
        ["gh", "api", f"repos/{repo}/git/trees/{ref}?recursive=1"]
    )
    tree = json.loads(raw)["tree"]
    return {
        item["path"][len("skills/") :]: item["sha"]
        for item in tree
        if item["type"] == "blob"
        and item["path"].startswith(UPSTREAM_PREFIXES)
    }


def fetch_upstream_file(repo: str, ref: str, relpath: str) -> bytes:
    raw = subprocess.check_output(
        ["gh", "api", f"repos/{repo}/contents/skills/{relpath}?ref={ref}"]
    )
    return base64.b64decode(json.loads(raw)["content"])


def list_local_skill_files(local_root: pathlib.Path) -> list[str]:
    files = []
    for path in local_root.rglob("*"):
        if not path.is_file():
            continue
        if path.parent == local_root and path.name == "README.md":
            continue
        files.append(path.relative_to(local_root).as_posix())
    return sorted(files)


def verify_sync(
    *,
    local_root: pathlib.Path,
    upstream_tree: dict[str, str],
    fetch_file: Callable[[str], bytes],
    synced_files: list[str],
    protected_hashes: dict[str, str],
    allowed_diffs: set[str],
) -> VerifyResult:
    local_files = list_local_skill_files(local_root)
    matched_count = 0
    allowed_found: list[tuple[str, str, str]] = []
    unexpected_found: list[tuple[str, str, str]] = []
    extra_local: list[str] = []

    for rel in local_files:
        local_sha1 = git_blob_sha1((local_root / rel).read_bytes())
        if rel not in upstream_tree:
            extra_local.append(rel)
        elif local_sha1 == upstream_tree[rel]:
            matched_count += 1
        elif rel in allowed_diffs:
            allowed_found.append((rel, local_sha1, upstream_tree[rel]))
        else:
            unexpected_found.append((rel, local_sha1, upstream_tree[rel]))

    local_set = set(local_files)
    upstream_only = sorted(k for k in upstream_tree if k not in local_set)

    synced_ok: list[tuple[str, str]] = []
    synced_mismatches: list[tuple[str, str, str]] = []
    for rel in synced_files:
        local_256 = sha256_hex((local_root / rel).read_bytes())
        upstream_256 = sha256_hex(fetch_file(rel))
        if local_256 == upstream_256:
            synced_ok.append((rel, local_256))
        else:
            synced_mismatches.append((rel, local_256, upstream_256))

    protected_ok: list[tuple[str, str]] = []
    protected_mismatches: list[tuple[str, str, str]] = []
    for rel, expected_256 in protected_hashes.items():
        actual_256 = sha256_hex((local_root / rel).read_bytes())
        if actual_256 == expected_256:
            protected_ok.append((rel, actual_256))
        else:
            protected_mismatches.append((rel, actual_256, expected_256))

    return VerifyResult(
        matched_count=matched_count,
        total_local=len(local_files),
        allowed_diffs=allowed_found,
        unexpected_diffs=unexpected_found,
        extra_local=extra_local,
        upstream_only=upstream_only,
        synced_ok=synced_ok,
        synced_mismatches=synced_mismatches,
        protected_ok=protected_ok,
        protected_mismatches=protected_mismatches,
    )


def parse_protected(specs: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for spec in specs:
        if "=" not in spec:
            raise ValueError(f"Expected <relpath>=<sha256>, got: {spec}")
        rel, digest = spec.split("=", 1)
        result[rel] = digest.lower()
    return result


def print_report(ref: str, res: VerifyResult) -> None:
    print(f"=== Full-tree git blob SHA-1 vs {ref[:7]} ===")
    print(f"Matched: {res.matched_count}/{res.total_local}")
    if res.allowed_diffs:
        print(f"Allowed local exceptions ({len(res.allowed_diffs)}):")
        for rel, lsha, usha in res.allowed_diffs:
            print(f"  [ALLOWED] {rel} (local={lsha[:10]} upstream={usha[:10]})")
    if res.unexpected_diffs:
        print(f"Unexpected diffs ({len(res.unexpected_diffs)}):")
        for rel, lsha, usha in res.unexpected_diffs:
            print(f"  [FAIL] {rel} (local={lsha} upstream={usha})")
    if res.extra_local:
        print(f"Extra local files ({len(res.extra_local)}): {res.extra_local}")
    if res.upstream_only:
        print(f"Upstream-only files ({len(res.upstream_only)}): {res.upstream_only}")

    if res.synced_ok or res.synced_mismatches:
        print("\n=== Synced files SHA-256 ===")
        for rel, digest in res.synced_ok:
            print(f"  [OK] {rel} ({digest})")
        for rel, l256, u256 in res.synced_mismatches:
            print(f"  [FAIL] {rel}\n         local:    {l256}\n         upstream: {u256}")

    if res.protected_ok or res.protected_mismatches:
        print("\n=== Protected files baseline SHA-256 ===")
        for rel, digest in res.protected_ok:
            print(f"  [OK] {rel} ({digest})")
        for rel, actual, expected in res.protected_mismatches:
            print(f"  [FAIL] {rel}\n         actual:   {actual}\n         expected: {expected}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hash-level verifier for skills/matt/ sync.")
    parser.add_argument("--ref", required=True, help="Upstream commit SHA or ref.")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="Upstream GitHub owner/repo.")
    parser.add_argument("--local-root", type=pathlib.Path, default=DEFAULT_LOCAL_ROOT)
    parser.add_argument("--synced", action="append", default=[], help="Synced relpath to SHA-256 verify.")
    parser.add_argument("--protected", action="append", default=[], help="<relpath>=<sha256> baseline check.")
    parser.add_argument("--allow-diff", action="append", default=None, help="Allowed local-exception relpath.")
    args = parser.parse_args(argv)

    allowed = set(DEFAULT_ALLOWED_DIFFS if args.allow_diff is None else args.allow_diff)
    protected = parse_protected(args.protected)
    upstream_tree = fetch_upstream_tree(args.repo, args.ref)
    res = verify_sync(
        local_root=args.local_root,
        upstream_tree=upstream_tree,
        fetch_file=lambda rel: fetch_upstream_file(args.repo, args.ref, rel),
        synced_files=args.synced,
        protected_hashes=protected,
        allowed_diffs=allowed,
    )
    print_report(args.ref, res)
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
