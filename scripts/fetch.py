"""Fetches public GitHub contribution calendar and repository stats for the profile README."""

import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, timedelta
from html.parser import HTMLParser

UA = "nurenijamiu-profile-build (github.com/NureniJamiu/NureniJamiu)"


class FetchError(Exception):
    pass


class _CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells = []
        self.tips = {}
        self.heading = []
        self._tip_for = None
        self._tip_buf = []
        self._in_heading = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and a.get("data-date"):
            self.cells.append((a["data-date"], a.get("id"), int(a.get("data-level") or 0)))
        elif tag == "tool-tip" and a.get("for"):
            self._tip_for = a["for"]
            self._tip_buf = []
        elif tag == "h2" and a.get("id") == "js-contribution-activity-description":
            self._in_heading = True

    def handle_data(self, data):
        if self._tip_for is not None:
            self._tip_buf.append(data)
        if self._in_heading:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self._tip_for is not None:
            self.tips[self._tip_for] = " ".join("".join(self._tip_buf).split())
            self._tip_for = None
        elif tag == "h2":
            self._in_heading = False


def _http_get(url, token=None):
    headers = {"User-Agent": UA}
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf8")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise FetchError(f"{url}: {e}") from e


def parse_calendar(html):
    p = _CalendarParser()
    p.feed(html)
    m = re.search(r"([\d,]+)\s+contributions?", " ".join("".join(p.heading).split()))
    if not m:
        raise FetchError("contribution heading not found")
    heading = int(m.group(1).replace(",", ""))
    if not p.cells:
        raise FetchError("no calendar cells found")
    days = []
    for d, cid, level in p.cells:
        tip = p.tips.get(cid)
        if tip is None:
            raise FetchError(f"missing tooltip for {d}")
        tm = re.match(r"(No|[\d,]+) contributions? on", tip)
        if not tm:
            raise FetchError(f"unreadable tooltip for {d}: {tip!r}")
        count = 0 if tm.group(1) == "No" else int(tm.group(1).replace(",", ""))
        days.append((d, count, level))
    return {"heading": heading, "days": days}


def compute_streaks(days, today):
    iso = lambda d: d.isoformat()
    d = today if days.get(iso(today), 0) > 0 else today - timedelta(days=1)
    cur = 0
    while days.get(iso(d), 0) > 0:
        cur += 1
        d -= timedelta(days=1)
    best = 0
    run = 0
    prev = None
    for k in sorted(k for k, v in days.items() if v > 0 and k <= iso(today)):
        dk = date.fromisoformat(k)
        if prev is not None and (dk - prev).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
        prev = dk
    return {"current": cur, "longest": best}


def fetch_contributions(user, created_year, today, cached_years=None, token=None):
    cached_years = dict(cached_years or {})
    base = f"https://github.com/users/{user}/contributions"
    last = parse_calendar(_http_get(base, token=token))
    all_days = {}
    years_out = dict(cached_years)
    for y in range(created_year, today.year + 1):
        key = str(y)
        if y < today.year and key in cached_years:
            yr_days = cached_years[key]
        else:
            url = f"{base}?from={y}-01-01&to={y}-12-31"
            parsed = parse_calendar(_http_get(url, token=token))
            yr_days = {d: c for d, c, _ in parsed["days"]}
            years_out[key] = yr_days
        for d, c in yr_days.items():
            all_days[d] = c

    # Ensure last-year window has exact cell mapping too
    last_window = sorted(d for d, _, _ in last["days"])
    for d, c, _ in last["days"]:
        all_days[d] = c

    first_day = last_window[0] if last_window else (today - timedelta(days=364)).isoformat()
    last_day = last_window[-1] if last_window else today.isoformat()
    last_year_days = {d: all_days.get(d, 0) for d in last_window}
    last_year_total = sum(last_year_days.values())

    # Best month in the last year
    by_month = {}
    for d_iso, c in last_year_days.items():
        ym = d_iso[:7]
        by_month[ym] = by_month.get(ym, 0) + c
    best_ym, best_month_total = max(by_month.items(), key=lambda kv: kv[1]) if by_month else (today.strftime("%Y-%m"), 0)

    # Best single day in the last year
    best_day_iso, best_day_total = max(last_year_days.items(), key=lambda kv: kv[1]) if last_year_days else (today.isoformat(), 0)

    streaks = compute_streaks(all_days, today)

    contrib = {
        "since_year": created_year,
        "days": all_days,
        "grid_first": first_day,
        "grid_last": last_day,
        "last_year_total": last_year_total,
        "best_month": {"ym": best_ym, "total": best_month_total},
        "best_day": {"date": best_day_iso, "total": best_day_total},
        "streaks": streaks,
    }
    return contrib, years_out


def fetch_repos(user, token=None):
    repos = {}
    page = 1
    while True:
        url = f"https://api.github.com/users/{user}/repos?per_page=100&page={page}&type=owner"
        raw = _http_get(url, token=token)
        batch = json.loads(raw)
        if not batch:
            break
        for r in batch:
            repos[r["name"]] = {
                "name": r["name"],
                "description": r.get("description") or "",
                "language": r.get("language") or "",
                "stars": int(r.get("stargazers_count") or 0),
                "forks": int(r.get("forks_count") or 0),
                "updated_at": (r.get("pushed_at") or r.get("updated_at") or "")[:10],
                "url": r.get("html_url") or "",
                "homepage": r.get("homepage") or "",
            }
        if len(batch) < 100:
            break
        page += 1
    return repos


def fetch_user_profile(user, token=None):
    raw = _http_get(f"https://api.github.com/users/{user}", token=token)
    u = json.loads(raw)
    return {
        "followers": int(u.get("followers") or 0),
        "following": int(u.get("following") or 0),
        "public_repos": int(u.get("public_repos") or 0),
    }


def collect(profile, today, state=None):
    state = state or {}
    token = os.environ.get("GITHUB_TOKEN")
    user = profile["user"]
    contrib, years = fetch_contributions(
        user, profile["created_year"], today, cached_years=state.get("years", {}), token=token
    )
    saved_sources = state.get("sources", {})
    sources = {}
    for name, fn in (
        ("repos", lambda: fetch_repos(user, token=token)),
        ("meta", lambda: fetch_user_profile(user, token=token)),
    ):
        try:
            sources[name] = fn()
        except Exception as e:
            if name in saved_sources:
                print(f"[warn] {name} fetch failed ({e}); using cached state")
                sources[name] = saved_sources[name]
            else:
                raise
    data = {
        "today": today.isoformat(),
        "contrib": contrib,
        "repos": sources["repos"],
        "meta": sources["meta"],
    }
    new_state = {
        "fetched": today.isoformat(),
        "years": years,
        "sources": sources,
    }
    return data, new_state
