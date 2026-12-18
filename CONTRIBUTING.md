# Contributing to PHART

Bug reports and pull requests are welcome. Usage questions and examples are best in [Discussions](https://github.com/scottvr/phart/discussions).

## Documentation conventions

- **Links and images in `README.md` must be absolute URLs.** PyPI renders the README as the project page and resolves relative links against pypi.org, where they 404. Link to `https://github.com/scottvr/phart/blob/main/<file>` for files and `https://github.com/scottvr/phart/tree/main/<dir>` for directories. In-page anchors (`#section`) are fine. _Enforced by `tests/test_docs.py`, which also fails if such a link points at a file that doesn't exist, e.g. after a rename._
- **Every CLI flag that sets a `LayoutOptions` field is listed in [docs/api-options.md](https://github.com/scottvr/phart/blob/main/docs/api-options.md)** with its API equivalent. Most docs examples use the CLI, and this page is how API users translate them. _Enforced by `tests/test_cli.py`._
- **Every `LayoutOptions` field, public `ASCIIRenderer` method and `render_svg` parameter is listed in [docs/python-api.md](https://github.com/scottvr/phart/blob/main/docs/python-api.md)**, and the coloured-SVG recipe there must run. _Enforced by `tests/test_docs.py`._
- **Generated pages are rebuilt, not edited.** The pictures and command blocks in `README.md` and `docs/LAYOUT-STRATEGIES.md` come from `python examples/layout_strategies.py`, and `docs/reference/cli.md` from `python tools/generate_cli_reference.py`. Tests fail when either is out of date, or when a recorded example renders differently, so a change to output is always seen in review. _Enforced by `tests/test_layout_strategies.py` and `tests/test_docs.py`._
- **Relative links between docs pages must point at files that exist.** _Enforced by `tests/test_docs.py`._
- **phart shouldn't present misleading output silently.** If information can't be drawn (an edge, a label, a distinction between weights), raise an error, draw it some other way, or add an annotation (see `phart/annotations.py`). Diagnostics go to stderr; annotations are part of the diagram.

## Releasing

A release happens when `project.version` in `pyproject.toml` changes on `main`:

1. Bump the version in `pyproject.toml` and the "Current PyPI release" line in `README.md`.
2. Add a section at the top of `PYPI-RELEASE-NOTES.md` headed exactly `# PHART <version> - PyPI Release Notes`. The publish workflow copies that section into the GitHub Release.
3. Merge to `main` and approve the `pypi` deployment. The workflow runs the tests, builds, publishes to PyPI, then creates the `v<version>` tag and the GitHub Release.

## Debugging rendered output

When testing changes or debugging expected rendered graph output, I make use of
variations on:

```bash
$ phart --shared-ports none --bidirectional-mode separate ...
$ phart --shared-ports minimize --bidirectional-mode separate ...
$ phart --shared-ports any --bidirectional-mode coalesce ...
# and so on...
```

Often, I'll combine those with variations on `--hpad/--vpad`, `--layer/node-sizing` and `--colors` ..., but hopefully unless you're adding a new layout strategy or other such enhancement, you aren't having to do a lot of puzzling about output. If you are, feel free to open an Issue.

## Checks

Before opening a pull request:

```bash
python -m pytest
mypy src
ruff check .
ruff format --check src tests
```
