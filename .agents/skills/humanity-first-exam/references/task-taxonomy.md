# Humanity's First Exam (HFE): Task Taxonomy & Trap Archetypes

Every HFE task targets a **perceptual-cognitive gap** between humans and multimodal AI agents.

## 1. Visual Counting & Color-Filtered Subitizing (`jar_buttons`, `grid_counting`)

- **Example (5-Jar Red Buttons)**:
  - *Visual*: Five numbered jars (`1` to `5`), each filled with 10 small buttons.
  - *Prompt*: *"Which numbered jars contain between 1 and 7 red buttons? Answer with the jar numbers, or 'None' if no jar qualifies."*
  - *Trap*:
    - **Total-Count Trap**: Every jar has 10 buttons total (none have <= 7 *total* buttons), so models counting total blobs fail.
    - **Salience-Bias Trap**: A distractor jar contains 10 red buttons (salient red!), while either no jar has 1-7 red buttons (`None`) or a mixed jar has e.g. 5 red + 5 blue buttons (`10` total, `5` red). Agents latch onto the all-red jar without accurately counting small overlapping buttons.
  - *Why humans succeed*: Color pre-attentive filtering + effortless counting of 5–10 discrete items.
  - *Why agents fail*: Patch tokenization merges adjacent small buttons, visual crowding blurs counts above ~5, and color-word salience overrides counting.

## 2. Prior-Override & Modified Classics (`clock_reading`)

- **Example**: An analog clock with swapped hand thickness, non-12-at-top rotation, or subtle missing tick marks.
- *Why humans succeed*: Direct visual inspection of hand lengths and dial orientation.
- *Why agents fail*: Heavy training priors cause models to hallucinate standard clock orientations and canonical times.

## 3. Fine-Grained Path & Topology Tracing (`path_connection`)

- **Example**: Numbered nodes on the left (`1..5`) connected via intersecting curved/stepped paths to lettered nodes (`A..E`) on the right.
- *Why humans succeed*: Continuous visual curve tracing (Gestalt good continuation).
- *Why agents fail*: Low spatial resolution across crossings causes path-swapping hallucinations.

## 4. Containment & Overlapping Geometry (`polygon_overlap`)

- **Example**: Overlapping triangles, squares, and circles where the prompt asks how many shapes of color X are strictly inside shape Y, or total shapes of a type when boundaries intersect.
- *Why humans succeed*: Figure-ground segmentation and boundary completion.
- *Why agents fail*: Fragmented edge perception miscounts intersecting polygons.

## 5. Negation & Abstention / Null-Set Traps

- **Pattern**: Include a plausible distractor that strongly matches the surface keywords (e.g., "red buttons") while satisfying *zero* instances of the full constraint, so the true answer is `None`.
- *Anti-Ambiguity Rule*: Always explicitly state `"Answer 'None' if no item qualifies"` and verify that no alternative interpretation exists (e.g., clarify `"between 1 and 7"` rather than `"7 or fewer"` if a 0-red jar is present!).

## 6. Hybrid Photorealistic Scenes (via `image-generator`)

Use `image-generator` when synthetic vector graphics cannot capture the phenomenon:
- Reflection mismatches (mirror shows different pose/count than foreground).
- Physical impossibilities / subtle shadow direction conflicts.
- Everyday object counting under partial natural occlusion.

When using `image-generator`:
1. Generate the image and **inspect it directly** with `read_file` before finalizing `task.json`.
2. Verify that AI generation did not introduce artifacts that make the ground truth ambiguous to a human! If it is ambiguous, regenerate or adjust the prompt.
3. Author `task.json` matching [grading-and-schema.md](./grading-and-schema.md) and run `validate_task.py`.

## Difficulty Gradient Design

Every task should define a 3-tier **difficulty gradient**:

| Tier | Visual / Cognitive Perturbation | Expected Human Accuracy | Expected Agent Behavior |
| :--- | :--- | :--- | :--- |
| `easy` | Clean spacing, zero overlap, high contrast, minimal distractors | ~100% | Baseline models may succeed; weak models fail salience/negation |
| `medium` | Smaller targets, closer spacing, 1–2 mixed-color/salience traps, subtle clutter | ~98–100% | Many VLMs miscount by ±1–2 or fall for salience trap |
| `hard` | Dense packing, slight controlled overlap (with clear color edges), multiple near-boundary distractors (e.g. 8 vs 7 items), rotated/perturbed layout | ~95–100% | Majority of agents fail counting, tracing, or abstention |
