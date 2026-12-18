"""Edge routing and line-drawing helpers for ASCIIRenderer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, Optional, Set, Tuple

if TYPE_CHECKING:
    from phart.renderer import ASCIIRenderer


def should_skip_edge_draw(
    renderer: ASCIIRenderer,
    start: Any,
    end: Any,
    drawn_bidirectional_pairs: Set[frozenset[Any]],
) -> bool:
    """Skip second pass when a reciprocal edge can share one route."""
    if not renderer._is_bidirectional_edge(start, end):
        return False
    if (end, start) not in renderer.graph.edges():
        return False

    if renderer._edge_color_map.get((start, end)) != renderer._edge_color_map.get(
        (
            end,
            start,
        )
    ):
        return False

    pair_key = frozenset((start, end))
    if pair_key in drawn_bidirectional_pairs:
        return True

    drawn_bidirectional_pairs.add(pair_key)
    return False


def draw_vertical_segment(
    renderer: ASCIIRenderer,
    x: int,
    start_y: int,
    end_y: int,
    marker: Optional[str],
    color: Optional[str] = None,
) -> None:
    # TODO(width): Edge routing currently treats line glyphs as single-cell.
    # Supporting wide/custom edge glyphs will require width-aware stepping.
    line_vertical = renderer._edge_style_glyph(
        "line_vertical", renderer.options.edge_vertical
    )
    for y in range(start_y + 1, end_y):
        renderer._paint_edge_cell(x, y, line_vertical, color)
    if marker is not None:
        mid_y = (start_y + end_y) // 2
        renderer._paint_edge_cell(x, mid_y, marker, color)


def draw_horizontal_segment(
    renderer: ASCIIRenderer,
    y: int,
    start_x: int,
    end_x: int,
    marker: Optional[str],
    color: Optional[str] = None,
) -> None:
    # TODO(width): Edge routing currently treats line glyphs as single-cell.
    # Supporting wide/custom edge glyphs will require width-aware stepping.
    line_horizontal = renderer._edge_style_glyph(
        "line_horizontal", renderer.options.edge_horizontal
    )
    for x in range(start_x + 1, end_x):
        renderer._paint_edge_cell(x, y, line_horizontal, color)
    if marker is not None:
        mid_x = (start_x + end_x) // 2
        renderer._paint_edge_cell(mid_x, y, marker, color)


def safe_draw(
    renderer: ASCIIRenderer, x: int, y: int, char: str, color: Optional[str] = None
) -> None:
    try:
        renderer._paint_edge_cell(x, y, char, color)
    except IndexError as exc:
        raise IndexError(f"Drawing exceeded canvas bounds at ({x}, {y})") from exc


def line_dirs_for_char(renderer: ASCIIRenderer, ch: str) -> Set[str]:
    """Map existing glyphs to line connection directions."""
    override_dirs = renderer._line_dirs_override_map.get(ch)
    if override_dirs:
        return set(override_dirs)
    if ch in (
        renderer.options.edge_vertical,
        renderer.options.edge_arrow_up,
        renderer.options.edge_arrow_down,
    ):
        return {"up", "down"}
    if ch in (
        renderer.options.edge_horizontal,
        renderer.options.edge_arrow_l,
        renderer.options.edge_arrow_r,
    ):
        return {"left", "right"}

    unicode_map: Dict[str, Set[str]] = {
        "┌": {"right", "down"},
        "┐": {"left", "down"},
        "└": {"right", "up"},
        "┘": {"left", "up"},
        "┬": {"left", "right", "down"},
        "┴": {"left", "right", "up"},
        "├": {"up", "down", "right"},
        "┤": {"up", "down", "left"},
        "┼": {"up", "down", "left", "right"},
        "+": {"up", "down", "left", "right"},
        "|": {"up", "down"},
        "-": {"left", "right"},
    }
    return unicode_map.get(ch, set())


def glyph_for_line_dirs(renderer: ASCIIRenderer, dirs: Set[str]) -> str:
    """Choose ASCII/Unicode line-art glyph for a connection set."""
    if not dirs:
        return " "

    key = frozenset(dirs)
    glyph_map = {
        frozenset({"up", "down"}): renderer._edge_style_glyph(
            "line_vertical", renderer.options.edge_vertical
        ),
        frozenset({"left", "right"}): renderer._edge_style_glyph(
            "line_horizontal", renderer.options.edge_horizontal
        ),
        frozenset({"right", "down"}): renderer._edge_style_glyph(
            "corner_ul", renderer.options.edge_corner_ul
        ),
        frozenset({"left", "down"}): renderer._edge_style_glyph(
            "corner_ur", renderer.options.edge_corner_ur
        ),
        frozenset({"right", "up"}): renderer._edge_style_glyph(
            "corner_ll", renderer.options.edge_corner_ll
        ),
        frozenset({"left", "up"}): renderer._edge_style_glyph(
            "corner_lr", renderer.options.edge_corner_lr
        ),
        frozenset({"left", "right", "down"}): renderer._edge_style_glyph(
            "tee_down", renderer.options.edge_tee_down
        ),
        frozenset({"left", "right", "up"}): renderer._edge_style_glyph(
            "tee_up", renderer.options.edge_tee_up
        ),
        frozenset({"up", "down", "right"}): renderer._edge_style_glyph(
            "tee_right", renderer.options.edge_tee_right
        ),
        frozenset({"up", "down", "left"}): renderer._edge_style_glyph(
            "tee_left", renderer.options.edge_tee_left
        ),
        frozenset({"up", "down", "left", "right"}): renderer._edge_style_glyph(
            "cross", renderer.options.edge_cross
        ),
    }

    if key in glyph_map:
        return glyph_map[key]

    if "left" in dirs or "right" in dirs:
        return renderer._edge_style_glyph(
            "line_horizontal", renderer.options.edge_horizontal
        )
    return renderer._edge_style_glyph("line_vertical", renderer.options.edge_vertical)


def merge_line_cell(
    renderer: ASCIIRenderer,
    x: int,
    y: int,
    add_dirs: Set[str],
    color: Optional[str] = None,
) -> None:
    current = renderer.canvas[y][x]
    merged_dirs = renderer._line_dirs_for_char(current) | add_dirs
    renderer._paint_edge_cell(x, y, renderer._glyph_for_line_dirs(merged_dirs), color)


def is_terminal(
    renderer: ASCIIRenderer,
    positions: Dict[Any, Tuple[int, int]],
    node: Any,
    x: int,
    y: int,
) -> bool:
    if node not in positions:
        return False
    bounds = renderer._get_node_bounds(node, positions)
    return y == bounds["center_y"] and x in {
        bounds["left"],
        bounds["right"],
        bounds["center_x"],
    }


def draw_direction(
    renderer: ASCIIRenderer,
    y: int,
    x: int,
    direction: str,
    is_terminal: bool = False,
    color: Optional[str] = None,
) -> None:
    if is_terminal:
        renderer._paint_edge_cell(x, y, direction, color)
    elif not renderer._is_arrow_glyph(renderer.canvas[y][x]):
        renderer._paint_edge_cell(x, y, direction, color)


def get_jog_row(
    renderer: ASCIIRenderer,
    top_center: int,
    bottom_center: int,
    top_y: int,
    bottom_y: int,
) -> int:
    """Choose a jog row for a parent→child edge that avoids conflicts."""
    min_x = min(top_center, bottom_center)
    max_x = max(top_center, bottom_center)
    latest_jog = bottom_y - 2
    if latest_jog < top_y + 1:
        return top_y + 1

    for jog_y in range(top_y + 1, latest_jog + 1):
        conflict = False
        for x in range(min_x, max_x + 1):
            cell = renderer.canvas[jog_y][x]
            if cell == " ":
                continue
            line_dirs = renderer._line_dirs_for_char(cell)
            if line_dirs == {"up", "down"} and x in (top_center, bottom_center):
                continue
            conflict = True
            break
        if not conflict:
            return jog_y

    return latest_jog


def _edge_label_text(renderer: ASCIIRenderer, start: Any, end: Any) -> Optional[str]:
    edge_label_attr = renderer.options.edge_label_attr
    if not edge_label_attr:
        return None
    edge_data = renderer.graph.get_edge_data(start, end) or {}
    label: Any = None
    if isinstance(edge_data, dict):
        if edge_label_attr in edge_data:
            label = edge_data.get(edge_label_attr)
        else:
            for candidate in edge_data.values():
                if isinstance(candidate, dict) and edge_label_attr in candidate:
                    label = candidate.get(edge_label_attr)
                    break
    if label is None:
        return None
    text = renderer._normalize_label_value(label)
    return text if text else None


def _paint_label_text(
    renderer: ASCIIRenderer,
    x: int,
    y: int,
    text: str,
    color: Optional[str],
) -> None:
    if y < 0 or y >= len(renderer.canvas):
        return
    if x >= len(renderer.canvas[y]):
        return
    if x < 0:
        text = text[-x:]
        x = 0
    if not text:
        return
    text = text[: max(0, len(renderer.canvas[y]) - x)]
    for offset, char in enumerate(text):
        renderer._paint_edge_cell(x + offset, y, char, color)


@dataclass
class PendingEdgeLabel:
    """An edge label waiting to be placed once every edge and node is drawn."""

    edge: Tuple[Any, Any]
    text: str
    start_x: int
    start_y: int
    end_x: int
    end_y: int
    jog_y: Optional[int]
    color: Optional[str]


def _centered_on_span(lo: int, hi: int, width: int) -> Optional[int]:
    """Start column for ``width`` cells centred within columns lo..hi."""
    if hi - lo + 1 < width:
        return None
    center = (lo + hi) // 2
    return max(lo, center - (width // 2))


def _label_candidates(
    renderer: ASCIIRenderer,
    label: PendingEdgeLabel,
    own: List[Tuple[int, int]],
) -> Iterator[Tuple[int, int, bool]]:
    """Places to try for a label, best first, as (x, y, on_own_line).

    The first two are where labels have always gone, so renders that were
    already correct don't change. ``on_own_line`` means the label replaces
    part of its own edge's straight line; otherwise it needs empty cells.
    """
    width = len(label.text)
    lo_x = min(label.start_x, label.end_x)
    hi_x = max(label.start_x, label.end_x)
    mid_y = (min(label.start_y, label.end_y) + max(label.start_y, label.end_y)) // 2

    if label.start_y == label.end_y:
        x = _centered_on_span(lo_x + 1, hi_x - 1, width)
        if x is not None:
            yield x, label.start_y, True
    elif label.jog_y is not None and label.start_x != label.end_x:
        x = _centered_on_span(lo_x + 1, hi_x - 1, width)
        if x is not None:
            yield x, label.jog_y, True
    yield hi_x + 2, mid_y, False

    # Beside the edge's own vertical segments, nearest the middle first.
    vertical = sorted(
        (
            cell
            for cell in own
            if renderer._line_dirs_for_char(renderer.canvas[cell[1]][cell[0]])
            == {"up", "down"}
        ),
        key=lambda cell: (abs(cell[1] - mid_y), cell[1], cell[0]),
    )
    for x, y in vertical:
        yield x + 2, y, False
        yield x - 1 - width, y, False

    yield lo_x - 1 - width, mid_y, False

    # On the edge's own horizontal runs.
    horizontal = sorted(
        (
            cell
            for cell in own
            if renderer._line_dirs_for_char(renderer.canvas[cell[1]][cell[0]])
            == {"left", "right"}
        ),
        key=lambda cell: (cell[1], cell[0]),
    )
    run: List[Tuple[int, int]] = []
    for cell in horizontal + [(-2, -2)]:
        if run and (cell[1] != run[-1][1] or cell[0] != run[-1][0] + 1):
            x = _centered_on_span(run[0][0], run[-1][0], width)
            if x is not None:
                yield x, run[0][1], True
            run = []
        run.append(cell)


def _label_fits(
    renderer: ASCIIRenderer,
    label: PendingEdgeLabel,
    x: int,
    y: int,
    on_own_line: bool,
    node_cells: Set[Tuple[int, int]],
    taken: Set[Tuple[int, int]],
) -> bool:
    width = len(label.text)
    if y < 0 or y >= len(renderer.canvas):
        return False
    row = renderer.canvas[y]
    if x < 0 or x + width > len(row):
        return False

    def in_node(cx: int) -> bool:
        return (cx, y) in node_cells

    for cx in range(x, x + width):
        cell = (cx, y)
        if cell in taken or in_node(cx) or cell in renderer._locked_arrow_cells:
            return False
        owners = renderer._edge_cell_owners.get(cell)
        if on_own_line:
            if owners != {label.edge}:
                return False
            if renderer._line_dirs_for_char(row[cx]) != {"left", "right"}:
                return False
        elif owners or row[cx] != " ":
            return False

    # Keep a gap so the text doesn't run into another label, a node or an
    # arrowhead (``vSKIP`` reads as one word). Touching a line is fine.
    for cx in (x - 1, x + width):
        if (cx, y) in taken:
            return False
        if on_own_line or not 0 <= cx < len(row):
            continue
        if in_node(cx) or renderer._is_arrow_glyph(row[cx]):
            return False
    return True


def _node_cells(
    renderer: ASCIIRenderer, positions: Dict[Any, Tuple[int, int]]
) -> Set[Tuple[int, int]]:
    """Every canvas cell inside a node's bounds."""
    cells: Set[Tuple[int, int]] = set()
    for node in positions:
        bounds = renderer._get_node_bounds(node, positions)
        for y in range(bounds["top"], bounds["bottom"] + 1):
            for x in range(bounds["left"], bounds["right"] + 1):
                cells.add((x, y))
    return cells


