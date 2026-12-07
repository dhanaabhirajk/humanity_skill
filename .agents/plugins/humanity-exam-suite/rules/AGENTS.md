---
trigger: always_on
---

# Humanity Exam Suite Plugin Rules

When the `hfe-toolkit` MCP server is active, you may call its structured tools (`generate_hfe_task`, `render_svg_to_png`, `validate_hfe_task`, `grade_hfe_prediction`, `list_hfe_archetypes`) instead of invoking the CLI scripts manually. Always inspect rendered `image.png` files visually with `read_file` before finalizing a task.
