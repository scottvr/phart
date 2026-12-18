# History

How phart's features arrived, in Scott's words at the time. For each release, see the [release notes](https://github.com/scottvr/phart/blob/main/PYPI-RELEASE-NOTES.md).

## 2.0

This 2.0 release is bigger than any single update in the two years phart has been in development.

I'll try to document all of the new features, but alas, I tend to get too wordy so I've trashed and reverted back the old README several times already. For deep dives into new topics, I'm creating separate docs in the docs directory in the repo.

### Features (some pre-date v2.0 but hadn't been documented yet.)

New stuff is **bolded.**

- Render using ASCII (7-bit) or Unicode characters
- Optional ANSI color for either charset
- Multiple node styles (square, round, diamond, custom)
- Customizable edge characters
- Support for directed and undirected graphs
- Handles cycles and complex layouts
- Bidirectional edge support
- Edge attribute support (and attribute-based coloring of edges)
- Edge label rendering from edge `label` attributes
- Over ten layout strategies
- Orthogonal edge paths (all 90 degree turns, "Manhattan" style)
- **Node labels using multi-column character sets (such as CJK)**
- **Optional width/height pagination for text output**
- **Optional multiline node labels in bounding boxes**
- **mermaid flowchart, svg, and html source output**
- **pagination (horizontal and vertical) with CLI page-selector support**
- **partitioning (horizontal and vertical): set the screen canvas size as a constraint, and adjust ranks/routes to fit within canvas constraints**
- **nodes and edges support arbitrary attributes now, not just label, color, etc)**
- **those attributes can be displayed as labels on nodes and edges**
- **styling, coloring, etc based on attributes is now done with a single unified, simple, and flexible syntax.**
- **not that you asked for it, but connectors and panel headers can now be styled too**
- **and the phart 0.1.4 original node styling and edge styling is now fully realized.**
- **what's a panel header? Check out the new docs in the docs/ directory for deep dives architecturally**
- **the rest I'll try to touch on in this README**
- [docs/architecture/cli-runtime-architecture.md](https://github.com/scottvr/phart/blob/main/docs/architecture/cli-runtime-architecture.md)
- [docs/architecture/style-rules-spec.md](https://github.com/scottvr/phart/blob/main/docs/architecture/style-rules-spec.md)
- [docs/architecture/layout-partitioning-spec.md](https://github.com/scottvr/phart/blob/main/docs/architecture/layout-partitioning-spec.md)

## NEW Features Feb 2026

- binary_tree sort mode
- binary_tree sort can respect "side" properties ("left", 'right")
- bounding box mode (line art rectangles with configurable inner padding)
- (optionally) use labels instead of node names when rendering diagram.
- (optionally) synthesize labels from ordered node attributes and render multiline bbox labels
- (optionally) color edges with ANSI colors to help discern edge paths in dense complex diagrams
- and several **new layout strategies** including `circular`, `bfs`, `shell`, `Kamada-Kawai`, and others.

## NEWER! - Accidental Features

So, I inadvertently merged some code into main that was not intended to be released yet, because it's - while not _**not**_ working, per se - still a little half-baked, and not documented well.

Those are now described under [Output formats](../guide/output-formats.md).
