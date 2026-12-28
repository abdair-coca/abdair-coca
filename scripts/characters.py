"""Titi, Bob and Jevling, drawn flat: rounded shapes, one colour per part, pill shadows.

Every function returns an SVG group with its origin on the ground, at the centre of the
character. Movement is CSS, so it stops for visitors who prefer reduced motion.
"""
import json
from pathlib import Path

TITI_DIR = Path(__file__).resolve().parent / "titi"

BOB = dict(
    cardBase="#D79B5E",    # body, arms, base, neck
    cardShade="#A96F38",   # line where an arm or the base passes behind the body
    cardInside="#8A5629",  # open belly
    board="#FFF6E3",       # breadboard
    servo="#2B2F45",       # neck motor
    pcb="#2F4FA8",         # screen frame
    screen="#12162B",      # screen, pupils
    glow="#25D0FF",        # eyes, brows
    wireRed="#FF5A3C",
    wireYellow="#FFD93D",
)
JEVLING = dict(skin="#7C3AED", shine="#B65CFF", eye="#FFFFFF")

CSS = """
.titi-lid{animation:titi-lid 5.2s ease-in-out infinite}
.titi-forearm{animation:titi-forearm 4.8s ease-in-out infinite;transform-origin:218px 392px}
.titi-head{animation:titi-head 4.8s ease-in-out infinite;transform-origin:314px 330px}
.titi-tail{animation:titi-tail 3.6s ease-in-out infinite;transform-origin:390px 440px}
.titi-hop{animation:titi-hop 4.4s cubic-bezier(.35,0,.4,1) infinite}
.titi-hop-shadow{animation:titi-hop-shadow 4.4s cubic-bezier(.35,0,.4,1) infinite}
.bob-head{animation:bob-head 7s ease-in-out infinite;transform-origin:0 0}
.bob-eye{animation:bob-eye 4.3s ease-in-out infinite}
.bob-arm{animation:bob-arm 3.4s ease-in-out infinite;transform-origin:0 0}
.jev-float{animation:jev-float 3.8s ease-in-out infinite}
.jev-shadow{animation:jev-shadow 3.8s ease-in-out infinite}
.jev-eye{animation:jev-eye 4.9s ease-in-out infinite}
.token{animation:token 3.6s ease-in-out infinite}
@keyframes token{0%,8%{offset-distance:0%}62%,100%{offset-distance:100%}}
@keyframes titi-lid{0%,93%,100%{transform:none}95.5%,97%{transform:translate(var(--lx),var(--ly))}}
@keyframes titi-forearm{0%,56%,100%{transform:none}8%,24%,40%{transform:rotate(-16deg)}16%,32%,48%{transform:rotate(9deg)}}
@keyframes titi-head{0%,60%,100%{transform:none}25%{transform:rotate(-2.5deg)}}
@keyframes titi-tail{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(5deg)}}
@keyframes titi-hop{0%,14%,28%,100%{transform:none}7%,21%{transform:translateY(-46px)}}
@keyframes titi-hop-shadow{0%,14%,28%,100%{transform:none}7%,21%{transform:scaleX(.72)}}
@keyframes bob-head{0%,38%,100%{transform:none}48%,84%{transform:rotate(9deg)}}
@keyframes bob-eye{0%,93%,98.5%,100%{transform:none}95.5%{transform:scaleY(.12)}}
@keyframes bob-arm{0%,100%{transform:none}50%{transform:rotate(-9deg)}}
@keyframes jev-float{0%,100%{transform:none}50%{transform:translateY(-14px)}}
@keyframes jev-shadow{0%,100%{transform:none}50%{transform:scaleX(.84)}}
@keyframes jev-eye{0%,94%,98.5%,100%{transform:none}96%{transform:scaleY(.12)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def pill(x, y, w, h, r, fill, extra=""):
    return f'<rect x="{x:.6g}" y="{y:.6g}" width="{w:.6g}" height="{h:.6g}" rx="{r}" fill="{fill}" {extra}/>'


def shadow(width, opacity, cls=""):
    """A pill, never an ellipse: an ellipse suggests perspective."""
    return pill(-width / 2, -2, width, 14, 7, "#000", f'fill-opacity="{opacity}"' + (f' class="{cls}"' if cls else ""))


# ── Titi ──────────────────────────────────────────────────────────────────────
# Poses taken from the approved Rive file of Titi_Edu (frontend/public/titi/titi.riv),
# in its 640 x 640 artboard: feet at (314, 583).
TITI_POSES = {  # floor shadow width, and how far the eyelids travel to close
    "wave": (170, (-10, 72)),
    "cheer": (160, (0, 0)),
    "sit": (300, (0, 72)),
}


def titi(pose, uid, opacity=0.14):
    width, (lx, ly) = TITI_POSES[pose]
    hop = pose == "cheer"
    rows = json.loads((TITI_DIR / f"{pose}.json").read_text())
    defs, out, clips, current = [], [], {}, None
    for r in rows:
        part = "head" if r["part"] == "lid" else r["part"]
        if part != current:
            if current:
                out.append("</g>")
            cls = f' class="titi-{part}"' if part in ("head", "tail", "forearm") else ""
            out.append(f"<g{cls}>")
            current = part
        if "stroke" in r:
            paint = f'fill="none" stroke="{r["fill"]}" stroke-width="{r["stroke"]}" stroke-linecap="{r["cap"]}" stroke-linejoin="round"'
        else:
            paint = f'fill="{r["fill"]}"' + (' fill-rule="evenodd"' if r.get("evenodd") else "")
        lid = ' class="titi-lid"' if r["part"] == "lid" and ly else ""
        el = f'<path{lid} d="{r["d"]}" {paint}/>'
        if "clip" in r:
            if r["clip"] not in clips:
                clips[r["clip"]] = f"{uid}{len(clips)}"
                defs.append(f'<clipPath id="{clips[r["clip"]]}"><path d="{r["clip"]}"/></clipPath>')
            el = f'<g clip-path="url(#{clips[r["clip"]]})">{el}</g>'
        out.append(el)
    out.append("</g>")
    body = f'<g transform="translate(-314 -583)" style="--lx:{lx}px;--ly:{ly}px">{"".join(defs)}{"".join(out)}</g>'
    if hop:
        body = f'<g class="titi-hop">{body}</g>'
    return shadow(width, opacity, "titi-hop-shadow" if hop else "") + body


# ── Bob ───────────────────────────────────────────────────────────────────────
def bob(uid, look=(0.0, 0.0), head=0, arm_left=16, arm_right=-16, eyes="open", opacity=0.14, move=True):
    """The cardboard robot. `look` is the gaze, -1 to 1; arm angles are in degrees."""
    c = BOB
    arm = "M-26 0 C-26 -18 -14 -26 0 -26 C14 -26 26 -18 26 0 L48 112 C54 150 32 172 0 172 C-32 172 -54 150 -48 112Z"
    body = "M-100 -76 C-100 -36 -78 -22 -44 -22 L44 -22 C78 -22 100 -36 100 -76 L88 -226 C82 -278 46 -304 0 -304 C-46 -304 -82 -278 -88 -226Z"
    belly = "M-70 -88 C-70 -62 -56 -50 -34 -50 L34 -50 C56 -50 70 -62 70 -88 L62 -200 C58 -232 34 -246 0 -246 C-34 -246 -58 -232 -62 -200Z"
    places = [f"translate({side * 70} -252) rotate({a})" for side, a in ((-1, arm_left), (1, arm_right))]
    raised = [abs(arm_left) > 60, abs(arm_right) > 60]
    out = [shadow(300, opacity), pill(-150, -46, 300, 46, 23, c["cardBase"])]
    for place, up in zip(places, raised):
        cls = ' class="bob-arm"' if up and move else ""
        out.append(f'<g transform="{place}"><path{cls} d="{arm}" fill="{c["cardBase"]}"/></g>')
    out.append(f'<path d="{body}" fill="{c["cardBase"]}"/>')
    behind = "".join(f'<path transform="{p}" d="{arm}"/>' for p in places)
    out.append(f'<clipPath id="{uid}">{behind}<rect x="-150" y="-46" width="300" height="46" rx="23"/></clipPath>'
               f'<path d="{body}" fill="none" stroke="{c["cardShade"]}" stroke-width="8" stroke-linejoin="round" clip-path="url(#{uid})"/>')
    out.append(f'<path d="{belly}" fill="{c["cardInside"]}"/>')
    for colour, r in (("wireRed", 34), ("wireYellow", 14)):
        top = -176 - r * 1.35
        out.append(f'<path d="M{-r} -96 L{-r} -176 C{-r} {top:.0f} {r} {top:.0f} {r} -176 L{r} -96" fill="none" stroke="{c[colour]}" stroke-width="12" stroke-linecap="round"/>')
    out.append(pill(-48, -112, 96, 44, 14, c["board"]))
    out.append(pill(-24, -356, 48, 60, 12, c["servo"]))
    out.append(f'<path d="M-64 -372 L-58 -314 L58 -314 L64 -372" fill="none" stroke="{c["cardBase"]}" stroke-width="24" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(f'<g transform="translate(0 -352) rotate({head})"><g{" class=" + chr(34) + "bob-head" + chr(34) if move else ""}>')
    out.append(pill(-128, -184, 256, 184, 36, c["pcb"]) + pill(-107, -163, 214, 142, 24, c["screen"]))
    lx, ly = look
    for side in (-1, 1):
        ex, ey = side * 49 + lx * 8, -84 + ly * 6
        if eyes == "happy":
            out.append(f'<path d="M{ex - 26:.1f} {ey + 14:.1f} C{ex - 24:.1f} {ey - 26:.1f} {ex + 24:.1f} {ey - 26:.1f} {ex + 26:.1f} {ey + 14:.1f}" fill="none" stroke="{c["glow"]}" stroke-width="20" stroke-linecap="round"/>')
            continue
        blink = f' class="bob-eye" style="transform-origin:{ex:.1f}px {ey:.1f}px"' if move else ""
        out.append(f"<g{blink}>" + pill(ex - 36, ey - 33, 72, 66, 25, c["glow"])
                   + pill(ex - 12 + lx * 14, ey - 15 + ly * 10, 24, 30, 11, c["screen"]) + "</g>")
        out.append(pill(ex - 27, ey - 57, 54, 12, 6, c["glow"], f'transform="rotate({side * 3} {ex:.1f} {ey - 51:.1f})"'))
    out.append("</g></g>")
    return "".join(out)


# ── Jevling ───────────────────────────────────────────────────────────────────
def jevling(uid, shape="round", eyes="open", look=(0.6, -0.3), lift=34, tilt=0, opacity=0.14, ground=True):
    """The floating creature: no mouth and no limbs, so shape and eyes carry the mood."""
    c = JEVLING
    w, h = {"round": (1, 1), "flat": (1.14, 0.86), "lean": (1.0, 1.04)}[shape]
    rx, ry, k = 88 * w, 88 * h, 0.5523
    if shape == "lean":  # stretches toward what it looks at
        d = (f"M0 {-ry:.1f} C{rx * .75:.1f} {-ry * 1.12:.1f} {rx * 1.12:.1f} {-ry * .45:.1f} {rx:.1f} {ry * .1:.1f} "
             f"C{rx * .95:.1f} {ry * .72:.1f} {rx * .5:.1f} {ry:.1f} 0 {ry:.1f} C{-rx * .6:.1f} {ry:.1f} {-rx:.1f} {ry * .6:.1f} {-rx:.1f} 0 "
             f"C{-rx:.1f} {-ry * .5:.1f} {-rx * .55:.1f} {-ry * .92:.1f} 0 {-ry:.1f}Z")
    else:
        d = (f"M0 {-ry:.1f} C{rx * k:.1f} {-ry:.1f} {rx:.1f} {-ry * k:.1f} {rx:.1f} 0 C{rx:.1f} {ry * k:.1f} {rx * k:.1f} {ry:.1f} 0 {ry:.1f} "
             f"C{-rx * k:.1f} {ry:.1f} {-rx:.1f} {ry * k:.1f} {-rx:.1f} 0 C{-rx:.1f} {-ry * k:.1f} {-rx * k:.1f} {-ry:.1f} 0 {-ry:.1f}Z")
    out = [shadow(max(70, 150 * w - lift * 0.8), opacity, "jev-shadow")] if ground else []
    out.append(f'<g class="jev-float"><g transform="translate(0 {-lift - ry:.1f}) rotate({tilt})">'
               f'<clipPath id="{uid}"><path d="{d}"/></clipPath><path d="{d}" fill="{c["shine"]}"/>'
               f'<g clip-path="url(#{uid})"><path transform="translate({-rx * .2:.1f} {ry * .17:.1f}) scale(1.02)" d="{d}" fill="{c["skin"]}"/></g>')
    lx, ly = look
    for side in (-1, 1):
        ex, ey = side * 25 + lx * 18, 4 + ly * 20
        ew, eh = {"open": (24, 48), "wide": (30, 56), "calm": (36, 12)}[eyes]
        blink = f'class="jev-eye" style="transform-origin:{ex:.1f}px {ey:.1f}px"' if eyes != "calm" else ""
        out.append(pill(ex - ew / 2, ey - eh / 2, ew, eh, min(ew, eh) / 2, c["eye"], blink))
    out.append("</g></g>")
    return "".join(out)
