# Humanity's First Exam (HFE): Task Taxonomy & Rejection Criteria

Every HFE task targets a **perceptual-cognitive gap** between humans and multimodal AI agents while remaining simple, relatable, and unambiguous.

## Four Required Evaluation Criteria

1. **Relatability**: A child or non-technical adult can answer it easily with only pen and paper (no calculator, search, or code) in ~1–2 minutes. At least 3 out of 4 random adults should get it right without tools.
2. **Fundamental logic**: The model's mistake shows a clear failure of basic reasoning or perception, not a riddle or gotcha that also fools people. Tests **one** basic skill with **one** clearly correct answer checkable at a glance.
3. **Reproducibility**: The failure isn't a fluke. Re-run the prompt a few times, reword the prompt, and change surface details (names, objects, numbers, the image) to confirm the model still fails.
4. **Uniqueness**: Not a copy of a viral post, an existing benchmark, or a near-duplicate of other submissions.

## What Gets Rejected

| Problem | Example | Why it fails |
| :--- | :--- | :--- |
| **Needs tools or heavy bookkeeping** | Counting a baker's shifts across three months of 2004 (needs weekday lookup) | Not solvable unaided (Relatability) |
| **Niche wordplay or knowledge** | `"Fox is to trot as quick is to what?"` (`step`) | Most people won't get it (Relatability) |
| **Riddles and gotchas** | `"A cowgirl rode into town on Friday..."` (horse named Friday) | Fools people too; trick rather than reasoning failure (Fundamental Logic) |
| **Ambiguous or wrong answer key** | Arrows pointing at a pan's rim when asking which point at food | Careful reader can argue for a different answer (Fundamental Logic) |
| **Image problems** | AI-generated images with stray misspellings, warped details, or unclear objects | Model may be "right" for a different reason (Fundamental Logic) |
| **Triggers a refusal** | Anything touching weapons, drugs, or medical advice | Refusal isn't a reasoning failure |
| **Copied or famous** | `"How many R's are in strawberry?"` | Archetype of what we want, but already viral (Uniqueness) |
| **Off-limits topics** | Recent events, questions about the model itself, safety/jailbreak prompts, opinions, trivia, false claims about private individuals | Not eligible (Rules Compliance) |

## Approved Visual Archetypes

### 1. Visual Counting & Color-Filtered Subitizing (`jar_buttons`, `grid_counting`)
- **Why humans succeed**: Color pre-attentive filtering + effortless counting of 5–10 discrete items.
- **Why agents fail**: Patch tokenization merges adjacent small items, visual crowding blurs counts above ~5, and color-word salience overrides counting.
- **Anti-ambiguity**: Explicitly put output format in prompt (e.g., `"Answer with only the qualifying jar number(s) separated by commas, or 'None' if no jar qualifies."`) and verify boundary wording (`"between 1 and 7"` vs `"7 or fewer"` when 0-item containers exist).

### 2. Prior-Override & Modified Classics (`clock_reading`)
- **Example**: An analog clock with non-12-at-top rotation and a clear red `'12'` label.
- **Why humans succeed**: Direct visual inspection of hand lengths and dial orientation.
- **Why agents fail**: Heavy training priors cause models to hallucinate canonical upright orientations.

### 3. Fine-Grained Path & Topology Tracing (`path_connection`)
- **Example**: Numbered nodes (`1..5`) connected via intersecting paths to lettered nodes (`A..E`).
- **Why humans succeed**: Continuous visual curve tracing (Gestalt good continuation).
- **Why agents fail**: Low spatial resolution across crossings causes path-swapping hallucinations.

### 4. Containment & Overlapping Geometry (`polygon_overlap`)
- **Example**: Overlapping triangles, squares, and circles where the prompt asks how many triangles are *completely* inside the circle (explicitly excluding border-crossing shapes).
- **Why humans succeed**: Figure-ground segmentation and strict boundary separation.
- **Why agents fail**: Fragmented edge perception misclassifies border-crossing shapes.

### 5. Negation & Abstention / Null-Set Traps
- **Pattern**: Plausible distractor matches surface keywords while zero items satisfy the full rule.
- **Answer field**: Either state `"Answer 'None' if no item qualifies"` or use a **`rubric`** grading mode stating what must be in the answer and what counts as wrong (e.g., `"Must say that no box contains six keys. Answering 'Box 4' is incorrect."`).

### 6. Photorealistic Scenes (`image-generator`) — Use With Caution
Prefer clean, deterministic SVG (`image.svg` -> `image.png`) whenever possible. Only use `image-generator` when synthetic vector graphics cannot capture the phenomenon (e.g., mirror reflection mismatches, everyday object occlusion):
1. Generate **at most one** image and inspect it directly with `read_file` at normal size.
2. **Reject immediately** if there are stray misspellings, warped hands/objects, unclear boundaries, or any ambiguity where a careful reader could argue for another answer.
3. Verify the answer is determinable from the image alone.
