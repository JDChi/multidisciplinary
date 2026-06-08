#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
FRONTMATTER_DELIMITER = "---"
REQUIRED_FIELDS = ("disciplines", "description")


def repo_root(root: str | None) -> Path:
    return Path(root).resolve() if root else REPO_ROOT


def knowledge_root(root: Path) -> Path:
    return root / "knowledge"


def normalize_knowledge_path(root: Path, raw_path: str) -> Path:
    path = Path(raw_path)
    if not path.is_absolute():
        path = root / path
    return path.resolve()


def relative_to_root(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root).as_posix()


def parse_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def parse_frontmatter_text(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != FRONTMATTER_DELIMITER:
        return {}

    metadata: dict[str, Any] = {}
    current_list_key: str | None = None

    for line in lines[1:]:
        stripped = line.strip()
        if stripped == FRONTMATTER_DELIMITER:
            return metadata
        if not stripped:
            continue

        if current_list_key and stripped.startswith("- "):
            metadata[current_list_key].append(parse_scalar(stripped[2:]))
            continue

        current_list_key = None
        if ":" not in line:
            raise ValueError(f"Invalid frontmatter line: {line}")

        key, raw_value = line.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()
        if not raw_value:
            metadata[key] = []
            current_list_key = key
        else:
            metadata[key] = parse_scalar(raw_value)

    raise ValueError("Unclosed frontmatter block")


def read_frontmatter(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        first_line = handle.readline()
        if first_line.strip() != FRONTMATTER_DELIMITER:
            return {}

        frontmatter_lines = [FRONTMATTER_DELIMITER]
        for line in handle:
            frontmatter_lines.append(line.rstrip("\n"))
            if line.strip() == FRONTMATTER_DELIMITER:
                return parse_frontmatter_text("\n".join(frontmatter_lines))

    raise ValueError("Unclosed frontmatter block")


def iter_knowledge_files(root: Path) -> list[Path]:
    base = knowledge_root(root)
    if not base.exists():
        return []
    return sorted(path for path in base.rglob("*.md") if path.is_file())


def build_entry(root: Path, path: Path) -> dict[str, Any]:
    metadata = read_frontmatter(path)
    return {
        "path": relative_to_root(root, path),
        "disciplines": metadata.get("disciplines", []),
        "description": metadata.get("description", ""),
    }


def list_entries(root: Path) -> dict[str, list[dict[str, Any]]]:
    return {"entries": [build_entry(root, path) for path in iter_knowledge_files(root)]}


def search_blob(entry: dict[str, Any]) -> str:
    parts = [entry["path"], str(entry.get("description", ""))]
    disciplines = entry.get("disciplines", [])
    if isinstance(disciplines, list):
        parts.extend(str(item) for item in disciplines)
    return " ".join(parts).lower()


def score_entry(entry: dict[str, Any], terms: list[str]) -> int:
    blob = search_blob(entry)
    score = 0
    for term in terms:
        score += blob.count(term)
        if term in str(entry["path"]).lower():
            score += 2
        disciplines = entry.get("disciplines", [])
        if isinstance(disciplines, list) and term in " ".join(disciplines).lower():
            score += 2
    return score


def search_entries(root: Path, query: str, limit: int) -> dict[str, list[dict[str, Any]]]:
    terms = [term.lower() for term in query.split() if term.strip()]
    if not terms:
        return {"entries": []}

    matches: list[tuple[int, str, dict[str, Any]]] = []
    for entry in list_entries(root)["entries"]:
        blob = search_blob(entry)
        if all(term in blob for term in terms):
            matches.append((score_entry(entry, terms), entry["path"], entry))

    matches.sort(key=lambda item: (-item[0], item[1]))
    return {"entries": [entry for _, _, entry in matches[:limit]]}


def check_file(root: Path, path: Path) -> list[str]:
    relative_path = relative_to_root(root, path)
    issues: list[str] = []

    try:
        metadata = read_frontmatter(path)
    except ValueError as exc:
        return [f"{relative_path}: {exc}"]

    if not metadata:
        return [f"{relative_path}: missing frontmatter"]

    for field in REQUIRED_FIELDS:
        if field not in metadata:
            issues.append(f"{relative_path}: missing required frontmatter field '{field}'")

    disciplines = metadata.get("disciplines")
    if "disciplines" in metadata:
        if not isinstance(disciplines, list):
            issues.append(f"{relative_path}: frontmatter field 'disciplines' must be a list")
        elif not disciplines:
            issues.append(f"{relative_path}: frontmatter field 'disciplines' must not be empty")

    description = metadata.get("description")
    if "description" in metadata and not isinstance(description, str):
        issues.append(f"{relative_path}: frontmatter field 'description' must be a string")
    elif isinstance(description, str) and not description.strip():
        issues.append(f"{relative_path}: frontmatter field 'description' must not be empty")

    return issues


def check_knowledge(root: Path) -> list[str]:
    issues: list[str] = []
    for path in iter_knowledge_files(root):
        issues.extend(check_file(root, path))
    return issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Search and validate the multidisciplinary Markdown knowledge base."
    )
    parser.add_argument("--root", help="Repository root. Defaults to this script's parent project.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    head_parser = subparsers.add_parser("head", help="Print metadata for one Markdown file")
    head_parser.add_argument("path", help="Path to a Markdown file, usually under knowledge/")

    subparsers.add_parser("list", help="List metadata for all knowledge files")

    search_parser = subparsers.add_parser("search", help="Search filename, disciplines, and description")
    search_parser.add_argument("query")
    search_parser.add_argument("--limit", type=int, default=5)

    check_parser = subparsers.add_parser("check", help="Validate knowledge frontmatter")
    check_parser.add_argument("--json", action="store_true", help="Output issues as JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = repo_root(args.root)

    try:
        if args.command == "head":
            path = normalize_knowledge_path(root, args.path)
            print(json.dumps(build_entry(root, path), ensure_ascii=False, indent=2))
            return 0

        if args.command == "list":
            print(json.dumps(list_entries(root), ensure_ascii=False, indent=2))
            return 0

        if args.command == "search":
            print(json.dumps(search_entries(root, args.query, args.limit), ensure_ascii=False, indent=2))
            return 0

        if args.command == "check":
            issues = check_knowledge(root)
            if args.json:
                print(json.dumps({"issues": issues}, ensure_ascii=False, indent=2))
            elif issues:
                print("\n".join(issues), file=sys.stderr)
            else:
                print("Knowledge checks passed")
            return 1 if issues else 0

    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
