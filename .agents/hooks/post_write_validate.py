#!/usr/bin/env python3
"""PostToolUse hook logging validation status whenever task.json/manifest.json changes."""

import datetime
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / ".agents" / "skills" / "humanity-first-exam" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from validate_task import validate_bundle  # noqa: E402


def main() -> int:
    raw = sys.stdin.read().strip()
    data = json.loads(raw) if raw else {}
    args = data.get("toolCall", {}).get("args", {})
    target_str = str(args.get("Path") or args.get("path") or "")

    if target_str:
        target = Path(target_str)
        if target.name in ("task.json", "manifest.json") and any(
            part in ("tasks", "examples") for part in target.parts
        ):
            bundle_dir = target.parent
            ok, errors = validate_bundle(bundle_dir)
            log_path = Path(__file__).resolve().parent / "validation.log"
            ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
            status = "VALID" if ok else f"INVALID ({'; '.join(errors)})"
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"[{ts}] {bundle_dir}: {status}\n")

    print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
