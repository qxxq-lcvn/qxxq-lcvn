#!/usr/bin/env python3
"""Draw a year of GitHub contributions with a corgi who walks along it and leaves blossoms.

  python3 tools/contributions.py --sample            made-up year, marked "sample"
  GITHUB_TOKEN=... python3 tools/contributions.py --user YOUR-USERNAME

Writes assets/contributions-light.svg and assets/contributions-dark.svg. Needs only Python 3.
"""
import argparse, base64, datetime, json, os, pathlib, random, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
PETAL = "M0,0 C-15,-9 -14,-27 -5,-32 L0,-26 L5,-32 C14,-27 15,-9 0,0Z"
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "light": dict(paper="#fff6f0", cell="#fde6e3", ink="#43262a", soft="#7d5358", grass="#4f7a5b", hill="#f7a9b8",
                  bloom=[("#ffc9d3", .20), ("#fbb6c6", .25), ("#ef8199", .29), ("#e8803c", .32)]),
    "dark": dict(paper="#2a1c30", cell="#3b2a42", ink="#ffeef0", soft="#d9b8c4", grass="#3f6249", hill="#6a2a42",
                 bloom=[("#b77a8c", .20), ("#ef8199", .25), ("#fbb6c6", .29), ("#f0914b", .32)]),
}
SECONDS = 30          # one walk across the year
SKIP = 13             # start part-way, so the first look already has blossoms
STEP, CELL = 16, 13   # grid spacing and square size
X0, Y0, W, H = 24, 44, 896, 266


def fetch(user, token):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date weekday contributionLevel}}}}}}"""
    request = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "corgi-contributions"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        data = json.load(reply)
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise SystemExit(f"GitHub did not return contributions for {user}: {data.get('errors')}")
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["weekday"], LEVELS.index(d["contributionLevel"])) for d in w["contributionDays"]]
             for w in calendar["weeks"]]
    return weeks, calendar["totalContributions"]


def sample():
    rng = random.Random(2027)
    day = datetime.date(2026, 1, 4)
    weeks = []
    for w in range(52):
        busy = .25 + .5 * abs(((w + 6) % 26) - 13) / 13
        week = []
        for d in range(7):
            chance = busy * (.45 if d in (0, 6) else 1.15)
            week.append(((day + datetime.timedelta(w * 7 + d)).isoformat(), d, rng.choice([1, 1, 2, 2, 3, 4]) if rng.random() < chance else 0))
        weeks.append(week)
    return weeks, None


def picture(weeks, caption, t):
    corgi = [base64.b64encode((HERE / f"walk-{n}.png").read_bytes()).decode() for n in "ab"]
    start, end = -110, W + 20                         # corgi's left edge, off the page at both ends
    o = [f'<rect width="{W}" height="{H}" rx="22" fill="{t["paper"]}"/>']
    blooms, month = [], None
    for w, week in enumerate(weeks):
        x = X0 + w * STEP + CELL / 2
        name = datetime.date.fromisoformat(week[0][0]).strftime("%b")
        if name != month and len(weeks) - w > 2 and (w or len(weeks) < 53):
            o.append(f'<text x="{x - CELL/2}" y="32" fill="{t["soft"]}">{name}</text>')
        month = name
        when = (x - 70 - start) / (end - start) * SECONDS   # the moment the corgi's nose passes
        flowers = ""
        for _, d, level in week:
            y = Y0 + d * STEP + CELL / 2
            o.append(f'<rect x="{x-CELL/2}" y="{y-CELL/2}" width="{CELL}" height="{CELL}" rx="4" fill="{t["cell"]}"/>')
            if level:
                flowers += (f'<use href="#b{level}" transform="translate({x},{y})"/>' )
        if flowers:
            blooms.append(f'<g class="b" style="transform-origin:{x}px {Y0+3.5*STEP}px;animation-delay:{when - SKIP:.2f}s">{flowers}</g>')
    ground = Y0 + 7 * STEP + 82
    o.append(f'<g clip-path="url(#card)"><path d="M0,{ground-22} C180,{ground-46} 320,{ground-10} 500,{ground-28} C660,{ground-44} 780,{ground-14} {W},{ground-34} V{H} H0Z" fill="{t["hill"]}"/>'
             f'<path d="M0,{ground-8} C240,{ground-14} 520,{ground-2} {W},{ground-10} V{H} H0Z" fill="{t["grass"]}"/>')
    o.extend(blooms)
    o.append(f'<g class="walk"><g class="bob"><image class="fa" href="data:image/png;base64,{corgi[0]}" y="{ground-81}" width="88" height="84"/>'
             f'<image class="fb" href="data:image/png;base64,{corgi[1]}" y="{ground-81}" width="88" height="84"/></g></g></g>')
    o.append(f'<text x="{W-24}" y="{H-9}" text-anchor="end" fill="#fff">{caption}</text>')
    symbols = "".join(
        f'<g id="b{i+1}"><g transform="scale({s})">' + "".join(f'<path d="{PETAL}" transform="rotate({72*k})"/>' for k in range(5))
        + f'<circle r="8" fill="{"#fff3d9" if i == 3 else "#d9455f"}"/></g></g>' for i, (c, s) in enumerate(t["bloom"]))
    for i, (c, _) in enumerate(t["bloom"]):
        symbols = symbols.replace(f'<g id="b{i+1}">', f'<g id="b{i+1}" fill="{c}">')
    css = f"""text{{font:600 12px system-ui,-apple-system,'Segoe UI',sans-serif}}
.b{{animation:bloom {SECONDS}s linear infinite backwards}}
.walk{{transform:translateX({W-120}px);animation:walk {SECONDS}s linear -{SKIP}s infinite}}
.bob{{animation:bob .32s ease-in-out infinite alternate}}
.fb{{opacity:0;animation:step .64s steps(1) infinite}}.fa{{animation:step .64s steps(1) -.32s infinite}}
@keyframes bloom{{0%{{transform:scale(1,0);opacity:0}}1.2%{{transform:scale(1.1,1.08);opacity:1}}2%,88%{{transform:none;opacity:1}}94%,100%{{transform:translateY(8px);opacity:0}}}}
@keyframes walk{{from{{transform:translateX({start}px)}}to{{transform:translateX({end}px)}}}}
@keyframes bob{{to{{transform:translateY(-2px)}}}}
@keyframes step{{0%{{opacity:0}}50%,100%{{opacity:1}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"><title>{caption}. A corgi walks along the year and leaves blossoms.</title>'
            f'<style>{css}</style><defs>{symbols}<clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>{"".join(o)}</svg>')


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--user"), p.add_argument("--sample", action="store_true")
    a = p.parse_args()
    if a.sample:
        weeks, caption = sample()[0], "Sample year"
    elif a.user and os.environ.get("GITHUB_TOKEN"):
        weeks, total = fetch(a.user, os.environ["GITHUB_TOKEN"])
        caption = f"{total:,} contributions in the last year"
    else:
        p.error("use --sample, or --user with GITHUB_TOKEN set")
    OUT.mkdir(exist_ok=True)
    for mode, theme in THEMES.items():
        (OUT / f"contributions-{mode}.svg").write_text(picture(weeks, caption, theme))
    print("drew", len(weeks), "weeks:", caption)
