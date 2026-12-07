#!/usr/bin/env python3
"""Zero-dependency SVG-to-PNG rasterizer and anti-leak linter for HFE tasks.

Supports standard vector SVG primitives (<rect>, <circle>, <ellipse>, <line>,
<polyline>, <polygon>, <text>, and nested <g transform="...">) via renderer.Canvas,
with optional fallback to rsvg-convert / cairosvg for complex <path> SVGs.
"""

from __future__ import annotations

import argparse
import math
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HFE_SCRIPTS = Path(__file__).resolve().parents[2] / "humanity-first-exam" / "scripts"
if str(HFE_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(HFE_SCRIPTS))

from renderer import Canvas, Color, Point  # noqa: E402

NAMED_COLORS: Dict[str, Color] = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "red": (220, 38, 38),
    "crimson": (220, 38, 38),
    "blue": (37, 99, 235),
    "green": (22, 163, 74),
    "yellow": (234, 179, 8),
    "gold": (234, 179, 8),
    "orange": (249, 115, 22),
    "purple": (147, 51, 234),
    "gray": (100, 116, 139),
    "grey": (100, 116, 139),
    "slate": (71, 85, 105),
    "navy": (30, 58, 138),
    "teal": (13, 148, 136),
    "pink": (236, 72, 153),
}

SUSPICIOUS_ID_RE = re.compile(r"(answer|solution|correct|truth|target|win|leak|count_\d+)", re.IGNORECASE)


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _parse_num(val: Optional[str], default: float = 0.0) -> float:
    if val is None:
        return default
    cleaned = re.sub(r"(px|pt|em|%)$", "", val.strip())
    try:
        return float(cleaned)
    except ValueError:
        return default


