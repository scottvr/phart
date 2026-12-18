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


class TestEdgeLabelPlacement(unittest.TestCase):
    def renderer(self, graph, **options):
        opts = LayoutOptions(use_ascii=False, edge_label_attr="w", **options)
        return ASCIIRenderer(graph, options=opts)

    def test_label_with_no_room_is_reported_not_cut(self):
        renderer = self.renderer(labelled_chain(), **RECIPE)
        diagram, _, notes = renderer.render().partition("\n\n")
        self.assertNotIn("K", diagram)
        self.assertIn('Edge label not shown (no room): a -> d: "SKIP"', notes)
        kinds = [note.kind for note in renderer.annotations]
        self.assertIn("unplaced_edge_label", kinds)

    def test_report_can_be_hidden(self):
        for options in (
            {"annotations": "none"},
            {"hidden_annotations": ("unplaced-edge-label",)},
        ):
            with self.subTest(options=options):
                text = self.renderer(labelled_chain(), **RECIPE, **options).render()
                self.assertNotIn("SKIP", text)
                self.assertNotIn("K", text)

    def test_report_is_in_svg_output_too(self):
        svg = self.renderer(labelled_chain(), **RECIPE).render_svg()
        for char in "SKIP":
            self.assertIn(f">{char}</text>", svg)

    def test_labels_that_fit_are_drawn_where_they_always_were(self):
        graph = nx.DiGraph()
        graph.add_edge("a", "b", w="ab")
        graph.add_edge("a", "c", w="ac")
        self.assertEqual(
            self.renderer(graph).render(),
            "   [a]\n ┌ab┴ac─┐\n v      v\n[b]    [c]\n\n",
        )

    def test_label_does_not_touch_an_arrowhead(self):
        graph = nx.DiGraph()
        graph.add_edge("b", "c", w="bc")
        graph.add_edge("a", "b", w="ab")
        text = self.renderer(graph, **RECIPE).render()
        self.assertNotIn("bc^", text)
        self.assertNotIn("^bc", text)
        self.assertIn("bc", text)

    def test_partitioned_render_keeps_every_label(self):
        # Edges between panels are drawn only as connector references, so
        # those references must carry the label.
        dag = nx.gnp_random_graph(30, 0.1, seed=3, directed=True)
        graph = nx.DiGraph((u, v) for u, v in dag.edges() if u < v)
        for u, v in graph.edges():
            graph[u][v]["w"] = f"L{u}_{v}L"
        renderer = self.renderer(
            graph,
            constrained=True,
            target_canvas_width=30,
            node_spacing=8,
            layer_spacing=6,
        )
        text = renderer.render()
        plan = renderer.get_partition_plan()
        self.assertGreater(len(plan.cross_partition_edges), 0)
        notes = " ".join(note.text for note in renderer.annotations)
        for u, v in graph.edges():
            label = graph[u][v]["w"]
            with self.subTest(edge=(u, v)):
                self.assertTrue(label in text or label in notes, label)
        self.assertIn(' "L0_6L"', text)

    def crowded(self):
        """26 nodes, 41 labelled edges; most labels don't fit by default."""
        dag = nx.gnp_random_graph(30, 0.1, seed=3, directed=True)
        graph = nx.DiGraph((u, v) for u, v in dag.edges() if u < v)
        for u, v in graph.edges():
            graph[u][v]["w"] = f"{u}>{v}"
        return graph

    def notes(self, renderer):
        return renderer.render().split("\n\n", 1)[1].splitlines()

    def test_unplaced_list_is_capped_then_counted(self):
        renderer = self.renderer(self.crowded())
        lines = self.notes(renderer)
        unplaced = [n for n in renderer.annotations if n.kind == "unplaced_edge_label"]
        self.assertGreater(len(unplaced), 10)
        shown = [line for line in lines if line.startswith("Edge label not shown")]
        self.assertEqual(len(shown), 10)
        self.assertIn(
            f"...and {len(unplaced) - 10} more edge labels not shown; "
            '--annotations always (API: annotations="always") lists them all.',
            lines,
        )

    def test_always_lists_every_unplaced_label(self):
        renderer = self.renderer(self.crowded(), annotations="always")
        lines = self.notes(renderer)
        unplaced = [n for n in renderer.annotations if n.kind == "unplaced_edge_label"]
        shown = [line for line in lines if line.startswith("Edge label not shown")]
        self.assertEqual(len(shown), len(unplaced))
        self.assertFalse(any(line.startswith("...and") for line in lines))

    def test_hint_follows_the_notes_once(self):
        lines = self.notes(self.renderer(self.crowded()))
        hints = [line for line in lines if line.startswith("To make room")]
        self.assertEqual(len(hints), 1)
        self.assertTrue(lines[-1].startswith("To make room"))
        self.assertIn("--node-spacing 8 --layer-spacing 6", hints[0])

    def test_hint_can_be_hidden_on_its_own(self):
        lines = self.notes(
            self.renderer(self.crowded(), hidden_annotations=("layout-hint",))
        )
        self.assertFalse(any(line.startswith("To make room") for line in lines))
        self.assertTrue(any(line.startswith("Edge label not shown") for line in lines))

    def test_no_hint_when_every_label_fits(self):
        graph = nx.DiGraph()
        graph.add_edge("a", "b", w="ab")
        renderer = self.renderer(graph)
        renderer.render()
        self.assertEqual(renderer.annotations, [])

    def test_panels_report_one_hint(self):
        renderer = self.renderer(
            self.crowded(), constrained=True, target_canvas_width=40
        )
        text = renderer.render()
        self.assertEqual(text.count("To make room for edge labels"), 1)

    def test_render_annotations_do_not_accumulate(self):
        renderer = self.renderer(labelled_chain(), **RECIPE)
        renderer.render()
        renderer.render()
        kinds = [note.kind for note in renderer.annotations]
        self.assertEqual(kinds.count("unplaced_edge_label"), 1)


