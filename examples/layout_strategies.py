"""Regenerate the examples in docs/LAYOUT-STRATEGIES.md and the README.

Every picture on those pages is phart's own output of the command shown above
it. This script runs each command and writes:

- tests/golden/layout_strategies/<name>.txt: the exact terminal output,
  colours included. tests/test_layout_strategies.py fails when phart's output
  for any example changes, so a change to how these graphs render is always
  seen and made on purpose: look at the diff, and if it's right, rerun this.
- docs/images/<page>/<name>.svg: the same output as an SVG.
- the command-and-picture blocks of each page (between the
  <!-- phart-example: NAME --> markers; the text around them is left alone).

Run from the repository root:

    python examples/layout_strategies.py
"""

from __future__ import annotations

import contextlib
import html
import io
import os
import re
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parent.parent
GOLDEN_DIR = ROOT / "tests" / "golden" / "layout_strategies"


@dataclass(frozen=True)
class Page:
    path: Path
    image_dir: Path
    # How the page refers to its pictures: relative on the docs pages, absolute
    # in the README, which PyPI shows away from the repository.
    image_url: str


PAGES: Dict[str, Page] = {
    "layout": Page(
        path=ROOT / "docs" / "LAYOUT-STRATEGIES.md",
        image_dir=ROOT / "docs" / "images" / "layout-strategies",
        image_url="images/layout-strategies/",
    ),
    "home": Page(
        path=ROOT / "README.md",
        image_dir=ROOT / "docs" / "images" / "home",
        image_url="https://raw.githubusercontent.com/scottvr/phart/main/docs/images/home/",
    ),
}

# How the SVGs are drawn: glyph outlines (so they look the same everywhere)
# from DejaVu Sans Mono, which matplotlib ships, on a dark background.
SVG_ARGS = [
    "--output-format",
    "svg",
    "--svg-text-mode",
    "path",
    "--svg-font-family",
    "DejaVu Sans Mono",
    "--svg-cell-size",
    "14",
    "--svg-bg",
    "#1b1b1b",
    "--svg-fg",
    "#d0d0d0",
]


@dataclass(frozen=True)
class Example:
    name: str
    args: Sequence[str]
    alt: str
    # numpy's random state before rendering; only the random layout uses it.
    seed: int = 0
    # Show the output as text on the page instead of as a picture.
    as_text: bool = False
    # Arguments for the input script itself, passed after "--".
    script_args: Sequence[str] = ()
    # Which page in PAGES shows it.
    page: str = "layout"

    def argv(self, *extra: str) -> List[str]:
        """phart's arguments, with ``extra`` options before the input file."""
        *options, path = self.args
        tail = ["--", *self.script_args] if self.script_args else []
        return [*options, *extra, path, *tail]

    @property
    def command(self) -> str:
        return "phart " + " ".join(shlex.quote(arg) for arg in self.argv())


CIRCULAR = "examples/circular.py"
SEM = "examples/sem-path.dot"
UNICODE = ["--edge-arrow-style", "unicode"]

