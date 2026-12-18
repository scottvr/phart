# Contributing to PHART

Bug reports and pull requests are welcome. Usage questions and examples are best in [Discussions](https://github.com/scottvr/phart/discussions).

## Documentation conventions

- **Links and images in `README.md` must be absolute URLs.** PyPI renders the README as the project page and resolves relative links against pypi.org, where they 404. Link to `https://github.com/scottvr/phart/blob/main/<file>` for files and `https://github.com/scottvr/phart/tree/main/<dir>` for directories. In-page anchors (`#section`) are fine. *Enforced by `tests/test_docs.py`, which also fails if such a link points at a file that doesn't exist, e.g. after a rename.*
- **Every CLI flag that sets a `LayoutOptions` field is listed in [docs/api-options.md](https://github.com/scottvr/phart/blob/main/docs/api-options.md)** with its API equivalent. Most docs examples use the CLI, and this page is how API users translate them. *Enforced by `tests/test_cli.py`.*
- **Every `LayoutOptions` field, public `ASCIIRenderer` method and `render_svg` parameter is listed in [docs/python-api.md](https://github.com/scottvr/phart/blob/main/docs/python-api.md)**, and the coloured-SVG recipe there must run. *Enforced by `tests/test_docs.py`.*
- **phart shouldn't present misleading output silently.** If information can't be drawn (an edge, a label, a distinction between weights), raise an error, draw it some other way, or add an annotation (see `phart/annotations.py`). Diagnostics go to stderr; annotations are part of the diagram.

## Releasing

A release happens when `project.version` in `pyproject.toml` changes on `main`:

1. Bump the version in `pyproject.toml` and the "Current PyPI release" line in `README.md`.
2. Add a section at the top of `PYPI-RELEASE-NOTES.md` headed exactly `# PHART <version> - PyPI Release Notes`. The publish workflow copies that section into the GitHub Release.
3. Merge to `main` and approve the `pypi` deployment. The workflow runs the tests, builds, publishes to PyPI, then creates the `v<version>` tag and the GitHub Release.

## Checks

Before opening a pull request:

```bash
python -m pytest
mypy src
ruff check .
ruff format --check src tests
```
