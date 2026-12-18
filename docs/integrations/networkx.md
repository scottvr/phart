# NetworkX

phart draws NetworkX graphs: `nx.DiGraph` and `nx.Graph` (multigraphs are accepted too). Any graph NetworkX can build or read, phart can draw:

```python
import networkx as nx
from phart import ASCIIRenderer

G = nx.balanced_tree(2, 2, create_using=nx.DiGraph)
print(ASCIIRenderer(G).render())
```

Node and edge attributes carry through:

- `label` on a node or edge is shown with `--labels` (`node_labels=True`, `edge_labels=True`); other attributes can be shown or combined into multi-line labels ([styling](../guide/styling.md)).
- `color` on an edge is used with `--colors attr` (`edge_color_mode="attr"`).
- Any attribute can drive colours, glyphs and decorations through [style rules](../architecture/style-rules-spec.md), e.g. `--style-rule 'edge: weight > 5 -> preset=thick'`.
- A numeric edge attribute can set line thickness: `--edge-weight weight` ([styling](../guide/styling.md#edge-weights-as-line-thickness-230)).

phart also reads [DOT](dot.md) and [GraphML](graphml.md) files, and Python scripts that build a graph ([CLI](../guide/cli.md#python-files)).

For more examples, the NetworkX gallery's [rainbow coloring](../rainbow-coloring.md) graph, drawn by phart, and [`examples/networkx_integration.py`](https://github.com/scottvr/phart/blob/main/examples/networkx_integration.py).
