"""Layout management for PHART ASCII graph rendering.

This module handles the calculation of node positions and edge routing
for ASCII graph visualization.
"""

import math
import re
import warnings
from collections import deque
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx

from .rendering import nodes as nodes_mod
from .styles import LayoutOptions


def _ordered_subgraph(graph: Any, nodes: Any) -> Any:
    """Copy of ``graph`` restricted to ``nodes``, in the graph's node order."""
    keep = set(nodes)
    order = [n for n in graph.nodes() if n in keep]
    sub = graph.__class__()
    sub.graph.update(graph.graph)
    sub.add_nodes_from((n, dict(graph.nodes[n])) for n in order)
    if graph.is_multigraph():
        sub.add_edges_from(
            (u, v, k, dict(d))
            for u, v, k, d in graph.edges(order, keys=True, data=True)
            if v in keep
        )
    else:
        sub.add_edges_from(
            (u, v, dict(d)) for u, v, d in graph.edges(order, data=True) if v in keep
        )
    return sub


@dataclass(frozen=True)
class CrossPartitionEdge:
    source_partition: int
    dest_partition: int
    edge_id: str
    u: Any
    v: Any

    def to_export_dict(self) -> Dict[str, Any]:
        return {
            "source_partition": self.source_partition,
            "source_partition_number": self.source_partition + 1,
            "dest_partition": self.dest_partition,
            "dest_partition_number": self.dest_partition + 1,
            "edge_id": self.edge_id,
            "u": str(self.u),
            "v": str(self.v),
        }


@dataclass(frozen=True)
class PartitionPlan:
    partitions: List[List[Any]]
    partition_layer_ranges: List[Tuple[int, int]]
    node_to_partition: Dict[Any, int]
    cross_partition_edges: List[CrossPartitionEdge]

    def to_export_dict(self) -> Dict[str, Any]:
        sorted_nodes = sorted(
            self.node_to_partition.items(),
            key=lambda item: (item[1], str(item[0])),
        )
        partition_items: List[Dict[str, Any]] = []
        for partition_idx, partition_nodes in enumerate(self.partitions):
            rank_start: Optional[int] = None
            rank_end: Optional[int] = None
            if partition_idx < len(self.partition_layer_ranges):
                start, end = self.partition_layer_ranges[partition_idx]
                rank_start = start
                rank_end = max(start, end - 1)
            primary_nodes = [
                node
                for node in partition_nodes
                if self.node_to_partition.get(node) == partition_idx
            ]
            partition_items.append(
                {
                    "partition_index": partition_idx,
                    "partition_number": partition_idx + 1,
                    "node_ids": [str(node) for node in partition_nodes],
                    "primary_node_ids": [str(node) for node in primary_nodes],
                    "node_count": len(partition_nodes),
                    "primary_node_count": len(primary_nodes),
                    "rank_start": rank_start,
                    "rank_end": rank_end,
                }
            )

        edges = sorted(
            self.cross_partition_edges,
            key=lambda edge: (
                edge.source_partition,
                edge.dest_partition,
                edge.edge_id,
            ),
        )
        return {
            "schema_version": "1.0",
            "partition_count": len(self.partitions),
            "partitions": partition_items,
            "node_to_partition": {
                str(node): partition_idx for node, partition_idx in sorted_nodes
            },
            "cross_partition_edges": [edge.to_export_dict() for edge in edges],
        }


@dataclass(frozen=True)
class _LayerSegment:
    layer_index: int
    nodes: List[Any]
    width: int


