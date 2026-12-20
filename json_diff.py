#!/usr/bin/env python3
"""Compare two JSON documents and list added, removed, and changed paths."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


class InputError(Exception):
    pass


def load_json(path: str) -> object:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(str(exc)) from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise InputError(f"{path}: {exc.msg} at line {exc.lineno} column {exc.colno}") from exc


def escape_key(key: str) -> str:
    return key.replace("~", "~0").replace("/", "~1")


def join_path(base: str, part: str) -> str:
    return f"{base}/{part}"


def diff_values(left: object, right: object, path: str, changes: list[dict]) -> None:
    if type(left) is not type(right) and not (
        isinstance(left, (int, float))
        and isinstance(right, (int, float))
        and not isinstance(left, bool)
        and not isinstance(right, bool)
    ):
        changes.append({"op": "changed", "path": path or "/", "before": left, "after": right})
        return

    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(set(left) | set(right), key=str):
            child = join_path(path, escape_key(str(key)))
            if key not in left:
                changes.append({"op": "added", "path": child, "after": right[key]})
            elif key not in right:
                changes.append({"op": "removed", "path": child, "before": left[key]})
            else:
                diff_values(left[key], right[key], child, changes)
        return

    if isinstance(left, list) and isinstance(right, list):
        shared = min(len(left), len(right))
        for i in range(shared):
            diff_values(left[i], right[i], join_path(path, str(i)), changes)
        for i in range(shared, len(left)):
            changes.append({"op": "removed", "path": join_path(path, str(i)), "before": left[i]})
        for i in range(shared, len(right)):
            changes.append({"op": "added", "path": join_path(path, str(i)), "after": right[i]})
        return

    if left != right:
        changes.append({"op": "changed", "path": path or "/", "before": left, "after": right})


def compare(left: object, right: object) -> list[dict]:
    changes: list[dict] = []
    diff_values(left, right, "", changes)
    return changes


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="json-diff",
        description="Compare two JSON documents and list added, removed, and changed paths.",
    )
    parser.add_argument("before", help="JSON file treated as the earlier document")
    parser.add_argument("after", help="JSON file treated as the later document")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        left = load_json(args.before)
        right = load_json(args.after)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    changes = compare(left, right)
    print("op\tpath\tbefore\tafter")
    for change in changes:
        before = "" if "before" not in change else json.dumps(change["before"], ensure_ascii=False, sort_keys=True)
        after = "" if "after" not in change else json.dumps(change["after"], ensure_ascii=False, sort_keys=True)
        print(f"{change['op']}\t{change['path']}\t{before}\t{after}")

    counts = {"added": 0, "removed": 0, "changed": 0}
    for change in changes:
        counts[change["op"]] += 1
    summary = {
        "added": counts["added"],
        "removed": counts["removed"],
        "changed": counts["changed"],
        "differences": len(changes),
        "status": "different" if changes else "identical",
    }
    print(json.dumps(summary, sort_keys=True), file=sys.stderr)
    return 1 if changes else 0


if __name__ == "__main__":
    sys.exit(main())
