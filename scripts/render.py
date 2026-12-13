"""Render the profile: assets/profile-dark.svg, assets/profile-light.svg, README.md.

Two panels: a "whoami" terminal beside an ASCII portrait, and a closing scene
of a neon torii over a koi pond at night.

Inputs: data/profile.json (hand-edited), data/github.json (scripts/fetch_github.py),
data/portrait.txt (scripts/make_portrait.py). Standard library only. Animations
are CSS + SMIL, which GitHub keeps when it serves an SVG through <img>.
"""
import json
import random
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
W, GAP = 860, 20
FONT = 'ui-monospace,"SFMono-Regular","JetBrains Mono","DejaVu Sans Mono",Menlo,Consolas,monospace'
JP = '"Hiragino Sans","Yu Gothic","Noto Sans CJK JP","Noto Sans JP",sans-serif'
CW = 0.6  # monospace advance / font-size

PALETTES = {
    "dark": dict(bg="#0d1220", bg2="#141b2d", line="#263049", ink="#e9edf5", dim="#8b94ab",
                 amb="#ffb648", grn="#9ad14f", red="#ff5468", cyn="#4fc3f7", vio="#b48cff",
                 h0="#161d30", h1="#4a3a1f", h2="#8a6324", h3="#c98a2b", h4="#ffb648"),
    "light": dict(bg="#faf8f2", bg2="#f0ece2", line="#ddd6c6", ink="#1b1f2a", dim="#676c78",
                  amb="#b36a00", grn="#4a8a12", red="#cc2a3d", cyn="#0f73a8", vio="#6a3fc8",
                  h0="#ebe6d9", h1="#f3d49a", h2="#e6ad4f", h3="#c98317", h4="#8f5a00"),
}
# Physical objects (LED board, station sign, shrine scene) look the same in both modes.
FIXED = dict(board="#07090f", led="#ffb648", ledd="#626a80")


# ---------------------------------------------------------------- helpers
def esc(s):
    return escape(str(s), {'"': "&quot;"})


def tw(s, size, ls=0.0):
    """Approximate rendered width of monospace text (CJK glyphs are ~1em)."""
    return sum(size if ord(c) > 0x2E80 else size * CW for c in s) + ls * len(s)


def text(x, y, s, size=12, cls="f-ink", anchor=None, bold=False, ls=None, jp=False, extra=""):
    a = f' text-anchor="{anchor}"' if anchor else ""
    b = ' font-weight="700"' if bold else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    f = f' font-family=\'{JP}\'' if jp else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" class="{cls}"{a}{b}{l}{f}{extra}>{s}</text>'


def ts(s, cls, bold=False, jp=False):
    b = ' font-weight="700"' if bold else ""
    f = f' font-family=\'{JP}\'' if jp else ""
    return f'<tspan class="{cls}"{b}{f}>{esc(s)}</tspan>'


def header(num, title, sub, color="amb"):
    """Section header styled as a station-number sign."""
    return (f'<rect x="28" y="24" width="42" height="42" rx="9" class="f-bg s-{color}" stroke-width="3.5"/>'
            + text(49, 39, "V", 9, "f-dim", "middle", True)
            + text(49, 58, f"{num:02d}", 15, "f-ink", "middle", True)
            + text(84, 45, esc(title), 20, "f-ink", bold=True)
            + text(84, 63, esc(sub), 11, "f-dim"))


def typing_values(n, cw, start, per, x0=0.0):
    """SMIL discrete steps that reveal n characters one at a time."""
    vals = ";".join(f"{x0 + k * cw:.1f}" for k in range(n + 1))
    return f'values="{vals}" dur="{max(n, 1) * per:.2f}s" begin="{start:.2f}s" calcMode="discrete" fill="freeze"'


# ---------------------------------------------------------------- data
def load():
    p = json.loads((ROOT / "data/profile.json").read_text())
    g_path = ROOT / "data/github.json"
    g = json.loads(g_path.read_text()) if g_path.exists() else {"repos": {}}
    portrait = (ROOT / "data/portrait.txt").read_text().rstrip("\n").split("\n")
    return p, g, portrait