class LayoutManager:
    def __init__(self, graph: nx.DiGraph, options: LayoutOptions):
        self.graph = graph
        self.options = options
        self.node_positions: Dict[str, Tuple[int, int]] = {}
        self.max_width = 0
        self.max_height = 0
        self.partition_plan: Optional[PartitionPlan] = None
        self._node_subgraph_path: Dict[Any, Tuple[str, ...]] = {}
        raw_subgraph_meta = self.graph.graph.get("_phart_subgraphs")
        if isinstance(raw_subgraph_meta, dict):
            raw_node_paths = raw_subgraph_meta.get("node_to_path")
            if isinstance(raw_node_paths, dict):
                for node, raw_path in raw_node_paths.items():
                    path_tuple = tuple(str(part) for part in (raw_path or []))
                    if node in self.graph:
                        self._node_subgraph_path[node] = path_tuple
                        continue
                    # DOT node ids are strings; fall back to string matching.
                    node_text = str(node)
                    for candidate in self.graph.nodes():
                        if str(candidate) == node_text:
                            self._node_subgraph_path[candidate] = path_tuple
                            break
        self._node_insertion_order = {
            node: idx for idx, node in enumerate(self.graph.nodes())
        }
        self._node_display_cache: Dict[Any, str] = {
            node: self._get_node_display_text(node) for node in self.graph.nodes()
        }
        self._widest_node_text_width = (
            max(
                (
                    max(
                        (
                            self.options.get_text_display_width(line)
                            for line in nodes_mod.resolved_node_label_lines(
                                self.options,
                                self.graph.nodes[node] if node in self.graph else {},
                                node,
                            )
                        ),
                        default=0,
                    )
                    for node in self.graph.nodes()
                ),
                default=0,
            )
            if self.options.uniform
            else None
        )
        self._max_node_height = max(
            (
                self.options.get_node_dimensions(
                    self._node_display_cache[node],
                    widest_text_width=self._widest_node_text_width,
                )[1]
                for node in self.graph.nodes()
            ),
            default=1,
        )

    @staticmethod
    def _normalize_label_value(label: Any) -> str:
        """Normalize node labels for single-line display."""
        return nodes_mod.normalize_label_value(label)

    def _get_node_display_text(self, node: Any) -> str:
        """Resolve display text for a node key."""
        attrs = self.graph.nodes[node] if node in self.graph else {}
        return nodes_mod.resolve_display_node_text(self.options, attrs, node)

    def _label_lines_for_text(self, node_text: str) -> List[str]:
        if self.options.bboxes and self.options.bbox_multiline_labels:
            return node_text.split("\n")
        return [node_text]

    def _get_node_height(self, node: Optional[Any] = None) -> int:
        """Get rendered node height for current options."""
        if node is None:
            return self._max_node_height
        return self._get_node_dimensions(node)[1]

    def _get_layer_step(self) -> int:
        """Get vertical step between layer top rows."""
        # Preserve prior semantics for 1-line nodes while expanding for boxed nodes.
        return max(1, self.options.layer_spacing) + self._get_node_height() - 1

    def _get_node_width(self, node: Any) -> int:
        """Calculate display width of a node including decorators.

        Parameters
        ----------
        node : str
            Node identifier

        Returns
        -------
        int
            Total width of node when rendered
        """
        width, _ = self._get_node_dimensions(node)
        return width

    def _get_node_dimensions(self, node: Any) -> Tuple[int, int]:
        lines = nodes_mod.resolved_node_label_lines(
            self.options,
            self.graph.nodes[node] if node in self.graph else {},
            node,
        )
        text_width = max(
            (self.options.get_text_display_width(line) for line in lines),
            default=0,
        )
        if (
            self.options.bboxes
            and self.options.uniform
            and self._widest_node_text_width is not None
        ):
            text_width = max(text_width, self._widest_node_text_width)
        if not self.options.bboxes:
            return text_width, 1
        width = text_width + (2 * self.options.hpad) + 2
        multiline = bool(self.options.bboxes and self.options.bbox_multiline_labels)
        content_rows = len(lines) if multiline else 1
        height = (2 * self.options.vpad) + 2 + max(1, content_rows)
        return width, height

    @staticmethod
    def _natural_sort_tokens(value: Any) -> Tuple[Tuple[Any, ...], ...]:
        """Split text into comparable text/number tokens for natural sorting."""
        text = str(value)
        chunks = re.findall(r"\d+|\D+", text.casefold())
        if not chunks:
            return ((1, ""),)

        tokens: List[Tuple[Any, ...]] = []
        for chunk in chunks:
            if chunk.isdigit():
                tokens.append((0, int(chunk), chunk))
            else:
                tokens.append((1, chunk))
        return tuple(tokens)

    def _resolve_node_order_mode(self, default_mode: str) -> str:
        mode = self.options.node_order_mode
        if mode == "layout_default":
            return default_mode
        return mode

    def _node_order_value(self, node: Any) -> Any:
        """Return the active sort value for a node."""
        attr_name = self.options.node_order_attr
        if attr_name is not None and node in self.graph:
            return self.graph.nodes[node].get(attr_name)
        return node

    def _subgraph_bias_key(self, node: Any) -> Tuple[Tuple[Any, ...], ...]:
        path = self._node_subgraph_path.get(node, tuple())
        if not path:
            return tuple()
        return tuple(self._natural_sort_tokens(part) for part in path)

    def _node_sort_key(
        self, node: Any, *, default_mode: str = "alpha"
    ) -> Tuple[Any, ...]:
        """Return a deterministic sort key for a node under the configured policy."""
        mode = self._resolve_node_order_mode(default_mode)
        fallback_text = str(node)
        fallback_key = self._natural_sort_tokens(fallback_text)
        subgraph_key = self._subgraph_bias_key(node)

        if mode == "preserve":
            return (
                0,
                self._node_insertion_order.get(node, len(self._node_insertion_order)),
                subgraph_key,
                fallback_text,
            )

        value = self._node_order_value(node)
        if value is None:
            return (1, fallback_key, fallback_text)

        value_text = str(value)
        value_natural_key = self._natural_sort_tokens(value)

        if mode == "alpha":
            return (0, value_text.casefold(), subgraph_key, fallback_key, fallback_text)

        if mode == "natural":
            return (0, value_natural_key, subgraph_key, fallback_key, fallback_text)

        if mode == "numeric":
            try:
                numeric_value = float(value)
            except (TypeError, ValueError):
                return (1, fallback_key, fallback_text)
            return (0, numeric_value, subgraph_key, fallback_text)

        return (0, fallback_text.casefold(), subgraph_key, fallback_text)

    def _ordered_nodes(self, nodes: Any, *, default_mode: str = "alpha") -> List[Any]:
        """Return nodes ordered according to the configured node-order policy."""
        return sorted(
            list(nodes),
            key=lambda node: self._node_sort_key(node, default_mode=default_mode),
            reverse=self.options.node_order_reverse,
        )

    def _node_rect(
        self, node: Any, x: int, y: int, node_height: Optional[int] = None
    ) -> Tuple[int, int, int, int]:
        """Get node rectangle as (left, top, right, bottom)."""
        width = self._get_node_width(node)
        h = node_height if node_height is not None else self._get_node_height()
        return (x, y, x + width - 1, y + h - 1)

    @staticmethod
    def _rectangles_overlap(
        a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]
    ) -> bool:
        """Return True if two axis-aligned rectangles overlap."""
        return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])

    def _normalize_positions_to_origin(
        self, positions: Dict[Any, Tuple[int, int]]
    ) -> Dict[str, Tuple[int, int]]:
        """Shift positions so minimum x/y start at zero."""
        if not positions:
            return {}

        min_x = min(x for x, _ in positions.values())
        min_y = min(y for _, y in positions.values())
        if min_x >= 0 and min_y >= 0:
            return {node: (int(x), int(y)) for node, (x, y) in positions.items()}

        return {
            node: (int(x - min_x), int(y - min_y)) for node, (x, y) in positions.items()
        }

    def _binary_tree_node_sorter(
        self,
        graph: nx.DiGraph,
        layer: int,
        nodes: Set[str],
        positions: Dict[str, Tuple[int, int]],
    ) -> List[str]:
        """Sort nodes in a layer according to binary tree structure.

        Uses edge attributes to determine left/right placement:
        - 'side': 'left' or 'right'
        - 'position': 'left', 'right', 'l', 'r', '0', '1'
        - 'dir': same as position
        - 'child': same as position

        Parameters
        ----------
        graph : nx.DiGraph
            The graph being laid out
        layer : int
            Current layer number
        nodes : Set[str]
            Nodes in this layer to sort
        positions : Dict[str, Tuple[int, int]]
            Already-computed positions for previous layers

        Returns
        -------
        List[str]
            Sorted list of nodes (left to right)

        Examples
        --------
        >>> G = nx.DiGraph()
        >>> G.add_edge('A', 'B', side='left')
        >>> G.add_edge('A', 'C', side='right')
        # B will be positioned left of C under A
        """
        # Group nodes by their parent
        parent_children: Dict[str, Dict[str, Any]] = {}
        orphans = []

        for node in nodes:
            # Find parents (predecessors that are already positioned)
            parents = [p for p in graph.predecessors(node) if p in positions]

            if not parents:
                orphans.append(node)
                continue

            # For binary tree, should have exactly one parent
            # If multiple parents exist, use the first one
            parent = parents[0]

            if parent not in parent_children:
                parent_children[parent] = {"left": None, "right": None, "other": []}

            # Check edge attributes for side information
            edge_data = graph.get_edge_data(parent, node)
            side = None

            if edge_data:
                # Check common attribute names for left/right designation
                side = (
                    edge_data.get("side")
                    or edge_data.get("position")
                    or edge_data.get("dir")
                    or edge_data.get("child")
                )

            if side:
                side_str = str(side).lower()
                if side_str in ["left", "l", "0"]:
                    if parent_children[parent]["left"] is not None:
                        # Already have a left child, add to other
                        parent_children[parent]["other"].append(node)
                    else:
                        parent_children[parent]["left"] = node
                elif side_str in ["right", "r", "1"]:
                    if parent_children[parent]["right"] is not None:
                        # Already have a right child, add to other
                        parent_children[parent]["other"].append(node)
                    else:
                        parent_children[parent]["right"] = node
                else:
                    parent_children[parent]["other"].append(node)
            else:
                # No side specified - add to other list
                parent_children[parent]["other"].append(node)

        # Build result by processing parents left to right
        result = []

        # Sort parents by their x position (left to right)
        sorted_parents = sorted(parent_children.keys(), key=lambda p: positions[p][0])

        for parent in sorted_parents:
            group = parent_children[parent]

            # Add left child first
            if group["left"] is not None:
                result.append(group["left"])

            # Add unspecified children in middle (alphabetically sorted)
            result.extend(self._ordered_nodes(group["other"], default_mode="alpha"))

            # Add right child last
            if group["right"] is not None:
                result.append(group["right"])

        # Add orphan nodes at the end (alphabetically sorted)
        result.extend(self._ordered_nodes(orphans, default_mode="alpha"))

        return result

    def _calculate_node_importance(self, graph: nx.DiGraph, node: Any) -> float:
        """
        Calculate node importance based on multiple factors.

        Higher score = more important node that should be positioned prominently.
        Factors:
        - Degree centrality (both in and out)
        - Number of bidirectional relationships
        - Position in any cycles
        """
        # Get basic degree information
        in_degree = graph.in_degree(node)
        out_degree = graph.out_degree(node)

        # Count bidirectional relationships
        bidir_count = sum(
            1 for nbr in graph.neighbors(node) if graph.has_edge(nbr, node)
        )

        # Calculate score based on:
        # - Overall connectivity (degrees)
        # - Bidirectional relationships (weighted more heavily)
        # - Balance of in/out edges
        score = (
            in_degree
            + out_degree  # Basic connectivity
            + bidir_count * 2  # Bidirectional relationships (weighted)
            + -abs(in_degree - out_degree)
        )  # Penalize imbalanced in/out

        return float(score)

    def _should_use_vertical_layout(self, graph: nx.DiGraph) -> bool:
        """
        Determine if graph should use vertical layout based on edge density and patterns.

        A vertical layout (one node top, others below) is preferred when:
        - Graph is dense (many edges relative to possible edges)
        - Has significant bidirectional relationships
        """
        # TODO: determine if still want this. vertical layout was added specifically for triad
        # graphlets but... maybe it it is useful for other "auto" cases
        if len(graph) != 3:
            return False

        # Calculate edge density
        possible_edges = len(graph) * (len(graph) - 1)  # For directed graph
        actual_edges = len(graph.edges())
        density = actual_edges / possible_edges

        # Count bidirectional relationships
        bidir_count = (
            sum(1 for u, v in graph.edges() if graph.has_edge(v, u)) // 2
        )  # Divide by 2 as each bidir edge is counted twice

        # Use vertical layout if:
        # - Dense (>50% of possible edges) OR
        # - Has multiple bidirectional relationships
        return density > 0.5 or bidir_count > 1

    def _is_three_node_digraph(self) -> bool:
        """The graphs _layout_vertical handles (it predates general triad
        handling, and auto still uses it for them)."""
        return isinstance(self.graph, nx.DiGraph) and len(self.graph) == 3

    def _layout_vertical(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """
        Layout graph vertically with most important node on top.

        Prioritizes:
        - Edge visibility
        - Minimal crossings
        - Clear bidirectional relationships
        """
        positions = {}
        nodes = list(graph.nodes())

        # Score nodes by importance
        node_scores = {
            node: self._calculate_node_importance(graph, node) for node in nodes
        }

        # Choose top node (highest score)
        top_node = max(nodes, key=lambda n: node_scores[n])

        # Get remaining nodes
        bottom_nodes = [n for n in nodes if n != top_node]

        # Sort bottom nodes by their relationships with top node
        bottom_nodes.sort(
            key=lambda n: (
                graph.has_edge(top_node, n),  # Edges from top
                graph.has_edge(n, top_node),  # Edges to top
                node_scores[n],  # Overall importance
            ),
            reverse=True,
        )

        # Calculate node widths
        widths = {node: self._get_node_width(node) for node in nodes}

        # Calculate total width needed
        bottom_width = widths[bottom_nodes[0]] + widths[bottom_nodes[1]] + spacing

        # Position nodes with proper centering
        top_x = (bottom_width - widths[top_node]) // 2

        # Use layer spacing plus node height for vertical distance.
        layer_height = self._get_layer_step()

        positions[top_node] = (top_x, 0)

        # Position bottom nodes using consistent layer height
        current_x = 0
        positions[bottom_nodes[0]] = (current_x, layer_height)
        current_x += widths[bottom_nodes[0]] + spacing
        positions[bottom_nodes[1]] = (current_x, layer_height)

        return positions

    def calculate_layout(self) -> Tuple[Dict[str, Tuple[int, int]], int, int]:
        """Calculate node positions using layout appropriate for graph structure."""
        if not self.graph:
            return {}, 0, 0

        self.partition_plan = None
        effective_spacing = self.options.get_effective_node_spacing(has_edges=True)
        strategy = self.options.layout_strategy

        if strategy == "bfs":
            positions = self._layout_bfs(self.graph, effective_spacing)
        elif strategy == "bipartite":
            positions = self._layout_bipartite(self.graph, effective_spacing)
        elif strategy == "circular":
            positions = self._layout_circular(self.graph, effective_spacing)
        elif strategy == "planar":
            positions = self._layout_planar(self.graph, effective_spacing)
        elif strategy == "kamada_kawai":
            positions = self._layout_kamada_kawai(self.graph, effective_spacing)
        elif strategy == "spring":
            positions = self._layout_spring(self.graph, effective_spacing)
        elif strategy == "arf":
            positions = self._layout_arf(self.graph, effective_spacing)
        elif strategy == "spiral":
            positions = self._layout_spiral(self.graph, effective_spacing)
        elif strategy == "shell":
            positions = self._layout_shell(self.graph, effective_spacing)
        elif strategy == "random":
            positions = self._layout_random(self.graph, effective_spacing)
        elif strategy == "multipartite":
            positions = self._layout_multipartite(self.graph, effective_spacing)
        elif strategy == "hierarchical":
            positions = self._layout_hierarchical(self.graph, effective_spacing)
        elif strategy == "vertical":
            if self._is_three_node_digraph():
                positions = self._layout_vertical(self.graph, effective_spacing)
            else:
                # The vertical layout places exactly three nodes; on any
                # other graph it dropped nodes or crashed.
                reason = (
                    "is undirected"
                    if not isinstance(self.graph, nx.DiGraph)
                    else f"has {len(self.graph)} nodes"
                )
                warnings.warn(
                    "layout_strategy='vertical' only lays out 3-node directed "
                    f"graphs; this graph {reason}, so 'auto' is used instead.",
                    stacklevel=2,
                )
                positions = self._layout_hierarchical(self.graph, effective_spacing)
        elif strategy == "layered":
            positions = self._layout_layered_fallback(
                self.graph, effective_spacing, layer_height=self._get_layer_step()
            )

        else:
            # Auto mode preserves the legacy heuristics.
            if self._is_three_node_digraph():
                positions = self._layout_vertical(self.graph, effective_spacing)
            else:
                positions = self._layout_hierarchical(self.graph, effective_spacing)

        if self.options.constrained:
            supported = {"auto", "bfs", "hierarchical", "layered"}
            if strategy not in supported:
                supported_text = ", ".join(sorted(supported))
                raise ValueError(
                    "constrained mode is currently supported with layout strategies: "
                    f"{supported_text}"
                )
            layer_mode = "bfs" if strategy == "bfs" else "auto"
            positions = self._layout_constrained(
                self.graph,
                effective_spacing,
                layer_mode=layer_mode,
            )

        # Apply flow direction transformation
        positions = self._transform_positions(positions)

        # Calculate base dimensions from full node bounds.
        base_width = max(
            (x + self._get_node_width(node) - 1 for node, (x, _) in positions.items()),
            default=0,
        )
        base_height = max(
            (
                y + self._get_node_height(node) - 1
                for node, (_x, y) in positions.items()
            ),
            default=0,
        )

        return positions, base_width, base_height

    def _transform_positions(
        self, positions: Dict[str, Tuple[int, int]]
    ) -> Dict[str, Tuple[int, int]]:
        """Transform positions based on flow direction.

        Transforms coordinates from the default DOWN orientation to the
        requested flow direction.

        Args:
            positions: Node positions in DOWN orientation

        Returns:
            Transformed positions for the desired flow direction
        """
        from .styles import FlowDirection

        if not positions:
            return positions

        # DOWN is the default - no transformation needed
        if self.options.flow_direction == FlowDirection.DOWN:
            return positions

        # Find bounding box
        max_y = max(y for _, y in positions.values())

        transformed = {}

        if self.options.flow_direction == FlowDirection.UP:
            # Flip Y-axis: put root at bottom instead of top
            for node, (x, y) in positions.items():
                transformed[node] = (x, max_y - y)

        elif self.options.flow_direction in (FlowDirection.RIGHT, FlowDirection.LEFT):
            # Rotate 90 degrees: each DOWN-orientation row (y) becomes a
            # column, and the in-layer x offset becomes the row. Layers were
            # spaced vertically by node *height*, so the columns can't reuse
            # those y values: nodes are wider than they are tall. Give each
            # column the width of its widest node plus the same gap vertical
            # flow leaves between layers (layer_spacing - 1).
            # RIGHT puts the root on the left; LEFT puts it on the right.
            gap = max(1, self.options.layer_spacing - 1)
            layer_keys = sorted({y for _, y in positions.values()})
            if self.options.flow_direction == FlowDirection.LEFT:
                layer_keys.reverse()

            column_width: Dict[int, int] = {}
            for node, (_x, y) in positions.items():
                column_width[y] = max(
                    column_width.get(y, 0), self._get_node_width(node)
                )

            column_x: Dict[int, int] = {}
            next_x = 0
            for key in layer_keys:
                column_x[key] = next_x
                next_x += column_width[key] + gap

            for node, (x, y) in positions.items():
                col = column_x[y]
                if self.options.flow_direction == FlowDirection.LEFT:
                    # Right-align, so every node's edge side faces its parent.
                    col += column_width[y] - self._get_node_width(node)
                transformed[node] = (col, x)

        return transformed

    def _ordered_children_for_subtree(self, graph: nx.DiGraph, node: Any) -> List[Any]:
        """Get deterministic child order for subtree placement."""
        children = list(graph.successors(node))
        if not children:
            return []
        if self.options.binary_tree_layout:
            return self._binary_tree_node_sorter(
                graph,
                layer=0,
                nodes=set(children),
                positions={node: (0, 0)},
            )
        return self._ordered_nodes(children, default_mode="alpha")

    def _build_subtree_contours(
        self, positions: Dict[Any, Tuple[int, int]], layer_height: int
    ) -> Tuple[Dict[int, int], Dict[int, int]]:
        """Build per-depth left/right contours for a subtree layout."""
        left_contour: Dict[int, int] = {}
        right_contour: Dict[int, int] = {}

        for subtree_node, (x, y) in positions.items():
            depth = y // layer_height if layer_height > 0 else 0
            right_x = x + self._get_node_width(subtree_node) - 1
            left_contour[depth] = min(left_contour.get(depth, x), x)
            right_contour[depth] = max(right_contour.get(depth, right_x), right_x)

        return left_contour, right_contour

    @staticmethod
    def _required_subtree_shift(
        occupied_right_contour: Dict[int, int],
        next_left_contour: Dict[int, int],
        spacing: int,
    ) -> int:
        """Compute minimum x-shift needed to avoid overlap with prior siblings."""
        shift = 0
        for child_depth, child_left_x in next_left_contour.items():
            parent_depth = child_depth + 1
            occupied_right_x = occupied_right_contour.get(parent_depth)
            if occupied_right_x is None:
                continue
            needed = occupied_right_x + spacing + 1 - child_left_x
            shift = max(shift, needed)
        return max(0, shift)

    def _layout_subtree(
        self,
        graph: nx.DiGraph,
        node: Any,
        spacing: int,
        layer_height: int,
    ) -> Tuple[Dict[Any, Tuple[int, int]], Dict[int, int], Dict[int, int], int]:
        """Recursively assign compact positions and depth contours for a subtree."""
        children_sorted = self._ordered_children_for_subtree(graph, node)
        my_width = self._get_node_width(node)

        if not children_sorted:
            positions = {node: (0, 0)}
            left_contour = {0: 0}
            right_contour = {0: my_width - 1}
            root_center = my_width // 2
            return positions, left_contour, right_contour, root_center

        child_layouts: List[
            Tuple[Any, Dict[Any, Tuple[int, int]], Dict[int, int], Dict[int, int], int]
        ] = []
        for child in children_sorted:
            child_layouts.append(
                (child, *self._layout_subtree(graph, child, spacing, layer_height))
            )

        occupied_right_contour: Dict[int, int] = {}
        placed_children: List[
            Tuple[
                Any,
                Dict[Any, Tuple[int, int]],
                Dict[int, int],
                Dict[int, int],
                int,
                int,
            ]
        ] = []
        child_root_centers: List[int] = []

        for idx, (
            child,
            child_positions,
            child_left_contour,
            child_right_contour,
            child_root_center,
        ) in enumerate(child_layouts):
            if idx == 0:
                child_offset = 0
            else:
                child_offset = self._required_subtree_shift(
                    occupied_right_contour, child_left_contour, spacing
                )

            for child_depth, child_right_x in child_right_contour.items():
                parent_depth = child_depth + 1
                shifted_right_x = child_right_x + child_offset
                occupied_right_contour[parent_depth] = max(
                    occupied_right_contour.get(parent_depth, shifted_right_x),
                    shifted_right_x,
                )

            child_root_centers.append(child_root_center + child_offset)
            placed_children.append(
                (
                    child,
                    child_positions,
                    child_left_contour,
                    child_right_contour,
                    child_root_center,
                    child_offset,
                )
            )

        root_center = (child_root_centers[0] + child_root_centers[-1]) // 2
        root_x = root_center - (my_width // 2)

        positions = {node: (root_x, 0)}
        for (
            _child,
            child_positions,
            _child_left_contour,
            _child_right_contour,
            _child_root_center,
            child_offset,
        ) in placed_children:
            for child_node, (child_x, child_y) in child_positions.items():
                positions[child_node] = (
                    child_x + child_offset,
                    child_y + layer_height,
                )

        left_contour, right_contour = self._build_subtree_contours(
            positions, layer_height
        )
        return positions, left_contour, right_contour, root_center

    def _layout_hierarchical(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Position nodes in a hierarchical layout preserving layers.

        This is the standard layout for non-triad cases, organizing nodes into
        clear hierarchical layers based on graph structure.

        When binary_tree_layout=True and the graph is a directed tree, uses a
        subtree-aware (Reingold-Tilford-style) layout so that each node's
        children are placed within that node's exclusive horizontal territory.
        This prevents edge routing for one subtree from visually passing through
        a sibling subtree.
        """
        if graph.is_directed():
            roots = [n for n, d in graph.in_degree() if d == 0]
            if not roots:
                root = max(graph.nodes(), key=lambda n: graph.out_degree(n))
                roots = [root]
        else:
            root = max(graph.nodes(), key=lambda n: graph.degree(n))
            roots = [root]

        layer_height = self._get_layer_step()

        # Subtree-aware layout is great for trees, but expands badly on DAGs
        # with shared descendants (multi-parent nodes). Use it only for
        # directed acyclic graphs where each node has at most one parent and
        # the graph is a single connected component.
        is_acyclic = graph.is_directed() and nx.is_directed_acyclic_graph(graph)
        component_count = (
            nx.number_weakly_connected_components(graph)
            if graph.is_directed()
            else nx.number_connected_components(graph)
        )
        is_parent_unique = (
            is_acyclic
            and all(deg <= 1 for _, deg in graph.in_degree())
            and component_count == 1
        )
        if not is_parent_unique:
            return self._layout_layered_fallback(
                graph, spacing, layer_height, layer_mode="auto"
            )

        # Compact subtree layout:
        # Place sibling subtrees with the minimum shift required to avoid
        # overlap at shared depths, then center each parent over its children.
        positions: Dict[str, Tuple[int, int]] = {}
        next_left_x = 0
        for root in roots:
            (
                subtree_positions,
                left_contour,
                right_contour,
                _root_center,
            ) = self._layout_subtree(graph, root, spacing, layer_height)
            if not subtree_positions:
                continue

            subtree_left = min(left_contour.values(), default=0)
            subtree_right = max(right_contour.values(), default=0)
            shift_x = next_left_x - subtree_left

            for subtree_node, (x, y) in subtree_positions.items():
                positions[subtree_node] = (x + shift_x, y)

            next_left_x = subtree_right + shift_x + spacing + 1

        return self._normalize_positions_to_origin(positions)

    def _layout_bfs(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Layer nodes by BFS depth regardless of DAG status."""
        layer_height = self._get_layer_step()
        return self._layout_layered_fallback(
            graph, spacing, layer_height, layer_mode="bfs"
        )

    @staticmethod
    def _classify_side_value(value: Any) -> Optional[int]:
        """Map edge side hints to bipartite partition index (0=left, 1=right)."""
        if value is None:
            return None
        side_str = str(value).strip().lower()
        if side_str in {"left", "l", "0"}:
            return 0
        if side_str in {"right", "r", "1"}:
            return 1
        return None

    def _layout_bipartite(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Two-column layout using side hints first, then bipartite inference."""
        if not graph.nodes():
            return {}

        side_scores: Dict[Any, int] = {node: 0 for node in graph.nodes()}
        for u, v, data in graph.edges(data=True):
            side_hint = (
                data.get("side")
                or data.get("position")
                or data.get("dir")
                or data.get("child")
            )
            cls = self._classify_side_value(side_hint)
            if cls is None:
                continue
            if cls == 0:
                side_scores[v] -= 2
                side_scores[u] += 1
            else:
                side_scores[v] += 2
                side_scores[u] -= 1

        left_nodes: Set[Any] = {n for n, s in side_scores.items() if s < 0}
        right_nodes: Set[Any] = {n for n, s in side_scores.items() if s > 0}
        unresolved = set(graph.nodes()) - left_nodes - right_nodes

        if unresolved:
            try:
                colors = nx.algorithms.bipartite.color(nx.Graph(graph))
            except nx.NetworkXError:
                colors = {}
            for node in list(unresolved):
                if node not in colors:
                    continue
                if colors[node] == 0:
                    left_nodes.add(node)
                else:
                    right_nodes.add(node)
                unresolved.discard(node)

        if unresolved:
            bfs_layers = self._build_layers_bfs(nx.DiGraph(graph))
            depth_map: Dict[Any, int] = {}
            for depth, layer in enumerate(bfs_layers):
                for node in layer:
                    depth_map[node] = depth
            for node in list(unresolved):
                depth = depth_map.get(node, 0)
                if depth % 2 == 0:
                    left_nodes.add(node)
                else:
                    right_nodes.add(node)
                unresolved.discard(node)

        if not left_nodes or not right_nodes:
            all_nodes = self._ordered_nodes(graph.nodes(), default_mode="alpha")
            midpoint = max(1, len(all_nodes) // 2)
            left_nodes = set(all_nodes[:midpoint])
            right_nodes = set(all_nodes[midpoint:])

        left_ordered = self._ordered_nodes(left_nodes, default_mode="alpha")
        right_ordered = self._ordered_nodes(right_nodes, default_mode="alpha")

        left_col_width = max((self._get_node_width(n) for n in left_ordered), default=1)
        right_col_width = max(
            (self._get_node_width(n) for n in right_ordered), default=1
        )
        column_gap = max(spacing, self.options.get_effective_node_spacing(True))
        x_left = 0
        x_right = left_col_width + column_gap
        layer_height = self._get_layer_step()

        max_rows = max(len(left_ordered), len(right_ordered), 1)
        left_start_y = ((max_rows - len(left_ordered)) * layer_height) // 2
        right_start_y = ((max_rows - len(right_ordered)) * layer_height) // 2

        positions: Dict[Any, Tuple[int, int]] = {}
        for idx, node in enumerate(left_ordered):
            x = x_left + (left_col_width - self._get_node_width(node)) // 2
            positions[node] = (x, left_start_y + (idx * layer_height))

        for idx, node in enumerate(right_ordered):
            x = x_right + (right_col_width - self._get_node_width(node)) // 2
            positions[node] = (x, right_start_y + (idx * layer_height))

        return self._normalize_positions_to_origin(positions)

    def _layout_circular(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Place nodes around a circle and nudge to avoid node overlaps."""
        nodes = self._ordered_nodes(graph.nodes(), default_mode="natural")
        if not nodes:
            return {}

        node_height = self._get_node_height()
        layer_height = self._get_layer_step()
        max_node_width = max((self._get_node_width(n) for n in nodes), default=1)

        node_count = len(nodes)
        circumference_hint = node_count * (max_node_width + spacing + 1)
        radius_x = max(
            int(math.ceil(circumference_hint / (2 * math.pi))), max_node_width
        )
        radius_y = max(layer_height, int(radius_x * 0.7))
        center_x = radius_x + max_node_width
        center_y = radius_y + node_height

        positions: Dict[Any, Tuple[int, int]] = {}
        placed_rects: List[Tuple[int, int, int, int]] = []

        for idx, node in enumerate(nodes):
            theta = (-math.pi / 2) + ((2 * math.pi * idx) / max(node_count, 1))
            node_width = self._get_node_width(node)
            proposed_x = int(round(center_x + (radius_x * math.cos(theta)))) - (
                node_width // 2
            )
            proposed_y = int(round(center_y + (radius_y * math.sin(theta))))

            candidate_x = proposed_x
            candidate_y = proposed_y
            candidate_rect = self._node_rect(
                node, candidate_x, candidate_y, node_height
            )
            while any(
                self._rectangles_overlap(candidate_rect, existing)
                for existing in placed_rects
            ):
                candidate_y += layer_height
                candidate_rect = self._node_rect(
                    node, candidate_x, candidate_y, node_height
                )

            positions[node] = (candidate_x, candidate_y)
            placed_rects.append(candidate_rect)

        return self._normalize_positions_to_origin(positions)

    def _to_ordered_undirected_graph(self, graph: nx.DiGraph) -> nx.Graph:
        """Create a deterministic undirected graph preserving stable node order."""
        ordered_graph: nx.Graph = nx.Graph()
        ordered_graph.add_nodes_from(
            self._ordered_nodes(graph.nodes(), default_mode="alpha")
        )
        ordered_graph.add_edges_from(
            sorted(
                graph.edges(),
                key=lambda edge: (
                    self._node_sort_key(edge[0], default_mode="alpha"),
                    self._node_sort_key(edge[1], default_mode="alpha"),
                ),
            )
        )
        return ordered_graph

    @staticmethod
    def _as_float_xy(coord: Any) -> Tuple[float, float]:
        """Convert a coordinate-like value to a float pair."""
        try:
            return float(coord[0]), float(coord[1])  # type: ignore[index]
        except Exception:
            return 0.0, 0.0

    def _compact_positions_axis(
        self,
        positions: Dict[Any, Tuple[int, int]],
        *,
        axis: str,
        min_gap: int,
        node_height: int,
    ) -> Dict[Any, Tuple[int, int]]:
        """Compact whitespace between disjoint node bands on one axis."""
        if not positions:
            return {}

        intervals: List[Tuple[int, int, Any]] = []
        for node, (x, y) in positions.items():
            if axis == "x":
                start = x
                end = x + self._get_node_width(node) - 1
            else:
                start = y
                end = y + node_height - 1
            intervals.append((start, end, node))

        intervals.sort(key=lambda item: (item[0], item[1], str(item[2])))
        if not intervals:
            return dict(positions)

        bands: List[Tuple[int, int, List[Any]]] = []
        band_start, band_end, first_node = intervals[0]
        band_nodes: List[Any] = [first_node]

        for start, end, node in intervals[1:]:
            if start <= band_end:
                band_end = max(band_end, end)
                band_nodes.append(node)
            else:
                bands.append((band_start, band_end, band_nodes))
                band_start, band_end = start, end
                band_nodes = [node]
        bands.append((band_start, band_end, band_nodes))

        compacted = dict(positions)
        next_start = 0
        axis_gap = max(1, min_gap)
        for start, end, nodes in bands:
            shift = start - next_start
            for node in nodes:
                x, y = compacted[node]
                if axis == "x":
                    compacted[node] = (x - shift, y)
                else:
                    compacted[node] = (x, y - shift)
            new_end = end - shift
            next_start = new_end + axis_gap + 1

        return compacted

    def _layout_from_coordinate_map(
        self, coord_map: Dict[Any, Any], spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Convert continuous coordinates to non-overlapping integer grid positions."""
        if not coord_map:
            return {}

        widths = {node: self._get_node_width(node) for node in coord_map}
        max_node_width = max(widths.values(), default=1)
        node_height = self._get_node_height()
        layer_step = self._get_layer_step()
        node_count = len(coord_map)

        xy_map = {node: self._as_float_xy(coord) for node, coord in coord_map.items()}
        x_values = [xy[0] for xy in xy_map.values()]
        y_values = [xy[1] for xy in xy_map.values()]
        min_x = min(x_values, default=0.0)
        max_x = max(x_values, default=0.0)
        min_y = min(y_values, default=0.0)
        max_y = max(y_values, default=0.0)
        span_x = max(max_x - min_x, 1e-9)
        span_y = max(max_y - min_y, 1e-9)

        grid_factor = max(2, int(math.ceil(math.sqrt(node_count))) * 2)
        base_x_span = max(1, (max_node_width + spacing) * grid_factor)
        base_y_span = max(1, layer_step * grid_factor)
        step_x = max(1, max_node_width + spacing)
        step_y = max(1, layer_step)
        row_limit = max(4, node_count * 2)

        positions: Dict[Any, Tuple[int, int]] = {}
        placed_rects: List[Tuple[int, int, int, int]] = []
        nodes_ordered = sorted(
            coord_map.keys(),
            key=lambda n: (
                xy_map[n][1],
                xy_map[n][0],
                self._node_sort_key(n, default_mode="alpha"),
            ),
        )

        for node in nodes_ordered:
            raw_x, raw_y = xy_map[node]
            nx_norm = (raw_x - min_x) / span_x
            ny_norm = (raw_y - min_y) / span_y

            proposed_x = int(round(nx_norm * base_x_span))
            proposed_y = int(round(ny_norm * base_y_span))

            candidate_x = proposed_x
            candidate_y = proposed_y
            candidate_rect = self._node_rect(
                node, candidate_x, candidate_y, node_height
            )
            attempts = 0
            while any(
                self._rectangles_overlap(candidate_rect, existing)
                for existing in placed_rects
            ):
                attempts += 1
                candidate_x += step_x
                if attempts % row_limit == 0:
                    candidate_x = proposed_x
                    candidate_y += step_y
                candidate_rect = self._node_rect(
                    node, candidate_x, candidate_y, node_height
                )

            positions[node] = (candidate_x, candidate_y)
            placed_rects.append(candidate_rect)

        positions = self._compact_positions_axis(
            positions,
            axis="x",
            min_gap=spacing,
            node_height=node_height,
        )
        positions = self._compact_positions_axis(
            positions,
            axis="y",
            min_gap=max(1, self.options.layer_spacing),
            node_height=node_height,
        )

        return self._normalize_positions_to_origin(positions)

    def _layout_planar(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Planar layout with hierarchical fallback for non-planar graphs."""
        planar_graph: nx.Graph[Any] = nx.Graph(graph)
        try:
            coord_map = nx.planar_layout(planar_graph)
            return self._layout_from_coordinate_map(coord_map, spacing)
        except (nx.NetworkXException, ValueError):
            return self._layout_hierarchical(graph, spacing)

    def _layout_spring(
        self, graph: nx.DiGraph, spacing: int, seed: int = 42
    ) -> Dict[str, Tuple[int, int]]:
        """Fruchterman-Reingold spring layout."""
        coord_map: Dict[Any, Any] = nx.spring_layout(
            nx.Graph(graph), seed=seed, weight=self.options.layout_weight_attr
        )
        return self._layout_from_coordinate_map(coord_map, spacing)

    def _layout_arf(
        self, graph: nx.DiGraph, spacing: int, seed: int = 42
    ) -> Dict[str, Tuple[int, int]]:
        """Attractive-repulsive force-directed layout."""
        arf_layout = getattr(nx, "arf_layout", None)
        if arf_layout is None:
            return self._layout_spring(graph, spacing, seed=seed)

        ordered_graph = self._to_ordered_undirected_graph(graph)
        try:
            coord_map = arf_layout(ordered_graph, seed=seed)
        except TypeError:
            coord_map = arf_layout(ordered_graph)
        return self._layout_from_coordinate_map(coord_map, spacing)

    def _layout_spiral(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Spiral layout for progressive radial sequencing."""
        ordered_graph = self._to_ordered_undirected_graph(graph)
        coord_map = nx.spiral_layout(ordered_graph)
        return self._layout_from_coordinate_map(coord_map, spacing)

    def _layout_shell(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Concentric shell layout using BFS-derived rings."""
        ordered_graph = self._to_ordered_undirected_graph(graph)
        layers = self._build_layers_bfs(nx.DiGraph(graph))
        shells = [
            self._ordered_nodes(layer, default_mode="alpha")
            for layer in layers
            if layer
        ]
        if not shells:
            shells = [self._ordered_nodes(ordered_graph.nodes(), default_mode="alpha")]
        coord_map = nx.shell_layout(ordered_graph, nlist=shells)
        return self._layout_from_coordinate_map(coord_map, spacing)

    def _layout_kamada_kawai(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Kamada-Kawai force-directed layout."""
        try:
            coord_map: Dict[Any, Any] = nx.kamada_kawai_layout(
                nx.Graph(graph), weight=self.options.layout_weight_attr
            )
        except (ModuleNotFoundError, ImportError):
            # NetworkX's Kamada-Kawai solver depends on SciPy; fallback keeps
            # the strategy usable in minimal environments.
            coord_map = nx.spring_layout(
                nx.Graph(graph), seed=42, weight=self.options.layout_weight_attr
            )
        return self._layout_from_coordinate_map(coord_map, spacing)

    def _layout_random(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Random node positioning layout."""
        coord_map = nx.random_layout(graph)
        return self._layout_from_coordinate_map(coord_map, spacing)

    def _infer_multipartite_subset_map(self, graph: nx.DiGraph) -> Dict[Any, Any]:
        """Infer multipartite subset assignment from node attrs, then BFS depth."""
        subset_map: Dict[Any, Any] = {}
        attr_keys = ("subset", "part", "partition", "layer", "level", "rank", "group")
        for node, attrs in graph.nodes(data=True):
            for key in attr_keys:
                if key in attrs and attrs[key] is not None:
                    subset_map[node] = attrs[key]
                    break

        if len(subset_map) == len(graph.nodes()):
            return subset_map

        # No (or incomplete) partition attribute. For a DAG use longest-path
        # layering, so every node sits below all of its predecessors: BFS
        # depth put c beside b in a->b->c plus s->c, drawing b->c sideways
        # (issue #36). Cyclic and undirected graphs keep BFS depth.
        depth_map: Dict[Any, int] = {}
        if graph.is_directed() and nx.is_directed_acyclic_graph(graph):
            for depth, generation in enumerate(nx.topological_generations(graph)):
                for node in generation:
                    depth_map[node] = depth
        else:
            layers = self._build_layers_bfs(nx.DiGraph(graph))
            for depth, layer in enumerate(layers):
                for node in layer:
                    depth_map[node] = depth

        for node in graph.nodes():
            subset_map.setdefault(node, depth_map.get(node, 0))

        return subset_map

    def _layout_multipartite(
        self, graph: nx.DiGraph, spacing: int
    ) -> Dict[str, Tuple[int, int]]:
        """Multipartite layout driven by subset-like node attributes or BFS depth."""
        multipartite_graph: nx.Graph[Any] = nx.Graph(graph).copy()
        subset_map = self._infer_multipartite_subset_map(graph)
        # Layers as lists in graph order. Given an attribute name instead,
        # networkx collects each layer into a set, whose order changes from
        # one run to the next, and so did the drawing.
        layers: Dict[Any, List[Any]] = {}
        for node in multipartite_graph.nodes():
            layers.setdefault(subset_map[node], []).append(node)
        coord_map = nx.multipartite_layout(
            multipartite_graph, subset_key=layers, align="horizontal"
        )
        return self._layout_from_coordinate_map(coord_map, spacing)

    def _layout_layered_fallback(
        self,
        graph: nx.DiGraph,
        spacing: int,
        layer_height: int = 3,
        layer_mode: str = "auto",
    ) -> Dict[str, Tuple[int, int]]:
        """Fallback layered layout for general DAGs and non-tree graphs.

        Nodes are assigned to topological layers (for DAGs) or BFS-like depth
        layers (for cyclic/non-DAG directed graphs), then centered per layer.
        """

        # networkx returns each component as a set, and graph.subgraph()
        # iterates that set, so node order would follow string hashing and
        # change from run to run. Keep the graph's own order instead.
        components = [
            _ordered_subgraph(graph, nodes)
            for nodes in (
                nx.weakly_connected_components(graph)
                if graph.is_directed()
                else nx.connected_components(graph)
            )
        ]
        components.sort(
            key=lambda comp: (
                self._node_sort_key(
                    self._ordered_nodes(comp.nodes(), default_mode="alpha")[0],
                    default_mode="alpha",
                )
                if comp.nodes()
                else (2, "")
            ),
            reverse=False,
        )

        positions: Dict[str, Tuple[int, int]] = {}
        y_offset = 0
        component_gap = layer_height

        for component in components:
            if layer_mode == "bfs":
                layers = self._build_layers_bfs(nx.DiGraph(component))
            else:
                layers = self._build_layers_auto(nx.DiGraph(component))
            widths = {node: self._get_node_width(node) for node in component.nodes()}
            ordered_layers = [
                self._ordered_nodes(layer, default_mode="alpha")
                for layer in layers
                if layer
            ]
            if not ordered_layers:
                continue

            layer_widths: List[int] = []
            for layer in ordered_layers:
                total = sum(widths[node] for node in layer)
                total += spacing * max(0, len(layer) - 1)
                layer_widths.append(total)
            max_layer_width = max(layer_widths, default=0)

            for layer_idx, layer in enumerate(ordered_layers):
                current_x = (max_layer_width - layer_widths[layer_idx]) // 2
                y = y_offset + (layer_idx * layer_height)
                for node in layer:
                    positions[node] = (current_x, y)
                    current_x += widths[node] + spacing

            y_offset += (len(ordered_layers) * layer_height) + component_gap

        return positions

    def _layer_row_width(self, layer: List[Any], spacing: int) -> int:
        if not layer:
            return 0
        total = sum(self._get_node_width(node) for node in layer)
        return total + (spacing * max(0, len(layer) - 1))

    def _partition_affinity_strength(self) -> int:
        raw_value = getattr(self.options, "partition_affinity_strength", 1)
        try:
            return max(0, int(raw_value))
        except (TypeError, ValueError):
            return 1

    def _affinity_penalty_between_nodes(
        self, left: Any, right: Any, *, same_layer: bool
    ) -> int:
        strength = self._partition_affinity_strength()
        if strength <= 0:
            return 0

        couple_penalty = 8
        parent_child_penalty = 3
        shared_parent_penalty = 2
        shared_child_penalty = 1

        penalty = 0
        left_to_right = self.graph.has_edge(left, right)
        right_to_left = self.graph.has_edge(right, left)
        if left_to_right and right_to_left:
            penalty += couple_penalty
        elif left_to_right or right_to_left:
            penalty += parent_child_penalty

        if same_layer and self.graph.is_directed():
            left_parents = set(self.graph.predecessors(left))
            right_parents = set(self.graph.predecessors(right))
            left_children = set(self.graph.successors(left))
            right_children = set(self.graph.successors(right))
            penalty += shared_parent_penalty * len(left_parents & right_parents)
            penalty += shared_child_penalty * len(left_children & right_children)

        return penalty * strength

    def _affinity_penalty_for_boundary(
        self,
        left_nodes: List[Any],
        right_nodes: List[Any],
        *,
        same_layer: bool,
    ) -> int:
        if not left_nodes or not right_nodes:
            return 0
        penalty = 0
        for left in left_nodes:
            for right in right_nodes:
                penalty += self._affinity_penalty_between_nodes(
                    left, right, same_layer=same_layer
                )
        return penalty

    def _segment_cut_penalties(self, segments: List[_LayerSegment]) -> List[int]:
        penalties: List[int] = []
        for idx in range(len(segments) - 1):
            left = segments[idx]
            right = segments[idx + 1]
            penalties.append(
                self._affinity_penalty_for_boundary(
                    left.nodes,
                    right.nodes,
                    same_layer=(left.layer_index == right.layer_index),
                )
            )
        return penalties

    def _split_layer_into_segments(
        self, layer: List[Any], spacing: int, max_width: Optional[int]
    ) -> List[List[Any]]:
        if not layer:
            return []

        if max_width is None or max_width <= 0:
            return [list(layer)]

        node_widths = [self._get_node_width(node) for node in layer]
        prefix_widths = [0]
        for width in node_widths:
            prefix_widths.append(prefix_widths[-1] + width)

        def segment_width(start: int, end: int) -> int:
            nodes_width = prefix_widths[end] - prefix_widths[start]
            node_count = end - start
            return nodes_width + (spacing * max(0, node_count - 1))

        boundary_penalties = [
            self._affinity_penalty_between_nodes(
                layer[idx], layer[idx + 1], same_layer=True
            )
            for idx in range(len(layer) - 1)
        ]

        # Dynamic programming: minimize segment count first, then affinity split cost.
        best: List[Optional[Tuple[int, int, int]]] = [None] * (len(layer) + 1)
        best[0] = (0, 0, -1)
        for end in range(1, len(layer) + 1):
            best_candidate: Optional[Tuple[int, int, int]] = None
            for start in range(end - 1, -1, -1):
                width = segment_width(start, end)
                if width > max_width and (end - start) > 1:
                    break
                prev = best[start]
                if prev is None:
                    continue
                segment_count = prev[0] + 1
                penalty = prev[1]
                if start > 0:
                    penalty += boundary_penalties[start - 1]
                candidate = (segment_count, penalty, start)
                if best_candidate is None:
                    best_candidate = candidate
                    continue
                candidate_key = (
                    candidate[0],
                    candidate[1],
                    -candidate[2],
                )
                best_key = (
                    best_candidate[0],
                    best_candidate[1],
                    -best_candidate[2],
                )
                if candidate_key < best_key:
                    best_candidate = candidate
            if best_candidate is not None:
                best[end] = best_candidate

        if best[-1] is None:
            # Fallback: keep prior behavior if DP cannot find a valid split.
            segments: List[List[Any]] = []
            current_segment: List[Any] = []
            current_width = 0
            for node in layer:
                node_width = self._get_node_width(node)
                candidate_width = node_width
                if current_segment:
                    candidate_width = current_width + spacing + node_width
                if current_segment and candidate_width > max_width:
                    segments.append(current_segment)
                    current_segment = [node]
                    current_width = node_width
                else:
                    current_segment.append(node)
                    current_width = candidate_width
            if current_segment:
                segments.append(current_segment)
            return segments

        rebuilt_segments: List[List[Any]] = []
        cursor = len(layer)
        while cursor > 0:
            state = best[cursor]
            if state is None:
                break
            start = state[2]
            rebuilt_segments.append(layer[start:cursor])
            cursor = start
        rebuilt_segments.reverse()
        return rebuilt_segments

    def _select_partition_cut_boundary(
        self, start: int, overflow_idx: int, cut_penalties: List[int]
    ) -> int:
        strength = self._partition_affinity_strength()
        fallback_cut = overflow_idx - 1
        if strength <= 0:
            return fallback_cut

        best_cut = fallback_cut
        best_score: Optional[Tuple[int, int]] = None
        for cut_idx in range(start, overflow_idx):
            penalty = cut_penalties[cut_idx] if 0 <= cut_idx < len(cut_penalties) else 0
            # Prefer lower affinity cut cost; if tied, prefer latest cut (legacy-ish).
            score = (penalty, (overflow_idx - 1) - cut_idx)
            if best_score is None or score < best_score:
                best_score = score
                best_cut = cut_idx
        return best_cut

    def _partition_segment_ranges(
        self,
        *,
        segment_layer_indices: List[int],
        segment_widths: List[int],
        layer_height: int,
        node_height: int,
        max_width: Optional[int],
        max_height: Optional[int],
        cut_penalties: Optional[List[int]] = None,
    ) -> List[Tuple[int, int]]:
        if not segment_widths:
            return []

        effective_cut_penalties = cut_penalties or []
        ranges: List[Tuple[int, int]] = []
        start = 0
        total_segments = len(segment_widths)

        while start < total_segments:
            running_width = segment_widths[start]
            running_segments = 1
            idx = start + 1
            did_split = False

            while idx < total_segments:
                split_same_layer = (
                    segment_layer_indices[idx] == segment_layer_indices[idx - 1]
                )
                if split_same_layer:
                    ranges.append((start, idx))
                    start = idx
                    did_split = True
                    break

                candidate_width = max(running_width, segment_widths[idx])
                candidate_segments = running_segments + 1
                candidate_height = (
                    (candidate_segments - 1) * layer_height
                ) + node_height

                exceeds_width = (
                    max_width is not None
                    and idx > start
                    and candidate_width > max_width
                )
                exceeds_height = (
                    max_height is not None
                    and idx > start
                    and candidate_height > max_height
                )
                if exceeds_width or exceeds_height:
                    cut_idx = self._select_partition_cut_boundary(
                        start, idx, effective_cut_penalties
                    )
                    ranges.append((start, cut_idx + 1))
                    start = cut_idx + 1
                    did_split = True
                    break

                running_width = candidate_width
                running_segments = candidate_segments
                idx += 1

            if not did_split:
                ranges.append((start, total_segments))
                break

        return ranges

    def _layout_constrained(
        self,
        graph: nx.DiGraph,
        spacing: int,
        *,
        layer_mode: str = "auto",
    ) -> Dict[str, Tuple[int, int]]:
        from .styles import FlowDirection

        target_width = self.options.target_canvas_width
        if target_width is None:
            raise ValueError("constrained layout requires target_canvas_width")

        flow_direction = self.options.flow_direction
        if flow_direction not in {
            FlowDirection.DOWN,
            FlowDirection.UP,
            FlowDirection.LEFT,
            FlowDirection.RIGHT,
        }:
            raise ValueError(
                "constrained mode currently supports flow-direction down, up, left, and right"
            )

        panel_max_width: Optional[int]
        panel_max_height: Optional[int]
        if flow_direction in {FlowDirection.DOWN, FlowDirection.UP}:
            panel_max_width = target_width
            panel_max_height = self.options.target_canvas_height
        else:
            panel_max_width = self.options.target_canvas_height
            panel_max_height = target_width

        layer_height = self._get_layer_step()
        node_height = self._get_node_height()
        if layer_mode == "bfs":
            raw_layers = self._build_layers_bfs(nx.DiGraph(graph))
        else:
            raw_layers = self._build_layers_auto(nx.DiGraph(graph))
        ordered_layers = [
            self._ordered_nodes(layer, default_mode="alpha")
            for layer in raw_layers
            if layer
        ]
        if not ordered_layers:
            self.partition_plan = PartitionPlan(
                partitions=[],
                partition_layer_ranges=[],
                node_to_partition={},
                cross_partition_edges=[],
            )
            return {}

        layer_segments: List[_LayerSegment] = []
        for layer_index, layer in enumerate(ordered_layers):
            for segment_nodes in self._split_layer_into_segments(
                layer, spacing, panel_max_width
            ):
                layer_segments.append(
                    _LayerSegment(
                        layer_index=layer_index,
                        nodes=segment_nodes,
                        width=self._layer_row_width(segment_nodes, spacing),
                    )
                )
        if not layer_segments:
            self.partition_plan = PartitionPlan(
                partitions=[],
                partition_layer_ranges=[],
                node_to_partition={},
                cross_partition_edges=[],
            )
            return {}

        cut_penalties = self._segment_cut_penalties(layer_segments)
        base_ranges = self._partition_segment_ranges(
            segment_layer_indices=[segment.layer_index for segment in layer_segments],
            segment_widths=[segment.width for segment in layer_segments],
            layer_height=layer_height,
            node_height=node_height,
            max_width=panel_max_width,
            max_height=panel_max_height,
            cut_penalties=cut_penalties,
        )

        ordered_indices = list(range(len(base_ranges)))
        if self.options.partition_order == "size":
            ordered_indices.sort(
                key=lambda idx: (
                    -sum(
                        len(segment.nodes)
                        for segment in layer_segments[
                            base_ranges[idx][0] : base_ranges[idx][1]
                        ]
                    ),
                    idx,
                )
            )

        rendered_ranges = [base_ranges[idx] for idx in ordered_indices]
        width_by_range = [
            max(
                (segment.width for segment in layer_segments[start:end]),
                default=0,
            )
            for start, end in rendered_ranges
        ]

        positions: Dict[Any, Tuple[int, int]] = {}
        node_to_partition: Dict[Any, int] = {}
        partition_layer_ranges: List[Tuple[int, int]] = []
        partition_gap = layer_height
        y_offset = 0

        for partition_idx, (start, end) in enumerate(rendered_ranges):
            partition_segments = layer_segments[start:end]
            partition_width = width_by_range[partition_idx]
            primary_layer_index_set = {
                segment.layer_index for segment in partition_segments
            }
            if primary_layer_index_set:
                partition_layer_ranges.append(
                    (min(primary_layer_index_set), max(primary_layer_index_set) + 1)
                )
            else:
                partition_layer_ranges.append((0, 0))

            for local_layer_idx, segment in enumerate(partition_segments):
                layer = segment.nodes
                layer_width = segment.width
                current_x = (partition_width - layer_width) // 2
                y = y_offset + (local_layer_idx * layer_height)
                for node in layer:
                    positions[node] = (current_x, y)
                    node_to_partition[node] = partition_idx
                    current_x += self._get_node_width(node) + spacing

            y_offset += (len(partition_segments) * layer_height) + partition_gap

        overlap = max(0, self.options.partition_overlap)
        plan_partitions: List[List[Any]] = []
        for start, end in rendered_ranges:
            primary_segments = layer_segments[start:end]
            if not primary_segments:
                plan_partitions.append([])
                continue
            primary_layer_index_list = sorted(
                {segment.layer_index for segment in primary_segments}
            )
            start_layer = primary_layer_index_list[0]
            end_layer = primary_layer_index_list[-1] + 1
            expanded_start = max(0, start_layer - overlap)
            expanded_end = min(len(ordered_layers), end_layer + overlap)

            panel_nodes: List[Any] = []
            if overlap > 0:
                for layer_idx in range(expanded_start, start_layer):
                    panel_nodes.extend(ordered_layers[layer_idx])
            for segment in primary_segments:
                panel_nodes.extend(segment.nodes)
            if overlap > 0:
                for layer_idx in range(end_layer, expanded_end):
                    panel_nodes.extend(ordered_layers[layer_idx])

            deduped_nodes: List[Any] = []
            seen_nodes: Set[Any] = set()
            for node in panel_nodes:
                if node in seen_nodes:
                    continue
                seen_nodes.add(node)
                deduped_nodes.append(node)

            plan_partitions.append(deduped_nodes)

        cross_partition_edges: List[CrossPartitionEdge] = []
        for u, v in graph.edges():
            src_partition = node_to_partition.get(u)
            dst_partition = node_to_partition.get(v)
            if (
                src_partition is None
                or dst_partition is None
                or src_partition == dst_partition
            ):
                continue
            cross_partition_edges.append(
                CrossPartitionEdge(
                    source_partition=src_partition,
                    dest_partition=dst_partition,
                    edge_id=f"{u}->{v}",
                    u=u,
                    v=v,
                )
            )

        self.partition_plan = PartitionPlan(
            partitions=plan_partitions,
            partition_layer_ranges=partition_layer_ranges,
            node_to_partition=node_to_partition,
            cross_partition_edges=cross_partition_edges,
        )

        return self._normalize_positions_to_origin(positions)

    def _build_layers_auto(self, subgraph: nx.DiGraph) -> List[List[Any]]:
        if subgraph.is_directed() and nx.is_directed_acyclic_graph(subgraph):
            return [list(layer) for layer in nx.topological_generations(subgraph)]
        return self._build_layers_bfs(subgraph)

    def _build_layers_bfs(self, subgraph: nx.DiGraph) -> List[List[Any]]:
        roots: List[Any]
        if subgraph.is_directed():
            roots = [n for n, d in subgraph.in_degree() if d == 0]
            if not roots:
                roots = [max(subgraph.nodes(), key=lambda n: subgraph.out_degree(n))]
        else:
            roots = [max(subgraph.nodes(), key=lambda n: subgraph.degree(n))]

        node_depth: Dict[Any, int] = {}
        queue: deque[Any] = deque(roots)
        for root in roots:
            node_depth[root] = 0

        while queue:
            current = queue.popleft()
            current_depth = node_depth[current]
            neighbors = (
                list(subgraph.successors(current))
                if subgraph.is_directed()
                else list(subgraph.neighbors(current))
            )
            for neighbor in neighbors:
                next_depth = current_depth + 1
                if neighbor not in node_depth or next_depth < node_depth[neighbor]:
                    node_depth[neighbor] = next_depth
                    queue.append(neighbor)

        for node in subgraph.nodes():
            node_depth.setdefault(node, 0)

        max_depth = max(node_depth.values(), default=0)
        layers: List[List[Any]] = [[] for _ in range(max_depth + 1)]
        for node, depth in node_depth.items():
            layers[depth].append(node)
        return layers

    def calculate_canvas_dimensions(
        self, positions: Dict[str, Tuple[int, int]]
    ) -> Tuple[int, int]:
        """Calculate required canvas dimensions based on layout and node decorations."""
        if not positions:
            return 0, 0

        # Calculate width needed for full node bounds.
        max_node_end = 0
        for node, (x, _) in positions.items():
            node_end = x + self._get_node_width(node)
            max_node_end = max(max_node_end, node_end)

        # Add configured padding plus extra space for edge decorators
        extra_edge_space = (
            6 if self.options.use_ascii else 4
        )  # ASCII needs more space for markers
        final_width = max(
            1, max_node_end + self.options.right_padding + extra_edge_space
        )

        # Calculate height including full node height and extra rendering room.
        node_height = self._get_node_height()
        max_y = max((y + node_height for _, y in positions.values()), default=0)
        final_height = max(1, max_y + 1)

        return final_width, final_height
