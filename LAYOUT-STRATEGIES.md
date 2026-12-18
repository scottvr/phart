# Layout Strategy Examples

Supported modes are below. Each name is the exact value to pass: `phart --layout kamada_kawai` on the command line, `LayoutOptions(layout_strategy="kamada_kawai")` in Python. Hyphens work too (`kamada-kawai`).

- **auto** (default) - This is the original PHART hierarchical layout method with explicit handling of triads vertically.
- **hierarchical** - This is the legacy hierarchical layout. Falls back to "layered" if cycle detected.
- **vertical** - Legacy, for 3-node directed graphs only (triads): one node on top, two below. `auto` already uses it for those. On any other graph phart warns and uses `auto` instead.
- **layered** - Most strategies have this as a fallback. Nodes are assigned to topological layers (for DAGs) or BFS-like depth layers (for cyclic/non-DAG directed graphs), then centered per layer.
- **bfs** - Breadth-First Search
- **bipartite** - Arrange the node in two straight lines.
- **circular** - Arrange the nodes in a circular layout.
- **kamada_kawai** - Positions nodes using Kamada-Kawai path-length cost function. (requires scipy)
- **spring** - Position nodes using Fruchterman-Reingold force-directed algorithm. (fallback for kamada_kawai if scipy not available.)
- **arf** - Position nodes using an attractive-repulsive force model.
- **spiral** - Position nodes along a spiral.
- **shell** - Position nodes in concentric shells (rings), using BFS-derived rings by default.
- **multipartite** - Position nodes in layers of straight lines.
- **planar** - Minimize edge (path) intersections.
- **random** - Positions nodes uniformly at random within the unit square.

## Default/Original (Orthogonal/Hierarchical) Layout

Here's an example of a Graph of circular software dependencies:

```python
   dependencies = {
        "package_a": ["package_b", "requests"],
        "package_b": ["package_c"],
        "package_c": ["package_a"],  # Creates cycle
        "requests": ["urllib3", "certifi"],
    }

    for package, deps in dependencies.items():
        for dep in deps:
            G.add_edge(package, dep)
```

If we then render that with the phart defaults, we get:

<!-- phart-example: circular-default -->

```bash
phart --edge-arrow-style unicode examples/circular.py
```

```
Circular Dependencies:

             [package_a]
           ┌──────↑───────┐
           ↓      │       ↓
      [package_b] │  [requests]
    ┌──────┴──────┼───────┴─────┐
    ↓             ↓             ↓
[certifi]    [package_c]    [urllib3]
```

<!-- /phart-example -->

which is a little bit ambiguous. We can try adding bounding boxes,

setting `layer_spacing=4`, and `colors=source`:

<!-- phart-example: circular-bboxes -->

```bash
phart --bboxes --layer-spacing 4 --colors source --edge-anchors ports --edge-arrow-style unicode examples/circular.py
```

<img alt="circular dependencies with boxes, layer spacing 4 and source colours" src="docs/images/layout-strategies/circular-bboxes.svg" />
<!-- /phart-example -->

That is clearer. But maybe this graph is a good case for
using one of the new layout algorithms.

Speaking of **new**.. I know I've already embedded these in the README, but here's these two again, just because I find them so nice to look at. And they're screenshots of my plain text terminal from within vscode:

<!-- phart-example: unix -->

```bash
phart --bboxes --edge-arrow-style unicode examples/unix.gv.txt
```

<img alt="Unix family tree" src="docs/images/layout-strategies/unix.svg" />
<!-- /phart-example -->

and...

<!-- phart-example: go-packages -->

```bash
phart --bboxes --labels --colors source --edge-anchors ports --edge-arrow-style unicode examples/go-package.dot
```

<img alt="Go package dependencies" src="docs/images/layout-strategies/go-packages.svg" />
<!-- /phart-example -->

OK. **Now back to our circular dependency graph** with a few different new strategies.

Let's see how it looks with the `bipartite` strategy:

### bipartite

<!-- phart-example: circular-bipartite -->

```bash
phart --bboxes --layout bipartite --colors target --edge-anchors ports --edge-arrow-style unicode examples/circular.py
```

<img alt="circular dependencies, bipartite layout, target colours" src="docs/images/layout-strategies/circular-bipartite.svg" />
<!-- /phart-example -->

