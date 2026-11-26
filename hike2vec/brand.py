"""The hike2vec identity: the bracket mark, the wordmark, and four spot illustrations.

The logo is the bracket mark (a horizontal football between vector brackets) next to the wordmark "hike2vec" with a
leather-brown 2. It is hoop2vec's mark with the ball swapped. The mark also stands alone (favicon, app icons,
loading state, home hero). Spot art: Seam Vector (ratings: the ball's seam runs on into
an arrow), Play Call (the matchup model: O's, X's and routes), Pass Arc (forecasts: a pass toward the goalposts)
and Style Ball (team identities scattered in a football-shaped space).

Inline SVGs carry no colors of their own: classes map to theme tokens in style.css (``.art .ink`` etc.), so every
mark follows the light/dark theme. The favicon and the PNG icons, which can't read the page's CSS, carry their own.
"""
from __future__ import annotations

import math

DEFAULTS = {"f-ink": ("fill", "#111110"), "s-ink": ("stroke", "#111110"), "f-ball": ("fill", "#9c4f26"),
            "s-ball": ("stroke", "#9c4f26"), "f-cut": ("fill", "#f6f6f4"), "s-cut": ("stroke", "#f6f6f4"),
            "f-blue": ("fill", "#2a78d6"), "s-blue": ("stroke", "#2a78d6"), "f-soft": ("fill", "#fde3d7")}
BALL = "#9c4f26"


def _paint(svg: str) -> str:
    import re

    def one(m):
        attrs = "".join(f' {a}="{v}"' for c in m.group(1).split() if c in DEFAULTS
                        for a, v in [DEFAULTS[c]] if f" {a}=" not in m.group(2))
        return f'class="{m.group(1)}"{attrs}{m.group(2)}'
    return re.sub(r'class="([^"]*)"([^>]*)', lambda m: one(m) if not m.group(1).startswith("art") else m.group(0), svg)


def _r(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


# ------------------------------------------------------------------ the mark: ⟨football⟩ on a 120-unit grid
MARK_VIEWBOX = "9 22 102 76"
BRACKETS = "M33 27L14 60L33 93M87 27L106 60L87 93"
# a horizontal football: two arcs meeting at pointed tips, a seam with stitches, and a stripe near each end
BALL_PATH = "M30 60C40 39 80 39 90 60C80 81 40 81 30 60Z"
LACES = "M47 60H73M51 54V66M57 54V66M63 54V66M69 54V66"
STRIPES = "M40 47Q44 60 40 73M80 47Q76 60 80 73"


def _ball(cut_w: float = 3.2) -> str:
    return (f'<path class="f-ball" d="{BALL_PATH}"/>'
            f'<path class="s-cut" d="{LACES}" fill="none" stroke-width="{cut_w}" stroke-linecap="round"/>'
            f'<path class="s-cut" d="{STRIPES}" fill="none" stroke-width="{cut_w * .8:.1f}"/>')


def mark(cls: str = "brand-mark") -> str:
    return _paint(f'<svg class="art {cls}" viewBox="{MARK_VIEWBOX}" width="28" height="21" aria-hidden="true">'
                  f'<path class="s-ink" d="{BRACKETS}" fill="none" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
                  f'{_ball()}</svg>')


def wordmark() -> str:
    return '<span class="brand-word">hike<em>2</em>vec</span>'


def favicon() -> str:
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='8 8 104 104'>"
           "<style>.k{stroke:#111110}@media (prefers-color-scheme:dark){.k{stroke:#f2f0eb}}</style>"
           f"<mask id='m'><path d='{BALL_PATH}' fill='#fff'/>"
           f"<path d='{LACES}' stroke='#000' stroke-width='4' fill='none' stroke-linecap='round'/></mask>"
           f"<path class='k' d='{BRACKETS}' fill='none' stroke-width='10' stroke-linecap='round' stroke-linejoin='round'/>"
           f"<rect x='20' y='20' width='80' height='80' fill='{BALL}' mask='url(#m)'/></svg>")
    return "data:image/svg+xml," + svg.replace("#", "%23")


