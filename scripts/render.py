"""Render the profile: assets/profile-dark.svg, assets/profile-light.svg, README.md.

Inputs: data/profile.json (hand-edited), data/github.json (scripts/fetch_github.py),
data/portrait.txt (scripts/make_portrait.py). Standard library only.

The theme is a night-time rail line: each section is a station, projects are a
departure board, the stack is a metro map. Animations are CSS + SMIL, which
GitHub keeps when it serves an SVG through <img>.
"""
import hashlib
import json
import random
from datetime import date, datetime, timedelta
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
FIXED = dict(board="#07090f", bline="#1b2030", led="#ffb648", ledg="#9ad14f", ledr="#ff5468",
             ledc="#4fc3f7", ledv="#b48cff", ledw="#d3d8e2", ledd="#626a80")
TYPE_COLOR = {"agent": "ledr", "ml": "ledv", "systems": "ledc", "web": "ledg", "tools": "led"}
LANE_COLOR = {"main": "grn", "team": "cyn", "oss": "vio"}


# ---------------------------------------------------------------- helpers
def esc(s):
    return escape(str(s), {'"': "&quot;"})


def tw(s, size, ls=0.0):
    """Approximate rendered width of monospace text (CJK glyphs are ~1em)."""
    return sum(size if ord(c) > 0x2E80 else size * CW for c in s) + ls * len(s)


def fit(s, size, width):
    while s and tw(s, size) > width:
        s = s[:-2].rstrip(" ·") + "…"
    return s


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
    g = json.loads(g_path.read_text()) if g_path.exists() else {"days": [], "repos": {}, "fetched": ""}
    portrait = (ROOT / "data/portrait.txt").read_text().rstrip("\n").split("\n")
    return p, g, portrait


def project_rows(p, g):
    today = datetime.strptime(g["fetched"], "%Y-%m-%d") if g.get("fetched") else datetime.now()
    rows = []
    for pr in p["projects"]:
        meta = g["repos"].get(pr["repo"], {})
        created = (meta.get("created") or pr.get("created") or "")[:7]
        pushed = meta.get("pushed")
        recent = pushed and (today - datetime.strptime(pushed[:10], "%Y-%m-%d")).days <= 21
        status = pr.get("status") or ("live" if pr.get("homepage") or meta.get("homepage")
                                      else "boarding" if recent else "arrived")
        rows.append({**pr, "name": pr.get("name", pr["repo"]), "created": created,
                     "stars": meta.get("stars", 0), "status": status,
                     "url": f"https://github.com/{p['handle']}/{pr['repo']}"})
    return rows


def contrib_stats(days):
    counts = [d["count"] for d in days]
    total = sum(counts)
    active = sum(1 for c in counts if c)
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur, i = 0, len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1  # today may not have anything yet
    while i >= 0 and counts[i]:
        cur, i = cur + 1, i - 1
    best = max(days, key=lambda d: d["count"]) if days else {"date": "", "count": 0}
    months = {}
    for d in days:
        months[d["date"][:7]] = months.get(d["date"][:7], 0) + d["count"]
    busiest = max(months, key=months.get) if months else ""
    return dict(total=total, active=active, longest=longest, current=cur, best=best, busiest=busiest)


