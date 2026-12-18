"""SVG output: glyph-path mode must keep the colours text mode draws."""

import re
import tempfile
import unittest
from pathlib import Path

import networkx as nx  # type: ignore

from phart import ASCIIRenderer
from phart.core.contracts import OutputRenderConfig
from phart.io.output.captured_text import render_captured_text
from phart.layout import LayoutOptions
from phart.styles import NodeStyle

try:
    from fontTools.fontBuilder import FontBuilder  # type: ignore
    from fontTools.pens.ttGlyphPen import TTGlyphPen  # type: ignore
except ImportError:  # pragma: no cover - fonttools ships with phart[test]
    FontBuilder = None

_FILL_RE = re.compile(r'<(?:text|path)\b[^>]*\bfill="(#[0-9a-fA-F]{6})"')


def _write_box_font(path: Path) -> None:
    """Write a TrueType font that draws every printable ASCII and box-drawing
    character as a filled square, so path mode emits a glyph for each cell."""
    chars = [chr(c) for c in range(0x21, 0x7F)] + [
        chr(c) for c in range(0x2500, 0x2600)
    ]
    chars += [ch for ch in "\u2192\u2190\u2191\u2193" if ch not in chars]
    names = [".notdef"] + [f"g{ord(ch):04x}" for ch in chars]

    pen = TTGlyphPen(None)
    pen.moveTo((100, 0))
    pen.lineTo((100, 700))
    pen.lineTo((500, 700))
    pen.lineTo((500, 0))
    pen.closePath()
    box = pen.glyph()

    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({ord(ch): f"g{ord(ch):04x}" for ch in chars})
    fb.setupGlyf({name: box for name in names})
    fb.setupHorizontalMetrics({name: (600, 100) for name in names})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": "PhartTestBox", "styleName": "Regular"})
    fb.setupOS2()
    fb.setupPost()
    fb.save(str(path))


def _glyph_colors(svg: str) -> set:
    return set(_FILL_RE.findall(svg))


@unittest.skipIf(FontBuilder is None, "fonttools is required for SVG path mode")
class TestSvgPathModeColors(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.font_path = str(Path(self._tmp.name) / "box.ttf")
        _write_box_font(Path(self.font_path))

        graph = nx.DiGraph([("a", "b"), ("a", "c")])
        graph.nodes["a"]["role"] = "x"
        self.options = LayoutOptions(
            node_style=NodeStyle.BBOX,
            ansi_colors=True,
            color_nodes=True,
            edge_color_mode="source",
            style_rules=[
                {
                    "target": "node",
                    "when": 'node.role == "x"',
                    "set": {"color": "#ef8a17"},
                }
            ],
        )
        self.graph = graph

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_path_mode_keeps_text_mode_colors(self) -> None:
        renderer = ASCIIRenderer(self.graph, options=self.options)
        text_svg = renderer.render_svg(text_mode="text")
        path_svg = renderer.render_svg(text_mode="path", font_path=self.font_path)

        text_colors = _glyph_colors(text_svg)
        self.assertIn("#ef8a17", text_colors)
        self.assertGreater(len(text_colors - {"#111111"}), 1)
        self.assertEqual(_glyph_colors(path_svg), text_colors)

    def test_captured_path_mode_is_a_complete_colored_svg(self) -> None:
        # The CLI renders .py-script output through this path.
        raw = ASCIIRenderer(self.graph, options=self.options).render()

        def render(mode: str) -> str:
            config = OutputRenderConfig(
                output_format="svg",
                svg_text_mode=mode,
                svg_font_path=self.font_path,
                svg_bg="#0e1117",
            )
            return render_captured_text(raw, config=config)

        text_svg = render("text")
        path_svg = render("path")

        self.assertTrue(path_svg.startswith('<?xml version="1.0"'))
        self.assertIn("<svg xmlns=", path_svg)
        self.assertIn('fill="#0e1117"', path_svg)
        self.assertTrue(path_svg.rstrip().endswith("</svg>"))
        self.assertIn("#ef8a17", _glyph_colors(text_svg))
        self.assertEqual(_glyph_colors(path_svg), _glyph_colors(text_svg))


if __name__ == "__main__":
    unittest.main()