It is different. It _is_ actually clearer as you can
plainly see the circular inter-dependencies indicated
by the layout, colors and edge connection indicators.
We could also have instructed phart to draw all of the bounding boxes to be the size of the widest one,
which would have the effect of making the two columns look more uniform and obviously straight vertical lines.

How about that new **circular** layout, since it's a _circular_ dependency graph:

### circular

<!-- phart-example: circular-circular-path -->

```bash
phart --bboxes --layout circular --colors path --edge-arrow-style unicode examples/circular.py
```

<img alt="circular dependencies, circular layout, path colours" src="docs/images/layout-strategies/circular-circular-path.svg" />
<!-- /phart-example -->

To me that makes it harder to see the cycle.
But the color algorithm (this time I used "colors=path")
and the arrowheads do allow you to deduce what's happening,
even though some paths are atop one another. We can see that
`urllib` _appears_ to go to `certifi` with a single directed
arrowhead and a solid green path. However, since `package_b`
must be going to `package_c` (by the arrowhead and the color,
and the fact that we know when there are colliding/overlapping
edges/paths, the color becomes gray), which means that `package_c`
must be going to `package_a`, and well..

Deducing connections is not ideally what we want from a visual representation,
so we can take that as a cue to uses a different layout, or perhaps the colors
being gray in so many edge paths gives us another idea. Let's set the edge_anchor
strategy to "ports" instead of the default center anchor for edge paths to be drawn.

Heck, we may not even find color useful if we do that:

<!-- phart-example: circular-circular-ports -->

```bash
phart --bboxes --layout circular --edge-anchors ports --edge-arrow-style unicode examples/circular.py
```

<img alt="circular dependencies, circular layout, port anchors" src="docs/images/layout-strategies/circular-circular-ports.svg" />
<!-- /phart-example -->

Yeah, it is clear what connects to what now.

Speaking of **circular**... Sometimes when there are many nodes, setting `colors=target`
can give quick and useful visual information.

Here's a different graph in colored circular layout, with the edge paths colored to match their destination edge for easier visual tracing:

<!-- phart-example: sem-circular -->

```bash
phart --bboxes --layout circular --colors target --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, circular layout, target colours. Edge not drawn (no room): text -&gt; math. Edge not drawn (no room): vis -&gt; x1. Edge not drawn (no room): vis -&gt; math. To make room for edges, try more spacing (--node-spacing 8 --layer-spacing 6), panels (--constrained --target-canvas-width N), or another layout (--layout kamada_kawai, --flow right)." src="docs/images/layout-strategies/sem-circular.svg" />
<!-- /phart-example -->

### shell

Similar in shape to the circular layout we have **shell**,
which is a layout made from nodes arranged in concentric circles:

<!-- phart-example: sem-shell -->

```bash
phart --bboxes --layout shell --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, shell layout" src="docs/images/layout-strategies/sem-shell.svg" />
<!-- /phart-example -->

### spiral

Which brings us to another circle-adjacent layout pattern,
the archimedes spiral:

<!-- phart-example: sem-spiral -->

```bash
phart --bboxes --layout spiral --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, spiral layout" src="docs/images/layout-strategies/sem-spiral.svg" />
<!-- /phart-example -->

It's visually interesting, but it doesn't add much value in helping interpret any relationships;
it's just cool-looking. Here are a few more where the layout is really just an aestheic or
page-constrait concern; a matter of preference.

### spring

<!-- phart-example: sem-spring -->

```bash
phart --bboxes --layout spring --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, spring layout" src="docs/images/layout-strategies/sem-spring.svg" />
<!-- /phart-example -->

### Kamada-Kawai

<!-- phart-example: sem-kamada-kawai -->

```bash
phart --bboxes --layout kamada_kawai --colors source --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, Kamada-Kawai layout. Edge not drawn (no room): text -&gt; x5. To make room for edges, try more spacing (--node-spacing 8 --layer-spacing 6), panels (--constrained --target-canvas-width N), or another layout (--layout kamada_kawai, --flow right)." src="docs/images/layout-strategies/sem-kamada-kawai.svg" />
<!-- /phart-example -->

### ARF (attractive-repulsive force)

<!-- phart-example: sem-arf -->

```bash
phart --bboxes --layout arf --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, ARF layout" src="docs/images/layout-strategies/sem-arf.svg" />
<!-- /phart-example -->