# ---------------------------------------------------------------- sections
def hero(p, g):
    H = 400
    o = []
    # station-number badge + the line used as a nav bar, with a train stopping at each station
    o.append('<rect x="24" y="18" width="48" height="48" rx="10" class="f-bg s-grn" stroke-width="4"/>')
    o.append(text(48, 36, "V", 10, "f-dim", "middle", True) + text(48, 57, esc(p["station"]), 18, "f-ink", "middle", True))
    stops = ["whoami", "departures", "express", "network", "ridership", "log"]
    x0, x1, ly = 100, 828, 42
    xs = [x0 + 30 + i * (x1 - x0 - 60) / (len(stops) - 1) for i in range(len(stops))]
    o.append(f'<path d="M{x0} {ly}H{x1}" class="s-grn" stroke-width="6" stroke-linecap="round"/>')
    o.append(f'<g class="navtrain" transform="translate({xs[0]:.1f} {ly})"><rect x="-17" y="-7" width="34" height="14" rx="7" class="f-amb"/>'
             '<rect x="-10" y="-3" width="5" height="5" rx="1" class="f-bg"/><rect x="-2" y="-3" width="5" height="5" rx="1" class="f-bg"/>'
             '<rect x="6" y="-3" width="5" height="5" rx="1" class="f-bg"/></g>')
    for i, (x, s) in enumerate(zip(xs, stops)):
        o.append(f'<circle cx="{x:.1f}" cy="{ly}" r="6.5" class="f-bg s-ink" stroke-width="2.8"/>')
        o.append(text(x, ly + 24, s, 10, "f-dim", "middle", ls=1))
    # keyframes: travel between stations, dwell at each, fade at the end and loop
    travel, dwell = 1.5, 1.1
    total = len(xs) * dwell + (len(xs) - 1) * travel + 1.0
    t, frames = 0.0, []
    for i, x in enumerate(xs):
        frames.append((t, x, 1)); t += dwell; frames.append((t, x, 1))
        if i < len(xs) - 1:
            t += travel
    frames.append((total - 0.5, xs[-1], 0)); frames.append((total, xs[0], 0))
    kf = "".join(f"{100 * a / total:.2f}%{{transform:translate({x:.1f}px,{ly}px);opacity:{op}}}" for a, x, op in frames)
    style = f"@keyframes navtrain{{{kf}}}.navtrain{{animation:navtrain {total:.1f}s ease-in-out infinite}}"

    # identity
    o.append(text(40, 120, ts(p["kana"], "f-dim", jp=True) + ts("  ·  " + p["handle"], "f-dim"), 13, "f-dim", ls=2))
    o.append(text(40, 168, esc(p["name"]), 42, "f-ink", bold=True))
    # typed roles: one clip rect per role, all on one shared cycle; the cursor follows
    size, px = 20, 40 + tw("I build ", 20)
    cw = size * CW
    per, back, hold = 0.075, 0.035, 1.8
    starts, t = [], 0.4
    for r in p["roles"]:
        starts.append(t)
        t += len(r) * per + hold + len(r) * back + 0.35
    cycle = t
    o.append(text(40, 210, "I build", size, "f-ink"))
    cursor_ev = [(0.0, 0.0)]
    for i, (r, st) in enumerate(zip(p["roles"], starts)):
        ev = [(0.0, 0.0)]
        for k in range(1, len(r) + 1):
            ev.append((st + k * per, k * cw))
        te = st + len(r) * per + hold
        for k in range(len(r) - 1, -1, -1):
            te += back
            ev.append((te, k * cw))
        cursor_ev += ev[1:]
        kt = ";".join(f"{a / cycle:.4f}" for a, _ in ev)
        vals = ";".join(f"{v:.1f}" for _, v in ev)
        o.append(f'<clipPath id="role{i}"><rect x="{px:.1f}" y="186" height="34" width="0">'
                 f'<animate attributeName="width" values="{vals}" keyTimes="{kt}" dur="{cycle:.2f}s" '
                 f'calcMode="discrete" repeatCount="indefinite"/></rect></clipPath>')
        o.append(f'<g clip-path="url(#role{i})">{text(px, 210, esc(r), size, "f-amb", bold=True)}</g>')
    cursor_ev.sort()
    kt = ";".join(f"{a / cycle:.4f}" for a, _ in cursor_ev)
    vals = ";".join(f"{px + v + 2:.1f}" for _, v in cursor_ev)
    o.append(f'<rect x="{px + 2:.1f}" y="192" width="11" height="22" class="f-amb blink">'
             f'<animate attributeName="x" values="{vals}" keyTimes="{kt}" dur="{cycle:.2f}s" '
             f'calcMode="discrete" repeatCount="indefinite"/></rect>')
    o.append(text(40, 248, esc(p["school"]), 14, "f-dim"))
    o.append(text(40, 272, ts("now: ", "f-amb") + ts("  ·  ".join(p["focus"]), "f-dim"), 14, "f-dim"))
    # pills
    x = 40
    pills = [("i like to build stuff", "grn", True), ("veni · vidi · vici", "amb", False)]
    pills += [(f'{l["label"]} {l["text"]}', "cyn", False) for l in p["links"][:1]]
    for label, col, pulse in pills:
        w = tw(label, 12) + 40
        o.append(f'<rect x="{x}" y="296" width="{w:.0f}" height="30" rx="15" class="f-bg2 s-line"/>')
        o.append(f'<circle cx="{x + 16}" cy="311" r="4" class="f-{col}{" pulse" if pulse else ""}"/>')
        o.append(text(x + 28, 315, esc(label), 12, "f-ink"))
        x += w + 10

    # station name sign (eki-meihyo)
    sx, sy, sw, sh = 548, 96, 272, 150
    sign = [f'<rect x="{sx + 44}" y="{sy + sh - 4}" width="6" height="58" fill="#59606f"/>',
            f'<rect x="{sx + sw - 50}" y="{sy + sh - 4}" width="6" height="58" fill="#59606f"/>',
            f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="7" fill="#f4f4f0" stroke="#b9bdc6" stroke-width="1.5"/>',
            f'<rect x="{sx + 14}" y="{sy + 14}" width="34" height="34" rx="7" fill="#fff" stroke="{FIXED["ledg"]}" stroke-width="3.5"/>',
            text(sx + 31, sy + 27, "V", 8, "", "middle", True, extra=' fill="#333"'),
            text(sx + 31, sy + 43, esc(p["station"]), 13, "", "middle", True, extra=' fill="#111"'),
            text(sx + sw / 2 + 8, sy + 66, esc(p["kana"]), 34, "", "middle", True, jp=True, extra=' fill="#141414"'),
            text(sx + sw / 2 + 8, sy + 92, "vector", 15, "", "middle", ls=5, extra=' fill="#3a3f4a"'),
            f'<rect x="{sx}" y="{sy + 106}" width="{sw}" height="30" fill="#5c9e22"/>',
            text(sx + 14, sy + 126, "← " + ts("しらべ", "", jp=True) + " shirabe", 11, "", extra=' fill="#fff"'),
            text(sx + sw - 14, sy + 126, "??? next →", 11, "", "end", extra=' fill="#fff"')]
    o.append(f'<g class="flicker">{"".join(sign)}</g>')

    # LED ticker
    items = "  ◆  ".join(s.upper() for s in p["ticker"]) + "  ◆  "
    size, ls = 13, 1.5
    L = tw(items, size, ls)
    o.append(f'<clipPath id="tick"><rect x="24" y="350" width="{W - 48}" height="30" rx="6"/></clipPath>')
    o.append(f'<rect x="24" y="350" width="{W - 48}" height="30" rx="6" class="f-board"/>')
    o.append(f'<g clip-path="url(#tick)"><g class="ticker">'
             + text(36, 370, esc(items), size, "f-led", bold=True, ls=ls, extra=' xml:space="preserve"')
             + text(36 + L, 370, esc(items), size, "f-led", bold=True, ls=ls, extra=' xml:space="preserve"')
             + '</g><rect x="24" y="350" width="812" height="30" fill="url(#ledgrid)"/></g>')
    style += (f"@keyframes ticker{{to{{transform:translateX(-{L:.1f}px)}}}}"
              f".ticker{{animation:ticker {L / 45:.1f}s linear infinite}}")
    return "".join(o), H, style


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


