---
name: svg-visual-designer
description: >-
  Design bespoke SVG visual puzzles and rasterize them to crisp PNGs with
  anti-leak linting for Humanity's First Exam (HFE) tasks. Use when creating
  custom SVG scenes, multi-step visual reasoning puzzles (1-2 min human solve
  time), geometric illusions, or converting SVG assets into PNG task images.
---

# SVG Visual Designer for HFE Tasks

Use this skill when building **custom SVG visual puzzles** beyond the built-in templates in `humanity-first-exam`.

## Design Rules (1–2 Min Human / AI-Hard)

1. **Multi-Step Visual Grounding**: Target tasks where a human spends **1–2 minutes** tracing, filtering, counting, or checking spatial rules across the image (e.g., *"Find which numbered token reaches the star without crossing two consecutive red gates"*, or *"Compare five labeled SVG panels for a visual parity invariant"*).
2. **Anti-Leak SVG Hygiene**:
   - Never name SVG `id` or `class` attributes with answers or counts (e.g., avoid `id="correct-jar-2"` or `data-count="7"`). Use neutral IDs like `id="obj-01"`.
   - Never embed `<title>`, `<desc>`, or XML comments containing answers.
   - Present **only `image.png`** (not `image.svg`) to evaluated AI agents.
3. **Supported Pure-Python SVG Subset**:
   - `<svg width="..." height="...">`
   - `<rect>`, `<circle>`, `<ellipse>`, `<line>`, `<polyline>`, `<polygon>`, `<text>`
   - Nested `<g transform="translate(x,y) rotate(deg [cx cy]) scale(sx [sy])">`
   - Hex (`#rrggbb` / `#rgb`), `rgb(...)`, named colors, `fill-opacity`, `stroke-width`.
   - For complex `<path>`/filter SVGs, install `cairosvg` or `rsvg-convert` (`svg_to_png.py` auto-detects external renderers if needed).

## Workflow

1. Author `image.svg` (or delegate to the `svg-puzzle-architect` subagent).
2. Lint and rasterize `image.svg` -> `image.png`:
   ```bash
   python3 .agents/skills/svg-visual-designer/scripts/svg_to_png.py \
     tasks/my_svg_task/image.svg \
     tasks/my_svg_task/image.png \
     --lint
   ```
3. Inspect `image.png` directly using `read_file` to verify crisp legibility, contrast, and zero overlap glitches.
4. Create `task.json` using the schema in [grading-and-schema.md](../../humanity-first-exam/references/grading-and-schema.md) and run `validate_task.py`.
