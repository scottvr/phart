# phart documentation

Start with the [project README](../README.md) for installation and a tour of the CLI.

## Using phart

| Page | For | What's in it |
|---|---|---|
| [python-api.md](python-api.md) | Python | `ASCIIRenderer` methods and parameters, every `LayoutOptions` field with its default and allowed values, a coloured-SVG recipe, the style-rule grammar |
| [api-options.md](api-options.md) | CLI to Python | The `LayoutOptions` field or method behind each CLI flag |
| [LAYOUT-STRATEGIES.md](LAYOUT-STRATEGIES.md) | Both | Every `layout_strategy`, with example output |
| [edge-labels.md](edge-labels.md) | Both | What happens when edge labels don't fit, and which options make room |
| [svg-renderer.md](svg-renderer.md) | Both | SVG output: `text` and `path` modes, fonts, requirements |
| [GHM-LATEX.md](GHM-LATEX.md) | Both | Coloured diagrams in GitHub Markdown via LaTeX |
| [mermaid-phart.md](mermaid-phart.md) | Both | Mermaid flowchart output (`--output-format mmd`, `mermaid_out()`) |
| [TRIADIC-CENSUS.md](TRIADIC-CENSUS.md) | Both | Worked example: the 16 triad types |
| [cling.md](cling.md) | Aside | Notes on a changelog-from-git-history tool |

## Specifications

| Page | What's in it |
|---|---|
| [architecture/style-rules-spec.md](architecture/style-rules-spec.md) | Style rules: the expression language, settable fields, precedence |
| [architecture/layout-partitioning-spec.md](architecture/layout-partitioning-spec.md) | Splitting large layouts into panels (`constrained`, `partition_*`) |
| [architecture/cli-runtime-architecture.md](architecture/cli-runtime-architecture.md) | How the `phart` command runs, from arguments to output |
| [architecture/mermaid-flowchart-syntax.md](architecture/mermaid-flowchart-syntax.md) | Mermaid's flowchart syntax, kept as a reference for the Mermaid writer |

For contributors: [CONTRIBUTING.md](../CONTRIBUTING.md).
