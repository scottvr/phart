#!/usr/bin/env python3
"""Edge labels are cut or dropped when their edge overlaps another edge.

Every edge here has a label. Check each one against the expected list that
is printed above each render.
"""

import networkx as nx
from phart import ASCIIRenderer, LayoutOptions


def show(title: str, graph: nx.Graph, options: LayoutOptions) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)
    print("Expected labels:")
    for u, v, data in graph.edges(data=True):
        print(f"  {u} -> {v}: {data['w']}")
    print()
    print(ASCIIRenderer(graph, options=options).render())


def main() -> None:
    # The Issue #37 graph, plus a label on every edge.
    chain = nx.DiGraph()
    chain.add_edge("a", "b", w="ab")
    chain.add_edge("b", "c", w="bc")
    chain.add_edge("c", "d", w="cd")
    chain.add_edge("a", "d", w="SKIP")

    show(
        "Issue #37 graph with labels, #37 recipe",
        chain,
        LayoutOptions(
            bboxes=True,
            edge_anchor_mode="ports",
            shared_ports_mode="none",
            hpad=2,
            edge_label_attr="w",
        ),
    )

    # K4: nodes 1-3 share a rank, so edges 1-3 and 2-3 overlap 1-2 and 2-3.
    k4 = nx.complete_graph(4)
    nx.set_edge_attributes(k4, {(u, v): f"{u}{v}" for u, v in k4.edges}, "w")

    show("K4 with labels, default options", k4, LayoutOptions(edge_label_attr="w"))


if __name__ == "__main__":
    main()
