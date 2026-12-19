# PHART 2.6.0 - PyPI Release Notes

This release brings phart 2.x to Python 3.10 and later, and reorganizes the documentation. Diagrams don't change.

## Behavior changes

- **Python 3.10 and later are supported**, not only 3.14. Since 2.0, phart required Python 3.14, so on 3.10-3.13 pip installed 1.1.4, the last release that allowed them; most installs were getting 1.1.4. On those Pythons, upgrading now brings every change since 1.1.4. phart is tested on 3.10, 3.11, 3.12, 3.13 and 3.14. If you pinned `phart==1.1.4` to install on an older Python, you can unpin it.

## Documentation

- **The README is short now**: what phart draws, install, a quick start, and links. Everything it used to hold moved, mostly word for word, into pages under [docs/](https://github.com/scottvr/phart/blob/main/docs/README.md): getting started, a user guide (CLI, Python, layout, large graphs, annotations, styling, output formats), integrations (NetworkX, DOT, GraphML, MCP and AI agents), and a [CLI reference](https://github.com/scottvr/phart/blob/main/docs/reference/cli.md) generated from `phart --help`.
- **Sample output in the docs is tested**: a test reruns each sample and fails when phart's output changes. Several samples had gone stale and are refreshed; one command in the CLI guide didn't run at all and is fixed.
- **[Projects using phart](https://github.com/scottvr/phart/blob/main/docs/about/used-by.md)**: applications, AI agents and tooling, and tools that offer phart among several renderers.
- **New example**: `examples/wiring_topology.py`, an ESP32-S3 wiring harness drawn as a block diagram, also on the README.
- Old links keep working: `LAYOUT-STRATEGIES.md` and `RAINBOW_COLORING.md` at the top of the repo point to their pages under `docs/`.

# PHART 2.5.0 - PyPI Release Notes

This release makes phart honest about what it can't draw, makes SVG output look like the terminal, and makes every drawing come out the same on every run. 2.4.0 was never published; its changes are included here (#50). Diagrams that were already drawn correctly don't change, except where listed under behavior changes.

## Behavior changes

- **SVG cells are shaped like a terminal's.** Every character used to sit in a square cell, which made lines look dashed, letters spaced out and boxes look like `[ ]`. Cells are now 0.6 wide and 1.125 tall (× `--svg-cell-size`) in `text` mode; `path` mode takes both from the font, so lines join exactly. SVG width and height change accordingly. `--svg-cell-aspect 1.0 --svg-line-height 1.0` (`cell_aspect=1.0, line_height=1.0`) gives the old output, byte for byte in `text` mode.
- **SVG `path` mode output is structured differently**: each glyph is defined once and placed with `<use xlink:href>`, so files are about a third the size. Glyphs sit on a common baseline (`_` used to float up and look like `-`). The font is recorded as `data-svg-font` with just the file name; `data-svg-font-path` used to write the font's full local path, including your user name, into every file.
- **DOT: only clusters are drawn as boxes**, as in Graphviz: subgraphs named `cluster…` (any case) or with `cluster=true`. Rank groups such as `{ rank = same; a; b }` and other plain subgraphs no longer draw stray boxes; their nodes and edges are unchanged. A cluster inside a plain subgraph still gets its box.
- **Notes can appear under the diagram** where phart used to lose information silently. They are [annotations](https://github.com/scottvr/phart/blob/main/README.md#annotations), printed with the drawing (also in SVG/HTML). If you parse phart's text output, `--annotations none` (`annotations="none"`) turns them off, or `--hide-annotation KIND` hides one kind.
- **`layout_strategy="vertical"` warns and uses `auto`** on anything but a 3-node directed graph. It used to position three nodes and drop the rest (a 26-node graph came out as 3 nodes), or crash on 2-node and undirected graphs. `auto` still uses it for 3-node graphs, unchanged.

## Fixes

- **Edge labels are never cut or overwritten.** Labels are placed after every edge and node is drawn, where they fit whole, trying the usual spots first. A label with no room is listed instead: `Edge label not shown (no room): a -> d: "SKIP"`. Before, that label came out as `K`, and on a dense graph most labels were lost or cut.
- **Edges that can't be drawn are reported.** When two nodes end up with no room between them for a line, the edge was skipped without a trace; self-loops were drawn under their own node. Across 2080 test renders, 263 lost at least one edge this way. Now: `Edge not drawn (no room): 3 -> 8`, or `(self-loop)`.
- **The same graph draws the same way on every run.** Three cases depended on Python's string hashing, which changes per process: undirected graphs in more than one piece (8 runs of one graph gave 5 different drawings), `--layout multipartite` (node order within a row), and DOT node names that differ only in case (`d`, `D`).
- **Partitioned output keeps labels of edges between panels.** Connector references carry them: `-> [P4] 0->26 "0>26"`.
- **`--layout kamada_kawai`** is accepted on the command line; only `kamada-kawai` was, though the docs and hints use both spellings.

## New

- `--svg-cell-aspect` and `--svg-line-height` (`render_svg(cell_aspect=, line_height=)`).
- Annotation kinds `unplaced-edge-label`, `undrawn-edge` and `layout-hint`. After 10 notes of one kind the rest are counted in one line; `--annotations always` lists them all, and `renderer.annotations` always has every one. The hint suggests what makes room: more spacing, panels, or another layout.
- **[docs/LAYOUT-STRATEGIES.md](https://github.com/scottvr/phart/blob/main/docs/LAYOUT-STRATEGIES.md)** is generated: every picture is phart's own SVG, with the command that produced it, from `examples/layout_strategies.py`. A test fails when any example's output changes.
- **[docs/edge-labels.md](https://github.com/scottvr/phart/blob/main/docs/edge-labels.md)**: what happens when labels don't fit, and how much each option helps, measured on a dense graph (`examples/labels_dense.py`).

## Known issues

- Edges can still be routed through other nodes, and same-rank edges along a row overlap: #41. Spacing, `--bboxes --edge-anchors ports --shared-ports none`, or a force-directed layout (`--layout kamada_kawai`) avoid many cases.
- Horizontal flows (`--flow left/right`) route edges between nodes the vertical way, which is the most common cause of `Edge not drawn`.
- `auto` still draws 3-node directed graphs with the old triad layout: one node on top, two below, so a chain `A -> B -> C` puts `B` on top.

# PHART 2.3.2 - PyPI Release Notes

## Fixes

- **SVG `path` mode keeps colours.** `--svg-text-mode path` / `render_svg(text_mode="path")` drew every glyph in the foreground colour, dropping node, edge, label and subgraph colours. It now draws the same colours as `text` mode.
- **SVG `path` mode output from a `.py` script is a complete SVG.** When `phart` ran a Python script with `--output-format svg --svg-text-mode path`, the output had no `<svg>` header or background.
- The `layout_strategy` error message listed `legacy`, which isn't accepted, and left out `auto`. `--output-format` help said `mmmd` for `mmd`.

## Docs (#48)

- **[docs/python-api.md](https://github.com/scottvr/phart/blob/main/docs/python-api.md)**: every `ASCIIRenderer` method and its parameters, every `LayoutOptions` field with its default and allowed values, the style-rule grammar, and a copy-paste recipe for a coloured SVG.
- **[docs/README.md](https://github.com/scottvr/phart/blob/main/docs/README.md)**: an index of the docs.
- `api-options.md` lists the `--colors` modes and the Python equivalents of `--output-format` and the `--svg-*` flags. `svg-renderer.md` states its requirements and colour behaviour up front. The layout strategy docs show the exact names to pass.

# PHART 2.3.1 - PyPI Release Notes

Fixes broken links on the PyPI project page. Five links in the README were relative, so on pypi.org they pointed at pages that don't exist: the release notes, the API options page, the style rules spec, the rainbow coloring notes and the SVG renderer docs. They now point at GitHub. No code changes.

A test now fails if the README gets a relative link again, or links to a file in this repository that doesn't exist. [CONTRIBUTING.md](https://github.com/scottvr/phart/blob/main/CONTRIBUTING.md) collects the documentation conventions and the release process.

# PHART 2.3.0 - PyPI Release Notes

This release fixes output that could mislead without saying so (dropped edges, overlapping nodes, ignored options), and adds a way to draw edge weights as line thickness.

## Behavior changes

- **`layer_spacing` now defaults to 3 in the API**, matching the CLI. At 2 there was room for one arrowhead between layers, so overlapping edges could overwrite each other's arrows (a directed cycle's back edge made `0->1` read as `1->0`). Pass `layer_spacing=2` for the old spacing.
- **`layer_spacing` below 2 raises `ValueError`** (#42). It used to drop every edge without a warning.
- **`ASCIIRenderer` keyword arguments now take effect.** `ASCIIRenderer(G, node_style=..., node_spacing=..., layer_spacing=...)` ignored all three, and other keywords (e.g. `from_dot(s, flow_direction="right")`) were discarded. Any `LayoutOptions` field can now be passed as a keyword; it is applied on top of `options=`, and a misspelled keyword raises `TypeError`.
- **Edge weights no longer move nodes by default.** The spring layout used a `weight` edge attribute (NetworkX's default) and kamada-kawai didn't, unless SciPy was missing. Opt in with `--layout-weight ATTR` / `layout_weight_attr`.
- **`--labels` falls back to the node id** (#35), or a `name`/`title` attribute, instead of showing an arbitrary attribute such as `subset=0`.

## Fixes

- **Left/right flow** spaces layers by node width (#44). Nodes used to overwrite each other (`[3]2]1]0]`), and edges vanished even when nodes fit.
- **`--layout multipartite`** without a `subset`/partition attribute layers DAGs by longest path (#36), so a node is never on the same rank as its parent.
- **Quoted DOT attributes** lose their quotes on load: `role="x"` used to be stored with the quote characters, so a style rule `role == "x"` never matched a `.dot` file.
- **`renderer.write_to_file()`** works again (removed by accident in 1.5.0).

## New

- **Edge weight as line thickness**: `--edge-weight ATTR` (`edge_weight_attr`). Unicode has three levels (`─ ━ ═`), ASCII two (`- =`). More distinct values than levels are binned (`--edge-weight-scale rank|log|linear`, or `--edge-weight-thresholds 10,100`) and a legend is added, e.g. `══ 1000   ━━ 10–100   ── 0–1   (edge weight)`.
- **Annotations**: notes phart adds to a diagram so it doesn't mislead, such as that legend. `--annotations auto|always|none`, `--hide-annotation KIND`, and `renderer.annotations` in the API. They print with the drawing (also in SVG/HTML), never on stderr.
- **Style rules** gain `<`, `<=`, `>`, `>=` (numeric strings compare as numbers) and `preset=thick|double|default` to restyle individual edges: `--style-rule 'edge: weight > 5 -> preset=thick'`.
- **ASCII heavy lines**: `=` across, `#` for vertical lines and joints. `--edge-glyph-preset thick` now also works in ASCII.
- **[docs/api-options.md](https://github.com/scottvr/phart/blob/main/docs/api-options.md)** lists the `LayoutOptions` equivalent of every CLI flag.
- New examples: `examples/routing_*.py` and `.dot`.

## Known issues

- Edges can still be routed through other nodes, and edge labels on overlapping edges can be cut or dropped: #41, with runnable examples. Separate ports (`--bboxes --edge-anchors ports --shared-ports none`) avoid many cases.
- Where several edges share a segment, it can show only one weight.

# PHART 2.2.1 - PyPI Release Notes

this release coalesces some changes to the ci/cd backend code and adds a new feature:

`--node-label-width COLS`

for constraining label width by hard-breaking lines at COLS width. works in conjunction with existing args for controllling how many lines of label can be inside a bounding box.

# PHART 2.0.6 - PyPI Release Notes

This release is a major jump from the previous long-lived PyPI package (`1.1.4`) and includes substantial feature growth, CLI expansion, rendering improvements, and stricter runtime expectations.

## Why `2.x`

- The package on PyPI is far behind current `main`.
- User-visible behavior and CLI capabilities have expanded significantly.
- Python runtime requirement is now newer (`>=3.14`).

## Highlights

- New constrained-layout paneling workflow for large graphs:
  - target canvas width/height
  - partition overlap and affinity controls
  - connector compaction and panel header modes
  - partition metadata export APIs
- Stronger labeling pipeline:
  - node and edge label controls
  - synthesized multiline labels from attribute paths
  - bbox multiline/singleline rendering controls
- Richer edge rendering controls:
  - shared-port policies
  - bidirectional coalesce/separate modes
  - edge glyph presets and arrow styles
- Improved color and styling controls:
  - style rules
  - per-surface color overrides (node/label/subgraph/collision)
- Expanded Mermaid output support:
  - flow direction support
  - nested subgraph output
  - safer escaping and better label emission
- Continued SVG/HTML and documentation improvements.

## CLI and DX Improvements

- Large expansion of CLI options for layout, labels, colors, and pagination.
- Better newline handling for CLI output (friendlier piping and shell tooling).
- Broader test coverage for new renderer/layout/CLI behavior.

## Compatibility / Breaking Notes

- Python requirement is now `>=3.14`.
- Some validation paths are stricter (invalid style-rule/glyph combinations fail fast).
- If you are upgrading from `1.1.4`, review CLI usage and defaults before rolling into production scripts.

## Upgrade Guidance

- Start by running your existing commands with `phart --help` open and compare flags.
- If you parse output downstream, validate with your real graphs first.
- Consider pinning to `2.0.6` initially before adopting newer releases.
