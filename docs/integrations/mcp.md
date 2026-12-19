# MCP and AI agents

phart is pure Python, has no system dependencies, and produces plain text, which makes it easy to hand to an AI agent as a tool: the agent builds or receives a graph, and gets back a diagram it can read, show, or save. Several projects already wrap phart as a tool for MCP (Model Context Protocol) servers and agent harnesses.

A tool can be as small as this:

```python
import networkx as nx
from phart import ASCIIRenderer, LayoutOptions


def draw_graph(edges: list[tuple[str, str]], svg: bool = False) -> str:
    """Draw a directed graph given as (source, target) pairs."""
    renderer = ASCIIRenderer(
        nx.DiGraph(edges), options=LayoutOptions(bboxes=True, use_ascii=False)
    )
    return renderer.render_svg() if svg else renderer.render()
```

Register that function with your MCP server or agent framework as a tool. Text output is what an agent reads best; SVG suits a chat or web UI.

Notes phart adds under a drawing ([annotations](../guide/annotations.md)), such as `Edge not drawn (no room): a -> b`, tell the agent when the drawing left something out, so it can retry with more spacing or another layout. `renderer.annotations` has the same notes as data.

## Projects using phart

- [vaultspec-core](https://github.com/nevenincs/vaultspec-core): an AI coding harness with a CLI and an MCP server; phart draws its document graph.
- [The Edge Agent](https://github.com/fabceolin/the_edge_agent): an agent framework whose `--show-graph` draws the running workflow with phart.
- [agent-stack-public](https://github.com/grahama1970/agent-stack-public): agent skills, including [`phart-dag-chart`](https://github.com/grahama1970/agent-stack-public/tree/main/skills/phart-dag-chart), which charts DAG contracts and execution receipts in the terminal.

More projects that use phart, agent or not: [projects using phart](../about/used-by.md).