def departures(p, g):
    rows = project_rows(p, g)
    bx, by, bw = 24, 86, W - 48
    rh = 50
    bh = 40 + 26 + len(rows) * rh + 10
    H = by + bh + 24
    o = [header(2, "departures", "projects, newest first", "amb")]
    o.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" class="f-board" stroke="#000" stroke-width="2"/>')
    o.append(f'<rect x="{bx + 5}" y="{by + 5}" width="{bw - 10}" height="{bh - 10}" rx="7" fill="none" class="s-bline"/>')
    o.append(text(bx + 20, by + 27, ts("発車案内", "f-led", True, True) + ts("  DEPARTURES", "f-led", True), 15, "f-led", ls=2))
    o.append(text(bx + bw - 20, by + 27, f"updated {g.get('fetched', '')}", 10.5, "f-ledd", "end", ls=1))
    o.append(f'<path d="M{bx + 12} {by + 40}H{bx + bw - 12}" class="s-bline" stroke-width="1.5"/>')
    cols = {"since": bx + 20, "train": bx + 86, "dest": bx + 182, "via": bx + 446, "status": bx + bw - 20}
    hy = by + 58
    for k, label in (("since", "SINCE"), ("train", "TRAIN"), ("dest", "DESTINATION"), ("via", "VIA")):
        o.append(text(cols[k], hy, label, 9.5, "f-ledd", ls=1.5))
    o.append(text(cols["status"], hy, "STATUS", 9.5, "f-ledd", "end", ls=1.5))
    for i, r in enumerate(rows):
        ry = by + 66 + i * rh
        c = TYPE_COLOR.get(r["type"], "led")
        row = [text(cols["since"], ry + 22, r["created"][2:].replace("-", "."), 14, "f-led", bold=True),
               f'<rect x="{cols["train"]}" y="{ry + 9}" width="74" height="18" rx="4" fill="none" class="s-{c}" stroke-width="1.3"/>',
               text(cols["train"] + 37, ry + 22, r["type"].upper(), 9.5, f"f-{c}", "middle", True, ls=1),
               text(cols["dest"], ry + 22, ts(r["name"], "f-led", True)
                    + (ts(f'  ★{r["stars"]}', "f-ledd") if r["stars"] else ""), 16, "f-led"),
               text(cols["dest"], ry + 40, esc(fit(r["tagline"], 10.5, cols["status"] - cols["dest"])), 10.5, "f-ledw"),
               text(cols["via"], ry + 22, esc(fit(" · ".join(r["stack"]), 10.5, cols["status"] - cols["via"] - 96)), 10.5, "f-ledd")]
        if r["status"] == "live":
            row.append(text(cols["status"], ry + 22, "● LIVE", 11, "f-ledg", "end", True, ls=1))
        elif r["status"] == "boarding":
            row.append(text(cols["status"], ry + 22, "▶ BOARDING", 11, "f-led blink", "end", True, ls=1))
        else:
            row.append(text(cols["status"], ry + 22, "ARRIVED", 11, "f-ledd", "end", True, ls=1))
        o.append(f'<a href="{esc(r["url"])}"><g class="flip" style="animation-delay:{0.15 + i * 0.09:.2f}s">{"".join(row)}</g></a>')
        if i < len(rows) - 1:
            o.append(f'<path d="M{bx + 14} {ry + rh}H{bx + bw - 14}" class="s-bline" stroke-dasharray="2 4"/>')
    o.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="url(#ledgrid)"/>')
    return "".join(o), H, ""


