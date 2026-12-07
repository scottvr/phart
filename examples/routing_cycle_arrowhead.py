#!/usr/bin/env python3
"""In a directed cycle, the back edge's arrowhead overwrites a forward edge's.

0->1->2->3->0: the back edge 3->0 runs up the same column through 1 and 2.
Its '^' lands on the cell where 0->1 drew 'v', so the render reads as 1->0
and 3->0 is not visible at all.
"""

import networkx as nx
from phart import ASCIIRenderer, LayoutOptions


def show(title: str, graph: nx.DiGraph, options: LayoutOptions) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)
    print(ASCIIRenderer(graph, options=options).render())


def main() -> None:
    G = nx.cycle_graph(4, create_using=nx.DiGraph)

    print("Edges:", ", ".join(f"{u}->{v}" for u, v in G.edges))

    show("Default options", G, LayoutOptions())

    show(
        "Issue #37 recipe: bboxes + ports + no shared ports",
        G,
        LayoutOptions(
            bboxes=True,
            edge_anchor_mode="ports",
            shared_ports_mode="none",
            hpad=2,
        ),
    )


if __name__ == "__main__":
    main()