def _fb(cx: float, cy: float, w: float, cls: str = "f-ball", laces: str = "s-cut", lw: float = 1.6) -> str:
    """A small horizontal football centered at (cx, cy), w wide."""
    h = w * 0.36
    x0, x1 = cx - w / 2, cx + w / 2
    k = w * 0.17
    out = (f'<path class="{cls}" d="M{_r(x0)} {_r(cy)}C{_r(x0 + k)} {_r(cy - h)} {_r(x1 - k)} {_r(cy - h)} {_r(x1)} {_r(cy)}'
           f'C{_r(x1 - k)} {_r(cy + h)} {_r(x0 + k)} {_r(cy + h)} {_r(x0)} {_r(cy)}Z"/>')
    if laces:
        s = w * 0.11
        out += (f'<path class="{laces}" d="M{_r(cx - 2.2 * s)} {_r(cy)}H{_r(cx + 2.2 * s)}'
                + "".join(f'M{_r(cx + d * s)} {_r(cy - s)}V{_r(cy + s)}' for d in (-1.5, -0.5, 0.5, 1.5))
                + f'" fill="none" stroke-width="{lw}" stroke-linecap="round"/>')
    return out


# ------------------------------------------------------------------ spot illustrations (120 x 120)
def _vector() -> str:
    """Ratings: a football whose seam runs on into a vector arrow."""
    return ('<path class="f-ball" d="M8 60C21 31 75 31 88 60C75 89 21 89 8 60Z"/>'
            '<path class="s-cut" d="M30 50V70M38 50V70M46 50V70M54 50V70" fill="none" stroke-width="4" stroke-linecap="round"/>'
            '<path class="s-cut" d="M20 43Q26 60 20 77M76 43Q70 60 76 77" fill="none" stroke-width="3"/>'
            '<path class="s-ink" d="M24 60H104" stroke-width="5" stroke-linecap="round"/>'
            '<path class="f-ink s-ink" d="M99 49L113 60L99 71Z" stroke-width="3" stroke-linejoin="round"/>')


def _head(tip, frm, cls: str, size: float = 9.0) -> str:
    """A filled arrowhead at ``tip``, pointing away from ``frm``."""
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    bx, by = tip[0] - ux * size, tip[1] - uy * size
    px, py = -uy * size * 0.55, ux * size * 0.55
    return (f'<path class="{cls}" d="M{_r(tip[0])} {_r(tip[1])}L{_r(bx + px)} {_r(by + py)}L{_r(bx - px)} {_r(by - py)}Z"/>')


def _neural() -> str:
    """The matchup model as a play call: O's on the line, routes with arrowheads, X's for the defense."""
    out = '<path class="s-ink" d="M8 84H112" stroke-width="2" stroke-dasharray="4 4" opacity=".55"/>'
    # routes: a post on the left, a go up the middle, a curling slant on the right (the brand-colored one)
    out += '<path class="s-ink" d="M26 84V50L42 32" fill="none" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
    out += _head((46, 27.5), (42, 32), "f-ink", 10)
    out += '<path class="s-ink" d="M60 82V30" fill="none" stroke-width="4.5" stroke-linecap="round"/>'
    out += _head((60, 22), (60, 30), "f-ink", 10)
    out += '<path class="s-ball" d="M94 84Q94 52 76 42" fill="none" stroke-width="4.5" stroke-linecap="round"/>'
    out += _head((71, 39.5), (76, 42), "f-ball", 11)
    # the offense: O's on the line of scrimmage
    out += "".join(f'<circle class="f-cut s-ink" cx="{x}" cy="96" r="8" stroke-width="4"/>' for x in (26, 60, 94))
    # the defense: X's
    for x, y in ((40, 58), (82, 62)):
        out += f'<path class="s-blue" d="M{x - 6} {y - 6}L{x + 6} {y + 6}M{x + 6} {y - 6}L{x - 6} {y + 6}" stroke-width="4.5" stroke-linecap="round"/>'
    return out


def _arc() -> str:
    """Forecasts: a pass dotted along its arc toward the goalposts."""
    p0, p1, p2 = 98, 14, 46
    qa = 2 * (p2 - 2 * p1 + p0)
    qb = p2 - p0 - qa
    pts = [(10 + 70 * t, qa * t * t + qb * t + p0) for t in (k / 2000 * 0.86 for k in range(2001))]
    cum = [0.0]
    for p, q in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    dots, n = "", 8
    for i in range(n):
        target = cum[-1] * i / (n - 1)
        x, y = pts[min(range(len(cum)), key=lambda j: abs(cum[j] - target))]
        f = i / (n - 1)
        dots += f'<circle class="f-ink" cx="{_r(x)}" cy="{_r(y)}" r="{1.9 + 1.9 * f:.2f}" opacity="{0.45 + 0.55 * f:.2f}"/>'
    return (dots + '<path class="s-ink" d="M98 106V72M84 72H112M84 72V28M112 72V28" stroke-width="5" stroke-linecap="round" fill="none"/>'
            + _fb(68, 40, 24, lw=1.6))