def _edge_ref(renderer: ASCIIRenderer, edge: Tuple[Any, Any]) -> str:
    arrow = "->" if renderer.graph.is_directed() else "--"
    return f"{edge[0]} {arrow} {edge[1]}"


def report_undrawn_edges(
    renderer: ASCIIRenderer, positions: Dict[Any, Tuple[int, int]]
) -> int:
    """Annotate every edge that left no visible mark.

    Returns how many of them more room might fix (self-loops excluded).

    An edge whose cells all lie inside nodes (or that painted none, when
    there was no room between its endpoints) can't be seen at all. Its
    label isn't placed either, since it would label nothing.
    """
    from phart.annotations import Annotation

    node_cells = _node_cells(renderer, positions)
    visible: Set[Tuple[Any, Any]] = set()
    for cell, owners in renderer._edge_cell_owners.items():
        if cell not in node_cells:
            visible.update(owners)

    undrawn = [edge for edge in renderer._drawn_edges if edge not in visible]
    if not undrawn:
        return 0
    labels = {label.edge: label.text for label in renderer._pending_edge_labels}
    undrawn_set = set(undrawn)
    renderer._pending_edge_labels = [
        label
        for label in renderer._pending_edge_labels
        if label.edge not in undrawn_set
    ]
    for edge in undrawn:
        reason = "self-loop" if edge[0] == edge[1] else "no room"
        text = f"Edge not drawn ({reason}): {_edge_ref(renderer, edge)}"
        if edge in labels:
            text += f' "{labels[edge]}"'
        renderer._render_annotations.append(
            Annotation(kind="undrawn_edge", text=text, needed=True)
        )
    # More room doesn't help a self-loop, so those don't count toward the hint.
    return sum(1 for start, end in undrawn if start != end)


