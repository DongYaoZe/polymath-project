#!/usr/bin/env python3
"""Fail CI if known private exports or obvious credentials re-enter the repo."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_NAMES = {"course_tree.json", "course_graph.json"}
FORBIDDEN_PARTS = ("培养方案", "progress/")
SECRET_PATTERNS = [
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"ghp_[A-Za-z0-9]{30,}"),
    re.compile(rb"github_pat_[A-Za-z0-9_]{30,}"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]
ALLOWED_NODE_KEYS = {"id", "title", "area"}


def tracked_files() -> list[str]:
    output = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return [p.decode("utf-8") for p in output.split(b"\0") if p]


def main() -> int:
    problems: list[str] = []
    for rel in tracked_files():
        normalized = rel.replace("\\", "/")
        if Path(normalized).name in FORBIDDEN_NAMES or any(part in normalized for part in FORBIDDEN_PARTS):
            problems.append(f"forbidden tracked artifact: {normalized}")
        path = ROOT / rel
        if not path.is_file() or path.stat().st_size > 2_500_000:
            continue
        blob = path.read_bytes()
        for pattern in SECRET_PATTERNS:
            if pattern.search(blob):
                problems.append(f"possible secret in: {normalized}")
                break

    graph_path = ROOT / "data" / "public" / "learning_graph.json"
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    for i, node in enumerate(graph.get("nodes", [])):
        extra = set(node) - ALLOWED_NODE_KEYS
        if extra:
            problems.append(f"public graph node {i} has forbidden fields: {sorted(extra)}")
            break
    if set(graph) != {"schema_version", "description", "nodes", "edges"}:
        problems.append(f"public graph top-level keys are not allowlisted: {sorted(graph)}")

    if problems:
        print("repository safety check FAILED")
        for item in problems:
            print("-", item)
        return 1
    print("repository safety check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
