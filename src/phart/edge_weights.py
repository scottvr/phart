"""Map edge weights onto line thickness levels.

Line thickness offers only a few levels (ASCII: light, heavy; Unicode:
light, heavy, double), so drawing many distinct weights is a
classification problem, like shading a map with five colors:

- When there are no more distinct weights than levels, each weight gets
  its own level, in order.
- Otherwise weights are binned. "rank" (default) splits the sorted
  distinct values evenly across the levels, whatever their scale; "log"
  and "linear" split the value range; explicit thresholds override both.

Edges without the attribute, or with a non-numeric value, are not mapped
and keep their normal lines.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import networkx as nx  # type: ignore

from .style_rules import _as_number

EDGE_WEIGHT_SCALES = ("rank", "log", "linear")

# Ordered from lightest to heaviest; values are edge glyph presets.
ASCII_LEVELS = ("default", "thick")
UNICODE_LEVELS = ("default", "thick", "double")


@dataclass(frozen=True)
class WeightBin:
    level: int
    low: float
    high: float
    distinct_values: int


@dataclass(frozen=True)
class WeightMapping:
    levels: Tuple[str, ...]
    edge_level: Dict[Tuple[Any, Any], int]
    bins: Tuple[WeightBin, ...]

    @property
    def merges_values(self) -> bool:
        """True when some level stands for more than one distinct weight."""
        return any(b.distinct_values > 1 for b in self.bins)


def _level_for(
    value: float,
    *,
    distinct: Sequence[float],
    level_count: int,
    scale: str,
    thresholds: Optional[Sequence[float]],
) -> int:
    top = level_count - 1
    if thresholds:
        return min(top, bisect_right(sorted(thresholds), value))
    if len(distinct) <= level_count:
        return distinct.index(value)
    if scale == "rank":
        return min(top, distinct.index(value) * level_count // len(distinct))
    if scale == "log":
        positives = [v for v in distinct if v > 0]
        if value <= 0 or not positives:
            return 0
        low, high = math.log10(min(positives)), math.log10(max(positives))
        position = math.log10(value)
    else:  # linear
        low, high = distinct[0], distinct[-1]
        position = value
    if high == low:
        return 0
    return min(top, int((position - low) / (high - low) * level_count))


def map_edge_weights(
    graph: nx.Graph,
    attr: str,
    *,
    use_ascii: bool,
    scale: str = "rank",
    thresholds: Optional[Sequence[float]] = None,
) -> WeightMapping:
    levels = ASCII_LEVELS if use_ascii else UNICODE_LEVELS
    weights: Dict[Tuple[Any, Any], float] = {}
    for u, v, data in graph.edges(data=True):
        number = _as_number(data.get(attr))
        if number is not None:
            weights[(u, v)] = number
    distinct = sorted(set(weights.values()))

    edge_level: Dict[Tuple[Any, Any], int] = {}
    values_by_level: Dict[int, List[float]] = {}
    for edge, value in weights.items():
        level = _level_for(
            value,
            distinct=distinct,
            level_count=len(levels),
            scale=scale,
            thresholds=thresholds,
        )
        edge_level[edge] = level
        values_by_level.setdefault(level, []).append(value)

    bins = tuple(
        WeightBin(
            level=level,
            low=min(values),
            high=max(values),
            distinct_values=len(set(values)),
        )
        for level, values in sorted(values_by_level.items())
    )
    return WeightMapping(levels=levels, edge_level=edge_level, bins=bins)


def _format_number(value: float) -> str:
    return f"{value:g}"


def legend_text(mapping: WeightMapping, attr: str, *, use_ascii: bool) -> str:
    """One line, heaviest first, e.g. '━━ 100–1000   ── 0–10   (edge weight)'."""
    from .styles import edge_glyph_preset_table

    dash = ".." if use_ascii else "–"
    light = "-" if use_ascii else "─"
    parts = []
    for weight_bin in sorted(mapping.bins, key=lambda b: b.level, reverse=True):
        preset = mapping.levels[weight_bin.level]
        glyph = edge_glyph_preset_table(preset, use_ascii).get("line_horizontal", light)
        if weight_bin.low == weight_bin.high:
            span = _format_number(weight_bin.low)
        else:
            span = (
                f"{_format_number(weight_bin.low)}{dash}"
                f"{_format_number(weight_bin.high)}"
            )
        parts.append(f"{glyph * 2} {span}")
    return "   ".join(parts) + f"   (edge {attr})"
