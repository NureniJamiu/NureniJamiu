"""Minimal Swiss-grid SVG builder with embedded subset GeistMono WOFF2 fonts."""

import base64
import io
import json
import os
from collections import defaultdict
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
TOK = json.load(open(os.path.join(HERE, "tokens.json"), encoding="utf8"))

FONTS = {
    "g400": ("GM", 400, "GeistMono-400.ttf"),
    "g500": ("GM", 500, "GeistMono-500.ttf"),
    "g600": ("GM", 600, "GeistMono-600.ttf"),
    "g700": ("GM", 700, "GeistMono-700.ttf"),
}

_tt_cache = {}


def _tt(font_key):
    if font_key not in _tt_cache:
        _tt_cache[font_key] = TTFont(os.path.join(HERE, "fonts", FONTS[font_key][2]))
    return _tt_cache[font_key]


def text_width(s, font, size):
    tt = _tt(font)
    cmap = tt.getBestCmap()
    hmtx = tt["hmtx"]
    upm = tt["head"].unitsPerEm
    w = 0
    for ch in s:
        g = cmap.get(ord(ch))
        w += hmtx[g][0] if g else upm * 0.6
    return w * size / upm


def wrap(s, font, size, maxw):
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if text_width(cand, font, size) <= maxw or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _subset_b64(font_key, chars):
    path = os.path.join(HERE, "fonts", FONTS[font_key][2])
    f = TTFont(path, recalcTimestamp=False)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars)) + " ")
    sub.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def _lum(hexc):
    c = [int(hexc[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def fmt(n):
    return f"{int(n):,}"


class Svg:
    def __init__(self, w, h, theme, label):
        self.w, self.h, self.theme, self.label = w, h, theme, label
        self.c = TOK["color"][theme]
        self.parts, self.defs = [], []
        self.used = defaultdict(set)
        self._id = 0

    def uid(self, prefix="i"):
        self._id += 1
        return f"{prefix}{self._id}"

    def col(self, key):
        return self.c.get(key, key)

    def add(self, snippet):
        self.parts.append(snippet)

    def rect(self, x, y, w, h, fill="card", r=0, stroke=None, sw=1, extra=""):
        st = f' stroke="{self.col(stroke)}" stroke-width="{sw}"' if stroke else ""
        ex = f" {extra}" if extra else ""
        self.add(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'rx="{r}" fill="{self.col(fill)}"{st}{ex}/>'
        )

    def line(self, x1, y1, x2, y2, stroke="border", sw=1, dash=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{self.col(stroke)}" stroke-width="{sw}"{da}/>'
        )

    def crosshair(self, cx, cy, arm=4.5, stroke="tick", sw=1):
        self.line(cx - arm, cy, cx + arm, cy, stroke=stroke, sw=sw)
        self.line(cx, cy - arm, cx, cy + arm, stroke=stroke, sw=sw)

    def frame(self, pad_outer=6, fill="card", stroke="border", dots=True, opacity=None, accent_top=False):
        """Architectural Swiss-grid panel with hairline border and '+' corner crosshairs."""
        x = pad_outer
        y = pad_outer
        w = self.w - 2 * pad_outer
        h = self.h - 2 * pad_outer
        self.rect(x, y, w, h, fill, 0, stroke, 1)
        if dots:
            pid = self.uid("d")
            op = opacity if opacity is not None else (0.55 if self.theme == "light" else 0.45)
            self.defs.append(
                f'<pattern id="{pid}" width="16" height="16" patternUnits="userSpaceOnUse">'
                f'<circle cx="8" cy="8" r="0.85" fill="{self.col("dot")}" opacity="{op}"/>'
                f"</pattern>"
            )
            self.add(
                f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="{w - 2:.1f}" height="{h - 2:.1f}" '
                f'fill="url(#{pid})"/>'
            )
        if accent_top:
            self.rect(x, y, w, 2, "accent", 0)
        # Corner '+' crosshairs matching jamiu.tech
        for cx, cy in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
            self.crosshair(cx, cy, arm=4.5, stroke="tick", sw=1)
        return x, y, w, h

    def jn_mark(self, x, y, px=3.2):
        """Pixel-block JN monogram inspired by the jamiu.tech sticky header."""
        grid = [
            "###.##..#",
            "..#.#.#.#",
            "..#.#..##",
            "#.#.#...#",
            "###.#...#",
        ]
        fill = self.col("text")
        rects = []
        for ry, row in enumerate(grid):
            for rx, ch in enumerate(row):
                if ch == "#":
                    rects.append(
                        f'<rect x="{x + rx * px:.1f}" y="{y + ry * px:.1f}" '
                        f'width="{px:.1f}" height="{px:.1f}" fill="{fill}"/>'
                    )
        self.add("".join(rects))
        return len(grid[0]) * px

    def text(self, x, y, s, font="g500", size=12, fill="text", anchor="start", extra="", tracking=None):
        self.used[font].update(s)
        fam, wt, _ = FONTS[font]
        ls = f' letter-spacing="{tracking}"' if tracking else ""
        ex = f" {extra}" if extra else ""
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-weight="{wt}" '
            f'font-size="{size}" fill="{self.col(fill)}" text-anchor="{anchor}"{ls}{ex}>{escape(s)}</text>'
        )
        return text_width(s, font, size)

    def tag(self, x, y, label, fill="subcard", stroke="border", tcol="muted", font="g400", size=10.5, h=22, pad=8):
        w = text_width(label, font, size) + pad * 2
        self.rect(x, y, w, h, fill, 0, stroke, 1 if stroke else 0)
        self.text(x + w / 2, y + h / 2 + size * 0.35, label, font, size, tcol, "middle")
        return w

    def render(self):
        faces = []
        for k, chars in sorted(self.used.items()):
            fam, wt, _ = FONTS[k]
            b64 = _subset_b64(k, chars)
            faces.append(
                f"@font-face{{font-family:{fam};font-weight:{wt};"
                f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
            )
        css = "".join(faces)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.label)}">'
            f"<title>{escape(self.label)}</title>"
            f'<defs><style>{css}</style>{"".join(self.defs)}</defs>'
            f'{"".join(self.parts)}</svg>'
        )

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf8") as f:
            f.write(self.render())