def flagship(p, g):
    f = p["flagship"]
    H = 432
    stars = g["repos"].get(f["repo"], {}).get("stars", 0)
    o = [header(3, f"limited express: {f['title']}", f["subtitle"], "red")]
    label = f"{p['handle']}/{f['repo']}" + (f"  ★{stars}" if stars else "")
    o.append(text(W - 28, 45, esc(label), 11, "f-dim", "end"))
    bw, bh, gap = 170, 56, 33
    xs = [40 + i * (bw + gap) for i in range(4)]
    cxs = [x + bw / 2 for x in xs]
    my, dy = 150, 290
    hub = cxs[f["hub"]]
    # track + packets (drawn before the boxes so the boxes hide them)
    o.append(f'<path id="mainline" d="M{cxs[0]} {my}H{cxs[-1]}" class="s-red" stroke-width="6" stroke-linecap="round"/>')
    for k in range(3):
        o.append(f'<circle r="4.5" class="f-amb"><animateMotion dur="3.6s" begin="{-k * 1.2:.1f}s" repeatCount="indefinite">'
                 f'<mpath href="#mainline"/></animateMotion></circle>')
    for i, cx in enumerate(cxs):
        if abs(cx - hub) < 1:
            d = f"M{hub} {my + bh / 2}V{dy - bh / 2}"
        else:
            s = 1 if cx > hub else -1
            d = (f"M{hub} {my + bh / 2}V{my + 48}Q{hub} {my + 58} {hub + 10 * s} {my + 58}"
                 f"H{cx - 10 * s}Q{cx} {my + 58} {cx} {my + 68}V{dy - bh / 2}")
        o.append(f'<path id="br{i}" d="{d}" fill="none" class="s-red" stroke-width="3.5" opacity=".55"/>')
        o.append(f'<circle r="3.5" class="f-cyn"><animateMotion dur="{3.2 + i * 0.4:.1f}s" begin="{-i * 0.7:.1f}s" '
                 f'repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;.5;1" calcMode="linear">'
                 f'<mpath href="#br{i}"/></animateMotion></circle>')
    for i, (x, st) in enumerate(zip(xs, f["line"])):
        is_hub = i == f["hub"]
        o.append(f'<rect x="{x}" y="{my - bh / 2}" width="{bw}" height="{bh}" rx="10" class="f-bg2 s-{"red" if is_hub else "line"}"'
                 f' stroke-width="{2.5 if is_hub else 1.5}"/>')
        o.append(text(x + bw / 2, my - 3, esc(st["label"]), 14, "f-ink", "middle", True))
        o.append(text(x + bw / 2, my + 15, esc(st["sub"]), 10, "f-dim", "middle"))
    for x, dp in zip(xs, f["depots"]):
        o.append(f'<rect x="{x}" y="{dy - bh / 2}" width="{bw}" height="{bh}" rx="10" class="f-bg s-line" stroke-width="1.5"/>')
        o.append(text(x + bw / 2, dy - 3, esc(dp["label"]), 13, "f-ink", "middle", True))
        o.append(text(x + bw / 2, dy + 15, esc(dp["sub"]), 10, "f-dim", "middle"))
    n = len(f["facts"])
    fw = (W - 48 - (n - 1) * 14) / n
    for i, fc in enumerate(f["facts"]):
        x = 24 + i * (fw + 14)
        o.append(f'<g class="rise" style="animation-delay:{0.2 + i * 0.1:.1f}s">'
                 f'<rect x="{x:.1f}" y="350" width="{fw:.1f}" height="58" rx="10" class="f-bg2 s-line"/>'
                 + text(x + fw / 2, 379, esc(fc["value"]), 22, "f-amb", "middle", True)
                 + text(x + fw / 2, 398, esc(fc["label"]), 10.5, "f-dim", "middle", ls=1) + "</g>")
    return "".join(o), H, ""


