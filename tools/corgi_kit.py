#!/usr/bin/env python3
"""Put your own words on the sakura corgi banners and badges. Needs only Python 3.

  python3 tools/corgi_kit.py personalise --username mochi --name "Mochi Tan" \
      --repo tiny-planner --project "Tiny Planner" --tagline "A small planner for busy days"
  python3 tools/corgi_kit.py banner project "Tiny Planner" "A small planner for busy days"
  python3 tools/corgi_kit.py badge version 1.2.0 --colour orange --icon paw
  python3 tools/corgi_kit.py heading "Quest board" --art board
  python3 tools/corgi_kit.py art sprout

Every command writes a light and a dark file.
"""
import argparse, json, pathlib, re, unicodedata
from xml.sax.saxutils import escape

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FONT = json.loads((HERE / "letters.json").read_text(encoding="utf-8"))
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
        svg = (HERE / f"templates/{kind}-{mode}.svg").read_text(encoding="utf-8")

        def fill(match):
            slot = json.loads(match[1])
            text = {"title": title, "subtitle": subtitle}[slot.pop("slot")]
            return draw(text, **slot) if text else ""

        svg = re.sub(r"<!--(\{.*?\})-->", fill, svg)
        svg = svg.replace("<defs>", f"<title>{escape(' - '.join(filter(None, (title, subtitle))))}</title><defs>", 1)
        (folder / f"{kind}-{mode}.svg").write_text(svg, encoding="utf-8")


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
            f'<feDropShadow dx=".6" dy="1.4" stdDeviation="1" flood-color="{shade[0]}" flood-opacity="{shade[1]}"/></filter></defs>{body}</svg>', encoding="utf-8")
    return name


def blossom(x, y, scale, colour="#fbb6c6"):
    petals = "".join(f'<path d="{PETAL}" transform="rotate({72*i})" fill="{colour}"/>' for i in range(5))
    stamens = "".join(f'<g transform="rotate({72*i+36})"><path d="M0,-3 V-13" stroke="#d9455f" stroke-width="2" stroke-linecap="round"/>'
                      f'<circle cy="-14" r="2" fill="#d9455f"/></g>' for i in range(5))
    return f'<g transform="translate({x},{y}) scale({scale})">{petals}{stamens}<circle r="4" fill="#d9455f"/></g>'


def corgi():
    """The sitting corgi from the profile banner, about 200 wide and 345 tall, with its feet at 0,0."""
    svg = (HERE / "templates/profile-light.svg").read_text(encoding="utf-8")
    start = svg.index('<g transform="translate(1010,372)')
    depth = 0
    for tag in re.finditer(r"<g\b|</g>", svg[start:]):
        depth += 1 if tag[0] == "<g" else -1
        if not depth:
            body = svg[start:start + tag.end()]
            break
    body = body.replace("translate(1010,372) scale(0.94) ", "", 1)
    return re.sub(r' filter="url\(#ps\)"', ' filter="url(#s)"', body)


