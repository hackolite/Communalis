"""Vector illustrations for « Penser l'Espace, Déployer le Réel ».

Every illustration is a reportlab ``Drawing`` built on the same visual
identity as the author's RAG book: a night-blue panel, a faint hexagonal
grid (H3-like), luminous white nodes and amber highlights. Drawings are
embedded as vectors in the PDF and can be exported to SVG for the README.
The cover has its own identity (warm paper, contour lines, sensor rings and
converging witnesses) so that it is not mistaken for the RAG book.

Colours are blended by hand over the navy background instead of relying on
opacity, so that the PDF and SVG renderings stay identical.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from pathlib import Path

from reportlab.graphics.shapes import (
    Circle,
    Drawing,
    Group,
    Line,
    Path as ShapePath,
    Polygon,
    Rect,
    String,
)
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth

NAVY = colors.HexColor("#0f2a3d")
NODE = colors.HexColor("#163a52")
NODE_DARK = colors.HexColor("#12324a")
GRID = colors.HexColor("#2f5a78")
BLUE = colors.HexColor("#2f6f9f")
SKY = colors.HexColor("#8fb3cc")
MIST = colors.HexColor("#b9c9d4")
AMBER = colors.HexColor("#e8a33d")
LEAF = colors.HexColor("#6fbf8e")
WHITE = colors.white

SANS = "Book-Sans"
SANS_BOLD = "Book-SansBold"
DEFAULT_WIDTH = 482.0

Point = tuple[float, float]


def mix(color: colors.Color, alpha: float, base: colors.Color = NAVY) -> colors.Color:
    """Blend ``color`` over ``base`` with the given opacity."""
    return colors.Color(
        base.red + (color.red - base.red) * alpha,
        base.green + (color.green - base.green) * alpha,
        base.blue + (color.blue - base.blue) * alpha,
    )


class Figure:
    """A navy panel with drawing helpers, laid out in a fixed design space."""

    def __init__(self, height: float, width: float = DEFAULT_WIDTH,
                 grid: bool = True, seed: int = 7) -> None:
        self.width = width
        self.height = height
        self.drawing = Drawing(width, height)
        self.rng = random.Random(seed)
        self.drawing.add(Rect(0, 0, width, height, rx=6, ry=6,
                              fillColor=NAVY, strokeColor=None))
        if grid:
            self.hex_grid()

    # Background -----------------------------------------------------------

    def hex_grid(self, radius: float = 13.0) -> None:
        col_step, row_step = 1.5 * radius, math.sqrt(3) * radius
        edge = mix(GRID, 0.45)
        speck = mix(BLUE, 0.22)
        for col in range(int(self.width / col_step) + 2):
            for row in range(int(self.height / row_step) + 2):
                cx = col * col_step
                cy = row * row_step + (row_step / 2 if col % 2 else 0)
                if not (radius < cx < self.width - radius
                        and radius < cy < self.height - radius):
                    continue
                fill = speck if self.rng.random() < 0.06 else None
                self.drawing.add(Polygon(
                    hexagon_points(cx, cy, radius * 0.94),
                    fillColor=fill, strokeColor=edge, strokeWidth=0.35,
                ))

    def stars(self, count: int = 26, box: tuple[float, float, float, float] | None = None
              ) -> None:
        x0, y0, x1, y1 = box or (8, 8, self.width - 8, self.height - 8)
        for index in range(count):
            x, y = self.rng.uniform(x0, x1), self.rng.uniform(y0, y1)
            colour, radius = (mix(WHITE, 0.7), 0.9) if index % 3 else (mix(SKY, 0.7), 0.7)
            self.drawing.add(Circle(x, y, radius, fillColor=colour, strokeColor=None))

    # Text -------------------------------------------------------------------

    def text(self, x: float, y: float, value: str, size: float = 8.0,
             color: colors.Color = WHITE, bold: bool = False,
             anchor: str = "middle") -> None:
        self.drawing.add(String(x, y, value, fontName=SANS_BOLD if bold else SANS,
                                fontSize=size, fillColor=color, textAnchor=anchor))

    def lines(self, x: float, y: float, values: Sequence[str], size: float = 7.0,
              color: colors.Color = MIST, bold: bool = False, anchor: str = "middle",
              leading: float | None = None) -> None:
        step = leading or size * 1.25
        for index, value in enumerate(values):
            self.text(x, y - index * step, value, size, color, bold, anchor)

    def title(self, value: str, kicker: str = "") -> None:
        if kicker:
            self.text(16, self.height - 18, kicker.upper(), 6.5, AMBER, True, "start")
        self.text(16, self.height - (31 if kicker else 20), value, 10.5, WHITE, True,
                  "start")

    def note(self, value: str) -> None:
        self.text(self.width - 14, 9, value, 6.2, mix(MIST, 0.75), False, "end")

    # Shapes -----------------------------------------------------------------

    def box(self, x: float, y: float, w: float, h: float, title: str = "",
            lines: Sequence[str] = (), accent: bool = False,
            fill: colors.Color | None = None, size: float = 8.0,
            stroke: colors.Color | None = None) -> None:
        """A rounded node centred on (x, y)."""
        edge = stroke or (AMBER if accent else BLUE)
        self.drawing.add(Rect(x - w / 2, y - h / 2, w, h, rx=5, ry=5,
                              fillColor=fill or NODE, strokeColor=edge,
                              strokeWidth=1.1 if accent else 0.8))
        total = (size * 1.25 if title else 0) + len(lines) * 7.6
        top = y + total / 2 - size * 0.85
        if title:
            self.text(x, top, title, size, AMBER if accent else WHITE, True)
            top -= size * 1.25 + 0.5
        for index, value in enumerate(lines):
            self.text(x, top - index * 7.6, value, 6.4, MIST)

    def hexnode(self, x: float, y: float, r: float, title: str = "",
                sub: str = "", accent: bool = False,
                fill: colors.Color | None = None) -> None:
        edge = AMBER if accent else BLUE
        self.drawing.add(Polygon(hexagon_points(x, y, r, pointy=True),
                                 fillColor=fill or (mix(AMBER, 0.18) if accent else NODE),
                                 strokeColor=edge, strokeWidth=1.1 if accent else 0.8))
        if title:
            offset = 3 if sub else -3
            self.text(x, y + offset - 0.5, title, min(8.0, r / 3.2),
                      AMBER if accent else WHITE, True)
        if sub:
            self.text(x, y - 8, sub, 6.0, MIST)

    def dot(self, x: float, y: float, r: float = 2.4, color: colors.Color = WHITE,
            glow: bool = False) -> None:
        if glow:
            self.drawing.add(Circle(x, y, r * 3.2, fillColor=mix(color, 0.14),
                                    strokeColor=None))
            self.drawing.add(Circle(x, y, r * 1.9, fillColor=mix(color, 0.3),
                                    strokeColor=None))
        self.drawing.add(Circle(x, y, r, fillColor=color, strokeColor=None))

    def ring(self, x: float, y: float, r: float, color: colors.Color = AMBER,
             width: float = 0.8, dash: Sequence[float] | None = None) -> None:
        self.drawing.add(Circle(x, y, r, fillColor=None, strokeColor=color,
                                strokeWidth=width, strokeDashArray=dash))

    def line(self, points: Sequence[Point], color: colors.Color = SKY,
             width: float = 1.0, dash: Sequence[float] | None = None) -> None:
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            self.drawing.add(Line(x1, y1, x2, y2, strokeColor=color,
                                  strokeWidth=width, strokeDashArray=dash))

    def arrow(self, x1: float, y1: float, x2: float, y2: float,
              color: colors.Color = SKY, width: float = 1.0,
              dash: Sequence[float] | None = None, head: float = 5.0) -> None:
        self.drawing.add(Line(x1, y1, x2, y2, strokeColor=color,
                              strokeWidth=width, strokeDashArray=dash))
        self.head(x2, y2, math.atan2(y2 - y1, x2 - x1), color, head)

    def head(self, x: float, y: float, angle: float, color: colors.Color,
             size: float = 5.0) -> None:
        left = angle + math.radians(152)
        right = angle - math.radians(152)
        self.drawing.add(Polygon(
            [x, y,
             x + size * math.cos(left), y + size * math.sin(left),
             x + size * math.cos(right), y + size * math.sin(right)],
            fillColor=color, strokeColor=None,
        ))

    def curve(self, start: Point, c1: Point, c2: Point, end: Point,
              color: colors.Color = AMBER, width: float = 1.1,
              dash: Sequence[float] | None = None, arrow: bool = True) -> None:
        path = ShapePath(strokeColor=color, strokeWidth=width, fillColor=None,
                         strokeDashArray=dash)
        path.moveTo(*start)
        path.curveTo(*c1, *c2, *end)
        self.drawing.add(path)
        if arrow:
            self.head(*end, math.atan2(end[1] - c2[1], end[0] - c2[0]), color)

    def arc(self, x: float, y: float, r: float, start: float, end: float,
            color: colors.Color = AMBER, width: float = 1.2,
            dash: Sequence[float] | None = None, arrow: bool = False,
            steps: int = 48) -> None:
        points = [
            (x + r * math.cos(math.radians(start + (end - start) * k / steps)),
             y + r * math.sin(math.radians(start + (end - start) * k / steps)))
            for k in range(steps + 1)
        ]
        self.line(points, color, width, dash)
        if arrow:
            (px, py), (qx, qy) = points[-2], points[-1]
            self.head(qx, qy, math.atan2(qy - py, qx - px), color)

    def pill(self, x: float, y: float, value: str, color: colors.Color = AMBER,
             size: float = 6.4, fill: colors.Color | None = None) -> None:
        w = stringWidth(value, SANS_BOLD, size) + 12
        self.drawing.add(Rect(x - w / 2, y - 6, w, 12, rx=6, ry=6,
                              fillColor=fill or mix(color, 0.16),
                              strokeColor=color, strokeWidth=0.7))
        self.text(x, y - 2.2, value, size, color, True)

    def icon(self, kind: str, x: float, y: float, s: float = 10.0,
             color: colors.Color = AMBER) -> None:
        ICONS[kind](self, x, y, s, color)

    def build(self) -> Drawing:
        return self.drawing


def hexagon_points(cx: float, cy: float, r: float, pointy: bool = False
                   ) -> list[float]:
    offset = 30 if pointy else 0
    points: list[float] = []
    for k in range(6):
        angle = math.radians(60 * k + offset)
        points.extend([cx + r * math.cos(angle), cy + r * math.sin(angle)])
    return points


# Icons ------------------------------------------------------------------------


def icon_energy(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.drawing.add(Circle(x, y, s * 0.38, fillColor=c, strokeColor=None))
    for k in range(8):
        a = math.radians(45 * k)
        f.drawing.add(Line(x + s * 0.55 * math.cos(a), y + s * 0.55 * math.sin(a),
                           x + s * 0.85 * math.cos(a), y + s * 0.85 * math.sin(a),
                           strokeColor=c, strokeWidth=1.1))


def icon_sensor(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.dot(x - s * 0.5, y, s * 0.18, c)
    for k, r in enumerate((0.45, 0.8, 1.15)):
        f.arc(x - s * 0.5, y, s * r, -40, 40, mix(c, 1 - k * 0.25), 1.0)


def icon_radio(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.line([(x, y - s * 0.8), (x, y + s * 0.1)], c, 1.2)
    f.dot(x, y + s * 0.15, s * 0.14, c)
    for r in (0.45, 0.8):
        f.arc(x, y + s * 0.15, s * r, 35, 145, c, 1.0)


def icon_model(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    layers = [(-0.7, (-0.5, 0.5)), (0.0, (-0.7, 0.0, 0.7)), (0.7, (0.0,))]
    points = [[(x + lx * s, y + ly * s) for ly in ys] for lx, ys in layers]
    for left, right in zip(points, points[1:]):
        for a in left:
            for b in right:
                f.line([a, b], mix(c, 0.55), 0.6)
    for layer in points:
        for px, py in layer:
            f.dot(px, py, s * 0.13, c)


def icon_trigger(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.drawing.add(Polygon(
        [x + 0.15 * s, y + 0.9 * s, x - 0.45 * s, y - 0.05 * s, x - 0.02 * s,
         y - 0.05 * s, x - 0.2 * s, y - 0.9 * s, x + 0.45 * s, y + 0.15 * s,
         x + 0.02 * s, y + 0.15 * s],
        fillColor=c, strokeColor=None,
    ))


def icon_action(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.dot(x, y + s * 0.15, s * 0.42, c, glow=True)
    f.drawing.add(Rect(x - s * 0.22, y - s * 0.75, s * 0.44, s * 0.35,
                       fillColor=mix(c, 0.6), strokeColor=None))


def icon_person(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.dot(x, y + s * 0.45, s * 0.26, c)
    path = ShapePath(fillColor=c, strokeColor=None)
    path.moveTo(x - s * 0.5, y - s * 0.6)
    path.curveTo(x - s * 0.5, y + s * 0.15, x + s * 0.5, y + s * 0.15,
                 x + s * 0.5, y - s * 0.6)
    path.closePath()
    f.drawing.add(path)


def icon_database(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    for k in range(3):
        f.drawing.add(Rect(x - s * 0.55, y - s * 0.8 + k * s * 0.55, s * 1.1, s * 0.42,
                           rx=s * 0.2, ry=s * 0.2, fillColor=mix(c, 0.35 + 0.2 * k),
                           strokeColor=c, strokeWidth=0.6))


def icon_leaf(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    path = ShapePath(fillColor=c, strokeColor=None)
    path.moveTo(x - s * 0.6, y - s * 0.6)
    path.curveTo(x - s * 0.6, y + s * 0.6, x + s * 0.2, y + s * 0.8, x + s * 0.7, y + s * 0.7)
    path.curveTo(x + s * 0.6, y + s * 0.1, x + s * 0.2, y - s * 0.6, x - s * 0.6, y - s * 0.6)
    path.closePath()
    f.drawing.add(path)
    f.line([(x - s * 0.6, y - s * 0.6), (x + s * 0.4, y + s * 0.4)], NAVY, 0.7)


def icon_pin(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    path = ShapePath(fillColor=c, strokeColor=None)
    path.moveTo(x, y - s * 0.9)
    path.curveTo(x - s * 0.9, y + s * 0.1, x - s * 0.5, y + s * 0.8, x, y + s * 0.8)
    path.curveTo(x + s * 0.5, y + s * 0.8, x + s * 0.9, y + s * 0.1, x, y - s * 0.9)
    path.closePath()
    f.drawing.add(path)
    f.dot(x, y + s * 0.25, s * 0.22, NAVY)


def icon_shield(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    path = ShapePath(fillColor=mix(c, 0.35), strokeColor=c, strokeWidth=1)
    path.moveTo(x, y + s * 0.85)
    path.lineTo(x + s * 0.7, y + s * 0.55)
    path.curveTo(x + s * 0.7, y - s * 0.2, x + s * 0.3, y - s * 0.65, x, y - s * 0.85)
    path.curveTo(x - s * 0.3, y - s * 0.65, x - s * 0.7, y - s * 0.2, x - s * 0.7,
                 y + s * 0.55)
    path.closePath()
    f.drawing.add(path)


def icon_tool(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.line([(x - s * 0.6, y - s * 0.6), (x + s * 0.35, y + s * 0.35)], c, 2.2)
    f.ring(x + s * 0.45, y + s * 0.45, s * 0.3, c, 1.6)


def icon_text(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.drawing.add(Rect(x - s * 0.6, y - s * 0.8, s * 1.2, s * 1.6, rx=s * 0.12,
                       ry=s * 0.12, fillColor=mix(c, 0.25), strokeColor=c,
                       strokeWidth=0.8))
    for k, length in enumerate((0.8, 0.8, 0.55)):
        row = y + s * 0.4 - k * s * 0.4
        f.line([(x - s * 0.4, row), (x - s * 0.4 + s * length, row)], c, 0.9)


def icon_image(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    f.drawing.add(Rect(x - s * 0.8, y - s * 0.6, s * 1.6, s * 1.2, rx=s * 0.12,
                       ry=s * 0.12, fillColor=mix(c, 0.25), strokeColor=c,
                       strokeWidth=0.8))
    f.drawing.add(Polygon(
        [x - s * 0.65, y - s * 0.45, x - s * 0.15, y + s * 0.2, x + s * 0.15,
         y - s * 0.1, x + s * 0.35, y + s * 0.1, x + s * 0.65, y - s * 0.45],
        fillColor=c, strokeColor=None,
    ))
    f.dot(x + s * 0.4, y + s * 0.3, s * 0.13, c)


def icon_sound(f: Figure, x: float, y: float, s: float, c: colors.Color) -> None:
    for k, height in enumerate((0.3, 0.7, 1.0, 0.55, 0.85, 0.4, 0.2)):
        bx = x - s * 0.75 + k * s * 0.25
        f.line([(bx, y - s * 0.8 * height), (bx, y + s * 0.8 * height)], c, 1.3)


ICONS: dict[str, Callable[[Figure, float, float, float, colors.Color], None]] = {
    "energie": icon_energy,
    "capteur": icon_sensor,
    "transmission": icon_radio,
    "modele": icon_model,
    "trigger": icon_trigger,
    "action": icon_action,
    "personne": icon_person,
    "base": icon_database,
    "feuille": icon_leaf,
    "lieu": icon_pin,
    "bouclier": icon_shield,
    "outil": icon_tool,
    "texte": icon_text,
    "image": icon_image,
    "son": icon_sound,
}

LOOP = (
    ("energie", "ÉNERGIE", ("autonomie", "solaire", "sobriété")),
    ("capteur", "CAPTEUR", ("physique", "environnement", "audio, visuel")),
    ("transmission", "TRANSMISSION", ("bus local", "radio, réseau", "push")),
    ("modele", "MODÈLE", ("filtrage", "détection", "prévision")),
    ("trigger", "TRIGGER", ("seuils", "événements", "fenêtres")),
    ("action", "ACTION", ("alerte", "notification", "actuation")),
)


# Illustrations ----------------------------------------------------------------


def fig_trois_cultures() -> Drawing:
    f = Figure(250)
    f.title("Trois cultures, une seule table", "Positionnement")
    centres = [(170, 128, "DESIGN THINKING", ("ancrage humain", "usages, empathie")),
               (312, 128, "INGÉNIERIE SYSTÈME", ("contraintes physiques", "flux, interfaces")),
               (241, 62, "DÉPLOIEMENT FRUGAL", ("prototype rapide", "sans cloud lourd"))]
    tints = (SKY, BLUE, AMBER)
    for (x, y, _, _), tint in zip(centres, tints):
        f.drawing.add(Circle(x, y, 74, fillColor=mix(tint, 0.13), strokeColor=tint,
                             strokeWidth=0.9))
    labels = [(118, 160), (364, 160), (241, 24)]
    for (_, _, name, sub), (lx, ly), tint in zip(centres, labels, tints):
        f.text(lx, ly, name, 7.4, WHITE, True)
        f.lines(lx, ly - 10, sub, 6.4, mix(tint, 0.9, WHITE) if tint is AMBER else MIST)
    f.hexnode(241, 106, 25, "SPATIAL", "intelligence", accent=True)
    f.stars(18, (330, 30, 470, 210))
    f.note("Le recouvrement des trois cercles est le terrain de la méthode")
    return f.build()


def fig_boucle_terrain() -> Drawing:
    f = Figure(210)
    f.title("La boucle terrain : un réflexe et une mémoire", "Chaîne physique et logique")
    xs = [52 + k * 75.6 for k in range(6)]
    y = 112
    for k, (x, (kind, name, sub)) in enumerate(zip(xs, LOOP)):
        f.box(x, y, 64, 74, fill=NODE)
        f.icon(kind, x, y + 20, 10, AMBER)
        f.text(x, y - 2, name, 7.0 if len(name) < 10 else 6.2, WHITE, True)
        f.lines(x, y - 14, sub, 5.9)
        if k < 5:
            f.arrow(x + 33, y, xs[k + 1] - 34, y, AMBER, 1.1, head=4.5)
    f.curve((xs[5], y - 38), (xs[5], 30), (xs[0], 30), (xs[0], y - 40), SKY, 1.0,
            dash=(3, 2))
    f.pill(241, 38, "effet observé sur le lieu → nouvelles mesures", SKY)
    f.stars(10, (20, 160, 460, 180))
    return f.build()


def fig_double_boucle() -> Drawing:
    f = Figure(260)
    f.title("Deux temporalités, deux boucles", "Chaud et froid")
    f.ring(140, 120, 62, AMBER, 1.0)
    f.arc(140, 120, 62, 100, 430, AMBER, 2.0, arrow=True)
    f.text(140, 132, "BOUCLE CHAUDE", 8.5, AMBER, True)
    f.lines(140, 118, ("secondes – minutes", "sur le lieu", "sans réseau distant"), 6.6)
    for k, (label, angle) in enumerate((("donnée chaude", 150), ("trigger", 30),
                                        ("action chaude", 270))):
        a = math.radians(angle)
        px, py = 140 + 62 * math.cos(a), 120 + 62 * math.sin(a)
        f.dot(px, py, 3, AMBER, glow=True)
        f.text(px + (0 if k == 2 else (-6 if k == 0 else 6)),
               py + (-14 if k == 2 else 8), label, 6.8, WHITE, True,
               "middle" if k == 2 else ("end" if k == 0 else "start"))
    f.ring(345, 126, 92, SKY, 1.0, dash=(4, 3))
    f.arc(345, 126, 92, 200, 520, SKY, 1.6, dash=(4, 3), arrow=True)
    f.text(345, 140, "BOUCLE FROIDE", 8.5, SKY, True)
    f.lines(345, 126, ("semaines – saisons", "à l'échelle du territoire",
                       "décision humaine tracée"), 6.6)
    for label, angle in (("base structurée", 205), ("analyse spatiale", 90),
                         ("action froide", 335)):
        a = math.radians(angle)
        px, py = 345 + 92 * math.cos(a), 126 + 92 * math.sin(a)
        f.dot(px, py, 3, SKY, glow=True)
        f.text(px, py + (8 if angle == 90 else -13), label, 6.8, WHITE, True)
    f.curve((196, 146), (225, 175), (240, 175), (262, 160), SKY, 1.0)
    f.text(228, 184, "historique", 6.2, MIST)
    f.curve((262, 92), (240, 70), (220, 70), (198, 92), AMBER, 1.0)
    f.text(230, 60, "seuils révisés", 6.2, AMBER)
    f.note("La boucle froide gouverne les seuils de la boucle chaude")
    return f.build()


def fig_horloges() -> Drawing:
    f = Figure(150)
    f.title("Une échelle de temps pour chaque décision", "Rythmes")
    marks = ["ms", "s", "min", "h", "jour", "semaine", "saison", "année"]
    x0, x1, y = 40, 450, 72
    step = (x1 - x0) / (len(marks) - 1)
    f.drawing.add(Rect(x0 - 8, y - 16, step * 3.4, 32, rx=8, ry=8,
                       fillColor=mix(AMBER, 0.16), strokeColor=AMBER, strokeWidth=0.6))
    f.drawing.add(Rect(x0 + step * 3.6, y - 16, step * 3.75, 32, rx=8, ry=8,
                       fillColor=mix(SKY, 0.12), strokeColor=SKY, strokeWidth=0.6,
                       strokeDashArray=(3, 2)))
    f.line([(x0, y), (x1, y)], MIST, 0.8)
    for k, mark in enumerate(marks):
        x = x0 + k * step
        f.dot(x, y, 2.6, WHITE)
        f.text(x, y - 28, mark, 7, WHITE, True)
    f.text(x0 + step * 1.3, y + 24, "boucle chaude : réflexe sur le lieu", 7, AMBER, True)
    f.text(x0 + step * 5.5, y + 24, "boucle froide : mémoire et gouvernance", 7, SKY, True)
    f.note("Échelle logarithmique, indicative")
    return f.build()


def fig_matrice_metiers() -> Drawing:
    f = Figure(270)
    f.title("Six maillons × trois métiers", "Matrice transversale")
    cols = ("ÉLECTRONIQUE", "SOFTWARE", "DESIGN")
    hues = (AMBER, SKY, LEAF)
    x0, y0, cw, rh = 140, 205, 104, 29
    for k, (name, hue) in enumerate(zip(cols, hues)):
        f.text(x0 + cw * k + cw / 2, y0 + 12, name, 7.4, hue, True)
    rng = random.Random(3)
    for r, (kind, name, _) in enumerate(LOOP):
        y = y0 - r * rh - 14
        f.icon(kind, 34, y, 6.5, AMBER)
        f.text(52, y - 2.5, name, 7, WHITE, True, "start")
        for k, hue in enumerate(hues):
            x = x0 + cw * k + cw / 2
            filled = rng.random()
            fill = mix(hue, 0.12 + 0.28 * filled)
            contested = (r, k) in {(1, 2), (4, 1)}
            f.drawing.add(Rect(x - cw / 2 + 3, y - rh / 2 + 3, cw - 6, rh - 6, rx=4,
                               ry=4, fillColor=fill,
                               strokeColor=AMBER if contested else mix(hue, 0.5),
                               strokeWidth=1.3 if contested else 0.5,
                               strokeDashArray=(3, 2) if contested else None))
            if contested:
                f.text(x, y - 2.5, "case contestée → arbitrage", 6.2, AMBER, True)
    f.note("Une case vide : un métier n'a pas encore pris position")
    return f.build()


def fig_matrice_morphologique() -> Drawing:
    f = Figure(250)
    f.title("Combiner les options, tracer un chemin", "Matrice morphologique (Zwicky)")
    options = [
        ("Énergie", ("secteur", "solaire + batterie", "pile remplaçable", "récupération")),
        ("Capteur", ("température", "qualité de l'air", "présence", "bruit")),
        ("Transmission", ("bus filaire", "LoRa", "Wi-Fi local", "cellulaire")),
        ("Modèle", ("seuil simple", "moyenne glissante", "détection", "prévision")),
        ("Trigger", ("seuil + hystérésis", "persistance", "combinaison", "fenêtre")),
        ("Action", ("voyant", "affichage", "notification", "ventilation")),
    ]
    frugal = (1, 1, 1, 1, 0, 0)
    rich = (0, 1, 2, 3, 2, 2)
    x0, cw, y0, rh = 110, 90, 196, 28
    path_a = [(x0 + frugal[r] * cw, y0 - r * rh) for r in range(len(options))]
    path_b = [(x0 + rich[r] * cw, y0 - r * rh) for r in range(len(options))]
    f.line(path_b, mix(SKY, 0.8), 1.0, dash=(3, 2))
    f.line(path_a, AMBER, 1.6)
    for r, (name, opts) in enumerate(options):
        y = y0 - r * rh
        f.text(18, y - 2.5, name, 7.2, WHITE, True, "start")
        for k, opt in enumerate(opts):
            x = x0 + k * cw
            chosen = k == frugal[r]
            f.drawing.add(Rect(x - 40, y - 10, 80, 20, rx=10, ry=10,
                               fillColor=mix(AMBER, 0.25) if chosen else NODE,
                               strokeColor=AMBER if chosen else mix(BLUE, 0.8),
                               strokeWidth=0.8))
            f.text(x, y - 2.3, opt, 6.3, AMBER if chosen else MIST, chosen)
    f.pill(300, 22, "chemin frugal", AMBER)
    f.pill(400, 22, "chemin de gouvernance", SKY)
    return f.build()


def fig_cinq_questions() -> Drawing:
    f = Figure(250)
    f.title("Cinq questions avant de réserver la salle", "Concevoir l'atelier")
    cx, cy = 241, 112
    f.hexnode(cx, cy, 36, "SITUATION", "vécue", accent=True)
    questions = [("QUOI", "la question de service"), ("POURQUOI", "ce qui doit changer"),
                 ("COMMENT", "cartes, matrices, maquette"),
                 ("OÙ", "sur le lieu ou tout près"), ("QUAND", "avant une décision")]
    for k, (name, sub) in enumerate(questions):
        a = math.radians(90 + 72 * k)
        x, y = cx + 150 * math.cos(a) * 1.05, cy + 82 * math.sin(a)
        f.line([(cx + 40 * math.cos(a), cy + 40 * math.sin(a)), (x, y)], mix(AMBER, 0.6),
               0.8, dash=(2, 2))
        f.box(x, y, 118, 34, name, (sub,), size=7.6)
    return f.build()


def fig_salle_atelier() -> Drawing:
    f = Figure(270)
    f.title("Une salle d'atelier vue de dessus", "Espace")
    f.drawing.add(Rect(30, 26, 422, 206, rx=4, ry=4, fillColor=NODE_DARK,
                       strokeColor=MIST, strokeWidth=1.2))
    murals = [("Boucle terrain", 90), ("Matrice des métiers", 205),
              ("Chaud / froid", 320), ("Morphologique", 410)]
    for name, x in murals:
        f.drawing.add(Rect(x - 42, 222, 84, 8, fillColor=AMBER, strokeColor=None))
        f.text(x, 212, name, 6.4, AMBER, True)
    for k, (name, hue) in enumerate((("Électronique", AMBER), ("Software", SKY),
                                     ("Design", LEAF))):
        x = 105 + k * 110
        f.drawing.add(Rect(x - 40, 110, 80, 48, rx=6, ry=6, fillColor=mix(hue, 0.2),
                           strokeColor=hue, strokeWidth=0.8))
        f.text(x, 131, name, 7, WHITE, True)
        for dx, dy in ((-50, 134), (50, 134), (0, 170), (0, 98)):
            f.icon("personne", x + dx * 0.95, dy, 5.5, mix(hue, 0.8))
    f.drawing.add(Rect(370, 46, 70, 84, rx=6, ry=6, fillColor=mix(AMBER, 0.12),
                       strokeColor=AMBER, strokeWidth=0.8, strokeDashArray=(3, 2)))
    f.lines(405, 98, ("Zone", "prototype"), 7, AMBER, True)
    f.icon("action", 405, 66, 7, AMBER)
    f.drawing.add(Rect(60, 40, 120, 30, rx=5, ry=5, fillColor=NODE, strokeColor=BLUE))
    f.text(120, 52, "Table des cartes", 6.8, WHITE, True)
    f.drawing.add(Rect(210, 40, 130, 30, rx=5, ry=5, fillColor=NODE, strokeColor=BLUE))
    f.text(275, 52, "Plan du lieu, photos", 6.8, WHITE, True)
    f.note("Une fenêtre sur le lieu vaut mieux qu'un vidéoprojecteur")
    return f.build()


def fig_sequence_atelier() -> Drawing:
    f = Figure(200)
    f.title("Trois mouvements, trois portes", "Animer")
    moves = [("ANCRER", ("visite, récit", "situation vécue")),
             ("COMPOSER", ("cartes, boucle", "matrices, chaud/froid")),
             ("DÉCIDER", ("chemins comparés", "décision écrite"))]
    xs = (95, 241, 387)
    for k, (x, (name, sub)) in enumerate(zip(xs, moves)):
        f.box(x, 100, 112, 62, name, sub, size=8.4)
        gx = x + 73
        if k < 3:
            f.hexnode(gx, 100, 15, str(k + 1), accent=True)
            f.text(gx, 74, "porte", 6.2, AMBER, True)
        if k < 2:
            f.arrow(gx + 16, 100, xs[k + 1] - 57, 100, AMBER, 1.0, head=4)
    f.curve((387, 68), (380, 30), (110, 30), (95, 68), SKY, 0.9, dash=(3, 2))
    f.pill(241, 32, "on peut revenir en arrière : c'est un succès, pas un échec", SKY)
    return f.build()


def fig_cartes() -> Drawing:
    f = Figure(220)
    f.title("Le jeu de cartes de maillon", "Matériel d'atelier")
    cards = [(*item[:2], AMBER) for item in LOOP] + [
        ("bouclier", "CONTRAINTE", SKY), ("personne", "PERSONNE", LEAF)]
    n = len(cards)
    for k, (kind, name, hue) in enumerate(cards):
        a = math.radians(4 if k % 2 else -4)
        cx, cy = 241 + (k - (n - 1) / 2) * 57, 102 + (4 if k % 2 else 0)
        group = Group()
        w, h = 52, 82
        group.add(Rect(-w / 2, -h / 2, w, h, rx=5, ry=5, fillColor=NODE,
                       strokeColor=hue, strokeWidth=1))
        group.add(Rect(-w / 2, h / 2 - 14, w, 14, rx=5, ry=5, fillColor=mix(hue, 0.35),
                       strokeColor=None))
        group.add(String(0, h / 2 - 10, name, fontName=SANS_BOLD,
                         fontSize=5.2 if len(name) > 9 else 6.2, fillColor=WHITE,
                         textAnchor="middle"))
        group.add(String(0, -h / 2 + 8, "verso : questions", fontName=SANS,
                         fontSize=4.8, fillColor=MIST, textAnchor="middle"))
        group.transform = (math.cos(-a), math.sin(-a), -math.sin(-a), math.cos(-a), cx, cy)
        f.drawing.add(group)
        icon = Figure.__new__(Figure)
        icon.drawing, icon.rng = Group(), random.Random(0)
        ICONS[kind](icon, 0, 4, 9, hue)
        icon.drawing.transform = group.transform
        f.drawing.add(icon.drawing)
    f.note("Filiation : Tiles IoT Inventor Toolkit, IoT Design Kit")
    return f.build()


def fig_entonnoir() -> Drawing:
    f = Figure(230)
    f.title("De l'atelier au déploiement : resserrer sans se fermer", "Passage au prototype")
    stages = [("idées et situations", 400), ("chemins morphologiques", 330),
              ("prototype de boucle", 250), ("premier nœud", 170), ("réseau de nœuds", 250)]
    y = 172
    for k, (name, w) in enumerate(stages):
        accent = k == 3
        fill = mix(AMBER, 0.12 + 0.07 * k) if k < 4 else mix(SKY, 0.2)
        f.drawing.add(Rect(241 - w / 2, y - 13, w, 26, rx=13, ry=13, fillColor=fill,
                           strokeColor=AMBER if k < 4 else SKY,
                           strokeWidth=1.2 if accent else 0.6))
        f.text(241, y - 3, name, 7.6, WHITE, True)
        if k < 4:
            f.arrow(241, y - 14, 241, y - 22, AMBER, 0.9, head=3.5)
        y -= 34
    for k in range(3):
        f.text(22, 152 - k * 34, f"porte {k + 1}", 6.6, AMBER, True, "start")
    f.lines(430, 70, ("montée en", "nombre"), 6.6, SKY, True, anchor="middle")
    return f.build()


def fig_tests_boucle() -> Drawing:
    f = Figure(180)
    f.title("Quatre tests avant de poser le premier nœud", "Preuve de boucle")
    tests = [("energie", "L'énergie tient", "bilan mesuré sur", "jours défavorables"),
             ("capteur", "La mesure est juste", "comparée à une", "référence"),
             ("trigger", "Le trigger est juste", "ni battement ni", "silence"),
             ("action", "L'action est vue", "effet observé", "par une personne")]
    for k, (kind, name, a, b) in enumerate(tests):
        x = 66 + k * 116
        f.box(x, 88, 100, 92, fill=NODE)
        f.icon(kind, x, 112, 10, AMBER)
        f.text(x, 88, name, 7.4, WHITE, True)
        f.lines(x, 74, (a, b), 6.4)
        f.dot(x, 50, 6, mix(LEAF, 0.8))
        f.line([(x - 3, 50), (x - 0.5, 47.5), (x + 3.5, 52.5)], NAVY, 1.4)
    return f.build()


def fig_energie() -> Drawing:
    f = Figure(250)
    f.title("Le bilan énergétique d'un nœud sur 24 heures", "Énergie")
    x0, x1, y0, y1 = 50, 450, 50, 190
    f.line([(x0, y0), (x1, y0)], MIST, 0.8)
    f.line([(x0, y0), (x0, y1)], MIST, 0.8)
    for h in range(0, 25, 6):
        x = x0 + (x1 - x0) * h / 24
        f.text(x, y0 - 12, f"{h} h", 6.4, MIST)
    sun = [(x0 + (x1 - x0) * k / 96,
            y0 + max(0.0, math.sin(math.pi * (k / 96 * 24 - 6.5) / 13)) * 120)
           for k in range(97)]
    path = ShapePath(fillColor=mix(AMBER, 0.22), strokeColor=AMBER, strokeWidth=1.3)
    path.moveTo(x0, y0)
    for x, y in sun:
        path.lineTo(x, y)
    path.lineTo(x1, y0)
    path.closePath()
    f.drawing.add(path)
    for k in range(48):
        x = x0 + (x1 - x0) * (k + 0.5) / 48
        tall = k % 6 == 0
        f.line([(x, y0), (x, y0 + (34 if tall else 10))], SKY if tall else mix(SKY, 0.6),
               1.6 if tall else 1.0)
    battery = [(x0 + (x1 - x0) * k / 96,
                y0 + 60 + 40 * math.tanh((k - 30) / 14) - 0.4 * max(0, k - 70))
               for k in range(97)]
    f.line(battery, WHITE, 1.2, dash=(3, 2))
    f.pill(150, 205, "production solaire", AMBER)
    f.pill(265, 205, "réveils : mesure + radio", SKY)
    f.pill(380, 205, "état de charge", WHITE, fill=NODE)
    f.note("Profil illustratif : à remplacer par le bilan mesuré du site")
    return f.build()


def fig_veille() -> Drawing:
    f = Figure(200)
    f.title("La sobriété : dormir beaucoup, se réveiller juste", "Cycle de service")
    x0, x1, base = 40, 450, 60
    f.line([(x0, base), (x1, base)], MIST, 0.8)
    x = x0
    labels = False
    while x < x1 - 40:
        f.line([(x, base), (x + 46, base)], mix(SKY, 0.5), 2)
        f.drawing.add(Rect(x + 46, base, 6, 40, fillColor=SKY, strokeColor=None))
        f.drawing.add(Rect(x + 52, base, 4, 82, fillColor=AMBER, strokeColor=None))
        if not labels:
            f.text(x + 23, base + 8, "veille", 6.4, MIST)
            f.text(x + 49, base + 46, "mesure", 6.4, SKY, True, "end")
            f.text(x + 60, base + 86, "radio", 6.4, AMBER, True, "start")
            labels = True
        x += 64
    f.text(241, 30, "Diviser le temps d'éveil par 10, c'est souvent multiplier "
                    "l'autonomie par 5 à 8", 7, WHITE, True)
    f.note("Ordre de grandeur indicatif, à vérifier sur la carte retenue")
    return f.build()


def fig_continuum_edge() -> Drawing:
    f = Figure(210)
    f.title("Où calculer ? Le continuum du capteur au serveur", "Calcul en périphérie")
    stages = [("capteur", "CAPTEUR", ("mesure brute",)),
              ("modele", "MICROCONTRÔLEUR", ("filtre, seuil", "veille")),
              ("transmission", "PASSERELLE", ("détection, tampon", "trigger local")),
              ("base", "SERVEUR LOCAL", ("base froide", "workflows")),
              ("lieu", "CLOUD", ("optionnel", "jamais requis"))]
    xs = [60 + k * 90.5 for k in range(5)]
    for k, (x, (kind, name, sub)) in enumerate(zip(xs, stages)):
        optional = k == 4
        f.box(x, 118, 80, 76, fill=NODE, stroke=SKY if optional else None)
        f.icon(kind, x, 136, 9, SKY if optional else AMBER)
        f.text(x, 114, name, 6.6, WHITE, True)
        f.lines(x, 102, sub, 6)
        if k < 4:
            f.arrow(x + 41, 118, xs[k + 1] - 42, 118, SKY if k == 3 else AMBER, 1,
                    dash=(3, 2) if k == 3 else None, head=4)
    f.arrow(40, 56, 440, 56, mix(MIST, 0.7), 0.8, head=4)
    f.text(40, 42, "latence courte, énergie faible, données locales", 6.6, AMBER, True,
           "start")
    f.text(440, 42, "puissance, mémoire longue, dépendances", 6.6, SKY, True, "end")
    return f.build()


def fig_capteur_situe() -> Drawing:
    f = Figure(250, grid=False)
    f.title("Un capteur est un témoin, pas un juge", "Placer la mesure")
    f.drawing.add(Rect(0, 0, f.width, 46, fillColor=mix(MIST, 0.12), strokeColor=None))
    f.drawing.add(Rect(0, 46, f.width, 3, fillColor=mix(MIST, 0.4), strokeColor=None))
    f.icon("energie", 420, 200, 14, AMBER)
    for k in range(4):
        f.line([(405 - k * 14, 186 - k * 6), (300 - k * 30, 120 - k * 14)],
               mix(AMBER, 0.25), 0.8, dash=(2, 3))
    f.drawing.add(Rect(130, 49, 6, 120, fillColor=MIST, strokeColor=None))
    f.drawing.add(Rect(280, 49, 6, 120, fillColor=MIST, strokeColor=None))
    f.drawing.add(Rect(118, 166, 182, 12, rx=3, ry=3, fillColor=mix(LEAF, 0.7),
                       strokeColor=None))
    f.drawing.add(Rect(160, 76, 100, 8, fillColor=mix(SKY, 0.6), strokeColor=None))
    f.icon("personne", 190, 100, 12, mix(WHITE, 0.8))
    f.icon("personne", 228, 100, 12, mix(WHITE, 0.8))
    f.dot(275, 140, 4, AMBER, glow=True)
    f.line([(275, 140), (330, 160)], AMBER, 0.6)
    f.lines(335, 164, ("capteur à 2,5 m", "à l'ombre, ventilé", "hors du flux d'air chaud"),
            6.6, WHITE, anchor="start")
    f.line([(60, 49), (60, 140)], SKY, 0.6, dash=(2, 2))
    f.text(64, 140, "hauteur notée", 6.4, SKY, anchor="start")
    f.drawing.add(Rect(10, 20, 90, 14, rx=3, ry=3, fillColor=mix(MIST, 0.25),
                       strokeColor=None))
    f.text(55, 9, "chaussée : source de chaleur", 6.2, MIST)
    f.text(470, 24, "Position, hauteur, exposition et entretien changent la mesure",
           6.8, MIST, anchor="end")
    return f.build()


def hex_map(f: Figure, cx: float, cy: float, radius: float, rings: int,
            value: Callable[[int, int], float], low: colors.Color = BLUE,
            high: colors.Color = AMBER) -> list[tuple[float, float, int, int]]:
    """Draw an axial hex map and return the cell centres."""
    cells = []
    for q in range(-rings, rings + 1):
        for r in range(max(-rings, -q - rings), min(rings, -q + rings) + 1):
            x = cx + radius * math.sqrt(3) * (q + r / 2)
            y = cy + radius * 1.5 * r
            v = value(q, r)
            fill = mix(high, 0.15 + 0.6 * v) if v > 0.5 else mix(low, 0.12 + 0.5 * v)
            f.drawing.add(Polygon(hexagon_points(x, y, radius * 0.96, pointy=True),
                                  fillColor=fill, strokeColor=mix(GRID, 0.9),
                                  strokeWidth=0.5))
            cells.append((x, y, q, r))
    return cells


def fig_maillage() -> Drawing:
    f = Figure(290, grid=False)
    f.title("Mailler l'espace : des points aux cellules", "Spatial Intelligence")
    def heat(q: int, r: int) -> float:
        return max(0.0, min(1.0, 0.75 - 0.11 * math.hypot(q - 1, r + 0.5)
                            + 0.08 * math.sin(q * 1.7 + r)))
    cells = hex_map(f, 170, 124, 17, 4, heat)
    rng = random.Random(5)
    for x, y, q, r in rng.sample(cells, 11):
        f.dot(x, y, 2.4, WHITE, glow=True)
    f.lines(345, 186, ("Chaque point est un capteur ;",
                       "chaque cellule agrège ce qu'il sait",
                       "de son voisinage."), 7, WHITE, anchor="start", leading=10)
    f.drawing.add(Rect(345, 112, 100, 8, fillColor=None, strokeColor=None))
    for k in range(10):
        v = k / 9
        fill = mix(AMBER, 0.15 + 0.6 * v) if v > 0.5 else mix(BLUE, 0.12 + 0.5 * v)
        f.drawing.add(Rect(345 + k * 11, 120, 11, 9, fillColor=fill, strokeColor=None))
    f.text(345, 108, "frais", 6.4, SKY, anchor="start")
    f.text(455, 108, "îlot de chaleur", 6.4, AMBER, anchor="end")
    f.dot(350, 80, 2.4, WHITE, glow=True)
    f.text(360, 77, "capteur installé", 6.6, MIST, anchor="start")
    f.note("Carte illustrative, données fictives")
    return f.build()


def fig_transmission() -> Drawing:
    f = Figure(260, grid=False)
    f.title("Quatre étages de transmission", "Du fil à la notification")
    cx, cy = 130, 112
    rings = [(24, "bus local", "centimètres"), (50, "radio courte", "dizaines de m"),
             (78, "radio longue / réseau", "kilomètres"), (104, "push", "jusqu'aux personnes")]
    for k, (r, name, reach) in reversed(list(enumerate(rings))):
        f.drawing.add(Circle(cx, cy, r, fillColor=mix(SKY if k else AMBER, 0.08 + 0.05 * k),
                             strokeColor=mix(AMBER if k == 0 else SKY, 0.8),
                             strokeWidth=0.7, strokeDashArray=(3, 2) if k == 3 else None))
    f.icon("capteur", cx + 4, cy, 9, AMBER)
    for k, (r, name, reach) in enumerate(rings):
        y = 196 - k * 38
        f.line([(cx + r * 0.71, cy + r * 0.71 if k < 2 else cy + r * 0.3), (270, y)],
               mix(MIST, 0.5), 0.5)
        f.text(276, y + 2, name, 7.6, AMBER if k == 0 else WHITE, True, "start")
        f.text(276, y - 9, reach, 6.4, MIST, anchor="start")
    f.lines(276, 40, ("Choisir l'étage le plus bas",
                      "qui répond à la question."), 7, AMBER, True, "start")
    return f.build()


def fig_workflow() -> Drawing:
    f = Figure(220)
    f.title("Un workflow orienté nœuds, lisible par tous", "Modèle")
    nodes = [("acquisition", 50, 150), ("validation", 135, 150), ("filtrage", 220, 150),
             ("détection", 305, 150), ("trigger", 390, 150),
             ("stockage", 262, 70), ("synchro différée", 390, 70)]
    pos = {name: (x, y) for name, x, y in nodes}
    for name, x, y in nodes:
        accent = name == "trigger"
        f.box(x, y, 72, 30, name, size=7, accent=accent)
        f.dot(x - 36, y, 2.5, SKY)
        f.dot(x + 36, y, 2.5, AMBER)
    links = [("acquisition", "validation"), ("validation", "filtrage"),
             ("filtrage", "détection"), ("détection", "trigger"),
             ("filtrage", "stockage"), ("stockage", "synchro différée")]
    for a, b in links:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        f.curve((x1 + 38, y1), (x1 + 60, y1), (x2 - 60, y2), (x2 - 38, y2), mix(AMBER, 0.8),
                0.9)
    f.arrow(426, 150, 462, 150, AMBER, 1, head=4)
    f.text(458, 136, "action", 6.6, AMBER, True, "end")
    f.lines(70, 70, ("chaque nœud : typé,", "versionné, testable"), 6.8, MIST,
            anchor="middle")
    return f.build()


def fig_hysteresis() -> Drawing:
    f = Figure(240)
    f.title("Un bon trigger : seuil, hystérésis, persistance", "Trigger")
    x0, x1, y0 = 40, 450, 46
    high, low = 150, 125
    f.drawing.add(Rect(x0, low, x1 - x0, high - low, fillColor=mix(AMBER, 0.1),
                       strokeColor=None))
    f.line([(x0, high), (x1, high)], AMBER, 0.9, dash=(4, 2))
    f.line([(x0, low), (x1, low)], SKY, 0.9, dash=(4, 2))
    f.text(x1, high + 4, "seuil de déclenchement", 6.4, AMBER, True, "end")
    f.text(x1, low - 10, "seuil de retour", 6.4, SKY, True, "end")
    series = []
    for k in range(121):
        t = k / 120
        v = 92 + 80 * math.exp(-((t - 0.45) / 0.18) ** 2) + 10 * math.sin(k * 0.9) \
            + 6 * math.sin(k * 0.37)
        series.append((x0 + (x1 - x0) * t, v))
    f.line(series, WHITE, 1.1)
    on = next(x for x, y in series if y > high)
    off = next(x for x, y in series if x > on + 40 and y < low)
    f.drawing.add(Rect(on, y0, 34, 14, fillColor=mix(AMBER, 0.3), strokeColor=None))
    f.text(on + 17, y0 + 3.5, "persistance", 5.8, WHITE, True)
    f.dot(on + 34, high, 4, AMBER, glow=True)
    f.text(on + 40, high + 30, "ÉVÉNEMENT", 7, AMBER, True, "start")
    f.dot(off, low, 4, SKY, glow=True)
    f.line([(off, low - 6), (off, 66)], SKY, 0.6, dash=(2, 2))
    f.text(off + 4, 58, "retour à la normale", 6.6, SKY, True, "start")
    f.line([(on, high), (on, y0 + 14)], mix(AMBER, 0.6), 0.6, dash=(2, 2))
    f.text(x0, 30, "Sans hystérésis, le voyant clignoterait à chaque petite oscillation.",
           6.8, MIST, anchor="start")
    return f.build()


def fig_chaine_decision() -> Drawing:
    f = Figure(230)
    f.title("Un modèle propose, des barrières disposent", "Chaîne de décision sécurisée")
    steps = [("modele", "MODÈLE", "propose"), ("trigger", "RÈGLES", "indépendantes"),
             ("personne", "HUMAIN", "valide si requis"), ("outil", "INTERFACE", "bornée"),
             ("bouclier", "PROTECTION", "physique"), ("action", "ACTION", "observée")]
    xs = [48 + k * 77 for k in range(6)]
    for k, (x, (kind, name, sub)) in enumerate(zip(xs, steps)):
        f.box(x, 132, 64, 70, fill=NODE, accent=k == 4)
        f.icon(kind, x, 150, 9, AMBER)
        f.text(x, 128, name, 6.8, WHITE, True)
        f.text(x, 116, sub, 6.0, MIST)
        if k < 5:
            f.arrow(x + 33, 132, xs[k + 1] - 33, 132, AMBER, 1, head=4)
            f.line([(x + 38.5, 92), (x + 38.5, 172)], mix(SKY, 0.6), 1.6, dash=(2, 2))
    f.line([(xs[0], 96), (xs[0], 62), (xs[4], 62), (xs[4], 96)], SKY, 0.9)
    f.head(xs[4], 96, math.pi / 2, SKY, 4)
    f.pill(241, 62, "anomalie → refus → état sûr", SKY)
    f.text(241, 30, "Le modèle n'a jamais accès direct à l'actionneur.", 7.4, AMBER, True)
    return f.build()


def fig_actionneurs() -> Drawing:
    f = Figure(270)
    f.title("Une échelle d'actions, de l'information à l'actuation", "Actionneurs")
    rungs = [("informer", "voyant, afficheur", 0.15),
             ("notifier", "message à une personne", 0.3),
             ("suggérer", "consigne proposée", 0.45),
             ("actionner doux", "ventilation, brumisation bornées", 0.65),
             ("actionner fort", "vanne, moteur, coupure", 0.9)]
    for k, (name, sub, risk) in enumerate(rungs):
        x = 70 + k * 85
        h = 30 + k * 26
        f.drawing.add(Rect(x - 34, 40, 68, h, rx=4, ry=4,
                           fillColor=mix(AMBER, 0.12 + 0.5 * risk),
                           strokeColor=AMBER, strokeWidth=0.6))
        f.text(x, 44 + h + 14, name, 7.2, WHITE, True)
        f.text(x, 44 + h + 4, sub, 5.8, MIST)
    f.arrow(40, 210, 450, 210, AMBER, 0.9, head=4)
    f.text(450, 216, "risque, exigences de validation et de protection", 6.6, AMBER,
           True, "end")
    f.text(40, 22, "Commencez en bas de l'échelle : on monte d'un barreau à la fois, "
                   "preuves à l'appui.", 6.8, MIST, anchor="start")
    return f.build()


def fig_secteurs() -> Drawing:
    f = Figure(260)
    f.title("Une même ossature, cinq secteurs", "Matrices sectorielles")
    cx, cy = 241, 118
    f.ring(cx, cy, 40, AMBER, 1.2)
    f.arc(cx, cy, 40, 90, 420, AMBER, 2, arrow=True)
    f.lines(cx, cy + 4, ("BOUCLE", "TERRAIN"), 7.6, AMBER, True)
    sectors = [("feuille", "ÉCOLOGIE", "reverdir, rafraîchir"),
               ("lieu", "VILLES", "flux, lumière, déchets"),
               ("personne", "SANTÉ", "ambiances, froid, isolement"),
               ("energie", "AGROALIMENTAIRE", "sol, serre, quai"),
               ("bouclier", "SÉCURITÉ", "fuite, chute, intrusion")]
    for k, (kind, name, sub) in enumerate(sectors):
        a = math.radians(90 - 72 * k)
        x, y = cx + 160 * math.cos(a), cy + 88 * math.sin(a)
        f.line([(cx + 44 * math.cos(a), cy + 44 * math.sin(a)), (x, y)], mix(SKY, 0.6),
               0.7, dash=(2, 2))
        f.box(x, y, 120, 40, fill=NODE)
        f.icon(kind, x - 44, y, 8, LEAF if k == 0 else AMBER)
        f.text(x + 8, y + 2, name, 7.2, WHITE, True)
        f.text(x + 8, y - 9, sub, 5.9, MIST)
    return f.build()


def fig_abri_bus() -> Drawing:
    f = Figure(280, grid=False)
    f.stars(30, (10, 160, 470, 270))
    f.title("L'abri bus végétalisé : ombre, fraîcheur, calme", "Cas filé")
    f.drawing.add(Rect(0, 0, f.width, 40, fillColor=mix(MIST, 0.12), strokeColor=None))
    f.drawing.add(Rect(0, 40, f.width, 3, fillColor=mix(MIST, 0.4), strokeColor=None))
    f.icon("energie", 430, 225, 16, AMBER)
    for x in (110, 300):
        f.drawing.add(Rect(x, 43, 6, 128, fillColor=MIST, strokeColor=None))
    roof = ShapePath(fillColor=mix(LEAF, 0.75), strokeColor=None)
    roof.moveTo(90, 170)
    for k in range(13):
        roof.lineTo(90 + k * 19, 182 + (6 if k % 2 else 0))
    roof.lineTo(330, 170)
    roof.closePath()
    f.drawing.add(roof)
    f.drawing.add(Rect(90, 165, 240, 7, fillColor=mix(MIST, 0.6), strokeColor=None))
    panel = Polygon([200, 186, 300, 186, 312, 200, 212, 200], fillColor=mix(BLUE, 0.9),
                    strokeColor=SKY, strokeWidth=0.6)
    f.drawing.add(panel)
    f.drawing.add(Rect(300, 50, 26, 110, fillColor=mix(LEAF, 0.35), strokeColor=LEAF,
                       strokeWidth=0.6))
    for k in range(7):
        f.icon("feuille", 313, 62 + k * 14, 5, LEAF)
    f.drawing.add(Rect(140, 70, 130, 8, fillColor=mix(SKY, 0.6), strokeColor=None))
    for x in (170, 205, 240):
        f.icon("personne", x, 92, 12, mix(WHITE, 0.85))
    shade = Polygon([90, 43, 330, 43, 340, 40, 80, 40], fillColor=mix(NAVY, 1),
                    strokeColor=None)
    f.drawing.add(shade)
    f.dot(118, 140, 3.6, AMBER, glow=True)
    f.dot(118, 120, 3.6, SKY, glow=True)
    f.dot(296, 150, 4, LEAF, glow=True)
    callouts = [(118, 140, 20, 150, "température", AMBER),
                (118, 120, 20, 118, "qualité de l'air, bruit", SKY),
                (296, 150, 360, 150, "voyant « air frais ici »", LEAF),
                (256, 193, 360, 186, "panneau + batterie", SKY)]
    for x, y, tx, ty, label, hue in callouts:
        f.line([(x, y), (tx + (60 if tx < x else -4), ty + 3)], mix(hue, 0.7), 0.6)
        f.text(tx if tx < x else tx, ty, label, 6.8, hue, True,
               "start" if tx < x else "start")
    f.text(241, 18, "La boucle chaude informe sur place ; la boucle froide décide où "
                    "planter les prochains abris.", 7, MIST)
    return f.build()


def fig_quartier() -> Drawing:
    f = Figure(310, grid=False)
    f.title("Du nœud au quartier : décider où reverdir", "Boucle froide")
    def heat(q: int, r: int) -> float:
        return max(0.0, min(1.0, 0.45 + 0.1 * q - 0.06 * r + 0.07 * math.cos(q * r)))
    cells = hex_map(f, 160, 136, 15, 5, heat)
    shelters = [c for c in cells if (c[2], c[3]) in {(2, -1), (3, 0), (1, 2), (-2, 1)}]
    for x, y, *_ in shelters:
        f.icon("feuille", x, y, 6, LEAF)
    for x, y, q, r in cells:
        if (q, r) in {(4, -2), (5, -3), (3, -3)}:
            f.ring(x, y, 11, WHITE, 1, dash=(2, 1.5))
    f.lines(330, 220, ("1. séries de chaque abri", "2. carte de chaleur",
                       "3. revue avec les habitants", "4. décision : planter ici",
                       "5. nouvelles mesures"), 7, WHITE, anchor="start", leading=13)
    f.icon("feuille", 336, 130, 6, LEAF)
    f.text(348, 127, "abri végétalisé existant", 6.6, MIST, anchor="start")
    f.ring(336, 108, 8, WHITE, 1, dash=(2, 1.5))
    f.text(348, 105, "candidat proposé", 6.6, MIST, anchor="start")
    f.note("Carte illustrative, données fictives")
    return f.build()


def fig_ville() -> Drawing:
    f = Figure(280, grid=False)
    f.title("Une rue qui se mesure elle-même", "Villes intelligentes")
    f.drawing.add(Rect(0, 100, f.width, 46, fillColor=mix(MIST, 0.14), strokeColor=None))
    f.drawing.add(Rect(212, 0, 46, 232, fillColor=mix(MIST, 0.14), strokeColor=None))
    for x in range(10, 480, 30):
        f.line([(x, 123), (x + 14, 123)], mix(MIST, 0.5), 1)
    blocks = [(20, 160, 180, 60), (270, 160, 190, 60), (20, 20, 180, 66), (270, 20, 190, 66)]
    for x, y, w, h in blocks:
        f.drawing.add(Rect(x, y, w, h, rx=4, ry=4, fillColor=NODE, strokeColor=mix(BLUE,
                                                                                    0.7)))
    for x in (60, 140, 300, 400):
        f.dot(x, 150, 3, AMBER, glow=True)
    f.text(100, 205, "éclairage adaptatif", 7, AMBER, True)
    for x in (310, 335, 360, 385):
        f.drawing.add(Rect(x, 92, 18, 8, fillColor=mix(SKY, 0.7), strokeColor=None))
    f.text(360, 70, "stationnement : places libres", 7, SKY, True)
    f.icon("base", 80, 56, 8, LEAF)
    f.icon("base", 140, 56, 8, AMBER)
    f.text(110, 36, "bacs : taux de remplissage", 7, LEAF, True)
    f.dot(235, 170, 3, WHITE, glow=True)
    f.dot(235, 70, 3, WHITE, glow=True)
    f.text(235, 240, "comptage anonyme des flux", 7, WHITE, True)
    f.icon("capteur", 365, 198, 9, SKY)
    f.text(365, 176, "façades : air, bruit, chaleur", 7, SKY, True)
    return f.build()


def fig_sante() -> Drawing:
    f = Figure(240)
    f.title("Veiller sans surveiller", "Santé")
    items = [("capteur", "AMBIANCE", ("CO₂, température", "humidité des salles"), 90),
             ("base", "CHAÎNE DU FROID", ("réfrigérateurs", "vaccins, médicaments"), 241),
             ("personne", "PERSONNE ISOLÉE", ("activité du logement", "sans caméra"), 392)]
    for kind, name, sub, x in items:
        f.box(x, 150, 120, 66, fill=NODE)
        f.icon(kind, x, 168, 9, AMBER)
        f.text(x, 146, name, 7.2, WHITE, True)
        f.lines(x, 134, sub, 6.2)
        f.arrow(x, 116, x, 92, AMBER, 1, head=4)
    f.box(241, 70, 360, 34, "Un humain reçoit, comprend et décide",
          ("soignant, aidant, technicien : l'alerte va à quelqu'un qui peut agir",),
          accent=True, size=7.6)
    f.text(241, 30, "Capteur le moins identifiant possible, consentement, droit de "
                    "débrancher.", 6.8, MIST)
    return f.build()


def fig_agro() -> Drawing:
    f = Figure(210)
    f.title("Du sol au quai : une chaîne qui ne dort jamais", "Agroalimentaire")
    steps = [("feuille", "SOL", ("humidité", "irrigation")),
             ("energie", "SERRE", ("T°, hygrométrie", "aération")),
             ("base", "CHAMBRE FROIDE", ("température", "porte ouverte")),
             ("transmission", "QUAI", ("rupture", "traçabilité"))]
    for k, (kind, name, sub) in enumerate(steps):
        x = 70 + k * 114
        f.hexnode(x, 112, 44, fill=NODE)
        f.icon(kind, x, 128, 9, LEAF if k == 0 else AMBER)
        f.text(x, 106, name, 6.8, WHITE, True)
        f.lines(x, 94, sub, 6)
        if k < 3:
            f.arrow(x + 40, 112, x + 74, 112, AMBER, 1, head=4)
    f.text(241, 40, "Chaque maillon a sa boucle chaude ; la boucle froide relie la "
                    "récolte à la saison suivante.", 6.8, MIST)
    return f.build()


def fig_securite() -> Drawing:
    f = Figure(240, grid=False)
    f.title("Des cercles de vigilance, des réponses graduées", "Sécurité")
    cx, cy = 150, 112
    for r, label, hue in ((92, "périmètre", SKY), (62, "accès", MIST), (32, "zone sensible",
                                                                       AMBER)):
        f.drawing.add(Circle(cx, cy, r, fillColor=mix(hue, 0.1), strokeColor=hue,
                             strokeWidth=0.8, strokeDashArray=(3, 2)))
        f.text(cx, cy + r - 11, label, 6.6, hue, True)
    f.icon("bouclier", cx, cy - 4, 12, AMBER)
    ladder = [("1", "observer", "journaliser, rien d'autre"),
              ("2", "informer", "voyant local, message"),
              ("3", "alerter", "personne d'astreinte"),
              ("4", "intervenir", "humain sur place, procédure")]
    for k, (n, name, sub) in enumerate(ladder):
        y = 186 - k * 42
        f.hexnode(282, y, 13, n, accent=k == 3)
        f.text(302, y + 1, name, 7.6, WHITE, True, "start")
        f.text(302, y - 10, sub, 6.4, MIST, anchor="start")
    return f.build()


def fig_equipe() -> Drawing:
    f = Figure(250)
    f.title("Une constellation de rôles autour de la boucle", "Équipe")
    cx, cy = 241, 112
    f.hexnode(cx, cy, 30, "BOUCLE", "terrain", accent=True)
    roles = [("électronicienne", AMBER), ("développeur", SKY), ("designer", LEAF),
             ("décideur", WHITE), ("usagers", LEAF), ("maintenance", AMBER),
             ("juriste / DPO", SKY), ("animatrice", WHITE)]
    for k, (name, hue) in enumerate(roles):
        a = math.radians(90 + 45 * k)
        x, y = cx + 175 * math.cos(a), cy + 82 * math.sin(a)
        f.line([(cx + 32 * math.cos(a), cy + 32 * math.sin(a)), (x, y)], mix(hue, 0.4), 0.6)
        f.icon("personne", x, y + 4, 8, hue)
        f.text(x, y - 13, name, 6.8, WHITE, True)
    return f.build()


def fig_budget() -> Drawing:
    f = Figure(230)
    f.title("Le vrai coût d'un nœud se lit sur toute sa vie", "Budget")
    phases = ["achat", "installation", "an 1", "an 2", "an 3", "retrait"]
    values = [(38, 0, 0), (10, 14, 0), (0, 4, 14), (0, 4, 14), (5, 4, 14), (0, 8, 4)]
    hues = (AMBER, SKY, LEAF)
    for k, (phase, parts) in enumerate(zip(phases, values)):
        x = 70 + k * 66
        y = 50
        for v, hue in zip(parts, hues):
            if v:
                f.drawing.add(Rect(x - 18, y, 36, v * 2.6, fillColor=mix(hue, 0.7),
                                   strokeColor=None))
                y += v * 2.6
        f.text(x, 36, phase, 6.8, WHITE, True)
    for k, (name, hue) in enumerate((("matériel", AMBER), ("main-d'œuvre", SKY),
                                     ("humain : revues, maintenance", LEAF))):
        f.drawing.add(Rect(70 + k * 120, 172, 10, 8, fillColor=mix(hue, 0.7),
                           strokeColor=None))
        f.text(84 + k * 120, 173, name, 6.6, MIST, anchor="start")
    f.note("Proportions illustratives")
    return f.build()


def fig_donnees() -> Drawing:
    f = Figure(260)
    f.title("Le cycle de vie d'une donnée située", "Gouvernance des données")
    cx, cy = 180, 112
    steps = ["collecter le minimum", "informer", "stocker localement", "analyser",
             "partager agrégé", "effacer à date"]
    f.ring(cx, cy, 80, mix(SKY, 0.8), 0.8)
    f.arc(cx, cy, 80, 90, 450, AMBER, 1.6, arrow=True)
    for k, name in enumerate(steps):
        a = math.radians(90 - 60 * k)
        x, y = cx + 80 * math.cos(a), cy + 80 * math.sin(a)
        f.dot(x, y, 4, AMBER, glow=True)
        if k in (0, 3):
            f.text(x, y + (12 if k == 0 else -18), name, 7, WHITE, True)
            continue
        dx = 10 if math.cos(a) > 0 else -10
        f.text(x + dx, y - 3, name, 7, WHITE, True, "start" if dx > 0 else "end")
    f.icon("bouclier", cx, cy, 16, SKY)
    f.lines(330, 170, ("Questions à chaque étape :", "• qui peut voir ?",
                       "• combien de temps ?", "• comment refuser ?",
                       "• qui décide d'effacer ?"), 7, MIST, anchor="start", leading=12)
    return f.build()


def fig_maintenance() -> Drawing:
    f = Figure(240)
    f.title("La maintenance comme un artisanat", "Rythmes de soin")
    cx, cy = 150, 112
    rings = [(32, "chaque semaine", "journal, voyants"), (58, "chaque mois", "nettoyage"),
             (84, "chaque saison", "étalonnage, batterie")]
    for r, name, sub in reversed(rings):
        f.ring(cx, cy, r, mix(SKY, 0.8), 0.8, dash=(3, 2))
    f.icon("outil", cx, cy, 14, AMBER)
    for k, (r, name, sub) in enumerate(rings):
        a = math.radians(40)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        f.dot(x, y, 3.5, AMBER, glow=True)
        f.line([(x, y), (300, 100 + k * 40)], mix(MIST, 0.4), 0.5)
        f.text(306, 102 + k * 40, name, 7.6, WHITE, True, "start")
        f.text(306, 91 + k * 40, sub, 6.6, MIST, anchor="start")
    f.text(306, 52, "Une panne documentée vaut une", 6.8, AMBER, True, "start")
    f.text(306, 42, "leçon pour tous les nœuds.", 6.8, AMBER, True, "start")
    return f.build()


def fig_apprentissage() -> Drawing:
    f = Figure(240)
    f.title("Apprendre en spirale, pas en ligne droite", "Apprentissage continu")
    cx, cy = 170, 112
    points = []
    for k in range(260):
        t = k / 259 * 3.2 * 2 * math.pi
        r = 10 + 13 * t / (2 * math.pi)
        points.append((cx + r * math.cos(t), cy + r * 0.82 * math.sin(t)))
    f.line(points, AMBER, 1.3)
    for k in range(4):
        x, y = points[60 + k * 60]
        f.dot(x, y, 3.2, WHITE, glow=True)
    f.head(*points[-1], math.atan2(points[-1][1] - points[-2][1],
                                   points[-1][0] - points[-2][0]), AMBER)
    f.lines(330, 180, ("observer", "comparer", "corriger un seuil", "documenter",
                       "recommencer, un cran plus loin"), 7.4, WHITE, True, "start",
            leading=14)
    f.text(330, 92, "Chaque tour garde la mémoire", 6.8, MIST, anchor="start")
    f.text(330, 82, "des précédents.", 6.8, MIST, anchor="start")
    return f.build()


def fig_reseau() -> Drawing:
    f = Figure(250)
    f.title("Un réseau de sites qui apprennent les uns des autres", "Réplication")
    sites = [(90, 150, "site pionnier", True), (220, 190, "site 2", False),
             (240, 80, "site 3", False), (370, 160, "site 4", False),
             (400, 70, "site 5", False)]
    links = [(0, 1), (0, 2), (1, 3), (2, 4), (3, 4), (1, 2)]
    for a, b in links:
        (x1, y1, *_), (x2, y2, *_) = sites[a], sites[b]
        f.line([(x1, y1), (x2, y2)], mix(AMBER, 0.6), 1, dash=(3, 2))
    rng = random.Random(9)
    for x, y, name, pioneer in sites:
        for _ in range(5):
            a = rng.uniform(0, 2 * math.pi)
            f.dot(x + 26 * math.cos(a), y + 20 * math.sin(a), 1.6, mix(WHITE, 0.8))
        f.hexnode(x, y, 18, accent=pioneer)
        f.text(x, y - 32, name, 7, WHITE, True)
    f.pill(241, 30, "on partage des méthodes et des fiches, pas des données "
                    "personnelles", AMBER)
    return f.build()


def fig_eims() -> Drawing:
    f = Figure(268)
    f.title("Énergie, information, matière : le moins possible ; source : le plus "
            "local possible", "Bilan E·I·M·S")
    gauges = [
        ("energie", "ÉNERGIE", "Wh par jour", "veille, réveil sur événement"),
        ("base", "INFORMATION", "octets utiles", "résumer à la source"),
        ("outil", "MATIÈRE", "grammes, pièces", "réemploi, réparable"),
    ]
    for k, (icon, name, unit, hint) in enumerate(gauges):
        x = 52 + k * 92
        f.drawing.add(Rect(x - 13, 66, 26, 140, rx=13, ry=13, fillColor=NODE,
                           strokeColor=mix(SKY, 0.6), strokeWidth=0.7))
        for level in range(5):
            y = 84 + level * 24
            colour = AMBER if level == 0 else mix(SKY, 0.25 + 0.1 * level)
            f.drawing.add(Rect(x - 8, y - 8, 16, 16, rx=3, ry=3,
                               fillColor=colour if level == 0 else None,
                               strokeColor=colour, strokeWidth=0.6))
        f.arrow(x, 196, x, 98, AMBER, 1.3)
        f.icon(icon, x, 222, 11, AMBER)
        f.text(x, 50, name, 7.6, WHITE, True)
        f.text(x, 40, unit, 6.2, MIST)
        f.text(x, 22, hint, 6.0, AMBER)
    f.text(144, 8, "le moins possible", 6.4, mix(MIST, 0.8), True)
    cx, cy = 384, 120
    rings = [(66, "ailleurs"), (49, "région"), (32, "quartier"), (16, "")]
    for k, (r, name) in enumerate(rings):
        f.drawing.add(Circle(cx, cy, r, fillColor=mix(LEAF, 0.08 + 0.07 * k),
                             strokeColor=mix(LEAF, 0.35 + 0.15 * k), strokeWidth=0.7))
        if name:
            f.text(cx, cy + r - 9, name, 6.0, MIST)
    f.text(cx, cy - 2.5, "ici", 7.2, WHITE, True)
    arrows = ((155, "énergie du site", "end", -4, 4),
              (25, "données traitées ici", "end", 14, 9),
              (270, "réparé, fourni ici", "middle", 0, -10))
    for angle, label, anchor, dx, dy in arrows:
        a = math.radians(angle)
        x1, y1 = cx + 84 * math.cos(a), cy + 84 * math.sin(a)
        x2, y2 = cx + 19 * math.cos(a), cy + 19 * math.sin(a)
        f.arrow(x1, y1, x2, y2, LEAF, 1.1, dash=(3, 2))
        f.text(x1 + dx, y1 + dy, label, 6.4, LEAF, True, anchor)
    f.text(cx, 222, "SOURCE", 7.6, WHITE, True)
    f.text(cx, 211, "le plus local possible", 6.4, LEAF, True)
    f.note("Ordres de grandeur : chaque nœud tient son propre bilan")
    return f.build()


def fig_plan_livre() -> Drawing:
    f = Figure(240)
    f.title("Le parcours du livre", "Plan")
    parts = [("A", "Fondements", "penser l'espace"), ("B", "Atelier", "la méthode"),
             ("C", "Briques", "la chaîne"), ("D", "Secteurs", "les matrices"),
             ("E", "Déployer", "faire durer")]
    points = []
    for k, (letter, name, sub) in enumerate(parts):
        x = 60 + k * 90
        y = 120 + (24 if k % 2 else -14)
        points.append((x, y))
    f.curve(points[0], (points[1][0], points[1][1] + 40), (points[3][0], points[3][1] - 60),
            points[4], mix(AMBER, 0.5), 1, dash=(3, 3), arrow=False)
    for (x, y), (letter, name, sub) in zip(points, parts):
        f.hexnode(x, y, 26, letter, accent=letter == "B")
        f.text(x, y - 40, name, 7.6, WHITE, True)
        f.text(x, y - 50, sub, 6.4, MIST)
    f.text(60, 188, "PENSER L'ESPACE", 7, SKY, True, "start")
    f.text(420, 188, "DÉPLOYER LE RÉEL", 7, AMBER, True, "end")
    f.note("Annexes : gabarits, check-lists, glossaire, bibliographie")
    return f.build()


def fig_fusion_multimodale() -> Drawing:
    f = Figure(300)
    f.title("Capteurs, texte, image, son : une même clé spatiale", "Fusion multimodale")
    sources = (
        ("capteur", "CAPTEURS", "T°, PM, radar, dB", "filtrage", 226),
        ("texte", "TEXTE TERRAIN", "carnets, signalements", "LLM", 178),
        ("image", "IMAGE", "photos de suivi", "VLM", 130),
        ("son", "SON", "niveaux, événements", "modèle audio", 82),
    )
    hx, hy = 300.0, 154.0
    for icon, title, sub, extractor, y in sources:
        f.icon(icon, 26, y, 8, AMBER if icon == "capteur" else SKY)
        f.box(86, y, 92, 34, title, (sub,), size=7)
        f.arrow(133, y, 141, y, SKY, 0.9, head=4)
        f.box(178, y, 70, 24, extractor, size=7, accent=extractor != "filtrage")
        f.curve((214, y), (240, y), (236, hy + (y - hy) * 0.25),
                (252, hy + (y - hy) * 0.25), mix(AMBER, 0.85), 0.9)
    f.hexnode(hx, hy, 50, accent=True)
    f.text(hx, hy + 22, "MAILLE H3", 7.6, AMBER, True)
    f.text(hx, hy + 8, "lieu · fenêtre · thème", 6.4, MIST)
    for k, colour in enumerate((AMBER, SKY, SKY, SKY, WHITE)):
        a = math.radians(90 + 72 * k)
        f.dot(hx + 17 * math.cos(a), hy - 14 + 9 * math.sin(a), 2.2, colour)
    f.pill(hx, hy - 66, "observé · inféré · à vérifier", AMBER, 6.2)
    levels = (
        ("PERCEVOIR", ("quoi, où, quand", "capteurs en continu"), 214),
        ("COMPRENDRE", ("pourquoi", "texte, image, son"), 154),
        ("PROJETER", ("et ensuite ?", "séries + événements"), 94),
    )
    for title, sub, y in levels:
        f.arrow(hx + 46, hy + (y - hy) * 0.3, 368, y, SKY, 0.9, head=4)
        f.box(420, y, 100, 42, title, sub, size=7.4, accent=title == "COMPRENDRE")
    f.text(420, 252, "conscience spatiale", 6.6, AMBER, True)
    f.note("Une sortie de modèle est une observation dérivée, jamais un ordre "
           "— d'après Hall et Llinas (fusion), Endsley (conscience)")
    return f.build()


FIGURES: dict[str, Callable[[], Drawing]] = {
    "plan-livre": fig_plan_livre,
    "eims": fig_eims,
    "trois-cultures": fig_trois_cultures,
    "boucle-terrain": fig_boucle_terrain,
    "double-boucle": fig_double_boucle,
    "horloges": fig_horloges,
    "matrice-metiers": fig_matrice_metiers,
    "matrice-morphologique": fig_matrice_morphologique,
    "cinq-questions": fig_cinq_questions,
    "salle-atelier": fig_salle_atelier,
    "sequence-atelier": fig_sequence_atelier,
    "cartes": fig_cartes,
    "entonnoir": fig_entonnoir,
    "tests-boucle": fig_tests_boucle,
    "energie": fig_energie,
    "veille": fig_veille,
    "continuum-edge": fig_continuum_edge,
    "capteur-situe": fig_capteur_situe,
    "maillage": fig_maillage,
    "transmission": fig_transmission,
    "workflow": fig_workflow,
    "hysteresis": fig_hysteresis,
    "chaine-decision": fig_chaine_decision,
    "actionneurs": fig_actionneurs,
    "secteurs": fig_secteurs,
    "abri-bus": fig_abri_bus,
    "quartier": fig_quartier,
    "ville": fig_ville,
    "sante": fig_sante,
    "agro": fig_agro,
    "securite": fig_securite,
    "equipe": fig_equipe,
    "budget": fig_budget,
    "donnees": fig_donnees,
    "maintenance": fig_maintenance,
    "apprentissage": fig_apprentissage,
    "reseau": fig_reseau,
    "fusion-multimodale": fig_fusion_multimodale,
}


def figure(key: str, width: float = DEFAULT_WIDTH) -> Drawing:
    """Return the illustration ``key`` scaled to ``width`` points."""
    drawing = FIGURES[key]()
    scale = width / drawing.width
    drawing.scale(scale, scale)
    drawing.width *= scale
    drawing.height *= scale
    return drawing


PAPER = colors.HexColor("#f3eee4")
INK_DARK = colors.HexColor("#1d2b2f")
SAGE = colors.HexColor("#2f6b5e")
TERRA = colors.HexColor("#c2562d")


def contour_segments(field: Callable[[float, float], float], width: float,
                     height: float, level: float, step: float
                     ) -> list[tuple[Point, Point]]:
    """Marching squares: segments where ``field`` crosses ``level``."""
    cols, rows = int(width / step) + 1, int(height / step) + 1
    values = [[field(i * step, j * step) for j in range(rows + 1)]
              for i in range(cols + 1)]

    def cross(p: Point, q: Point, a: float, b: float) -> Point:
        ratio = (level - a) / (b - a)
        return p[0] + (q[0] - p[0]) * ratio, p[1] + (q[1] - p[1]) * ratio

    segments = []
    for i in range(cols):
        for j in range(rows):
            corners = [(i * step, j * step), ((i + 1) * step, j * step),
                       ((i + 1) * step, (j + 1) * step), (i * step, (j + 1) * step)]
            vals = [values[i][j], values[i + 1][j], values[i + 1][j + 1],
                    values[i][j + 1]]
            points = [
                cross(corners[k], corners[(k + 1) % 4], vals[k], vals[(k + 1) % 4])
                for k in range(4)
                if (vals[k] >= level) != (vals[(k + 1) % 4] >= level)
            ]
            for a, b in zip(points[::2], points[1::2]):
                segments.append((a, b))
    return segments


def cover_field(width: float, height: float, focus: Point, seed: int = 11,
                fade_bottom: bool = True, layers: Sequence[Group] = ()) -> Drawing:
    """Topographic field, sensor nodes and converging field witnesses.

    Drawn on warm paper to set this book apart from the night-blue,
    hexagonal identity of the RAG book: contour lines evoke the territory,
    dashed rings the reach of sensors, and four glyphs (measure, text,
    image, sound) converge on a single fused point.
    """
    drawing = Drawing(width, height)
    rng = random.Random(seed)
    peaks = [(focus[0], focus[1], 1.0, 120.0)] + [
        (rng.uniform(0, width), rng.uniform(height * 0.2, height), rng.uniform(0.4, 0.9),
         rng.uniform(70, 150))
        for _ in range(6)
    ]

    def field(x: float, y: float) -> float:
        return sum(a * math.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * s * s))
                   for px, py, a, s in peaks)

    def fade(y: float) -> float:
        if not fade_bottom:
            return 1.0
        return min(1.0, max(0.0, (y - height * 0.04) / (height * 0.3)))

    for index, level in enumerate([0.08 + 0.075 * k for k in range(14)]):
        tone = SAGE if index % 4 else TERRA
        for (x1, y1), (x2, y2) in contour_segments(field, width, height, level, 9.0):
            alpha = (0.42 if index % 4 else 0.5) * fade((y1 + y2) / 2)
            inside = all(0 <= x <= width and 0 <= y <= height
                         for x, y in ((x1, y1), (x2, y2)))
            if alpha > 0.02 and inside:
                drawing.add(Line(x1, y1, x2, y2, strokeColor=mix(tone, alpha, PAPER),
                                 strokeWidth=0.55 if index % 4 else 0.8))

    streets = [((0, height * 0.62), (width, height * 0.78)),
               ((width * 0.18, height), (width * 0.42, height * 0.12)),
               ((width * 0.7, height), (width * 0.92, height * 0.18))]
    for (x1, y1), (x2, y2) in streets:
        drawing.add(Line(x1, y1, x2, y2, strokeColor=mix(INK_DARK, 0.12, PAPER),
                         strokeWidth=5))
    for layer in layers:
        drawing.add(layer)

    nodes = [(rng.uniform(30, width - 30), rng.uniform(height * 0.3, height - 30))
             for _ in range(9)]
    for x, y in nodes:
        for radius in (14, 26):
            drawing.add(Circle(x, y, radius, fillColor=None, strokeDashArray=(2, 2.5),
                               strokeColor=mix(TERRA, 0.45 * fade(y), PAPER),
                               strokeWidth=0.6))
        drawing.add(Line(x, y, *focus, strokeColor=mix(INK_DARK, 0.3 * fade(y), PAPER),
                         strokeWidth=0.5, strokeDashArray=(1, 2.5)))
        drawing.add(Circle(x, y, 2.6, fillColor=mix(INK_DARK, fade(y), PAPER),
                           strokeColor=None))

    def frame(x: float, y: float) -> None:
        drawing.add(Rect(x - 15, y - 15, 30, 30, rx=4, ry=4, fillColor=PAPER,
                         strokeColor=INK_DARK, strokeWidth=0.9))

    witnesses = [(focus[0] - 150, focus[1] + 95), (focus[0] + 120, focus[1] + 120),
                 (focus[0] - 175, focus[1] - 35), (focus[0] + 150, focus[1] - 10)]
    for x, y in witnesses:
        drawing.add(Line(x, y, *focus, strokeColor=TERRA, strokeWidth=0.9))
    (mx, my), (tx, ty), (ix, iy), (sx, sy) = witnesses
    frame(mx, my)
    for radius in (5, 9, 13):
        points = [(mx - 6 + radius * math.cos(math.radians(a)),
                   my + radius * math.sin(math.radians(a))) for a in range(-40, 41, 8)]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            drawing.add(Line(x1, y1, x2, y2, strokeColor=INK_DARK, strokeWidth=0.9))
    drawing.add(Circle(mx - 6, my, 1.8, fillColor=INK_DARK, strokeColor=None))
    frame(tx, ty)
    for k, length in enumerate((18, 18, 12, 15)):
        drawing.add(Line(tx - 9, ty + 7.5 - k * 5, tx - 9 + length, ty + 7.5 - k * 5,
                         strokeColor=INK_DARK, strokeWidth=1.1))
    frame(ix, iy)
    drawing.add(Polygon([ix - 11, iy - 9, ix - 3, iy + 3, ix + 2, iy - 2, ix + 6,
                         iy + 2, ix + 11, iy - 9], fillColor=SAGE, strokeColor=None))
    drawing.add(Circle(ix + 6, iy + 7, 2.4, fillColor=TERRA, strokeColor=None))
    frame(sx, sy)
    for k, h in enumerate((3, 7, 11, 6, 9, 4, 2)):
        bx = sx - 10.5 + k * 3.5
        drawing.add(Line(bx, sy - h, bx, sy + h, strokeColor=INK_DARK, strokeWidth=1.4))

    for radius, alpha in ((34, 0.18), (22, 0.35)):
        drawing.add(Circle(*focus, radius, fillColor=mix(TERRA, alpha, PAPER),
                           strokeColor=None))
    drawing.add(Circle(*focus, 46, fillColor=None, strokeColor=TERRA, strokeWidth=0.8))
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        drawing.add(Line(focus[0] + dx * 50, focus[1] + dy * 50,
                         focus[0] + dx * 60, focus[1] + dy * 60,
                         strokeColor=TERRA, strokeWidth=1.1))
    drawing.add(Circle(*focus, 7, fillColor=TERRA, strokeColor=PAPER, strokeWidth=1.5))
    return drawing


def rotated_rect(cx: float, cy: float, w: float, h: float, angle: float
                 ) -> list[float]:
    cos, sin = math.cos(angle), math.sin(angle)
    points: list[float] = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        points.extend([cx + dx * cos - dy * sin, cy + dx * sin + dy * cos])
    return points


def cover_plate(width: float, height: float, margin: float = 46.0,
                seed: int = 11) -> Drawing:
    """The cover art as a map plate: the field framed like an atlas sheet.

    The territory (contours, streets, building blocks, hexagonal cells) sits
    inside a graduated neatline with grid references, a north arrow and a
    scale bar. Sensor rings, the four field witnesses (measure, text, image,
    sound) and the hot and cold loops converge on a single situated point; a
    cartouche carries the keywords and the E·I·M·S rule of the book.
    """
    drawing = Drawing(width, height)
    x0, y0 = margin, 14.0
    w, h = width - 2 * margin, height - margin - y0
    focus = (w * 0.6, h * 0.52)
    rng = random.Random(seed + 3)
    ink = lambda alpha: mix(INK_DARK, alpha, PAPER)  # noqa: E731

    streets = [((0, h * 0.62), (w, h * 0.78)),
               ((w * 0.18, h), (w * 0.42, h * 0.12)),
               ((w * 0.7, h), (w * 0.92, h * 0.18))]
    blocks = Group()
    for (sx1, sy1), (sx2, sy2) in streets:
        length = math.hypot(sx2 - sx1, sy2 - sy1)
        angle = math.atan2(sy2 - sy1, sx2 - sx1)
        nx, ny = -math.sin(angle), math.cos(angle)
        t = 10.0
        while t < length - 10:
            bw, bh = rng.uniform(9, 17), rng.uniform(6, 10)
            for side in (-1, 1):
                if rng.random() < 0.28:
                    continue
                off = side * (bh / 2 + 5.5)
                cx = sx1 + (sx2 - sx1) * t / length + nx * off
                cy = sy1 + (sy2 - sy1) * t / length + ny * off
                if math.hypot(cx - focus[0], cy - focus[1]) < 62:
                    continue
                if not (6 < cx < w - 6 and 6 < cy < h - 6):
                    continue
                blocks.add(Polygon(rotated_rect(cx, cy, bw, bh, angle),
                                   fillColor=ink(0.1), strokeColor=ink(0.22),
                                   strokeWidth=0.35))
            t += bw + rng.uniform(2.5, 5)

    cells = Group()
    radius = 11.0
    col, row = 1.5 * radius, math.sqrt(3) * radius
    for i in range(-8, 9):
        for j in range(-6, 7):
            cx = focus[0] + i * col
            cy = focus[1] + j * row + (row / 2 if i % 2 else 0)
            d = math.hypot(cx - focus[0], cy - focus[1])
            if d > 100 or d < 50:
                continue
            heat = max(0.0, 1 - d / 100)
            tone = TERRA if rng.random() < 0.3 else SAGE
            fill = mix(tone, 0.06 + 0.2 * heat, PAPER) if rng.random() < 0.18 + heat \
                else None
            cells.add(Polygon(hexagon_points(cx, cy, radius * 0.96),
                              fillColor=fill, strokeColor=mix(SAGE, 0.12 + 0.3 * heat, PAPER),
                              strokeWidth=0.4))
    field = cover_field(w, h, focus, seed, fade_bottom=False, layers=(blocks, cells))
    plate = Group(transform=(1, 0, 0, 1, x0, y0))
    for shape in field.contents:
        plate.add(shape)
    drawing.add(plate)
    overlay = Group(transform=(1, 0, 0, 1, x0, y0))
    fx, fy = focus

    def arc(r: float, start: float, end: float, colour: colors.Color, width_: float,
            dash: Sequence[float] | None) -> None:
        points = [(fx + r * math.cos(math.radians(start + (end - start) * k / 40)),
                   fy + r * math.sin(math.radians(start + (end - start) * k / 40)))
                  for k in range(41)]
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            overlay.add(Line(ax, ay, bx, by, strokeColor=colour, strokeWidth=width_,
                             strokeDashArray=dash))
        (px, py), (qx, qy) = points[-2], points[-1]
        a = math.atan2(qy - py, qx - px)
        overlay.add(Polygon([qx, qy,
                             qx + 5 * math.cos(a + 2.65), qy + 5 * math.sin(a + 2.65),
                             qx + 5 * math.cos(a - 2.65), qy + 5 * math.sin(a - 2.65)],
                            fillColor=colour, strokeColor=None))

    arc(70, 200, 330, TERRA, 1.1, None)
    arc(104, 215, 320, SAGE, 0.9, (3, 2.5))
    overlay.add(String(fx + 70 * math.cos(math.radians(338)) + 4,
                       fy + 70 * math.sin(math.radians(338)) - 3, "boucle chaude",
                       fontName="Book-Italic", fontSize=6.5, fillColor=TERRA))
    overlay.add(String(fx + 104 * math.cos(math.radians(326)) + 4,
                       fy + 104 * math.sin(math.radians(326)) - 4, "boucle froide",
                       fontName="Book-Italic", fontSize=6.5, fillColor=SAGE))
    witnesses = [((fx - 150, fy + 95), "MESURE"), ((fx + 120, fy + 120), "TEXTE"),
                 ((fx - 175, fy - 35), "IMAGE"), ((fx + 150, fy - 10), "SON")]
    for (wx, wy), name in witnesses:
        overlay.add(String(wx, wy - 25, name, fontName="Book-SansBold", fontSize=5.8,
                           fillColor=INK_DARK, textAnchor="middle"))
    overlay.add(String(fx, fy - 24, "ICI", fontName="Book-SansBold", fontSize=7.5,
                       fillColor=INK_DARK, textAnchor="middle"))
    overlay.add(String(fx, fy - 33, "un lieu, un moment", fontName="Book-Italic",
                       fontSize=6, fillColor=INK_DARK, textAnchor="middle"))
    # North arrow.
    nx_, ny_ = 24, h - 40
    overlay.add(Polygon([nx_, ny_ + 16, nx_ - 5, ny_ - 6, nx_, ny_ - 2],
                        fillColor=INK_DARK, strokeColor=None))
    overlay.add(Polygon([nx_, ny_ + 16, nx_ + 5, ny_ - 6, nx_, ny_ - 2],
                        fillColor=PAPER, strokeColor=INK_DARK, strokeWidth=0.6))
    overlay.add(String(nx_, ny_ + 20, "N", fontName="Book-SansBold", fontSize=7.5,
                       fillColor=INK_DARK, textAnchor="middle"))
    # Scale bar.
    sx, sy = 14, 16
    for k in range(4):
        overlay.add(Rect(sx + k * 16, sy, 16, 3.2, strokeColor=INK_DARK,
                         strokeWidth=0.5, fillColor=INK_DARK if k % 2 == 0 else PAPER))
    for k, value in ((0, "0"), (2, "50"), (4, "100 m")):
        overlay.add(String(sx + k * 16, sy + 6, value, fontName="Book-Sans",
                           fontSize=5.5, fillColor=INK_DARK, textAnchor="middle"))
    drawing.add(overlay)

    # Neatline with a graduated border, grid references outside.
    drawing.add(Rect(x0, y0, w, h, fillColor=None, strokeColor=INK_DARK,
                     strokeWidth=0.9))
    band = 4.0
    drawing.add(Rect(x0 - band, y0 - band, w + 2 * band, h + 2 * band, fillColor=None,
                     strokeColor=INK_DARK, strokeWidth=0.4))
    step = 28.35
    for k in range(int(w / step) + 1):
        if k % 2 == 0:
            a, b = x0 + k * step, min(x0 + (k + 1) * step, x0 + w)
            drawing.add(Rect(a, y0 + h, b - a, band, fillColor=INK_DARK, strokeColor=None))
            drawing.add(Rect(a, y0 - band, b - a, band, fillColor=INK_DARK,
                             strokeColor=None))
    for k in range(int(h / step) + 1):
        if k % 2 == 0:
            a, b = y0 + k * step, min(y0 + (k + 1) * step, y0 + h)
            drawing.add(Rect(x0 - band, a, band, b - a, fillColor=INK_DARK,
                             strokeColor=None))
            drawing.add(Rect(x0 + w, a, band, b - a, fillColor=INK_DARK, strokeColor=None))
    columns = "ABCDEF"
    for k, letter in enumerate(columns):
        x = x0 + w * (k + 0.5) / len(columns)
        drawing.add(String(x, y0 + h + band + 5, letter, fontName="Book-SansBold",
                           fontSize=6.5, fillColor=ink(0.65), textAnchor="middle"))
        if k:
            drawing.add(Line(x0 + w * k / len(columns), y0, x0 + w * k / len(columns),
                             y0 + h, strokeColor=ink(0.1), strokeWidth=0.35,
                             strokeDashArray=(1, 3)))
    rows = 4
    for k in range(rows):
        y = y0 + h - h * (k + 0.5) / rows
        drawing.add(String(x0 - band - 6, y - 2.5, str(k + 1), fontName="Book-SansBold",
                           fontSize=6.5, fillColor=ink(0.65), textAnchor="middle"))
        drawing.add(String(x0 + w + band + 6, y - 2.5, str(k + 1),
                           fontName="Book-SansBold", fontSize=6.5, fillColor=ink(0.65),
                           textAnchor="middle"))
        if k:
            drawing.add(Line(x0, y0 + h * k / rows, x0 + w, y0 + h * k / rows,
                             strokeColor=ink(0.1), strokeWidth=0.35,
                             strokeDashArray=(1, 3)))

    # Cartouche: keywords and the E·I·M·S rule.
    cw, ch = 178.0, 50.0
    cx, cy = x0 + w - cw - 10, y0 + 10
    drawing.add(Rect(cx, cy, cw, ch, fillColor=PAPER, strokeColor=INK_DARK,
                     strokeWidth=0.8))
    drawing.add(Rect(cx, cy + ch - 14, cw, 14, fillColor=INK_DARK, strokeColor=None))
    drawing.add(String(cx + cw / 2, cy + ch - 9.8,
                       "SPATIAL INTELLIGENCE · SENSOR FUSION · EDGE AI",
                       fontName="Book-SansBold", fontSize=6, fillColor=PAPER,
                       textAnchor="middle"))
    chips = (("E", "énergie", "moins", SAGE), ("I", "information", "moins", SAGE),
             ("M", "matière", "moins", SAGE), ("S", "source", "locale", TERRA))
    for k, (letter, name, rule, colour) in enumerate(chips):
        px = cx + 22 + k * (cw - 44) / 3
        py = cy + 19
        drawing.add(Circle(px, py, 7.5, fillColor=colour, strokeColor=None))
        drawing.add(String(px, py - 2.6, letter, fontName="Book-SansBold", fontSize=7.5,
                           fillColor=PAPER, textAnchor="middle"))
        drawing.add(String(px + 9.5, py + 1, "−" if rule == "moins" else "+",
                           fontName="Book-SansBold", fontSize=7, fillColor=colour))
        drawing.add(String(px, py - 15, f"{name} {rule}", fontName="Book-Sans",
                           fontSize=5.3, fillColor=INK_DARK, textAnchor="middle"))
    return drawing


def cover_chain(width: float) -> Drawing:
    """The boucle terrain as a thin strip of labelled stations for the cover."""
    names = ("Énergie", "Capteur", "Transmission", "Modèle", "Trigger", "Action")
    drawing = Drawing(width, 30)
    gap = 14.0
    widths = [stringWidth(name, "Book-SansBold", 7) + 16 for name in names]
    spare = (width - sum(widths) - gap * (len(names) - 1)) / len(names)
    widths = [value + spare for value in widths]
    x, y, centres = 0.0, 14.0, []
    for k, (name, w) in enumerate(zip(names, widths)):
        accent = k in (0, len(names) - 1)
        drawing.add(Rect(x, y, w, 15, rx=7.5, ry=7.5,
                         fillColor=mix(TERRA, 0.12, PAPER) if accent else PAPER,
                         strokeColor=TERRA if accent else SAGE, strokeWidth=0.7))
        drawing.add(String(x + w / 2, y + 4.6, name, fontName="Book-SansBold",
                           fontSize=7, fillColor=TERRA if accent else SAGE,
                           textAnchor="middle"))
        centres.append(x + w / 2)
        if k < len(names) - 1:
            ax = x + w + 2.5
            drawing.add(Line(ax, y + 7.5, ax + gap - 5, y + 7.5, strokeColor=SAGE,
                             strokeWidth=0.7))
            drawing.add(Polygon([ax + gap - 5, y + 9.8, ax + gap - 1.5, y + 7.5,
                                 ax + gap - 5, y + 5.2], fillColor=SAGE, strokeColor=None))
        x += w + gap
    first, last = centres[0], centres[-1]
    drawing.add(Line(last, y, last, 5, strokeColor=TERRA, strokeWidth=0.7,
                     strokeDashArray=(2, 2)))
    drawing.add(Line(last, 5, first, 5, strokeColor=TERRA, strokeWidth=0.7,
                     strokeDashArray=(2, 2)))
    drawing.add(Line(first, 5, first, y - 3.5, strokeColor=TERRA, strokeWidth=0.7,
                     strokeDashArray=(2, 2)))
    drawing.add(Polygon([first - 2.3, y - 3.5, first, y, first + 2.3, y - 3.5],
                        fillColor=TERRA, strokeColor=None))
    label = "effet observé sur le lieu"
    lw = stringWidth(label, "Book-Italic", 6.2) + 8
    mid = (first + last) / 2
    drawing.add(Rect(mid - lw / 2, 1, lw, 8, fillColor=PAPER, strokeColor=None))
    drawing.add(String(mid, 3, label, fontName="Book-Italic", fontSize=6.2,
                       fillColor=TERRA, textAnchor="middle"))
    return drawing


def export_svg(directory: Path) -> list[Path]:
    """Write every illustration as an SVG file (fonts mapped to web families)."""
    from reportlab.graphics import renderSVG

    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for key, factory in FIGURES.items():
        path = directory / f"{key}.svg"
        renderSVG.drawToFile(factory(), str(path))
        svg = path.read_text(encoding="utf-8")
        # FreeSans shares Helvetica's metrics, so text positions stay accurate.
        family = "font-family: Helvetica, Arial, 'Liberation Sans', sans-serif"
        svg = svg.replace(f"font-family: {SANS_BOLD}", f"{family}; font-weight: bold")
        svg = svg.replace(f"font-family: {SANS}", f"{family}; font-weight: normal")
        path.write_text(svg, encoding="utf-8")
        written.append(path)
    return written
