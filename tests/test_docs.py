"""Checks on README.md, which PyPI renders as the package's project page,
and on the Python API reference."""

import inspect
import os
import re
import tempfile
import unittest
from dataclasses import fields
from pathlib import Path

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
REPO_PREFIX = re.compile(
    r"https://github\.com/scottvr/phart/(?:blob|tree)/main/([^)#?\s\"']+)"
)

_MARKDOWN_TARGET = re.compile(r"\]\(\s*<?([^)\s>]+)")
_REFERENCE_TARGET = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)", re.MULTILINE)
_HTML_TARGET = re.compile(r"""(?:src|href)\s*=\s*["']([^"']+)["']""")


def readme_targets():
    for pattern in (_MARKDOWN_TARGET, _REFERENCE_TARGET, _HTML_TARGET):
        yield from pattern.findall(README)


class TestReadmeLinks(unittest.TestCase):
    def test_links_and_images_are_absolute(self):
        """PyPI resolves relative links against pypi.org, where they 404.

        Link to https://github.com/scottvr/phart/blob/main/<file> (or
        tree/main/<dir>) instead. In-page anchors (#section) are fine.
        """
        for target in readme_targets():
            with self.subTest(target=target):
                self.assertTrue(
                    target.startswith(("https://", "http://", "mailto:", "#")),
                    f"relative link in README.md: {target}",
                )

    def test_links_into_this_repo_point_at_existing_files(self):
        """Catches renames, e.g. PYPI-RELEASE-NOTES.md losing its prefix."""
        for path in REPO_PREFIX.findall(README):
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).exists(), f"no such file: {path}")


PYTHON_API = (ROOT / "docs" / "python-api.md").read_text(encoding="utf-8")


class TestPythonApiReference(unittest.TestCase):
    def test_every_layout_option_field_is_documented(self):
        from phart import LayoutOptions

        for field in fields(LayoutOptions):
            if field.name.startswith("_") or not field.init:
                continue
            with self.subTest(field=field.name):
                self.assertIn(f"| `{field.name}` |", PYTHON_API)

    def test_every_public_renderer_method_is_documented(self):
        from phart import ASCIIRenderer

        for name, _ in inspect.getmembers(ASCIIRenderer, callable):
            if name.startswith("_"):
                continue
            with self.subTest(method=name):
                self.assertIn(f"{name}(", PYTHON_API)

    def test_render_svg_parameters_are_documented(self):
        from phart import ASCIIRenderer

        for name in inspect.signature(ASCIIRenderer.render_svg).parameters:
            if name == "self":
                continue
            with self.subTest(parameter=name):
                self.assertIn(f"| `{name}` |", PYTHON_API)

    def test_colored_svg_recipe_runs(self):
        section = PYTHON_API.split("## Recipe", 1)[1]
        code = re.search(r"```python\n(.*?)```", section, re.DOTALL).group(1)
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                exec(compile(code, "python-api.md recipe", "exec"), {})
                svg = Path("graph.svg").read_text(encoding="utf-8")
            finally:
                os.chdir(cwd)
        self.assertIn('fill="#ef8a17"', svg)
        self.assertIn('fill="#0e1117"', svg)


def _code_blocks(markdown: str) -> list:
    blocks, current = [], None
    for line in markdown.splitlines():
        if line.startswith("```"):
            if current is None:
                current = []
            else:
                blocks.append("\n".join(current) + "\n")
                current = None
        elif current is not None:
            current.append(line)
    return blocks


class TestEdgeLabelsPage(unittest.TestCase):
    def test_sample_output_matches_what_phart_draws(self):
        """docs/edge-labels.md shows real output of examples/labels_dense.py."""
        import importlib.util

        from phart import ASCIIRenderer, LayoutOptions

        spec = importlib.util.spec_from_file_location(
            "labels_dense", ROOT / "examples" / "labels_dense.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        blocks = _code_blocks(
            (ROOT / "docs" / "edge-labels.md").read_text(encoding="utf-8")
        )
        for options in ({}, {"node_spacing": 8, "layer_spacing": 6}):
            renderer = ASCIIRenderer(
                module.road_grid(),
                options=LayoutOptions(use_ascii=False, edge_label_attr="km", **options),
            )
            with self.subTest(options=options):
                self.assertIn(renderer.render().rstrip() + "\n", blocks)


if __name__ == "__main__":
    unittest.main()
