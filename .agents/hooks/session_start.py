#!/usr/bin/env python3
"""SessionStart hook injecting HFE workspace context."""

import json
import sys


def main() -> int:
    _ = sys.stdin.read()
    payload = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": (
                        "Humanity's First Exam (HFE) workspace active. Skills available: "
                        "humanity-first-exam, svg-visual-designer, agent-adversary-tester. "
                        "Custom subagents: svg-puzzle-architect, blind-ai-adversary, "
                        "human-solvability-critic. Ensure every generated task under tasks/ "
                        "is visually inspected and passes validate_task.py."
                    )
                }
            }
        ]
    }
    print(json.dumps(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
