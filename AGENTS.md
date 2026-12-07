# Humanity's First Exam (HFE) Workspace Rules

This workspace builds **Humanity's First Exam (HFE)** multimodal tasks: visual questions that a human can solve reliably in **1–2 minutes** through grounded perception and step-by-step visual reasoning, while AI agents (VLMs and coding agents) systematically fail.

## Core Standards

1. **1–2 Minute Human Budget, AI-Hard Gap**
   - Avoid 2-second trivial prompts AND tedious 15-minute chores.
   - Target perceptual-cognitive traps: color-filtered counting under crowding, salience bias, null-set abstention traps, rotated/modified classics, crossing-path tracing, multi-constraint visual mazes, and SVG geometry illusions.
2. **Image-Grounded & Leak-Free**
   - Answers must require inspecting the rendered `image.png`.
   - Never leak answers, item counts, or hints in SVG element IDs, comments, `<title>`, `<desc>`, filenames, or prompt wording.
3. **Zero Logical Loopholes**
   - Eliminate edge-case ambiguity (e.g., bound `"between 1 and 7"` rather than `"7 or fewer"` when 0-count items exist; explicitly state `"or 'None' if no item qualifies"`).
4. **Mandatory Verification Before Completion**
   - Visually inspect every generated `image.png` using `read_file`.
   - Validate every task bundle with `validate_task.py`.
   - Test new tasks with the `blind-ai-adversary` (given only `image.png` + `prompt`) and `human-solvability-critic` subagents before finalizing.
