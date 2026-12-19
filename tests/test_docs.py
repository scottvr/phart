"""Checks on README.md, which PyPI renders as the package's project page,
and on the Python API reference."""

import inspect
import os
import re
import sys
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


def _load_tool(name):
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestCliReference(unittest.TestCase):
    # argparse's help layout differs between Python versions; the page is
    # generated on the newest one phart supports.
    @unittest.skipUnless(
        sys.version_info >= (3, 14), "generated from Python 3.14's argparse"
    )
    def test_page_matches_phart_help(self):
        tool = _load_tool("generate_cli_reference")
        self.assertEqual(
            tool.PAGE.read_text(encoding="utf-8"),
            tool.page(),
            "docs/reference/cli.md is out of date; run: "
            "python tools/generate_cli_reference.py",
        )


# Archived material whose links point outside this repository by design.
_LINK_CHECK_SKIP = (
    "docs/cling/",  # generated notes that link to evidence files not committed
    "docs/architecture/mermaid-flowchart-syntax.md",  # a copy of Mermaid's docs
)


class TestDocsLinks(unittest.TestCase):
    def test_relative_links_point_at_existing_files(self):
        broken = []
        for page in sorted((ROOT / "docs").rglob("*.md")):
            if str(page.relative_to(ROOT)).startswith(_LINK_CHECK_SKIP):
                continue
            text = page.read_text(encoding="utf-8")
            # Code blocks can contain bracket-paren text that isn't a link.
            text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
            for pattern in (_MARKDOWN_TARGET, _HTML_TARGET):
                for target in pattern.findall(text):
                    if re.match(r"[a-z]+:|#|mailto:", target):
                        continue
                    path = re.split(r"[#?]", target, maxsplit=1)[0]
                    if path and not (page.parent / path).exists():
                        broken.append(f"{page.relative_to(ROOT)}: {target}")
        self.assertEqual(broken, [], "links to files that don't exist")


class TestReadmeQuickStart(unittest.TestCase):
    def test_python_example_prints_what_the_readme_shows(self):
        blocks = re.findall(r"```(\w*)\n(.*?)```", README, flags=re.DOTALL)
        index = next(
            i
            for i, (lang, body) in enumerate(blocks)
            if lang == "python" and "ASCIIRenderer(G).render()" in body
        )
        code, (_, shown) = blocks[index][1], blocks[index + 1]
        import contextlib
        import io

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(code, {})
        self.assertEqual(out.getvalue().rstrip("\n"), shown.rstrip("\n"))


class TestDocSamples(unittest.TestCase):
    def test_sample_output_matches_what_phart_prints(self):
        tool = _load_tool("update_doc_samples")
        for page in tool.PAGES:
            for match, actual in tool.samples(page):
                spec = match.group("spec")
                with self.subTest(page=page.name, sample=spec):
                    _, shown = tool.split_prompt(match.group("body"))
                    self.assertEqual(
                        shown,
                        actual,
                        f"{page.name}: the sample for '{spec}' differs from "
                        "what phart prints now. If that's intended, run: "
                        "python tools/update_doc_samples.py",
                    )
