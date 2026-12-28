"""Draws the numbered contribution graphs in the jamiu.tech Swiss-grid + amber-orange palette."""

from datetime import date, timedelta
from math import ceil

from svgkit import Svg, contrast, fmt, text_width


def sunday_of(d):
    return d - timedelta(days=(d.weekday() + 1) % 7)


def range_of(key, today, first_day):
    if key == "6m":
        return sunday_of(today) - timedelta(weeks=25), today, "in the last 6 months"
    if key == "12m":
        return first_day, today, "in the last 12 months"
    y = int(key)
    return date(y, 1, 1), min(date(y, 12, 31), today), f"in {y}"


def cells_of(days, start, end):
    out = []
    d = start
    while d <= end:
        out.append((d, int(days.get(d.isoformat(), 0))))
        d += timedelta(days=1)
    return out


def level_of(count, top):
    if count <= 0 or top <= 0:
        return 0
    ratio = count / top
    if ratio <= 0.15:
        return 1
    if ratio <= 0.35:
        return 2
    if ratio <= 0.65:
        return 3
    return 4


def ink_on(fill_hex):
    dark_ink = "#0a0a0a"
    light_ink = "#f2f0ec"
    return dark_ink if contrast(fill_hex, dark_ink) >= contrast(fill_hex, light_ink) else light_ink


def count_text(count, maxw, size):
    txt = f"{count / 1000:.1f}k" if count >= 1000 else str(count)
    while text_width(txt, "g500", size) > maxw and size > 7:
        size -= 0.5
    return txt, size


class Dim:
    def __init__(self, W, pad, px, py, cw, ch, rx, label, head, rows=1, num=10.5, side=False):
        self.W = W
        self.pad = pad
        self.px = px
        self.py = py
        self.cw = cw
        self.ch = ch
        self.rx = rx
        self.label = label
        self.head = head
        self.rows = rows
        self.num = num
        self.side = side


DESKTOP_6M = Dim(880, 26, 31.4, 31.4, 27.6, 27.6, 2, 11, 20, rows=1, num=10.5)
DESKTOP_YEAR = Dim(880, 26, 30.2, 30.2, 26.6, 26.6, 2, 11, 18, rows=2, num=9.5)
PHONE_6M = Dim(440, 18, 49, 39, 43, 33, 2, 11, 20, rows=1, num=12.5, side=True)
PHONE_YEAR = Dim(440, 16, 28.0, 28.0, 24.8, 24.8, 2, 10.5, 18, rows=4, num=9)

SIDE_LABELS = 42
BLOCK_GAP = 16


def ncols_of(cells, start):
    return (cells[-1][0] - sunday_of(start)).days // 7 + 1


def block_h(dim, ncols):
    if dim.side:
        return dim.label + 10 + ncols * dim.py
    return dim.label + 10 + 7 * dim.py


def draw_grid(s, dim, x, y, inner_w, cells, start):
    top = max((c for _, c in cells), default=0)
    levels = [s.col(f"heat_{k}") for k in range(5)]
    base = sunday_of(start)
    ncols = ncols_of(cells, start)
    per = ceil(ncols / dim.rows)
    by = y

    for r in range(dim.rows):
        c0 = r * per
        n = min(ncols, c0 + per) - c0
        grid_w = (7 * dim.px - (dim.px - dim.cw) + SIDE_LABELS) if dim.side else (n * dim.px - (dim.px - dim.cw))
        gx = x + max(0, (inner_w - grid_w) / 2) + (SIDE_LABELS if dim.side else 0)
        gy = by + dim.label + 10

        if dim.side:
            for k, letter in enumerate("SMTWTFS"):
                s.text(gx + k * dim.px + dim.cw / 2, by + dim.label - 1, letter, "g400", 10, "subtle", "middle")

        last_end, prev_month = -999, None
        for col in range(c0, c0 + n):
            mid = min(max(base + timedelta(days=7 * col + 3), start), cells[-1][0])
            if mid.month == prev_month:
                continue
            if dim.side:
                ly = gy + (col - c0) * dim.py + dim.ch / 2 + 4
                if ly > last_end + 18:
                    s.text(x, ly, mid.strftime("%b").upper(), "g400", dim.label, "muted")
                    last_end, prev_month = ly, mid.month
            else:
                lx = gx + (col - c0) * dim.px
                if lx > last_end + 8:
                    s.text(lx, by + dim.label, mid.strftime("%b").upper(), "g400", dim.label, "muted")
                    last_end, prev_month = lx + text_width("MAR", "g400", dim.label), mid.month

        # Cells (sharp minimal Swiss geometry rx=2)
        rects = []
        for d, cnt in cells:
            col = (d - base).days // 7
            row = (d.weekday() + 1) % 7
            if not (c0 <= col < c0 + n):
                continue
            cx = gx + (row if dim.side else (col - c0)) * dim.px
            cy = gy + ((col - c0) if dim.side else row) * dim.py
            fill = levels[level_of(cnt, top)]
            rects.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{dim.cw}" height="{dim.ch}" '
                f'rx="{dim.rx}" fill="{fill}"/>'
            )
        s.add("".join(rects))

        # Exact contribution counts printed inside every active cell
        if dim.num:
            for d, cnt in cells:
                if cnt <= 0:
                    continue
                col = (d - base).days // 7
                row = (d.weekday() + 1) % 7
                if not (c0 <= col < c0 + n):
                    continue
                cx = gx + (row if dim.side else (col - c0)) * dim.px
                cy = gy + ((col - c0) if dim.side else row) * dim.py
                txt, size = count_text(cnt, dim.cw - 3, dim.num)
                fill = levels[level_of(cnt, top)]
                ink = ink_on(fill)
                s.text(
                    cx + dim.cw / 2,
                    cy + dim.ch / 2 + size * 0.35,
                    txt,
                    "g600",
                    size,
                    ink,
                    "middle",
                )

        by += block_h(dim, per if dim.side else n) + BLOCK_GAP

    return by - BLOCK_GAP, levels


