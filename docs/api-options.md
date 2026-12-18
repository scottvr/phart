# CLI flags and their API equivalents

Most of the examples in these docs use the `phart` command. Every layout and rendering flag sets a `LayoutOptions` field, so anything the CLI does is also available from Python:

```bash
phart --flow right --bboxes --edge-anchors ports --layer-spacing 4 graph.dot
```

```python
from phart import ASCIIRenderer, LayoutOptions

options = LayoutOptions(
    flow_direction="right",
    bboxes=True,
    edge_anchor_mode="ports",
    layer_spacing=4,
)
print(ASCIIRenderer.from_dot(open("graph.dot").read(), options=options).render())
```

Since 2.3.0 you can also pass any `LayoutOptions` field straight to `ASCIIRenderer`, e.g. `ASCIIRenderer(G, flow_direction="right", layer_spacing=4)`. Keywords are applied on top of `options=` if you give both, and a misspelled keyword raises `TypeError`.

For the methods of `ASCIIRenderer` and the full list of `LayoutOptions` fields, with defaults and allowed values, see [python-api.md](python-api.md).

The CLI and the API share the same defaults. When `phart` runs a Python script, flags you pass explicitly override the options the script sets.

## Flag to field

Flags that differ only in punctuation (`--node-spacing` and `node_spacing`) map directly. The **Notes** column covers the ones that are named differently or convert their value.

| CLI flag | `LayoutOptions` field(s) | Notes |
|---|---|---|
| `--style` | `node_style` | `NodeStyle.ROUND` or `"round"` |
| `--node-spacing` | `node_spacing` | |
| `--layer-spacing` | `layer_spacing` | Default 3; minimum 2 |
| `--charset` | `use_ascii`, `allow_ansi_in_ascii` | `ascii` is `use_ascii=True`; `unicode` is `use_ascii=False`; `ansi` is `use_ascii=True, allow_ansi_in_ascii=True` |
| `--ascii` | `use_ascii`, `allow_ansi_in_ascii` | `use_ascii=True` |
| `--binary-tree` | `binary_tree_layout` | `True` |
| `--layout`, `--layout-strategy` | `layout_strategy` | Either spelling works in both: `--layout kamada_kawai` or `kamada-kawai` is `layout_strategy="kamada_kawai"` |
| `--constrained` | `constrained` | |
| `--node-order` | `node_order_mode` | |
| `--node-order-attr` | `node_order_attr` | |
| `--node-order-reverse` | `node_order_reverse` | |
| `--layout-weight` | `layout_weight_attr` | Edge attribute spring/kamada-kawai use for placement; `None` = weights never move nodes |
| `--flow`, `--flow-direction` | `flow_direction` | `"down"`, `"up"`, `"left"`, `"right"` |
| `--target-canvas-width` | `target_canvas_width` | |
| `--target-canvas-height` | `target_canvas_height` | |
| `--partition-overlap` | `partition_overlap` | |
| `--partition-affinity-strength` | `partition_affinity_strength` | |
| `--cross-partition-edge-style` | `cross_partition_edge_style` | |
| `--connector-compaction` | `connector_compaction` | |
| `--partition-order` | `partition_order` | |
| `--panel-headers` | `panel_header_mode` | |
| `--connector-ref` | `connector_ref_mode` | |
| `--bboxes`, `--bbox` | `bboxes` | `True` |
| `--hpad` | `hpad` | |
| `--vpad` | `vpad` | |
| `--uniform`, `--size-to-widest` | `uniform` | `True` |
| `--edge-anchors` | `edge_anchor_mode` | e.g. `"ports"` |
| `--shared-ports` | `shared_ports_mode` | e.g. `"none"` |
| `--bidirectional-mode` | `bidirectional_mode` | |
| `--labels` | `use_labels`, `node_label_attr`, `edge_label_attr` | Same as `node_label_attr="label", edge_label_attr="label"` |
| `--node-labels [ATTR]` | `node_label_attr` | Default attribute `"label"` |
| `--edge-labels [ATTR]` | `edge_label_attr` | Default attribute `"label"` |
| `--node-label-lines` | `node_label_lines` | Tuple of attribute paths, e.g. `("name", "birt.date")` |
| `--node-label-sep` | `node_label_sep` | |
| `--node-label-max-lines` | `node_label_max_lines` | |
| `--node-label-width` | `node_label_max_width` | Named differently |
| `--bbox-multiline-labels` | `bbox_multiline_labels` | `True` |
| `--bbox-singleline-labels` | `bbox_multiline_labels` | `False` |
| `--subgraph-fit-edge-labels` | `subgraph_fit_edge_labels` | |
| `--colors MODE` | `ansi_colors`, `edge_color_mode` | `ansi_colors=True, edge_color_mode=MODE`. Modes: `source` (edge takes its source node's colour), `target` (its target's), `path` (each edge its own colour), `attr` (from `edge_color_rules`/`style_rules`). `none` is `ansi_colors=False` |
| `--no-color-nodes` | `color_nodes` | `False` |
| `--node-color` | `node_color` | |
| `--label-color` | `label_color` | |
| `--subgraph-color` | `subgraph_color` | |
| `--collision-color` | `edge_conflict_color` | Named differently |
| `--edge-glyph-preset` | `edge_glyph_preset` | `"default"`, `"thick"`, `"double"` |
| `--edge-arrow-style` | `edge_arrow_style` | |
| `--edge-weight` | `edge_weight_attr` | Draw edges heavier by this attribute |
| `--edge-weight-scale` | `edge_weight_scale` | `"rank"`, `"log"`, `"linear"` |
| `--edge-weight-thresholds` | `edge_weight_thresholds` | `(10, 100)` or `"10,100"` |
| `--annotations` | `annotations` | `"auto"`, `"always"`, `"none"` |
| `--hide-annotation KIND` | `hidden_annotations` | Tuple of kinds, e.g. `("weight_legend",)` |
| `--edge-color-rule` | `edge_color_rules` | Legacy; prefer `style_rules` |
| `--style-rule RULE` | `style_rules` | A list of dicts, see below |
| `--style-rules-file FILE` | `style_rules` | Same list, loaded from a file |
| `--whitespace` | `whitespace_mode` | |

