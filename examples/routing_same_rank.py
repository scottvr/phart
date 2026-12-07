#!/usr/bin/env python3
"""Same-rank edges between non-adjacent nodes pass through the nodes between them.

A complete graph puts every node but the first on one rank. Edges such as 1-3
and 1-4 run along that rank, so they cross nodes 2 and 3. More spacing or
padding only makes the boxes bigger; the route still runs through them.
"""

import networkx as nx
from phart import ASCIIRenderer, LayoutOptions


def show(title: str, graph: nx.Graph, options: LayoutOptions) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)
    print(ASCIIRenderer(graph, options=options).render())


def main() -> None:
    G = nx.complete_graph(5)

    print("K5: every pair of nodes 0-4 is connected (10 edges).")
    print("Look for edges 1-3, 1-4 and 2-4 crossing nodes 2 and 3.")

    show("Default options", G, LayoutOptions())

    issue37 = dict(
        bboxes=True,
        edge_anchor_mode="ports",
        shared_ports_mode="none",
        hpad=2,
    )
    show(
        "Issue #37 recipe: bboxes + ports + no shared ports",
        G,
        LayoutOptions(**issue37),
    )

    show(
        "Issue #37 recipe + generous spacing (node 10, layer 8, vpad 1)",
        G,
        LayoutOptions(**issue37, node_spacing=10, layer_spacing=8, vpad=1),
    )


if __name__ == "__main__":
    main()
