# Annotations

The legend is an _annotation_: a note phart adds to the diagram so it doesn't mislead. Annotations are printed with the drawing (and in SVG/HTML output), never on stderr.

- `--annotations auto` (default) shows them only when information would otherwise be lost; `always` shows them all; `none` shows none.
- `--hide-annotation weight-legend` hides one kind (repeatable).
- API: `LayoutOptions(annotations=..., hidden_annotations=(...))`; `renderer.annotations` lists them all, whatever the settings.

Kinds:

- `weight-legend`: what each line thickness stands for, when it stands for more than one weight.
- `unplaced-edge-label`: an edge label phart couldn't place without cutting it or covering something else, e.g. `Edge label not shown (no room): a -> d: "SKIP"`. A label is never shown cut or partly overwritten. After 10 of these, the rest are counted in one line; `--annotations always` lists them all.
- `undrawn-edge`: an edge phart couldn't draw at all, because its endpoints are too close (`Edge not drawn (no room): 3 -> 8`), or a self-loop.
- `layout-hint`: how to make room, shown when an edge or label didn't fit. See [docs/edge-labels.md](https://github.com/scottvr/phart/blob/main/docs/edge-labels.md) for what each option does.
