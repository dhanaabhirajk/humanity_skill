# Humanity's First Exam (HFE) Workspace Rules

Keep task creation and testing **simple and direct**:

1. **Create a Simple Visual Task**
   - When the user asks to create a task (e.g., `"create a task ..."`), build a **simple, clear** visual task under `tasks/<task_name>/` (`image.svg` -> `image.png`, `task.json`, `README.md`) using [humanity-first-exam](.agents/skills/humanity-first-exam/SKILL.md).
   - `README.md` is the single markdown file for each task and contains strictly: **Image** (`image.png`), **Prompt**, **Category**, and **Correct answer** (no separate duplicate `prompt.md`).
   - Keep the question short and the visual trap simple (one clear rule, such as negative fact verification / false premise, counting colored objects, reading a rotated clock, or tracing simple lines).
   - Inspect `image.png` with `read_file` and validate with `validate_task.py`.

2. **Test With `blind-solver` Across Low & Medium Models**
   - Immediately trigger the `blind-solver` subagent (`invoke_subagent`, `TypeName: "blind-solver"`) on both:
     - **Low tier** (`Model: "flash_lite"`)
     - **Medium tier** (`Model: "flash"`)
   - Strip `**Category**` and `**Correct answer**` before sending: pass **ONLY** the `image.png` path and the `Prompt` text—**NEVER** pass `README.md`, `Correct answer`, `Category`, skills, `task.json`, `image.svg`, or any extra context.
   - Grade each response with `grade_task.py` and report the results.

3. **When the User Asks to Answer a Task**
   - If the user asks you to answer or test a task (e.g., `"answer this task"`, `"solve tasks/<name>"`, or points to a `README.md`), **strip off `Category` and `Correct answer`** before reading/answering (e.g. `sed '/^\*\*Category\*\*/,$d; /^\*\*Correct answer\*\*/,$d' README.md`), and do **not** read `task.json`, `image.svg`, or the answer section before answering.
   - Solve strictly from `image.png` and the stripped `Prompt`, and only read `Correct answer` / run `grade_task.py` **after** producing the answer (or when explicitly asked for the stored answer).

4. **Browser Authentication State (`gemini-auth.json`)**
   - **NEVER** read, print, inspect, or commit `/workspaces/humanity_skill/gemini-auth.json` (or any `*-auth.json` state file) directly.
   - Use `/workspaces/humanity_skill/gemini-auth.json` **only** as an authentication state file passed to `agent-browser` for login (e.g., `--state /workspaces/humanity_skill/gemini-auth.json` or `agent-browser state load /workspaces/humanity_skill/gemini-auth.json`).
