#!/usr/bin/env python3
"""Draw a still picture of your last year on GitHub: a blossom on every active day, plus your streaks.

  GITHUB_TOKEN=... python3 tools/contributions.py --user YOUR-USERNAME

Every number comes from GitHub's own contribution calendar, which counts commits, pull requests, issues
and reviews. Writes assets/contributions-light.svg and assets/contributions-dark.svg. Needs only Python 3.
"""
import argparse, datetime, json, os, urllib.request

from corgi_kit import PETAL, ROOT, corgi, draw

OUT = ROOT / "assets"
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "light": dict(paper="#fff6f0", cell="#fde6e3", ink="#43262a", soft="#7d5358", title="#d9455f", grass="#4f7a5b", hill="#f7a9b8", shade=("#5a1f2c", .36),
                  bloom=[("#ffb3c1", .23), ("#f797ab", .26), ("#ef8199", .29), ("#e8803c", .32)]),
    "dark": dict(paper="#2a1c30", cell="#3b2a42", ink="#ffeef0", soft="#d9b8c4", title="#ff9db2", grass="#3f6249", hill="#6a2a42", shade=("#0b0614", .7),
                 bloom=[("#b77a8c", .23), ("#ef8199", .26), ("#fbb6c6", .29), ("#f0914b", .32)]),
}
STEP, CELL = 16, 13   # grid spacing and square size
X0, Y0, W, H = 24, 44, 896, 292


def fetch(user, token):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""
    request = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "corgi-contributions"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        data = json.load(reply)
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise SystemExit(f"GitHub did not return contributions for {user}: {data.get('errors')}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def streaks(days):
    """Return (dates in the current streak, longest streak). A quiet today does not end a streak until tomorrow."""
    run, longest = [], 0
    for i, day in enumerate(days):
        if day["contributionCount"]:
            run.append(day["date"])
            longest = max(longest, len(run))
        elif i < len(days) - 1:
            run = []
    return run, longest


def plural(n):
    return f"{n:,} day" + ("" if n == 1 else "s")


def picture(calendar, t):
    weeks = [w["contributionDays"] for w in calendar["weeks"]]
    days = [d for w in weeks for d in w]
    current, longest = streaks(days)
    active, total = sum(d["contributionCount"] > 0 for d in days), calendar["totalContributions"]
    title = (f"My last year on GitHub: current streak {plural(len(current))}, longest streak {plural(longest)}, "
             f"{plural(active)} active, {total:,} contributions")

    o, month = [f'<rect width="{W}" height="{H}" fill="{t["paper"]}"/>'], None
    for w, week in enumerate(weeks):
        x = X0 + w * STEP + CELL / 2
        name = datetime.date.fromisoformat(week[0]["date"]).strftime("%b")
        if name != month and len(weeks) - w > 2 and (w or len(weeks) < 53):
            o.append(f'<text x="{x-CELL/2}" y="32" font-size="13">{name}</text>')
        month = name
        for day in week:
            y = Y0 + day["weekday"] * STEP + CELL / 2
            ring = f' stroke="{t["title"]}" stroke-width="2"' if day["date"] in current else ""
            o.append(f'<rect x="{x-CELL/2}" y="{y-CELL/2}" width="{CELL}" height="{CELL}" rx="4" fill="{t["cell"]}"{ring}/>')
            level = LEVELS.index(day["contributionLevel"])
            if level:
                o.append(f'<use href="#b{level}" transform="translate({x},{y})"/>')

    o.append(f'<path filter="url(#s)" d="M0,{H-32} C180,{H-54} 320,{H-20} 500,{H-36} C660,{H-50} 780,{H-24} {W},{H-46} V{H} H0Z" fill="{t["hill"]}"/>'
             f'<path filter="url(#s)" d="M0,{H-16} C240,{H-22} 520,{H-10} {W},{H-20} V{H} H0Z" fill="{t["grass"]}"/>')
    stats = [("Current streak", plural(len(current))), ("Longest streak", plural(longest)),
             ("Active days", f"{active:,}"), ("Contributions", f"{total:,}")]
    for i, (label, value) in enumerate(stats):
        x = X0 + i * 180
        o.append(draw(value, x, 200, 30, t["title"], "start"))
        if not i:                                    # the outline used for the streak in the grid
            o.append(f'<rect x="{x+1}" y="217" width="11" height="11" rx="3.500" fill="{t["cell"]}" stroke="{t["title"]}" stroke-width="2"/>')
        o.append(f'<text x="{x if i else x+19}" y="228" font-size="15">{label}</text>')
    o.append(f'<g transform="translate({W-78},{H-12}) scale(.33)">{corgi()}</g>')

    symbols = "".join(
        f'<g id="b{i+1}" fill="{c}"><g transform="scale({s})">' + "".join(f'<path d="{PETAL}" transform="rotate({72*k})"/>' for k in range(5))
        + f'<circle r="8" fill="{"#fff3d9" if i == 3 else "#d9455f"}"/></g></g>' for i, (c, s) in enumerate(t["bloom"]))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"><title>{title}</title>'
            f'<style>text{{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:600;fill:{t["soft"]}}}</style>'
            f'<defs>{symbols}<clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>'
            f'<filter id="s" x="-15%" y="-15%" width="135%" height="140%"><feDropShadow dx=".8" dy="1.800" stdDeviation="1.500" flood-color="{t["shade"][0]}" flood-opacity="{t["shade"][1]}"/></filter></defs>'
            f'<g clip-path="url(#card)">{"".join(o)}</g></svg>'), title


def save(calendar):
    OUT.mkdir(exist_ok=True)
    for mode, theme in THEMES.items():
        svg, title = picture(calendar, theme)
        (OUT / f"contributions-{mode}.svg").write_text(svg, encoding="utf-8")
    print(title)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--user", required=True)
    a = p.parse_args()
    if not os.environ.get("GITHUB_TOKEN"):
        p.error("set GITHUB_TOKEN first")
    save(fetch(a.user, os.environ["GITHUB_TOKEN"]))
