"""Renders must not misstate the graph (issue #41).

Each case is checked with tests/routing_oracle.py: arrowheads survive, every
edge stays visible, no edge passes under another node's text, and labels
are intact. Cases marked expectedFailure are the known #41 bugs; remove the
marker as each one is fixed.
"""

import unittest

import networkx as nx  # type: ignore

from phart import ASCIIRenderer, LayoutOptions

from .routing_oracle import find_problems, trace_render

FLOWS = ("down", "up", "left", "right")

# The issue #37 recipe: boxes, separate ports, no shared ports.
RECIPE = dict(bboxes=True, edge_anchor_mode="ports", shared_ports_mode="none", hpad=2)


def problems(graph: nx.Graph, **options) -> list:
    opts = LayoutOptions(use_ascii=False, **options)
    trace = trace_render(ASCIIRenderer(graph, options=opts))
    return find_problems(trace)


def labelled_chain() -> nx.DiGraph:
    """The #37 graph with edge labels (examples/routing_label_clash.py)."""
    g = nx.DiGraph()
    g.add_edge("a", "b", w="ab")
    g.add_edge("b", "c", w="bc")
    g.add_edge("c", "d", w="cd")
    g.add_edge("a", "d", w="SKIP")
    return g


def labelled_k4() -> nx.Graph:
    g = nx.complete_graph(4)
    for u, v in g.edges():
        g[u][v]["w"] = f"{min(u, v)}{max(u, v)}"
    return g


def issue_36_graph() -> nx.DiGraph:
    return nx.DiGraph([("a", "b"), ("b", "c"), ("c", "d"), ("s", "c")])


class TestCorrectRendersStayCorrect(unittest.TestCase):
    """Graphs phart already draws faithfully. These guard the oracle against
    false alarms, and the fixes against regressions."""

    def test_simple_graphs_in_every_flow(self):
        graphs = {
            "chain": nx.DiGraph([("a", "b"), ("b", "c")]),
            "tree": nx.balanced_tree(2, 2, create_using=nx.DiGraph),
            "diamond": nx.DiGraph([("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")]),
            "bidirectional": nx.DiGraph([("a", "b"), ("b", "a")]),
            "undirected path": nx.path_graph(4),
            "undirected star": nx.star_graph(3),
        }
        for name, graph in graphs.items():
            for flow in FLOWS:
                for extra in ({}, {"bboxes": True}, RECIPE):
                    with self.subTest(graph=name, flow=flow, options=extra):
                        self.assertEqual(
                            problems(graph, flow_direction=flow, **extra), []
                        )

    def test_cycle_with_recipe_runs_legibly_through_boxes(self):
        # The back edge passes through boxes 1 and 2, but stays visible and
        # both arrowheads survive: acceptable by design.
        graph = nx.cycle_graph(4, create_using=nx.DiGraph)
        self.assertEqual(problems(graph, **RECIPE), [])


class TestIssue41(unittest.TestCase):
    @unittest.expectedFailure
    def test_same_rank_edges_do_not_pass_through_nodes(self):
        self.assertEqual(problems(nx.complete_graph(5)), [])

    @unittest.expectedFailure
    def test_same_rank_edges_keep_arrowheads_with_recipe(self):
        self.assertEqual(problems(nx.complete_graph(5), **RECIPE), [])

    @unittest.expectedFailure
    def test_cycle_back_edge_is_visible_in_every_flow(self):
        graph = nx.cycle_graph(4, create_using=nx.DiGraph)
        for flow in FLOWS:
            with self.subTest(flow=flow):
                self.assertEqual(problems(graph, flow_direction=flow), [])

    @unittest.expectedFailure
    def test_cycle_back_edge_at_minimum_layer_spacing(self):
        graph = nx.cycle_graph(4, create_using=nx.DiGraph)
        self.assertEqual(problems(graph, layer_spacing=2), [])

    @unittest.expectedFailure
    def test_skip_edge_label_is_not_cut(self):
        self.assertEqual(problems(labelled_chain(), edge_label_attr="w", **RECIPE), [])

    @unittest.expectedFailure
    def test_k4_labels_are_intact(self):
        self.assertEqual(problems(labelled_k4(), edge_label_attr="w"), [])

    @unittest.expectedFailure
    def test_skip_edge_does_not_read_as_ending_at_intermediate_node(self):
        self.assertEqual(problems(issue_36_graph()), [])

    @unittest.expectedFailure
    def test_skip_edge_multipartite(self):
        self.assertEqual(problems(issue_36_graph(), layout_strategy="multipartite"), [])


if __name__ == "__main__":
    unittest.main()
