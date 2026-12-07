"""Tests for the annotations mechanism (notes phart adds to a diagram)."""

import unittest

import networkx as nx  # type: ignore

from phart import ASCIIRenderer, LayoutOptions
from phart.annotations import Annotation


class DemoRenderer(ASCIIRenderer):
    """A renderer with one needed and one optional annotation."""

    def _collect_annotations(self):
        return [
            Annotation(kind="demo_note", text="needed note", needed=True),
            Annotation(kind="extra_note", text="optional note", needed=False),
        ]


def render(**options):
    graph = nx.DiGraph([("a", "b")])
    return DemoRenderer(graph, options=LayoutOptions(use_ascii=True, **options))


class TestAnnotations(unittest.TestCase):
    def test_auto_shows_only_needed_annotations_after_the_diagram(self):
        text = render().render()
        self.assertTrue(text.endswith("\n\nneeded note\n"))
        self.assertNotIn("optional note", text)

    def test_always_shows_every_annotation(self):
        text = render(annotations="always").render()
        self.assertIn("needed note", text)
        self.assertIn("optional note", text)

    def test_none_shows_no_annotations(self):
        text = render(annotations="none").render()
        self.assertNotIn("note", text)

    def test_hidden_kind_is_hidden_and_accepts_cli_spelling(self):
        text = render(annotations="always", hidden_annotations="Demo-Note").render()
        self.assertNotIn("needed note", text)
        self.assertIn("optional note", text)

    def test_annotations_property_ignores_visibility_settings(self):
        kinds = [a.kind for a in render(annotations="none").annotations]
        self.assertEqual(kinds, ["demo_note", "extra_note"])

    def test_canvas_based_outputs_include_annotations(self):
        self.assertIn("needed note", render().render_ditaa())
        # SVG draws one character per cell, so compare against no annotations.
        with_notes = render().render_svg()
        without = render(annotations="none").render_svg()
        self.assertNotEqual(with_notes, without)
        self.assertIn('fill="#111111">n</text>', with_notes)
        self.assertNotIn('fill="#111111">n</text>', without)

    def test_no_annotations_leaves_output_unchanged(self):
        graph = nx.DiGraph([("a", "b")])
        plain = ASCIIRenderer(graph, options=LayoutOptions(use_ascii=True))
        self.assertEqual(plain.annotations, [])
        self.assertEqual(plain.render(), "[a]\n |\n v\n[b]\n\n")

    def test_invalid_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            LayoutOptions(annotations="quiet")


if __name__ == "__main__":
    unittest.main()
