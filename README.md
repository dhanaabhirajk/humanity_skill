# humanity_skill

Simple **Humanity's First Exam (HFE)** visual task creator for Antigravity, aligned with the 4 HFE Evaluation Criteria (**Relatability**, **Fundamental logic**, **Reproducibility**, **Uniqueness**).

## Simple Flow

1. Ask Antigravity to create a task (e.g., *"Create a simple task related to balls"*).
2. It checks eligibility (no tools/bookkeeping, no niche wordplay/trivia, no riddles/gotchas, no warped/illegible images, no refusal/off-limits topics, no viral copies), keeps prompts `< 500` chars, and builds a clean single-image visual task under `tasks/<task_name>/` (`image.svg` -> `image.png` + `task.json` + `README.md` with Image, Prompt, Category, Correct answer, and Explain your reasoning / twist) using [SKILL.md](.agents/skills/humanity-first-exam/SKILL.md) and [AGENTS.md](AGENTS.md).
3. It immediately launches [blind-solver](.agents/agents/blind-solver.md) subagents with **no skills or extra files** (only `image.png` + the question) using Gemini 4 Hydrogen (High) (`Model: "inherit"`)—including re-runs, a reworded prompt, and a surface-detail variant—then grades them with `grade_task.py`.

## CLI Commands

Generate a task (with optional `--repro-variant` and `--target-color` for reproducibility checks):

```bash
python3 .agents/skills/humanity-first-exam/scripts/generate_task.py \
  --archetype jar_buttons \
  --mode mixed \
  --repro-variant
```

Rasterize & lint a custom SVG:

```bash
python3 .agents/skills/humanity-first-exam/scripts/svg_to_png.py \
  tasks/my_task/image.svg \
  tasks/my_task/image.png \
  --lint
```

Validate (strict + uniqueness check) & grade (exact value, rubric, or reproducibility trials):

```bash
python3 .agents/skills/humanity-first-exam/scripts/validate_task.py tasks/my_task --strict --check-uniqueness
python3 .agents/skills/humanity-first-exam/scripts/grade_task.py tasks/my_task --prediction "Jar 2"
python3 .agents/skills/humanity-first-exam/scripts/grade_task.py tasks/my_task --repro-file trials.json
```

Run tests:

```bash
python3 -m unittest discover -s tests -v
```
