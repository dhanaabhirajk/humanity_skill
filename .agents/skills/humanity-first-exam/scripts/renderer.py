"""Zero-dependency SVG + anti-aliased PNG canvas renderer for HFE tasks.

Produces crisp vector SVGs and deterministic RGBA->RGB PNGs using only the Python
standard library (`math`, `struct`, `zlib`), so task generation works in any
sandboxed or offline environment.
"""

from __future__ import annotations

import math
import struct
import zlib
from html import escape
from typing import Iterable, List, Sequence, Tuple

Color = Tuple[int, int, int]
Point = Tuple[float, float]


def _hex(c: Color) -> str:
    return f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}"


# Clean 5x7 stroke-segment font defined on a 0..4 x 0..6 grid for crisp
# vector rendering in both PNG and SVG.
_GLYPHS: dict[str, List[Tuple[Point, Point]]] = {
    "0": [((0.5, 0), (3.5, 0)), ((3.5, 0), (4, 1)), ((4, 1), (4, 5)), ((4, 5), (3.5, 6)),
          ((3.5, 6), (0.5, 6)), ((0.5, 6), (0, 5)), ((0, 5), (0, 1)), ((0, 1), (0.5, 0)),
          ((0.5, 5.2), (3.5, 0.8))],
    "1": [((1, 1.5), (2.2, 0)), ((2.2, 0), (2.2, 6)), ((0.8, 6), (3.6, 6))],
    "2": [((0.3, 1.2), (1.0, 0)), ((1.0, 0), (3.2, 0)), ((3.2, 0), (4, 1.2)),
          ((4, 1.2), (3.6, 2.6)), ((3.6, 2.6), (0, 6)), ((0, 6), (4, 6))],
    "3": [((0.3, 0.8), (1.0, 0)), ((1.0, 0), (3.2, 0)), ((3.2, 0), (4, 1.2)),
          ((4, 1.2), (3.0, 2.8)), ((1.4, 2.8), (3.0, 2.8)), ((3.0, 2.8), (4, 4.4)),
          ((4, 4.4), (3.2, 6)), ((3.2, 6), (1.0, 6)), ((1.0, 6), (0.3, 5.2))],
    "4": [((3.2, 6), (3.2, 0)), ((3.2, 0), (0, 4.2)), ((0, 4.2), (4, 4.2))],
    "5": [((3.8, 0), (0.4, 0)), ((0.4, 0), (0.2, 2.6)), ((0.2, 2.6), (3.2, 2.6)),
          ((3.2, 2.6), (4, 4.0)), ((4, 4.0), (3.2, 6)), ((3.2, 6), (0.8, 6)),
          ((0.8, 6), (0.2, 5.2))],
    "6": [((3.5, 0.5), (2.8, 0)), ((2.8, 0), (1.0, 0)), ((1.0, 0), (0, 1.5)),
          ((0, 1.5), (0, 4.8)), ((0, 4.8), (0.8, 6)), ((0.8, 6), (3.2, 6)),
          ((3.2, 6), (4, 4.8)), ((4, 4.8), (4, 3.6)), ((4, 3.6), (3.2, 2.8)),
          ((3.2, 2.8), (0.2, 2.8))],
    "7": [((0, 0), (4, 0)), ((4, 0), (1.6, 6))],
    "8": [((0.8, 0), (3.2, 0)), ((3.2, 0), (3.8, 1.2)), ((3.8, 1.2), (3.2, 2.8)),
          ((3.2, 2.8), (0.8, 2.8)), ((0.8, 2.8), (0.2, 1.2)), ((0.2, 1.2), (0.8, 0)),
          ((0.8, 2.8), (0, 4.4)), ((0, 4.4), (0.8, 6)), ((0.8, 6), (3.2, 6)),
          ((3.2, 6), (4, 4.4)), ((4, 4.4), (3.2, 2.8))],
    "9": [((0.5, 5.5), (1.2, 6)), ((1.2, 6), (3.0, 6)), ((3.0, 6), (4, 4.5)),
          ((4, 4.5), (4, 1.2)), ((4, 1.2), (3.2, 0)), ((3.2, 0), (0.8, 0)),
          ((0.8, 0), (0, 1.2)), ((0, 1.2), (0, 2.4)), ((0, 2.4), (0.8, 3.2)),
          ((0.8, 3.2), (3.8, 3.2))],
    "A": [((0, 6), (2, 0)), ((2, 0), (4, 6)), ((0.7, 4), (3.3, 4))],
    "B": [((0, 6), (0, 0)), ((0, 0), (3.0, 0)), ((3.0, 0), (3.8, 1.2)),
          ((3.8, 1.2), (3.0, 2.8)), ((0, 2.8), (3.0, 2.8)), ((3.0, 2.8), (4, 4.4)),
          ((4, 4.4), (3.0, 6)), ((3.0, 6), (0, 6))],
    "C": [((3.8, 1), (3.0, 0)), ((3.0, 0), (1.0, 0)), ((1.0, 0), (0, 1.2)),
          ((0, 1.2), (0, 4.8)), ((0, 4.8), (1.0, 6)), ((1.0, 6), (3.0, 6)),
          ((3.0, 6), (3.8, 5))],
    "D": [((0, 6), (0, 0)), ((0, 0), (2.6, 0)), ((2.6, 0), (4, 1.5)),
          ((4, 1.5), (4, 4.5)), ((4, 4.5), (2.6, 6)), ((2.6, 6), (0, 6))],
    "E": [((3.8, 0), (0, 0)), ((0, 0), (0, 6)), ((0, 6), (3.8, 6)), ((0, 3), (2.8, 3))],
    "F": [((3.8, 0), (0, 0)), ((0, 0), (0, 6)), ((0, 3), (2.8, 3))],
    "G": [((3.8, 1), (3.0, 0)), ((3.0, 0), (1.0, 0)), ((1.0, 0), (0, 1.2)),
          ((0, 1.2), (0, 4.8)), ((0, 4.8), (1.0, 6)), ((1.0, 6), (3.2, 6)),
          ((3.2, 6), (4, 5)), ((4, 5), (4, 3.2)), ((4, 3.2), (2.2, 3.2))],
    "H": [((0, 0), (0, 6)), ((4, 0), (4, 6)), ((0, 3), (4, 3))],
    "I": [((0.8, 0), (3.2, 0)), ((2, 0), (2, 6)), ((0.8, 6), (3.2, 6))],
    "J": [((1.0, 0), (3.5, 0)), ((2.8, 0), (2.8, 5)), ((2.8, 5), (2.0, 6)),
          ((2.0, 6), (0.8, 6)), ((0.8, 6), (0, 5))],
    "K": [((0, 0), (0, 6)), ((3.8, 0), (0, 3.2)), ((1.2, 2.2), (4, 6))],
    "L": [((0, 0), (0, 6)), ((0, 6), (3.8, 6))],
    "M": [((0, 6), (0, 0)), ((0, 0), (2, 3.2)), ((2, 3.2), (4, 0)), ((4, 0), (4, 6))],
    "N": [((0, 6), (0, 0)), ((0, 0), (4, 6)), ((4, 6), (4, 0))],
    "O": [((1, 0), (3, 0)), ((3, 0), (4, 1.2)), ((4, 1.2), (4, 4.8)),
          ((4, 4.8), (3, 6)), ((3, 6), (1, 6)), ((1, 6), (0, 4.8)),
          ((0, 4.8), (0, 1.2)), ((0, 1.2), (1, 0))],
    "P": [((0, 6), (0, 0)), ((0, 0), (3.0, 0)), ((3.0, 0), (4, 1.2)),
          ((4, 1.2), (4, 2.2)), ((4, 2.2), (3.0, 3.2)), ((3.0, 3.2), (0, 3.2))],
    "Q": [((1, 0), (3, 0)), ((3, 0), (4, 1.2)), ((4, 1.2), (4, 4.8)),
          ((4, 4.8), (3, 6)), ((3, 6), (1, 6)), ((1, 6), (0, 4.8)),
          ((0, 4.8), (0, 1.2)), ((0, 1.2), (1, 0)), ((2.4, 4.2), (4.2, 6.2))],
    "R": [((0, 6), (0, 0)), ((0, 0), (3.0, 0)), ((3.0, 0), (4, 1.2)),
          ((4, 1.2), (4, 2.2)), ((4, 2.2), (3.0, 3.2)), ((3.0, 3.2), (0, 3.2)),
          ((2.0, 3.2), (4, 6))],
    "S": [((3.6, 0.8), (3.0, 0)), ((3.0, 0), (1.0, 0)), ((1.0, 0), (0.2, 1.2)),
          ((0.2, 1.2), (1.0, 2.8)), ((1.0, 2.8), (3.0, 3.2)), ((3.0, 3.2), (3.8, 4.6)),
          ((3.8, 4.6), (3.0, 6)), ((3.0, 6), (1.0, 6)), ((1.0, 6), (0.2, 5.2))],
    "T": [((0, 0), (4, 0)), ((2, 0), (2, 6))],
    "U": [((0, 0), (0, 4.8)), ((0, 4.8), (1.0, 6)), ((1.0, 6), (3.0, 6)),
          ((3.0, 6), (4, 4.8)), ((4, 4.8), (4, 0))],
    "V": [((0, 0), (2, 6)), ((2, 6), (4, 0))],
    "W": [((0, 0), (0.8, 6)), ((0.8, 6), (2, 2.8)), ((2, 2.8), (3.2, 6)), ((3.2, 6), (4, 0))],
    "X": [((0, 0), (4, 6)), ((4, 0), (0, 6))],
    "Y": [((0, 0), (2, 3.0)), ((4, 0), (2, 3.0)), ((2, 3.0), (2, 6))],
    "Z": [((0, 0), (4, 0)), ((4, 0), (0, 6)), ((0, 6), (4, 6))],
    ":": [((1.8, 1.6), (2.2, 1.6)), ((1.8, 4.4), (2.2, 4.4))],
    "-": [((0.6, 3.0), (3.4, 3.0))],
    "#": [((1.2, 0.4), (0.8, 5.6)), ((3.2, 0.4), (2.8, 5.6)),
          ((0.2, 2.0), (3.8, 2.0)), ((0.2, 4.0), (3.8, 4.0))],
    ".": [((1.8, 5.6), (2.2, 5.6))],
    " ": [],
}


