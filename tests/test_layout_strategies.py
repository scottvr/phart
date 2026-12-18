"""The examples on docs/LAYOUT-STRATEGIES.md and the README keep rendering as recorded.

Each example's terminal output (colours included) is stored in
tests/golden/layout_strategies/. When phart's output for one changes, this
fails with a diff. If the change is intended, regenerate the page, pictures
and recorded output with

    python examples/layout_strategies.py

and commit them together, so the change is visible in review.
"""

import difflib
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "layout_strategies", ROOT / "examples" / "layout_strategies.py"
)
assert _spec and _spec.loader
layout_strategies = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = layout_strategies  # dataclasses need it
_spec.loader.exec_module(layout_strategies)

UPDATE = "python examples/layout_strategies.py"


def _diff(expected: str, actual: str, name: str) -> str:
    plain = layout_strategies.plain
    lines = list(
        difflib.unified_diff(
            plain(expected).splitlines(),
            plain(actual).splitlines(),
            f"recorded/{name}",
            f"now/{name}",
            lineterm="",
        )
    )
    if not lines:
        return "Only the colours changed."
    return "\n".join(lines[:80])


ON_REFERENCE_PYTHON = sys.version_info[:2] >= layout_strategies.REFERENCE_PYTHON
OLDER_PYTHON = (
    "recorded on Python %d.%d, whose numpy/scipy releases this Python doesn't get"
    % layout_strategies.REFERENCE_PYTHON
)


class TestLayoutStrategyExamples(unittest.TestCase):
    def test_examples_render_as_recorded(self) -> None:
        for example in layout_strategies.EXAMPLES:
            with self.subTest(example=example.name):
                if not ON_REFERENCE_PYTHON and (
                    layout_strategies.depends_on_numeric_libraries(example)
                ):
                    self.skipTest(OLDER_PYTHON)
                path = layout_strategies.golden_path(example)
                self.assertTrue(path.exists(), f"No recorded output; run: {UPDATE}")
                expected = path.read_text(encoding="utf-8")
                actual = layout_strategies.render_text(example)
                if actual != expected:
                    self.fail(
                        f"'{example.command}' renders differently from the "
                        f"output recorded for the layout-strategies page.\n"
                        f"{_diff(expected, actual, example.name)}\n"
                        f"If this change is intended, run: {UPDATE}"
                    )

    @unittest.skipUnless(ON_REFERENCE_PYTHON, OLDER_PYTHON)
    def test_pages_show_the_recorded_examples(self) -> None:
        texts = {
            example.name: layout_strategies.golden_path(example).read_text(
                encoding="utf-8"
            )
            for example in layout_strategies.EXAMPLES
        }
        image_notes = {
            example.name: layout_strategies.notes(example, texts[example.name])
            for example in layout_strategies.EXAMPLES
            if not example.as_text
        }
        for key, spec in layout_strategies.PAGES.items():
            with self.subTest(page=spec.path.name):
                page = spec.path.read_text(encoding="utf-8")
                self.assertEqual(
                    layout_strategies.build_page(key, page, texts, image_notes),
                    page,
                    f"{spec.path.name} is out of date; run: {UPDATE}",
                )
        for example in layout_strategies.EXAMPLES:
            page = layout_strategies.PAGES[example.page].path.read_text(
                encoding="utf-8"
            )
            self.assertIn(f"<!-- phart-example: {example.name} -->", page)
            if not example.as_text:
                image = layout_strategies.image_path(example)
                self.assertTrue(image.exists(), f"{image} is missing; run: {UPDATE}")


if __name__ == "__main__":
    unittest.main()
