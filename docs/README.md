# phart documentation

The [project README](../README.md) has the overview, pictures and a quick start.

## Getting started

| Page                                                               | What's in it                                          |
| ------------------------------------------------------------------ | ----------------------------------------------------- |
| [getting-started/installation.md](getting-started/installation.md) | Requirements, optional extras, installing from source |
| [getting-started/quick-start.md](getting-started/quick-start.md)   | First graphs from the CLI and from Python             |

## User guide

| Page                                               | What's in it                                                         |
| -------------------------------------------------- | -------------------------------------------------------------------- |
| [guide/cli.md](guide/cli.md)                       | Using the `phart` command, output options, running Python scripts    |
| [guide/python.md](guide/python.md)                 | Using `ASCIIRenderer` from Python                                    |
| [guide/layout.md](guide/layout.md)                 | Layout strategies, node ordering, ports and two-way edges            |
| [LAYOUT-STRATEGIES.md](LAYOUT-STRATEGIES.md)       | Every `layout_strategy`, with example output                         |
| [guide/large-graphs.md](guide/large-graphs.md)     | Pagination, panels and partition metadata                            |
| [edge-labels.md](edge-labels.md)                   | What happens when edge labels don't fit, and which options make room |
| [guide/annotations.md](guide/annotations.md)       | Notes phart adds under a drawing                                     |
| [guide/styling.md](guide/styling.md)               | Character sets, labels, colour, edge glyphs and weights, style rules |
| [guide/output-formats.md](guide/output-formats.md) | Text, SVG, HTML, Mermaid, LaTeX                                      |
| [svg-renderer.md](svg-renderer.md)                 | SVG output: `text` and `path` modes, fonts, cell shape               |
| [mermaid-phart.md](mermaid-phart.md)               | Mermaid flowchart output (`--output-format mmd`, `mermaid_out()`)    |
| [GHM-LATEX.md](GHM-LATEX.md)                       | Coloured diagrams in GitHub Markdown via LaTeX                       |

## Integrations

| Page                                                 | What's in it                                  |
| ---------------------------------------------------- | --------------------------------------------- |
| [integrations/networkx.md](integrations/networkx.md) | Drawing NetworkX graphs and their attributes  |
| [integrations/dot.md](integrations/dot.md)           | DOT files and strings, clusters               |
| [integrations/graphml.md](integrations/graphml.md)   | GraphML files                                 |
| [integrations/mcp.md](integrations/mcp.md)           | phart as a tool for MCP servers and AI agents |

## Reference

| Page                                                                                 | What's in it                                                                                                                                           |
| ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [reference/cli.md](reference/cli.md)                                                 | Every CLI option (generated from `phart --help`)                                                                                                       |
| [python-api.md](python-api.md)                                                       | `ASCIIRenderer` methods and parameters, every `LayoutOptions` field with its default and allowed values, a coloured-SVG recipe, the style-rule grammar |
| [api-options.md](api-options.md)                                                     | The `LayoutOptions` field or method behind each CLI flag                                                                                               |
| [architecture/style-rules-spec.md](architecture/style-rules-spec.md)                 | Style rules: the expression language, settable fields, precedence                                                                                      |
| [architecture/layout-partitioning-spec.md](architecture/layout-partitioning-spec.md) | Splitting large layouts into panels (`constrained`, `partition_*`)                                                                                     |
| [architecture/cli-runtime-architecture.md](architecture/cli-runtime-architecture.md) | How the `phart` command runs, from arguments to output                                                                                                 |
| [architecture/mermaid-flowchart-syntax.md](architecture/mermaid-flowchart-syntax.md) | Mermaid's flowchart syntax, kept as a reference for the Mermaid writer                                                                                 |

## About

| Page                                       | What's in it                                            |
| ------------------------------------------ | ------------------------------------------------------- |
| [about/why-phart.md](about/why-phart.md)   | Why "PHART"?                                            |
| [about/history.md](about/history.md)       | How the features arrived                                |
| [about/used-by.md](about/used-by.md)       | Projects known to use phart                             |
| [rainbow-coloring.md](rainbow-coloring.md) | The NetworkX gallery's rainbow coloring, drawn by phart |
| [TRIADIC-CENSUS.md](TRIADIC-CENSUS.md)     | Worked example: the 16 triad types                      |
| [cling.md](cling.md)                       | Notes on a changelog-from-git-history tool              |

For contributors: [CONTRIBUTING.md](../CONTRIBUTING.md).