def add_layout_hint(
    renderer: ASCIIRenderer, *, undrawn_edges: int, unplaced_labels: int
) -> None:
    """Suggest how to make room, when edges or labels didn't fit."""
    from phart.annotations import Annotation

    if undrawn_edges and unplaced_labels:
        subject = "edges and edge labels"
    elif undrawn_edges:
        subject = "edges"
    elif unplaced_labels:
        subject = "edge labels"
    else:
        return
    renderer._render_annotations.append(
        Annotation(
            kind="layout_hint",
            text=(
                f"To make room for {subject}, try more spacing "
                "(--node-spacing 8 --layer-spacing 6), panels "
                "(--constrained --target-canvas-width N), or another layout "
                "(--layout kamada_kawai, --flow right)."
            ),
            needed=True,
        )
    )


def place_edge_labels(
    renderer: ASCIIRenderer, positions: Dict[Any, Tuple[int, int]]
) -> int:
    """Paint queued edge labels where they fit intact, after all drawing.

    A label is never cut, and never covers a node, an arrowhead, a junction,
    another edge or another label. A label with no such place is left out
    and reported in an annotation instead. Returns how many were left out.
    """
    from phart.annotations import Annotation

    pending = renderer._pending_edge_labels
    renderer._pending_edge_labels = []
    if not pending:
        return 0

    node_cells = _node_cells(renderer, positions)

    # Cells only one edge painted, by edge.
    own_cells: Dict[Tuple[Any, Any], List[Tuple[int, int]]] = {}
    for cell, owners in renderer._edge_cell_owners.items():
        if len(owners) == 1:
            own_cells.setdefault(next(iter(owners)), []).append(cell)

    unplaced = 0
    taken: Set[Tuple[int, int]] = set()
    for label in pending:
        own = own_cells.get(label.edge, [])
        for x, y, on_own_line in _label_candidates(renderer, label, own):
            if _label_fits(renderer, label, x, y, on_own_line, node_cells, taken):
                _paint_label_text(renderer, x, y, label.text, label.color)
                taken.update((cx, y) for cx in range(x, x + len(label.text)))
                break
        else:
            unplaced += 1
            renderer._render_annotations.append(
                Annotation(
                    kind="unplaced_edge_label",
                    text=(
                        "Edge label not shown (no room): "
                        f'{_edge_ref(renderer, label.edge)}: "{label.text}"'
                    ),
                    needed=True,
                )
            )
    return unplaced


