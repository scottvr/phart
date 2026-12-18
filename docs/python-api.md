# Python API reference

Everything the `phart` command does is available from Python. This page lists the public methods of `ASCIIRenderer` and every `LayoutOptions` field. For the CLI flag behind each field, see [api-options.md](api-options.md).

```python
from phart import ASCIIRenderer, LayoutOptions, NodeStyle
```

## Recipe: a coloured SVG

```python
import networkx as nx
from phart import ASCIIRenderer, LayoutOptions, NodeStyle

g = nx.DiGraph([("hub", "a"), ("hub", "b"), ("a", "c")])
g.nodes["hub"]["role"] = "root"

options = LayoutOptions(
    node_style=NodeStyle.BBOX,
    use_ascii=False,  # colours need Unicode glyphs, or allow_ansi_in_ascii=True
    ansi_colors=True,
    edge_color_mode="source",
    style_rules=[
        {"target": "node", "when": 'node.role == "root"', "set": {"color": "#ef8a17"}},
    ],
)
svg = ASCIIRenderer(g, options=options).render_svg(
    cell_px=14,
    bg_color="#0e1117",
    fg_color="#cdd3de",
    font_family="DejaVu Sans Mono, Menlo, Consolas, monospace",
)
with open("graph.svg", "w", encoding="utf-8") as f:
    f.write(svg)
```

Things to know about colour:

- Nothing is coloured unless `ansi_colors=True`. That one switch covers the terminal and every other output format: SVG, HTML and LaTeX all read the same per-cell colours.
- ANSI colour is turned off when the glyphs are ASCII, unless you also set `allow_ansi_in_ascii=True`. `use_ascii=None` (the default) picks ASCII on a Windows console that isn't set to UTF-8, so set `use_ascii=False` when you want colour regardless of where the script runs.
- Nodes get colours only while `color_nodes=True` (the default). `node_color` paints every node one colour and overrides node colours from `style_rules`.
- Colours can be names (`red`, `bright_cyan`), xterm-256 indexes (`214`, `color214`), or hex (`#f80`, `#ff8800`).
- SVG `text` and `path` modes draw the same colours. Before 2.3.2, `path` mode drew everything in `fg_color`.

## `ASCIIRenderer`

### Constructing

```python
ASCIIRenderer(graph, *, node_style=None, node_spacing=None, layer_spacing=None,
              use_ascii=None, custom_decorators=None, options=None, **layout_fields)
```

| Parameter | Meaning |
|---|---|
| `graph` | A `networkx` graph. An undirected edge is drawn with arrows at both ends. |
| `options` | A `LayoutOptions`. Omitted: defaults. |
| `**layout_fields` | Any `LayoutOptions` field, applied on top of `options`. A misspelled name raises `TypeError`. |
| `node_style`, `node_spacing`, `layer_spacing`, `use_ascii`, `custom_decorators` | The same-named `LayoutOptions` fields, kept as named parameters for older code. |

Constructors that parse a graph first. Each passes its keyword arguments through to `ASCIIRenderer(...)`:

| Classmethod | Input |
|---|---|
| `ASCIIRenderer.from_dot(dot_string, **kwargs)` | DOT source **text** (needs `pydot`, from `phart[examples]`) |
| `ASCIIRenderer.from_graphml(graphml_file, **kwargs)` | A **path** to a GraphML file |
| `ASCIIRenderer.from_plantuml(plantuml_str, **kwargs)` | PlantUML source **text** |

### Rendering

Each `render_*` method returns a string; none of them writes a file.