class Canvas:
    """Dual PNG + SVG drawing surface."""

    def __init__(self, width: int, height: int, bg: Color = (248, 250, 252)) -> None:
        self.width = width
        self.height = height
        self.bg = bg
        row = bytes(bg) * width
        self.pixels = bytearray(row * height)
        self.svg_elements: List[str] = [
            f'<rect width="{width}" height="{height}" fill="{_hex(bg)}"/>'
        ]

    def _blend_pixel(self, x: int, y: int, color: Color, alpha: float) -> None:
        if x < 0 or x >= self.width or y < 0 or y >= self.height or alpha <= 0.0:
            return
        idx = (y * self.width + x) * 3
        if alpha >= 0.999:
            self.pixels[idx] = color[0]
            self.pixels[idx + 1] = color[1]
            self.pixels[idx + 2] = color[2]
            return
        inv = 1.0 - alpha
        self.pixels[idx] = int(self.pixels[idx] * inv + color[0] * alpha + 0.5)
        self.pixels[idx + 1] = int(self.pixels[idx + 1] * inv + color[1] * alpha + 0.5)
        self.pixels[idx + 2] = int(self.pixels[idx + 2] * inv + color[2] * alpha + 0.5)

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: Color | None = None,
        stroke: Color | None = None,
        stroke_width: float = 2.0,
        rx: float = 0.0,
        fill_alpha: float = 1.0,
    ) -> None:
        rx = min(rx, w / 2.0, h / 2.0)
        svg_fill = _hex(fill) if fill is not None else "none"
        svg_stroke = _hex(stroke) if stroke is not None else "none"
        extra = f' fill-opacity="{fill_alpha:.2f}"' if fill is not None and fill_alpha < 1.0 else ""
        self.svg_elements.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'rx="{rx:.2f}" fill="{svg_fill}"{extra} stroke="{svg_stroke}" '
            f'stroke-width="{stroke_width:.2f}"/>'
        )
        pad = int(math.ceil(stroke_width)) + 2
        x0 = max(0, int(math.floor(x)) - pad)
        y0 = max(0, int(math.floor(y)) - pad)
        x1 = min(self.width - 1, int(math.ceil(x + w)) + pad)
        y1 = min(self.height - 1, int(math.ceil(y + h)) + pad)
        cx, cy = x + w / 2.0, y + h / 2.0
        hx, hy = w / 2.0 - rx, h / 2.0 - rx
        half_sw = stroke_width / 2.0

        for py in range(y0, y1 + 1):
            dy = abs(py + 0.5 - cy) - hy
            dy_c = max(dy, 0.0)
            for px in range(x0, x1 + 1):
                dx = abs(px + 0.5 - cx) - hx
                dx_c = max(dx, 0.0)
                dist = math.hypot(dx_c, dy_c) + min(max(dx, dy), 0.0) - rx
                if fill is not None:
                    a_fill = max(0.0, min(1.0, 0.5 - dist)) * fill_alpha
                    if a_fill > 0.0:
                        self._blend_pixel(px, py, fill, a_fill)
                if stroke is not None and stroke_width > 0.0:
                    a_stroke = max(0.0, min(1.0, half_sw + 0.5 - abs(dist)))
                    if a_stroke > 0.0:
                        self._blend_pixel(px, py, stroke, a_stroke)

    def circle(
        self,
        cx: float,
        cy: float,
        r: float,
        fill: Color | None = None,
        stroke: Color | None = None,
        stroke_width: float = 2.0,
        fill_alpha: float = 1.0,
    ) -> None:
        svg_fill = _hex(fill) if fill is not None else "none"
        svg_stroke = _hex(stroke) if stroke is not None else "none"
        extra = f' fill-opacity="{fill_alpha:.2f}"' if fill is not None and fill_alpha < 1.0 else ""
        self.svg_elements.append(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" '
            f'fill="{svg_fill}"{extra} stroke="{svg_stroke}" '
            f'stroke-width="{stroke_width:.2f}"/>'
        )
        pad = int(math.ceil(r + stroke_width)) + 2
        x0 = max(0, int(math.floor(cx)) - pad)
        y0 = max(0, int(math.floor(cy)) - pad)
        x1 = min(self.width - 1, int(math.ceil(cx)) + pad)
        y1 = min(self.height - 1, int(math.ceil(cy)) + pad)
        half_sw = stroke_width / 2.0

        for py in range(y0, y1 + 1):
            dy = py + 0.5 - cy
            for px in range(x0, x1 + 1):
                dx = px + 0.5 - cx
                dist = math.hypot(dx, dy) - r
                if fill is not None:
                    a_fill = max(0.0, min(1.0, 0.5 - dist)) * fill_alpha
                    if a_fill > 0.0:
                        self._blend_pixel(px, py, fill, a_fill)
                if stroke is not None and stroke_width > 0.0:
                    a_stroke = max(0.0, min(1.0, half_sw + 0.5 - abs(dist)))
                    if a_stroke > 0.0:
                        self._blend_pixel(px, py, stroke, a_stroke)

    def _draw_segment_png(
        self, x1: float, y1: float, x2: float, y2: float, color: Color, width: float
    ) -> None:
        half_w = width / 2.0
        pad = int(math.ceil(half_w)) + 2
        min_x = max(0, int(math.floor(min(x1, x2))) - pad)
        max_x = min(self.width - 1, int(math.ceil(max(x1, x2))) + pad)
        min_y = max(0, int(math.floor(min(y1, y2))) - pad)
        max_y = min(self.height - 1, int(math.ceil(max(y1, y2))) + pad)
        vx, vy = x2 - x1, y2 - y1
        seg_len_sq = vx * vx + vy * vy

        for py in range(min_y, max_y + 1):
            py_c = py + 0.5
            for px in range(min_x, max_x + 1):
                px_c = px + 0.5
                if seg_len_sq <= 1e-6:
                    d = math.hypot(px_c - x1, py_c - y1)
                else:
                    t = max(0.0, min(1.0, ((px_c - x1) * vx + (py_c - y1) * vy) / seg_len_sq))
                    proj_x = x1 + t * vx
                    proj_y = y1 + t * vy
                    d = math.hypot(px_c - proj_x, py_c - proj_y)
                alpha = max(0.0, min(1.0, half_w + 0.5 - d))
                if alpha > 0.0:
                    self._blend_pixel(px, py, color, alpha)

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        stroke: Color = (30, 41, 59),
        stroke_width: float = 2.0,
    ) -> None:
        self.svg_elements.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{_hex(stroke)}" stroke-width="{stroke_width:.2f}" stroke-linecap="round"/>'
        )
        self._draw_segment_png(x1, y1, x2, y2, stroke, stroke_width)

    def polyline(
        self,
        points: Sequence[Point],
        stroke: Color = (30, 41, 59),
        stroke_width: float = 2.0,
    ) -> None:
        if len(points) < 2:
            return
        pts_str = " ".join(f"{p[0]:.2f},{p[1]:.2f}" for p in points)
        self.svg_elements.append(
            f'<polyline points="{pts_str}" fill="none" stroke="{_hex(stroke)}" '
            f'stroke-width="{stroke_width:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        for p1, p2 in zip(points, points[1:]):
            self._draw_segment_png(p1[0], p1[1], p2[0], p2[1], stroke, stroke_width)

    def polygon(
        self,
        points: Sequence[Point],
        fill: Color | None = None,
        stroke: Color | None = None,
        stroke_width: float = 2.0,
        fill_alpha: float = 1.0,
    ) -> None:
        if len(points) < 3:
            return
        pts_str = " ".join(f"{p[0]:.2f},{p[1]:.2f}" for p in points)
        svg_fill = _hex(fill) if fill is not None else "none"
        svg_stroke = _hex(stroke) if stroke is not None else "none"
        extra = f' fill-opacity="{fill_alpha:.2f}"' if fill is not None and fill_alpha < 1.0 else ""
        self.svg_elements.append(
            f'<polygon points="{pts_str}" fill="{svg_fill}"{extra} '
            f'stroke="{svg_stroke}" stroke-width="{stroke_width:.2f}" stroke-linejoin="round"/>'
        )
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        pad = int(math.ceil(stroke_width)) + 2
        x0 = max(0, int(math.floor(min(xs))) - pad)
        x1 = min(self.width - 1, int(math.ceil(max(xs))) + pad)
        y0 = max(0, int(math.floor(min(ys))) - pad)
        y1 = min(self.height - 1, int(math.ceil(max(ys))) + pad)
        edges = list(zip(points, list(points[1:]) + [points[0]]))
        half_sw = stroke_width / 2.0

        for py in range(y0, y1 + 1):
            py_c = py + 0.5
            for px in range(x0, x1 + 1):
                px_c = px + 0.5
                inside = False
                min_d = 1e9
                for (ax, ay), (bx, by) in edges:
                    if (ay > py_c) != (by > py_c):
                        x_int = ax + (py_c - ay) * (bx - ax) / (by - ay)
                        if px_c < x_int:
                            inside = not inside
                    vx, vy = bx - ax, by - ay
                    len_sq = vx * vx + vy * vy
                    if len_sq > 1e-6:
                        t = max(0.0, min(1.0, ((px_c - ax) * vx + (py_c - ay) * vy) / len_sq))
                        d = math.hypot(px_c - (ax + t * vx), py_c - (ay + t * vy))
                    else:
                        d = math.hypot(px_c - ax, py_c - ay)
                    if d < min_d:
                        min_d = d
                signed_d = -min_d if inside else min_d
                if fill is not None:
                    a_fill = max(0.0, min(1.0, 0.5 - signed_d)) * fill_alpha
                    if a_fill > 0.0:
                        self._blend_pixel(px, py, fill, a_fill)
                if stroke is not None and stroke_width > 0.0:
                    a_stroke = max(0.0, min(1.0, half_sw + 0.5 - abs(signed_d)))
                    if a_stroke > 0.0:
                        self._blend_pixel(px, py, stroke, a_stroke)

    def text(
        self,
        x: float,
        y: float,
        label: str,
        size: float = 20.0,
        color: Color = (15, 23, 42),
        anchor: str = "middle",
        stroke_width: float | None = None,
    ) -> None:
        text_upper = label.upper()
        glyph_h = size
        glyph_w = size * (4.0 / 6.0)
        advance = glyph_w * 1.45
        total_w = max(0.0, len(text_upper) * advance - (advance - glyph_w))
        if anchor == "middle":
            start_x = x - total_w / 2.0
        elif anchor == "end":
            start_x = x - total_w
        else:
            start_x = x
        start_y = y - glyph_h / 2.0
        sw = stroke_width if stroke_width is not None else max(1.8, size * 0.13)

        # Render vector strokes in both PNG and SVG so glyph dimensions stay identical.
        scale_x = glyph_w / 4.0
        scale_y = glyph_h / 6.0
        for idx, ch in enumerate(text_upper):
            gx = start_x + idx * advance
            segs = _GLYPHS.get(ch, [])
            for (sx1, sy1), (sx2, sy2) in segs:
                px1 = gx + sx1 * scale_x
                py1 = start_y + sy1 * scale_y
                px2 = gx + sx2 * scale_x
                py2 = start_y + sy2 * scale_y
                self._draw_segment_png(px1, py1, px2, py2, color, sw)
                self.svg_elements.append(
                    f'<line x1="{px1:.2f}" y1="{py1:.2f}" x2="{px2:.2f}" y2="{py2:.2f}" '
                    f'stroke="{_hex(color)}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
                )

    def to_svg(self) -> str:
        body = "\n  ".join(self.svg_elements)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}">\n'
            f'  {body}\n'
            f'</svg>\n'
        )

    def to_png_bytes(self) -> bytes:
        def _chunk(tag: bytes, data: bytes) -> bytes:
            return (
                struct.pack("!I", len(data))
                + tag
                + data
                + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            )

        ihdr = struct.pack("!IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        stride = self.width * 3
        raw = bytearray((stride + 1) * self.height)
        for row in range(self.height):
            dst = row * (stride + 1)
            src = row * stride
            raw[dst] = 0  # Filter type None
            raw[dst + 1 : dst + 1 + stride] = self.pixels[src : src + stride]
        idat = zlib.compress(bytes(raw), level=6)
        return (
            b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", idat)
            + _chunk(b"IEND", b"")
        )

    def save(self, png_path: str, svg_path: str | None = None) -> None:
        with open(png_path, "wb") as f:
            f.write(self.to_png_bytes())
        if svg_path is not None:
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(self.to_svg())
