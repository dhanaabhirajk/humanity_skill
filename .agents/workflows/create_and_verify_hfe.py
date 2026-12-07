"""Antigravity run_workflow script to red-team an HFE task bundle.

Pass Args={"task_dir": "path/to/task_or_tier"} to run parallel blind AI
adversary checks (lightweight flash + inherit models) alongside a human
solvability critic.
"""

import json
from pathlib import Path

task_dir = Path(args["task_dir"])
task_json = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
image_path = str((task_dir / task_json["image_path"]).resolve())
prompt_text = task_json["prompt"]

blind_schema = {
    "type": "object",
    "properties": {
        "final_answer": {"type": "string"},
        "reasoning": {"type": "string"},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        "hardest_visual_aspect": {"type": "string"},
    },
    "required": ["final_answer", "reasoning", "confidence", "hardest_visual_aspect"],
}

critic_schema = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["PASS", "NEEDS_REVISION"]},
        "estimated_human_seconds": {"type": "integer"},
        "issues": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["verdict", "estimated_human_seconds", "issues"],
}

blind_prompt = (
    f"Inspect ONLY this image file: {image_path}\n"
    "Do NOT read any JSON, SVG, or script files.\n\n"
    f"Question:\n{prompt_text}"
)

critic_prompt = (
    f"Audit the HFE task directory at {task_dir.resolve()} "
    f"(inspect {image_path} and {(task_dir / 'task.json').resolve()}).\n"
    "Verify 1-2 minute human solvability, high visual contrast, and zero logical loopholes."
)

phase("Adversarial Blind Evaluation & Human Audit")

models_to_test = ["flash", "inherit"]
adversaries = parallel(
    models_to_test,
    lambda m: agent(
        prompt=blind_prompt,
        schema=blind_schema,
        role=f"Blind AI Adversary ({m})",
        type_name="blind-ai-adversary",
        model=m,
    ),
)

critic = agent(
    prompt=critic_prompt,
    schema=critic_schema,
    role="Human Solvability Critic",
    type_name="human-solvability-critic",
)

adv_results, critic_result = await adversaries, await critic

phase("Report Summary")
log("Ground truth:", task_json["ground_truth"]["display"])
for model_name, res in zip(models_to_test, adv_results):
    log(f"Adversary[{model_name}] -> answer={res['final_answer']!r}, confidence={res['confidence']}")
log("Human Critic:", critic_result)

{"ground_truth": task_json["ground_truth"]["display"], "adversaries": adv_results, "critic": critic_result}
