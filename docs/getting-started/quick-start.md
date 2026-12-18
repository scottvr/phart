# Quick start

Install from PyPI:

```bash
pip install phart
```

Render a graph file:

```bash
phart graph.dot
```

Render from a Python script that builds a graph:

```bash
phart your_graph_script.py
```

See `phart --help` for full CLI options.

## From Python

phart can be used **programmatically**:

```python
import networkx as nx
from phart import ASCIIRenderer, NodeStyle

def demonstrate_basic_graph():
    print("\nBasic Directed Graph:")
    G = nx.DiGraph()
    G.add_edges_from([("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")])

    renderer = ASCIIRenderer(G)
    print(renderer.render())
```

which will output this very underwhelming diagram:

<!-- sample-output: python demonstrate_basic_graph() -->

```
Basic Directed Graph:
   [A]
 ┌──┴───┐
 v      v
[B]    [C]
 └──┬───┘
    v
   [D]
```

### Let's try another one

Let's make a simple balanced tree:

```bash
$ cat > balanced_tree.py
```

```python
import networkx as nx
from phart import ASCIIRenderer, NodeStyle
G = nx.balanced_tree(2, 2, create_using=nx.DiGraph)
renderer = ASCIIRenderer(G, node_style=NodeStyle.SQUARE)
print(renderer.render())
```

and when we run that tiny script, we see:

```bash
$ python balanced_tree.py
```

<!-- sample-output: python -->

```
          [0]
    ┌──────┴──────┐
    v             v
   [1]           [2]
 ┌──┴───┐      ┌──┴───┐
 v      v      v      v
[3]    [4]    [5]    [6]
```

## A graph with a cycle

```python
import networkx as nx
from phart import ASCIIRenderer

def create_circular_deps():
    """Create a dependency graph with circular references."""
    G = nx.DiGraph()

    # Circular dependency example
    dependencies = {
        "package_a": ["package_b", "requests"],
        "package_b": ["package_c"],
        "package_c": ["package_a"],  # Creates cycle
        "requests": ["urllib3", "certifi"],
    }

    for package, deps in dependencies.items():
        for dep in deps:
            G.add_edge(package, dep)

    return G

def main():
    # Circular dependencies
    print("\nCircular Dependencies:")
    G = create_circular_deps()
    renderer = ASCIIRenderer(G)
    print(renderer.render())

if __name__ == "__main__":
    main()
```

This will output:

<!-- sample-output: python -->

```
Circular Dependencies:
             [package_a]
           ┌──────^───────┐
           v      │       v
      [package_b] │  [requests]
    ┌──────┴──────┼───────┴─────┐
    v             v             v
[certifi]    [package_c]    [urllib3]
```

You can also run `phart yourscript.py` and tweak the output variables via command-line arguments.

We might want to tweak the spacing, the character set, add some bounding boxes, etc. The phart cli is your friend for experimenting with styling.

The renderer shows edge direction using arrows:

- v : downward flow
- ^ : upward flow
- &gt; or < : horizontal flow

Speaking of "circular", there are examples of the Circular Layout strategy, among many others in docs dedicated to that purpose.

See [LAYOUT-STRATEGIES.md](../LAYOUT-STRATEGIES.md) in the repo for these demos.
