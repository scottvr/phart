# Using phart from Python

Build a NetworkX graph, wrap it in an `ASCIIRenderer`, and ask for the output you want:

```python
import networkx as nx
from phart import ASCIIRenderer, LayoutOptions

G = nx.DiGraph([("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")])
renderer = ASCIIRenderer(G, options=LayoutOptions(bboxes=True))

print(renderer.render())              # text, as in the terminal
svg = renderer.render_svg()           # the same drawing as SVG
html = renderer.render_html()         # ... or HTML
mermaid = renderer.mermaid_out()      # a Mermaid flowchart of the graph
renderer.write_to_file("graph.txt")
```

Every `--flag` on the command line is a `LayoutOptions` field; [api-options.md](../api-options.md) maps one to the other. You can also pass fields straight to the constructor: `ASCIIRenderer(G, bboxes=True, layer_spacing=4)`.

Graphs can come from other formats too: `ASCIIRenderer.from_dot(text)` reads a DOT string ([Graphviz / DOT](../integrations/dot.md)), and `ASCIIRenderer.from_graphml(path)` a GraphML file ([GraphML](../integrations/graphml.md)).

After `render()`, `renderer.annotations` lists any notes phart added to the drawing ([annotations](annotations.md)), and for large graphs drawn in panels, `get_partition_plan()` and `export_partition_metadata()` describe the panels ([large graphs](large-graphs.md)).

The full reference, with every method's parameters and every `LayoutOptions` field's default and allowed values, is [python-api.md](../python-api.md).

## Measuring an edge's route

- `get_edge_route_length()` is in canvas grid units: one unit per character cell step in the renderer’s virtual grid. Concretely, it returns abs(dx) + abs(dy) between the final chosen edge anchors, so it is “orthogonal steps,” not a geometric or graph-theoretic distance.

You probably won't need it.
