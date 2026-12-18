"""When edge labels don't fit: what phart does, and what makes room.

Renders a small labelled grid with default options and with more spacing,
then counts unplaced labels on a denser graph under each remedy. The
output is what docs/edge-labels.md shows.

    python examples/labels_dense.py
"""

import string

import networkx as nx

from phart import ASCIIRenderer, LayoutOptions


def road_grid() -> nx.DiGraph:
    """12 junctions on a 3x4 grid, each road labelled with its length."""
    grid = nx.convert_node_labels_to_integers(nx.grid_2d_graph(3, 4))
    graph = nx.DiGraph()
    for k, (u, v) in enumerate(sorted(grid.edges())):
        graph.add_edge(
            string.ascii_uppercase[u],
            string.ascii_uppercase[v],
            km=str(3 + (k * 7) % 17),
        )
    return graph


def dense_dag() -> nx.DiGraph:
    """26 nodes, 41 labelled edges: far more than fits by default."""
    dag = nx.gnp_random_graph(30, 0.1, seed=3, directed=True)
    graph = nx.DiGraph((u, v) for u, v in dag.edges() if u < v)
    for u, v in graph.edges():
        graph[u][v]["km"] = f"{u}>{v}"
    return graph


REMEDIES = {
    "default": {},
    "--node-spacing 8": {"node_spacing": 8},
    "--layer-spacing 6": {"layer_spacing": 6},
    "--node-spacing 8 --layer-spacing 6": {"node_spacing": 8, "layer_spacing": 6},
    "--flow right": {"flow_direction": "right"},
    "--constrained --target-canvas-width 30": {
        "constrained": True,
        "target_canvas_width": 30,
    },
    "--constrained --target-canvas-width 30 --node-spacing 8 --layer-spacing 6": {
        "constrained": True,
        "target_canvas_width": 30,
        "node_spacing": 8,
        "layer_spacing": 6,
    },
    "--layout kamada_kawai": {"layout_strategy": "kamada_kawai"},
    "--layout spring": {"layout_strategy": "spring"},
    "--layout circular": {"layout_strategy": "circular"},
}


def render(graph: nx.DiGraph, **options) -> ASCIIRenderer:
    renderer = ASCIIRenderer(
        graph, options=LayoutOptions(use_ascii=False, edge_label_attr="km", **options)
    )
    print(renderer.render())
    return renderer


def unplaced(graph: nx.DiGraph, **options) -> int:
    renderer = ASCIIRenderer(
        graph, options=LayoutOptions(use_ascii=False, edge_label_attr="km", **options)
    )
    renderer.render()
    return sum(1 for note in renderer.annotations if note.kind == "unplaced_edge_label")


if __name__ == "__main__":
    grid = road_grid()
    print("=== Road grid, default options")
    render(grid)
    print("=== Road grid, --node-spacing 8 --layer-spacing 6")
    render(grid, node_spacing=8, layer_spacing=6)

    dag = dense_dag()
    print(
        f"=== Dense graph ({dag.number_of_nodes()} nodes, "
        f"{dag.number_of_edges()} labelled edges): labels not shown"
    )
    for name, options in REMEDIES.items():
        print(f"{unplaced(dag, **options):3d}  {name}")
