"""SVG output: the rendered character grid as an SVG document."""

from __future__ import annotations

import os
from html import escape as html_escape
from typing import Any, Dict, List, Optional, Sequence, Tuple, cast

from phart.rendering.ansi import ansi_to_hex


# Text mode draws with the viewer's font, so these suit the common ones:
# monospace fonts are 0.6 em wide, and the vertical line glyph is at least
# 1.125 em tall in Menlo, DejaVu Sans Mono and Courier New, so rows of that
# height keep lines joined. (Monaco's is 0.85 em: use path mode with it.)
TEXT_CELL_ASPECT = 0.6
TEXT_LINE_HEIGHT = 1.125


def _cell_fill(
    color_canvas: Optional[Sequence[Sequence[Optional[str]]]],
    x: int,
    y: int,
    fg_color: str,
) -> str:
    if color_canvas is not None and y < len(color_canvas) and x < len(color_canvas[y]):
        ansi = color_canvas[y][x]
        parsed = ansi_to_hex(ansi) if ansi else None
        if parsed:
            return parsed
    return fg_color


def svg_document(
    rows: List[str],
    color_canvas: Optional[Sequence[Sequence[Optional[str]]]],
    *,
    cell_px: int = 12,
    font_family: str = "monospace",
    text_mode: str = "text",
    font_path: Optional[str] = None,
    fg_color: str = "#111111",
    bg_color: str = "#ffffff",
    cell_aspect: Optional[float] = None,
    line_height: Optional[float] = None,
) -> str:
    """An SVG document drawing ``rows`` of text on a character grid.

    ``cell_px`` is the font size. Each cell is ``cell_px * cell_aspect`` wide
    and ``cell_px * line_height`` tall, so characters sit as they would in a
    terminal. ``None`` means: in text mode 0.6 and 1.125; in path mode, the
    font's own character width and the height its box-drawing glyphs need
    to join. In text mode, ``cell_aspect=1.0, line_height=1.0`` reproduces
    the square cells phart used before 2.5.0 exactly.
    """
    if text_mode not in ("text", "path"):
        raise ValueError("text_mode must be one of: text, path")

    font: Optional[GlyphFont] = None
    if text_mode == "path":
        font = GlyphFont.load(font_family=font_family, font_path=font_path)
    try:
        if font is not None:
            aspect = cell_aspect if cell_aspect is not None else font.cell_aspect
            height = line_height if line_height is not None else font.line_height
        else:
            aspect = cell_aspect if cell_aspect is not None else TEXT_CELL_ASPECT
            height = line_height if line_height is not None else TEXT_LINE_HEIGHT
        cell_w = cell_px * aspect
        row_h = cell_px * height
        columns = max((len(row) for row in rows), default=0)
        svg_w = _px(columns * cell_w)
        svg_h = _px(len(rows) * row_h)

        lines: List[str] = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            # Path mode places glyphs with <use xlink:href>: SVG 1.1 viewers
            # only know the xlink form, and SVG 2 viewers still accept it.
            '<svg xmlns="http://www.w3.org/2000/svg"'
            + (' xmlns:xlink="http://www.w3.org/1999/xlink"' if font else "")
            + f' width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
            f'  <rect x="0" y="0" width="{svg_w}" height="{svg_h}" '
            f'fill="{html_escape(bg_color)}" />',
        ]
        if font is None:
            # Baseline 0.8 em into a 1 em box centred in the row.
            baseline = (row_h - cell_px) / 2 + cell_px * 0.8
            lines.append(
                "  <g "
                f'font-family="{html_escape(font_family)}" '
                f'font-size="{cell_px}" fill="{html_escape(fg_color)}" '
                'text-anchor="middle" xml:space="preserve">'
            )
            for y, row in enumerate(rows):
                for x, ch in enumerate(row):
                    if ch == " ":
                        continue
                    cx = cell_w / 2 + x * cell_w
                    cy = baseline + y * row_h
                    fill = _cell_fill(color_canvas, x, y, fg_color)
                    lines.append(
                        f'    <text x="{cx:.2f}" y="{cy:.2f}" '
                        f'fill="{html_escape(fill)}">{html_escape(ch)}</text>'
                    )
        else:
            font.append_paths(
                lines,
                rows,
                color_canvas,
                cell_px=cell_px,
                cell_w=cell_w,
                row_h=row_h,
                fg_color=fg_color,
            )
        lines.append("  </g>")
        lines.append("</svg>")
        return "\n".join(lines) + "\n"
    finally:
        if font is not None:
            font.close()