def network(p, g):
    lines = p["network"]
    sp = 72
    H = 96 + len(lines) * sp + 20
    o = [header(4, "network map", "what I build with, one line per domain", "cyn")]
    x0, x1, dip = 172, 832, 24

    for i, ln in enumerate(lines):
        y = 116 + i * sp
        c = ln["color"]
        n = len(ln["stops"])
        xs = [x0 + 22 + k * (x1 - x0 - 44) / (n - 1) for k in range(n)]
        # two 45-degree bends, each centred in the gap between two stations
        a, b = max(1, n // 3), max(2, n - n // 3)
        d1 = (xs[a - 1] + xs[a]) / 2 - dip / 2
        d2 = (xs[b - 1] + xs[b]) / 2 - dip / 2

        def y_at(x, y=y, d1=d1, d2=d2):
            if x <= d1: return y
            if x <= d1 + dip: return y + (x - d1)
            if x <= d2: return y + dip
            if x <= d2 + dip: return y + dip - (x - d2)
            return y

        o.append(f'<circle cx="44" cy="{y}" r="15" class="f-{c}"/>')
        o.append(text(44, y + 5, ln["code"], 14, "f-bg", "middle", True))
        o.append(text(68, y + 4, esc(ln["name"]), 12, f"f-{c}", bold=True))
        d = f"M{x0} {y}H{d1:.1f}l{dip} {dip}H{d2:.1f}l{dip} {-dip}H{x1}"
        o.append(f'<path id="net{i}" d="{d}" pathLength="1" fill="none" class="s-{c} draw" stroke-width="7" '
                 f'stroke-linecap="round" stroke-linejoin="round" style="animation-delay:{i * 0.18:.2f}s"/>')
        o.append(f'<g><rect x="-13" y="-5.5" width="26" height="11" rx="5.5" class="f-{c} s-bg" stroke-width="2"/>'
                 f'<animateMotion dur="{11 + i * 1.7:.1f}s" begin="{-i * 2.3:.1f}s" repeatCount="indefinite" rotate="auto" '
                 f'keyPoints="0;1;0" keyTimes="0;.5;1" calcMode="linear"><mpath href="#net{i}"/></animateMotion></g>')
        for k, (sx, s) in enumerate(zip(xs, ln["stops"])):
            sy = y_at(sx)
            o.append(f'<g class="pop" style="animation-delay:{0.5 + i * 0.18 + k * 0.05:.2f}s">'
                     f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="6.5" class="f-bg s-ink" stroke-width="2.6"/>'
                     + text(sx, sy - 13 if sy == y else sy + 22, esc(s), 11, "f-ink", "middle") + "</g>")
    return "".join(o), H, ""


def ridership(p, g):
    days = g["days"]
    st = contrib_stats(days)
    o = [header(5, "ridership", "contributions, last 12 months", "amb")]
    if not days:
        return "".join(o), 100, ""
    first = date.fromisoformat(days[0]["date"])
    pad = (first.weekday() + 1) % 7  # weeks start on Sunday
    cells = [None] * pad + days
    ncol = (len(cells) + 6) // 7
    step, sz = 14, 11
    gw = ncol * step - 3
    gx, gy = (W - gw) / 2 + 12, 112
    nz = sorted(d["count"] for d in days if d["count"])
    q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)] if nz else [1, 1, 1]

    def level(c):
        return 0 if c == 0 else 1 if c <= q[0] else 2 if c <= q[1] else 3 if c <= q[2] else 4

    last_month = None
    for col in range(ncol):
        for row in range(7):
            k = col * 7 + row
            if k >= len(cells) or cells[k] is None:
                continue
            d = cells[k]
            x, y = gx + col * step, gy + row * step
            dt = date.fromisoformat(d["date"])
            if row == 0 or k == pad:
                if dt.month != last_month and dt.day <= 7 and col < ncol - 1:
                    o.append(text(x, gy - 10, dt.strftime("%b").lower(), 10, "f-dim"))
                last_month = dt.month if dt.day <= 7 else last_month
            o.append(f'<rect x="{x:.1f}" y="{y}" width="{sz}" height="{sz}" rx="2.5" class="f-h{level(d["count"])} pop" '
                     f'style="animation-delay:{col * 0.016 + row * 0.01:.2f}s"><title>{d["count"]} on {d["date"]}</title></rect>')
            if d is st["best"] and d["count"]:
                o.append(f'<rect x="{x - 2.5:.1f}" y="{y - 2.5}" width="{sz + 5}" height="{sz + 5}" rx="4" fill="none" '
                         f'class="s-amb pulse" stroke-width="1.5"/>')
    for row, lab in ((1, "mon"), (3, "wed"), (5, "fri")):
        o.append(text(gx - 8, gy + row * step + 9, lab, 9.5, "f-dim", "end"))
    ly = gy + 7 * step + 8
    lx = gx + gw - 5 * 14 - 30
    o.append(text(lx - 6, ly + 9, "less", 9.5, "f-dim", "end"))
    for i in range(5):
        o.append(f'<rect x="{lx + i * 14}" y="{ly}" width="11" height="11" rx="2.5" class="f-h{i}"/>')
    o.append(text(lx + 5 * 14 + 2, ly + 9, "more", 9.5, "f-dim"))
    best = st["best"]
    bdate = date.fromisoformat(best["date"]).strftime("%b %d").lower() if best["date"] else ""
    busiest = datetime.strptime(st["busiest"], "%Y-%m").strftime("%b '%y").lower() if st["busiest"] else ""
    tiles = [(st["total"], "contributions"), (st["active"], "active days"),
             (f'{st["longest"]}d', "longest streak"), (best["count"], f"best day · {bdate}"),
             (busiest, "busiest month")]
    n, ty = len(tiles), ly + 30
    tw_ = (W - 48 - (n - 1) * 14) / n
    for i, (v, lab) in enumerate(tiles):
        x = 24 + i * (tw_ + 14)
        o.append(f'<g class="rise" style="animation-delay:{0.6 + i * 0.1:.1f}s">'
                 f'<rect x="{x:.1f}" y="{ty}" width="{tw_:.1f}" height="58" rx="10" class="f-bg2 s-line"/>'
                 + text(x + tw_ / 2, ty + 29, esc(v), 22, "f-amb", "middle", True)
                 + text(x + tw_ / 2, ty + 48, esc(lab), 10.5, "f-dim", "middle") + "</g>")
    return "".join(o), ty + 58 + 24, ""


