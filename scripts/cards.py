"""Renders the jamiu.tech Swiss-grid hero, On GitHub KPI strip, and featured project cards."""

from datetime import date

from svgkit import Svg, fmt, text_width, wrap

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "JavaScript": "#eab308",
    "Go": "#00add8",
    "Rust": "#dea584",
    "C++": "#f34b7d",
    "Python": "#3572a5",
    "HTML": "#e34c26",
    "CSS": "#663399",
}


def _month_label(ym):
    d = date(int(ym[:4]), int(ym[5:7]), 1)
    return d.strftime("%b %Y").upper()


def _date_label(iso_d):
    d = date.fromisoformat(iso_d)
    return f"{d.day:02d} {d.strftime('%b %Y').upper()}"


def hero_card(t, profile, meta, phone=False):
    W = 440 if phone else 880
    outer = 6
    pad = 22 if phone else 34
    inner_w = W - 2 * outer - 2 * pad
    sum_size = 12 if phone else 13
    sum_lines = wrap(profile["summary"], "g400", sum_size, inner_w)
    stack = profile.get("stack", [])

    pill_h = 22
    pill_gap = 6
    rows = 1
    cx = 0
    for item in stack:
        pw = text_width(item, "g400", 10.5) + 16
        if cx > 0 and cx + pw > inner_w:
            rows += 1
            cx = 0
        cx += pw + pill_gap
    stack_h = rows * pill_h + (rows - 1) * pill_gap

    header_h = 40
    body_h = 24 + (32 if phone else 38) + 22 + 22 + len(sum_lines) * (20 if phone else 22) + 22 + stack_h + 26
    H = 2 * outer + header_h + body_h

    s = Svg(W, H, t, f"{profile['name']} — {profile['role']}")
    fx, fy, fw, fh = s.frame(pad_outer=outer, fill="card", stroke="border", dots=True, accent_top=True)

    # Top Swiss bar (pixel JN monogram + / PROFILE on left, location + repos on right)
    mw = s.jn_mark(fx + pad, fy + 12, px=3.0)
    s.text(fx + pad + mw + 10, fy + 24, "/ PROFILE", "g400", 11, "subtle", tracking="0.08em")
    if not phone:
        meta_txt = f"01 — ABOUT  ·  {meta.get('public_repos', 0)} REPOS"
        s.text(fx + fw - pad, fy + 24, meta_txt, "g400", 10.5, "subtle", "end", tracking="0.06em")
    s.line(fx, fy + header_h, fx + fw, fy + header_h, stroke="border")

    # Body
    y = fy + header_h + (28 if phone else 36)
    s.text(fx + pad, y, profile["name"], "g700", 24 if phone else 32, "text", tracking="-0.03em")
    if not phone:
        nw = text_width(profile["name"], "g700", 32) * 0.96
        s.text(fx + pad + nw + 14, y - 2, profile["aka"], "g400", 12, "accent")

    # Role + tagline
    y += 22 if phone else 24
    if phone:
        s.text(fx + pad, y, f"{profile['aka']}  ·  {profile['role']}", "g400", 11, "accent")
    else:
        role_prefix = f"{profile['role']} · {profile['location']} ·"
        rw = s.text(fx + pad, y, role_prefix, "g400", 12, "muted")
        s.text(fx + pad + rw + 8, y, profile["tagline"], "g400", 12, "subtle")

    # Summary
    y += 24 if phone else 28
    for line in sum_lines:
        s.text(fx + pad, y, line, "g400", sum_size, "text")
        y += 20 if phone else 22

    # Stack tags (sharp hairline Swiss rectangles)
    y += 12
    px, py = fx + pad, y
    for item in stack:
        pw = text_width(item, "g400", 10.5) + 16
        if px > fx + pad and px + pw > fx + fw - pad:
            px = fx + pad
            py += pill_h + pill_gap
        s.tag(px, py, item, fill="subcard", stroke="border", tcol="muted", font="g400", size=10.5, h=pill_h, pad=8)
        px += pw + pill_gap

    return s


