# When edge labels don't fit

phart draws an edge label only where it fits whole: on or beside its own edge, without covering a node, an arrowhead, a junction, another edge or another label. A label with no such place is left out of the drawing and listed under it, so you never see a cut or overwritten label that looks like something else.

The examples on this page come from [examples/labels_dense.py](../examples/labels_dense.py).

## What it looks like

Twelve junctions on a grid, each road labelled with its length (`--edge-labels km`, or `edge_label_attr="km"` in Python):

```
       [A]
    ┌─3─┴10┐
    v      v
   [B]    [E]
 ┌17┴─7─┬18┴─8─┐
 v      v      v
[C]    [F]    [I]
 ├──4───┼──5───┤ 16
 v 14   v      v
[D]    [G]    [J]
 └11┬12─┴19┬─6─┘
    v      v
   [H]    [K]
    └─9─┬13┘
        v
       [L]

Edge label not shown (no room): F -> G: "15"
To make room for edge labels, try more spacing (--node-spacing 8 --layer-spacing 6), panels (--constrained --target-canvas-width N), or another layout (--layout kamada_kawai, --flow right).
```

The lines under the diagram are [annotations](../README.md#annotations):

- `unplaced-edge-label`: one line per label that wasn't drawn. After 10, the rest are counted in a single line (`...and 19 more edge labels not shown`); `--annotations always` (`annotations="always"`) lists them all, and `renderer.annotations` always has every one.
- `layout-hint`: what to try. Hide either with `--hide-annotation` (`hidden_annotations`).

Edges get the same treatment. When two nodes end up with no room between them for a line, the edge is listed as `Edge not drawn (no room): 3 -> 8` (kind `undrawn-edge`) instead of silently missing, and the same remedies apply. Self-loops are listed as `Edge not drawn (self-loop)`.

## Making room

With the suggested spacing, every label fits:

```bash
phart --edge-labels km --node-spacing 8 --layer-spacing 6 roads.dot
```

```
           [A]
      ┌──3──┤
      │     └10──┐
      │          │
      │          │
      v          v
     [B]        [E]
 ┌17──┤     ┌18──┤
 │    └──7──┤    └──8──┐
 │          │          │
 │          │          │
 v          v          v
[C]        [F]        [I]
 ├────4─────┤          │
 │          ├────5─────┤
 │ 14       │ 15       │ 16
 │          │          │
 v          v          v
[D]        [G]        [J]
 └11──┐     ├19──┐     │
      ├─12──┘    ├──6──┘
      │          │
      │          │
      v          v
     [H]        [K]
      └──9──┐    │
            ├13──┘
            │
            │
            v
           [L]
```

On a denser graph (26 nodes, 41 labelled edges), here is how many labels each remedy leaves out:

| Options | Labels not shown |
|---|---|
| default | 29 |
| `--node-spacing 8` | 25 |
| `--layer-spacing 6` | 18 |
| `--node-spacing 8 --layer-spacing 6` | 11 |
| `--flow right` | 10 |
| `--constrained --target-canvas-width 30` | 6 |
| `--constrained --target-canvas-width 30 --node-spacing 8 --layer-spacing 6` | 0 |
| `--layout kamada_kawai` | 0 |
| `--layout spring` | 0 |
| `--layout circular` | 3 |

- **Spacing** is the dependable first step. Node and layer spacing together do much more than either alone. In Python: `node_spacing=8, layer_spacing=6`.
- **Panels** (`constrained=True, target_canvas_width=N`) split a large graph into smaller drawings with more room each. An edge between panels is listed under its panel as a connector reference, with its label: `-> [P4] 0->26 "0>26"`. See [layout-partitioning-spec.md](architecture/layout-partitioning-spec.md).
- **Force-directed layouts** (`--layout kamada_kawai` or `spring`; `layout_strategy=...` in Python) spread the nodes over two dimensions, which leaves room for nearly every label and also routes fewer edges through other nodes. The price is size: the dense graph grows from 59x16 characters to about 112x77, and you lose the top-to-bottom reading of a layered drawing. `kamada_kawai` needs SciPy and falls back to `spring` without it. See [LAYOUT-STRATEGIES.md](LAYOUT-STRATEGIES.md).
- **`--flow right`** changes which way the labels run. It helped the dense graph here, but the grid above goes from one label not shown to three, so check the result.
- **Pagination** (`--paginate-output-width`, `--paginate-output-height`) doesn't make room: it cuts the finished drawing into pages, so the same labels are missing. It is useful together with spacing, to read a drawing that has become wider than your terminal.

Bounding boxes (`--bboxes`) and the other layered strategies (`layered`, `hierarchical`, `bfs`) didn't change these counts much.
