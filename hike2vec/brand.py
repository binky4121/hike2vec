"""The hike2vec identity: the bracket mark, the wordmark, and four spot illustrations.

The logo is the bracket mark (a football between vector brackets, ⟨⬮⟩) next to the wordmark "hike2vec" with a
leather-brown 2. It is hoop2vec's mark with the ball swapped. The mark also stands alone (favicon, app icons,
loading state, home hero). Spot art: Vector Seam (ratings), Neural Net (the matchup network), Pass Arc (forecasts)
and Latent Space (team identities).

Inline SVGs carry no colors of their own: classes map to theme tokens in style.css (``.art .ink`` etc.), so every
mark follows the light/dark theme. The favicon and the PNG icons, which can't read the page's CSS, carry their own.
"""
from __future__ import annotations

import math

DEFAULTS = {"f-ink": ("fill", "#111110"), "s-ink": ("stroke", "#111110"), "f-ball": ("fill", "#9c4f26"),
            "s-ball": ("stroke", "#9c4f26"), "f-cut": ("fill", "#f6f6f4"), "s-cut": ("stroke", "#f6f6f4"),
            "f-blue": ("fill", "#2a78d6"), "f-soft": ("fill", "#fde3d7")}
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


# ------------------------------------------------------------------ the mark: ⟨⬮⟩ on a 120-unit grid
MARK_VIEWBOX = "9 22 102 76"
BRACKETS = "M33 27L14 60L33 93M87 27L106 60L87 93"
# a football: two arcs meeting at pointed tips, tilted 35 degrees
BALL_PATH = "M60 31C79 41 79 79 60 89C41 79 41 41 60 31Z"
LACES = "M60 46V74M54 50H66M54 56H66M54 62H66M54 68H66"
TILT = 'transform="rotate(35 60 60)"'


def _ball(cut_w: float = 3.2) -> str:
    return (f'<g {TILT}><path class="f-ball" d="{BALL_PATH}"/>'
            f'<path class="s-cut" d="{LACES}" fill="none" stroke-width="{cut_w}" stroke-linecap="round"/>'
            f'<path class="s-cut" d="M47 40Q60 44 73 40M47 80Q60 76 73 80" fill="none" stroke-width="{cut_w * .8:.1f}"/></g>')


def mark(cls: str = "brand-mark") -> str:
    return _paint(f'<svg class="art {cls}" viewBox="{MARK_VIEWBOX}" width="28" height="21" aria-hidden="true">'
                  f'<path class="s-ink" d="{BRACKETS}" fill="none" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
                  f'{_ball()}</svg>')


def wordmark() -> str:
    return '<span class="brand-word">hike<em>2</em>vec</span>'


def favicon() -> str:
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='8 8 104 104'>"
           "<style>.k{stroke:#111110}@media (prefers-color-scheme:dark){.k{stroke:#f2f0eb}}</style>"
           f"<mask id='m'><g {TILT.replace(chr(34), chr(39))}><path d='{BALL_PATH}' fill='#fff'/>"
           f"<path d='{LACES}' stroke='#000' stroke-width='4' fill='none' stroke-linecap='round'/></g></mask>"
           f"<path class='k' d='{BRACKETS}' fill='none' stroke-width='10' stroke-linecap='round' stroke-linejoin='round'/>"
           f"<rect x='20' y='20' width='80' height='80' fill='{BALL}' mask='url(#m)'/></svg>")
    return "data:image/svg+xml," + svg.replace("#", "%23")


# ------------------------------------------------------------------ spot illustrations (120 x 120)
def _vector() -> str:
    return ('<g transform="rotate(35 54 60)"><path class="f-ball" d="M54 18C82 32 82 88 54 102C26 88 26 32 54 18Z"/>'
            '<path class="s-ink" d="M54 40V80M46 46H62M46 54H62M46 62H62M46 70H62" fill="none" stroke-width="4" stroke-linecap="round"/></g>'
            '<path class="s-ink" d="M14 60H104" stroke-width="5" stroke-linecap="round"/>'
            '<path class="f-ink s-ink" d="M99 49L113 60L99 71Z" stroke-width="3" stroke-linejoin="round"/>')


