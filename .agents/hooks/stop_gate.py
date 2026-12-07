#!/usr/bin/env python3
"""Stop hook verifying generated task bundles under tasks/ pass validation."""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / ".agents" / "skills" / "humanity-first-exam" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from validate_task import validate_bundle  # noqa: E402


def _find_task_roots(tasks_dir: Path) -> list[Path]:
    roots: list[Path] = []
    if not tasks_dir.is_dir():
        return roots
    for item in sorted(tasks_dir.iterdir()):
        if not item.is_dir():
            continue
        if (item / "manifest.json").is_file() or (item / "task.json").is_file():
            roots.append(item)
    return roots


def main() -> int:
    raw = sys.stdin.read().strip()
    data = json.loads(raw) if raw else {}

    if data.get("continuationActive"):
        print("{}")
        return 0

    cwd = Path(data.get("cwd") or REPO_ROOT)
    failures: list[str] = []
    for bundle in _find_task_roots(cwd / "tasks"):
        ok, errors = validate_bundle(bundle)
        if not ok:
            failures.append(f"{bundle.name}: {'; '.join(errors)}")

    if failures:
        print(
            json.dumps(
                {
                    "decision": "continue",
                    "reason": "HFE task bundle validation failed:\n- " + "\n- ".join(failures),
                }
            )
        )
        return 0

    print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
