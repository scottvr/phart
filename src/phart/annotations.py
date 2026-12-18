"""Annotations: notes phart adds to a diagram so it doesn't mislead.

An annotation is part of the diagram, like a map's legend: it is printed
with the drawing (stdout, render(), SVG/HTML), never on stderr. Errors and
warnings are diagnostics and are not annotations.

Visibility is controlled by LayoutOptions:

- annotations="auto" (default): show an annotation only when it is needed,
  i.e. when information would otherwise be lost (for example, distinct edge
  weights that share one line thickness).
- annotations="always": also show annotations that aren't strictly needed.
- annotations="none": show none. The caller knows what they want, so there
  is no stderr warning in their place either.
- hidden_annotations: kinds to hide whatever the mode, e.g. ("weight_legend",).

Kinds: weight_legend (edge_weights.py) and unplaced_edge_label (an edge
label there was no room for; rendering/routing.py).

ASCIIRenderer.annotations lists every annotation regardless of these
settings, for callers who lay them out themselves.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Tuple

ANNOTATION_MODES = ("auto", "always", "none")


@dataclass(frozen=True)
class Annotation:
    kind: str
    text: str
    needed: bool


def normalize_kind(kind: str) -> str:
    """'Weight-Legend' -> 'weight_legend', so CLI and API spellings match."""
    return str(kind).strip().lower().replace("-", "_")


def normalize_hidden_kinds(kinds: object) -> Tuple[str, ...]:
    if kinds is None:
        return ()
    if isinstance(kinds, str):
        kinds = [kinds]
    if not isinstance(kinds, Iterable):
        raise ValueError("hidden_annotations must be a string or a list of strings")
    normalized = (normalize_kind(kind) for kind in kinds)
    return tuple(dict.fromkeys(kind for kind in normalized if kind))


def visible_annotations(
    annotations: Iterable[Annotation], mode: str, hidden: Iterable[str]
) -> List[Annotation]:
    if mode == "none":
        return []
    hidden_set = set(hidden)
    return [
        annotation
        for annotation in annotations
        if annotation.kind not in hidden_set and (mode == "always" or annotation.needed)
    ]


def annotation_lines(annotations: Iterable[Annotation]) -> List[str]:
    lines: List[str] = []
    for annotation in annotations:
        lines.extend(annotation.text.splitlines())
    return lines
