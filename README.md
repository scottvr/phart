# phart

**PHART:** The Python Hierarchical ASCII Representation Tool - A Pure Python tool for graph visualization via charts and diagrams rendered in ASCII.

It draws NetworkX graphs, DOT and GraphML files as text, in plain ASCII or Unicode line art, with optional colour, and can write the same drawing as SVG, HTML, Mermaid or LaTeX. Every picture below is phart's own output of the command shown with it.

- Current PyPI release: `2.5.0`
- Previous long-lived PyPI release: `1.1.4`
- Release notes: [PYPI-RELEASE-NOTES.md](https://github.com/scottvr/phart/blob/main/PYPI-RELEASE-NOTES.md)
- All documentation, by topic: [docs/README.md](https://github.com/scottvr/phart/blob/main/docs/README.md)

A complete graph of 13 nodes, coloured by distance around the circle (after the NetworkX gallery's [rainbow coloring](https://github.com/scottvr/phart/blob/main/docs/rainbow-coloring.md)):

<!-- phart-example: home-rainbow -->

```bash
phart --bbox --layout circular --node-spacing 3 --edge-anchors ports --shared-ports minimize --vpad 2 --hpad 5 --layer-spacing 3 --node-color white examples/nx-complete_graph.py
```

<img alt="a complete graph of 13 nodes in a circle, edges coloured by distance" src="https://raw.githubusercontent.com/scottvr/phart/main/docs/images/home/home-rainbow.svg" />
<!-- /phart-example -->

A microcontroller wiring harness as a block diagram, pin numbers in the boxes:

<!-- phart-example: home-wiring -->

```bash
phart --edge-arrow-style unicode examples/wiring_topology.py -- --color
```

<img alt="an ESP32-S3 wiring harness as a block diagram, coloured by net" src="https://raw.githubusercontent.com/scottvr/phart/main/docs/images/home/home-wiring.svg" />
<!-- /phart-example -->

The Unix family tree, from a DOT file:

<!-- phart-example: home-unix -->

```bash
phart --bboxes --edge-arrow-style unicode examples/unix.gv.txt
```

<img alt="Unix family tree" src="https://raw.githubusercontent.com/scottvr/phart/main/docs/images/home/home-unix.svg" />
<!-- /phart-example -->

More: [layout strategies](https://github.com/scottvr/phart/blob/main/docs/LAYOUT-STRATEGIES.md), with every layout drawn on the same graphs.

## Installation

Requires Python >= 3.10 and NetworkX >= 3.3.

```bash
pip install phart
```

Optional extras: `phart[examples]` for DOT files (pydot), `phart[svg]` for SVG glyph outlines, or `phart[all]`. See [installation](https://github.com/scottvr/phart/blob/main/docs/getting-started/installation.md).

## Quick start

From the command line, draw a graph file, or a Python script that builds one:

```bash
phart graph.dot
phart your_graph_script.py --bboxes --colors source
```

From Python:

```python
import networkx as nx
from phart import ASCIIRenderer

G = nx.DiGraph([("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")])
print(ASCIIRenderer(G).render())
```

```
   [A]
 ┌──┴───┐
 v      v
[B]    [C]
 └──┬───┘
    v
   [D]
```

More in the [quick start](https://github.com/scottvr/phart/blob/main/docs/getting-started/quick-start.md).

## Documentation

- **Getting started:** [installation](https://github.com/scottvr/phart/blob/main/docs/getting-started/installation.md), [quick start](https://github.com/scottvr/phart/blob/main/docs/getting-started/quick-start.md)
- **User guide:** [the CLI](https://github.com/scottvr/phart/blob/main/docs/guide/cli.md), [Python](https://github.com/scottvr/phart/blob/main/docs/guide/python.md), [layout and routing](https://github.com/scottvr/phart/blob/main/docs/guide/layout.md), [large and dense graphs](https://github.com/scottvr/phart/blob/main/docs/guide/large-graphs.md), [styling](https://github.com/scottvr/phart/blob/main/docs/guide/styling.md), [output formats](https://github.com/scottvr/phart/blob/main/docs/guide/output-formats.md), [annotations](https://github.com/scottvr/phart/blob/main/docs/guide/annotations.md)
- **Integrations:** [NetworkX](https://github.com/scottvr/phart/blob/main/docs/integrations/networkx.md), [Graphviz / DOT](https://github.com/scottvr/phart/blob/main/docs/integrations/dot.md), [GraphML](https://github.com/scottvr/phart/blob/main/docs/integrations/graphml.md), [MCP and AI agents](https://github.com/scottvr/phart/blob/main/docs/integrations/mcp.md)
- **Reference:** [CLI options](https://github.com/scottvr/phart/blob/main/docs/reference/cli.md), [Python API](https://github.com/scottvr/phart/blob/main/docs/python-api.md), [CLI flag to Python option](https://github.com/scottvr/phart/blob/main/docs/api-options.md), [style rules](https://github.com/scottvr/phart/blob/main/docs/architecture/style-rules-spec.md)
- **About:** [why "PHART"?](https://github.com/scottvr/phart/blob/main/docs/about/why-phart.md), [history](https://github.com/scottvr/phart/blob/main/docs/about/history.md), [projects using phart](https://github.com/scottvr/phart/blob/main/docs/about/used-by.md), [contributing](https://github.com/scottvr/phart/blob/main/CONTRIBUTING.md)

### Annotations

phart adds a note under the drawing when it would otherwise lose information, such as an edge label with no room (`Edge label not shown (no room): a -> d: "SKIP"`) or an edge it couldn't draw. `--annotations none` turns them off; see [annotations](https://github.com/scottvr/phart/blob/main/docs/guide/annotations.md) for the kinds and settings.

#### I hope you enjoy it, and include many surprising plain-text diagrams in your next paper/book/website/video. Let me know if you do something cool with it, or if it breaks on your graph.

## License

MIT License