def _latent() -> str:
    """Team styles: teams scattered in a football-shaped style space."""
    pts = [(36, 52, 3.4), (52, 44, 2.6), (74, 48, 3.4), (84, 64, 2.6), (62, 74, 3.4), (40, 70, 2.6), (68, 60, 2.2)]
    return ('<path class="f-soft s-ink" d="M8 60C21 26 99 26 112 60C99 94 21 94 8 60Z" stroke-width="2.5"/>'
            '<path class="s-ink" d="M8 60H112M60 34V86M30 40Q37 60 30 80M90 40Q83 60 90 80" fill="none" stroke-width="2" opacity=".7"/>'
            + "".join(f'<circle class="f-blue" cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in pts)
            + '<circle class="f-ball s-cut" cx="60" cy="60" r="7" stroke-width="2.5"/>')


ART = {"vector": _vector, "neural": _neural, "arc": _arc, "latent": _latent}


def art(name: str, cls: str = "spot") -> str:
    return _paint(f'<svg class="art {cls}" viewBox="0 0 120 120" width="40" height="40" aria-hidden="true">{ART[name]()}</svg>')


def templates() -> str:
    return "".join(f'<template id="art-{k}">{art(k)}</template>' for k in ART) + f'<template id="art-mark">{mark("spot")}</template>'


# ------------------------------------------------------------------ raster (share images, PNG icons)
def draw_mark(img, x: float, y: float, height: float, ink: str = "#111110", ball: str = BALL, cut: str | None = None):
    """Draw the mark with Pillow, its ink box at (x, y), ``height`` pixels tall (width = height x 102/76)."""
    from PIL import Image, ImageDraw
    k = 4 * height / 76.0
    W, H = round(102 * k), round(76 * k)
    tx = lambda px, py: ((px - 9) * k, (py - 22) * k)  # noqa: E731
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w = 9 * k
    for pts in (((33, 27), (14, 60), (33, 93)), ((87, 27), (106, 60), (87, 93))):
        d.line([tx(*p) for p in pts], fill=ink, width=round(w), joint="curve")
        for p in (pts[0], pts[2]):
            cx, cy = tx(*p)
            d.ellipse((cx - w / 2, cy - w / 2, cx + w / 2, cy + w / 2), fill=ink)
    # ball outline from the two cubic arcs (horizontal)
    th = 0.0

    def rot(px, py):
        dx, dy = px - 60, py - 60
        return 60 + dx * math.cos(th) - dy * math.sin(th), 60 + dx * math.sin(th) + dy * math.cos(th)

    def cubic(p0, p1, p2, p3, n=40):
        return [((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0],
                 (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
                for t in (i / n for i in range(n + 1))]
    outline = cubic((30, 60), (40, 39), (80, 39), (90, 60)) + cubic((90, 60), (80, 81), (40, 81), (30, 60))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon([tx(*rot(*p)) for p in outline], fill=255)
    lace = Image.new("L", (W, H), 0)
    ld = ImageDraw.Draw(lace)
    lw = round(3.2 * k)
    for a, b in (((47, 60), (73, 60)), ((51, 54), (51, 66)), ((57, 54), (57, 66)), ((63, 54), (63, 66)), ((69, 54), (69, 66))):
        ld.line([tx(*rot(*a)), tx(*rot(*b))], fill=255, width=lw)
    from PIL import ImageChops
    layer.paste(Image.new("RGBA", (W, H), ball), (0, 0), ImageChops.subtract(mask, lace))
    if cut:
        layer.paste(Image.new("RGBA", (W, H), cut), (0, 0), ImageChops.multiply(mask, lace))
    layer = layer.resize((max(1, round(W / 4)), max(1, round(H / 4))), Image.LANCZOS)
    img.alpha_composite(layer, (round(x), round(y)))
    return layer.width


def icons(out_dir):
    """icon-32.png, apple-touch-icon.png (180) and icon-512.png."""
    from PIL import Image
    for name, size, bg in (("icon-32.png", 32, None), ("apple-touch-icon.png", 180, "#f6f6f4"), ("icon-512.png", 512, "#f6f6f4")):
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0) if bg is None else bg)
        h = size * (0.62 if bg is None else 0.5)
        wdt = h * 102 / 76
        draw_mark(img, (size - wdt) / 2, (size - h) / 2, h, cut=None if bg is None else bg)
        img.save(out_dir / name)
