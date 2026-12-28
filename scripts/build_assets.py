#!/usr/bin/env python3
"""Generates the SVGs of the profile README, one set for GitHub's light mode and one for dark.

Run from the repo root:
    pip install fonttools brotli uharfbuzz
    python3 scripts/build_assets.py

Edit PROJECTS / TOOLBOX below and re-run. The characters live in characters.py.
Text is drawn as Nunito outlines (SIL OFL): GitHub shows these files as images, where an
embedded font can still be loading when the image is painted, leaving the text blank.
"""
import io
import re
import shutil
from functools import lru_cache
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

from characters import CSS, bob, jevling, pill, titi

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONTS = Path(__file__).resolve().parent / "fonts"

# ── Palette: Titi's cream, yellow and ink ─────────────────────────────────────
INK, CREAM, WHITE = "#1A1A2E", "#FFFBF0", "#FFFFFF"
YELLOW, CORAL = "#FFD93D", "#FF6B35"

THEMES = {
    "light": dict(
        panel="#FFF4D2", hill="#FFC9A8", hillFar="#FFDDBF", ground=YELLOW,
        text=INK, edge=INK, chip=WHITE, shadow=0.16,
        badge=INK, badgeText=WHITE, box=WHITE, boxEdge=INK, boxText=CORAL,
    ),
    "dark": dict(
        panel="#23264D", hill="#4A3F7A", hillFar="#363567", ground="#3B4180",
        text=CREAM, edge="#4A5199", chip="#343970", shadow=0.3,
        badge=CREAM, badgeText=INK, box=YELLOW, boxEdge="#12142B", boxText=INK,
    ),
}

# band: card background in light and dark mode
PROJECTS = [
    dict(file="titi", name="Titi", tagline="Learning is better together.", art="titi", band=("#CFE6FF", "#1F3D66"), wide=True),
    dict(file="bob", name="Bob", art="bob", band=("#C9F0DA", "#1D4B41")),
    dict(file="jevling", name="Jevling", art="jevling", band=("#FFE98F", "#DDAF2C")),
    dict(file="escenario", name="Escenario", art="stage", band=("#FFD6C4", "#5E322C")),
    dict(file="explicador", name="Explicador", art="diagram", band=("#E4DBFF", "#372F6E")),
]

TOOLBOX = [
    ("Languages", ["Python", "TypeScript", "JavaScript", "PHP"]),
    ("Web", ["React", "Node.js", "Tailwind", "Laravel"]),
    ("Data", ["PostgreSQL", "Neo4j", "Supabase"]),
    ("Robots", ["ESP32", "Arduino", "MediaPipe"]),
    ("Ship", ["Docker", "Vercel", "Git"]),
]

SECTIONS = {"projects": "Projects", "toolbox": "Toolbox"}
BUTTONS = {"linkedin": "LinkedIn", "instagram": "Instagram"}


# ── SVG and text ──────────────────────────────────────────────────────────────
@lru_cache
def load_font(weight):
    font = TTFont(FONTS / f"nunito-latin-{weight}-normal.woff2")
    font.flavor = None
    buf = io.BytesIO()
    font.save(buf)
    return font, font.getGlyphSet(), hb.Font(hb.Face(buf.getvalue()))


def shape(txt, weight):
    """Glyph names and advances with kerning, in font units, plus the units per em."""
    font, _, hb_font = load_font(weight)
    buf = hb.Buffer()
    buf.add_str(txt)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf, {"kern": True, "liga": False})
    order = font.getGlyphOrder()
    return [(order[i.codepoint], p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)], font["head"].unitsPerEm


def text_width(txt, size, weight=900, spacing=0):
    glyphs, upem = shape(txt, weight)
    return sum(adv for _, adv in glyphs) * size / upem + spacing * (len(glyphs) - 1)


def text(x, y, txt, size, fill, weight=900, anchor="start", spacing=0):
    """Each letter is a <use> of a glyph that svg() defines once per file."""
    glyphs, upem = shape(txt, weight)
    k = size / upem
    if anchor == "middle":
        x -= text_width(txt, size, weight, spacing) / 2
    uses, pos = [], 0
    for name, advance in glyphs:
        if name != "space":
            uses.append(f'<use href="#{name}-{weight}" x="{pos:.0f}"/>')
        pos += advance + spacing / k
    return f'<g fill="{fill}" transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})">{"".join(uses)}</g>'


