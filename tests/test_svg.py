"""SVG output: cell geometry, and glyph-path mode keeping text mode's colours."""

import re
import tempfile
import unittest
from pathlib import Path

import networkx as nx  # type: ignore

from phart import ASCIIRenderer
from phart.core.contracts import OutputRenderConfig
from phart.io.output.captured_text import render_captured_text
from phart.layout import LayoutOptions
from phart.rendering.output import normalized_canvas_rows
from phart.styles import NodeStyle

try:
    from fontTools.fontBuilder import FontBuilder  # type: ignore
    from fontTools.pens.ttGlyphPen import TTGlyphPen  # type: ignore
except ImportError:  # pragma: no cover - fonttools ships with phart[test]
    FontBuilder = None

DATA = Path(__file__).parent / "data"
_SIZE_RE = re.compile(r'<svg [^>]*width="([\d.]+)" height="([\d.]+)"')
_TEXT_XY_RE = re.compile(r'<text x="([\d.]+)" y="([\d.]+)"')
_USE_XY_RE = re.compile(r'<use [^>]*x="([-\d.]+)" y="([-\d.]+)"')

# text mode colours each <text>; path mode groups the <use>s by colour.
_FILL_RE = re.compile(
    r'<text\b[^>]*\bfill="(#[0-9a-fA-F]{6})"|<g fill="(#[0-9a-fA-F]{6})">\s*<use'
)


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
    return {text or group for text, group in _FILL_RE.findall(svg)}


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


def _size(svg: str) -> tuple:
    match = _SIZE_RE.search(svg)
    assert match, svg[:200]
    return float(match.group(1)), float(match.group(2))


def _grid_size(renderer: ASCIIRenderer) -> tuple:
    """Columns and rows of the character grid the SVG is drawn from."""
    renderer._render_single_canvas()
    rows = normalized_canvas_rows(renderer)
    return max(len(row) for row in rows), len(rows)


def _square_cells_graph() -> ASCIIRenderer:
    # The graph and options tests/data/svg_square_cells.svg was made with (2.3.2 code).
    graph = nx.DiGraph([("a", "b"), ("a", "c")])
    return ASCIIRenderer(
        graph,
        options=LayoutOptions(
            use_ascii=False, ansi_colors=True, edge_color_mode="source", bboxes=True
        ),
    )


class TestSvgCellGeometry(unittest.TestCase):
    def setUp(self) -> None:
        self.renderer = _square_cells_graph()
        self.columns, self.rows = _grid_size(self.renderer)

    def test_text_mode_cells_are_font_shaped(self) -> None:
        svg = self.renderer.render_svg(cell_px=20)
        self.assertEqual(_size(svg), (self.columns * 12.0, self.rows * 22.5))
        xs = sorted({float(x) for x, _ in _TEXT_XY_RE.findall(svg)})
        # Character centres sit on a 12px (0.6 x 20) grid.
        for x in xs:
            self.assertAlmostEqual((x - 6.0) / 12.0, round((x - 6.0) / 12.0))

    def test_cell_shape_can_be_set(self) -> None:
        svg = self.renderer.render_svg(cell_px=20, cell_aspect=0.5, line_height=1.5)
        self.assertEqual(_size(svg), (self.columns * 10.0, self.rows * 30.0))

    def test_square_cells_reproduce_the_old_output(self) -> None:
        expected = (DATA / "svg_square_cells.svg").read_text(encoding="utf-8")
        svg = self.renderer.render_svg(
            cell_px=10,
            bg_color="#000000",
            fg_color="#eeeeee",
            cell_aspect=1.0,
            line_height=1.0,
        )
        self.assertEqual(svg, expected)

    def test_captured_output_uses_the_same_geometry(self) -> None:
        raw = self.renderer.render()
        config = OutputRenderConfig(
            output_format="svg", svg_cell_aspect=1.0, svg_line_height=1.0
        )
        square_w, square_h = _size(render_captured_text(raw, config=config))
        default = render_captured_text(raw, config=OutputRenderConfig("svg"))
        # Same grid; cells 0.6 wide and 1.125 tall instead of square.
        self.assertEqual(_size(default), (square_w * 0.6, square_h * 1.125))


@unittest.skipIf(FontBuilder is None, "fonttools is required for SVG path mode")
class TestSvgPathModeGeometry(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.font_path = str(Path(self._tmp.name) / "box.ttf")
        _write_box_font(Path(self.font_path))
        self.renderer = _square_cells_graph()
        self.columns, self.rows = _grid_size(self.renderer)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_cells_follow_the_font(self) -> None:
        # The test font is 0.6 em wide and its line glyph 0.7 em tall.
        svg = self.renderer.render_svg(
            cell_px=20, text_mode="path", font_path=self.font_path
        )
        self.assertEqual(_size(svg), (self.columns * 12.0, self.rows * 14.0))
        # Every glyph in a row shares the row's baseline.
        baselines = sorted({float(ty) for _, ty in _USE_XY_RE.findall(svg)})
        for ty in baselines:
            self.assertAlmostEqual((ty - 14.0) / 14.0, round((ty - 14.0) / 14.0))

    def test_cell_shape_overrides_the_font(self) -> None:
        svg = self.renderer.render_svg(
            cell_px=20,
            text_mode="path",
            font_path=self.font_path,
            cell_aspect=1.0,
            line_height=1.0,
        )
        self.assertEqual(_size(svg), (self.columns * 20.0, self.rows * 20.0))

    def test_svg_names_the_font_without_its_directory(self) -> None:
        svg = self.renderer.render_svg(text_mode="path", font_path=self.font_path)
        self.assertIn('data-svg-font="box.ttf"', svg)
        self.assertNotIn(self._tmp.name, svg)


if __name__ == "__main__":
    unittest.main()