# ---------------------------------------------------------------- sections
def about(p, g, portrait):
    o = [header(1, "whoami", f"~/{p['handle']}", "grn")]
    # ASCII portrait on a CRT-ish panel, revealed by a scanline
    rows, cols = len(portrait), max(len(r) for r in portrait)
    fx, fy, fw = 24, 88, 388
    cw = (fw - 24) / cols
    lh = cw / 0.55  # same glyph aspect make_portrait.py assumed
    fh = round(14 + rows * lh + 24)
    H = fy + fh + 22
    size = cw / CW
    o.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="10" class="f-board"/>')
    o.append(f'<clipPath id="crt"><rect x="{fx}" y="{fy}" width="{fw}" height="0">'
             f'<animate attributeName="height" values="0;{fh}" dur="2.4s" begin="0.3s" fill="freeze"/></rect></clipPath>')
    lines = []
    for i, r in enumerate(portrait):
        if r.strip():
            lines.append(f'<text x="{fx + 12}" y="{fy + 14 + i * lh + lh * 0.8:.1f}" textLength="{len(r) * cw:.1f}" '
                         f'lengthAdjust="spacingAndGlyphs" xml:space="preserve">{esc(r)}</text>')
    o.append(f'<g clip-path="url(#crt)" font-size="{size:.2f}" class="f-led">{"".join(lines)}</g>')
    o.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="10" fill="url(#scan)"/>')
    o.append(f'<clipPath id="crt2"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="10"/></clipPath>')
    o.append(f'<g clip-path="url(#crt2)"><rect class="scanbar" x="{fx}" y="{fy - 40}" width="{fw}" height="40" fill="url(#scanbar)"/></g>')
    o.append(text(fx + 12, fy + fh - 10, f"avatar → ascii · {cols}×{rows}", 9, "f-ledd"))

    # terminal that types its commands
    tx, ty, tw_, th = 428, 88, 408, fh
    o.append(f'<rect x="{tx}" y="{ty}" width="{tw_}" height="{th}" rx="10" class="f-bg2 s-line"/>')
    o.append(f'<path d="M{tx} {ty + 28}H{tx + tw_}" class="s-line"/>')
    for i, c in enumerate(("red", "amb", "grn")):
        o.append(f'<circle cx="{tx + 18 + i * 16}" cy="{ty + 14}" r="5" class="f-{c}"/>')
    o.append(text(tx + tw_ / 2, ty + 18, "vj@arch: ~", 11, "f-dim", "middle"))
    script = [("cmd", "whoami"), ("out", f"{p['name'].lower()} · {p['handle']}"),
              ("cmd", "cat ~/.focus"), *[("out", f) for f in p["focus"]],
              ("cmd", "echo $SCHOOL"), ("out", p["school"]),
              ("cmd", "ls ~/langs"), ("out", "   ".join(p["langs"])),
              ("cmd", "ls ~/projects | wc -l"), ("out", str(sum(1 for r in g["repos"].values() if not r["fork"]))),
              ("cmd", "uname -o"), ("out", p["os"]),
              ("cmd", "cat motto.txt"), ("out", f'"{p["motto"]}"'),
              ("end", "")]
    size, x = 12.5, tx + 18
    lh = min(22.0, (th - 74) / (len(script) - 1))
    cw = size * CW
    t = 0.9
    for i, (kind, s) in enumerate(script):
        y = ty + 54 + i * lh
        if kind == "out":
            o.append(text(x + 2, y, esc(s), size, "f-dim", extra=' opacity="0"')[:-7]
                     + f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>')
            t += 0.12
            continue
        prompt = text(x, y, ts("❯ ", "f-grn", True), size, "f-ink", extra=' opacity="0"')[:-7]
        o.append(prompt + f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>')
        if kind == "end":
            o.append(f'<rect x="{x + 2 * cw + 2:.1f}" y="{y - 11}" width="8" height="14" class="f-amb blink" opacity="0">'
                     f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></rect>')
            break
        cx = x + 2 * cw
        o.append(f'<clipPath id="cmd{i}"><rect x="{cx:.1f}" y="{y - 14}" height="20" width="0">'
                 f'<animate attributeName="width" {typing_values(len(s), cw, t + 0.25, 0.06)}/></rect></clipPath>')
        o.append(f'<g clip-path="url(#cmd{i})">{text(cx, y, esc(s), size, "f-ink", bold=True)}</g>')
        t += 0.25 + len(s) * 0.06 + 0.3
    return "".join(o), H, ""


def footer(p, g):
    """Closing scene: a neon torii over a koi pond at night."""
    H, WL = 300, 222  # height, waterline
    rnd = random.Random(15_05)
    PINK, VERM, LAMP = "#ffc2d6", "#ff5a3c", "#ffcf7a"
    o = [f'<clipPath id="night"><rect width="{W}" height="{H}" rx="16"/></clipPath>',
         f'<g clip-path="url(#night)"><rect width="{W}" height="{H}" fill="url(#sky)"/>']
    for _ in range(40):
        x, y = rnd.uniform(10, 850), rnd.uniform(8, WL - 20)
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice((0.7, 1, 1.2))}" fill="#e9edf5" class="twinkle" '
                 f'style="animation-delay:{rnd.uniform(0, 5):.1f}s;animation-duration:{rnd.uniform(2.5, 5):.1f}s"/>')
    # moon
    mx, my = 792, 64
    o.append(f'<mask id="crescent"><rect width="{W}" height="{H}" fill="#fff"/><circle cx="{mx + 11}" cy="{my - 7}" r="21" fill="#000"/></mask>'
             f'<circle cx="{mx}" cy="{my}" r="64" fill="url(#moonglow)"/>'
             f'<circle cx="{mx}" cy="{my}" r="24" fill="#f6e9d0" mask="url(#crescent)"/>')

    # torii (drawn once, reused for its reflection)
    cx = 262
    torii = (f'<path d="M{cx - 104} 92Q{cx} 106 {cx + 104} 92L{cx + 97} 104Q{cx} 116 {cx - 97} 104Z"/>'  # kasagi
             f'<rect x="{cx - 88}" y="108" width="176" height="7" rx="1"/>'                          # shimaki
             f'<rect x="{cx - 80}" y="138" width="160" height="8" rx="1"/>'                          # nuki
             f'<rect x="{cx - 5}" y="115" width="10" height="23"/>'                                  # gakuzuka
             f'<rect x="{cx - 64}" y="115" width="11" height="{WL - 115}"/>'                         # pillars
             f'<rect x="{cx + 53}" y="115" width="11" height="{WL - 115}"/>')
    o.append(f'<g id="torii" class="neon" fill="{VERM}" fill-opacity=".14" stroke="{VERM}" stroke-width="2.2" '
             f'stroke-linejoin="round" filter="url(#glow)">{torii}</g>')

    # sakura branch from the top-left corner, swaying
    twigs = ["M-6 -4C40 14 80 30 120 56S170 92 206 104", "M60 22C70 40 66 58 74 76",
             "M118 55C134 44 150 40 168 42", "M150 80C150 96 142 108 132 118", "M30 10C36 26 30 38 22 50"]
    br = [f'<path d="{d}" fill="none" stroke="#3b2632" stroke-width="{4 if i == 0 else 2.2}" stroke-linecap="round"/>'
          for i, d in enumerate(twigs)]
    for bx, by, s in [(206, 104, 1.1), (190, 96, .8), (168, 42, 1), (150, 40, .7), (132, 118, 1), (142, 106, .75),
                      (74, 76, 1.05), (68, 60, .75), (22, 50, .9), (32, 34, .7), (120, 56, .9), (96, 40, .8),
                      (48, 20, .85), (178, 78, .7)]:
        petals = "".join(f'<ellipse cx="0" cy="-4.3" rx="3.4" ry="4.4" transform="rotate({k * 72})"/>' for k in range(5))
        br.append(f'<g transform="translate({bx} {by}) scale({s})" fill="{PINK}">{petals}'
                  f'<circle r="1.7" fill="#ff7aa2"/></g>')
    o.append(f'<g class="sway">{"".join(br)}</g>')

    # pond
    o.append(f'<rect x="0" y="{WL}" width="{W}" height="{H - WL}" fill="url(#pond)"/>')
    o.append(f'<path d="M0 {WL}H{W}" stroke="#2c3556" stroke-width="1.5"/>')
    o.append(f'<clipPath id="water"><rect x="0" y="{WL}" width="{W}" height="{H - WL}"/></clipPath>'
             f'<g clip-path="url(#water)"><g class="shimmer" opacity=".28">'
             f'<g transform="translate(0 {2 * WL}) scale(1 -1)" fill="{VERM}" fill-opacity=".2" stroke="{VERM}" '
             f'stroke-width="2.2">{torii}</g></g></g>')
    for i, y in enumerate(range(WL + 12, H, 15)):
        o.append(f'<path d="M0 {y}H{W}" stroke="#8b94ab" stroke-opacity=".22" stroke-width="1.2" '
                 f'stroke-dasharray="{rnd.randint(14, 26)} {rnd.randint(14, 30)}" class="ripple" '
                 f'style="animation-duration:{9 + i * 3}s"/>')
    for x, y, rx in ((700, 238, 24), (612, 284, 15), (88, 270, 17)):
        o.append(f'<path d="M{x} {y}m{-rx} 0a{rx} {rx * .3:.1f} 0 1 0 {2 * rx} 0l{-rx} 0z" fill="#22402e" opacity=".8"/>')
    for x, y, d in ((420, 262, 0), (520, 288, 2.2), (770, 270, 4.1)):
        o.append(f'<ellipse cx="{x}" cy="{y}" rx="26" ry="5" fill="none" stroke="#c9d1e6" stroke-width="1" '
                 f'class="ring" style="animation-delay:{d}s"/>')
    # koi
    koi = ('<g class="koi"><path class="tail" d="M-13 0L-23 -6Q-20 0 -23 6Z" fill="#f4f1ec"/>'
           '<ellipse rx="14" ry="5" fill="#f4f1ec"/><ellipse cx="3" cy="-1.5" rx="5" ry="2.6" fill="#ff5a3c"/>'
           '<ellipse cx="-6" cy="1" rx="3.5" ry="2" fill="#ff5a3c"/><circle cx="10" cy="-1.5" r=".9" fill="#222"/></g>')
    for y, dur, delay, flip in ((248, 19, -3, False), (276, 25, -14, True), (262, 31, -22, False)):
        inner = f'<g transform="translate(0 {y}){" scale(-1 1)" if flip else ""}">{koi}</g>'
        o.append(f'<g class="{"swimL" if flip else "swimR"}" style="animation-duration:{dur}s;animation-delay:{delay}s">{inner}</g>')
    # stone lanterns (toro) on the bank
    for lx in (104, 430, 700):
        o.append(f'<g transform="translate({lx} {WL})"><rect x="-10" y="-4" width="20" height="4" fill="#4a5068"/>'
                 f'<rect x="-3" y="-18" width="6" height="14" fill="#4a5068"/><rect x="-9" y="-33" width="18" height="15" rx="2" fill="#3a4058"/>'
                 f'<rect x="-5" y="-29" width="10" height="9" fill="{LAMP}" class="lamp" filter="url(#glow)"/>'
                 f'<path d="M-14 -33L0 -42L14 -33Z" fill="#4a5068"/></g>')
        o.append(f'<ellipse cx="{lx}" cy="{WL + 14}" rx="6" ry="16" fill="{LAMP}" opacity=".12"/>')
    # falling petals over everything
    for _ in range(18):
        x = rnd.uniform(60, 900)
        o.append(f'<g transform="translate({x:.0f} -12)"><ellipse rx="3" ry="2" fill="{PINK}" class="petal" '
                 f'style="animation-delay:{-rnd.uniform(0, 14):.1f}s;animation-duration:{rnd.uniform(10, 16):.1f}s"/></g>')
    o.append("</g>")
    # text
    tx = 600
    o.append(text(tx, 118, "thanks for riding the vector line", 19, "", "middle", True, extra=' fill="#e9edf5"'))
    o.append(text(tx, 144, "next stop: whatever I build next", 12, "", "middle", extra=' fill="#8b94ab"'))
    prompt = f"~/{p['handle']} $ exit"
    o.append(text(tx - 6, 174, esc(prompt), 12.5, "f-led", "middle"))
    o.append(f'<rect x="{tx - 6 + tw(prompt, 12.5) / 2 + 4:.1f}" y="164" width="8" height="13" class="f-led blink"/>')
    return "".join(o), H, ""


# ---------------------------------------------------------------- assembly
BASE_CSS = """
.blink{animation:blink 1.05s steps(1) infinite}@keyframes blink{50%{opacity:0}}
.twinkle{animation:twinkle 3.5s ease-in-out infinite}@keyframes twinkle{50%{opacity:.15}}
.scanbar{animation:scanbar 5s linear infinite}@keyframes scanbar{from{transform:translateY(0)}to{transform:translateY(400px)}}
.neon{animation:neon 7s linear infinite}
@keyframes neon{0%,100%{opacity:1}46%{opacity:1}47%{opacity:.55}48%{opacity:1}50%{opacity:.7}51%{opacity:1}}
.sway{transform-box:view-box;transform-origin:0 0;animation:sway 7s ease-in-out infinite}
@keyframes sway{50%{transform:rotate(1.6deg)}}
.shimmer{animation:shimmer 3.2s ease-in-out infinite}@keyframes shimmer{50%{transform:translateX(3px) scaleY(.98)}}
.ripple{animation:ripple linear infinite}@keyframes ripple{to{stroke-dashoffset:-240}}
.ring{transform-box:fill-box;transform-origin:center;animation:ring 6s ease-out infinite both}
@keyframes ring{0%{transform:scale(.2);opacity:0}15%{opacity:.5}100%{transform:scale(1.6);opacity:0}}
.swimR{animation:swimR linear infinite}@keyframes swimR{from{transform:translateX(-60px)}to{transform:translateX(920px)}}
.swimL{animation:swimL linear infinite}@keyframes swimL{from{transform:translateX(920px)}to{transform:translateX(-60px)}}
.tail{transform-box:fill-box;transform-origin:right center;animation:tail .7s ease-in-out infinite alternate}
@keyframes tail{to{transform:scaleY(.6) skewY(8deg)}}
.lamp{animation:lamp 3s ease-in-out infinite}@keyframes lamp{30%{opacity:.75}60%{opacity:.95}80%{opacity:.7}}
.petal{animation:petal linear infinite}
@keyframes petal{0%{transform:translate(0,0) rotate(0);opacity:0}8%{opacity:.9}100%{transform:translate(-170px,320px) rotate(600deg);opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

DEFS = """<defs>
<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" opacity=".28"/></pattern>
<linearGradient id="scanbar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb648" stop-opacity="0"/><stop offset="1" stop-color="#ffb648" stop-opacity=".16"/></linearGradient>
<radialGradient id="moonglow"><stop offset=".3" stop-color="#f4e7c5" stop-opacity=".16"/><stop offset="1" stop-color="#f4e7c5" stop-opacity="0"/></radialGradient>
<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="pond" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#121a33"/><stop offset="1" stop-color="#0a0f1f"/></linearGradient>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#070b17"/><stop offset="1" stop-color="#1a2040"/></linearGradient>
</defs>"""


def build_svg(mode, p, g, portrait):
    pal = {**PALETTES[mode], **FIXED}
    css = "svg{" + ";".join(f"--{k}:{v}" for k, v in pal.items()) + f";font-family:{FONT}}}"
    css += "".join(f".f-{k}{{fill:var(--{k})}}.s-{k}{{stroke:var(--{k})}}" for k in pal)
    css += BASE_CSS.replace("\n", "")
    parts = [about(p, g, portrait), footer(p, g)]
    body, y = [], 0
    for i, (svg, h, style) in enumerate(parts):
        css += style
        panel = "" if i == len(parts) - 1 else f'<rect x=".75" y=".75" width="{W - 1.5}" height="{h - 1.5}" rx="16" class="f-bg s-line" stroke-width="1.5"/>'
        body.append(f'<g transform="translate(0 {y})">{panel}{svg}</g>')
        y += h + GAP
    H = y - GAP
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{esc(alt_text(p, g))}"><title>{esc(p["name"])} · {esc(p["handle"])}</title>'
            f'<style><![CDATA[{css}]]></style>{DEFS}{"".join(body)}</svg>\n')


def alt_text(p, g):
    return (f'{p["name"]} ({p["handle"]}): an ASCII portrait beside a terminal. {p["school"]}; '
            f'focused on {" and ".join(p["focus"])}; writes {", ".join(p["langs"])}. '
            f'Motto: {p["motto"]}. Closing scene: a neon torii gate over a koi pond at night.')


def readme(p, g):
    return "\n".join([
        "<!-- Generated by scripts/render.py from data/profile.json. Edit that file, not this one. -->",
        "",
        '<div align="center">',
        "",
        "<picture>",
        '  <source media="(prefers-color-scheme: light)" srcset="assets/profile-light.svg">',
        f'  <img src="assets/profile-dark.svg" width="860" alt="{esc(alt_text(p, g))}">',
        "</picture>",
        "",
        " · ".join(f'<a href="{l["url"]}">{l["label"]} {l["text"]}</a>' for l in p["links"]),
        "",
        "</div>",
        "",
    ])


def main():
    p, g, portrait = load()
    (ROOT / "assets").mkdir(exist_ok=True)
    for mode in PALETTES:
        out = ROOT / "assets" / f"profile-{mode}.svg"
        out.write_text(build_svg(mode, p, g, portrait))
        print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
    (ROOT / "README.md").write_text(readme(p, g))
    print("wrote README.md")


if __name__ == "__main__":
    main()
