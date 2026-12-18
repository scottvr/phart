# Graphviz / DOT

- DOT file support
- requires pydot
- Subgraphs are drawn as boxes the way Graphviz draws them: only clusters (a name starting with `cluster`, or `cluster=true`). Other subgraphs, such as `{ rank = same; a; b; }`, are read but not boxed.

See [installation](../getting-started/installation.md#dot-files-need-pydot) for pydot.

## DOT Example

```bash
$ python
>>> from phart import ASCIIRenderer
>>> import networkx as nx
>>> dot = '''
... digraph G {
...     A -> B
...     B -> C
... }
... '''
>>> renderer = ASCIIRenderer.from_dot(dot)
>>> print(renderer.render())
[A]
 │
 ↓
[B]
 │
 ↓
[C]
```

## Note on DOT format support:

PHART uses pydot for DOT format support. When processing DOT strings containing
multiple graph definitions, only the first graph will be rendered. For more
complex DOT processing needs, you can convert your graphs using NetworkX's
various graph reading utilities before passing them to PHART.
