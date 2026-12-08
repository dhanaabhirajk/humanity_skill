# Task Bundle Schema, Evaluation Criteria & Grading Specification

## HFE Evaluation Criteria & Rejection Rules

Every task bundle must satisfy all four evaluation criteria:
1. **Relatability**: Solvable by a child or non-technical adult with pen and paper only (no calculator, search, or code) in 1–2 minutes; >= 3/4 random adults get it right without tools.
2. **Fundamental logic**: Tests one basic reasoning or perception skill with one clearly correct answer checkable at a glance—not a riddle or gotcha that fools people too.
3. **Reproducibility**: The model failure repeats on re-runs, prompt rewordings, and surface-detail variants (changed names, objects, numbers, image).
4. **Uniqueness**: Not a copy of a viral post (e.g., `"How many R's are in strawberry?"`), existing benchmark, or near-duplicate of existing `tasks/`.

**Prompt & Images**: Keep `prompt` (and `evaluation.reworded_prompts`) strictly **under 500 characters** (`< 500` chars). At most **one** image per task (`image.png`), legible at normal size, with the answer determinable from the image alone. Avoid AI-generated images with misspellings, warped details, or unclear objects.

## Bundle Directory Layout

A single-tier task bundle:

```text
<task_dir>/
├── image.png          # Single rendered task image (legible at normal size)
├── image.svg          # Vector source (recommended over AI-generated images)
├── task.json          # Prompt, ground truth / rubric, evaluation metadata, traps
└── README.md          # Single summary: Image, Prompt, Category, Correct answer, Explain your reasoning / twist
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
  "prompt": "Look carefully at the 5 numbered jars... Answer with only the qualifying jar number(s) separated by commas, or 'None' if no jar qualifies.",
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
  "evaluation": {
    "relatability": "A non-technical adult counts red buttons per jar in under 1 minute with no tools.",
    "fundamental_logic": "Tests color-filtered counting of small discrete items; checkable at a glance.",
    "uniqueness": "Parametric instance; checked against existing tasks/.",
    "reworded_prompts": [
      "Which of the 5 numbered jars hold between 1 and 7 red buttons? Reply with the jar number(s) separated by commas, or 'None'."
    ],
    "surface_variant_hint": "Vary --seed or --target-color (e.g. blue) and verify models still fail."
  },
  "metadata": {}
}
```

## Answer Field & Grading Modes (`grading.mode`)

**Exact value rule**: When there is one short answer (a number, a name, a list of colors), put the output format directly in `prompt` (e.g., `"separated by semicolons"` or `"answer with the number only"`).

1. **`exact_set`**: Parses integer or alphanumeric item IDs from the prediction (e.g., `"Jar 2 and Jar 4"`, `"2, 4"`, `"2; 4"`, `"[2, 4]"`) or `"None"` / `"0"` (when `allow_none` is true and empty set is expected). Exact set equality gives `1.0`; partial overlap logs `partial_overlap` / F1 diagnostic.
2. **`exact_number`**: Extracts numeric integer/float answer; checks `abs(pred - gt) <= numeric_tolerance`.
3. **`exact_time`**: Parses `HH:MM` (e.g., `"03:45"` or `"3:45"`), normalizing 12-hour clock representation.
4. **`exact_mapping`**: Parses pairs such as `"1->C, 2->A, ..."` or single-target mapping `"3 -> B"` / `"B"`.
5. **`exact_choice`**: Case-insensitive normalized exact label or multiple-choice letter (`A`–`E`, `None`, etc.).
6. **`exact_text`**: Exact short text answer (a name, a word, or a delimited list such as `"red; blue; green"`). Supports:
   - `separator` (optional, e.g., `";"` or `","`): splits items and trims whitespace.
   - `order_sensitive` (optional bool, default `true`): set `false` for unordered lists of colors/names.
   - `accepted_values` (optional list of alternate exact strings).
7. **`rubric`**: Use when several phrasings are correct. Specify what **must** be in the answer and what **counts as wrong**:

```json
"ground_truth": {
  "type": "rubric",
  "value": "No box contains six keys.",
  "display": "Must say that no box contains six keys. Answering 'Box 4' is incorrect."
},
"grading": {
  "mode": "rubric",
  "case_sensitive": false,
  "rubric": {
    "summary": "Must say that no box contains six keys. Answering 'Box 4' is incorrect.",
    "must_include_all": [
      ["no box", "none of the boxes", "zero boxes"],
      ["six keys", "6 keys"]
    ],
    "must_include_any": [],
    "must_not_include": ["box 4"]
  }
}
```
- `must_include_all`: list of required phrases or synonym groups (`list[str]`); every entry must match the response.
- `must_include_any`: optional list of phrases where at least one must match.
- `must_not_include`: list of wrong answers/phrases checked against the extracted final answer (`_extract_focus_text`), so answering `"Box 4"` is marked wrong while multi-step reasoning concluding `"Therefore, no box contains six keys"` still passes.

## Trap & Reproducibility Diagnostics

When a prediction is incorrect (`score == 0.0`), `grade_task.py` checks:
1. Whether the normalized prediction matches any `agent_traps[].trap_answers` -> reports `triggered_traps: [trap_id]`.
2. For `exact_set`, whether the prediction missed items (`false_negatives`) or included wrong items (`false_positives`), plus F1 overlap.
3. For `--repro-file <trials.json>`, summarizes per-model pass/fail rates across repeated runs, prompt rewordings, and surface-detail variants to verify Criterion 3 (Reproducibility).