def glyph_defs(body):
    out = []
    for name, weight in sorted(set(re.findall(r'href="#([\w.]+)-(\d+)"', body))):
        glyph_set = load_font(int(weight))[1]
        pen = SVGPathPen(glyph_set)
        glyph_set[name].draw(pen)
        out.append(f'<path id="{name}-{weight}" d="{pen.getCommands()}"/>')
    return f"<defs>{''.join(out)}</defs>" if out else ""


def character_css(body):
    """Only the rules this drawing uses."""
    used = set(re.findall(r'class="([\w-]+)"', body))
    keep = []
    for line in CSS.strip().splitlines():
        m = re.match(r"(?:\.|@keyframes )([\w-]+)\{", line)
        if (m and m[1] in used) or (line.startswith("@media") and used):
            keep.append(line)
    return f"<style>{''.join(keep)}</style>" if keep else ""


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f"<title>{escape(title)}</title>{character_css(body)}{glyph_defs(body)}{body}</svg>\n")


def place(x, y, scale, body):
    return f'<g transform="translate({x} {y}) scale({scale})">{body}</g>'


def panel(uid, w, h, t, fill, inside, radius=40, drop=12):
    """Framed card: a coloured scene, a thick edge and a hard shadow below."""
    box = f'x="4" y="4" width="{w - 8}" height="{h - 8 - drop}" rx="{radius}"'
    return (f'<rect x="4" y="{4 + drop}" width="{w - 8}" height="{h - 8 - drop}" rx="{radius}" fill="{t["edge"]}"/>'
            f'<clipPath id="{uid}"><rect {box}/></clipPath><g clip-path="url(#{uid})"><rect width="{w}" height="{h}" fill="{fill}"/>{inside}</g>'
            f'<rect {box} fill="none" stroke="{t["edge"]}" stroke-width="6"/>')


def hill(x0, peak_x, peak_y, x1, base, fill):
    """Cerro Rico, the mountain above Potosí: a triangle with round corners."""
    return f'<path d="M{x0} {base} L{peak_x} {peak_y} L{x1} {base}Z" fill="{fill}" stroke="{fill}" stroke-width="60" stroke-linejoin="round"/>'


# ── Header and footer ─────────────────────────────────────────────────────────
def header(t):
    w, h = 1280, 500
    scene = (hill(860, 1120, 208, 1400, 440, t["hillFar"]) + hill(560, 838, 118, 1110, 440, t["hill"])
             + f'<rect y="410" width="{w}" height="100" fill="{t["ground"]}"/>')
    body = panel("p", w, h, t, t["panel"], scene)
    body += pill(64, 46, 164, 64, 32, t["badge"]) + text(146, 90, "Hi, I'm", 36, t["badgeText"], anchor="middle")
    body += text(60, 212, "Abdair Coca", 100, t["text"], spacing=-2)
    body += text(64, 310, "Ideas that", 52, t["text"])
    body += ('<g transform="rotate(-3 486 296)">' + pill(332, 262, 308, 76, 20, t["boxEdge"])
             + pill(332, 254, 308, 76, 20, t["box"], f'stroke="{t["boxEdge"]}" stroke-width="5"')
             + text(486, 309, "come alive.", 50, t["boxText"], anchor="middle") + "</g>")
    body += place(1112, 440, .62, bob("b", look=(-.7, -1), head=-7, arm_right=-122, opacity=t["shadow"]))
    body += place(812, 446, .66, titi("wave", "t", t["shadow"]))
    body += place(954, 166, .6, jevling("j", "lean", "wide", look=(-.8, .1), tilt=-8, lift=0, ground=False))
    return svg(w, h, body, "Hi, I'm Abdair Coca. Ideas that come alive.")


def footer(t):
    w, h = 1280, 330
    scene = (hill(-120, 150, 120, 420, 300, t["hillFar"]) + hill(860, 1110, 90, 1380, 300, t["hill"])
             + f'<rect y="262" width="{w}" height="80" fill="{t["ground"]}"/>')
    body = panel("p", w, h, t, t["panel"], scene)
    body += text(640, 130, "Thanks for stopping by!", 60, t["text"], anchor="middle")
    body += text(640, 188, "Let's build something fun together.", 32, t["text"], weight=700, anchor="middle")
    body += place(154, 284, .46, bob("b", look=(.9, .1), head=-4, opacity=t["shadow"]))
    body += place(1130, 286, .46, titi("sit", "t", t["shadow"]))
    body += place(972, 284, .42, jevling("j", look=(.7, -.3), opacity=t["shadow"]))
    return svg(w, h, body, "Thanks for stopping by! Let's build something fun together.")


