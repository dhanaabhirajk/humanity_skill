# humanity_skill

Antigravity toolkit, plugin, lifecycle hooks, custom subagents, and workflow suite for creating **Humanity's First Exam (HFE)** multimodal tasks—visual SVG/PNG puzzles that humans solve in **1–2 minutes** while AI/VLM agents fail.

## Antigravity Architecture

- **Workspace Rules**: [AGENTS.md](AGENTS.md) enforces 1–2 minute human solvability, leak-free images, zero logical loopholes, and mandatory verification.
- **Skills** (`.agents/skills/`):
  - [humanity-first-exam](.agents/skills/humanity-first-exam/SKILL.md) — Programmatic task generators (`jar_buttons`, `grid_counting`, `clock_reading`, `path_connection`, `polygon_overlap`), difficulty gradients, validator, and trap-aware grader.
  - [svg-visual-designer](.agents/skills/svg-visual-designer/SKILL.md) — Custom SVG puzzle design + zero-dependency [svg_to_png.py](.agents/skills/svg-visual-designer/scripts/svg_to_png.py) rasterizer & anti-leak linter.
  - [agent-adversary-tester](.agents/skills/agent-adversary-tester/SKILL.md) — Red-team blind AI testing & human-solvability auditing protocol.
- **Custom Subagents** (`.agents/agents/`):
  - [svg-puzzle-architect.md](.agents/agents/svg-puzzle-architect.md)
  - [blind-ai-adversary.md](.agents/agents/blind-ai-adversary.md) (read-only `read_file` access to `image.png` only)
  - [human-solvability-critic.md](.agents/agents/human-solvability-critic.md)
- **Lifecycle Hooks** ([.agents/hooks.json](.agents/hooks.json)): `SessionStart`, `PreToolUse` blind-eval anti-leak guard, `PostToolUse` auto-validation logger, and `Stop` quality gate on `tasks/`.
- **Workflow** ([.agents/workflows/create_and_verify_hfe.py](.agents/workflows/create_and_verify_hfe.py)): `run_workflow` script fanning out parallel blind adversaries + human critic.
- **Plugin & MCP Server** ([.agents/plugins/humanity-exam-suite/](.agents/plugins/humanity-exam-suite/plugin.json)): Bundles [mcp_config.json](.agents/plugins/humanity-exam-suite/mcp_config.json) + zero-dependency stdio [mcp_server.py](.agents/plugins/humanity-exam-suite/mcp_server.py).

## Quick Start

Generate a 3-tier (`easy`, `medium`, `hard`) visual task gradient:

```bash
python3 .agents/skills/humanity-first-exam/scripts/generate_task.py \
  --archetype jar_buttons \
  --mode mixed \
  --gradient \
  --seed 42 \
  --output-dir tasks/jar_red_buttons
```

Rasterize and lint a custom SVG puzzle:

```bash
python3 .agents/skills/svg-visual-designer/scripts/svg_to_png.py \
  .agents/skills/svg-visual-designer/examples/bridge_parity_puzzle/image.svg \
  .agents/skills/svg-visual-designer/examples/bridge_parity_puzzle/image.png \
  --lint
```

Validate and grade:

```bash
python3 .agents/skills/humanity-first-exam/scripts/validate_task.py tasks/jar_red_buttons
python3 .agents/skills/humanity-first-exam/scripts/grade_task.py tasks/jar_red_buttons/hard --prediction "Jar 2"
```

Run the test suite:

```bash
python3 -m unittest discover -s tests -v
```