# Paper cut pictures on a 64 x 64 square. Each string is one layer of paper with its own shadow.
ART = {
    "torii": ['<path d="M16,20 H23 L22,59 H13Z M41,20 H48 L51,59 H42Z" fill="#d9455f"/>', '<path d="M10,27 H54 V33 H10Z" fill="#ef8199"/>',
              '<path d="M29,17 H35 V29 H29Z" fill="#fff3d9"/>', '<path d="M4,9 Q32,17 60,9 L57,20 Q32,24 7,20Z" fill="#d9455f"/>',
              '<path d="M2,5 Q32,14 62,5 L60,12 Q32,19 4,12Z" fill="#6a324b"/>', blossom(52, 42, .3)],
    "board": ['<path d="M13,8 H20 V60 H13Z M44,8 H51 V60 H44Z" fill="#6b4136"/>', '<rect x="4" y="14" width="56" height="34" rx="5" fill="#e8803c"/>',
              '<rect x="9" y="19" width="46" height="24" rx="3" fill="#f0914b"/>',
              '<path d="M13,22 L29,20 L31,39 L15,41Z" fill="#fffaf2"/><path d="M18,28 L26,27 M18.500,33 L24,32.400" stroke="#7d5358" stroke-width="2" stroke-linecap="round"/>',
              '<path d="M36,21 L51,23 L49,41 L34,39Z" fill="#ffdbe1"/><path d="M39,30 L42,34 L47,27" fill="none" stroke="#4f7a5b" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>',
              blossom(32, 13, .3)],
    "star": ['<path d="M32,7 L39.600,23.500 L57.700,25.700 L44.400,38 L47.900,55.800 L32,47 L16.100,55.800 L19.600,38 L6.300,25.700 L24.400,23.500Z" fill="#f0914b" stroke="#f0914b" stroke-width="6" stroke-linejoin="round"/>',
             '<path d="M32,17 L37,28 L49,29.400 L40,37.500 L42.400,49 L32,43.200 L21.600,49 L24,37.500 L15,29.400 L27,28Z" fill="#fff3d9" stroke="#fff3d9" stroke-width="3" stroke-linejoin="round"/>',
             '<circle cx="27" cy="34" r="1.900" fill="#43262a"/><circle cx="37" cy="34" r="1.900" fill="#43262a"/><path d="M29,37.500 q3,3.500 6,0" fill="none" stroke="#43262a" stroke-width="1.800" stroke-linecap="round"/>'],
    "backpack": ['<path d="M24,14 V10 C24,3 40,3 40,10 V14" fill="none" stroke="#6a324b" stroke-width="4.500" stroke-linecap="round"/>',
                 '<path d="M12,34 C4,34 5,54 12,54Z M52,34 C60,34 59,54 52,54Z" fill="#d9455f"/>',
                 '<path d="M11,28 C11,6 53,6 53,28 V53 Q53,60 46,60 H18 Q11,60 11,53Z" fill="#ef8199"/>',
                 '<path d="M11,28 C11,6 53,6 53,28 Q32,40 11,28Z" fill="#d9455f"/>', '<rect x="18" y="40" width="28" height="15" rx="5" fill="#fbb6c6"/>',
                 '<rect x="28" y="29" width="8" height="11" rx="2.500" fill="#fff3d9"/>', blossom(32, 48, .26, "#fffaf2")],
    "lantern": ['<path d="M32,1 V8 M32,54 V63" stroke="#6b4136" stroke-width="3" stroke-linecap="round"/>', '<ellipse cx="32" cy="31" rx="25" ry="21" fill="#d9455f"/>',
                '<ellipse cx="32" cy="31" rx="15" ry="21" fill="#ef8199"/>', '<ellipse cx="32" cy="31" rx="6" ry="21" fill="#fbb6c6"/>',
                '<rect x="20" y="7" width="24" height="6" rx="2.500" fill="#6a324b"/><rect x="20" y="49" width="24" height="6" rx="2.500" fill="#6a324b"/>',
                blossom(32, 31, .36, "#fffaf2")],
    "blossom": [blossom(32, 34, .95), blossom(53, 13, .34, "#fffaf2")],
    "telescope": ['<path d="M31,36 L18,60 M33,36 L46,60 M32,36 V58" stroke="#6b4136" stroke-width="5" stroke-linecap="round"/>',
                  '<path d="M6,34 L22,27 L26,37 L10,44Z" fill="#6a324b"/>', '<path d="M18,27 L42,15 L49,31 L24,41Z" fill="#ef8199"/>',
                  '<path d="M39,13 L54,6 L63,26 L47,33Z" fill="#d9455f"/>', '<circle cx="32" cy="36" r="5" fill="#fff3d9"/>'],
    "sprout": ['<path d="M32,54 C32,44 31,38 32,26" fill="none" stroke="#4f7a5b" stroke-width="5.500" stroke-linecap="round"/>',
               '<path d="M32,32 C10,34 5,20 5,9 C22,8 33,16 32,32Z" fill="#4f7a5b"/>', '<path d="M32,28 C32,12 44,6 60,8 C60,22 50,31 32,28Z" fill="#7fae86"/>',
               '<path d="M10,60 C12,48 52,48 54,60Z" fill="#6b4136"/>'],
    "speech": ['<path d="M34,22 H52 Q61,22 61,31 V42 Q61,50 53,50 L54,60 L43,50 H34Z" fill="#f0914b"/>',
               '<path d="M13,6 H41 Q51,6 51,16 V32 Q51,42 41,42 H25 L12,54 L14,42 Q3,41 3,32 V16 Q3,6 13,6Z" fill="#fbb6c6"/>',
               '<circle cx="16" cy="24" r="3.600" fill="#43262a"/><circle cx="27" cy="24" r="3.600" fill="#43262a"/><circle cx="38" cy="24" r="3.600" fill="#43262a"/>'],
}