EXAMPLES: List[Example] = [
    Example("circular-default", [*UNICODE, CIRCULAR], "circular dependencies, defaults", as_text=True),
    Example(
        "circular-bboxes",
        ["--bboxes", "--layer-spacing", "4", "--colors", "source", "--edge-anchors", "ports", *UNICODE, CIRCULAR],
        "circular dependencies with boxes, layer spacing 4 and source colours",
    ),
    Example("unix", ["--bboxes", *UNICODE, "examples/unix.gv.txt"], "Unix family tree"),
    Example(
        "go-packages",
        ["--bboxes", "--labels", "--colors", "source", "--edge-anchors", "ports", *UNICODE, "examples/go-package.dot"],
        "Go package dependencies",
    ),
    Example(
        "circular-bipartite",
        ["--bboxes", "--layout", "bipartite", "--colors", "target", "--edge-anchors", "ports", *UNICODE, CIRCULAR],
        "circular dependencies, bipartite layout, target colours",
    ),
    Example(
        "circular-circular-path",
        ["--bboxes", "--layout", "circular", "--colors", "path", *UNICODE, CIRCULAR],
        "circular dependencies, circular layout, path colours",
    ),
    Example(
        "circular-circular-ports",
        ["--bboxes", "--layout", "circular", "--edge-anchors", "ports", *UNICODE, CIRCULAR],
        "circular dependencies, circular layout, port anchors",
    ),
    Example(
        "sem-circular",
        ["--bboxes", "--layout", "circular", "--colors", "target", *UNICODE, SEM],
        "sem-path graph, circular layout, target colours",
    ),
    Example("sem-shell", ["--bboxes", "--layout", "shell", *UNICODE, SEM], "sem-path graph, shell layout"),
    Example("sem-spiral", ["--bboxes", "--layout", "spiral", *UNICODE, SEM], "sem-path graph, spiral layout"),
    Example("sem-spring", ["--bboxes", "--layout", "spring", *UNICODE, SEM], "sem-path graph, spring layout"),
    Example(
        "sem-kamada-kawai",
        ["--bboxes", "--layout", "kamada_kawai", "--colors", "source", *UNICODE, SEM],
        "sem-path graph, Kamada-Kawai layout",
    ),
    Example("sem-arf", ["--bboxes", "--layout", "arf", *UNICODE, SEM], "sem-path graph, ARF layout"),
    Example(
        "sem-random-1",
        ["--bboxes", "--layout", "random", "--colors", "source", *UNICODE, SEM],
        "sem-path graph, random layout",
        seed=1,
    ),
    Example(
        "sem-random-2",
        ["--bboxes", "--layout", "random", "--colors", "source", *UNICODE, SEM],
        "sem-path graph, random layout again",
        seed=2,
    ),
    Example(
        "sem-planar",
        ["--bboxes", "--layout", "planar", "--colors", "source", *UNICODE, SEM],
        "sem-path graph, planar layout",
    ),
    Example(
        "sem-multipartite",
        ["--bboxes", "--layout", "multipartite", "--colors", "target", *UNICODE, SEM],
        "sem-path graph, multipartite layout",
    ),
    Example("sem-bfs", ["--bboxes", "--layout", "bfs", *UNICODE, SEM], "sem-path graph, bfs layout"),
    Example(
        "sem-hierarchical",
        ["--bboxes", "--edge-anchors", "ports", "--node-spacing", "1", *UNICODE, SEM],
        "sem-path graph, hierarchical layout",
    ),
    Example(
        "sem-flow-up",
        ["--bboxes", "--edge-anchors", "ports", "--node-spacing", "1", "--flow", "up", *UNICODE, SEM],
        "sem-path graph flowing up",
    ),
    Example(
        "sem-flow-up-spacing-4",
        [
            "--bboxes", "--edge-anchors", "ports", "--node-spacing", "1",
            "--flow", "up", "--layer-spacing", "4", *UNICODE, SEM,
        ],
        "sem-path graph flowing up, layer spacing 4",
    ),
    Example(
        "sem-flow-up-spacing-6",
        [
            "--bboxes", "--edge-anchors", "ports", "--node-spacing", "1",
            "--flow", "up", "--layer-spacing", "6", *UNICODE, SEM,
        ],
        "sem-path graph flowing up, layer spacing 6",
    ),
    # The README's pictures.
    Example(
        "home-rainbow",
        [
            "--bbox", "--layout", "circular", "--node-spacing", "3",
            "--edge-anchors", "ports", "--shared-ports", "minimize",
            "--vpad", "2", "--hpad", "5", "--layer-spacing", "3",
            "--node-color", "white", "examples/nx-complete_graph.py",
        ],
        "a complete graph of 13 nodes in a circle, edges coloured by distance",
        page="home",
    ),
    Example(
        "home-wiring",
        [*UNICODE, "examples/wiring_topology.py"],
        "an ESP32-S3 wiring harness as a block diagram, coloured by net",
        script_args=["--color"],
        page="home",
    ),
    Example(
        "home-unix",
        ["--bboxes", *UNICODE, "examples/unix.gv.txt"],
        "Unix family tree",
        page="home",
    ),
]  # fmt: skip

BY_NAME: Dict[str, Example] = {example.name: example for example in EXAMPLES}

# Force-directed layouts place nodes with numpy/scipy, so their drawings can
# change with those libraries' versions. Older Pythons get older releases of
# them; the recorded output comes from this Python and its current releases.
REFERENCE_PYTHON = (3, 14)
FORCE_DIRECTED = {"spring", "kamada_kawai", "arf"}


def depends_on_numeric_libraries(example: "Example") -> bool:
    """Whether the example's drawing comes from numpy/scipy arithmetic."""
    args = list(example.args)
    return any(
        flag == "--layout" and value in FORCE_DIRECTED
        for flag, value in zip(args, args[1:], strict=False)
    )


