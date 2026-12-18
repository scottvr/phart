# Output formats

`--output-format` (or the `render_*` methods in Python) chooses what phart writes: `text` (the default, with optional ANSI colour), `svg`, `html`, `mmd` (Mermaid), `latex-markdown`, `ditaa` and `ditaa-puml`.

## SVG and HTML

SVG output draws the same character grid as the terminal, with its colours. `--svg-text-mode path` draws every character as a glyph outline, so the picture looks the same in every viewer. See [svg-renderer.md](../svg-renderer.md) for the modes, fonts and cell shape.

**SVG/HTML enhancements**

I just finished updating the SVG documentation with a couple of surprising results achieved by what was intended to be a silly and useless feature that I didn't actually plan to release. Check out the two vector diagrams at the top of [svg-renderer.md](https://github.com/scottvr/phart/blob/main/docs/svg-renderer.md).

## mermaid output

[`flowchart TD` is now a supported output. Read about it here.](https://github.com/scottvr/phart/blob/main/docs/mermaid-phart.md)

TL;DR:

- `--output-format mmd` along with, optionally `--output yourfile.mmd` (or you can just redirect stdout with `> yourfile.md`
  Will generate a Mermaid `flowchart TD` from your graph.

## LaTeX and GitHub Markdown

Nevertheless, some might notice the command-line options, when running `phart --help` for example, and try to use some of the features, so I figured I may as well explain one of the goofier ones. I've written about it here in [GHM-LATEX.md](https://github.com/scottvr/phart/blob/main/docs/GHM-LATEX.md).