def art(name):
    if name == "corgi":                                 # just the head: every layer from the ears up
        whole = corgi()
        ears = whole.index('<g filter="url(#s)"><path d="M122,150 C100,104')
        return f'<g transform="translate(32,33) scale(.29) translate(-200,-130)">{whole[ears:]}'
    # the empty square gives thin layers a full-size box, or their shadow would clip them
    return "".join(f'<g filter="url(#s)"><rect width="64" height="64" fill="none"/>{layer}</g>' for layer in ART[name])


def page(w, h, title, body, mode):
    shade = ("#5a1f2c", .36) if mode == "light" else ("#0b0614", .7)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h}" viewBox="0 0 {w:.0f} {h}" role="img"><title>{escape(title)}</title>'
            f'<defs><filter id="s" x="-15%" y="-15%" width="135%" height="140%"><feDropShadow dx=".8" dy="1.8" stdDeviation="1.1" flood-color="{shade[0]}" flood-opacity="{shade[1]}"/></filter></defs>{body}</svg>')


def save(folder, name, make):
    folder = ROOT / "assets/readme" / folder
    folder.mkdir(parents=True, exist_ok=True)
    for mode in ("light", "dark"):
        (folder / f"{name}-{mode}.svg").write_text(make(mode), encoding="utf-8")


def heading(text, picture, size=36):
    """A section heading: a paper cut picture and the title in the banner's lettering."""
    name = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    scale = size / 36
    def make(mode):
        body = f'<g transform="translate(4,3) scale({scale:.3f})">{art(picture)}</g>'
        body += f'<g filter="url(#s)">{draw(text, 84*scale, 47*scale, size, "#d9455f" if mode == "light" else "#ff9db2", "start")}</g>'
        return page(84 * scale + width(text, size) + 10, round(74 * scale), text, body, mode)
    save("headings", name, make)
    return name


def small_art(name):
    """The same picture on its own, for bullets and small labels."""
    save("icons", name, lambda mode: page(70, 70, name, f'<g transform="translate(2,2)">{art(name)}</g>', mode))


def sign_off():
    dots = "".join(f'<circle cx="{x}" cy="62" r="4" fill="#e8803c"/>' for x in (88, 212))
    body = (f'<g filter="url(#s)">{blossom(44, 62, .9)}{blossom(256, 62, .9)}{dots}</g><g transform="translate(150,108) scale(.29)">{corgi()}</g>')
    save("dividers", "sign-off", lambda mode: page(300, 116, "Blossom, corgi, blossom", body, mode))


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
            old = new = path.read_text(encoding="utf-8")
            for token, value in swaps.items():
                if value:
                    new = new.replace(token, value)
            if new != old:
                path.write_text(new, encoding="utf-8")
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
    q = sub.add_parser("heading")
    q.add_argument("text"), q.add_argument("--art", choices=[*ART, "corgi"], default="blossom")
    q.add_argument("--size", type=int, default=36)
    q = sub.add_parser("art")
    q.add_argument("name", choices=[*ART, "corgi"])
    sub.add_parser("sign-off")
    a = p.parse_args()
    if a.command == "personalise":
        personalise(a)
    elif a.command == "banner":
        banner(a.kind, a.title, a.subtitle)
    elif a.command == "heading":
        print("made", heading(a.text, a.art, a.size) + "-light.svg and -dark.svg")
    elif a.command == "art":
        small_art(a.name)
    elif a.command == "sign-off":
        sign_off()
    else:
        print("made", badge(a.label, a.value, a.colour, a.icon) + "-light.svg and -dark.svg")
