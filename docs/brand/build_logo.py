"""Build the Pension+ logo files (decided 2026-11-27): the "seedling P" — an indigo P whose stem grows two
see-through green/teal leaves — followed by "ension" in Outfit Bold (converted to outlines, so no font is
needed) and a raised gold plus.

usage: python build_logo.py <path to Outfit variable TTF> [outdir]
Needs fonttools. Writes SVGs; PNGs are rendered separately (see README.md).
"""
import os
import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONT, OUT = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "svg"))
os.makedirs(OUT, exist_ok=True)

INDIGO, GOLD, GOLD_DARK = "#262a6e", "#d39a0c", "#f2c94c"
LEAF_A, LEAF_B, LEAF_A_DARK, LEAF_B_DARK = "#3aa57a", "#2bb3c0", "#8fdcaa", "#5cd0dc"

# The P, in its own 84 x 96 box; baseline at y = 96 (the stem's flat foot).
LEAF_L = "M22 33C11 31 4 22 5 9C17 10 24 19 22 33z"
LEAF_R = "M22 33C29 25 39 21 50 24C44 33 34 37 22 33z"
P_BODY = "M22 96V40H50A19 19 0 0 1 50 78H36"
FONT_SIZE, TEXT_X, BASELINE = 92.0, 82.0, 96.0
TRACKING = -0.015  # em
PLUS_SIZE, PLUS_BAR, PLUS_GAP, PLUS_LIFT = 0.32, 0.09, 0.04, 0.38  # em — the "raised" plus

font = instancer.instantiateVariableFont(TTFont(FONT), {"wght": 700})
glyphs, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
hmtx = font["hmtx"]
k = FONT_SIZE / upm


def word_paths(text: str, x0: float) -> tuple[str, float]:
    """Outline path data for `text` set from x0 on the baseline; returns (d, x after the last glyph)."""
    parts, x = [], x0
    for ch in text:
        name = cmap[ord(ch)]
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(TransformPen(pen, (k, 0, 0, -k, x, BASELINE)))
        parts.append(pen.getCommands())
        x += hmtx[name][0] * k + TRACKING * FONT_SIZE
    return " ".join(parts), x - TRACKING * FONT_SIZE


def plus(x_left: float, colour: str) -> tuple[str, float]:
    s, t = PLUS_SIZE * FONT_SIZE, PLUS_BAR * FONT_SIZE
    y_top = BASELINE - PLUS_LIFT * FONT_SIZE - s
    o, r = (s - t) / 2, t / 2
    return (f'<rect x="{x_left:.2f}" y="{y_top + o:.2f}" width="{s:.2f}" height="{t:.2f}" rx="{r:.2f}" fill="{colour}"/>'
            f'<rect x="{x_left + o:.2f}" y="{y_top:.2f}" width="{t:.2f}" height="{s:.2f}" rx="{r:.2f}" fill="{colour}"/>'), x_left + s


def leaves(a: str, b: str, gid: str, solid: bool = False) -> tuple[str, str]:
    if solid:  # one-colour versions: flat leaves
        return "", f'<path d="{LEAF_L}" fill="{a}"/><path d="{LEAF_R}" fill="{a}" fill-opacity="0.7"/>'
    grad = (f'<linearGradient id="{gid}" x1="0" y1="1" x2="1" y2="0">'
            f'<stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>')
    return grad, f'<path d="{LEAF_L}" fill="url(#{gid})" fill-opacity="0.88"/><path d="{LEAF_R}" fill="url(#{gid})" fill-opacity="0.68"/>'


def p_body(colour: str, width: float = 15) -> str:
    return f'<path d="{P_BODY}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="butt" stroke-linejoin="round"/>'


def svg(w: float, h: float, body: str, defs: str = "", title: str = "Pension+", vb: str | None = None, size: tuple | None = None) -> str:
    vb = vb or f"0 0 {w:.2f} {h:.2f}"
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
    d = f"<defs>{defs}</defs>" if defs else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"{dims} role="img" aria-label="{title}">'
            f"<title>{title}</title>{d}{body}</svg>\n")


def write(name: str, content: str) -> None:
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", name)


text_d, text_end = word_paths("ension", TEXT_X)
plus_x = text_end + PLUS_GAP * FONT_SIZE
W, H = plus_x + PLUS_SIZE * FONT_SIZE + 6, 100

# ---- full logo ------------------------------------------------------------------------------
variants = {
    "pensionplus-logo.svg": (INDIGO, INDIGO, GOLD, LEAF_A, LEAF_B, False),
    "pensionplus-logo-on-dark.svg": ("#ffffff", "#ffffff", GOLD_DARK, LEAF_A_DARK, LEAF_B_DARK, False),
    "pensionplus-logo-indigo.svg": (INDIGO, INDIGO, INDIGO, INDIGO, INDIGO, True),
    "pensionplus-logo-white.svg": ("#ffffff", "#ffffff", "#ffffff", "#ffffff", "#ffffff", True),
    "pensionplus-logo-black.svg": ("#000000", "#000000", "#000000", "#000000", "#000000", True),
}
for name, (p_col, text_col, plus_col, la, lb, solid) in variants.items():
    grad, leaf = leaves(la, lb, "leaf", solid)
    plus_svg, _ = plus(plus_x, plus_col)
    body = f'{leaf}{p_body(p_col)}<path d="{text_d}" fill="{text_col}"/>{plus_svg}'
    write(name, svg(W, H, body, grad))

# ---- symbol: the P alone --------------------------------------------------------------------
SYM_VB = "0 0 84 100"
for name, (p_col, la, lb, solid) in {
    "pensionplus-symbol.svg": (INDIGO, LEAF_A, LEAF_B, False),
    "pensionplus-symbol-on-dark.svg": ("#ffffff", LEAF_A_DARK, LEAF_B_DARK, False),
    "pensionplus-symbol-indigo.svg": (INDIGO, INDIGO, INDIGO, True),
    "pensionplus-symbol-white.svg": ("#ffffff", "#ffffff", "#ffffff", True),
    "pensionplus-symbol-black.svg": ("#000000", "#000000", "#000000", True),
}.items():
    grad, leaf = leaves(la, lb, "leaf", solid)
    write(name, svg(84, 100, leaf + p_body(p_col), grad, "Pension+ symbol", SYM_VB))

# ---- app icon (rounded indigo square) and favicon ----------------------------------------------
# 512 box: the P (84 x 100 box) scaled 3.2x and centred.
s, ox, oy = 3.2, (512 - 84 * 3.2) / 2 + 8, (512 - 100 * 3.2) / 2
icon_body = (f'<rect width="512" height="512" rx="116" fill="{INDIGO}"/>'
             f'<g transform="translate({ox:.1f} {oy:.1f}) scale({s})">'
             f'<path d="{LEAF_L}" fill="{LEAF_A_DARK}"/><path d="{LEAF_R}" fill="{LEAF_B_DARK}" fill-opacity="0.85"/>'
             f'{p_body("#ffffff")}</g>')
write("pensionplus-app-icon.svg", svg(512, 512, icon_body, title="Pension+ app icon"))
# Favicon: one leaf, heavier stroke, so it holds at 16-32 px.
fav_body = (f'<rect width="64" height="64" rx="14" fill="{INDIGO}"/>'
            f'<g transform="translate(14 4) scale(0.56)">'
            f'<path d="{LEAF_L}" fill="{LEAF_A_DARK}"/>{p_body("#ffffff", 19)}</g>')
write("favicon.svg", svg(64, 64, fav_body, title="Pension+"))
print(f"logo box {W:.1f} x {H}")
