"""Keep the sample output shown in the docs equal to what phart prints.

A docs page marks a sample with a comment just before its output block:

    <!-- sample-output: phart ARGS -->   run the phart CLI with ARGS
    <!-- sample-output: python -->       run the nearest ```python block above
    <!-- sample-output: python CALL -->  ... then run CALL, e.g. main()

tests/test_docs.py fails when a sample differs from what phart prints now.
If the change is intended, rewrite the samples (only the output blocks
change) with

    python tools/update_doc_samples.py
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import shlex
import sys
from pathlib import Path
from typing import Iterator, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
PAGES = [
    ROOT / "docs" / "getting-started" / "quick-start.md",
    ROOT / "docs" / "guide" / "cli.md",
    ROOT / "docs" / "integrations" / "dot.md",
]

_SAMPLE = re.compile(
    r"(?P<head><!-- sample-output: (?P<spec>.*?) -->\n\n?```[^\n]*\n)"
    r"(?P<body>.*?)(?P<tail>```)",
    re.DOTALL,
)
_PYTHON = re.compile(r"```python\n(.*?)```", re.DOTALL)
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _run_phart(args: List[str]) -> str:
    spec = importlib.util.spec_from_file_location(
        "layout_strategies", ROOT / "examples" / "layout_strategies.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(spec.name, module)
    spec.loader.exec_module(module)
    return module.run_phart(args, seed=0)


def _run_python(code: str, call: str) -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        namespace = {"__name__": "__main__"}
        exec(code, namespace)
        if call:
            exec(call, namespace)
    return out.getvalue()


def _tidy(text: str) -> str:
    lines = [line.rstrip() for line in _ANSI.sub("", text).split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines) + "\n"


def split_prompt(body: str) -> Tuple[str, str]:
    """A block may start with the command itself ("$ phart ..."): keep it."""
    lines = body.split("\n")
    count = 0
    while count < len(lines) and lines[count].startswith("$ "):
        count += 1
        # A command continued with a trailing backslash.
        while lines[count - 1].endswith("\\") and count < len(lines):
            count += 1
    prompt = "".join(line + "\n" for line in lines[:count])
    return prompt, "\n".join(lines[count:])


def samples(page: Path) -> Iterator[Tuple[re.Match[str], str]]:
    """Each marked sample on ``page``, with the output phart gives now."""
    text = page.read_text(encoding="utf-8")
    for match in _SAMPLE.finditer(text):
        spec = match.group("spec").strip()
        kind, _, rest = spec.partition(" ")
        if kind == "phart":
            actual = _run_phart(shlex.split(rest))
        elif kind == "python":
            blocks = _PYTHON.findall(text[: match.start()])
            if not blocks:
                raise ValueError(f"{page.name}: no ```python block before '{spec}'")
            actual = _run_python(blocks[-1], rest)
        else:
            raise ValueError(f"{page.name}: unknown sample kind '{kind}'")
        yield match, _tidy(actual)


def updated(page: Path) -> str:
    text = page.read_text(encoding="utf-8")
    pieces, last = [], 0
    for match, actual in samples(page):
        prompt, _ = split_prompt(match.group("body"))
        pieces += [text[last : match.start("body")], prompt, actual]
        last = match.end("body")
    pieces.append(text[last:])
    return "".join(pieces)


def main() -> int:
    for page in PAGES:
        page.write_text(updated(page), encoding="utf-8")
        print(f"updated {page.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