class TestUndrawnEdges(unittest.TestCase):
    def notes(self, graph, **options):
        renderer = ASCIIRenderer(
            graph, options=LayoutOptions(use_ascii=False, **options)
        )
        diagram, _, notes = renderer.render().partition("\n\n")
        return diagram, notes.splitlines()

    def test_edge_with_no_room_is_reported(self):
        tree = nx.balanced_tree(2, 3, create_using=nx.DiGraph)
        _, notes = self.notes(tree, flow_direction="left", bboxes=True, vpad=1)
        self.assertIn("Edge not drawn (no room): 3 -> 8", notes)
        self.assertTrue(notes[-1].startswith("To make room for edges,"))

    def test_spacing_draws_them(self):
        tree = nx.balanced_tree(2, 3, create_using=nx.DiGraph)
        _, notes = self.notes(
            tree,
            flow_direction="left",
            bboxes=True,
            vpad=1,
            node_spacing=8,
            layer_spacing=6,
        )
        self.assertEqual(notes, [])

    def test_self_loop_is_reported_with_its_label_and_no_hint(self):
        graph = nx.DiGraph()
        graph.add_edge("a", "a", w="me")
        graph.add_edge("a", "b", w="ab")
        diagram, notes = self.notes(graph, edge_label_attr="w")
        self.assertEqual(notes, ['Edge not drawn (self-loop): a -> a "me"'])
        self.assertNotIn("me", diagram)
        self.assertIn("ab", diagram)

    def test_every_invisible_edge_is_reported(self):
        tree = nx.balanced_tree(2, 3, create_using=nx.DiGraph)
        invisible_seen = 0
        for strategy in ("auto", "bipartite", "circular"):
            for flow in FLOWS:
                with self.subTest(strategy=strategy, flow=flow):
                    opts = LayoutOptions(
                        use_ascii=False,
                        layout_strategy=strategy,
                        flow_direction=flow,
                        bboxes=True,
                        vpad=1,
                    )
                    renderer = ASCIIRenderer(tree, options=opts)
                    trace = trace_render(renderer)
                    node_cells = set().union(*trace.node_cells.values())
                    for edge in trace.drawn_edges:
                        cells = trace.edge_cells.get(edge, {})
                        if any(cell not in node_cells for cell in cells):
                            continue
                        invisible_seen += 1
                        self.assertTrue(
                            any(
                                note.kind == "undrawn_edge"
                                and f": {edge[0]} -> {edge[1]}" in note.text
                                for note in renderer.annotations
                            ),
                            edge,
                        )
                    self.assertFalse(
                        [p for p in find_problems(trace) if ": not visible" in p]
                    )
        self.assertGreater(invisible_seen, 0)


if __name__ == "__main__":
    unittest.main()