# ── Project cards ─────────────────────────────────────────────────────────────
def stage_art():
    """A theatre curtain opening on a slide that plays."""
    curtain = "#E8492F"
    return (pill(-118, -196, 236, 146, 20, WHITE) + pill(-8, -52, 16, 48, 8, INK) + pill(-56, -14, 112, 14, 7, INK)
            + f'<path d="M-22 -156 L28 -123 L-22 -90Z" fill="{CORAL}" stroke="{CORAL}" stroke-width="16" stroke-linejoin="round"/>'
            + f'<path d="M-176 -236 L-84 -236 C-90 -150 -112 -96 -150 -70 L-150 0 L-176 0Z" fill="{curtain}" stroke="{curtain}" stroke-width="12" stroke-linejoin="round"/>'
            + f'<path d="M176 -236 L84 -236 C90 -150 112 -96 150 -70 L150 0 L176 0Z" fill="{curtain}" stroke="{curtain}" stroke-width="12" stroke-linejoin="round"/>'
            + pill(-166, -80, 38, 16, 8, YELLOW) + pill(128, -80, 38, 16, 8, YELLOW)
            + pill(-196, -256, 392, 34, 17, YELLOW))


def diagram_art(line):
    """A code window whose parts turn into a diagram, with a token that travels along it."""
    route = "M-74 -146 L-20 -146 C20 -146 20 -196 60 -196 L96 -196 M-20 -146 C20 -146 20 -76 60 -76 L96 -76"
    token = "M-60 -146 L-20 -146 C20 -146 20 -196 60 -196 L96 -196"
    return (f'<path d="{route}" fill="none" stroke="{line}" stroke-width="10" stroke-linecap="round"/>'
            + pill(-196, -226, 136, 160, 22, INK)
            + pill(-172, -196, 60, 14, 7, "#25D0FF") + pill(-172, -166, 88, 14, 7, YELLOW) + pill(-156, -136, 58, 14, 7, WHITE) + pill(-172, -106, 74, 14, 7, CORAL)
            + pill(84, -232, 108, 72, 22, YELLOW) + pill(84, -112, 108, 72, 22, CORAL)
            + f'<circle class="token" r="15" fill="{WHITE}" stroke="{line}" stroke-width="8" style="offset-path:path(\'{token}\')"/>')


def titi_card_art(t):
    """Titi cheering, with what the app gives you: a like, a certificate cap and a gota."""
    heart = "M0 22 C-34 0 -30 -26 -13 -26 C-5 -26 0 -20 0 -15 C0 -20 5 -26 13 -26 C30 -26 34 0 0 22Z"
    drop = "M0 -40 C10 -18 30 -4 30 18 C30 38 16 48 0 48 C-16 48 -30 38 -30 18 C-30 -4 -10 -18 0 -40Z"
    return (place(900, 372, .62, titi("cheer", "t", t["shadow"]))
            + f'<g transform="translate(676 150) rotate(-8)">{pill(-52, -44, 104, 82, 28, WHITE)}<path d="M-26 28 L-30 58 L4 34Z" fill="{WHITE}" stroke="{WHITE}" stroke-width="8" stroke-linejoin="round"/><path d="{heart}" fill="{CORAL}"/></g>'
            + f'<g transform="translate(1124 140) rotate(8)"><path d="M-34 6 L-34 32 C-20 46 20 46 34 32 L34 6Z" fill="#2F4FA8" stroke="#2F4FA8" stroke-width="8" stroke-linejoin="round"/>'
              f'<path d="M0 -34 L66 -4 L0 26 L-66 -4Z" fill="#4C74E0" stroke="#4C74E0" stroke-width="12" stroke-linejoin="round"/><path d="M52 0 L52 40" stroke="{YELLOW}" stroke-width="9" stroke-linecap="round"/></g>'
            + f'<g transform="translate(1160 296) scale(.9)"><path d="{drop}" fill="{CORAL}" stroke="{CORAL}" stroke-width="8" stroke-linejoin="round"/></g>')