def run_phart(args: Sequence[str], seed: int) -> str:
    """phart's output for ``args``, run in this process from the repo root."""
    import numpy as np

    from phart.cli import main

    np.random.seed(seed)
    out = io.StringIO()
    saved_argv, saved_cwd = sys.argv, os.getcwd()
    sys.argv = ["phart", *args]
    os.chdir(ROOT)
    try:
        with contextlib.redirect_stdout(out):
            status = main()
    finally:
        sys.argv = saved_argv
        os.chdir(saved_cwd)
    if status not in (0, None):
        raise RuntimeError(f"phart {' '.join(args)} exited with {status}")
    return out.getvalue()


def render_text(example: Example) -> str:
    return run_phart(example.argv(), example.seed)


def render_svg(example: Example) -> str:
    # Notes phart prints under a drawing go in the image's alt text instead
    # (see notes()), so they don't widen the picture.
    return run_phart(example.argv("--annotations", "none", *SVG_ARGS), example.seed)


def notes(example: Example, text: str) -> List[str]:
    """The notes phart printed under ``example``'s drawing in ``text``."""
    bare = plain(run_phart(example.argv("--annotations", "none"), example.seed))
    full = plain(text)
    drawing = bare.rstrip("\n")
    if not full.startswith(drawing):
        raise RuntimeError(f"{example.name}: notes are not at the end of the output")
    return [line for line in full[len(drawing) :].splitlines() if line.strip()]


_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text: str) -> str:
    return _ANSI.sub("", text)


def golden_path(example: Example) -> Path:
    return GOLDEN_DIR / f"{example.name}.txt"


_BLOCK = re.compile(
    r"<!-- phart-example: (?P<name>[\w-]+) -->\n.*?<!-- /phart-example -->",
    re.DOTALL,
)


def image_path(example: Example) -> Path:
    return PAGES[example.page].image_dir / f"{example.name}.svg"


def example_block(
    example: Example,
    text: Optional[str],
    image_notes: Sequence[str] = (),
) -> str:
    """The generated part of the page for ``example``."""
    lines = [
        f"<!-- phart-example: {example.name} -->",
        "",  # prettier (pre-commit) puts a blank line here
        "```bash",
        example.command,
        "```",
        "",
    ]
    if example.as_text:
        assert text is not None
        lines += ["```", plain(text).strip("\n"), "```", ""]
    else:
        src = f"{PAGES[example.page].image_url}{example.name}.svg"
        alt = example.alt
        if image_notes:
            sentences = [alt, *image_notes]
            alt = " ".join(t if t.endswith(".") else f"{t}." for t in sentences)
        lines.append(f'<img alt="{html.escape(alt)}" src="{src}" />')
    lines.append("<!-- /phart-example -->")
    return "\n".join(lines)


def build_page(
    key: str,
    page: str,
    texts: Dict[str, str],
    image_notes: Optional[Dict[str, List[str]]] = None,
) -> str:
    """Page ``key``'s text with its example blocks regenerated; prose unchanged."""

    def replace(match: "re.Match[str]") -> str:
        name = match.group("name")
        example = BY_NAME.get(name)
        if example is None or example.page != key:
            raise KeyError(f"{PAGES[key].path.name} has a block for unknown '{name}'")
        return example_block(
            example, texts.get(name), (image_notes or {}).get(name, ())
        )

    return _BLOCK.sub(replace, page)


def main() -> int:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    texts: Dict[str, str] = {}
    image_notes: Dict[str, List[str]] = {}
    for example in EXAMPLES:
        text = render_text(example)
        texts[example.name] = text
        golden_path(example).write_text(text, encoding="utf-8")
        if not example.as_text:
            image = image_path(example)
            image.parent.mkdir(parents=True, exist_ok=True)
            image.write_text(render_svg(example), encoding="utf-8")
            image_notes[example.name] = notes(example, text)
        print(f"{example.name}: {example.command}")

    for key, spec in PAGES.items():
        page = build_page(
            key, spec.path.read_text(encoding="utf-8"), texts, image_notes
        )
        missing = [
            e.name
            for e in EXAMPLES
            if e.page == key and f"phart-example: {e.name} -->" not in page
        ]
        if missing:
            print(
                f"warning: not on {spec.path.name}: {', '.join(missing)}",
                file=sys.stderr,
            )
        spec.path.write_text(page, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