def _neural() -> str:
    layers = [[(27, 24), (47, 24), (73, 24), (93, 24)], [(38, 62), (60, 62), (82, 62)], [(49, 98), (71, 98)]]
    edges = "".join(f"M{p[0]} {p[1]}L{q[0]} {q[1]}" for A, B in zip(layers, layers[1:]) for p in A for q in B)
    out = f'<path class="s-ink" d="{edges}" fill="none" stroke-width="2.2" stroke-linecap="round" opacity=".9"/>'
    out += '<path class="s-ball" d="M15 24H105" stroke-width="12" stroke-linecap="round"/>'
    out += "".join(f'<circle class="f-cut" cx="{x}" cy="{y}" r="4"/>' for x, y in layers[0])
    out += "".join(f'<circle class="f-ink s-cut" cx="{x}" cy="{y}" r="6" stroke-width="2.5"/>' for x, y in layers[1])
    out += "".join(f'<circle class="f-blue s-cut" cx="{x}" cy="{y}" r="6.5" stroke-width="2.5"/>' for x, y in layers[2])
    return out


def _arc() -> str:
    """A pass: dots along an arc to a goalpost."""
    p0, p1, p2 = 98, 14, 46
    qa = 2 * (p2 - 2 * p1 + p0)
    qb = p2 - p0 - qa
    pts = [(10 + 70 * t, qa * t * t + qb * t + p0) for t in (k / 2000 * 0.92 for k in range(2001))]
    cum = [0.0]
    for p, q in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    dots, n = "", 8
    for i in range(n):
        target = cum[-1] * i / (n - 1)
        x, y = pts[min(range(len(cum)), key=lambda j: abs(cum[j] - target))]
        f = i / (n - 1)
        dots += f'<circle class="f-ink" cx="{_r(x)}" cy="{_r(y)}" r="{1.9 + 1.9 * f:.2f}" opacity="{0.45 + 0.55 * f:.2f}"/>'
    return (dots + '<path class="s-ink" d="M98 104V70M84 70H112M84 70V30M112 70V30" stroke-width="5" stroke-linecap="round" fill="none"/>'
            '<g transform="rotate(-30 80 46)"><path class="f-ball" d="M80 36C88 40 88 52 80 56C72 52 72 40 80 36Z"/>'
            '<path class="s-cut" d="M80 41V51M77 44H83M77 48H83" stroke-width="1.6" stroke-linecap="round"/></g>')


def _latent() -> str:
    a = math.radians(48)
    ex, ey = 60 - 40 * math.sin(a), 60 - 40 * math.cos(a)
    ex2 = 120 - ex
    nodes = [(60, 20), (60, 100), (20, 60), (100, 60)] + [(60 + sx * 40 * math.sin(a), 60 + sy * 40 * math.cos(a))
                                                          for sx in (-1, 1) for sy in (-1, 1)]
    pts = [(44, 44, 3.2), (78, 40, 2.4), (80, 79, 3.2), (41, 82, 2.4), (70, 50, 2.2), (49, 70, 2.2)]
    return (f'<circle class="f-soft s-ink" cx="60" cy="60" r="40" stroke-width="2.5"/>'
            f'<path class="s-ink" d="M20 60H100M60 20V100M{_r(ex)} {_r(ey)}Q50 60 {_r(ex)} {_r(120 - ey)}'
            f'M{_r(ex2)} {_r(ey)}Q70 60 {_r(ex2)} {_r(120 - ey)}" fill="none" stroke-width="2.5"/>'
            + "".join(f'<circle class="f-blue" cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in pts)
            + "".join(f'<circle class="f-ink s-cut" cx="{_r(x)}" cy="{_r(y)}" r="5" stroke-width="2.5"/>' for x, y in nodes)
            + '<circle class="f-ball s-cut" cx="60" cy="60" r="8" stroke-width="2.5"/>')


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
    # ball outline from the two cubic arcs, rotated 35 degrees about the center
    th = math.radians(35)

    def rot(px, py):
        dx, dy = px - 60, py - 60
        return 60 + dx * math.cos(th) - dy * math.sin(th), 60 + dx * math.sin(th) + dy * math.cos(th)

    def cubic(p0, p1, p2, p3, n=40):
        return [((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0],
                 (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
                for t in (i / n for i in range(n + 1))]
    outline = cubic((60, 31), (79, 41), (79, 79), (60, 89)) + cubic((60, 89), (41, 79), (41, 41), (60, 31))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon([tx(*rot(*p)) for p in outline], fill=255)
    lace = Image.new("L", (W, H), 0)
    ld = ImageDraw.Draw(lace)
    lw = round(3.2 * k)
    for a, b in (((60, 46), (60, 74)), ((54, 50), (66, 50)), ((54, 56), (66, 56)), ((54, 62), (66, 62)), ((54, 68), (66, 68))):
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