| Method | Returns |
|---|---|
| `render(print_config=False, *, markdown_safe=False)` | The diagram as text. `markdown_safe=True` uses non-breaking spaces so Markdown renderers keep the alignment. `print_config` is accepted and ignored. |
| `render_svg(*, cell_px=12, font_family="monospace", text_mode="text", font_path=None, fg_color="#111111", bg_color="#ffffff", cell_aspect=None, line_height=None)` | An SVG document. See below. |
| `render_html(*, fg_color="#111111", bg_color="#ffffff", font_family="monospace")` | An HTML page with the diagram in a coloured `<pre>`. |
| `render_latex_markdown(*, fg_color="#111111")` | The diagram as LaTeX math for GitHub Markdown, one `$...$` line per row, coloured with `\textcolor`. See [GHM-LATEX.md](GHM-LATEX.md). |
| `render_ditaa(wrap_plantuml=False)` | Plain text for [ditaa](https://ditaa.sourceforge.net/), with box-drawing glyphs mapped to ASCII. `wrap_plantuml=True` wraps it in `@startditaa`/`@endditaa`. |
| `mermaid_out()` | Mermaid `flowchart` source. See [mermaid-phart.md](mermaid-phart.md). |
| `render_panel_blocks(*, markdown_safe=False)` | A list of text blocks, one per panel when `constrained=True` splits the layout; otherwise a single block. |
| `draw(file=None)` | Prints `render()` to `file` (default stdout), falling back to ASCII if the stream can't encode Unicode. |
| `write_to_file(filename)` | Writes `render()` text to `filename` as UTF-8. For SVG or HTML, write the string from `render_svg()` or `render_html()` yourself. |

`render_svg` parameters:

| Parameter | Default | Meaning |
|---|---|---|
| `cell_px` | `12` | Font size in pixels. Each character cell is `cell_px * cell_aspect` wide and `cell_px * line_height` tall. |
| `font_family` | `"monospace"` | In `text` mode, the CSS `font-family` the viewer uses. In `path` mode, the family name to look up when `font_path` isn't given (needs `matplotlib`). |
| `text_mode` | `"text"` | `"text"`: one `<text>` per cell; small, but the viewer chooses the font. `"path"`: glyph outlines as `<path>`; looks the same everywhere, needs `fonttools`. |
| `font_path` | `None` | `path` mode: a `.ttf`/`.otf` file to take glyphs from. Characters the font lacks are left out. |
| `fg_color` | `"#111111"` | Colour of cells with no colour of their own. |
| `bg_color` | `"#ffffff"` | Background rectangle. |
| `cell_aspect` | `None` | Cell width as a fraction of `cell_px`. `None`: `0.6` in `text` mode (the width of common monospace fonts); in `path` mode, the font's own character width. |
| `line_height` | `None` | Row height as a multiple of `cell_px`. `None`: `1.125` in `text` mode, which keeps box-drawing lines joined in Menlo, DejaVu Sans Mono and Courier New; in `path` mode, the height of the font's `│` glyph, so lines join exactly. `cell_aspect=1.0, line_height=1.0` gives the square cells phart used before 2.5.0. |

The CLI's `--svg-cell-size`, `--svg-font-family`, `--svg-text-mode`, `--svg-font-path`, `--svg-fg`, `--svg-bg`, `--svg-cell-aspect` and `--svg-line-height` are these parameters. For installing the SVG extras and font troubleshooting, see [svg-renderer.md](svg-renderer.md).

### Inspecting a layout

| Method | Returns |
|---|---|
| `get_partition_plan()` | The `PartitionPlan` for a partitioned layout, or `None`. |
| `export_partition_metadata()` | The partition plan as a plain dict (panels, nodes, cross-partition edges). |
| `get_edge_route_length(start, end)` | The length in cells of the drawn route for edge `start -> end`. |

## `LayoutOptions` fields

`LayoutOptions` is a dataclass, so every field is a keyword argument. Values are checked when the object is created; a value outside the allowed set raises `ValueError`. String values are case-insensitive, and the ones with underscores also accept hyphens (`"kamada-kawai"` is `"kamada_kawai"`).

### Layout

| Field | Type | Default | Allowed values / meaning |
|---|---|---|---|
| `layout_strategy` | `str` | `"auto"` | `auto`, `bfs`, `bipartite`, `circular`, `hierarchical`, `layered`, `planar`, `kamada_kawai`, `spring`, `arf`, `spiral`, `shell`, `random`, `multipartite`, `vertical` (legacy, 3-node directed graphs only; others warn and use `auto`). Examples in [LAYOUT-STRATEGIES.md](LAYOUT-STRATEGIES.md). |
| `flow_direction` | `FlowDirection` or `str` | `"down"` | `down`, `up`, `left`, `right` |
| `node_spacing` | `int` | `4` | Columns between nodes in a layer. Minimum 1. |
| `layer_spacing` | `int` | `3` | Rows between layers. Minimum 2. |
| `margin` | `int` | `1` | Space around the diagram. Minimum 1. |
| `left_padding` | `int` | `4` | Extra columns on the left. |
| `right_padding` | `int` | `4` | Extra columns on the right. |
| `min_edge_space` | `int` | `2` | Minimum space between nodes for edges to pass. Minimum 1. |
| `binary_tree_layout` | `bool` | `False` | Place children left and right by their `side` edge attribute. |
| `preserve_triangle_shape` | `bool` | `True` | Keep triangular layouts proportional. |
| `triangle_height_ratio` | `float` | `0.866` | Height-to-width ratio for those triangles. |
| `layout_weight_attr` | `str` or `None` | `None` | Edge attribute `spring` and `kamada_kawai` use as edge weight. `None`: weights don't affect placement. |
| `node_order_mode` | `str` | `"layout_default"` | `layout_default`, `preserve`, `alpha`, `natural`, `numeric`: order of nodes within a layer. |
| `node_order_attr` | `str` or `None` | `None` | Node attribute to sort by instead of the node id. |
| `node_order_reverse` | `bool` | `False` | Reverse that order. |

### Partitioning (large graphs)

See [layout-partitioning-spec.md](architecture/layout-partitioning-spec.md).

| Field | Type | Default | Allowed values / meaning |
|---|---|---|---|
| `target_canvas_width` | `int` or `None` | `None` | Width each panel must fit in. Required with `constrained`. |
| `target_canvas_height` | `int` or `None` | `None` | Height each panel must fit in. `None`: no limit. |
| `constrained` | `bool` | `False` | Split the layout into panels that fit the target canvas. |
| `partition_overlap` | `int` | `0` | Layers repeated at the edges of neighbouring panels, for context. |
| `partition_affinity_strength` | `int` | `1` | How hard the splitter tries not to separate closely linked nodes (couples, parent and child). `0` turns it off. |
| `cross_partition_edge_style` | `str` | `"stub"` | `stub`, `none`: how edges that leave a panel are drawn. |
| `connector_compaction` | `str` | `"none"` | `none`, `partition` |
| `partition_order` | `str` | `"natural"` | `natural`, `size` |
| `panel_header_mode` | `str` | `"basic"` | `none`, `basic`, `lineage` |
| `connector_ref_mode` | `str` | `"auto"` | `auto`, `id`, `label`, `both`: how connectors name the node on the other side. |

### Nodes

| Field | Type | Default | Allowed values / meaning |
|---|---|---|---|
| `node_style` | `NodeStyle`, `str` or `None` | `None` | `minimal`, `square`, `round`, `diamond`, `custom`, `bboxes`. `None` means `square`, or `minimal` when `bboxes=True`. `NodeStyle.BBOX` sets `bboxes=True` and `minimal`. |
| `custom_decorators` | `dict` | `{}` | `{node: (prefix, suffix)}`. Required with `NodeStyle.CUSTOM`. |
| `bboxes` | `bool` | `False` | Draw a box around each node. |
| `hpad` | `int` | `1` | Columns of padding inside boxes. |
| `vpad` | `int` | `0` | Rows of padding inside boxes. |
| `uniform` | `bool` | `False` | Make every box as wide as the widest. |

### Edges

| Field | Type | Default | Allowed values / meaning |
|---|---|---|---|
| `show_arrows` | `bool` | `True` | Draw arrowheads on directed edges. |
| `edge_anchor_mode` | `str` | `"auto"` | `auto`, `center`, `ports`: where edges attach to nodes. |
| `shared_ports_mode` | `str` | `"any"` | `any`, `minimize`, `none`: whether edges may share an attachment point. `none` gives each edge its own path. |
| `bidirectional_mode` | `str` | `"coalesce"` | `coalesce`, `separate`: draw `a->b` and `b->a` as one line or two. |
| `edge_glyph_preset` | `str` | `"default"` | `default`, `thick`, `double` |
| `edge_arrow_style` | `str` | `"ascii"` | `ascii`, `unicode`. ASCII output always uses `ascii`. |
| `edge_weight_attr` | `str` or `None` | `None` | Draw edges heavier by this edge attribute. Separate from `layout_weight_attr`. |
| `edge_weight_scale` | `str` | `"rank"` | `rank`, `log`, `linear` |
| `edge_weight_thresholds` | `tuple` of numbers or `None` | `None` | Explicit bin edges, e.g. `(10, 100)` or `"10,100"`. |

### Labels

| Field | Type | Default | Allowed values / meaning |
|---|---|---|---|
| `node_label_attr` | `str` or `None` | `None` | Node attribute to show instead of the node id. |
| `edge_label_attr` | `str` or `None` | `None` | Edge attribute to draw as the edge's label. A label that doesn't fit whole is listed under the diagram instead; see [edge-labels.md](edge-labels.md). |
| `use_labels` | `bool` | `False` | Shorthand for `node_label_attr="label", edge_label_attr="label"`. |
| `node_label_lines` | `tuple[str, ...]` | `()` | Build node labels from several attribute paths, one line each, e.g. `("name", "birt.date")`. |
| `node_label_sep` | `str` | `" "` | Joins the parts of one label line. |
| `node_label_max_lines` | `int` or `None` | `None` | Cap on label lines. Minimum 1. |
| `node_label_max_width` | `int` or `None` | `None` | Wrap labels so the whole node fits this many columns. Needs `bboxes` and `bbox_multiline_labels`. |
| `bbox_multiline_labels` | `bool` | `True` | Let boxes grow to hold multi-line labels. |
| `subgraph_fit_edge_labels` | `bool` | `False` | Grow subgraph boxes to include edge labels drawn outside them. |

### Colour and style

| Field | Type | Default | Allowed values / meaning |
|---|---|---|---|
| `ansi_colors` | `bool` | `False` | Turn colour on, for every output format. |
| `allow_ansi_in_ascii` | `bool` | `False` | Keep colour when glyphs are ASCII. |
| `use_ascii` | `bool` or `None` | `None` | `True`: ASCII glyphs. `False`: Unicode. `None`: Unicode, except on a Windows console that isn't UTF-8. |
| `edge_color_mode` | `str` | `"source"` | `source`: an edge takes its source node's colour. `target`: its target node's. `path`: each edge gets its own colour. `attr`: from `edge_color_rules`. (The CLI's `--colors none` is `ansi_colors=False`.) |
| `color_nodes` | `bool` | `True` | Colour nodes, not only edges. |
| `node_color` | `str` or `None` | `None` | One colour for all nodes; overrides style rules. |
| `label_color` | `str` or `None` | `None` | Colour for node and edge labels. |
| `subgraph_color` | `str` or `None` | `None` | Colour for subgraph borders and titles. |
| `edge_conflict_color` | `str` or `None` | `None` | Colour for marks where edges collide. |
| `style_rules` | `list[dict]` | `[]` | Conditional styling. See below. |
| `edge_color_rules` | `dict` | `{}` | Legacy form of `attr` colouring: `{"attr": {"value": "color"}}`. Prefer `style_rules`. |

### Output

| Field | Type | Default | Allowed values / meaning |
|---|---|---|---|
| `annotations` | `str` | `"auto"` | `auto`, `always`, `none`: notes phart adds when it can't draw something faithfully, such as a legend for binned edge weights or an edge label there was no room for. |
| `hidden_annotations` | `tuple[str, ...]` | `()` | Annotation kinds to leave out whatever the mode: `weight_legend`, `undrawn_edge`, `unplaced_edge_label`, `layout_hint`. |
| `whitespace_mode` | `str` | `"auto"` | `auto`, `ascii_space`, `nbsp`: the space character in text output. |

### Style rules

A rule is a dict:

```python
{"target": "edge", "when": 'role == "spouse" and v.sex == "M"', "set": {"color": "blue"}, "priority": 10}
```

- `target`: `node`, `edge`, `connector` or `panel_header`.
- `when`: a condition, grammar below.
- `set`: what to change. Nodes take `color`, `prefix`, `suffix`, `node_style`. Edges take `color`, `preset` and individual glyphs (`line_horizontal`, `corner_ul`, `arrow_up`, ...). Connectors and panel headers take `color`, `prefix`, `suffix`.
- `priority`: optional, default 0. Higher priorities are checked first, and the first matching rule sets each field.

The full reference, including every glyph key, is [style-rules-spec.md](architecture/style-rules-spec.md).

`when` grammar, loosest-binding first:

```
expr       := or_expr
or_expr    := and_expr ("or" and_expr)*
and_expr   := not_expr ("and" not_expr)*
not_expr   := "not" not_expr | comparison
comparison := operand [ op operand ]          # one comparison; a < b < c is an error
op         := "==" | "!=" | "<" | "<=" | ">" | ">=" | "in" | "not in"
operand    := name | "string" | 'string' | number | true | false | null
            | "[" operand ("," operand)* "]" | "(" expr ")"
name       := role | self.role | node.role | edge.role | u.sex | v.sex | a.b.c
```

- A bare name means `self.<name>`. On an edge rule, `u` and `v` are the edge's source and target nodes.
- A missing attribute is `null`.
- String comparison ignores case. `<`, `<=`, `>`, `>=` compare numbers only; a value that isn't a number never matches. Attributes read from DOT and GraphML are strings, so `weight > 5` matches `weight="10"`.
- A condition that is just a name is true when the attribute is truthy.
