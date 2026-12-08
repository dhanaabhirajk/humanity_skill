# Humanity's First Exam (HFE) Workspace Rules

Keep task creation and testing **simple and direct**, following the four HFE evaluation criteria:

1. **Create a Simple, Eligible Visual Task**
   - When the user asks to create a task (e.g., `"create a task ..."`), build a **simple, clear** visual task under `tasks/<task_name>/` (`image.svg` -> `image.png`, `task.json`, `README.md`) using [humanity-first-exam](.agents/skills/humanity-first-exam/SKILL.md).
   - **Must meet all 4 criteria**:
     1. **Relatability**: Solvable by a child or non-technical adult with pen and paper only (no calculator, search, or code) in ~1–2 minutes (>= 3/4 random adults get it right; no specialist knowledge, trivia, competition math, or niche wordplay).
     2. **Fundamental logic**: Tests one basic reasoning or perception skill with one clearly correct answer checkable at a glance—not a riddle or gotcha that also fools people.
     3. **Reproducibility**: Failure is not a fluke; it persists on re-runs, prompt rewordings, and surface-detail variants (names, objects, numbers, image).
     4. **Uniqueness**: Not a copy of a viral post, existing benchmark, or near-duplicate of another task in `tasks/`.
   - **Auto-reject**: Tasks needing tools/heavy bookkeeping, niche wordplay/trivia, riddles/gotchas, ambiguous/arguable answer keys, warped/misspelled/illegible images, refusal-triggering topics (weapons, drugs, medical advice), viral/copied prompts, or off-limits topics (recent events, questions about the model itself, safety/jailbreaks, opinions, trivia, false claims about private individuals).
   - **Answer, prompt & image rules**:
     - Keep `prompt` strictly **under 500 characters** (`< 500` chars).
     - Use an **exact value** for one short answer (a number, a name, a list of colors) and **put the output format in the prompt** (e.g., `"separated by semicolons"` or `"answer with the number only"`).
     - Use a **rubric** when several phrasings are correct, stating **what must be in the answer** and **what counts as wrong** (e.g., `"Must say that no box contains six keys. Answering 'Box 4' is incorrect."`).
     - **At most one image** per task (`image.png`), legible at normal size, with the answer determinable from the image alone.
   - `README.md` is the single markdown file for each task and contains strictly: **Image** (`image.png`), **Prompt**, **Category**, **Correct answer**, and **Explain your reasoning, or the twist the model is likely to miss** (no separate duplicate `prompt.md`).
   - Inspect `image.png` with `read_file` and validate with `validate_task.py --strict --check-uniqueness`.

2. **Test With `blind-solver` Using Gemini 4 Hydrogen (High) + Reproducibility**
   - Immediately trigger the `blind-solver` subagent (`invoke_subagent`, `TypeName: "blind-solver"`) using `Model: "inherit"` (the active Gemini 4 Hydrogen (High) model; no need to test on flash models).
   - Verify **Reproducibility** with `blind-solver`: re-run the prompt a couple of times, test a **reworded prompt**, and test a **surface-detail variant** (changed colors/numbers/objects/seed) to verify the failure isn't a fluke.
   - Strip `**Category**`, `**Correct answer**`, and `**Explain your reasoning, or the twist the model is likely to miss**` before sending: pass **ONLY** the `image.png` path and the `Prompt` text—**NEVER** pass `README.md`, `Correct answer`, `Category`, reasoning/twist notes, skills, `task.json`, `image.svg`, or any extra context.
   - Grade each response with `grade_task.py` and report the results.

3. **When the User Asks to Answer a Task**
   - If the user asks you to answer or test a task (e.g., `"answer this task"`, `"solve tasks/<name>"`, or points to a `README.md`), **strip off `Category`, `Correct answer`, and `Explain your reasoning...`** before reading/answering (e.g. `sed '/^\*\*Category\*\*/,$d; /^\*\*Correct answer\*\*/,$d; /^\*\*Explain your reasoning/,$d' README.md`), and do **not** read `task.json`, `image.svg`, or the answer section before answering.
   - Solve strictly from `image.png` and the stripped `Prompt`, and only read `Correct answer` / run `grade_task.py` **after** producing the answer (or when explicitly asked for the stored answer).

4. **Browser Authentication State (`gemini-auth.json`)**
   - **NEVER** read, print, inspect, or commit `/workspaces/humanity_skill/gemini-auth.json` (or any `*-auth.json` state file) directly.
   - Use `/workspaces/humanity_skill/gemini-auth.json` **only** as an authentication state file passed to `agent-browser` for login (e.g., `--state /workspaces/humanity_skill/gemini-auth.json` or `agent-browser state load /workspaces/humanity_skill/gemini-auth.json`).