def github_card(t, data, today, phone=False):
    c = data["contrib"]
    last_total = c["last_year_total"]
    bm = c["best_month"]
    bd = c["best_day"]
    streak = c["streaks"]["current"]

    W = 440 if phone else 880
    outer = 6
    pad = 20 if phone else 28
    gap = 10 if phone else 14
    header_h = 38
    updated = _date_label(today.isoformat())

    if phone:
        ch = 88
        H = 2 * outer + header_h + 18 + 3 * ch + 2 * gap + 20
        s = Svg(W, H, t, f"On GitHub: {fmt(last_total)} contributions in the last year")
        fx, fy, fw, fh = s.frame(pad_outer=outer, fill="card", stroke="border", dots=True)
        s.text(fx + pad, fy + 23, "02 — ON GITHUB", "g500", 11, "text", tracking="0.06em")
        s.text(fx + fw - pad, fy + 23, updated, "g400", 10, "subtle", "end")
        s.line(fx, fy + header_h, fx + fw, fy + header_h, stroke="border")

        items = [
            (fmt(last_total), "CONTRIBUTIONS · LAST 12M", True),
            (fmt(bm["total"]), f"BEST MONTH · {_month_label(bm['ym'])}", False),
            (fmt(bd["total"]), f"SINGLE-DAY RECORD · {_date_label(bd['date'])}", False),
        ]
        y = fy + header_h + 18
        cw = fw - 2 * pad
        for val, lbl, is_accent in items:
            fill = "accent" if is_accent else "subcard"
            stroke = "accent" if is_accent else "border"
            val_col = "accent_ink" if is_accent else "text"
            lbl_col = "accent_ink" if is_accent else "muted"
            s.rect(fx + pad, y, cw, ch, fill, 0, stroke, 1)
            s.text(fx + pad + 18, y + 44, val, "g700", 30, val_col, tracking="-0.03em")
            s.text(fx + pad + 18, y + 66, lbl, "g400", 10.5, lbl_col, tracking="0.04em")
            y += ch + gap
        return s

    ch = 108
    H = 2 * outer + header_h + 20 + ch + 22
    s = Svg(W, H, t, f"On GitHub: {fmt(last_total)} contributions in the last year")
    fx, fy, fw, fh = s.frame(pad_outer=outer, fill="card", stroke="border", dots=True)

    s.text(fx + pad, fy + 23, "02 — ON GITHUB", "g500", 11, "text", tracking="0.06em")
    right_note = f"{streak}D STREAK  ·  REDRAWN NIGHTLY  ·  {updated}" if streak > 0 else f"REDRAWN NIGHTLY  ·  {updated}"
    s.text(fx + fw - pad, fy + 23, right_note, "g400", 10.5, "subtle", "end", tracking="0.04em")
    s.line(fx, fy + header_h, fx + fw, fy + header_h, stroke="border")

    cw = (fw - 2 * pad - 2 * gap) / 3
    items = [
        (fmt(last_total), "contributions in", "the last year", True),
        (fmt(bm["total"]), "most productive month", _month_label(bm["ym"]), False),
        (fmt(bd["total"]), "record for a single day", _date_label(bd["date"]), False),
    ]
    y = fy + header_h + 20
    for i, (val, l1, l2, is_accent) in enumerate(items):
        x = fx + pad + i * (cw + gap)
        fill = "accent" if is_accent else "subcard"
        stroke = "accent" if is_accent else "border"
        val_col = "accent_ink" if is_accent else "text"
        lbl_col = "accent_ink" if is_accent else "muted"
        s.rect(x, y, cw, ch, fill, 0, stroke, 1)
        s.text(x + 20, y + 48, val, "g700", 34, val_col, tracking="-0.03em")
        s.text(x + 20, y + 73, l1, "g400", 11, lbl_col)
        s.text(x + 20, y + 89, l2, "g400", 10.5, lbl_col, tracking="0.04em")

    return s


def project_card(t, item, repo_info, idx=0, phone=False):
    W = 440
    H = 160 if phone else 164
    outer = 6
    pad = 20
    title = item["title"]
    period = item.get("period", "")
    summary = item.get("summary") or repo_info.get("description") or ""
    lang = repo_info.get("language") or ""
    stars = repo_info.get("stars", 0)
    lines = wrap(summary, "g400", 11.5, W - 2 * outer - 2 * pad)[:3]

    s = Svg(W, H, t, f"{title}: {summary}")
    fx, fy, fw, fh = s.frame(pad_outer=outer, fill="card", stroke="border", dots=False)

    # Top row: number + title + arrow
    num = f"04.{idx + 1}"
    nw = s.text(fx + pad, fy + 30, num, "g400", 10.5, "accent")
    s.text(fx + pad + nw + 10, fy + 30, title, "g600", 15, "text", tracking="-0.02em")
    s.text(fx + fw - pad, fy + 30, "↗", "g400", 13, "accent", "end")

    s.line(fx, fy + 44, fx + fw, fy + 44, stroke="border")

    # Summary lines
    y = fy + 68
    for line in lines:
        s.text(fx + pad, y, line, "g400", 11.5, "muted")
        y += 18

    # Footer row
    foot_y = fy + fh - 16
    px = fx + pad
    if lang:
        lcol = LANG_COLORS.get(lang, s.col("muted"))
        s.add(f'<rect x="{px:.1f}" y="{foot_y - 7:.1f}" width="6" height="6" fill="{lcol}"/>')
        px += 12
        px += s.text(px, foot_y, lang, "g400", 10.5, "muted") + 14
    if stars > 0:
        px += s.text(px, foot_y, f"★ {stars}", "g400", 10.5, "muted") + 14
    if period:
        s.text(fx + fw - pad, foot_y, period, "g400", 10, "subtle", "end")

    return s
