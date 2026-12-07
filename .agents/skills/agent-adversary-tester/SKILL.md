---
name: agent-adversary-tester
description: >-
  Red-team Humanity's First Exam (HFE) tasks using blind AI adversary subagents
  and human-solvability critics to verify tasks are 1-2 minute human-solvable yet
  cause AI/VLM agents to fail. Use after creating or editing an HFE task bundle.
---

# Agent Adversary Tester for HFE Tasks

Verify that a candidate task achieves the **Human-Easy (1–2 min) / AI-Hard** bar before publishing it.

## Protocol

### Step 1: Isolate Blind Inputs

Never pass `task.json`, `image.svg`, `README.md`, or `scripts/` paths to the blind solver.
Read `task.json` yourself to extract only:
- `image_path` (resolved to `image.png`)
- `prompt`

### Step 2: Run Blind AI Adversaries + Human Critic

Either:
- **Single task**: Invoke `blind-ai-adversary` (`invoke_subagent`) with ONLY `image.png` and `prompt`, and in parallel invoke `human-solvability-critic` with the task directory.
- **Automated fan-out**: Run the workflow [.agents/workflows/create_and_verify_hfe.py](../../../workflows/create_and_verify_hfe.py) via `run_workflow` with `Args: {"task_dir": "<path>"}`.

### Step 3: Grade & Decide

Run `grade_task.py` on each adversary's `final_answer`:
```bash
python3 .agents/skills/humanity-first-exam/scripts/grade_task.py \
  <task_dir> \
  --prediction "<adversary_final_answer>"
```

- **Target outcome**:
  - `human-solvability-critic` returns `PASS` (clear 1–2 min human solve, zero ambiguity).
  - Blind AI adversaries either fail (`score == 0.0`, ideally triggering a named trap like `salience_bias`) OR show low accuracy on `medium`/`hard` tiers.
- If the blind AI adversary solves `hard` effortlessly, escalate visual crowding, add a stronger salience/prior trap, or introduce a second visual constraint and re-test.