def _parse_color(val: Optional[str]) -> Optional[Color]:
    if not val:
        return None
    s = val.strip().lower()
    if s in ("none", "transparent"):
        return None
    if s in NAMED_COLORS:
        return NAMED_COLORS[s]
    if s.startswith("#"):
        h = s[1:]
        if len(h) == 3:
            return (int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16))
        if len(h) >= 6:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    m = re.match(r"rgb\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", s)
    if m:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def _parse_style(style_attr: Optional[str]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not style_attr:
        return out
    for part in style_attr.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def _get_attr(elem: ET.Element, style: Dict[str, str], name: str, default: Optional[str] = None) -> Optional[str]:
    if name in elem.attrib:
        return elem.attrib[name]
    if name in style:
        return style[name]
    return default


# 2D affine matrix stored as (a, b, c, d, e, f) representing:
# x' = a*x + c*y + e, y' = b*x + d*y + f
Mat = Tuple[float, float, float, float, float, float]


def _mat_mul(m1: Mat, m2: Mat) -> Mat:
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (
        a1 * a2 + c1 * b2,
        b1 * a2 + d1 * b2,
        a1 * c2 + c1 * d2,
        b1 * c2 + d1 * d2,
        a1 * e2 + c1 * f2 + e1,
        b1 * e2 + d1 * f2 + f1,
    )


def _apply_mat(m: Mat, x: float, y: float) -> Point:
    a, b, c, d, e, f = m
    return (a * x + c * y + e, b * x + d * y + f)


def _parse_transform(attr: Optional[str]) -> Mat:
    mat: Mat = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    if not attr:
        return mat
    for fn, args_str in re.findall(r"(\w+)\s*\(([^)]*)\)", attr):
        nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", args_str)]
        fn_l = fn.lower()
        step: Mat = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
        if fn_l == "translate" and len(nums) >= 1:
            tx = nums[0]
            ty = nums[1] if len(nums) > 1 else 0.0
            step = (1.0, 0.0, 0.0, 1.0, tx, ty)
        elif fn_l == "scale" and len(nums) >= 1:
            sx = nums[0]
            sy = nums[1] if len(nums) > 1 else sx
            step = (sx, 0.0, 0.0, sy, 0.0, 0.0)
        elif fn_l == "rotate" and len(nums) >= 1:
            ang = math.radians(nums[0])
            cos_a, sin_a = math.cos(ang), math.sin(ang)
            if len(nums) >= 3:
                cx, cy = nums[1], nums[2]
                t1: Mat = (1.0, 0.0, 0.0, 1.0, cx, cy)
                rot: Mat = (cos_a, sin_a, -sin_a, cos_a, 0.0, 0.0)
                t2: Mat = (1.0, 0.0, 0.0, 1.0, -cx, -cy)
                step = _mat_mul(_mat_mul(t1, rot), t2)
            else:
                step = (cos_a, sin_a, -sin_a, cos_a, 0.0, 0.0)
        mat = _mat_mul(mat, step)
    return mat


def lint_svg_for_leaks(svg_text: str) -> List[str]:
    """Check an SVG file for potential answer leaks or hidden hints."""
    warnings: List[str] = []
    if "<!--" in svg_text:
        warnings.append("SVG contains XML comments; remove comments to prevent answer leaks.")
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        return [f"Malformed SVG XML: {exc}"]

    for elem in root.iter():
        tag = _strip_ns(elem.tag).lower()
        if tag in ("title", "desc", "metadata"):
            warnings.append(f"SVG contains <{tag}> element; remove descriptive metadata to avoid leaks.")
        for attr_name in ("id", "class"):
            val = elem.attrib.get(attr_name, "")
            if SUSPICIOUS_ID_RE.search(val):
                warnings.append(f"Suspicious {attr_name}='{val}' may leak task semantics.")
        for k in elem.attrib:
            if k.lower().startswith("data-"):
                warnings.append(f"Custom attribute '{k}' present on <{tag}>; remove data-* attributes.")
    return warnings


def _render_element(canvas: Canvas, elem: ET.Element, parent_mat: Mat) -> None:
    tag = _strip_ns(elem.tag).lower()
    mat = _mat_mul(parent_mat, _parse_transform(elem.attrib.get("transform")))
    if tag in ("svg", "g"):
        for child in elem:
            _render_element(canvas, child, mat)
        return

    style = _parse_style(elem.attrib.get("style"))
    fill = _parse_color(_get_attr(elem, style, "fill", "black" if tag != "line" and tag != "polyline" else "none"))
    stroke = _parse_color(_get_attr(elem, style, "stroke", "none"))
    sw = _parse_num(_get_attr(elem, style, "stroke-width", "1.5"), 1.5)
    fill_alpha = _parse_num(_get_attr(elem, style, "fill-opacity", "1.0"), 1.0)
    opacity = _parse_num(_get_attr(elem, style, "opacity", "1.0"), 1.0)
    fill_alpha *= opacity
    scale_approx = math.hypot(mat[0], mat[1])

    if tag == "rect":
        x = _parse_num(elem.attrib.get("x"), 0.0)
        y = _parse_num(elem.attrib.get("y"), 0.0)
        w = _parse_num(elem.attrib.get("width"), 0.0)
        h = _parse_num(elem.attrib.get("height"), 0.0)
        rx = _parse_num(elem.attrib.get("rx"), 0.0)
        is_axis_aligned = abs(mat[1]) < 1e-6 and abs(mat[2]) < 1e-6
        if is_axis_aligned:
            p0 = _apply_mat(mat, x, y)
            p1 = _apply_mat(mat, x + w, y + h)
            canvas.rect(
                min(p0[0], p1[0]),
                min(p0[1], p1[1]),
                abs(p1[0] - p0[0]),
                abs(p1[1] - p0[1]),
                fill=fill,
                stroke=stroke,
                stroke_width=sw * scale_approx,
                rx=rx * scale_approx,
                fill_alpha=fill_alpha,
            )
        else:
            pts = [
                _apply_mat(mat, x, y),
                _apply_mat(mat, x + w, y),
                _apply_mat(mat, x + w, y + h),
                _apply_mat(mat, x, y + h),
            ]
            canvas.polygon(pts, fill=fill, stroke=stroke, stroke_width=sw * scale_approx, fill_alpha=fill_alpha)
    elif tag == "circle":
        cx = _parse_num(elem.attrib.get("cx"), 0.0)
        cy = _parse_num(elem.attrib.get("cy"), 0.0)
        r = _parse_num(elem.attrib.get("r"), 0.0)
        ncx, ncy = _apply_mat(mat, cx, cy)
        canvas.circle(
            ncx,
            ncy,
            r * scale_approx,
            fill=fill,
            stroke=stroke,
            stroke_width=sw * scale_approx,
            fill_alpha=fill_alpha,
        )
    elif tag == "ellipse":
        cx = _parse_num(elem.attrib.get("cx"), 0.0)
        cy = _parse_num(elem.attrib.get("cy"), 0.0)
        rx = _parse_num(elem.attrib.get("rx"), 0.0)
        ry = _parse_num(elem.attrib.get("ry"), 0.0)
        pts = [
            _apply_mat(mat, cx + rx * math.cos(2 * math.pi * i / 36), cy + ry * math.sin(2 * math.pi * i / 36))
            for i in range(36)
        ]
        canvas.polygon(pts, fill=fill, stroke=stroke, stroke_width=sw * scale_approx, fill_alpha=fill_alpha)
    elif tag == "line":
        x1 = _parse_num(elem.attrib.get("x1"), 0.0)
        y1 = _parse_num(elem.attrib.get("y1"), 0.0)
        x2 = _parse_num(elem.attrib.get("x2"), 0.0)
        y2 = _parse_num(elem.attrib.get("y2"), 0.0)
        p1 = _apply_mat(mat, x1, y1)
        p2 = _apply_mat(mat, x2, y2)
        if stroke is not None:
            canvas.line(p1[0], p1[1], p2[0], p2[1], stroke=stroke, stroke_width=sw * scale_approx)
    elif tag in ("polyline", "polygon"):
        raw_pts = elem.attrib.get("points", "")
        nums = [float(v) for v in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", raw_pts)]
        pts = [_apply_mat(mat, nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
        if tag == "polyline":
            if stroke is not None:
                canvas.polyline(pts, stroke=stroke, stroke_width=sw * scale_approx)
        else:
            canvas.polygon(pts, fill=fill, stroke=stroke, stroke_width=sw * scale_approx, fill_alpha=fill_alpha)
    elif tag == "text":
        x = _parse_num(elem.attrib.get("x"), 0.0)
        y = _parse_num(elem.attrib.get("y"), 0.0)
        px, py = _apply_mat(mat, x, y)
        size = _parse_num(_get_attr(elem, style, "font-size", "20"), 20.0) * scale_approx
        anchor = _get_attr(elem, style, "text-anchor", "start") or "start"
        text_col = fill if fill is not None else (15, 23, 42)
        label = "".join(elem.itertext()).strip()
        if label:
            canvas.text(px, py, label, size=size, color=text_col, anchor=anchor)


def render_svg_to_png(svg_path: Path, png_path: Path, lint: bool = False) -> Dict[str, object]:
    """Rasterize an SVG file to PNG and optionally return anti-leak lint warnings."""
    svg_text = svg_path.read_text(encoding="utf-8")
    warnings = lint_svg_for_leaks(svg_text) if lint else []

    root = ET.fromstring(svg_text)
    has_path = any(_strip_ns(e.tag).lower() == "path" for e in root.iter())
    if has_path and shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", str(svg_path), "-o", str(png_path)], check=True)
        return {"renderer": "rsvg-convert", "warnings": warnings}

    vb = root.attrib.get("viewBox")
    width = _parse_num(root.attrib.get("width"), 0.0)
    height = _parse_num(root.attrib.get("height"), 0.0)
    if (width <= 0 or height <= 0) and vb:
        parts = [float(x) for x in vb.replace(",", " ").split()]
        if len(parts) == 4:
            width, height = parts[2], parts[3]
    width_i = max(1, int(round(width or 800)))
    height_i = max(1, int(round(height or 600)))

    canvas = Canvas(width_i, height_i, bg=(255, 255, 255))
    _render_element(canvas, root, (1.0, 0.0, 0.0, 1.0, 0.0, 0.0))
    png_path.parent.mkdir(parents=True, exist_ok=True)
    png_path.write_bytes(canvas.to_png_bytes())
    return {"renderer": "pure-python", "width": width_i, "height": height_i, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(description="Render an SVG visual puzzle to PNG and lint for leaks.")
    parser.add_argument("svg_path", help="Input SVG file path.")
    parser.add_argument("png_path", help="Output PNG file path.")
    parser.add_argument("--lint", action="store_true", help="Warn on comments/metadata/leaky IDs.")
    args = parser.parse_args()

    res = render_svg_to_png(Path(args.svg_path), Path(args.png_path), lint=args.lint)
    for w in res["warnings"]:  # type: ignore[index]
        print(f"LINT WARNING: {w}", file=sys.stderr)
    print(f"Rendered {args.png_path} using {res['renderer']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