I feel like there was a reason I did this one in b&w, but I can't recall what I
wanted to demonstrate by that. _shrug_

### random

<!-- phart-example: sem-random-1 -->

```bash
phart --bboxes --layout random --colors source --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, random layout" src="docs/images/layout-strategies/sem-random-1.svg" />
<!-- /phart-example -->

Really, it is random. Rendered again with the exact same options:

<!-- phart-example: sem-random-2 -->

```bash
phart --bboxes --layout random --colors source --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, random layout again" src="docs/images/layout-strategies/sem-random-2.svg" />
<!-- /phart-example -->

### planar

<!-- phart-example: sem-planar -->

```bash
phart --bboxes --layout planar --colors source --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, planar layout" src="docs/images/layout-strategies/sem-planar.svg" />
<!-- /phart-example -->

### multipartite

<!-- phart-example: sem-multipartite -->

```bash
phart --bboxes --layout multipartite --colors target --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, multipartite layout" src="docs/images/layout-strategies/sem-multipartite.svg" />
<!-- /phart-example -->

### bfs

<!-- phart-example: sem-bfs -->

```bash
phart --bboxes --layout bfs --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, bfs layout" src="docs/images/layout-strategies/sem-bfs.svg" />
<!-- /phart-example -->

So, as the **breadth-first sort** makes clear in that image,
it is not the best choice to layout this particular graph.

Speaking of choices. I wanted to demonstrate a little more about
how other options might be worth tweaking before changing the entire layout strategy.
(Then again, ease of trying out different options is the reason I put so much time
into the phart cli. It's fun to experiment.)

So, take a look at this graph render, using **phart**'s original "legacy" layout engine:

<!-- phart-example: sem-hierarchical -->

```bash
phart --bboxes --edge-anchors ports --node-spacing 1 --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph, hierarchical layout" src="docs/images/layout-strategies/sem-hierarchical.svg" />
<!-- /phart-example -->

It's correct, but it seems intuitively inverted.
We have a `--flow up` option for cases like that:

<!-- phart-example: sem-flow-up -->

```bash
phart --bboxes --edge-anchors ports --node-spacing 1 --flow up --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph flowing up" src="docs/images/layout-strategies/sem-flow-up.svg" />
<!-- /phart-example -->

That makes more sense to me inverted like that,
but what a mess at those bottom rows. Let's increase `layer_spacing`:

<!-- phart-example: sem-flow-up-spacing-4 -->

```bash
phart --bboxes --edge-anchors ports --node-spacing 1 --flow up --layer-spacing 4 --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph flowing up, layer spacing 4" src="docs/images/layout-strategies/sem-flow-up-spacing-4.svg" />
<!-- /phart-example -->

And still a bit confusing. We'll increases the `layer_spacing` further:

<!-- phart-example: sem-flow-up-spacing-6 -->

```bash
phart --bboxes --edge-anchors ports --node-spacing 1 --flow up --layer-spacing 6 --edge-arrow-style unicode examples/sem-path.dot
```

<img alt="sem-path graph flowing up, layer spacing 6" src="docs/images/layout-strategies/sem-flow-up-spacing-6.svg" />
<!-- /phart-example -->

If this is still too hard to follow in the hierarchical layout, you can experiment more with spacing or just try a new layout. FWIW, even in B&W, it turns out that what, to me, is the intuitive way to see those crossing edge lines is actually correct, so though it looked _potentially_ confusing to me even with more layer_spacing, it was actually fine.

I hope you enjoyed taking a look at how different layouts effect legibility of the information conveyed by your ascii visualization of a graph using **phart**.

## Other layouts

Let me know if you wan't to discuss implementing another layout strategy
by opening an Issue or starting a Discussion thread. Cheers!

###

For more examples in copy/pasted text and screenshots, checkout these other pages

(the first link explains why some of these examples are images, even though it's all plain text and should be pasteable inline)

- https://github.com/scottvr/phart/blob/main/docs/GHM-LATEX.md
- https://github.com/scottvr/phart/blob/main/docs/TRIADIC-CENSUS.md
- https://github.com/scottvr/phart/blob/main/docs/svg-renderer.md
- https://github.com/scottvr/phart/blob/main/docs/index.md