def log(p, g):
    entries = p["log"]
    rh, y0 = 34, 104
    H = y0 + (len(entries) - 1) * rh + 40
    o = [header(6, "git log --graph --oneline", "how I got here, newest first", "vio")]
    mx, sx = 48, 74
    ys = [y0 + i * rh for i in range(len(entries))]
    o.append(f'<path id="trunk" d="M{mx} {ys[-1]}V{ys[0]}" class="s-grn" stroke-width="3"/>')
    o.append(f'<circle r="3.5" class="f-amb"><animateMotion dur="7s" repeatCount="indefinite"><mpath href="#trunk"/></animateMotion></circle>')
    for i, (e, y) in enumerate(zip(entries, ys)):
        lane = e.get("lane", "main")
        c = LANE_COLOR.get(lane, "grn")
        cx = mx
        if lane != "main":
            cx = sx
            o.append(f'<path d="M{mx} {y + 22}C{mx} {y + 10} {sx} {y + 14} {sx} {y}C{sx} {y - 14} {mx} {y - 10} {mx} {y - 22}" '
                     f'fill="none" class="s-{c}" stroke-width="2.5"/>')
        h = hashlib.sha1(f'{e["date"]}{e["title"]}'.encode()).hexdigest()[:7]
        parts = ts(h, "f-dim") + " " + ts(e["date"], "f-amb")
        if i == 0:
            parts += " " + ts("(HEAD -> main)", "f-cyn", True)
        if lane != "main":
            parts += " " + ts(f"[{lane}]", f"f-{c}", True)
        parts += " " + ts(e["title"], "f-ink", True) + ts(f' — {e["detail"]}', "f-dim")
        head = ' class="f-amb s-amb"' if i == 0 else f' class="f-bg s-{c}"'
        o.append(f'<g class="slide" style="animation-delay:{0.1 + i * 0.07:.2f}s">'
                 f'<circle cx="{cx}" cy="{y}" r="5.5"{head} stroke-width="2.5"/>'
                 + text(104, y + 4.5, parts, 12.5, "f-ink", extra=' xml:space="preserve"') + "</g>")
        if i == 0:
            o.append(f'<circle cx="{cx}" cy="{y}" r="9" fill="none" class="s-amb pulse" stroke-width="1.5"/>')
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
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-in-out infinite}
@keyframes pulse{50%{transform:scale(1.35);opacity:.35}}
.flicker{animation:flicker 1.6s linear both}
@keyframes flicker{0%{opacity:0}8%{opacity:.9}11%{opacity:.15}17%{opacity:1}21%{opacity:.4}26%,100%{opacity:1}}
.flip{transform-box:fill-box;transform-origin:center;animation:flip 18s cubic-bezier(.2,.8,.3,1) infinite both}
@keyframes flip{0%{transform:scaleY(0);opacity:0}2.5%,97%{transform:scaleY(1);opacity:1}100%{transform:scaleY(0);opacity:0}}
.draw{stroke-dasharray:1;animation:draw 1.8s ease-out both}@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
.pop{animation:pop .5s ease-out both}@keyframes pop{from{opacity:0}}
.rise{animation:rise .6s ease-out both}@keyframes rise{from{opacity:0;transform:translateY(8px)}}
.slide{animation:slide .5s ease-out both}@keyframes slide{from{opacity:0;transform:translateX(-10px)}}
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
a{cursor:pointer}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