def _px(value: float) -> str:
    """A pixel size without a trailing '.0' (12.0 -> '12', 9.6 -> '9.6')."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


class GlyphFont:
    """A font whose glyph outlines are drawn as SVG paths (text_mode='path')."""

    def __init__(self, font: Any, resolved_path: str) -> None:
        from fontTools.pens.boundsPen import BoundsPen  # type: ignore
        from fontTools.pens.svgPathPen import SVGPathPen  # type: ignore

        self.font = font
        self.resolved_path = resolved_path
        self.glyph_set = font.getGlyphSet()
        self.cmap = font.getBestCmap() or {}
        self.units_per_em = max(1, int(getattr(font["head"], "unitsPerEm")))
        self._path_pen_cls = SVGPathPen
        self._bounds_pen_cls = BoundsPen
        self._cache: Dict[
            str, Optional[Tuple[str, Tuple[float, float, float, float]]]
        ] = {}

        hhea = font["hhea"]
        ascent, descent = float(hhea.ascent), float(hhea.descent)
        vertical = self.outline("\u2502")  # box drawings light vertical
        if vertical is not None:
            _, (_, y_min, _, y_max) = vertical
            # The line glyph is drawn to overlap its neighbours; rows this
            # tall make vertical lines join.
            self.top, self.bottom = y_max, y_min
        else:
            self.top, self.bottom = ascent, descent
        upm = float(self.units_per_em)
        self.line_height = (self.top - self.bottom) / upm
        advance = self._advance("M") or self._advance("0") or upm * TEXT_CELL_ASPECT
        self.cell_aspect = advance / upm

    @classmethod
    def load(cls, *, font_family: str, font_path: Optional[str]) -> "GlyphFont":
        try:
            from fontTools.ttLib import TTFont  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "SVG path glyph mode requires fonttools. Install it and retry."
            ) from exc
        resolved = resolve_svg_font_path(font_family=font_family, font_path=font_path)
        return cls(TTFont(resolved, fontNumber=0), resolved)

    def close(self) -> None:
        self.font.close()

    def _advance(self, ch: str) -> Optional[float]:
        name = self.cmap.get(ord(ch))
        if not name:
            return None
        return float(self.font["hmtx"][name][0])

    def outline(
        self, ch: str
    ) -> Optional[Tuple[str, Tuple[float, float, float, float]]]:
        if ch not in self._cache:
            self._cache[ch] = glyph_outline_for_char(
                ch=ch,
                cmap=self.cmap,
                glyph_set=self.glyph_set,
                svg_path_pen_cls=self._path_pen_cls,
                bounds_pen_cls=self._bounds_pen_cls,
            )
        return self._cache[ch]

    def append_paths(
        self,
        lines: List[str],
        rows: List[str],
        color_canvas: Optional[Sequence[Sequence[Optional[str]]]],
        *,
        cell_px: int,
        cell_w: float,
        row_h: float,
        fg_color: str,
    ) -> None:
        """Each glyph once in ``<defs>``, then a ``<use>`` per non-space cell,
        each on the row's baseline. Repeating the outline in every cell made
        a large graph's SVG several times bigger."""
        scale = float(cell_px) / float(self.units_per_em)
        # Centre the font's line box in the row, then put the baseline where
        # the font's top falls.
        baseline = (row_h - (self.top - self.bottom) * scale) / 2 + self.top * scale
        glyph_ids: Dict[str, str] = {}
        defs: List[str] = []
        # Cells grouped by colour, so each <use> needn't repeat it.
        uses_by_fill: Dict[str, List[str]] = {}
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == " ":
                    continue
                outline = self.outline(ch)
                if outline is None:
                    continue
                glyph_id = glyph_ids.get(ch)
                if glyph_id is None:
                    glyph_id = f"pg{len(glyph_ids)}"
                    glyph_ids[ch] = glyph_id
                    path_data, _ = outline
                    defs.append(
                        f'    <path id="{glyph_id}" d="{html_escape(path_data)}" '
                        f'transform="scale({scale:.6f} {-scale:.6f})" />'
                    )
                advance = self._advance(ch) or cell_w / scale
                tx = x * cell_w + (cell_w - advance * scale) / 2
                ty = y * row_h + baseline
                fill = _cell_fill(color_canvas, x, y, fg_color)
                uses_by_fill.setdefault(fill, []).append(
                    f'<use xlink:href="#{glyph_id}" x="{_px(tx)}" y="{_px(ty)}"/>'
                )
        lines.append("  <defs>")
        lines.extend(defs)
        lines.append("  </defs>")
        lines.append(
            "  <g "
            f'fill="{html_escape(fg_color)}" '
            # The file name only: a full path would publish the user's
            # home directory with every SVG they share.
            f'data-svg-font="{html_escape(os.path.basename(self.resolved_path))}" '
            'xml:space="preserve">'
        )
        for fill, uses in uses_by_fill.items():
            lines.append(f'    <g fill="{html_escape(fill)}">')
            lines.extend(f"      {use}" for use in uses)
            lines.append("    </g>")


def resolve_svg_font_path(*, font_family: str, font_path: Optional[str]) -> str:
    if font_path:
        if os.path.isfile(font_path):
            return os.path.abspath(font_path)
        raise ValueError(f"--svg-font-path not found: {font_path}")
    try:
        from matplotlib import font_manager  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "SVG path glyph mode needs either --svg-font-path or matplotlib for font lookup."
        ) from exc

    resolved = cast(
        str,
        font_manager.findfont(
            font_family,
            fallback_to_default=False,
        ),
    )
    if not resolved or not os.path.isfile(resolved):
        raise RuntimeError(
            f"Could not resolve font '{font_family}'. Pass --svg-font-path explicitly."
        )
    return os.path.abspath(resolved)


def glyph_outline_for_char(
    *,
    ch: str,
    cmap: Dict[int, str],
    glyph_set: Any,
    svg_path_pen_cls: Any,
    bounds_pen_cls: Any,
) -> Optional[Tuple[str, Tuple[float, float, float, float]]]:
    glyph_name = cmap.get(ord(ch))
    if not glyph_name:
        return None
    if glyph_name not in glyph_set:
        return None
    glyph = glyph_set[glyph_name]
    path_pen = svg_path_pen_cls(glyph_set)
    glyph.draw(path_pen)
    path_data = path_pen.getCommands()
    if not path_data:
        return None

    bounds_pen = bounds_pen_cls(glyph_set)
    glyph.draw(bounds_pen)
    if bounds_pen.bounds is None:
        return None
    x_min, y_min, x_max, y_max = bounds_pen.bounds
    if x_max <= x_min or y_max <= y_min:
        return None
    return path_data, (float(x_min), float(y_min), float(x_max), float(y_max))
