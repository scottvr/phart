"""Checks that a render doesn't misstate its graph (issue #41).

Rather than compare against expected text, this records which edge painted
which cell while rendering, then checks properties of the finished canvas:

- every arrowhead an edge drew is still there at the end;
- every edge is visible: it keeps a cell of its own that nothing covers, or
  at least one of its arrowheads (not hidden under other edges or nodes);
- no edge passes under another node's text, where it would read as ending
  at that node (crossing a box border is allowed: the line stays legible);
- every edge label appears intact, or is reported in an annotation.

An edge reported as not drawn (an "undrawn_edge" annotation) is not
counted as invisible: the output says so instead of hiding it.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set, Tuple
from unittest.mock import patch

from phart import ASCIIRenderer
from phart.rendering import routing as routing_mod

Cell = Tuple[int, int]
Edge = Tuple[Any, Any]


@dataclass
class RenderTrace:
    text: str
    renderer: ASCIIRenderer
    edge_cells: Dict[Edge, Dict[Cell, str]] = field(default_factory=dict)
    arrow_cells: Dict[Edge, Dict[Cell, str]] = field(default_factory=dict)
    node_cells: Dict[Any, Dict[Cell, str]] = field(default_factory=dict)
    border_glyphs: Set[str] = field(default_factory=set)
    drawn_edges: List[Edge] = field(default_factory=list)

    def final(self, cell: Cell) -> str:
        x, y = cell
        return self.renderer.canvas[y][x]


def trace_render(renderer: ASCIIRenderer) -> RenderTrace:
    edge_cells: Dict[Edge, Dict[Cell, str]] = defaultdict(dict)
    arrow_cells: Dict[Edge, Dict[Cell, str]] = defaultdict(dict)
    node_cells: Dict[Any, Dict[Cell, str]] = defaultdict(dict)
    state: Dict[str, Any] = {"edge": None, "node": None, "label": False}
    drawn_edges: List[Edge] = []

    orig_draw_edge = ASCIIRenderer._draw_edge
    orig_draw_node = ASCIIRenderer._draw_node
    orig_paint_edge = ASCIIRenderer._paint_edge_cell
    orig_paint_cell = ASCIIRenderer._paint_cell
    orig_paint_label = routing_mod._paint_label_text

    def draw_edge(self, start, end, positions):  # type: ignore[no-untyped-def]
        state["edge"] = (start, end)
        drawn_edges.append((start, end))
        try:
            return orig_draw_edge(self, start, end, positions)
        finally:
            state["edge"] = None

    def draw_node(self, node, x, y):  # type: ignore[no-untyped-def]
        state["node"] = node
        try:
            return orig_draw_node(self, node, x, y)
        finally:
            state["node"] = None

    def paint_label(*args, **kwargs):  # type: ignore[no-untyped-def]
        state["label"] = True
        try:
            return orig_paint_label(*args, **kwargs)
        finally:
            state["label"] = False

    def paint_edge(self, x, y, char, color=None):  # type: ignore[no-untyped-def]
        orig_paint_edge(self, x, y, char, color)
        edge = state["edge"]
        if edge is not None and not state["label"]:
            edge_cells[edge][(x, y)] = self.canvas[y][x]
            if self._is_arrow_glyph(char):
                arrow_cells[edge][(x, y)] = char
            else:
                arrow_cells[edge].pop((x, y), None)

    def paint_cell(self, x, y, char, color=None):  # type: ignore[no-untyped-def]
        orig_paint_cell(self, x, y, char, color)
        node = state["node"]
        if node is not None:
            node_cells[node][(x, y)] = char

    with (
        patch.object(ASCIIRenderer, "_draw_edge", draw_edge),
        patch.object(ASCIIRenderer, "_draw_node", draw_node),
        patch.object(ASCIIRenderer, "_paint_edge_cell", paint_edge),
        patch.object(ASCIIRenderer, "_paint_cell", paint_cell),
        patch.object(routing_mod, "_paint_label_text", paint_label),
    ):
        text = renderer.render()

    opts = renderer.options
    border_glyphs = {
        opts.box_top_left,
        opts.box_top_right,
        opts.box_bottom_left,
        opts.box_bottom_right,
        opts.edge_vertical,
        opts.edge_horizontal,
    }
    return RenderTrace(
        text=text,
        renderer=renderer,
        edge_cells=dict(edge_cells),
        arrow_cells=dict(arrow_cells),
        node_cells=dict(node_cells),
        border_glyphs=border_glyphs,
        drawn_edges=drawn_edges,
    )


def _edge_label(renderer: ASCIIRenderer, edge: Edge) -> str:
    attr = renderer.options.edge_label_attr
    if not attr:
        return ""
    data = renderer.graph.get_edge_data(*edge) or {}
    value = data.get(attr)
    return "" if value is None else str(value)


def find_problems(trace: RenderTrace) -> List[str]:
    """Return a description of each way the render misstates the graph."""
    problems: List[str] = []
    renderer = trace.renderer
    owners: Dict[Cell, Set[Edge]] = defaultdict(set)
    for edge, cells in trace.edge_cells.items():
        for cell in cells:
            owners[cell].add(edge)
    node_owner: Dict[Cell, Any] = {}
    for node, cells in trace.node_cells.items():
        for cell in cells:
            node_owner[cell] = node

    def name(edge: Edge) -> str:
        return f"{edge[0]}->{edge[1]}"

    arrow = "->" if renderer.graph.is_directed() else "--"
    undrawn_notes = [
        note.text
        for note in getattr(renderer, "annotations", []) or []
        if getattr(note, "kind", "") == "undrawn_edge"
    ]

    def reported_undrawn(edge: Edge) -> bool:
        ref = f": {edge[0]} {arrow} {edge[1]}"
        return any(ref in text for text in undrawn_notes)

    for edge in trace.drawn_edges:
        cells = trace.edge_cells.get(edge, {})
        for cell, glyph in trace.arrow_cells.get(edge, {}).items():
            if trace.final(cell) != glyph:
                problems.append(
                    f"{name(edge)}: arrowhead {glyph!r} at {cell} was "
                    f"overwritten by {trace.final(cell)!r}"
                )

        through: Set[Any] = set()
        for cell in cells:
            node = node_owner.get(cell)
            if node is None or node in edge:
                continue
            if trace.node_cells[node][cell] in trace.border_glyphs:
                continue
            through.add(node)
        for node in sorted(through, key=str):
            problems.append(
                f"{name(edge)}: passes under node {node!r}, so it reads as ending there"
            )

        own_visible = [
            cell
            for cell, glyph in cells.items()
            if owners[cell] == {edge}
            and cell not in node_owner
            and trace.final(cell) == glyph
        ]
        if reported_undrawn(edge):
            continue

        surviving_arrow = any(
            trace.final(cell) == glyph
            for cell, glyph in trace.arrow_cells.get(edge, {}).items()
        )
        if not own_visible and not surviving_arrow:
            problems.append(
                f"{name(edge)}: not visible; no arrowhead survives and every "
                f"cell is shared with another edge or covered"
            )

    for edge in renderer.graph.edges():
        label = _edge_label(renderer, edge)
        if not label:
            continue
        if any(label in line for line in trace.text.splitlines()):
            continue
        reported = any(
            label in getattr(note, "text", str(note))
            for note in getattr(renderer, "annotations", []) or []
        )
        if not reported:
            problems.append(f"{name(edge)}: label {label!r} is cut or missing")

    return problems
