"""Mermaid-style flowcharts for « Penser l'Espace, Déployer le Réel ».

The book sources describe their schemas with a small subset of the Mermaid
``flowchart`` syntax, so that a schema stays readable as text and renders as
a clean vector drawing in the PDF. The renderer is pure Python on top of
reportlab: no browser, no network, no extra dependency.

Supported syntax
----------------

``flowchart LR`` or ``flowchart TB`` (``TD`` and ``graph`` accepted), then:

* nodes: ``id[texte]`` box, ``id(texte)`` rounded, ``id([texte])`` stadium,
  ``id{texte}`` decision, ``id{{texte}}`` hexagon, ``id[(texte)]`` database,
  ``id((texte))`` circle; ``["texte"]`` quotes are allowed;
* ``<br/>`` splits a label: the first line becomes the title, the others
  the details;
* edges: ``-->``, ``---``, ``==>``, ``-.->``, ``~~~`` (invisible),
  ``<-->``, with a label as ``-->|texte|``, ``-- texte -->``,
  ``== texte ==>`` or ``-. texte .->``; ``a & b --> c`` and chains
  ``a --> b --> c``;
* ``subgraph id [Titre]`` … ``end`` with an optional ``direction LR``;
* classes: ``a:::hot`` or ``class a,b hot`` with the built-in classes
  ``accent``, ``hot``, ``cold``, ``ok``, ``stop``, ``muted``, ``dark``
  and ``note``;
* ``%%{init: {"flowchart": {"wrappingWidth": 120}}}%%`` sets the wrapping
  width; ``nodeSpacing`` and ``rankSpacing`` are honoured too; other
  ``%%`` lines are comments.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field

from reportlab.graphics.shapes import (
    Drawing,
    Ellipse,
    Group,
    Line,
    Path,
    Polygon,
    Rect,
    String,
)
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth

SANS = "Book-Sans"
SANS_BOLD = "Book-SansBold"
SANS_ITALIC = "Book-Italic"

INK = colors.HexColor("#1F292E")
TEAL = colors.HexColor("#0F2A3D")
TEAL_MID = colors.HexColor("#2F6F9F")
MUTED = colors.HexColor("#5B6B78")
RULE = colors.HexColor("#C9D6DF")
CARD = colors.HexColor("#F6F8FA")
EDGE = colors.HexColor("#4A6475")
ACCENT = colors.HexColor("#B8741A")

TITLE_SIZE = 8.4
TEXT_SIZE = 8.0
DETAIL_SIZE = 7.3
LABEL_SIZE = 7.0
PAD_X, PAD_Y = 9.0, 6.5
CLUSTER_PAD = 11.0
CLUSTER_TITLE = 15.0
CARD_PAD = 16.0
LANE_STEP = 13.0
ARROW = 5.2


@dataclass(frozen=True)
class Theme:
    fill: colors.Color
    stroke: colors.Color
    title: colors.Color
    text: colors.Color
    dash: tuple[float, ...] | None = None
    width: float = 0.8


THEMES = {
    "default": Theme(colors.white, TEAL_MID, TEAL, INK),
    "accent": Theme(colors.HexColor("#FCF3E6"), ACCENT, colors.HexColor("#8A4512"),
                    INK, width=1.1),
    "hot": Theme(colors.HexColor("#FBEDE6"), colors.HexColor("#C2562D"),
                 colors.HexColor("#9C3F1C"), INK),
    "cold": Theme(colors.HexColor("#E6EEF4"), TEAL_MID, TEAL, INK),
    "ok": Theme(colors.HexColor("#E7F1EC"), colors.HexColor("#2F6B5E"),
                colors.HexColor("#24564B"), INK),
    "stop": Theme(colors.HexColor("#F8E4E1"), colors.HexColor("#A93A2C"),
                  colors.HexColor("#8E2F24"), INK),
    "muted": Theme(colors.HexColor("#F3F5F7"), colors.HexColor("#9AAAB6"), MUTED,
                   MUTED, dash=(2.5, 2)),
    "dark": Theme(TEAL, TEAL, colors.white, colors.HexColor("#DCE6ED"), width=1.0),
    "note": Theme(colors.white, colors.white, MUTED, MUTED, width=0),
}
CLUSTER_THEMES = {
    "default": Theme(colors.white, RULE, MUTED, MUTED, dash=(3, 2)),
    "hot": Theme(colors.HexColor("#FDF6F2"), colors.HexColor("#E3A48A"),
                 colors.HexColor("#9C3F1C"), MUTED, dash=(3, 2)),
    "cold": Theme(colors.HexColor("#F1F6FA"), colors.HexColor("#9DBBD3"), TEAL_MID,
                  MUTED, dash=(3, 2)),
    "ok": Theme(colors.HexColor("#F2F8F5"), colors.HexColor("#93BFAF"),
                colors.HexColor("#24564B"), MUTED, dash=(3, 2)),
    "accent": Theme(colors.HexColor("#FEF9F1"), colors.HexColor("#E4B57E"), ACCENT,
                    MUTED, dash=(3, 2)),
    "muted": Theme(colors.HexColor("#F7F8F9"), RULE, MUTED, MUTED, dash=(2, 2)),
}


# Model ------------------------------------------------------------------------


@dataclass
class Node:
    id: str
    label: str = ""
    shape: str = "rect"
    cls: str = "default"
    parent: str = ""
    width: float = 0.0
    height: float = 0.0
    lines: list[tuple[str, str, float, colors.Color]] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0


@dataclass
class Edge:
    source: str
    target: str
    style: str = "solid"
    arrow_start: bool = False
    arrow_end: bool = True
    label: str = ""


@dataclass
class Cluster:
    id: str
    title: str = ""
    direction: str = ""
    parent: str = ""
    cls: str = "default"
    children: list[str] = field(default_factory=list)
    inner: float = 0.0
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0


@dataclass
class Graph:
    direction: str = "LR"
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)
    clusters: dict[str, Cluster] = field(default_factory=dict)
    wrap: float | None = None
    node_spacing: float | None = None
    rank_spacing: float | None = None


ROOT = ""


# Parsing ----------------------------------------------------------------------

HEADER = re.compile(r"^(?:flowchart|graph)\s+(LR|RL|TB|TD|BT)\s*$", re.I)
DIRECTION = re.compile(r"^direction\s+(LR|RL|TB|TD|BT)\s*$", re.I)
SUBGRAPH = re.compile(
    r'^subgraph\s+(?:"(?P<q>[^"]*)"|(?P<id>[\w-]+)\s*(?:\[\s*"?(?P<t>[^\]"]*)"?\s*\])?)'
    r"(?::::(?P<cls>\w+))?\s*$"
)
CLASS_LINE = re.compile(r"^class\s+([\w,\s-]+?)\s+(\w+)\s*$")
INIT = re.compile(r"^%%\{\s*init\s*:\s*(\{.*\})\s*\}%%$")
NODE_ID = re.compile(r"\s*([A-Za-z_][\w-]*)")
SHAPES = (
    ("stadium", "([", "])"),
    ("database", "[(", ")]"),
    ("circle", "((", "))"),
    ("hexagon", "{{", "}}"),
    ("rect", "[", "]"),
    ("round", "(", ")"),
    ("decision", "{", "}"),
)
EDGE_OP = re.compile(
    r"\s*(?:"
    r"(?P<both><-->|<==>|<-\.->)"
    r"|--\s+(?P<t1>.+?)\s+-->"
    r"|==\s+(?P<t2>.+?)\s+==>"
    r"|-\.\s+(?P<t3>.+?)\s+\.->"
    r"|(?P<op>-->|---|==>|===|-\.->|-\.-|~~~)"
    r")\s*(?:\|(?P<pipe>[^|]*)\|)?\s*"
)


class DiagramError(ValueError):
    pass


def parse(source: str) -> Graph:
    lines = [line.strip() for line in source.strip().splitlines()]
    lines = [line for line in lines if line]
    if not lines or not (header := HEADER.match(lines[0])):
        raise DiagramError("Un schéma doit commencer par « flowchart LR » ou « flowchart TB ».")
    graph = Graph(direction=normal_direction(header.group(1)))
    stack = [ROOT]
    graph.clusters[ROOT] = Cluster(ROOT, direction=graph.direction)
    for line in lines[1:]:
        if init := INIT.match(line):
            apply_init(graph, init.group(1))
            continue
        if line.startswith("%%"):
            continue
        if match := DIRECTION.match(line):
            graph.clusters[stack[-1]].direction = normal_direction(match.group(1))
            continue
        if match := SUBGRAPH.match(line):
            title = match.group("q") or match.group("t") or match.group("id") or ""
            key = match.group("id") or f"cluster-{len(graph.clusters)}"
            graph.clusters[key] = Cluster(key, title.strip(), parent=stack[-1],
                                          cls=match.group("cls") or "default")
            graph.clusters[stack[-1]].children.append(key)
            stack.append(key)
            continue
        if line == "end":
            if len(stack) == 1:
                raise DiagramError("« end » sans « subgraph » correspondant.")
            stack.pop()
            continue
        if match := CLASS_LINE.match(line):
            for key in re.split(r"[\s,]+", match.group(1).strip()):
                target = graph.nodes.get(key) or graph.clusters.get(key)
                if target is None:
                    raise DiagramError(f"Classe appliquée à un nœud inconnu : {key}")
                target.cls = match.group(2)
            continue
        if line.startswith(("classDef", "style", "linkStyle", "click")):
            continue
        parse_statement(graph, line, stack[-1])
    for cluster in graph.clusters.values():
        if not cluster.direction:
            cluster.direction = graph.clusters[cluster.parent].direction
    return graph


def normal_direction(value: str) -> str:
    value = value.upper()
    return "LR" if value in {"LR", "RL"} else "TB"


def apply_init(graph: Graph, payload: str) -> None:
    try:
        config = json.loads(payload).get("flowchart", {})
    except json.JSONDecodeError as error:
        raise DiagramError(f"Configuration init illisible : {payload}") from error
    graph.wrap = config.get("wrappingWidth", graph.wrap)
    graph.node_spacing = config.get("nodeSpacing", graph.node_spacing)
    graph.rank_spacing = config.get("rankSpacing", graph.rank_spacing)


def parse_statement(graph: Graph, line: str, cluster: str) -> None:
    position, previous = 0, None
    pending: Edge | None = None
    while position < len(line):
        group, position = parse_node_group(graph, line, position, cluster)
        if previous is not None and pending is not None:
            for source in previous:
                for target in group:
                    graph.edges.append(Edge(source, target, pending.style,
                                            pending.arrow_start, pending.arrow_end,
                                            pending.label))
        if position >= len(line):
            break
        match = EDGE_OP.match(line, position)
        if not match:
            raise DiagramError(f"Lien illisible dans : {line}")
        pending = edge_template(match)
        previous, position = group, match.end()
        if position >= len(line):
            raise DiagramError(f"Lien sans destination : {line}")


def parse_node_group(graph: Graph, line: str, position: int, cluster: str
                     ) -> tuple[list[str], int]:
    group = []
    while True:
        key, position = parse_node(graph, line, position, cluster)
        group.append(key)
        rest = line[position:]
        if not rest.lstrip().startswith("&"):
            return group, position
        position += len(rest) - len(rest.lstrip()) + 1


def parse_node(graph: Graph, line: str, position: int, cluster: str
               ) -> tuple[str, int]:
    match = NODE_ID.match(line, position)
    if not match:
        raise DiagramError(f"Nœud attendu dans : {line[position:]}")
    key, position = match.group(1), match.end()
    if key not in graph.nodes and key not in graph.clusters:
        graph.nodes[key] = Node(key, label=key, parent=cluster)
        graph.clusters[cluster].children.append(key)
    node = graph.nodes.get(key)
    if node is not None and node.parent != cluster and is_ancestor(graph, node.parent,
                                                                  cluster):
        # Like Mermaid: a node mentioned inside a subgraph moves into it.
        graph.clusters[node.parent].children.remove(key)
        graph.clusters[cluster].children.append(key)
        node.parent = cluster
    for shape, opening, closing in SHAPES:
        if line.startswith(opening, position):
            end = line.find(closing, position + len(opening))
            if line.startswith('"', position + len(opening)):
                end = line.find('"' + closing, position + len(opening) + 1) + 1
            if end < 0:
                raise DiagramError(f"Libellé non fermé dans : {line}")
            label = line[position + len(opening):end].strip().strip('"')
            if node is None:
                raise DiagramError(f"« {key} » désigne déjà un sous-graphe.")
            node.label, node.shape = label, shape
            position = end + len(closing)
            break
    if line.startswith(":::", position):
        cls = re.match(r":::(\w+)", line[position:])
        if node is not None and cls:
            node.cls = cls.group(1)
            position += cls.end()
    return key, position


def is_ancestor(graph: Graph, ancestor: str, cluster: str) -> bool:
    while cluster != ROOT:
        cluster = graph.clusters[cluster].parent
        if cluster == ancestor:
            return True
    return False


def edge_template(match: re.Match[str]) -> Edge:
    label = (match.group("pipe") or match.group("t1") or match.group("t2")
             or match.group("t3") or "").strip().strip('"').strip()
    op = match.group("both") or match.group("op") or ""
    if match.group("t1"):
        op = "-->"
    elif match.group("t2"):
        op = "==>"
    elif match.group("t3"):
        op = "-.->"
    style = "solid"
    if "." in op:
        style = "dotted"
    elif "=" in op:
        style = "thick"
    elif op == "~~~":
        style = "invisible"
    return Edge("", "", style, op.startswith("<"), op.endswith(">"), label)


# Text measurement -------------------------------------------------------------


def wrap(text: str, font: str, size: float, width: float) -> list[str]:
    words, rows, current = text.split(), [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if current and stringWidth(trial, font, size) > width:
            rows.append(current)
            current = word
        else:
            current = trial
    if current:
        rows.append(current)
    return rows or [""]


def measure(node: Node, wrap_width: float) -> None:
    theme = THEMES.get(node.cls, THEMES["default"])
    parts = [part.strip() for part in re.split(r"<br\s*/?>", node.label)]
    rows: list[tuple[str, str, float, colors.Color]] = []
    if len(parts) > 1:
        for text in wrap(parts[0], SANS_BOLD, TITLE_SIZE, wrap_width):
            rows.append((text, SANS_BOLD, TITLE_SIZE, theme.title))
        for part in parts[1:]:
            for text in wrap(part, SANS, DETAIL_SIZE, wrap_width):
                rows.append((text, SANS, DETAIL_SIZE, theme.text))
    else:
        font = SANS_ITALIC if node.cls == "note" else SANS
        for text in wrap(parts[0], font, TEXT_SIZE, wrap_width):
            rows.append((text, font, TEXT_SIZE, theme.text))
    node.lines = rows
    text_w = max(stringWidth(text, font, size) for text, font, size, _ in rows)
    text_h = sum(size * 1.24 for _, _, size, _ in rows)
    width, height = text_w + 2 * PAD_X, text_h + 2 * PAD_Y
    if node.shape == "decision":
        width += 18
    elif node.shape == "hexagon":
        width += 14
    elif node.shape == "stadium":
        width += height * 0.4
    elif node.shape == "database":
        height += 8
    elif node.shape == "circle":
        width = height = max(width, height) + 4
    node.width, node.height = max(width, 30.0), max(height, 22.0)


def label_size(text: str) -> tuple[float, float, list[str]]:
    rows = wrap(text, SANS, LABEL_SIZE, 92)
    width = max(stringWidth(row, SANS, LABEL_SIZE) for row in rows) + 9
    return width, len(rows) * LABEL_SIZE * 1.2 + 5, rows


# Layout -----------------------------------------------------------------------


@dataclass
class Item:
    """A node or a nested cluster placed inside one container."""

    key: str
    width: float
    height: float
    dummy: bool = False
    rank: int = 0
    cross: float = 0.0
    main: float = 0.0
    abs: tuple[float, float] = (0.0, 0.0)


@dataclass
class Routed:
    edge: Edge
    container: str
    back: bool
    lane: int = 0
    dummies: list[str] = field(default_factory=list)


class Layout:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.node_sep = graph.node_spacing or 18.0
        self.rank_sep = graph.rank_spacing or 30.0
        self.items: dict[str, dict[str, Item]] = {}
        self.order: dict[str, list[list[str]]] = {}
        self.routes: list[Routed] = []
        self.lanes: dict[str, int] = {}
        self.gaps: dict[str, list[float]] = {}

    # Containment helpers --------------------------------------------------

    def chain(self, key: str) -> list[str]:
        """Containers from the root down to the one holding ``key``."""
        parent = (self.graph.nodes[key].parent if key in self.graph.nodes
                  else self.graph.clusters[key].parent)
        path = [parent]
        while path[-1] != ROOT:
            path.append(self.graph.clusters[path[-1]].parent)
        return list(reversed(path))

    def item_in(self, container: str, key: str) -> str:
        path = self.chain(key) + [key]
        return path[path.index(container) + 1]

    def common(self, first: str, second: str) -> str:
        a, b = self.chain(first), self.chain(second)
        shared = ROOT
        for x, y in zip(a, b):
            if x != y:
                break
            shared = x
        return shared

    # Main entry -----------------------------------------------------------

    def run(self, wrap_width: float) -> tuple[float, float]:
        for node in self.graph.nodes.values():
            measure(node, wrap_width)
        self.assign_edges()
        width, height = self.layout_container(ROOT)
        self.place(ROOT, 0.0, 0.0)
        return width, height

    def assign_edges(self) -> None:
        for edge in self.graph.edges:
            if edge.source == edge.target:
                continue
            for key in (edge.source, edge.target):
                if key in self.graph.clusters:
                    raise DiagramError(f"Un lien ne peut viser un sous-graphe : {key}")
            container = self.common(edge.source, edge.target)
            self.routes.append(Routed(edge, container, back=False))

    def container_edges(self, container: str) -> list[tuple[Routed, str, str]]:
        found = []
        for route in self.routes:
            if route.container != container:
                continue
            found.append((route, self.item_in(container, route.edge.source),
                          self.item_in(container, route.edge.target)))
        return found

    def layout_container(self, container: str) -> tuple[float, float]:
        cluster = self.graph.clusters[container]
        items: dict[str, Item] = {}
        for child in cluster.children:
            if child in self.graph.clusters:
                width, height = self.layout_container(child)
                sub = self.graph.clusters[child]
                title = stringWidth(sub.title.upper(), SANS_BOLD, 6.8) + 20 if sub.title else 0
                sub.width = max(width + 2 * CLUSTER_PAD, title)
                sub.inner = width
                sub.height = height + 2 * CLUSTER_PAD + (CLUSTER_TITLE if sub.title else 0)
                items[child] = Item(child, sub.width, sub.height)
            else:
                node = self.graph.nodes[child]
                items[child] = Item(child, node.width, node.height)
        self.items[container] = items
        if not items:
            return 0.0, 0.0
        edges = self.container_edges(container)
        self.rank(container, items, edges)
        layers = self.add_dummies(container, items, edges)
        self.order_layers(container, items, layers, edges)
        return self.coordinates(container, items, layers, edges)

    # Ranking ----------------------------------------------------------------

    def rank(self, container: str, items: dict[str, Item],
             edges: list[tuple[Routed, str, str]]) -> None:
        keys = list(items)
        succ: dict[str, list[str]] = {key: [] for key in keys}
        for route, u, v in edges:
            if u != v:
                succ[u].append(v)
        state: dict[str, int] = {}
        back: set[tuple[str, str]] = set()

        def visit(key: str) -> None:
            state[key] = 1
            for nxt in succ[key]:
                if state.get(nxt) == 1:
                    back.add((key, nxt))
                elif nxt not in state:
                    visit(nxt)
            state[key] = 2

        for key in keys:
            if key not in state:
                visit(key)
        forward: list[tuple[str, str]] = []
        for route, u, v in edges:
            if u == v:
                continue
            route.back = (u, v) in back
            if not route.back:
                forward.append((u, v))
        for key in keys:
            items[key].rank = 0
        for _ in range(len(keys) + 1):
            changed = False
            for u, v in forward:
                if items[v].rank < items[u].rank + 1:
                    items[v].rank = items[u].rank + 1
                    changed = True
            if not changed:
                break
        targets = {v for _, v in forward}
        for key in keys:
            if key in targets:
                continue
            nexts = [items[v].rank for u, v in forward if u == key]
            if nexts:
                items[key].rank = max(items[key].rank, min(nexts) - 1)

    def add_dummies(self, container: str, items: dict[str, Item],
                    edges: list[tuple[Routed, str, str]]) -> list[list[str]]:
        for route, u, v in edges:
            if route.back or u == v:
                continue
            for step in range(items[u].rank + 1, items[v].rank):
                key = f"~{id(route)}-{step}"
                items[key] = Item(key, 6.0, 6.0, dummy=True, rank=step)
                route.dummies.append(key)
        depth = max((item.rank for item in items.values()), default=0) + 1
        layers: list[list[str]] = [[] for _ in range(depth)]
        for key, item in items.items():
            layers[item.rank].append(key)
        return layers

    # Ordering ---------------------------------------------------------------

    def links(self, items: dict[str, Item], edges: list[tuple[Routed, str, str]]
              ) -> list[tuple[str, str]]:
        pairs = []
        for route, u, v in edges:
            if route.back or u == v:
                continue
            path = [u, *route.dummies, v]
            pairs.extend(zip(path, path[1:]))
        return pairs

    def order_layers(self, container: str, items: dict[str, Item],
                     layers: list[list[str]],
                     edges: list[tuple[Routed, str, str]]) -> None:
        pairs = self.links(items, edges)
        best = [list(layer) for layer in layers]
        best_cost = crossings(best, pairs, items)
        current = [list(layer) for layer in layers]
        for sweep in range(8):
            downward = sweep % 2 == 0
            indices = range(1, len(current)) if downward else range(len(current) - 2, -1, -1)
            for r in indices:
                ref = current[r - 1] if downward else current[r + 1]
                position = {key: i for i, key in enumerate(ref)}
                before = {key: i for i, key in enumerate(current[r])}

                def barycenter(key: str) -> tuple[float, int]:
                    linked = [position[a] for a, b in pairs if b == key and a in position]
                    linked += [position[b] for a, b in pairs if a == key and b in position]
                    if not linked:
                        return float(before[key]), before[key]
                    return sum(linked) / len(linked), before[key]

                current[r].sort(key=barycenter)
            cost = crossings(current, pairs, items)
            if cost < best_cost:
                best, best_cost = [list(layer) for layer in current], cost
        layers[:] = best
        self.order[container] = layers

    # Coordinates ------------------------------------------------------------

    def coordinates(self, container: str, items: dict[str, Item],
                    layers: list[list[str]],
                    edges: list[tuple[Routed, str, str]]) -> tuple[float, float]:
        horizontal = self.graph.clusters[container].direction == "LR"

        def cross_size(item: Item) -> float:
            return item.height if horizontal else item.width

        def main_size(item: Item) -> float:
            return item.width if horizontal else item.height

        pairs = self.links(items, edges)
        for layer in layers:
            total = sum(cross_size(items[k]) for k in layer) + self.node_sep * (len(layer) - 1)
            cursor = -total / 2
            for key in layer:
                size = cross_size(items[key])
                items[key].cross = cursor + size / 2
                cursor += size + self.node_sep
        for sweep in range(12):
            downward = sweep % 2 == 0
            order = range(1, len(layers)) if downward else range(len(layers) - 2, -1, -1)
            if sweep >= 8:
                order = range(len(layers))
            for r in order:
                desired = []
                for key in layers[r]:
                    if sweep >= 8:
                        linked = [a for a, b in pairs if b == key] + [b for a, b in pairs if a == key]
                    elif downward:
                        linked = [a for a, b in pairs if b == key]
                    else:
                        linked = [b for a, b in pairs if a == key]
                    if linked:
                        desired.append(sum(items[k].cross for k in linked) / len(linked))
                    else:
                        desired.append(items[key].cross)
                sizes = [cross_size(items[k]) for k in layers[r]]
                for key, value in zip(layers[r], separate(desired, sizes, self.node_sep,
                                                         [items[k].dummy for k in layers[r]])):
                    items[key].cross = value

        self.straighten(items, layers, pairs, cross_size)

        gaps = []
        for r in range(len(layers) - 1):
            gap = self.rank_sep
            for route, u, v in edges:
                if not route.edge.label or route.edge.style == "invisible":
                    continue
                lw, lh, _ = label_size(route.edge.label)
                lo, hi = sorted((items[u].rank, items[v].rank))
                spans = lo <= r < hi
                if route.back and hi - lo > 1:
                    spans = False
                if spans:
                    gap = max(gap, (lw if horizontal else lh) + 20)
            gaps.append(gap)
        self.gaps[container] = gaps
        cursor = 0.0
        for r, layer in enumerate(layers):
            depth = max((main_size(items[k]) for k in layer if not items[k].dummy), default=6.0)
            for key in layer:
                items[key].main = cursor + depth / 2
            cursor += depth + (gaps[r] if r < len(gaps) else 0)
        main_total = cursor

        low = min(items[k].cross - cross_size(items[k]) / 2 for k in items)
        high = max(items[k].cross + cross_size(items[k]) / 2 for k in items)
        for item in items.values():
            item.cross -= low
        cross_total = high - low

        lanes = 0
        for route, u, v in edges:
            if route.back and abs(items[u].rank - items[v].rank) != 1:
                route.lane = lanes
                lanes += 1
        self.lanes[container] = lanes
        extra = 0.0
        if lanes:
            widest = max((label_size(route.edge.label)[0 if not horizontal else 1]
                          for route, _, _ in edges
                          if route.back and route.edge.label), default=0.0)
            extra = 12 + lanes * LANE_STEP + (widest / 2 if not horizontal else widest / 2)
        if horizontal:
            return main_total, cross_total + extra
        return cross_total + extra, main_total

    def straighten(self, items: dict[str, Item], layers: list[list[str]],
                   pairs: list[tuple[str, str]], cross_size) -> None:
        """Align each main chain on one axis, side branches move aside."""
        succs: dict[str, list[str]] = {key: [] for key in items}
        preds: dict[str, list[str]] = {key: [] for key in items}
        for a, b in pairs:
            succs[a].append(b)
            preds[b].append(a)
        reach: dict[str, int] = {}

        def descendants(key: str) -> int:
            if key not in reach:
                reach[key] = 0
                reach[key] = 1 + sum(descendants(nxt) for nxt in succs[key])
            return reach[key]

        partner: dict[str, str] = {}
        taken: set[str] = set()
        for layer in layers:
            for key in layer:
                options = [nxt for nxt in succs[key] if nxt not in taken]
                if not options:
                    continue
                best = max(options, key=lambda nxt: (descendants(nxt),
                                                     -succs[key].index(nxt)))
                partner[best] = key
                taken.add(best)
        below = {parent: child for child, parent in partner.items()}
        for _ in range(3):
            for r in range(1, len(layers)):
                self.align_layer(items, layers[r], partner, cross_size)
            for r in range(len(layers) - 2, -1, -1):
                self.align_layer(items, layers[r], below, cross_size)

    def align_layer(self, items: dict[str, Item], layer: list[str],
                    anchor: dict[str, str], cross_size) -> None:
        desired, weights = [], []
        for key in layer:
            if key in anchor:
                desired.append(items[anchor[key]].cross)
                weights.append(20.0)
            else:
                desired.append(items[key].cross)
                weights.append(1.0)
        values = separate(desired, [cross_size(items[k]) for k in layer], self.node_sep,
                          [items[k].dummy for k in layer], weights)
        for key, value in zip(layer, values):
            items[key].cross = value

    # Absolute placement -----------------------------------------------------

    def place(self, container: str, x0: float, y0: float) -> None:
        """Convert local coordinates into absolute top-down coordinates."""
        horizontal = self.graph.clusters[container].direction == "LR"
        for key, item in self.items[container].items():
            if horizontal:
                cx, cy = x0 + item.main, y0 + item.cross
            else:
                cx, cy = x0 + item.cross, y0 + item.main
            item.abs = (cx, cy)
            if item.dummy:
                continue
            if key in self.graph.clusters:
                sub = self.graph.clusters[key]
                sub.x, sub.y = cx - sub.width / 2, cy - sub.height / 2
                top = sub.y + CLUSTER_PAD + (CLUSTER_TITLE if sub.title else 0)
                self.place(key, sub.x + (sub.width - sub.inner) / 2, top)
            else:
                node = self.graph.nodes[key]
                node.x, node.y = cx, cy


def crossings(layers: list[list[str]], pairs: list[tuple[str, str]],
              items: dict[str, Item]) -> int:
    position = {key: i for layer in layers for i, key in enumerate(layer)}
    count = 0
    by_rank: dict[int, list[tuple[int, int]]] = {}
    for a, b in pairs:
        by_rank.setdefault(items[a].rank, []).append((position[a], position[b]))
    for segment in by_rank.values():
        for i, (a1, b1) in enumerate(segment):
            for a2, b2 in segment[i + 1:]:
                if (a1 - a2) * (b1 - b2) < 0:
                    count += 1
    return count


def separate(desired: list[float], sizes: list[float], sep: float,
             dummies: list[bool], weights: list[float] | None = None) -> list[float]:
    """Closest positions to ``desired`` keeping order and minimal spacing.

    Weighted isotonic regression (pool adjacent violators) on positions
    shifted by the cumulative minimal spacing.
    """
    if not desired:
        return []
    weights = weights or [1.0] * len(desired)
    offsets = [0.0]
    for i in range(1, len(sizes)):
        gap = sep * (0.5 if dummies[i] or dummies[i - 1] else 1.0)
        offsets.append(offsets[-1] + (sizes[i - 1] + sizes[i]) / 2 + gap)
    blocks: list[list[float]] = []
    for value, weight in zip((d - o for d, o in zip(desired, offsets)), weights):
        blocks.append([value, weight, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            v2, w2, n2 = blocks.pop()
            v1, w1, n1 = blocks.pop()
            blocks.append([(v1 * w1 + v2 * w2) / (w1 + w2), w1 + w2, n1 + n2])
    result: list[float] = []
    for value, _, count in blocks:
        result.extend([value] * int(count))
    return [r + o for r, o in zip(result, offsets)]


# Rendering --------------------------------------------------------------------


class Renderer:
    def __init__(self, graph: Graph, layout: Layout, width: float, height: float) -> None:
        self.graph = graph
        self.layout = layout
        self.width = width + 2 * CARD_PAD
        self.height = height + 2 * CARD_PAD
        self.group = Group()
        self.labels = Group()
        self.titles = Group()
        self.ports: dict[tuple[str, str], list[tuple[float, int]]] = {}

    def y(self, value: float) -> float:
        return self.height - CARD_PAD - value

    def x(self, value: float) -> float:
        return CARD_PAD + value

    def draw(self) -> Group:
        self.group.add(Rect(0, 0, self.width, self.height, rx=6, ry=6,
                            fillColor=CARD, strokeColor=RULE, strokeWidth=0.5))
        for key, cluster in self.graph.clusters.items():
            if key != ROOT:
                self.draw_cluster(cluster)
        self.assign_ports()
        for route in self.layout.routes:
            if route.edge.style != "invisible":
                self.draw_edge(route)
        for node in self.graph.nodes.values():
            self.draw_node(node)
        self.group.add(self.labels)
        self.group.add(self.titles)
        return self.group

    # Clusters and nodes -----------------------------------------------------

    def draw_cluster(self, cluster: Cluster) -> None:
        theme = CLUSTER_THEMES.get(cluster.cls, CLUSTER_THEMES["default"])
        x, top = self.x(cluster.x), self.y(cluster.y)
        self.group.add(Rect(x, top - cluster.height, cluster.width, cluster.height,
                            rx=7, ry=7, fillColor=theme.fill, strokeColor=theme.stroke,
                            strokeWidth=0.7, strokeDashArray=theme.dash))
        if cluster.title:
            title = cluster.title.upper()
            size = 6.8
            while stringWidth(title, SANS_BOLD, size) > cluster.width - 16 and size > 5.4:
                size -= 0.2
            # Titles are drawn above the edges, on a patch of the cluster fill,
            # so that an edge entering the cluster never runs through the text.
            width = stringWidth(title, SANS_BOLD, size)
            self.titles.add(Rect(x + 6, top - 14.5, width + 6, size + 5, rx=2, ry=2,
                                 fillColor=theme.fill, strokeColor=None))
            self.titles.add(String(x + 9, top - 11.5, title, fontName=SANS_BOLD,
                                   fontSize=size, fillColor=theme.title))

    def draw_node(self, node: Node) -> None:
        theme = THEMES.get(node.cls, THEMES["default"])
        cx, cy = self.x(node.x), self.y(node.y)
        w, h = node.width, node.height
        left, bottom = cx - w / 2, cy - h / 2
        style = dict(fillColor=theme.fill, strokeColor=theme.stroke if theme.width else None,
                     strokeWidth=theme.width, strokeDashArray=theme.dash)
        if node.shape == "rect":
            self.group.add(Rect(left, bottom, w, h, rx=3, ry=3, **style))
        elif node.shape == "round":
            self.group.add(Rect(left, bottom, w, h, rx=8, ry=8, **style))
        elif node.shape == "stadium":
            self.group.add(Rect(left, bottom, w, h, rx=h / 2, ry=h / 2, **style))
        elif node.shape == "circle":
            self.group.add(Ellipse(cx, cy, w / 2, h / 2, **style))
        elif node.shape in {"decision", "hexagon"}:
            tip = 9 if node.shape == "decision" else 7
            self.group.add(Polygon([left, cy, left + tip, cy + h / 2, left + w - tip,
                                    cy + h / 2, left + w, cy, left + w - tip, cy - h / 2,
                                    left + tip, cy - h / 2], **style))
        elif node.shape == "database":
            rim = 4.0
            body = Path(**style)
            body.moveTo(left, bottom + rim)
            body.lineTo(left, bottom + h - rim)
            body.curveTo(left, bottom + h + rim * 0.35, left + w, bottom + h + rim * 0.35,
                         left + w, bottom + h - rim)
            body.lineTo(left + w, bottom + rim)
            body.curveTo(left + w, bottom - rim * 0.35, left, bottom - rim * 0.35,
                         left, bottom + rim)
            body.closePath()
            self.group.add(body)
            lid = Path(strokeColor=theme.stroke, strokeWidth=theme.width, fillColor=None)
            lid.moveTo(left, bottom + h - rim)
            lid.curveTo(left, bottom + h - rim * 2.35, left + w, bottom + h - rim * 2.35,
                        left + w, bottom + h - rim)
            self.group.add(lid)
            cy -= 2.5
        total = sum(size * 1.24 for _, _, size, _ in node.lines)
        baseline = cy + total / 2
        for text, font, size, color in node.lines:
            baseline -= size * 1.24
            self.group.add(String(cx, baseline + size * 0.3, text, fontName=font,
                                  fontSize=size, fillColor=color, textAnchor="middle"))

    # Edges ------------------------------------------------------------------

    def direction(self, container: str) -> str:
        return self.graph.clusters[container].direction

    def sides(self, route: Routed) -> tuple[str, str]:
        horizontal = self.direction(route.container) == "LR"
        adjacent = self.rank_span(route) == 1
        if not route.back:
            return ("right", "left") if horizontal else ("bottom", "top")
        if adjacent:
            return ("left", "right") if horizontal else ("top", "bottom")
        return ("bottom", "bottom") if horizontal else ("right", "right")

    def rank_span(self, route: Routed) -> int:
        items = self.layout.items[route.container]
        u = self.layout.item_in(route.container, route.edge.source)
        v = self.layout.item_in(route.container, route.edge.target)
        return abs(items[u].rank - items[v].rank)

    def assign_ports(self) -> None:
        wanted: dict[tuple[str, str], list[tuple[float, Routed, str]]] = {}
        for route in self.layout.routes:
            if route.edge.style == "invisible":
                continue
            out_side, in_side = self.sides(route)
            source = self.graph.nodes[route.edge.source]
            target = self.graph.nodes[route.edge.target]
            vertical_side = out_side in {"left", "right"}
            other_t = target.y if vertical_side else target.x
            other_s = source.y if in_side in {"left", "right"} else source.x
            wanted.setdefault((source.id, out_side), []).append((other_t, route, "out"))
            wanted.setdefault((target.id, in_side), []).append((other_s, route, "in"))
        self.offsets: dict[tuple[int, str], float] = {}
        for (key, side), entries in wanted.items():
            node = self.graph.nodes[key]
            length = node.height if side in {"left", "right"} else node.width
            groups: dict[str, list[tuple[Routed, str]]] = {}
            for _, route, end in entries:
                other = route.edge.target if end == "out" else route.edge.source
                groups.setdefault(other, []).append((route, end))
            for group in groups.values():
                count = len(group)
                step = min(10.0, length * 0.5 / max(count - 1, 1))
                group.sort(key=lambda entry: (entry[0].back, entry[1]))
                for index, (route, end) in enumerate(group):
                    self.offsets[(id(route), end)] = (index - (count - 1) / 2) * step

    def port(self, node: Node, side: str, offset: float) -> tuple[float, float]:
        cx, cy = self.x(node.x), self.y(node.y)
        if side == "right":
            return cx + node.width / 2, cy - offset
        if side == "left":
            return cx - node.width / 2, cy - offset
        if side == "top":
            return cx + offset, cy + node.height / 2
        return cx + offset, cy - node.height / 2

    def item_box(self, container: str, key: str) -> tuple[float, float, float, float]:
        """Return (left, bottom, right, top) of the item holding ``key``."""
        item_key = self.layout.item_in(container, key)
        if item_key in self.graph.clusters:
            sub = self.graph.clusters[item_key]
            return (self.x(sub.x), self.y(sub.y + sub.height),
                    self.x(sub.x + sub.width), self.y(sub.y))
        node = self.graph.nodes[item_key]
        cx, cy = self.x(node.x), self.y(node.y)
        return (cx - node.width / 2, cy - node.height / 2,
                cx + node.width / 2, cy + node.height / 2)

    def draw_edge(self, route: Routed) -> None:
        edge = route.edge
        source, target = self.graph.nodes[edge.source], self.graph.nodes[edge.target]
        out_side, in_side = self.sides(route)
        start = self.port(source, out_side, self.offsets.get((id(route), "out"), 0.0))
        end = self.port(target, in_side, self.offsets.get((id(route), "in"), 0.0))
        horizontal = self.direction(route.container) == "LR"
        color = ACCENT if edge.style == "thick" else EDGE
        width = 1.5 if edge.style == "thick" else 0.85
        dash = (2.2, 2.0) if edge.style == "dotted" else None
        path = Path(strokeColor=color, strokeWidth=width, fillColor=None,
                    strokeDashArray=dash, strokeLineCap=1)
        path.moveTo(*start)
        if route.back and self.rank_span(route) != 1:
            mid = self.lane_path(path, route, start, end, horizontal)
            final_angle = math.pi / 2 if horizontal else math.pi
            first_angle = -math.pi / 2 if horizontal else 0.0
        else:
            points = self.waypoints(route, start, end, out_side, in_side, horizontal)
            mid = self.smooth(path, points, horizontal)
            (px, py), (qx, qy) = points[-2], points[-1]
            final_angle = math.atan2(qy - py, qx - px)
            if horizontal:
                final_angle = 0.0 if qx >= px else math.pi
            else:
                final_angle = -math.pi / 2 if qy <= py else math.pi / 2
            first_angle = final_angle + math.pi
        self.group.add(path)
        if edge.arrow_end:
            self.arrowhead(end, final_angle, color)
        if edge.arrow_start:
            self.arrowhead(start, first_angle, color)
        if edge.label:
            self.edge_label(edge.label, mid)

    def waypoints(self, route: Routed, start: tuple[float, float],
                  end: tuple[float, float], out_side: str, in_side: str,
                  horizontal: bool) -> list[tuple[float, float]]:
        container = route.container
        box_s = self.item_box(container, route.edge.source)
        box_t = self.item_box(container, route.edge.target)
        points = [start]
        exit_point = {
            "right": (box_s[2], start[1]), "left": (box_s[0], start[1]),
            "bottom": (start[0], box_s[1]), "top": (start[0], box_s[3]),
        }[out_side]
        entry_point = {
            "left": (box_t[0], end[1]), "right": (box_t[2], end[1]),
            "top": (end[0], box_t[3]), "bottom": (end[0], box_t[1]),
        }[in_side]
        if exit_point != start:
            points.append(exit_point)
        items = self.layout.items[container]
        for key in route.dummies:
            ax, ay = items[key].abs
            points.append((self.x(ax), self.y(ay)))
        if entry_point != end:
            points.append(entry_point)
        points.append(end)
        return points

    def smooth(self, path: Path, points: list[tuple[float, float]],
               horizontal: bool) -> tuple[float, float]:
        mids = []
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            straight = (horizontal and abs(y2 - y1) < 2.5) or (
                not horizontal and abs(x2 - x1) < 2.5)
            if straight:
                path.lineTo(x2, y2)
                mids.append(((x1 + x2) / 2, (y1 + y2) / 2, abs(x2 - x1) + abs(y2 - y1)))
                continue
            if horizontal:
                dx = (x2 - x1) / 2
                c1, c2 = (x1 + dx, y1), (x2 - dx, y2)
            else:
                dy = (y2 - y1) / 2
                c1, c2 = (x1, y1 + dy), (x2, y2 - dy)
            path.curveTo(*c1, *c2, x2, y2)
            mids.append(((x1 + x2) / 2, (y1 + y2) / 2, abs(x2 - x1) + abs(y2 - y1)))
        if len(mids) <= 2:
            best = max(mids, key=lambda m: m[2])
        else:
            best = mids[len(mids) // 2]
        return best[0], best[1]

    def lane_path(self, path: Path, route: Routed, start: tuple[float, float],
                  end: tuple[float, float], horizontal: bool) -> tuple[float, float]:
        container = self.graph.clusters[route.container]
        radius = 6.0
        if route.container == ROOT:
            left, bottom = CARD_PAD, CARD_PAD
            right = self.width - CARD_PAD
        else:
            left = self.x(container.x)
            right = self.x(container.x + container.width)
            bottom = self.y(container.y + container.height)
        lanes = self.layout.lanes[route.container]
        if horizontal:
            lane = bottom + 6 + (lanes - 1 - route.lane) * LANE_STEP
            if route.container != ROOT:
                lane += CLUSTER_PAD
            sx, ex = start[0], end[0]
            sign = -1 if ex < sx else 1
            path.lineTo(sx, lane + radius)
            path.curveTo(sx, lane, sx, lane, sx + sign * radius, lane)
            path.lineTo(ex - sign * radius, lane)
            path.curveTo(ex, lane, ex, lane, ex, lane + radius)
            path.lineTo(*end)
            return (sx + ex) / 2, lane
        lane = right - 6 - (lanes - 1 - route.lane) * LANE_STEP
        if route.container != ROOT:
            lane -= CLUSTER_PAD
        widest = max((label_size(r.edge.label)[0] for r in self.layout.routes
                      if r.container == route.container and r.back and r.edge.label),
                     default=0.0)
        lane -= widest / 2
        sy, ey = start[1], end[1]
        sign = 1 if ey > sy else -1
        path.lineTo(lane - radius, sy)
        path.curveTo(lane, sy, lane, sy, lane, sy + sign * radius)
        path.lineTo(lane, ey - sign * radius)
        path.curveTo(lane, ey, lane, ey, lane - radius, ey)
        path.lineTo(*end)
        return lane, (sy + ey) / 2

    def arrowhead(self, tip: tuple[float, float], angle: float,
                  color: colors.Color) -> None:
        x, y = tip
        left, right = angle + math.radians(155), angle - math.radians(155)
        self.group.add(Polygon(
            [x, y, x + ARROW * math.cos(left), y + ARROW * math.sin(left),
             x + ARROW * math.cos(right), y + ARROW * math.sin(right)],
            fillColor=color, strokeColor=None,
        ))

    def edge_label(self, text: str, center: tuple[float, float]) -> None:
        width, height, rows = label_size(text)
        x, y = center
        self.labels.add(Rect(x - width / 2, y - height / 2, width, height, rx=3, ry=3,
                             fillColor=CARD, strokeColor=None))
        top = y + height / 2 - 2.5
        for index, row in enumerate(rows):
            self.labels.add(String(x, top - (index + 1) * LABEL_SIZE * 1.2 + 1.6, row,
                                   fontName=SANS, fontSize=LABEL_SIZE, fillColor=MUTED,
                                   textAnchor="middle"))


def render(source: str, max_width: float) -> Drawing:
    """Parse ``source`` and return a drawing no wider than ``max_width``.

    Labels are wrapped tighter until the diagram fits; only then is it
    scaled down, so that text stays as large as possible.
    """
    horizontal = parse(source).direction == "LR"
    base = 92.0 if horizontal else 210.0
    for factor in (1.0, 0.86, 0.74, 0.64):
        graph = parse(source)
        layout = Layout(graph)
        width, height = layout.run((graph.wrap or base) * factor)
        renderer = Renderer(graph, layout, width, height)
        if renderer.width <= max_width:
            break
    content = renderer.draw()
    scale = min(1.0, max_width / renderer.width)
    drawing = Drawing(max_width, renderer.height * scale)
    offset = (max_width - renderer.width * scale) / 2
    content.transform = (scale, 0, 0, scale, offset, 0)
    drawing.add(content)
    return drawing
