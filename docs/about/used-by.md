# Projects using phart

A few of the projects that draw their graphs with phart. Using it somewhere? Tell us in [Discussions](https://github.com/scottvr/phart/discussions).

## In applications

- [Full Stack Graph Machine Learning](https://github.com/Graphlet-AI/graphml-class): a graph machine learning course from Graphlet AI.
- [ashares_data_collect](https://github.com/YangSal/ashares_data_collect): an A-share market-data platform; phart draws its DAG pipeline.
- [sentinel](https://github.com/armelhbobdad/sentinel): a CLI that finds schedule conflicts calendars miss, and draws them as ASCII graphs.

## In AI agents and tooling

- [The Edge Agent](https://github.com/fabceolin/the_edge_agent): a neurosymbolic agent framework; `--show-graph` draws the running workflow, with progress, using phart.
- [vaultspec-core](https://github.com/nevenincs/vaultspec-core): an AI coding harness with a CLI and an MCP server; phart draws its document graph.
- [agent-stack-public](https://github.com/grahama1970/agent-stack-public): agent skills, including [`phart-dag-chart`](https://github.com/grahama1970/agent-stack-public/tree/main/skills/phart-dag-chart), which charts DAG contracts and execution receipts in the terminal.
- [glyph-arts](https://github.com/2233admin/glyph-arts): a terminal chart toolkit (29 chart types) packaged as an agent skill; phart is its graph engine.

## As one of several renderers

- [reflow](https://github.com/freva-org/reflow): an HPC workflow engine whose `dag --format` offers `text`, `mermaid`, `dot` and `phart`, the last for a Unicode diagram right in the terminal.

## ...and more

Libraries offering phart as an optional extra (such as [doeff](https://pypi.org/project/doeff/) and [pizza-lib](https://pypi.org/project/pizza-lib/)), agent skills that tell the agent to draw with phart, and a package in [nixpkgs](https://github.com/NixOS/nixpkgs/tree/master/pkgs/development/python-modules/phart).
