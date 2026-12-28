"""Builds all profile SVG assets and writes README.md from live public GitHub data."""

import json
import os
import sys
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")
STATE_PATH = os.path.join(HERE, "state.json")
PROFILE_PATH = os.path.join(ROOT, "profile.json")
README_PATH = os.path.join(ROOT, "README.md")

sys.path.insert(0, HERE)

from cards import github_card, hero_card, project_card  # noqa: E402
from fetch import collect  # noqa: E402
from graphs import graph_specs, make_graphs  # noqa: E402
from svgkit import fmt  # noqa: E402


def picture(name, alt, width="100%"):
    return (
        f'<picture>'
        f'<source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="assets/{name}-phone-dark.svg">'
        f'<source media="(max-width: 600px)" srcset="assets/{name}-phone-light.svg">'
        f'<source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
        f'<img src="assets/{name}-light.svg" width="{width}" alt="{alt}">'
        f'</picture>'
    )


def render_readme(profile, data, today, graph_info):
    links = " · ".join(f'<a href="{s["url"]}">{s["label"]}</a>' for s in profile["socials"])
    lines = [
        picture("hero", f"{profile['name']} — {profile['role']}, {profile['tagline']}"),
        "",
        f'<p align="center"><sub>{links}</sub></p>',
        "",
        picture(
            "github",
            f"On GitHub: {fmt(data['contrib']['last_year_total'])} contributions in the last year",
        ),
        "",
        picture("graph-6m", graph_info["6m"][1]),
        "",
    ]

    for key, summary, _, _, _ in graph_specs(data, today):
        if summary is None:
            continue
        total, title = graph_info[key]
        unit = "contribution" if total == 1 else "contributions"
        label = f"{summary}: {fmt(total)} {unit}"
        lines += [
            f"<details><summary>{label}</summary>",
            "",
            picture(f"graph-{key}", title),
            "",
            "</details>",
            "",
        ]

    # Featured 2x2 grid
    lines += [
        "### Selected work",
        "",
        '<p align="center">',
    ]
    for item in profile["featured"]:
        slug = item["repo"].lower()
        alt = f"{item['title']}: {item['summary']}"
        lines.append(f'<a href="{item["url"]}">{picture(f"project-{slug}", alt, width="49%")}</a>')
    lines += [
        "</p>",
        "",
    ]

    if profile.get("more_projects"):
        more = " · ".join(f'<a href="{p["url"]}">{p["name"]}</a>' for p in profile["more_projects"])
        lines += [
            f'<p align="center"><sub>More: {more}</sub></p>',
            "",
        ]

    lines += [
        f'<p align="center"><sub>Redrawn nightly by GitHub Actions · <a href="{profile["website"]["url"]}">{profile["website"]["label"]}</a></sub></p>',
        "",
    ]
    return "\n".join(lines)


def main():
    profile = json.load(open(PROFILE_PATH, encoding="utf8"))
    state = json.load(open(STATE_PATH, encoding="utf8")) if os.path.exists(STATE_PATH) else {}
    today = datetime.now(timezone.utc).date()

    print(f"Fetching live GitHub data for @{profile['user']} ({today.isoformat()})...")
    data, new_state = collect(profile, today, state=state)

    os.makedirs(ASSETS, exist_ok=True)
    # Remove stale generated SVGs before writing fresh ones
    for fname in os.listdir(ASSETS):
        if fname.endswith(".svg"):
            os.remove(os.path.join(ASSETS, fname))

    graph_info = {}
    for theme in ("light", "dark"):
        hero_card(theme, profile, data["meta"], phone=False).save(os.path.join(ASSETS, f"hero-{theme}.svg"))
        hero_card(theme, profile, data["meta"], phone=True).save(os.path.join(ASSETS, f"hero-phone-{theme}.svg"))

        github_card(theme, data, today, phone=False).save(os.path.join(ASSETS, f"github-{theme}.svg"))
        github_card(theme, data, today, phone=True).save(os.path.join(ASSETS, f"github-phone-{theme}.svg"))

        g_svgs, g_info = make_graphs(theme, data, today)
        for fname, svg in g_svgs.items():
            svg.save(os.path.join(ASSETS, fname))
        graph_info = g_info

        for idx, item in enumerate(profile["featured"]):
            slug = item["repo"].lower()
            repo_info = data["repos"].get(item["repo"], {})
            project_card(theme, item, repo_info, idx=idx, phone=False).save(
                os.path.join(ASSETS, f"project-{slug}-{theme}.svg")
            )
            project_card(theme, item, repo_info, idx=idx, phone=True).save(
                os.path.join(ASSETS, f"project-{slug}-phone-{theme}.svg")
            )

    readme = render_readme(profile, data, today, graph_info)
    with open(README_PATH, "w", encoding="utf8") as f:
        f.write(readme)

    with open(STATE_PATH, "w", encoding="utf8") as f:
        json.dump(new_state, f, indent=2, sort_keys=True)
        f.write("\n")

    print(
        f"Done! Last year: {fmt(data['contrib']['last_year_total'])} contributions | "
        f"6m: {fmt(graph_info['6m'][0])} | "
        f"Best month: {data['contrib']['best_month']['ym']} ({fmt(data['contrib']['best_month']['total'])}) | "
        f"Best day: {data['contrib']['best_day']['date']} ({fmt(data['contrib']['best_day']['total'])})"
    )


if __name__ == "__main__":
    main()
