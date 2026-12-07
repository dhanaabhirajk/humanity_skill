# humanity_skill

Simple **Humanity's First Exam (HFE)** visual task creator for Antigravity.

## Simple Flow

1. Ask Antigravity to create a task (e.g., *"Create a simple task related to balls"*).
2. It creates a clean visual task under `tasks/<task_name>/` (`image.svg` -> `image.png` + `task.json`) using [SKILL.md](.agents/skills/humanity-first-exam/SKILL.md) and [AGENTS.md](AGENTS.md).
3. It immediately launches [blind-solver](.agents/agents/blind-solver.md) subagents with **no skills or extra files** (only `image.png` + the question) across **low** (`flash_lite`) and **medium** (`flash`) model tiers, then grades them with `grade_task.py`.

## CLI Commands

Generate a task (defaults to `tasks/<archetype>_<seed>`):

```bash
python3 .agents/skills/humanity-first-exam/scripts/generate_task.py \
  --archetype jar_buttons \
  --mode mixed
```

Rasterize & lint a custom SVG:

```bash
python3 .agents/skills/humanity-first-exam/scripts/svg_to_png.py \
  tasks/my_task/image.svg \
  tasks/my_task/image.png \
  --lint
```

Validate & grade:

```bash
python3 .agents/skills/humanity-first-exam/scripts/validate_task.py tasks/my_task
python3 .agents/skills/humanity-first-exam/scripts/grade_task.py tasks/my_task --prediction "Jar 2"
```

Run tests:

```bash
python3 -m unittest discover -s tests -v
```
