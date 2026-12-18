# Styling and character sets

## Character Sets

- `--charset unicode` (default): Uses Unicode box drawing characters and arrows for
  cleaner visualization
- `--charset ascii`: Uses only 7-bit ASCII characters, ensuring maximum compatibility
  with all terminals
- `--charset ansi`: Uses ASCII glyphs while allowing ANSI color escapes (good for
  older terminals that support ANSI colors but not Unicode line-art)

## Label Synthesis and Multiline BBoxes

When node labels are enabled with `--labels` (or `--node-labels`), and a node does not define `label`, PHART can synthesize label text from ordered attribute paths:

```bash
phart --labels --bboxes \
  --node-label-lines name,birt.date,deat.date \
  examples/gedcom.py
```

Notes:

- `name,birt.date,deat.date` renders those three values in order (multiline in bboxes by default).
- You can also use dotted paths directly, such as `name,birt.date,deat.date`.
- Use `--bbox-singleline-labels` if you want to flatten embedded newlines to one rendered line.
- `--node-label-max-lines` caps how many synthesized lines are emitted. It is a line _count_, not a width; to constrain width, use `--node-label-width` below.

## Constraining Label Width

Long labels otherwise render as one very wide box. `--node-label-width COLS` wraps them instead, so no node is wider than `COLS`:

```bash
phart --labels --bboxes --node-label-width 24 examples/gedcom.py
```

```text
┌───────────────────┐
│ a very long label │
│ that should wrap  │
│ somewhere         │
└───────────────────┘
```

Notes:

- `COLS` is the **total** rendered width. Box borders, `--hpad` padding, and any `--style` decorators are charged against it, so the box never exceeds `COLS` — raising `--hpad` narrows the text rather than widening the box.
- Requires `--bboxes`, since wrapped lines need a box to be painted into. Combining it with `--bbox-singleline-labels` is an error.
- Explicit newlines in a label break lines first; wrapping then applies within each of those lines, so hand-authored breaks are preserved.
- Wide (CJK) glyphs are counted as the two columns they occupy.
- A single word longer than the budget is hard-broken rather than allowed to overflow the box.
- `--uniform` still works: every box is sized to the widest wrapped line.

The Python API equivalent is `LayoutOptions(bboxes=True, node_label_max_width=24)`.

## Labelling with label properties

The label support can make an interesting but uninformative diagram suddenly more meaningful, and beautiful IMHO.
Take a look at this **Unix Family Tree** (also from a .dot file); I think it's gorgeous.

<img width="700" height="600" alt="unix-family-tree" src="https://github.com/user-attachments/assets/1475614f-0f6b-425e-b088-7f121bef27d9" />

## Colour

ANSI color support turned out more interesting than I expected. Not completely satisfied with it, I ended up enabling four modes to the feature: color by source, color by target, color by path, and color by edge attributes. Here's an example of `edge_anchors=ports`, `colors=source`, using a graph of Golang package dependencies.

<img width="700" height="600" alt="go-package-dependencies" src="https://github.com/user-attachments/assets/932ce0db-cc4e-42ce-b77e-895ecf80fb56" />

I'm not sure it's all _that_ much easier to discern what goes to where, but it sure is fun to look at.

For a dense, fully connected example, see the [rainbow coloring demo](../rainbow-coloring.md).

## Edge Glyph Presets and Arrow Styles

You can set global edge line-art and arrowhead style without per-glyph mapping:

```bash
phart --edge-glyph-preset thick --edge-arrow-style unicode your_graph.py
```

Full style-rule semantics and field reference: [docs/architecture/style-rules-spec.md](https://github.com/scottvr/phart/blob/main/docs/architecture/style-rules-spec.md)

## Node decorators can also be driven by style rules:

```bash
phart --labels \
  --style-rule 'node: sex=="F" -> prefix=(,suffix=)' \
  --style-rule 'node: sex=="M" -> prefix=[,suffix=]' \
  examples/gedcom.py
```

Style rules still win for keys they set:

```bash
phart --edge-glyph-preset thick \
  --style-rule 'edge: role=="link" -> line_vertical=!,arrow_down=x' \
  your_graph.py
```

### Legacy note:

- Legacy global style fields continue to work.
- Style rules are the preferred per-node/per-edge customization path and take precedence for overlapping keys.

**Compatibility / breaking-notes:**

- Style-rule validation is strict: unknown `set` keys and wrong target/key combinations now fail fast with explicit errors.
- Edge glyph rule values must be single-cell glyphs (multi-character and wide glyphs are rejected).
- `--edge-arrow-style unicode` is automatically coerced to ASCII when using ASCII charset mode.

## Edge Weights as Line Thickness (2.3.0)

`--edge-weight ATTR` (API: `edge_weight_attr`) draws edges heavier by a numeric edge attribute. Unicode has three line levels (`─`, `━`, `═`) and ASCII two (`-`/`|`, `=`/`#`):

```
$ phart --flow right --edge-weight weight chain.dot
[a]─>[b]━>[c]═>[d]
```

When there are more distinct values than levels, phart bins them and adds a legend, because one thickness now stands for several weights:

```
══ 1000   ━━ 10–100   ── 0–1   (edge weight)
```

- `--edge-weight-scale rank` (default) splits the sorted distinct values evenly; `log` and `linear` split the value range.
- `--edge-weight-thresholds 10,100` sets the bin boundaries yourself.
- Style rules still win: `--style-rule 'edge: weight > 5 -> preset=thick'` (or `preset=default` to keep one edge plain).
- Edges that share a segment can show only one weight there; `--edge-anchors ports --shared-ports none` gives each edge its own path.
- Weights never move nodes. To let spring/kamada-kawai layouts use them for placement, pass `--layout-weight ATTR` (API: `layout_weight_attr`).