DEFS = """<defs>
<pattern id="ledgrid" width="3" height="3" patternUnits="userSpaceOnUse"><path d="M0 2.5H3M2.5 0V3" stroke="#07090f" stroke-width=".9" opacity=".5"/></pattern>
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
    parts = [hero(p, g), about(p, g, portrait), departures(p, g), flagship(p, g),
             network(p, g), ridership(p, g), log(p, g), footer(p, g)]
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
    projects = "; ".join(f'{r["name"]}: {r["tagline"]}' for r in project_rows(p, g))
    stack = "; ".join(f'{ln["name"]}: {", ".join(ln["stops"])}' for ln in p["network"])
    st = contrib_stats(g["days"])
    return (f'{p["name"]} ({p["handle"]}), {p["school"]}, focused on {" and ".join(p["focus"])}. '
            f'Projects: {projects}. Stack: {stack}. '
            f'{st["total"]} contributions in the last 12 months across {st["active"]} active days.')


def readme(p, g):
    rows = project_rows(p, g)
    lines = [
        "<!-- Generated by scripts/render.py from data/profile.json. Edit that file, not this one. -->",
        "",
        '<div align="center">',
        "",
        f'**{p["name"]}** · {p["school"]} · {" · ".join(p["focus"])}<br>',
        " · ".join(f'<a href="{l["url"]}">{l["label"]} {l["text"]}</a>' for l in p["links"]),
        "",
        "<picture>",
        '  <source media="(prefers-color-scheme: light)" srcset="assets/profile-light.svg">',
        f'  <img src="assets/profile-dark.svg" width="860" alt="{esc(alt_text(p, g))}">',
        "</picture>",
        "",
        "</div>",
        "",
        "<details>",
        "<summary>Text version</summary>",
        "",
        "### Projects",
        "",
        "| Project | What it is | Stack | Status |",
        "| --- | --- | --- | --- |",
    ]
    for r in rows:
        status = {"boarding": "active", "arrived": "shipped"}.get(r["status"], r["status"])
        lines.append(f'| [{r["name"]}]({r["url"]}) | {r["tagline"]} | {", ".join(r["stack"])} | {status} |')
    lines += ["", "### Stack", ""]
    lines += [f'- **{ln["name"]}:** {", ".join(ln["stops"])}' for ln in p["network"]]
    lines += ["", "</details>", ""]
    return "\n".join(lines)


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
