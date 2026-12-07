#!/usr/bin/env python3
"""Zero-dependency Stdio MCP Server exposing Humanity's First Exam (HFE) tools."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[3]
HFE_SCRIPTS = REPO_ROOT / ".agents" / "skills" / "humanity-first-exam" / "scripts"
SVG_SCRIPTS = REPO_ROOT / ".agents" / "skills" / "svg-visual-designer" / "scripts"

for p in (str(HFE_SCRIPTS), str(SVG_SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import generate_task  # noqa: E402
import grade_task  # noqa: E402
import svg_to_png  # noqa: E402
import validate_task  # noqa: E402

TOOLS: List[Dict[str, Any]] = [
    {
        "name": "list_hfe_archetypes",
        "description": "List supported programmatic HFE visual task archetypes and difficulty tiers.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "generate_hfe_task",
        "description": "Generate an HFE task bundle (PNG + SVG + task.json) or Easy/Medium/Hard gradient.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "archetype": {
                    "type": "string",
                    "enum": [
                        "jar_buttons",
                        "grid_counting",
                        "clock_reading",
                        "path_connection",
                        "polygon_overlap",
                    ],
                },
                "output_dir": {"type": "string"},
                "difficulty": {"type": "string", "enum": ["easy", "medium", "hard"], "default": "medium"},
                "gradient": {"type": "boolean", "default": False},
                "mode": {"type": "string", "enum": ["mixed", "null_set"], "default": "mixed"},
                "seed": {"type": "integer", "default": 42},
            },
            "required": ["archetype", "output_dir"],
        },
    },
    {
        "name": "render_svg_to_png",
        "description": "Rasterize an SVG puzzle to PNG and optionally lint for answer leaks.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "svg_path": {"type": "string"},
                "png_path": {"type": "string"},
                "lint": {"type": "boolean", "default": True},
            },
            "required": ["svg_path", "png_path"],
        },
    },
    {
        "name": "validate_hfe_task",
        "description": "Validate an HFE task directory or gradient manifest for schema and anti-ambiguity rules.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    {
        "name": "grade_hfe_prediction",
        "description": "Grade an agent prediction against an HFE task bundle and report triggered traps.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "prediction": {"type": "string"},
            },
            "required": ["path", "prediction"],
        },
    },
]


def _resolve_workspace_path(raw: str) -> Path:
    p = Path(raw)
    return p if p.is_absolute() else (REPO_ROOT / p)


def _handle_tool_call(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    if name == "list_hfe_archetypes":
        return {
            "archetypes": [
                {"name": "jar_buttons", "modes": ["mixed", "null_set"], "trap": "salience_bias / total_count"},
                {"name": "grid_counting", "modes": ["standard"], "trap": "conjunction_crowding"},
                {"name": "clock_reading", "modes": ["standard"], "trap": "prior_hallucination"},
                {"name": "path_connection", "modes": ["standard"], "trap": "crossing_path_swap"},
                {"name": "polygon_overlap", "modes": ["standard"], "trap": "boundary_inclusion"},
            ],
            "difficulties": list(generate_task.DIFFICULTIES),
        }

    if name == "generate_hfe_task":
        arch = args["archetype"]
        out_root = _resolve_workspace_path(args["output_dir"])
        diff = args.get("difficulty", "medium")
        gradient = bool(args.get("gradient", False))
        mode = args.get("mode", "mixed")
        seed = int(args.get("seed", 42))

        if gradient:
            out_root.mkdir(parents=True, exist_ok=True)
            tiers = []
            for idx, d in enumerate(generate_task.DIFFICULTIES):
                canvas, task = generate_task.generate_single(arch, d, seed + idx * 101, mode)
                generate_task._write_task_bundle(out_root / d, canvas, task)
                tiers.append(
                    {
                        "difficulty": d,
                        "path": d,
                        "task_id": task["task_id"],
                        "ground_truth": task["ground_truth"]["display"],
                    }
                )
            manifest = {
                "schema_version": "1.0",
                "archetype": arch,
                "mode": mode if arch == "jar_buttons" else "standard",
                "seed": seed,
                "tiers": tiers,
            }
            (out_root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            return {"status": "ok", "output_dir": str(out_root), "tiers": tiers}

        canvas, task = generate_task.generate_single(arch, diff, seed, mode)
        generate_task._write_task_bundle(out_root, canvas, task)
        return {
            "status": "ok",
            "output_dir": str(out_root),
            "task_id": task["task_id"],
            "ground_truth": task["ground_truth"]["display"],
        }

    if name == "render_svg_to_png":
        svg_p = _resolve_workspace_path(args["svg_path"])
        png_p = _resolve_workspace_path(args["png_path"])
        lint = bool(args.get("lint", True))
        return svg_to_png.render_svg_to_png(svg_p, png_p, lint=lint)

    if name == "validate_hfe_task":
        target = _resolve_workspace_path(args["path"])
        ok, errors = validate_task.validate_bundle(target)
        return {"valid": ok, "errors": errors, "path": str(target)}

    if name == "grade_hfe_prediction":
        target = _resolve_workspace_path(args["path"])
        return grade_task.grade_path(target, args["prediction"], None)

    raise ValueError(f"Unknown tool: {name}")


def process_request(req: Dict[str, Any]) -> Dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "hfe-toolkit", "version": "1.0.0"},
        }
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments") or {}
        try:
            payload = _handle_tool_call(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    if req_id is None:
        return None
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    for line in sys.stdin:
        text = line.strip()
        if not text:
            continue
        try:
            req = json.loads(text)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue

        resp = process_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
