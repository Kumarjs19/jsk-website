"""Generate SVG logos (text converted to outlines, so they render the same everywhere)."""
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import sys, os
SRC = sys.argv[1]; OUT = sys.argv[2]

def inst(wght):
    f = TTFont(SRC)
    return instancer.instantiateVariableFont(f, {"wght": wght, "opsz": 32} if "opsz" in [a.axisTag for a in f["fvar"].axes] else {"wght": wght})

def text_path(font, text, size, x, y, tracking=0):
    gs = font.getGlyphSet(); cmap = font.getBestCmap(); upm = font["head"].unitsPerEm
    s = size / upm; cx = x; d = []
    for ch in text:
        gn = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        tp = TransformPen(pen, (s, 0, 0, -s, cx, y))
        gs[gn].draw(tp)
        d.append(pen.getCommands())
        cx += gs[gn].width * s + tracking
    return " ".join(d), cx

bold = inst(800); semi = inst(600)
jsk, jsk_end = text_path(bold, "JSK", 40, 52, 40, tracking=-0.5)
tech, tech_end = text_path(semi, "TECHNOLOGIES", 9.2, 53.5, 56, tracking=2.9)
w = max(jsk_end, tech_end) + 4

def mark():
    # orange disc with a white cut-diamond: nods to diamond tooling and to a wafer
    return ('<circle cx="22" cy="34" r="22" fill="#EA580C"/>'
            '<path d="M22 14 L36 30 L22 54 L8 30 Z" fill="#fff"/>'
            '<path d="M8 30 H36 M15 22 L22 30 L29 22 M22 30 V54" fill="none" stroke="#EA580C" stroke-width="1.6" stroke-linejoin="round"/>')

def logo(text_fill, sub_fill):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} 68" width="{w:.0f}" height="68" role="img" aria-label="JSK Technologies">'
            f'{mark()}<path d="{jsk}" fill="{text_fill}"/><path d="{tech}" fill="{sub_fill}"/></svg>')

open(f"{OUT}/logo-on-dark.svg", "w").write(logo("#FFFFFF", "#FDBA74"))
open(f"{OUT}/logo-on-light.svg", "w").write(logo("#0F1720", "#C2410C"))

# favicon: orange rounded square with the J outline
j, _ = text_path(bold, "J", 46, 0, 0)
from fontTools.pens.boundsPen import BoundsPen
gs = bold.getGlyphSet(); bp = BoundsPen(gs); gs[bold.getBestCmap()[ord("J")]].draw(bp)
xmin, ymin, xmax, ymax = bp.bounds; s = 46 / bold["head"].unitsPerEm
jw, jh = (xmax - xmin) * s, (ymax - ymin) * s
tx = 32 - jw / 2 - xmin * s; ty = 32 + jh / 2 + ymin * s
jp, _ = text_path(bold, "J", 46, tx, ty)
fav = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#EA580C"/>'
       f'<path d="{jp}" fill="#fff"/></svg>')
open(f"{OUT}/favicon.svg", "w").write(fav)
print("ok", round(w,1))