def draw_edge(
    renderer: ASCIIRenderer,
    start: Any,
    end: Any,
    positions: Dict[Any, Tuple[int, int]],
) -> None:
    """Draw an edge between two nodes on the canvas."""
    if start not in positions or end not in positions:
        raise KeyError(
            f"Node position not found: {start if start not in positions else end}"
        )

    start_anchor, end_anchor = renderer._get_edge_anchor_points(start, end, positions)
    start_x, start_y = start_anchor
    end_x, end_y = end_anchor
    edge_color = renderer._edge_color_map.get((start, end))
    edge_label = _edge_label_text(renderer, start, end)
    jog_y: Optional[int] = None

    is_bidirectional = renderer._is_bidirectional_edge(start, end)
    previous_style_set = renderer._active_edge_style_set
    renderer._active_edge_style_set = renderer._resolve_effective_edge_style_set(
        start, end
    )

    try:
        if start_y == end_y:
            y = start_y
            min_x = min(start_x, end_x) + 1
            max_x = max(start_x, end_x) - 1

            for x in range(min_x, max_x + 1):
                renderer._merge_line_cell(x, y, {"left", "right"}, edge_color)

            if is_bidirectional:
                if min_x <= max_x:
                    renderer._paint_edge_cell(
                        min_x,
                        y,
                        renderer._edge_arrow_for_direction("left"),
                        edge_color,
                    )
                    renderer._paint_edge_cell(
                        max_x,
                        y,
                        renderer._edge_arrow_for_direction("right"),
                        edge_color,
                    )
            elif min_x <= max_x:
                if start_x < end_x:
                    renderer._paint_edge_cell(
                        max_x,
                        y,
                        renderer._edge_arrow_for_direction("right"),
                        edge_color,
                    )
                else:
                    renderer._paint_edge_cell(
                        min_x,
                        y,
                        renderer._edge_arrow_for_direction("left"),
                        edge_color,
                    )

        else:
            top_anchor = start_anchor if start_y < end_y else end_anchor
            bottom_anchor = end_anchor if start_y < end_y else start_anchor

            top_center = top_anchor[0]
            bottom_center = bottom_anchor[0]
            top_y = top_anchor[1]
            bottom_y = bottom_anchor[1]

            if bottom_y <= top_y + 1:
                return

            if top_center == bottom_center:
                jog_y = top_y + 1
            else:
                jog_y = renderer._get_jog_row(
                    top_center, bottom_center, top_y, bottom_y
                )

            for y in range(top_y + 1, jog_y):
                if renderer.canvas[y][top_center] != renderer._edge_style_glyph(
                    "cross", renderer.options.edge_cross
                ):
                    renderer._merge_line_cell(top_center, y, {"up", "down"}, edge_color)

            if top_center != bottom_center:
                top_dirs: Set[str] = {"up"}
                bottom_dirs: Set[str] = {"down"}
                if bottom_center > top_center:
                    top_dirs.add("right")
                    bottom_dirs.add("left")
                else:
                    top_dirs.add("left")
                    bottom_dirs.add("right")

                renderer._merge_line_cell(top_center, jog_y, top_dirs, edge_color)
                renderer._merge_line_cell(bottom_center, jog_y, bottom_dirs, edge_color)

                min_x = min(top_center, bottom_center)
                max_x = max(top_center, bottom_center)
                for x in range(min_x + 1, max_x):
                    renderer._merge_line_cell(x, jog_y, {"left", "right"}, edge_color)
            else:
                renderer._merge_line_cell(top_center, jog_y, {"up", "down"}, edge_color)

            for y in range(jog_y + 1, bottom_y):
                renderer._merge_line_cell(bottom_center, y, {"up", "down"}, edge_color)

            top_terminal_y = top_y + 1
            bottom_terminal_y = bottom_y - 1
            if is_bidirectional:
                renderer._paint_edge_cell(
                    top_center,
                    top_terminal_y,
                    renderer._edge_arrow_for_direction("up"),
                    edge_color,
                )
                renderer._paint_edge_cell(
                    bottom_center,
                    bottom_terminal_y,
                    renderer._edge_arrow_for_direction("down"),
                    edge_color,
                )
            else:
                if start_y < end_y:
                    renderer._paint_edge_cell(
                        bottom_center,
                        bottom_terminal_y,
                        renderer._edge_arrow_for_direction("down"),
                        edge_color,
                    )
                else:
                    renderer._paint_edge_cell(
                        top_center,
                        top_terminal_y,
                        renderer._edge_arrow_for_direction("up"),
                        edge_color,
                    )

        if edge_label:
            renderer._pending_edge_labels.append(
                PendingEdgeLabel(
                    edge=(start, end),
                    text=edge_label,
                    start_x=start_x,
                    start_y=start_y,
                    end_x=end_x,
                    end_y=end_y,
                    jog_y=jog_y,
                    color=renderer._label_color_override or edge_color,
                )
            )

    except IndexError as exc:
        raise IndexError(f"Edge drawing exceeded canvas boundaries: {exc}") from exc
    finally:
        renderer._active_edge_style_set = previous_style_set