### Style rules

On the command line a rule is one string, `<target>: <predicate> -> key=value[,key=value...]`. In Python it is a dict:

```bash
phart --style-rule 'edge: weight > 5 -> preset=thick' graph.dot
```

```python
LayoutOptions(
    style_rules=[
        {"target": "edge", "when": "weight > 5", "set": {"preset": "thick"}},
    ]
)
```

See [style-rules-spec.md](architecture/style-rules-spec.md) for the expression language.

## Flags with no `LayoutOptions` field

Output format, file and paging flags (`--output-format`, `--output`, `--paginate-*`, `--select-output-page-*`, `--list-pages`, `--write-pages`, `--function`, `--version`, and the `--svg-*` ones) control the `phart` command itself. In Python, call the matching method instead: `render()`, `render_svg()`, `render_html()`, `render_ditaa()`, `render_latex_markdown()`, `mermaid_out()`, `write_to_file()`. Their parameters are in [python-api.md](python-api.md#rendering).

| CLI flag | Python |
|---|---|
| `--output-format svg` | `render_svg()` |
| `--output-format html` | `render_html()` |
| `--output-format ditaa` | `render_ditaa()` |
| `--output-format ditaa-puml` | `render_ditaa(wrap_plantuml=True)` |
| `--output-format latex-markdown` | `render_latex_markdown()` |
| `--output-format mmd` | `mermaid_out()` |
| `--svg-cell-size` | `render_svg(cell_px=...)` |
| `--svg-font-family` | `render_svg(font_family=...)` |
| `--svg-text-mode` | `render_svg(text_mode=...)` |
| `--svg-font-path` | `render_svg(font_path=...)` |
| `--svg-fg` | `render_svg(fg_color=...)`, `render_html(fg_color=...)`, `render_latex_markdown(fg_color=...)` |
| `--svg-bg` | `render_svg(bg_color=...)`, `render_html(bg_color=...)` |
| `--svg-cell-aspect` | `render_svg(cell_aspect=...)` |
| `--svg-line-height` | `render_svg(line_height=...)` |
