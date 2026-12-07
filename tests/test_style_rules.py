"""Tests for the style rule expression language."""

import unittest

import networkx as nx  # type: ignore

from phart import ASCIIRenderer, LayoutOptions
from phart.style_rules import compile_predicate


def matches(expression, **attrs):
    return compile_predicate(expression)({"self": attrs})


class TestRelationalOperators(unittest.TestCase):
    def test_relational_operators_compare_numbers(self):
        self.assertTrue(matches("weight > 5", weight=7))
        self.assertFalse(matches("weight > 5", weight=5))
        self.assertTrue(matches("weight >= 5", weight=5))
        self.assertTrue(matches("weight < 5", weight=2.5))
        self.assertFalse(matches("weight < 5", weight=5))
        self.assertTrue(matches("weight <= 5", weight=5))
        self.assertTrue(matches("weight > -1", weight=0))

    def test_numeric_strings_compare_as_numbers(self):
        # DOT and GraphML attributes arrive as strings.
        self.assertTrue(matches("weight > 5", weight="7"))
        self.assertTrue(matches("weight > 5", weight="10"))  # not "10" < "5"
        self.assertTrue(matches("weight == 7", weight="7"))
        self.assertTrue(matches("weight == 7", weight="7.0"))
        self.assertFalse(matches("weight != 7", weight="7"))

    def test_missing_or_non_numeric_values_never_match(self):
        self.assertFalse(matches("weight > 5"))
        self.assertFalse(matches("weight > 5", weight="heavy"))
        self.assertFalse(matches("weight < 5", weight=True))
        self.assertFalse(matches("weight > 5", weight=None))

    def test_string_equality_is_unchanged(self):
        self.assertTrue(matches('role == "LINK"', role="link"))
        self.assertFalse(matches('code == "5"', code="05"))

    def test_relational_operators_combine_with_boolean_logic(self):
        expr = "weight >= 3 and weight < 7"
        self.assertTrue(matches(expr, weight=3))
        self.assertFalse(matches(expr, weight=7))
        self.assertTrue(matches("not (weight > 5)", weight=4))

    def test_heavy_edges_can_be_drawn_differently(self):
        graph = nx.DiGraph()
        graph.add_edge("a", "b", weight="9")
        graph.add_edge("b", "c", weight="1")
        result = ASCIIRenderer(
            graph,
            options=LayoutOptions(
                use_ascii=True,
                flow_direction="right",
                layout_strategy="hierarchical",
                layer_spacing=4,
                style_rules=[
                    {
                        "target": "edge",
                        "when": "weight > 5",
                        "set": {"line_horizontal": "="},
                    }
                ],
            ),
        ).render()
        self.assertEqual(result.strip(), "[a]==>[b]-->[c]")

    def test_quoted_dot_attributes_match_rules(self):
        """pydot keeps DOT quotes, so role="x" used to be stored as '"x"'."""
        renderer = ASCIIRenderer.from_dot(
            'digraph { a -> b [role="x", weight="9"]; b -> c [role=y]; c -> d; }',
            use_ascii=True,
            flow_direction="right",
            style_rules=[
                {
                    "target": "edge",
                    "when": 'role == "x" or weight > 5 or role == "y"',
                    "set": {"line_horizontal": "="},
                }
            ],
        )
        self.assertEqual(renderer.graph["a"]["b"]["role"], "x")
        self.assertEqual(renderer.graph["a"]["b"]["weight"], "9")
        self.assertEqual(renderer.render().strip(), "[a]=>[b]=>[c]->[d]")


if __name__ == "__main__":
    unittest.main()