def card(p, mode, t):
    wide = p.get("wide")
    w, h = (1280, 440) if wide else (640, 380)
    ground_y = 356 if wide else 296
    band = p["band"][mode == "dark"]
    shade = f'<rect y="{ground_y}" width="{w}" height="120" fill="#000" fill-opacity="{.07 if mode == "light" else .2}"/>'
    body = panel("p", w, h, t, band, shade, radius=36)
    if wide:
        body += text(64, 210, p["name"], 150, t["text"], spacing=-3) + text(68, 280, p["tagline"], 40, t["text"], weight=700)
        return svg(w, h, body + titi_card_art(t), f'{p["name"]}: {p["tagline"]}')
    art = {
        "bob": lambda: place(312, 322, .5, bob("b", look=(.8, .1), head=-4, arm_right=-122, opacity=t["shadow"])),
        "jevling": lambda: place(320, 316, .92, jevling("j", "lean", "wide", look=(.9, -.4), tilt=6, opacity=t["shadow"])),
        "stage": lambda: place(320, 312, .82, stage_art()),
        "diagram": lambda: place(320, 336, .9, diagram_art("#7C3AED" if mode == "light" else "#B79BFF")),
    }[p["art"]]()
    # name and description are real text in the README, readable on a phone
    return svg(w, h, body + art, p["name"])


# ── Toolbox, section titles and buttons ───────────────────────────────────────
def toolbox(t, mode):
    w, row = 1100, 70
    h = row * len(TOOLBOX) + 116
    tints = ["#FFD93D", "#8FC7FF", "#7FDDA8", "#FFA98A", "#C3A9FF"]
    out = []
    for i, (label, tools) in enumerate(TOOLBOX):
        y = 36 + i * row
        out.append(pill(40, y, 178, 54, 27, tints[i]) + text(129, y + 37, label, 29, INK, anchor="middle"))
        x = 236
        for tool in tools:
            cw = text_width(tool, 29, 700) + 44
            out.append(pill(x, y, cw, 54, 27, t["chip"]) + text(x + cw / 2, y + 37, tool, 29, t["text"], weight=700, anchor="middle"))
            x += cw + 12
    body = panel("p", w, h, t, t["panel"], f'<rect x="0" y="{h - 62}" width="{w}" height="80" fill="{t["ground"]}"/>', radius=36)
    body += "".join(out) + place(960, h - 40, .52, bob("b", look=(-.9, .2), head=-5, opacity=t["shadow"]))
    return svg(w, h, body, "Toolbox. " + ". ".join(f"{k}: {', '.join(v)}" for k, v in TOOLBOX))


def section(txt, t):
    size = 52
    w = int(text_width(txt, size) + 16)
    body = pill(4, 46, w - 8, 18, 9, t["box"] if t["box"] == YELLOW else YELLOW, 'fill-opacity=".9"' if t["text"] == INK else 'fill-opacity=".35"')
    return svg(w, 72, body + text(8, 52, txt, size, t["text"]), txt)


def button(name, label, t):
    icon = {
        "linkedin": pill(-20, -20, 40, 40, 11, "#2F6FE0") + pill(-11.5, -4, 6.5, 15, 3, WHITE) + f'<circle cx="-8.25" cy="-10" r="4" fill="{WHITE}"/>'
                    + f'<path d="M0 8 L0 -1 M0 1 C0 -6 9.5 -6 9.5 1 L9.5 8" fill="none" stroke="{WHITE}" stroke-width="6" stroke-linecap="round"/>',
        "instagram": pill(-20, -20, 40, 40, 12, "#E0457B") + f'<rect x="-12" y="-12" width="24" height="24" rx="8" fill="none" stroke="{WHITE}" stroke-width="4.5"/>'
                     + f'<circle r="4.5" fill="none" stroke="{WHITE}" stroke-width="4"/>',
    }[name]
    w = int(text_width(label, 30) + 114)
    body = (pill(4, 11, w - 8, 62, 31, t["edge"]) + pill(4, 4, w - 8, 62, 31, t["chip"], f'stroke="{t["edge"]}" stroke-width="5"')
            + place(42, 35, 1, icon) + text(74, 45.5, label, 30, t["text"]))
    return svg(w, 77, body, label)


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    total = 0
    for mode, t in THEMES.items():
        files = {"header": header(t), "footer": footer(t), "toolbox": toolbox(t, mode)}
        files |= {f"project-{p['file']}": card(p, mode, t) for p in PROJECTS}
        files |= {f"title-{k}": section(v, t) for k, v in SECTIONS.items()}
        files |= {f"button-{k}": button(k, v, t) for k, v in BUTTONS.items()}
        (OUT / mode).mkdir(parents=True)
        for name, content in files.items():
            (OUT / mode / f"{name}.svg").write_text(content, encoding="utf-8")
            total += len(content.encode())
        print(mode, len(files), "files")
    print(f"assets written to {OUT} ({total // 1024} KB)")


if __name__ == "__main__":
    main()
