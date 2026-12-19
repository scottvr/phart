"""Regenerate the examples in docs/LAYOUT-STRATEGIES.md.

Every picture on that page is phart's own output of the command shown above
it. This script runs each command and writes:

- tests/golden/layout_strategies/<name>.txt: the exact terminal output,
  colours included. tests/test_layout_strategies.py fails when phart's output
  for any example changes, so a change to how these graphs render is always
  seen and made on purpose: look at the diff, and if it's right, rerun this.
- docs/images/layout-strategies/<name>.svg: the same output as an SVG.
- the command-and-picture blocks of docs/LAYOUT-STRATEGIES.md (between the
  <!-- phart-example: NAME --> markers; the text around them is left alone),
  and LAYOUT-STRATEGIES.md at the top of the repo, a copy of it.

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
PAGE = ROOT / "docs" / "LAYOUT-STRATEGIES.md"
ROOT_COPY = ROOT / "LAYOUT-STRATEGIES.md"
GOLDEN_DIR = ROOT / "tests" / "golden" / "layout_strategies"
IMAGE_DIR = ROOT / "docs" / "images" / "layout-strategies"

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

    @property
    def command(self) -> str:
        return "phart " + " ".join(shlex.quote(arg) for arg in self.args)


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
    return run_phart(example.args, example.seed)


def render_svg(example: Example) -> str:
    # The input file goes last, so the SVG options can go before it. Notes
    # phart prints under a drawing go in the image's alt text instead (see
    # notes()), so they don't widen the picture.
    *options, path = example.args
    return run_phart([*options, "--annotations", "none", *SVG_ARGS, path], example.seed)


def notes(example: Example, text: str) -> List[str]:
    """The notes phart printed under ``example``'s drawing in ``text``."""
    bare = plain(run_phart(["--annotations", "none", *example.args], example.seed))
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


def example_block(
    example: Example,
    text: Optional[str],
    image_prefix: str,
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
        src = f"{image_prefix}images/layout-strategies/{example.name}.svg"
        alt = example.alt
        if image_notes:
            sentences = [alt, *image_notes]
            alt = " ".join(t if t.endswith(".") else f"{t}." for t in sentences)
        lines.append(f'<img alt="{html.escape(alt)}" src="{src}" />')
    lines.append("<!-- /phart-example -->")
    return "\n".join(lines)


def build_page(
    page: str,
    texts: Dict[str, str],
    image_prefix: str,
    image_notes: Optional[Dict[str, List[str]]] = None,
) -> str:
    """``page`` with every example block regenerated; prose is unchanged."""

    def replace(match: "re.Match[str]") -> str:
        name = match.group("name")
        if name not in BY_NAME:
            raise KeyError(f"{PAGE.name} has an example block for unknown '{name}'")
        return example_block(
            BY_NAME[name],
            texts.get(name),
            image_prefix,
            (image_notes or {}).get(name, ()),
        )

    return _BLOCK.sub(replace, page)


def root_copy(page: str) -> str:
    # The top-level copy sits one directory up, so its links need docs/.
    return page.replace('src="images/', 'src="docs/images/').replace(
        "](images/", "](docs/images/"
    )


def main() -> int:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    texts: Dict[str, str] = {}
    image_notes: Dict[str, List[str]] = {}
    for example in EXAMPLES:
        text = render_text(example)
        texts[example.name] = text
        golden_path(example).write_text(text, encoding="utf-8")
        if not example.as_text:
            svg = render_svg(example)
            (IMAGE_DIR / f"{example.name}.svg").write_text(svg, encoding="utf-8")
            image_notes[example.name] = notes(example, text)
        print(f"{example.name}: {example.command}")

    page = build_page(
        PAGE.read_text(encoding="utf-8"),
        texts,
        image_prefix="",
        image_notes=image_notes,
    )
    missing = [e.name for e in EXAMPLES if f"phart-example: {e.name} -->" not in page]
    if missing:
        print(f"warning: not on {PAGE.name}: {', '.join(missing)}", file=sys.stderr)
    PAGE.write_text(page, encoding="utf-8")
    ROOT_COPY.write_text(root_copy(page), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
