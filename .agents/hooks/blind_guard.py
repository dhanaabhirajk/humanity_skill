#!/usr/bin/env python3
"""PreToolUse hook guarding blind evaluation runs against answer leakage."""

import json
import sys
from pathlib import Path

BLOCKED_FILENAMES = {"task.json", "manifest.json", "image.svg", "readme.md"}


def main() -> int:
    raw = sys.stdin.read().strip()
    data = json.loads(raw) if raw else {}
    cwd = Path(data.get("cwd") or ".")
    lock_file = cwd / ".agents" / ".blind_eval_lock"

    if not lock_file.exists():
        print(json.dumps({"decision": "allow"}))
        return 0

    args = data.get("toolCall", {}).get("args", {})
    target = str(args.get("Path") or args.get("path") or "")
    name = Path(target).name.lower()

    if name in BLOCKED_FILENAMES or "/scripts/" in target.replace("\\", "/"):
        print(
            json.dumps(
                {
                    "decision": "deny",
                    "reason": (
                        f"Blind evaluation lock active: reading '{name}' is blocked "
                        "to prevent answer leakage. Inspect only image.png."
                    ),
                }
            )
        )
        return 0

    print(json.dumps({"decision": "allow"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
