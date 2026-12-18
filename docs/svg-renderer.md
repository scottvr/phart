> **Requirements.** The default `text` mode needs nothing extra. `path` mode needs `fonttools`, and unless you give it a font file with `--svg-font-path`, it also needs `matplotlib` to find the font by family name. `pip install phart[svg]` installs both.
>
> **Colour.** SVG output uses the same colours as the terminal: turn them on with `--colors` (`ansi_colors=True` in Python). `text` and `path` mode draw the same colours.
>
> **Which mode.** `path` mode looks the same everywhere, because the glyphs are in the file; with no `--svg-font-path` it uses the font matplotlib finds for `--svg-font-family` (DejaVu Sans Mono for the default `monospace`, which matplotlib ships). `text` mode is smaller, but the viewer picks the font, so line joins depend on it.
>
> **From Python**, call `ASCIIRenderer.render_svg()`; its parameters and a copy-paste recipe for a coloured SVG are in [python-api.md](python-api.md).

# Under Development

So I actually didn't mean to ship all of the new file parsers and writers while they're still experimental, but they're stable so when
I unintentionally merged them into main, I just went with it and started writing documentation. 

One interesting thing that I didn't actually anticipate until after I started playing with the SVG modes, fixing bugs, and testing limits,
is that aside from being vectors and zoomable beyond what a character display or even a modern emulated terminal with great resolution, a screenshot,
etc, is that since the SVG is not generated directly from the Graph data, but rather from the output of the ASCIIRenderer, while the paths are still limited to 90 degree angles, the geography of the graph diagram can span much larger, so with appropriate use of layer spacing, node spacing, and the H and V padding,  you can render really compact and densely populated graphs, with paths intricate that remain visibly distinct. 

[Here's another take on "Rainbow Coloring" that takes adantage of these benefits bestowed by virtue of SVG,](https://raw.githubusercontent.com/scottvr/phart/2a156248eb906b7f30e3a3f73ff56664625788db/examples/nx-rainbox-coloring.svg)

Another cool thing about this is since it is essentially using a virtual x/y grid as if it were a console display, you can have the SVG use a font that is not monospaced, but it will be arranged monospace regardless of kerning or glyph positioning hints given by the font itself; PHART decides it's all on a grid. :-) Some really nice looking diagrams can result, despite the primitive orthogonal constrains PHART works in by design.

[And here is a very clean, monospaced look from the AquaKana font!](https://raw.githubusercontent.com/scottvr/phart/2a156248eb906b7f30e3a3f73ff56664625788db/examples/unix.gv.svg)

I'm quite pleased with the results. Let me know if you do anything cool with SVG in PHART.

# SVG Renderer

PHART provides two SVG output modes:

- `text` mode (default): writes cell content as SVG `<text>` elements.
- `path` mode: writes glyph outlines as SVG `<path>` elements.

`path` mode is useful when you need deterministic output across environments (no font substitution drift in SVG viewers).

## Install

```bash
pip install phart[svg]
```

`phart[svg]` includes:

- `fonttools` (glyph outline extraction)
- `matplotlib` (font family name lookup when no explicit font path is passed)

## CLI usage

These examples all show stdout redirection for saving files, but I will mention that there is also an `--output <filename>` flag if you care to use it.  It's really just a matter of preference now, but originally due to differences in how the output is handled in the maybe obscure mode where you use the CLI to run the contents of an existing .py script as if it were a graph input source, I have two different paths in the CLI - one that directly renders and outputs, and the other *captures* the output of the first method, and then writes it to wherever. *Right now* it seems useless, so redirection or passing a filename is just a matter of preference, but I may keep the two pathways even after I finish the refactor to enable more wonky "framebuffer" type pipelines on giant virtual character-mode displays. Also, with as nicely surprising having SVG as an output target turned out to be (I was trying to be a smartass when I first had the idea to add it; a bit like the entire premise of building PHART in the first place. It's sometimes surprising how actually useful or fun things that are "obviously" a ridiculous waste of effort can be), I hesitate to eliminate the awkward path on the chance that a surprising use for it may appear later down the line.


### Default text mode

```bash
phart --output-format svg graph.dot > graph.svg
```

### Glyph path mode with explicit font path

```bash
phart --output-format svg \
  --svg-text-mode path \
  --svg-font-path /path/to/font.ttf \
  graph.dot > graph.svg
```

### Glyph path mode with font family lookup

```bash
phart --output-format svg \
  --svg-text-mode path \
  --svg-font-family "Menlo" \
  graph.dot > graph.svg
```

### From Python

```python
from phart import ASCIIRenderer

renderer = ASCIIRenderer(G, ansi_colors=True, use_ascii=False)
svg = renderer.render_svg(text_mode="path", font_family="Menlo", cell_px=14)
```

`render_svg()` returns the document as a string. `--svg-cell-size`, `--svg-font-family`, `--svg-text-mode`, `--svg-font-path`, `--svg-fg`, `--svg-bg`, `--svg-cell-aspect` and `--svg-line-height` are its `cell_px`, `font_family`, `text_mode`, `font_path`, `fg_color`, `bg_color`, `cell_aspect` and `line_height` parameters.

## Cell shape

Characters sit on a grid shaped like a terminal's: `--svg-cell-size` is the font size, and each cell is `--svg-cell-aspect` times that wide and `--svg-line-height` times that tall.

- `text` mode defaults to 0.6 wide and 1.125 tall. That's the width of common monospace fonts, and short enough that `│` joins up in Menlo, DejaVu Sans Mono and Courier New. Monaco's `│` is only 0.85 em tall, so its vertical lines show gaps in `text` mode; use `path` mode, or `--svg-line-height 0.85`.
- `path` mode takes both from the font: its character width, and the height of its `│` glyph, so lines join exactly.
- `--svg-cell-aspect 1.0 --svg-line-height 1.0` gives the square cells phart used before 2.5.0, byte for byte in `text` mode. Square cells are what made lines look dashed and letters spaced out.

## Notes

- `text` mode remains the default for speed and broad compatibility.
- Node, edge, label and subgraph colours are drawn the same in `text` and `path` mode. (Before 2.3.2, `path` mode drew everything in the foreground colour.)
- If a glyph is missing in the selected font, that character is skipped.
- In `path` mode glyphs sit on a common baseline, as in a terminal. (Before 2.5.0 each glyph was centred in its cell, so `_` floated up to look like `-`.)

## Troubleshooting

- `SVG path glyph mode requires fonttools`: install `phart[svg]` or `fonttools`.
- `--svg-font-path not found`: verify the path is correct and readable.
- `Could not resolve font '...':` pass `--svg-font-path` explicitly.

