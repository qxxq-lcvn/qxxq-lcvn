#!/usr/bin/env python3
"""Put your own words on the sakura corgi banners and badges. Needs only Python 3.

  python3 tools/corgi_kit.py personalise --username mochi --name "Mochi Tan" \
      --repo tiny-planner --project "Tiny Planner" --tagline "A small planner for busy days"
  python3 tools/corgi_kit.py banner project "Tiny Planner" "A small planner for busy days"
  python3 tools/corgi_kit.py badge version 1.2.0 --colour orange --icon paw

Every command writes a light and a dark file.
"""
import argparse, json, pathlib, re, unicodedata
from xml.sax.saxutils import escape

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FONT = json.loads((HERE / "letters.json").read_text())
PETAL = "M0,0 C-15,-9 -14,-27 -5,-32 L0,-26 L5,-32 C14,-27 15,-9 0,0Z"
INK = "#43262a"
COLOURS = {"pink": ("#fbb6c6", INK), "rose": ("#ef8199", "#2b1418"), "orange": ("#f0914b", INK),
           "green": ("#4f7a5b", "#ffffff"), "cream": ("#fff3d9", INK), "plum": ("#6a324b", "#ffeef0")}


def letters(text):
    """Return (outline, width) for each letter, dropping an accent the font does not have."""
    out = []
    for ch in text:
        if ch not in FONT:
            ch = {"Đ": "D", "đ": "d", "Ł": "L", "ł": "l"}.get(ch) or unicodedata.normalize("NFD", ch)[0]
        out.append(FONT.get(ch) or FONT["?"])
    return out


def width(text, size):
    return sum(w for _, w in letters(text)) * size


def draw(text, x, y, size, fill, anchor="middle", limit=None, shadow=""):
    if limit and width(text, size) > limit:
        size *= limit / width(text, size)
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(text, size)
    out = []
    for outline, w in letters(text):
        if outline:
            out.append(f'<path d="{outline}" transform="translate({x:.1f},{y}) scale({size/1000:.4f},{-size/1000:.4f})"/>')
        x += w * size
    return f'<g fill="{fill}"{f" filter={chr(34)}url(#{shadow}){chr(34)}" if shadow else ""}>{"".join(out)}</g>'


def banner(kind, title, subtitle="", folder=None):
    folder = pathlib.Path(folder or ROOT / "assets/readme/banners")
    folder.mkdir(parents=True, exist_ok=True)
    for mode in ("light", "dark"):
        svg = (HERE / f"templates/{kind}-{mode}.svg").read_text()

        def fill(match):
            slot = json.loads(match[1])
            text = {"title": title, "subtitle": subtitle}[slot.pop("slot")]
            return draw(text, **slot) if text else ""

        svg = re.sub(r"<!--(\{.*?\})-->", fill, svg)
        svg = svg.replace("<defs>", f"<title>{escape(' - '.join(filter(None, (title, subtitle))))}</title><defs>", 1)
        (folder / f"{kind}-{mode}.svg").write_text(svg)


def icon(kind, x, y, colour):
    if kind == "blossom":
        body = "".join(f'<path d="{PETAL}" transform="rotate({72*i})" fill="{colour}"/>' for i in range(5))
        return f'<g transform="translate({x},{y}) scale(.31)">{body}<circle r="7" fill="#d9455f"/></g>'
    if kind == "paw":
        toes = "".join(f'<ellipse cx="{a}" cy="{b}" rx="2.1" ry="2.7"/>' for a, b in ((-6.2, -1), (-2.3, -5.4), (2.3, -5.4), (6.2, -1)))
        return f'<g transform="translate({x},{y+1})" fill="{colour}"><path d="M0,-1.5 C3,-1.5 6,3 5,5.6 C4,8 2,6.6 0,6.6 C-2,6.6 -4,8 -5,5.6 C-6,3 -3,-1.5 0,-1.5Z"/>{toes}</g>'
    if kind == "heart":
        return f'<path d="M0,16 C-26,-4 -14,-22 0,-9 C14,-22 26,-4 0,16Z" transform="translate({x},{y+1}) scale(.5)" fill="{colour}"/>'
    return ""


