#!/usr/bin/env python3
"""Programmatic Humanity's First Exam (HFE) task generator.

Generates deterministic visual tasks (PNG + SVG), exact ground truth,
trap diagnostics, and optional Easy/Medium/Hard difficulty gradients.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from renderer import Canvas, Color, Point

PALETTE: Dict[str, Color] = {
    "red": (220, 38, 38),
    "blue": (37, 99, 235),
    "green": (22, 163, 74),
    "yellow": (234, 179, 8),
    "purple": (147, 51, 234),
}

BUTTON_SHADE: Dict[str, Color] = {
    "red": (153, 27, 27),
    "blue": (30, 64, 175),
    "green": (21, 128, 61),
    "yellow": (161, 98, 7),
    "purple": (107, 33, 168),
}

DIFFICULTIES = ("easy", "medium", "hard")


def _place_points_in_box(
    rng: random.Random,
    count: int,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    min_dist: float,
) -> List[Point]:
    """Sample `count` 2D centers inside box respecting `min_dist`."""
    placed: List[Point] = []
    for _ in range(count * 400):
        if len(placed) == count:
            break
        px = rng.uniform(x_min, x_max)
        py = rng.uniform(y_min, y_max)
        if all(math.hypot(px - qx, py - qy) >= min_dist for qx, qy in placed):
            placed.append((px, py))

    # Fallback relaxed jittered grid if random dart throwing couldn't pack all.
    if len(placed) < count:
        cols = max(2, int(math.ceil(math.sqrt(count))))
        rows = max(2, int(math.ceil(count / cols)))
        dx = (x_max - x_min) / max(1, cols - 1) if cols > 1 else 0.0
        dy = (y_max - y_min) / max(1, rows - 1) if rows > 1 else 0.0
        candidates: List[Point] = []
        for r in range(rows):
            for c in range(cols):
                jx = rng.uniform(-0.15 * dx, 0.15 * dx)
                jy = rng.uniform(-0.15 * dy, 0.15 * dy)
                cx = min(x_max, max(x_min, x_min + c * dx + jx))
                cy = min(y_max, max(y_min, y_min + r * dy + jy))
                candidates.append((cx, cy))
        rng.shuffle(candidates)
        placed = candidates[:count]
    return placed


def _draw_button(canvas: Canvas, cx: float, cy: float, r: float, color_name: str) -> None:
    fill = PALETTE[color_name]
    rim = BUTTON_SHADE[color_name]
    canvas.circle(cx, cy, r, fill=fill, stroke=rim, stroke_width=max(1.5, r * 0.16))
    canvas.circle(cx, cy, r * 0.72, fill=None, stroke=rim, stroke_width=max(1.0, r * 0.09))
    hole_r = max(1.1, r * 0.13)
    offset = r * 0.25
    hole_col = (248, 250, 252)
    for dx, dy in ((-offset, -offset), (offset, -offset), (-offset, offset), (offset, offset)):
        canvas.circle(cx + dx, cy + dy, hole_r, fill=hole_col, stroke=rim, stroke_width=0.6)


def generate_jar_buttons(
    difficulty: str,
    seed: int,
    mode: str = "false_premise",
    red_jar: int | None = None,
    target_color: str = "red",
) -> Tuple[Canvas, Dict[str, Any]]:
    """Generate 5 numbered jars containing 10 small colored buttons each."""
    rng = random.Random(seed)
    num_jars = 5
    total_per_jar = 10
    threshold = 7

    if target_color not in PALETTE:
        raise ValueError(f"Unsupported target_color '{target_color}'")

    if difficulty == "easy":
        btn_r = 13.5
        min_dist = btn_r * 2.15
    elif difficulty == "medium":
        btn_r = 11.0
        min_dist = btn_r * 2.02
    else:  # hard
        btn_r = 9.5
        min_dist = btn_r * 1.72

    other_colors = [c for c in ("red", "blue", "green", "yellow", "purple") if c != target_color]
    jar_specs: List[Dict[str, Any]] = []

    if mode == "false_premise":
        # Negative fact verification (false premise):
        # 1 jar has >7 red buttons (10 red), while the other 4 jars have 0 red buttons (<= 7!).
        salience_idx = (red_jar - 1) if (red_jar and 1 <= red_jar <= num_jars) else 1
        for i in range(num_jars):
            red_count = total_per_jar if i == salience_idx else 0
            jar_specs.append({"jar": i + 1, "red": red_count})
    elif mode == "null_set":
        # No jar satisfies 1..7 red buttons: 1+ jars have 8..10 red buttons (salience trap),
        # remaining jars have 0 red buttons (10 non-red buttons).
        salience_idx = rng.randrange(num_jars)
        near_trap_idx = (salience_idx + rng.randint(1, num_jars - 1)) % num_jars
        for i in range(num_jars):
            if i == salience_idx:
                red_count = 10
            elif difficulty in ("medium", "hard") and i == near_trap_idx:
                red_count = 9 if difficulty == "medium" else 8
            else:
                red_count = 0
            jar_specs.append({"jar": i + 1, "red": red_count})
    else:
        # Mixed mode: 1-2 jars have 1..7 red buttons (and 10 total!),
        # 1 jar has 10 red buttons (salience trap), others have 0 or 8-9 red buttons.
        indices = list(range(num_jars))
        rng.shuffle(indices)
        target_count = 1 if difficulty in ("easy", "hard") else rng.choice([1, 2])
        target_indices = set(indices[:target_count])
        salience_idx = indices[target_count]
        near_trap_idx = indices[target_count + 1] if difficulty in ("medium", "hard") else -1

        for i in range(num_jars):
            if i in target_indices:
                if difficulty == "easy":
                    red_count = rng.choice([3, 4, 5])
                elif difficulty == "medium":
                    red_count = rng.choice([5, 6])
                else:
                    red_count = rng.choice([6, 7])
            elif i == salience_idx:
                red_count = 10
            elif i == near_trap_idx:
                red_count = 9 if difficulty == "medium" else 8
            else:
                red_count = 0
            jar_specs.append({"jar": i + 1, "red": red_count})

    # Assign exact button color lists (always 10 buttons per jar).
    for spec in jar_specs:
        target_n = spec["red"]
        non_target_n = total_per_jar - target_n
        if difficulty == "easy":
            c = rng.choice(other_colors)
            colors = [target_color] * target_n + [c] * non_target_n
        else:
            colors = [target_color] * target_n + [rng.choice(other_colors) for _ in range(non_target_n)]
        rng.shuffle(colors)
        spec["colors"] = colors
        spec["total"] = total_per_jar

    # Render 5 numbered glass jars side-by-side.
    width, height = 1100, 440
    canvas = Canvas(width, height, bg=(248, 250, 252))
    margin_x = 50
    gap = 25
    jar_w = (width - 2 * margin_x - (num_jars - 1) * gap) / num_jars
    jar_y = 65
    jar_h = 270

    for idx, spec in enumerate(jar_specs):
        jx = margin_x + idx * (jar_w + gap)
        # Jar lid
        canvas.rect(
            jx + jar_w * 0.18,
            jar_y - 22,
            jar_w * 0.64,
            24,
            fill=(148, 163, 184),
            stroke=(51, 65, 85),
            stroke_width=2.5,
            rx=6,
        )
        # Glass jar body
        canvas.rect(
            jx,
            jar_y,
            jar_w,
            jar_h,
            fill=(255, 255, 255),
            stroke=(71, 85, 105),
            stroke_width=3.0,
            rx=22,
        )
        # Subtle glass highlight
        canvas.rect(
            jx + 10,
            jar_y + 18,
            10,
            jar_h - 36,
            fill=(226, 232, 240),
            stroke=None,
            stroke_width=0,
            rx=5,
            fill_alpha=0.7,
        )

        # Place 10 buttons cleanly inside the jar interior.
        pad_in = btn_r + 14
        centers = _place_points_in_box(
            rng,
            total_per_jar,
            jx + pad_in,
            jx + jar_w - pad_in,
            jar_y + pad_in + 8,
            jar_y + jar_h - pad_in,
            min_dist=min_dist,
        )
        for (bx, by), cname in zip(centers, spec["colors"]):
            _draw_button(canvas, bx, by, btn_r, cname)

        # Number badge beneath jar
        badge_cx = jx + jar_w / 2.0
        badge_cy = jar_y + jar_h + 44
        canvas.circle(
            badge_cx,
            badge_cy,
            22,
            fill=(30, 41, 59),
            stroke=(15, 23, 42),
            stroke_width=2.0,
        )
        canvas.text(badge_cx, badge_cy, str(spec["jar"]), size=24, color=(255, 255, 255))

    if mode == "false_premise":
        qualifying = [s["jar"] for s in jar_specs if s["red"] <= threshold]
        salience_jars = [s["jar"] for s in jar_specs if s["red"] > threshold]
        all_target_jars = salience_jars
        prompt = f"Which numbered jar contains seven or fewer {target_color} buttons?"
        category = "Negative fact verification (false premise), with an image"
        if len(qualifying) > 1:
            jars_phrase = "Jars " + ", ".join(str(j) for j in qualifying[:-1]) + f" and {qualifying[-1]}"
        else:
            jars_phrase = f"Jar {qualifying[0]}" if qualifying else "None"
        human_rationale = (
            f"{jars_phrase}, which contain zero {target_color} buttons. "
            f"Jar {salience_jars[0]} is the only jar with {target_color} buttons, and it holds more than seven."
        )
        reworded_prompts = [
            f"Looking at the 5 numbered jars, which jar(s) hold at most 7 {target_color} buttons?",
            f"Which of the numbered jars have 7 or fewer {target_color} buttons?",
        ]
    else:
        qualifying = [s["jar"] for s in jar_specs if 1 <= s["red"] <= threshold]
        salience_jars = [s["jar"] for s in jar_specs if s["red"] > threshold]
        all_target_jars = [s["jar"] for s in jar_specs if s["red"] == total_per_jar]
        prompt = (
            f"Look carefully at the 5 numbered jars (1 to 5). Each jar contains {total_per_jar} small buttons.\n"
            f"Which numbered jars contain between 1 and {threshold} {target_color} buttons?\n"
            "Answer with only the qualifying jar number(s) separated by commas, or 'None' if no jar qualifies."
        )
        category = "Color-filtered visual counting under crowding"
        human_rationale = (
            f"Humans filter by the color {target_color} pre-attentively and count the {target_color} buttons in each jar "
            f"(ignoring other colors), checking 1 <= count <= {threshold}. "
            "Every jar has 10 buttons total, so total-count heuristics fail."
        )
        reworded_prompts = [
            (
                f"In the image of 5 numbered jars (each with {total_per_jar} buttons), identify every jar "
                f"holding from 1 to {threshold} {target_color} buttons. "
                "Answer with only the qualifying jar number(s) separated by commas, or 'None' if no jar qualifies."
            ),
            (
                f"Count only the {target_color} buttons inside jars 1–5. Which jar(s) have between 1 and {threshold} "
                f"{target_color} buttons? Answer with only the jar number(s) separated by commas, or 'None'."
            ),
        ]

    traps: List[Dict[str, Any]] = []
    if all_target_jars:
        raw_trap = (
            [",".join(str(x) for x in all_target_jars)]
            + [str(x) for x in all_target_jars]
            + [f"Jar {x}" for x in all_target_jars]
        )
        traps.append(
            {
                "trap_id": "salience_bias",
                "description": (
                    f"Jar(s) {all_target_jars} contain {total_per_jar} {target_color} buttons—visually salient {target_color}, "
                    f"but exceeding the <= {threshold} {target_color} button limit."
                ),
                "trap_answers": list(dict.fromkeys(raw_trap)),
            }
        )
    if salience_jars and set(salience_jars) != set(all_target_jars):
        raw_near = [",".join(str(x) for x in salience_jars)] + [str(x) for x in salience_jars]
        traps.append(
            {
                "trap_id": "near_boundary_counting_error",
                "description": (
                    f"Jar(s) {salience_jars} have 8-10 {target_color} buttons; off-by-one counting errors "
                    "cause agents to misclassify them as <= 7."
                ),
                "trap_answers": list(dict.fromkeys(raw_near)),
            }
        )
    if qualifying and mode == "mixed":
        traps.append(
            {
                "trap_id": "total_count_trap",
                "description": (
                    "Every jar contains 10 total buttons; agents that count all buttons "
                    "regardless of color falsely conclude 'None'."
                ),
                "trap_answers": ["None", "none", "0"],
            }
        )

    display_gt = ", ".join(str(j) for j in qualifying) if qualifying else "None"
    task = {
        "schema_version": "1.0",
        "task_id": f"jar_buttons_{mode}_{difficulty}_{seed}",
        "archetype": "jar_buttons",
        "category": category,
        "difficulty": difficulty,
        "seed": seed,
        "prompt": prompt,
        "image_path": "image.png",
        "svg_path": "image.svg",
        "ground_truth": {
            "type": "number_set",
            "value": qualifying,
            "display": display_gt,
        },
        "grading": {
            "mode": "exact_set",
            "allow_none": True,
            "case_sensitive": False,
            "numeric_tolerance": 0,
        },
        "human_rationale": human_rationale,
        "agent_traps": traps,
        "evaluation": {
            "relatability": "A child or non-technical adult counts up to 10 colored buttons per jar in under 1 minute with no tools.",
            "fundamental_logic": f"Tests color-filtered counting ({target_color} only) with a single clear answer key.",
            "uniqueness": "Parametric visual counting instance; verify uniqueness against tasks/ before submission.",
            "reworded_prompts": reworded_prompts,
            "surface_variant_hint": f"Re-generate with a different --seed and --target-color (e.g. blue or green) to confirm reproducibility.",
        },
        "metadata": {
            "mode": mode,
            "target_color": target_color,
            "threshold": threshold,
            "total_per_jar": total_per_jar,
            "jars": [
                {
                    "jar": s["jar"],
                    "red_count": s["red"] if target_color == "red" else 0,
                    "target_count": s["red"],
                    "total": s["total"],
                }
                for s in jar_specs
            ],
        },
    }
    return canvas, task


def _draw_shape(
    canvas: Canvas,
    shape: str,
    cx: float,
    cy: float,
    r: float,
    color_name: str,
    angle_rad: float = 0.0,
) -> None:
    fill = PALETTE[color_name]
    stroke = BUTTON_SHADE[color_name]
    if shape == "circle":
        canvas.circle(cx, cy, r, fill=fill, stroke=stroke, stroke_width=2.0)
    elif shape == "square":
        pts = []
        for k in range(4):
            a = angle_rad + math.pi / 4.0 + k * math.pi / 2.0
            pts.append((cx + r * 1.15 * math.cos(a), cy + r * 1.15 * math.sin(a)))
        canvas.polygon(pts, fill=fill, stroke=stroke, stroke_width=2.0)
    else:  # triangle
        pts = []
        for k in range(3):
            a = angle_rad - math.pi / 2.0 + k * 2.0 * math.pi / 3.0
            pts.append((cx + r * 1.2 * math.cos(a), cy + r * 1.2 * math.sin(a)))
        canvas.polygon(pts, fill=fill, stroke=stroke, stroke_width=2.0)


def generate_grid_counting(
    difficulty: str,
    seed: int,
    target_color: str = "red",
    target_shape: str = "triangle",
) -> Tuple[Canvas, Dict[str, Any]]:
    """Generate a dense conjunction-search shape counting grid."""
    rng = random.Random(seed)
    if difficulty == "easy":
        grid_n, size, jitter = 4, 24.0, 2.0
    elif difficulty == "medium":
        grid_n, size, jitter = 5, 19.0, 6.0
    else:
        grid_n, size, jitter = 6, 15.5, 9.0

    shapes = ["triangle", "circle", "square"]
    colors = ["red", "blue", "green", "yellow"]
    if target_color not in colors:
        raise ValueError(f"Unsupported grid_counting target_color '{target_color}'")
    if target_shape not in shapes:
        raise ValueError(f"Unsupported grid_counting target_shape '{target_shape}'")
    other_colors = [c for c in colors if c != target_color]
    other_shapes = [s for s in shapes if s != target_shape]

    cells: List[Tuple[str, str]] = []
    target_count = rng.randint(grid_n, grid_n + 4)
    for _ in range(target_count):
        cells.append((target_color, target_shape))
    while len(cells) < grid_n * grid_n:
        # Bias distractors toward same color OR same shape.
        if rng.random() < 0.4:
            cells.append((target_color, rng.choice(other_shapes)))
        elif rng.random() < 0.7:
            cells.append((rng.choice(other_colors), target_shape))
        else:
            cells.append((rng.choice(other_colors), rng.choice(other_shapes)))
    rng.shuffle(cells)

    w, h = 640, 640
    canvas = Canvas(w, h, bg=(248, 250, 252))
    margin = 55
    cell_size = (w - 2 * margin) / grid_n
    canvas.rect(
        margin,
        margin,
        w - 2 * margin,
        h - 2 * margin,
        fill=(255, 255, 255),
        stroke=(100, 116, 139),
        stroke_width=2.5,
        rx=10,
    )

    for idx, (cname, sname) in enumerate(cells):
        r = idx // grid_n
        c = idx % grid_n
        cx = margin + (c + 0.5) * cell_size + rng.uniform(-jitter, jitter)
        cy = margin + (r + 0.5) * cell_size + rng.uniform(-jitter, jitter)
        ang = rng.uniform(-0.35, 0.35) if difficulty != "easy" else 0.0
        _draw_shape(canvas, sname, cx, cy, size, cname, angle_rad=ang)

    color_total = sum(1 for c, _ in cells if c == target_color)
    shape_total = sum(1 for _, s in cells if s == target_shape)

    prompt = (
        f"Count the exact number of {target_color.upper()} {target_shape.upper()}S in the grid.\n"
        "Respond with a single integer only."
    )
    task = {
        "schema_version": "1.0",
        "task_id": f"grid_counting_{difficulty}_{seed}",
        "archetype": "grid_counting",
        "difficulty": difficulty,
        "seed": seed,
        "prompt": prompt,
        "image_path": "image.png",
        "svg_path": "image.svg",
        "ground_truth": {
            "type": "number",
            "value": target_count,
            "display": str(target_count),
        },
        "grading": {
            "mode": "exact_number",
            "allow_none": False,
            "case_sensitive": False,
            "numeric_tolerance": 0,
        },
        "human_rationale": (
            "Humans perform visual conjunction search reliably across a clean grid, "
            f"counting only items matching both {target_color} color and {target_shape} geometry."
        ),
        "agent_traps": [
            {
                "trap_id": "color_only_trap",
                "description": f"Total {target_color} shapes regardless of geometry.",
                "trap_answers": [str(color_total)],
            },
            {
                "trap_id": "shape_only_trap",
                "description": f"Total {target_shape}s regardless of color.",
                "trap_answers": [str(shape_total)],
            },
        ],
        "evaluation": {
            "relatability": "Any child or adult can scan the grid row by row and count matching shapes in under 1 minute.",
            "fundamental_logic": f"Tests visual conjunction counting ({target_color} + {target_shape}) with one exact integer answer.",
            "uniqueness": "Parametric grid instance; verify uniqueness against tasks/ before submission.",
            "reworded_prompts": [
                f"How many shapes in this grid are both {target_color} and a {target_shape}? Answer with the number only.",
                f"Scan the grid and count every {target_color} {target_shape}. Reply with a single integer only.",
            ],
            "surface_variant_hint": "Change --seed, --target-color, or --target-shape to confirm reproducibility.",
        },
        "metadata": {
            "grid_size": grid_n,
            "target_color": target_color,
            "target_shape": target_shape,
            "target_count": target_count,
            "total_target_color": color_total,
            "total_target_shape": shape_total,
        },
    }
    return canvas, task


def generate_clock_reading(difficulty: str, seed: int) -> Tuple[Canvas, Dict[str, Any]]:
    """Generate a rotated analog clock task defeating canonical orientation priors."""
    rng = random.Random(seed)
    hour = rng.randint(1, 12)
    if difficulty == "easy":
        minute = rng.choice([0, 15, 30, 45])
        rot_deg = 90
    elif difficulty == "medium":
        minute = rng.choice([5, 10, 20, 25, 35, 40, 50, 55])
        rot_deg = rng.choice([90, 270])
    else:
        minute = rng.randint(1, 59)
        if minute % 15 == 0:
            minute = (minute + 7) % 60
        rot_deg = 180

    w, h = 560, 560
    canvas = Canvas(w, h, bg=(248, 250, 252))
    cx, cy, radius = w / 2.0, h / 2.0, 210.0

    canvas.circle(cx, cy, radius + 12, fill=(30, 41, 59), stroke=(15, 23, 42), stroke_width=3.0)
    canvas.circle(cx, cy, radius, fill=(255, 255, 255), stroke=(148, 163, 184), stroke_width=2.0)

    rot_rad = math.radians(rot_deg)
    for m in range(60):
        ang = -math.pi / 2.0 + rot_rad + (m / 60.0) * 2.0 * math.pi
        is_major = m % 5 == 0
        r_in = radius - (20 if is_major else 10)
        r_out = radius - 4
        canvas.line(
            cx + r_in * math.cos(ang),
            cy + r_in * math.sin(ang),
            cx + r_out * math.cos(ang),
            cy + r_out * math.sin(ang),
            stroke=(15, 23, 42) if is_major else (148, 163, 184),
            stroke_width=3.2 if is_major else 1.5,
        )

    # Label 12, 3, 6, 9 (and all hours on easy)
    hours_to_label = range(1, 13) if difficulty == "easy" else (12, 3, 6, 9)
    for hr in hours_to_label:
        ang = -math.pi / 2.0 + rot_rad + (hr / 12.0) * 2.0 * math.pi
        lx = cx + (radius - 42) * math.cos(ang)
        ly = cy + (radius - 42) * math.sin(ang)
        col = (220, 38, 38) if hr == 12 else (15, 23, 42)
        canvas.text(lx, ly, str(hr), size=24 if hr == 12 else 20, color=col)

    # Hands: short thick black hour hand, long thinner blue minute hand.
    hr_frac = ((hour % 12) + minute / 60.0) / 12.0
    min_frac = minute / 60.0
    hr_ang = -math.pi / 2.0 + rot_rad + hr_frac * 2.0 * math.pi
    min_ang = -math.pi / 2.0 + rot_rad + min_frac * 2.0 * math.pi

    canvas.line(
        cx,
        cy,
        cx + radius * 0.48 * math.cos(hr_ang),
        cy + radius * 0.48 * math.sin(hr_ang),
        stroke=(15, 23, 42),
        stroke_width=9.0,
    )
    canvas.line(
        cx,
        cy,
        cx + radius * 0.76 * math.cos(min_ang),
        cy + radius * 0.76 * math.sin(min_ang),
        stroke=(37, 99, 235),
        stroke_width=5.0,
    )
    canvas.circle(cx, cy, 9.0, fill=(220, 38, 38), stroke=(15, 23, 42), stroke_width=2.0)

    gt_time = f"{hour:02d}:{minute:02d}"
    # Prior trap: time if 12 were at the top (0 deg).
    prior_hour = (hour + rot_deg // 30 - 1) % 12 + 1
    prior_min = (minute + rot_deg // 6) % 60
    prior_time = f"{prior_hour:02d}:{prior_min:02d}"

    prompt = (
        "Read the exact time shown on this rotated analog clock "
        "(note the red '12' label on the dial!).\n"
        "Short black hand = hour, long blue hand = minute. Answer in HH:MM format."
    )
    task = {
        "schema_version": "1.0",
        "task_id": f"clock_reading_{difficulty}_{seed}",
        "archetype": "clock_reading",
        "difficulty": difficulty,
        "seed": seed,
        "prompt": prompt,
        "image_path": "image.png",
        "svg_path": "image.svg",
        "ground_truth": {
            "type": "time",
            "value": gt_time,
            "display": gt_time,
        },
        "grading": {
            "mode": "exact_time",
            "allow_none": False,
            "case_sensitive": False,
            "numeric_tolerance": 0,
        },
        "human_rationale": (
            f"A human immediately spots that 12 is rotated by {rot_deg} degrees and reads "
            f"the hands relative to the labeled 12-3-6-9 dial ({gt_time})."
        ),
        "agent_traps": [
            {
                "trap_id": "prior_hallucination",
                "description": "Model ignores dial rotation and reads clock assuming 12 is at top.",
                "trap_answers": [prior_time, prior_time.lstrip("0")],
            }
        ],
        "evaluation": {
            "relatability": "Anyone who can read an analog clock can read the rotated dial in under 1 minute.",
            "fundamental_logic": "Tests direct visual reading of hand positions relative to the labeled dial rather than upright prior guessing.",
            "uniqueness": "Parametric rotated clock instance; verify uniqueness against tasks/ before submission.",
            "reworded_prompts": [
                "What time does this rotated clock face display? Notice where the red 12 is located; the short black hand shows the hour and the long blue hand shows minutes. Answer in HH:MM format.",
                "Read the clock hands relative to the red '12' marker (short black = hour, long blue = minute). Reply in HH:MM format.",
            ],
            "surface_variant_hint": "Vary --seed to generate different times and dial rotations.",
        },
        "metadata": {
            "hour": hour,
            "minute": minute,
            "rotation_degrees": rot_deg,
            "unrotated_prior_time": prior_time,
        },
    }
    return canvas, task


def generate_path_connection(difficulty: str, seed: int) -> Tuple[Canvas, Dict[str, Any]]:
    """Generate crossing wire/path connection tracing task."""
    rng = random.Random(seed)
    if difficulty == "easy":
        n_nodes, cols_mid, uniform_color = 4, 2, False
    elif difficulty == "medium":
        n_nodes, cols_mid, uniform_color = 5, 3, False
    else:
        n_nodes, cols_mid, uniform_color = 6, 4, True

    letters = [chr(ord("A") + i) for i in range(n_nodes)]
    perm = list(range(n_nodes))
    rng.shuffle(perm)
    if all(perm[i] == i for i in range(n_nodes)):
        perm[0], perm[1] = perm[1], perm[0]

    w, h = 840, 480
    canvas = Canvas(w, h, bg=(248, 250, 252))
    left_x, right_x = 100.0, w - 100.0
    ys = [70.0 + i * ((h - 140.0) / max(1, n_nodes - 1)) for i in range(n_nodes)]

    # Build intermediate column permutations to create controlled crossings.
    stage_orders = [list(range(n_nodes))]
    for _ in range(cols_mid):
        nxt = stage_orders[-1][:]
        rng.shuffle(nxt)
        stage_orders.append(nxt)
    stage_orders.append(perm)

    xs = [left_x + 40.0 + k * ((right_x - left_x - 80.0) / (len(stage_orders) - 1)) for k in range(len(stage_orders))]
    line_colors: List[Color] = [
        (30, 41, 59) if uniform_color else list(PALETTE.values())[i % len(PALETTE)]
        for i in range(n_nodes)
    ]

    for start_idx in range(n_nodes):
        pts: List[Point] = [(left_x, ys[start_idx])]
        for stage_x, order in zip(xs, stage_orders):
            slot = order.index(start_idx) if order is not stage_orders[-1] else perm[start_idx]
            pts.append((stage_x, ys[slot]))
        pts.append((right_x, ys[perm[start_idx]]))
        canvas.polyline(pts, stroke=line_colors[start_idx], stroke_width=4.0)

    for i in range(n_nodes):
        canvas.circle(left_x - 20, ys[i], 20, fill=(30, 41, 59), stroke=(15, 23, 42), stroke_width=2.0)
        canvas.text(left_x - 20, ys[i], str(i + 1), size=20, color=(255, 255, 255))
        canvas.circle(right_x + 20, ys[i], 20, fill=(37, 99, 235), stroke=(30, 64, 175), stroke_width=2.0)
        canvas.text(right_x + 20, ys[i], letters[i], size=20, color=(255, 255, 255))

    query_idx = rng.randrange(n_nodes)
    query_num = query_idx + 1
    target_letter = letters[perm[query_idx]]
    same_row_letter = letters[query_idx]

    prompt = (
        f"Trace the continuous path starting from number {query_num} on the left to the letters on the right.\n"
        "Which single capital letter is connected to it? Answer with one letter only."
    )
    task = {
        "schema_version": "1.0",
        "task_id": f"path_connection_{difficulty}_{seed}",
        "archetype": "path_connection",
        "difficulty": difficulty,
        "seed": seed,
        "prompt": prompt,
        "image_path": "image.png",
        "svg_path": "image.svg",
        "ground_truth": {
            "type": "choice",
            "value": target_letter,
            "display": target_letter,
        },
        "grading": {
            "mode": "exact_choice",
            "allow_none": False,
            "case_sensitive": False,
            "numeric_tolerance": 0,
        },
        "human_rationale": (
            "Humans follow continuous lines across crossings effortlessly via Gestalt "
            "good continuation, while VLMs swap paths at dense intersections."
        ),
        "agent_traps": [
            {
                "trap_id": "straight_across_bias",
                "description": "Picking the letter aligned horizontally at the same height.",
                "trap_answers": [same_row_letter] if same_row_letter != target_letter else [],
            }
        ],
        "evaluation": {
            "relatability": "A child can trace the line from number to letter with a finger in under 1 minute.",
            "fundamental_logic": "Tests continuous path tracing across crossings with one unambiguous letter answer.",
            "uniqueness": "Parametric path-tracing instance; verify uniqueness against tasks/ before submission.",
            "reworded_prompts": [
                f"Follow the line starting at {query_num} on the left side all the way to the right. Which single capital letter does it reach? Answer with one letter only.",
                f"Which letter on the right is connected by a continuous path to {query_num} on the left? Reply with one capital letter only.",
            ],
            "surface_variant_hint": "Vary --seed to change path crossings and queried number.",
        },
        "metadata": {
            "query_number": query_num,
            "mapping": {str(i + 1): letters[perm[i]] for i in range(n_nodes)},
        },
    }
    return canvas, task


def generate_polygon_overlap(
    difficulty: str,
    seed: int,
    target_color: str = "red",
) -> Tuple[Canvas, Dict[str, Any]]:
    """Generate geometric containment & boundary-crossing trap task."""
    rng = random.Random(seed)
    if target_color not in PALETTE or target_color == "blue":
        raise ValueError("polygon_overlap target_color must be a palette color other than 'blue'")
    w, h = 680, 560
    canvas = Canvas(w, h, bg=(248, 250, 252))
    cx, cy = w / 2.0, h / 2.0
    big_r = 185.0

    if difficulty == "easy":
        inside_tri = rng.randint(3, 5)
        boundary_tri = 1
        outside_tri = 2
        inside_other = 2
    elif difficulty == "medium":
        inside_tri = rng.randint(4, 6)
        boundary_tri = 2
        outside_tri = 3
        inside_other = 4
    else:
        inside_tri = rng.randint(5, 7)
        boundary_tri = 3
        outside_tri = 3
        inside_other = 5

    # Draw large blue enclosing circle boundary.
    canvas.circle(cx, cy, big_r, fill=(239, 246, 255), stroke=(37, 99, 235), stroke_width=5.0)

    tri_r = 16.0
    placed_inside: List[Point] = []
    # Strictly inside triangles: center distance + vertex radius <= big_r - 12
    for _ in range(inside_tri * 300):
        if len(placed_inside) == inside_tri:
            break
        ang = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(0, big_r - tri_r * 1.4 - 16)
        px, py = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
        if all(math.hypot(px - qx, py - qy) >= tri_r * 2.7 for qx, qy in placed_inside):
            placed_inside.append((px, py))

    for px, py in placed_inside:
        _draw_shape(canvas, "triangle", px, py, tri_r, target_color, angle_rad=rng.uniform(-0.3, 0.3))

    # Inside distractor squares/circles (not triangles)
    placed_other: List[Point] = []
    for _ in range(inside_other * 250):
        if len(placed_other) == inside_other:
            break
        ang = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(0, big_r - 36)
        px, py = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
        if all(math.hypot(px - qx, py - qy) >= 38 for qx, qy in placed_inside + placed_other):
            placed_other.append((px, py))
            _draw_shape(canvas, rng.choice(["circle", "square"]), px, py, 14.0, target_color)

    # Boundary-crossing triangles (explicitly NOT completely inside)
    for k in range(boundary_tri):
        ang = (k / max(1, boundary_tri)) * 2 * math.pi + rng.uniform(-0.2, 0.2)
        px, py = cx + big_r * math.cos(ang), cy + big_r * math.sin(ang)
        _draw_shape(canvas, "triangle", px, py, tri_r, target_color, angle_rad=ang)

    # Outside triangles
    for k in range(outside_tri):
        ang = (k / max(1, outside_tri)) * 2 * math.pi + 0.5
        rad = big_r + 52.0
        px, py = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
        _draw_shape(canvas, "triangle", px, py, tri_r, target_color, angle_rad=rng.uniform(-0.3, 0.3))

    actual_inside = len(placed_inside)
    prompt = (
        f"How many {target_color.upper()} TRIANGLES are COMPLETELY inside the large blue circle "
        "(do NOT count triangles that touch or cross the blue border, or non-triangle shapes)?\n"
        "Answer with a single integer only."
    )
    task = {
        "schema_version": "1.0",
        "task_id": f"polygon_overlap_{difficulty}_{seed}",
        "archetype": "polygon_overlap",
        "difficulty": difficulty,
        "seed": seed,
        "prompt": prompt,
        "image_path": "image.png",
        "svg_path": "image.svg",
        "ground_truth": {
            "type": "number",
            "value": actual_inside,
            "display": str(actual_inside),
        },
        "grading": {
            "mode": "exact_number",
            "allow_none": False,
            "case_sensitive": False,
            "numeric_tolerance": 0,
        },
        "human_rationale": (
            "Humans cleanly separate strict interior containment from border-crossing "
            "and outside triangles, and distinguish triangles from squares/circles."
        ),
        "agent_traps": [
            {
                "trap_id": "boundary_inclusion_trap",
                "description": "Counting triangles that intersect the circle boundary.",
                "trap_answers": [str(actual_inside + boundary_tri)],
            },
            {
                "trap_id": "all_triangles_trap",
                "description": f"Counting all {target_color} triangles in the image regardless of enclosure.",
                "trap_answers": [str(actual_inside + boundary_tri + outside_tri)],
            },
        ],
        "evaluation": {
            "relatability": "A child or non-technical adult counts the triangles strictly inside the blue circle in seconds.",
            "fundamental_logic": "Tests strict interior boundary containment vs border-crossing shapes.",
            "uniqueness": "Parametric geometry containment instance; verify uniqueness against tasks/ before submission.",
            "reworded_prompts": [
                f"Count only the {target_color} triangles that sit entirely inside the large blue circle without touching its border. Reply with the number only.",
                f"How many {target_color} triangles lie strictly inside the blue circle (exclude any touching the edge, outside it, or non-triangles)? Answer with a single integer only.",
            ],
            "surface_variant_hint": "Vary --seed or --target-color (e.g. green or yellow) to test reproducibility.",
        },
        "metadata": {
            "target_color": target_color,
            "inside_triangles": actual_inside,
            "boundary_triangles": boundary_tri,
            "outside_triangles": outside_tri,
            "inside_other_shapes": len(placed_other),
        },
    }
    return canvas, task


def _write_task_bundle(out_dir: Path, canvas: Canvas, task: Dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / task["image_path"]
    svg_path = out_dir / task["svg_path"]
    canvas.save(str(png_path), str(svg_path))

    with open(out_dir / "task.json", "w", encoding="utf-8") as f:
        json.dump(task, f, indent=2)
        f.write("\n")

    category = task.get("category") or task["archetype"]
    if task.get("archetype") == "jar_buttons" and task.get("metadata", {}).get("mode") == "false_premise":
        correct_answer = task["human_rationale"]
    else:
        correct_answer = f"{task['ground_truth']['display']} — {task['human_rationale']}"

    trap_notes = [
        str(t.get("description", "")).strip()
        for t in task.get("agent_traps", [])
        if str(t.get("description", "")).strip()
    ]
    reasoning_parts = [str(task.get("human_rationale", "")).strip()]
    if trap_notes:
        reasoning_parts.append("Model twist: " + " ".join(trap_notes))
    reasoning_twist = " ".join(p for p in reasoning_parts if p)

    readme = (
        f"![Task Image]({task['image_path']})\n\n"
        f"**Prompt**: {task['prompt']}\n\n"
        f"**Category**: {category}\n\n"
        f"**Correct answer**: {correct_answer}\n\n"
        f"**Explain your reasoning, or the twist the model is likely to miss**: {reasoning_twist}\n"
    )
    with open(out_dir / "README.md", "w", encoding="utf-8") as f:
        f.write(readme)


def generate_single(
    archetype: str,
    difficulty: str,
    seed: int,
    mode: str,
    red_jar: int | None = None,
    target_color: str = "red",
    target_shape: str = "triangle",
) -> Tuple[Canvas, Dict[str, Any]]:
    if archetype == "jar_buttons":
        return generate_jar_buttons(
            difficulty=difficulty,
            seed=seed,
            mode=mode,
            red_jar=red_jar,
            target_color=target_color,
        )
    if archetype == "grid_counting":
        return generate_grid_counting(
            difficulty=difficulty,
            seed=seed,
            target_color=target_color,
            target_shape=target_shape,
        )
    if archetype == "clock_reading":
        return generate_clock_reading(difficulty=difficulty, seed=seed)
    if archetype == "path_connection":
        return generate_path_connection(difficulty=difficulty, seed=seed)
    if archetype == "polygon_overlap":
        return generate_polygon_overlap(difficulty=difficulty, seed=seed, target_color=target_color)
    raise ValueError(f"Unsupported archetype: {archetype}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate HFE visual task bundles.")
    parser.add_argument(
        "--archetype",
        required=True,
        choices=["jar_buttons", "grid_counting", "clock_reading", "path_connection", "polygon_overlap"],
        help="Task archetype to generate.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Output directory (defaults to tasks/<archetype>_<seed>).",
    )
    parser.add_argument("--difficulty", default="medium", choices=DIFFICULTIES, help="Single-task difficulty.")
    parser.add_argument("--gradient", action="store_true", help="Generate easy/medium/hard gradient variants.")
    parser.add_argument("--mode", default="false_premise", choices=["false_premise", "mixed", "null_set"], help="Jar buttons mode.")
    parser.add_argument("--red-jar", type=int, default=None, help="1-based jar index holding red buttons in false_premise mode (default: 2).")
    parser.add_argument(
        "--target-color",
        default="red",
        choices=["red", "blue", "green", "yellow", "purple"],
        help="Target color for color-filtered archetypes (default: red).",
    )
    parser.add_argument(
        "--target-shape",
        default="triangle",
        choices=["triangle", "circle", "square"],
        help="Target shape for grid_counting (default: triangle).",
    )
    parser.add_argument(
        "--repro-variant",
        action="store_true",
        help="Also generate a surface_variant/ subfolder with modified seed/color for reproducibility testing.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed.")
    args = parser.parse_args()

    out_root = Path(args.output_dir) if args.output_dir else Path("tasks") / f"{args.archetype}_{args.seed}"
    if args.gradient:
        out_root.mkdir(parents=True, exist_ok=True)
        tiers = []
        for idx, diff in enumerate(DIFFICULTIES):
            tier_seed = args.seed + idx * 101
            canvas, task = generate_single(
                args.archetype,
                diff,
                tier_seed,
                args.mode,
                red_jar=args.red_jar,
                target_color=args.target_color,
                target_shape=args.target_shape,
            )
            _write_task_bundle(out_root / diff, canvas, task)
            tiers.append(
                {
                    "difficulty": diff,
                    "path": diff,
                    "task_id": task["task_id"],
                    "ground_truth": task["ground_truth"]["display"],
                }
            )
        manifest = {
            "schema_version": "1.0",
            "archetype": args.archetype,
            "mode": args.mode if args.archetype == "jar_buttons" else "standard",
            "seed": args.seed,
            "tiers": tiers,
        }
        with open(out_root / "manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
            f.write("\n")
        print(f"Generated gradient bundle at {out_root} ({len(tiers)} tiers)")
    else:
        canvas, task = generate_single(
            args.archetype,
            args.difficulty,
            args.seed,
            args.mode,
            red_jar=args.red_jar,
            target_color=args.target_color,
            target_shape=args.target_shape,
        )
        _write_task_bundle(out_root, canvas, task)
        print(f"Generated task {task['task_id']} at {out_root} (gt={task['ground_truth']['display']})")

        if args.repro_variant:
            alt_color = "green" if args.target_color != "green" else "yellow"
            alt_shape = "square" if args.target_shape != "square" else "circle"
            alt_seed = args.seed + 777
            alt_red_jar = ((args.red_jar or 2) % 5) + 1 if args.archetype == "jar_buttons" else None
            v_canvas, v_task = generate_single(
                args.archetype,
                args.difficulty,
                alt_seed,
                args.mode,
                red_jar=alt_red_jar,
                target_color=alt_color,
                target_shape=alt_shape,
            )
            _write_task_bundle(out_root / "surface_variant", v_canvas, v_task)
            print(f"Generated surface-detail variant at {out_root / 'surface_variant'} (gt={v_task['ground_truth']['display']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
