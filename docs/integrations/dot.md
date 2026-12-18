# Graphviz / DOT

- DOT file support
- requires pydot
- Subgraphs are drawn as boxes the way Graphviz draws them: only clusters (a name starting with `cluster`, or `cluster=true`). Other subgraphs, such as `{ rank = same; a; b; }`, are read but not boxed.

See [installation](../getting-started/installation.md#dot-files-need-pydot) for pydot.

## DOT Example

```python
from phart import ASCIIRenderer

dot = """
digraph G {
    A -> B
    B -> C
    C -> D
}
"""
renderer = ASCIIRenderer.from_dot(dot)
print(renderer.render())
```

<!-- sample-output: python -->

```
[A]
 │
 v
[B]
 │
 v
[C]
 │
 v
[D]
```

## Note on DOT format support:

PHART uses pydot for DOT format support. When processing DOT strings containing
multiple graph definitions, only the first graph will be rendered. For more
complex DOT processing needs, you can convert your graphs using NetworkX's
various graph reading utilities before passing them to PHART.
