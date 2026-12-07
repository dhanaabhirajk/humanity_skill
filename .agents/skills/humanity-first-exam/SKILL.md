---
name: humanity-first-exam
description: >-
  Create, render, validate, and grade Humanity's First Exam (HFE) multimodal tasks—
  visual prompts that are effortless for humans but systematically cause AI/VLM agents
  to fail. Use when the user asks to design or generate human-easy/agent-hard visual
  benchmarks, counting traps, perceptual tasks, difficulty gradients, or automated
  correctness graders.
---

# Humanity's First Exam (HFE) Task Creator

Design multimodal benchmark tasks where **humans succeed effortlessly** through grounded visual perception, while **AI/VLM agents fail** due to salience bias, counting limits, visual crowding, prior hallucination, or negation traps.

## Core Principles

1. **Human-Easy, Agent-Hard**: Never rely on obscure trivia or blurry/unreadable images. A healthy human with normal vision must reach the answer immediately with zero ambiguity.
2. **Zero Logical Loopholes**: Eliminate edge-case ambiguity (for example, if asking *"Which jars contain 7 or fewer red buttons?"*, explicitly state *"at least 1 and at most 7 red buttons"* or ensure non-target jars contain 8+ red buttons so a jar with 0 red buttons cannot cause a debate).
3. **Deterministic Ground Truth**: Prefer programmatic rendering for counting, spatial, geometry, and clock tasks so ground truth and failure-mode diagnostics are mathematically guaranteed. Use `image-generator` only for photorealistic/natural-scene tasks, followed by human-verifiable inspection.
4. **Difficulty Gradient + Trap Diagnostics**: Every task should support a difficulty gradient (`easy`, `medium`, `hard`) and automated grading that identifies *why* an agent failed (e.g., `salience_bias`, `counting_error`, `prior_hallucination`, `abstention_failure`).

## Workflow

### Step 1: Choose Task Archetype & Rendering Mode

Consult [references/task-taxonomy.md](./references/task-taxonomy.md) to select an archetype and failure trap:

- **Programmatic (`scripts/generate_task.py`)** — Use for exact counts, colored objects in containers (`jar_buttons`), dense grids (`grid_counting`), modified clocks (`clock_reading`), path tracing (`path_connection`), and overlapping shapes (`polygon_overlap`).
- **Hybrid Photorealistic (`image-generator` subagent)** — Use only when a natural/photorealistic scene is required (impossible reflections, subtle physical anomalies, counting real-world occluded objects). Even then, define an explicit prompt, exact ground truth, and grading rubric in `task.json`.

### Step 2: Generate a Task Bundle (with Difficulty Gradient)

Run [scripts/generate_task.py](./scripts/generate_task.py) to create a complete task directory (`image.png`, `image.svg`, `task.json`, `README.md`), or pass `--gradient` to emit `easy/`, `medium/`, and `hard/` variants:

```bash
python3 .agents/skills/humanity-first-exam/scripts/generate_task.py \
  --archetype jar_buttons \
  --output-dir tasks/jar_red_buttons \
  --gradient \
  --seed 42
```

Available programmatic archetypes:
- `jar_buttons`: Numbered jars/bars containing small colored buttons (e.g., total=10 trap, salience-only red trap, crowding/overlap gradient).
- `grid_counting`: Visual crowding & color/shape conjunction search.
- `clock_reading`: Non-standard / rotated / swapped-hand analog clocks defeating memorized priors.
- `path_connection`: Crossing wires/pipes from numbered inputs to lettered outputs.
- `polygon_overlap`: Overlapping/nested geometric shapes count & containment.

For custom or hybrid tasks using `image-generator`, follow the schema in [references/grading-and-schema.md](./references/grading-and-schema.md) to author `task.json` alongside the generated image.

### Step 3: Validate the Task Bundle

Verify schema completeness, image presence, anti-ambiguity rules, and ground-truth invariants using [scripts/validate_task.py](./scripts/validate_task.py):

```bash
python3 .agents/skills/humanity-first-exam/scripts/validate_task.py tasks/jar_red_buttons
```

Fix any reported schema or ambiguity warnings before publishing the task.

### Step 4: Grade Agent Predictions & Diagnose Traps

Grade one or more candidate agent responses against `task.json` using [scripts/grade_task.py](./scripts/grade_task.py):

```bash
python3 .agents/skills/humanity-first-exam/scripts/grade_task.py \
  tasks/jar_red_buttons \
  --prediction "Jar 3"
```

Or pass `--predictions-file predictions.json` to evaluate across all difficulty gradient levels (`easy`, `medium`, `hard`) and output per-tier accuracy plus triggered failure-mode traps.

## Verification Checklist

Before finishing any HFE task creation request:
- [ ] Image renders cleanly (`.png` / `.svg`) and is visually unambiguous to a human.
- [ ] Prompt contains no counting loopholes (e.g., 0-count edge cases explicitly handled).
- [ ] `task.json` includes `ground_truth`, `grading`, `difficulty`, `human_rationale`, and `agent_traps`.
- [ ] `validate_task.py` exits with code `0`.
- [ ] `grade_task.py` passes sanity checks on both the ground-truth answer (score `1.0`) and trap answers (score `0.0` with expected trap tag).