def badge(label, value="", colour="pink", mark="blossom", name=None, folder=None):
    folder = pathlib.Path(folder or ROOT / "assets/readme/badges")
    folder.mkdir(parents=True, exist_ok=True)
    name = name or re.sub(r"[^a-z0-9]+", "-", f"{label} {value}".lower()).strip("-")
    size, height = 14, 34
    fill, on_fill = COLOURS[colour]
    for mode in ("light", "dark"):
        paper, ink = ("#fffaf5", INK) if mode == "light" else ("#3b2a42", "#ffeef0")
        shade = ("#5a1f2c", .34) if mode == "light" else ("#0b0614", .7)
        left = 32 + width(label, size) + 12
        total = left + (width(value, size) + 24 if value else 0)
        mark_colour = "#ef8199" if mark == "heart" else "#e8803c" if mark == "paw" else "#fbb6c6"
        body = f'<rect x="3" y="2" width="{total:.1f}" height="28" rx="9" fill="{fill}" filter="url(#s)"/>'
        if value:
            body += f'<rect x="3" y="2" width="{left:.1f}" height="28" rx="9" fill="{paper}" filter="url(#s)"/>'
            body += draw(value, 3 + left + 11, 21, size, on_fill, "start")
        else:
            ink, mark_colour = on_fill, "#fff"
        body += icon(mark, 19, 16, mark_colour) + draw(label, 34, 21, size, ink, "start")
        (folder / f"{name}-{mode}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{total+7:.0f}" height="{height}" viewBox="0 0 {total+7:.0f} {height}" role="img">'
            f'<title>{escape((label + (": " + value if value else "")))}</title><defs><filter id="s" x="-10%" y="-20%" width="120%" height="160%">'
            f'<feDropShadow dx=".6" dy="1.4" stdDeviation="1" flood-color="{shade[0]}" flood-opacity="{shade[1]}"/></filter></defs>{body}</svg>')
    return name


def personalise(a):
    """Swap the placeholders in the text files, then redraw the banners with the new words."""
    swaps = {"YOUR-USERNAME": a.username, "YOUR-REPO": a.repo, "Your Name": a.name,
             "Project Name": a.project, "One short line about what it does": a.tagline}
    skip = {"tools", "tests", ".git"}
    for path in ROOT.rglob("*"):
        parts = path.relative_to(ROOT).parts
        if path.is_dir() or parts[0] in skip or parts[-1].lower() == "setup.md":
            continue
        if path.suffix in {".md", ".yml"} or path.name == "LICENSE":
            old = new = path.read_text()
            for token, value in swaps.items():
                if value:
                    new = new.replace(token, value)
            if new != old:
                path.write_text(new)
                print("updated", path.relative_to(ROOT))
    if a.name and (HERE / "templates/profile-light.svg").exists():
        banner("profile", f"Hi, I'm {a.name}", a.tagline or "I build small, friendly things")
        print("redrew the profile banner")
    if a.project and (HERE / "templates/project-light.svg").exists():
        banner("project", a.project, a.tagline or "")
        print("redrew the project banner")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("personalise")
    for key in ("username", "repo", "name", "project", "tagline"):
        q.add_argument("--" + key)
    q = sub.add_parser("banner")
    q.add_argument("kind", choices=sorted({f.stem.rsplit("-", 1)[0] for f in (HERE / "templates").glob("*.svg")}))
    q.add_argument("title"), q.add_argument("subtitle", nargs="?", default="")
    q = sub.add_parser("badge")
    q.add_argument("label"), q.add_argument("value", nargs="?", default="")
    q.add_argument("--colour", choices=COLOURS, default="pink")
    q.add_argument("--icon", choices=("blossom", "paw", "heart"), default="blossom")
    a = p.parse_args()
    if a.command == "personalise":
        personalise(a)
    elif a.command == "banner":
        banner(a.kind, a.title, a.subtitle)
    else:
        print("made", badge(a.label, a.value, a.colour, a.icon) + "-light.svg and -dark.svg")
