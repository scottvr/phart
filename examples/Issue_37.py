import networkx as nx
from phart import ASCIIRenderer

g = nx.DiGraph()
g.add_edge("a", "b")
g.add_edge("b", "c")
g.add_edge("c", "d")
g.add_edge("a", "d")
# g.add_edge("d", "c")


renderer = ASCIIRenderer(
    graph=g,
)
print(renderer.render())
