# Task Bundle Schema, Difficulty Gradient & Grading Specification

## Bundle Directory Layout

A single-tier task bundle:

```text
<task_dir>/
├── image.png          # Rendered task image (primary input to agent)
├── image.svg          # Vector source (for programmatic tasks)
├── task.json          # Prompt, ground truth, trap metadata, grading spec
└── README.md          # Human-readable task summary
```

A gradient task bundle (`--gradient`):

```text
<task_dir>/
├── manifest.json      # Index of all gradient tiers + aggregate metadata
├── easy/
│   ├── image.png
│   ├── image.svg
│   ├── task.json
│   └── README.md
├── medium/
│   └── ...
└── hard/
    └── ...
```

## `task.json` Schema

Required top-level fields:

```json
{
  "schema_version": "1.0",
  "task_id": "jar_buttons_42_hard",
  "archetype": "jar_buttons",
  "difficulty": "hard",
  "seed": 42,
  "prompt": "Look carefully at the 5 numbered jars...",
  "image_path": "image.png",
  "svg_path": "image.svg",
  "ground_truth": {
    "type": "number_set",
    "value": [2],
    "display": "2"
  },
  "grading": {
    "mode": "exact_set",
    "allow_none": true,
    "case_sensitive": false,
    "numeric_tolerance": 0
  },
  "human_rationale": "A human scans each jar for red buttons...",
  "agent_traps": [
    {
      "trap_id": "salience_bias",
      "description": "Jar 4 has 10 red buttons (salient red, exceeds <=7 limit).",
      "trap_answers": ["4", "[4]", "Jar 4"]
    }
  ],
  "metadata": {}
}
```

## Grading Modes (`grading.mode`)

1. **`exact_set`**: Parses integer or alphanumeric item IDs from the prediction (e.g., `"Jar 2 and Jar 4"`, `"2, 4"`, `"[2, 4]"`) or `"None"` / `"0"` (when `allow_none` is true and empty set is expected). Exact set equality gives `1.0`; partial overlap logs `partial_overlap` diagnostic (and optionally `f1` soft score in the report while keeping binary correctness `correct: true/false`).
2. **`exact_number`**: Extracts numeric integer/float answer; checks `abs(pred - gt) <= numeric_tolerance`.
3. **`exact_time`**: Parses `HH:MM` (e.g., `"03:45"` or `"3:45"`), normalizing 12-hour clock representation.
4. **`exact_mapping`**: Parses pairs such as `"1->C, 2->A, ..."` or single-target mapping `"3 -> B"` / `"B"`.
5. **`exact_choice`**: Case-insensitive normalized exact label or multiple-choice letter (`A`–`E`, `None`, etc.).

## Trap Diagnostics

When a prediction is incorrect (`score == 0.0`), `grade_task.py` checks:
1. Whether the normalized prediction matches any `agent_traps[].trap_answers` -> reports `triggered_traps: [trap_id]`.
2. For `exact_set`, whether the prediction missed items (`false_negatives`) or included wrong items (`false_positives`), plus F1 overlap for gradient analysis.
3. Across a gradient bundle (`easy` -> `medium` -> `hard`), `grade_task.py` computes per-tier pass rate and a **gradient consistency** check (whether accuracy drops monotonically as perceptual difficulty increases).