def graph_svg(t, dim, days, start, end, words, note="contributions per day", sec_label="03 — ACTIVITY"):
    cells = cells_of(days, start, end)
    total = sum(c for _, c in cells)
    total_str = fmt(total)
    unit = "contribution" if total == 1 else "contributions"
    title = f"{total_str} {unit} {words}"
    phone = dim.W == 440
    outer = 6
    header_h = 38

    per = ceil(ncols_of(cells, start) / dim.rows)
    bh = block_h(dim, per)
    h = 2 * outer + header_h + 18 + dim.rows * bh + (dim.rows - 1) * BLOCK_GAP + 14 + 18 + 20

    s = Svg(dim.W, int(h), t, title)
    fx, fy, fw, fh = s.frame(pad_outer=outer, fill="card", stroke="border", dots=True)

    # Top Swiss bar: section label left, bold amber total right
    s.text(fx + dim.pad, fy + 23, sec_label, "g500", 11, "text", tracking="0.06em")
    if phone:
        s.text(fx + fw - dim.pad, fy + 23, f"{total_str} TOTAL", "g600", 10.5, "accent", "end")
    else:
        right_str = f"{unit} {words}"
        rw = text_width(right_str, "g400", 11)
        s.text(fx + fw - dim.pad, fy + 23, right_str, "g400", 11, "muted", "end")
        s.text(fx + fw - dim.pad - rw - 8, fy + 23, total_str, "g700", 12.5, "accent", "end")
    s.line(fx, fy + header_h, fx + fw, fy + header_h, stroke="border")

    inner_w = fw - 2 * dim.pad
    bottom, levels = draw_grid(s, dim, fx + dim.pad, fy + header_h + 18, inner_w, cells, start)

    # Footer: note left, legend right
    fy_foot = bottom + 20
    s.text(fx + dim.pad, fy_foot, note, "g400", 10.5, "subtle")

    sq = 11
    sq_gap = 4
    less_w = text_width("less", "g400", 10.5)
    more_w = text_width("more", "g400", 10.5)
    legend_w = less_w + 8 + 5 * sq + 4 * sq_gap + 8 + more_w
    lx = fx + fw - dim.pad - legend_w
    lx += s.text(lx, fy_foot, "less", "g400", 10.5, "subtle") + 8
    for k in range(5):
        s.rect(lx + k * (sq + sq_gap), fy_foot - sq + 2, sq, sq, levels[k], 1.5)
    s.text(lx + 5 * sq + 4 * sq_gap + 8, fy_foot, "more", "g400", 10.5, "subtle")

    return s, total, title


def graph_specs(data, today):
    c = data["contrib"]
    first = date.fromisoformat(c["grid_first"])
    specs = [("6m", None), ("12m", "Last 12 months")]
    for y in range(today.year, c["since_year"] - 1, -1):
        specs.append((str(y), str(y)))
    out = []
    for key, summary in specs:
        start, end, words = range_of(key, today, first)
        out.append((key, summary, start, end, words))
    return out


def make_graphs(t, data, today):
    svgs = {}
    info = {}
    days = data["contrib"]["days"]
    for key, _, start, end, words in graph_specs(data, today):
        wide = key == "6m"
        sec = "03 — ACTIVITY" if wide else f"03 — {key.upper()}"
        for suffix, dim in (
            ("", DESKTOP_6M if wide else DESKTOP_YEAR),
            ("-phone", PHONE_6M if wide else PHONE_YEAR),
        ):
            s, total, title = graph_svg(
                t, dim, days, start, end, words,
                note="per day" if suffix else "contributions per day",
                sec_label=sec,
            )
            svgs[f"graph-{key}{suffix}-{t}.svg"] = s
            info[key] = (total, title)
    return svgs, info
