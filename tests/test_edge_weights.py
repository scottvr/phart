"""Tests for edge weight -> line thickness."""

import unittest

import networkx as nx  # type: ignore

from phart import ASCIIRenderer, LayoutOptions
from phart.edge_weights import map_edge_weights


def star(weights):
    """r -> one child per weight."""
    graph = nx.DiGraph()
    for index, weight in enumerate(weights):
        graph.add_edge("r", f"n{index}", weight=weight)
    return graph


def levels_by_weight(graph, **kwargs):
    mapping = map_edge_weights(graph, "weight", **kwargs)
    return {
        graph.edges[edge]["weight"]: level for edge, level in mapping.edge_level.items()
    }


def chain(weights, **options):
    graph = nx.DiGraph()
    names = "abcdef"
    for index, weight in enumerate(weights):
        graph.add_edge(names[index], names[index + 1], weight=weight)
    return ASCIIRenderer(
        graph,
        options=LayoutOptions(
            flow_direction="right",
            layout_strategy="hierarchical",
            edge_weight_attr="weight",
            **options,
        ),
    )


class TestWeightMapping(unittest.TestCase):
    def test_few_distinct_values_get_one_level_each(self):
        graph = star([1, 2, 3])
        self.assertEqual(levels_by_weight(graph, use_ascii=False), {1: 0, 2: 1, 3: 2})
        mapping = map_edge_weights(graph, "weight", use_ascii=False)
        self.assertFalse(mapping.merges_values)

    def test_rank_bins_orders_of_magnitude_evenly(self):
        graph = star([0, 1, 10, 100, 1000])
        self.assertEqual(
            levels_by_weight(graph, use_ascii=False),
            {0: 0, 1: 0, 10: 1, 100: 1, 1000: 2},
        )

    def test_linear_and_log_scales_split_the_range(self):
        graph = star([1, 10, 100, 1000, 10000])
        self.assertEqual(
            levels_by_weight(graph, use_ascii=False, scale="linear"),
            {1: 0, 10: 0, 100: 0, 1000: 0, 10000: 2},
        )
        self.assertEqual(
            levels_by_weight(graph, use_ascii=False, scale="log"),
            {1: 0, 10: 0, 100: 1, 1000: 2, 10000: 2},
        )

    def test_thresholds_override_the_scale(self):
        graph = star([0, 1, 10, 100, 1000])
        self.assertEqual(
            levels_by_weight(graph, use_ascii=True, thresholds=[50]),
            {0: 0, 1: 0, 10: 0, 100: 1, 1000: 1},
        )

    def test_numeric_strings_count_and_other_values_are_ignored(self):
        graph = star(["5", "heavy", None])
        mapping = map_edge_weights(graph, "weight", use_ascii=True)
        self.assertEqual(list(mapping.edge_level.values()), [0])


class TestWeightRendering(unittest.TestCase):
    def test_each_weight_its_own_level_without_legend(self):
        renderer = chain([1, 2, 3], use_ascii=False)
        self.assertEqual(renderer.render().strip(), "[a]─>[b]━>[c]═>[d]")

    def test_merged_weights_add_a_legend(self):
        renderer = chain([1, 2, 3], use_ascii=True)
        self.assertEqual(
            renderer.render(),
            "[a]->[b]->[c]=>[d]\n\n== 3   -- 1..2   (edge weight)\n",
        )

    def test_legend_follows_annotation_settings(self):
        self.assertNotIn(
            "edge weight", chain([1, 2, 3], use_ascii=True, annotations="none").render()
        )
        self.assertNotIn(
            "edge weight",
            chain(
                [1, 2, 3], use_ascii=True, hidden_annotations=["weight-legend"]
            ).render(),
        )
        # Not needed when nothing is merged, but shown on request.
        self.assertNotIn("edge weight", chain([1, 2, 3], use_ascii=False).render())
        self.assertTrue(
            chain([1, 2, 3], use_ascii=False, annotations="always")
            .render()
            .endswith("══ 3   ━━ 2   ── 1   (edge weight)\n")
        )

    def test_style_rules_win_over_weight_levels(self):
        renderer = chain(
            [1, 2, 3],
            use_ascii=False,
            style_rules=[
                {"target": "edge", "when": "weight == 3", "set": {"preset": "default"}}
            ],
        )
        self.assertEqual(renderer.render().strip(), "[a]─>[b]━>[c]─>[d]")

    def test_invalid_options_are_rejected(self):
        with self.assertRaises(ValueError):
            LayoutOptions(edge_weight_scale="quadratic")
        with self.assertRaises(ValueError):
            LayoutOptions(edge_weight_thresholds="ten")
        self.assertEqual(
            LayoutOptions(edge_weight_thresholds="100, 10").edge_weight_thresholds,
            (10.0, 100.0),
        )


if __name__ == "__main__":
    unittest.main()
