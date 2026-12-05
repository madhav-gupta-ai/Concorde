"""Story pictures, drawn here as SVG. Standard library only, nothing is downloaded or generated.

Thirteen stories are about a picture or a video. Each one gets a small illustration built from
shapes, gradients and SVG filters, so the site can show "the image the story is about".

    draw(title)   full SVG text for that story title, or None when the title has no scene

Pictures are 600 x 400. Same title, same bytes. Two finishes: "old" (washed out, slightly blurred,
colour cast: an old phone photo re-compressed many times) and "ai" (saturated, bloom, rim light).
Both end with film grain and a vignette. No text, no logos, no real flags.

    python backend/standin/pictures.py <folder>   writes 01.svg ... and an index.html contact sheet
"""
import html
import math
import random
import sys
import zlib
from pathlib import Path

W, H = 600, 400


# ---- small SVG helpers (written to keep the files short) --------------------------------------

def _f(v):
    if abs(v) >= 10:
        return str(round(v))
    s = f"{v:.1f}".replace("-0.", "-.")
    s = s[:-2] if s.endswith(".0") else s
    return {"-0": "0", "-": "0"}.get(s, s[1:] if s.startswith("0.") else s)


def _q(template, *values):
    return template.format(*map(_f, values))


def _o(v):
    return f' opacity="{_f(round(v, 1) or .1)}"'


def _poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{_f(x)},{_f(y)}" for x, y in pts)}" fill="{fill}"{extra}/>'


def _rect(x, y, w, h, fill, extra=""):
    return _q('<rect x="{}" y="{}" width="{}" height="{}"', x, y, w, h) + f' fill="{fill}"{extra}/>'


def _ell(x, y, rx, ry, fill, extra=""):
    return _q('<ellipse cx="{}" cy="{}" rx="{}" ry="{}"', x, y, rx, ry) + f' fill="{fill}"{extra}/>'


def _shape(d, fill, extra=""):
    return f'<path d="{d}" fill="{fill}"{extra}/>'


def _line(d, colour, width, extra=""):
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{_f(width)}"{extra}/>'


def _dots(pts, r, colour, extra=""):
    """Many round dots as one path (near-zero strokes with round caps)."""
    d = "".join(f"M{_f(x)} {_f(y)}h.01" for x, y in pts)
    return f'<path d="{d}" stroke="{colour}" stroke-width="{_f(2 * r)}" stroke-linecap="round"{extra}/>'


def _bars(items, width, colour, extra=""):
    """Many small upright rectangles (x, y, height) as one path: windows, posts, streaks."""
    d = "".join(f"M{_f(x)} {_f(y)}v{_f(h)}" for x, y, h in items if y < H and y + h > 0)
    return f'<path d="{d}" stroke="{colour}" stroke-width="{_f(width)}"{extra}/>'


def _hbars(items, thick, colour, extra=""):
    """The same lying down: (x, y, width)."""
    d = "".join(f"M{_f(x)} {_f(y)}h{_f(w)}" for x, y, w in items)
    return f'<path d="{d}" stroke="{colour}" stroke-width="{_f(thick)}"{extra}/>'


def _use(i, x, y, sx, sy=None, extra=""):
    scale = (f"{sx:.2f}" + ("" if sy is None else f" {sy:.2f}")).replace("0.", ".")
    return f'<use href="#{i}" transform="translate({_f(x)} {_f(y)})scale({scale})"{extra}/>'


def _puffs(rng, pts, cols, lo=.5, hi=.9):
    """Soft round blobs (x, y, r), one path per colour; meant to sit inside a warp filter."""
    pts = sorted(pts, key=lambda p: p[2])
    n = max(1, len(pts) // len(cols))
    out = []
    for i, col in enumerate(rng.sample(cols, len(cols))):
        part = pts[i * n:] if i == len(cols) - 1 else pts[i * n:(i + 1) * n]
        if part:
            out.append(_dots([(x, y) for x, y, _ in part], sum(r for _, _, r in part) / len(part), col, _o(rng.uniform(lo, hi))))
    return out


def _stops(stops):
    return "".join(f'<stop offset="{o}" stop-color="{c[0]}"' + (f' stop-opacity="{c[1]}"' if len(c) > 1 else "") + "/>"
                   for o, *c in stops)


def _lg(i, stops, box=None):
    """Top-to-bottom gradient; box=(y1, y2) pins it to picture coordinates instead of the shape."""
    pos = 'x2="0" y2="1"' if box is None else f'gradientUnits="userSpaceOnUse" x2="0" y1="{box[0]}" y2="{box[1]}"'
    return f'<linearGradient id="{i}" {pos}>{_stops(stops)}</linearGradient>'


def _rg(i, stops, cx=.5, cy=.5, r=.5):
    return f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}">{_stops(stops)}</radialGradient>'


def _blur(i, sd):
    return f'<filter id="{i}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{sd}"/></filter>'


def _noise(i, freq, seed, rgb, k, c, octaves=3, inside=False):
    """Noise in one colour ("r g b", 0..1), alpha = k * noise + c: clouds, water streaks, speckle.
    Put it on a rect; inside=True keeps it within the shape it is applied to."""
    r, g, b = rgb.split()
    return (f'<filter id="{i}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="{freq}" '
            f'numOctaves="{octaves}" seed="{seed}"/><feColorMatrix values="0 0 0 0 {r} 0 0 0 0 {g} 0 0 0 0 {b} 0 0 0 {k} {c}"/>'
            + ('<feComposite in2="SourceGraphic" operator="in"/>' if inside else "") + "</filter>")


def _warp(i, freq, scale, seed, blur=0):
    """Pushes pixels around with noise: ripples on a reflection, billowing smoke."""
    pre = f'<feGaussianBlur stdDeviation="{blur}" result="s"/>' if blur else ""
    return (f'<filter id="{i}" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">{pre}'
            f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="2" seed="{seed}" result="n"/>'
            f'<feDisplacementMap in="{"s" if blur else "SourceGraphic"}" in2="n" scale="{scale}" xChannelSelector="R" yChannelSelector="G"/></filter>')


def _finish(kind, rng, defs, body):
    """The grade over the whole picture, then film grain and a vignette."""
    region = 'filterUnits="userSpaceOnUse" x="-6" y="-6" width="612" height="412" color-interpolation-filters="sRGB"'
    if kind == "old":
        r, g, b = rng.choice([((".86", ".11"), (".84", ".10"), (".75", ".08")),     # warm cast
                              ((".80", ".09"), (".86", ".11"), (".77", ".08"))])    # green cast
        grade = (f'<filter id="fx" {region}><feGaussianBlur stdDeviation="{rng.choice([".7", ".8", ".9", "1"])}"/>'
                 '<feColorMatrix type="saturate" values=".55"/><feComponentTransfer>'
                 f'<feFuncR type="linear" slope="{r[0]}" intercept="{r[1]}"/><feFuncG type="linear" slope="{g[0]}" intercept="{g[1]}"/>'
                 f'<feFuncB type="linear" slope="{b[0]}" intercept="{b[1]}"/></feComponentTransfer></filter>')
        grain, vig = ".34", ".42"
    else:
        grade = (f'<filter id="fx" {region}><feGaussianBlur stdDeviation="9" result="b"/>'
                 '<feComposite in="SourceGraphic" in2="b" operator="arithmetic" k2=".92" k3=".28" k4="-.07"/>'
                 '<feColorMatrix type="saturate" values="1.4"/></filter>')
        grain, vig = ".2", ".55"
    tail = (f'<filter id="gn" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="{rng.randint(1, 999)}"/>'
            '<feColorMatrix values=".6 .6 .6 0 -.4 .6 .6 .6 0 -.4 .6 .6 .6 0 -.4 0 0 0 0 1"/></filter>'
            '<radialGradient id="vg" r=".75"><stop offset=".55" stop-opacity="0"/>'
            f'<stop offset="1" stop-opacity="{vig}"/></radialGradient>')
    return (f"<defs>{defs}{grade}{tail}</defs>\n<g filter=\"url(#fx)\">\n" + "\n".join(body) + "\n</g>\n"
            f'<rect width="600" height="400" filter="url(#gn)" opacity="{grain}" style="mix-blend-mode:overlay"/>\n'
            '<rect width="600" height="400" fill="url(#vg)"/>')


# ---- building blocks ------------------------------------------------------------------------

def _row(rng, x0, x1, base, hr, wr, cols, win, roof=None, pitch=17, floors=(3, 4), lit=None, lit_p=0.0, rim=None):
    """A row of houses seen front-on, standing on y=base. win=None draws only the lit windows."""
    walls, roofs, chimneys, dark, lits, tops = {}, "", [], [], [], ""
    x = x0
    while x < x1:
        w, h = rng.randint(*wr), rng.randint(*hr)
        top, col = base - h, rng.choice(cols)
        walls[col] = walls.get(col, "") + f"M{x} {top}h{w + 1}V{base}h{-w - 1}z"
        if roof:
            rh = rng.randint(9, 16)
            roofs += f"M{x - 1} {top}l5-{rh}h{w - 7}l5 {rh}z"
            chimneys.append((x + rng.randint(8, w - 12), top - rh - 6, 10))
        tops += f"M{x} {top}h{w}"
        nf, nc = rng.randint(*floors), max(2, round(w / pitch))
        fh = h / (nf + .25)
        for j in range(nf):
            for i in range(nc):
                (lits if rng.random() < lit_p else dark).append((x + (i + .5) * w / nc, top + (j + .3) * fh, fh * .55))
        x += w + rng.randint(0, 2)
    out = [_shape(d, col) for col, d in walls.items()]
    if roof:
        out.append(_shape(roofs, roof) + _bars(chimneys, 6, "#8b7f72"))
    if win:
        out.append(_bars(dark, pitch * .36, win))
    if lits:
        out.append(_bars(lits, pitch * .36, lit))
    if rim:
        out.append(_line(tops, rim, 1.5))
    return out


def _wall(rng, xs, vp, top, bot, cols, win, rows=4, roof=None, lit=None, lit_p=0.0, mirror=None):
    """One side of a street in one-point perspective. xs: building edges from the picture edge towards
    the vanishing point vp; top and bot: y of the roof line and of the ground line at xs[0].
    Returns (buildings, their reflection in standing water when mirror is a colour)."""
    vx, vy = vp
    walls, roofs, refl, lits, wins = {}, "", "", "", []
    for xa, xb in zip(xs, xs[1:]):
        k = rng.uniform(.75, 1.1)

        def y(x, f):
            return vy + (x - vx) / (xs[0] - vx) * ((top - vy) * k * (1 - f) + (bot - vy) * f)

        def quad(ya0, yb0, yb1, ya1):
            return _q("M{} {}L{} {}V{}L{} {}z", xa, ya0, xb, yb0, yb1, xa, ya1)

        col = rng.choice(cols)
        walls[col] = walls.get(col, "") + quad(y(xa, 0), y(xb, 0), y(xb, 1), y(xa, 1))
        if roof:
            roofs += quad(y(xa, -.08), y(xb, -.08), y(xb, 0), y(xa, 0))
        if mirror:
            refl += quad(y(xa, 1), y(xb, 1), 2 * y(xb, 1) - y(xb, 0), 2 * y(xa, 1) - y(xa, 0))
        nc = rng.randint(2, 3)
        bw, dark = abs(xb - xa) / nc * .42, []
        for i in range(nc):
            x = xa + (i + .5) * (xb - xa) / nc
            for j in range(rows):
                wy, wh = y(x, .1 + j * .86 / rows), (y(x, 1) - y(x, 0)) * .5 / rows
                if rng.random() < lit_p:
                    lits += _q("M{} {}h{}v{}h{}z", x - bw / 2, wy, bw, wh, -bw)
                else:
                    dark.append((x, wy, wh))
        wins.append(_bars(dark, bw, win))
    out = [_shape(d, col) for col, d in walls.items()] + ([_shape(roofs, roof)] if roof else []) + wins + ([_shape(lits, lit)] if lits else [])
    return out, (_shape(refl, mirror) if mirror else "")


# things drawn once and placed several times with <use>; shapes without a fill take the colour of the <use>
CAR = ('<g id="k"><ellipse rx="34" ry="4" fill="#000" opacity=".35"/><path d="M-28-8h9v9h-9zM19-8h9v9h-9z" fill="#15151a"/>'
       '<path d="M-23-20l6-18h34l6 18z"/><path d="M-19-22l4-13h30l4 13z" fill="#1d232a"/><rect x="-31" y="-23" width="62" height="18" rx="4"/>'
       '<path d="M-29-19h8v4h-8zM21-19h8v4h-8z" fill="#8c3a32"/></g>')
SUNK_CAR = ('<g id="fc"><path d="M-63 0q5-13 20-15l12-20q3-5 11-5h40q8 0 11 5l12 20q15 2 20 15z"/>'
            '<path d="M-36-16l9-16q2-3 6-3h37q4 0 6 3l9 16z" fill="#16222b"/></g>')
BOAT = ('<g id="s"><path d="M-30 0l4 7h49l7-7z"/><path d="M-10-4h24v4h-24z" fill="#e9e6dc"/>'
        '<path d="M0 0v-90M0-9h24" stroke="#30353a" stroke-width="1.6"/><path d="M0 9v44" stroke="#2c3438" stroke-width="1.3" opacity=".3"/></g>')


def _palm(rng):
    tx, d = rng.randint(-10, 10), ""
    for i in range(9):
        a = math.radians(-205 + i * 28 + rng.uniform(-8, 8))
        ln = rng.uniform(36, 50)
        d += _q("M{} -150Q{} {} {} {}", tx, tx + ln * .55 * math.cos(a), -162 + ln * .6 * math.sin(a), tx + ln * math.cos(a), -134 + ln * .55 * math.sin(a))
    return ('<g id="p" fill="none">' + f'<path d="M0 0Q7-75 {tx}-150" stroke="#5e4937" stroke-width="6"/>'
            f'<path d="{d}" stroke="#2c5a36" stroke-width="5.5" stroke-linecap="round"/></g>')


# ---- the thirteen scenes --------------------------------------------------------------------

def _flood_houses(rng):
    wl, sd = 236, rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#a9b2b6"), (1, "#dad7cb")]) + _lg("wa", [(0, "#9b8767"), (1, "#57462f")])
            + _warp("rp", ".006 .08", 10, sd) + _noise("wt", ".012 .2", sd, "1 .96 .86", 3.2, -1.7)
            + _noise("cl", ".006 .02", sd + 3, "1 1 1", 2.2, -1) + _blur("b", 3) + SUNK_CAR)
    b = [_rect(-10, -10, 620, wl + 10, "url(#sk)"), '<rect width="600" height="150" filter="url(#cl)" opacity=".5"/>',
         _rect(431, wl - 160, 15, 80, "#a3a6a2"), _poly([(429, wl - 160), (438.5, wl - 222), (448, wl - 160)], "#93979a")]
    b.append('<g id="h">')
    b += _row(rng, -14, 612, wl + 4, (120, 164), (58, 96), ["#d9cfb9", "#cfc4ac", "#e1d8c3", "#c7bca5", "#d4c6a9"],
              "#4d4b46", roof="#676b70", pitch=16)
    posts = [(x + rng.randint(-8, 8), wl - 62, 70) for x in (110, 300, 492)]
    b.append(_bars(posts, 2.6, "#2f302d") + _bars([(x, wl - 70, 9) for x, _, _ in posts], 8, "#3a3b37"))
    b.append("</g>")
    b.append(_rect(-10, wl - 3, 620, 6, "#3d3324", _o(.5)))
    b.append(_rect(-10, wl, 620, 180, "url(#wa)"))
    b.append(f'<use href="#h" transform="matrix(1 0 0 -.8 0 {_f(wl * 1.8)})" opacity=".42" filter="url(#rp)"/>')
    b.append(f'<rect y="{wl}" width="600" height="164" filter="url(#wt)" opacity=".55"/>')
    # a car up to its windows, and ripples
    b.append(_ell(352, 306, 62, 9, "#2a2218", _o(.5) + ' filter="url(#b)"'))
    b.append(_use("fc", 357, 304, .92, extra=' fill="#4a5560"') + _rect(296, 302, 118, 3, "#d8cdb5", _o(.5)))
    b.append(_hbars([(rng.randint(10, 520), rng.randint(wl + 30, 392), rng.randint(30, 90)) for _ in range(9)], 4, "#e6dcc4",
                    _o(.2) + ' stroke-linecap="round"'))
    return _finish("old", rng, defs, b)


def _broken_bridge(rng):
    wl, sd = 236, rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#1f2759"), (.5, "#a14f7c"), (.82, "#f58a56"), (1, "#ffd08a")])
            + _lg("wa", [(0, "#e88f64"), (.22, "#7d4f78"), (1, "#121a3a")])
            + _lg("st", [(0, "#b7a08f"), (1, "#463d4e")], (166, wl))
            + _rg("sun", [(0, "#fff6d8"), (.1, "#ffe9b0"), (.16, "#ffc46b", .7), (1, "#ff7a3d", 0)])
            + _warp("rp", ".006 .09", 10, sd) + _warp("pf", ".022", 30, sd + 1, 5)
            + _noise("wt", ".012 .22", sd, "1 .8 .62", 3, -1.6) + _noise("cl", ".005 .02", sd + 5, "1 .62 .55", 2.4, -1.1) + _blur("b", 5))
    b = [_rect(-10, -10, 620, wl + 10, "url(#sk)"), '<rect width="600" height="190" filter="url(#cl)" opacity=".6"/>',
         _ell(474, 128, 130, 130, "url(#sun)")]
    b += _row(rng, -10, 610, wl, (8, 30), (14, 30), ["#2b2850", "#34305c", "#3c3562"], None, pitch=8, floors=(1, 2), lit="#ffd58a", lit_p=.4)
    b.append(_poly([(118, wl - 28), (123, wl - 66), (128, wl - 28)], "#2b2850"))
    b.append(_rect(-10, wl, 620, 180, "url(#wa)"))
    b.append(_ell(474, wl + 70, 20, 84, "#ffd9a0", _o(.5) + ' filter="url(#b)"'))
    b.append('<g id="br">')
    b.append(_shape(f"M-90 {wl}V172H250V{wl}H228A45 45 0 0 0 138 {wl}H118A45 45 0 0 0 28 {wl}H8A45 45 0 0 0-82 {wl}Z"
                    f"M690 {wl}V172H350V{wl}H372A45 45 0 0 1 462 {wl}H482A45 45 0 0 1 572 {wl}H592A45 45 0 0 1 682 {wl}Z", "url(#st)"))
    b.append(_shape("M-10 164h258v8H-10zM352 164h258v8H352z", "#8d7d78"))
    b.append(_poly([(244, 166), (258, 170), (293, 231), (281, 241), (244, 190)], "#6d5f68"))
    b.append(_poly([(356, 166), (342, 170), (309, 229), (321, 241), (356, 190)], "#75666c"))
    b.append(_line("M-10 164H246l12 5M610 164H354l-12 5", "#ffc08a", 1.8))
    lamps = [20, 76, 132, 188, 412, 468, 524, 580]
    b.append(_bars([(x, 140, 24) for x in lamps], 1.6, "#2a2538"))
    b.append(_dots([(x, 139) for x in lamps], 7, "#ffd58a", _o(.3)) + _dots([(x, 139) for x in lamps], 2.4, "#fff3cf"))
    b.append("</g>")
    b.append(f'<use href="#br" transform="matrix(1 0 0 -.7 0 {_f(wl * 1.7)})" opacity=".4" filter="url(#rp)"/>')
    b.append(_line("M260 172l9-13M266 182l12-9M340 172l-8-14M335 183l-12-8", "#2a2230", 1.4))
    b.append(_dots([(rng.randint(264, 336), wl + rng.randint(-4, 8)) for _ in range(12)], 4.5, "#453c4c"))
    b.append(_ell(300, wl + 6, 62, 7, "#ffe9d2", _o(.5) + ' filter="url(#b)"'))
    b.append('<g filter="url(#pf)">')
    b += _puffs(rng, [(300 + i * 5 + rng.randint(-16, 16), 205 - i * 19, 20 + i * 5.5) for i in range(10)], ["#9a8d92", "#7b6f7a", "#b8aaa8", "#5f5566"], .5, .8)
    b += _puffs(rng, [(326 + i * 8, 190 - i * 22, 10 + i * 3) for i in range(7)], ["#ffb27a"], .3, .3)
    b.append("</g>")
    b.append(f'<rect y="{wl}" width="600" height="164" filter="url(#wt)" opacity=".5"/>')
    return _finish("ai", rng, defs, b)


def _crane(x, base, s):
    t = base - 92 * s
    d = (_q("M{} {}L{} {}M{} {}L{} {}", x - 16 * s, base, x - 9 * s, t, x + 16 * s, base, x + 9 * s, t)
         + _q("M{} {}h{}M{} {}h{}", x - 14 * s, base - 30 * s, 28 * s, x - 11 * s, base - 62 * s, 22 * s)
         + _q("M{} {}L{} {}L{} {}M{} {}L{} {}", x - 44 * s, t, x, t - 36 * s, x + 80 * s, t, x, t - 36 * s, x + 30 * s, t))
    return (_line(d, "#07080c", 2.6 * s) + _hbars([(x - 46 * s, t, 128 * s)], 6 * s, "#07080c")
            + _hbars([(x + 22 * s, t + 7 * s, 12 * s)], 9 * s, "#07080c"))


def _port_fireworks(rng):
    wl, sd, cx, cy = 264, rng.randint(1, 99), 300, 116
    defs = (_lg("sk", [(0, "#060912"), (.7, "#171a2a"), (1, "#4c3a39")]) + _lg("wa", [(0, "#3a2f33"), (1, "#070a12")])
            + _rg("gl", [(0, "#fff8e0"), (.1, "#ffdc93", .9), (.42, "#e8873a", .32), (1, "#e8873a", 0)])
            + _warp("rp", ".006 .1", 9, sd) + _noise("wt", ".012 .25", sd, "1 .82 .55", 3, -1.6) + _blur("b", 6))
    b = [_rect(-10, -10, 620, wl + 10, "url(#sk)"), _ell(cx, cy, 215, 200, "url(#gl)")]
    rays, tips = "", []
    for i in range(44):
        a = i * math.tau / 44 + rng.uniform(-.07, .07)
        ln, r0 = rng.uniform(58, 124), rng.uniform(5, 16)
        ex, ey = cx + ln * math.cos(a), cy + ln * math.sin(a) + (ln / 120) ** 2 * 20
        rays += _q("M{} {}Q{} {} {} {}", cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + ln * .6 * math.cos(a), cy + ln * .6 * math.sin(a), ex, ey)
        tips.append((ex, ey))
    b.append(_line(rays, "#ffe3a0", 1.7, ' stroke-linecap="round" stroke-dasharray="16 4 7 5"'))
    b.append(_dots(tips, 2.6, "#fff6dc") + _dots(tips[::2], 6, "#ffcf7a", _o(.35)))
    b.append(_dots([(cx + rng.gauss(0, 62), cy + rng.gauss(8, 58)) for _ in range(40)], 1.1, "#ffd993", _o(.8)))
    b.append(_ell(cx, cy, 15, 15, "#fffbe8", ' filter="url(#b)"'))
    b.append('<g id="q">')
    b.append(_rect(-10, wl - 9, 620, 10, "#0b0c11"))
    stacks = {}
    for x in range(8, 600, 29):
        for j in range(rng.randint(0, 4)):
            stacks.setdefault(rng.choice(["#2c2020", "#1b2831", "#2c2a1b", "#1f2c24"]), []).append((x + rng.randint(0, 2), wl - 19 - j * 10, 9.4))
    b += [_bars(items, 27, col) for col, items in stacks.items()]
    b.append(_poly([(350, wl - 9), (360, wl - 27), (402, wl - 27), (402, wl - 46), (424, wl - 46), (424, wl - 27), (530, wl - 27), (546, wl - 9)], "#0a0b10"))
    for x, s in ((92, 1.25), (222, .82), (462, 1.05), (560, .7)):
        b.append(_crane(x, wl - 9, s))
    lights = [(x + rng.randint(-6, 6), wl - 13 - rng.choice([0, 0, 30, 58])) for x in range(14, 600, 34)]
    b.append(_dots(lights, 5, "#ffb04a", _o(.3)) + _dots(lights, 1.7, "#ffd9a0"))
    b.append("</g>")
    b.append(_rect(-10, wl, 620, 180, "url(#wa)"))
    b.append(_ell(cx, wl + 62, 120, 70, "url(#gl)", _o(.7)))
    b.append(f'<use href="#q" transform="matrix(1 0 0 -.7 0 {_f(wl * 1.7)})" opacity=".6" filter="url(#rp)"/>')
    b.append(f'<rect y="{wl}" width="600" height="136" filter="url(#wt)" opacity=".5"/>')
    return _finish("old", rng, defs, b)


def _shark_street(rng):
    vp, sd = (300, 170), rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#122c44"), (.6, "#3f8196"), (1, "#ffd9a3")], (0, 180))
            + _lg("wa", [(0, "#8fbdb2"), (.2, "#35807f"), (1, "#0d313b")], (170, 400))
            + _lg("fn", [(0, "#3d4c58"), (1, "#0c151b")]) + _rg("gl", [(0, "#fff1cf", .95), (1, "#ffc98a", 0)])
            + _warp("rp", ".008 .07", 12, sd) + _noise("wt", ".01 .16", sd, ".85 1 .98", 3.2, -1.7)
            + _noise("cl", ".006 .02", sd + 2, ".05 .12 .2", 2.6, -1.1) + _blur("b", 4) + SUNK_CAR
            + '<g id="lp"><path d="M0 0v-92" stroke="#1c2630" stroke-width="3"/><circle cy="-94" r="10" fill="#ffd58a" opacity=".4"/>'
              '<circle cy="-94" r="3.6" fill="#fff4d6"/><path d="M0 6v60" stroke="#ffd58a" stroke-width="5" opacity=".3"/></g>')
    b = [_rect(-10, -10, 620, 190, "url(#sk)"), '<rect width="600" height="170" filter="url(#cl)" opacity=".7"/>',
         _ell(300, 166, 150, 110, "url(#gl)"), _rect(-10, 172, 620, 240, "url(#wa)"),
         _rect(262, 128, 34, 46, "#5d7f8c") + _rect(296, 140, 44, 34, "#6c8d97")]
    cols, wins = ["#6b7f8a", "#586a78", "#7d8c8f", "#4a5c6b"], "#1b2a36"
    left, lrefl = _wall(rng, [-10, 70, 134, 186, 228, 262], vp, -70, 330, cols, wins, lit="#ffd98f", lit_p=.22, mirror="#0c2832")
    right, rrefl = _wall(rng, [610, 530, 466, 414, 372, 338], vp, -70, 330, cols, wins, lit="#ffd98f", lit_p=.22, mirror="#0c2832")
    b.append(f'<g opacity=".45" filter="url(#rp)">{lrefl}{rrefl}</g>')
    b += left + right
    b.append(_ell(300, 214, 60, 26, "#ffe3b0", _o(.4) + ' filter="url(#b)"'))
    b += [_use("lp", x, y, s) for x, y, s in ((205, 222, .3), (395, 222, .3), (150, 250, .52), (450, 250, .52))]
    b.append(_use("fc", 84, 312, 1, extra=' fill="#35505c"') + _use("fc", 520, 308, .9, extra=' fill="#6a3f3a"'))
    b.append(_hbars([(22, 313, 124), (462, 309, 116)], 3, "#d6f2ee", _o(.5)))
    b.append('<rect y="176" width="600" height="224" filter="url(#wt)" opacity=".4"/>')
    # the shark: back just under the surface, dorsal fin, tail tip, wake
    b.append(_shape("M110 332Q300 300 520 326Q300 362 110 332Z", "#061a22", _o(.6) + ' filter="url(#b)"'))
    b.append(_shape("M196 327Q300 306 430 325Q300 336 196 327Z", "#1c2c36"))
    b.append(_shape("M478 324C488 308 500 294 520 280C512 298 512 312 522 324Z", "#1f2f3a"))
    b.append(_shape("M246 325C262 268 306 222 346 204C332 240 330 292 366 325Z", "url(#fn)"))
    b.append(_line("M246 325C262 268 306 222 346 204", "#dff7ff", 2, _o(.8) + ' stroke-linecap="round"'))
    b.append(_dots([(226 + i * 8 + rng.randint(-3, 3), 327 + rng.randint(-3, 4)) for i in range(22)], 3.2, "#f1fffb", _o(.8)))
    b.append(_line("M222 334q-40 4-70 14M214 346q-50 4-96 22M390 334q40 4 76 14M404 346q50 6 100 24M250 342q50 8 110 0", "#e8fffa", 2.6,
                   _o(.5) + ' stroke-linecap="round"'))
    return _finish("ai", rng, defs, b)


def _harbour_wave(rng):
    wl, sd = 262, rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#8a969f"), (1, "#d0d3ce")]) + _lg("wa", [(0, "#5f7578"), (1, "#394b50")])
            + _lg("wv", [(0, "#c2d2ce"), (.22, "#7b999a"), (1, "#2c464e")])
            + _warp("pf", ".03", 18, sd, 3) + _noise("wt", ".012 .2", sd, ".92 .97 .95", 3.2, -1.7)
            + _noise("cl", ".006 .02", sd + 3, ".35 .4 .44", 2.4, -1.1) + BOAT)
    b = [_rect(-10, -10, 620, wl + 10, "url(#sk)"), '<rect width="600" height="200" filter="url(#cl)" opacity=".6"/>',
         _poly([(-10, 168), (40, 132), (96, 112), (128, 104), (150, 108), (200, 140), (250, 172), (250, 216), (-10, 216)], "#8d9692"),
         _shape("M124 86h12v12h12v10h-36v-10h12z", "#a2a8a2")]
    b += _row(rng, -10, 250, 216, (30, 54), (24, 40), ["#d9caa9", "#cdbb98", "#e2d6bb", "#c6ae8a"], "#6b6257", roof="#a8735a", pitch=12, floors=(2, 3))
    b.append(_rect(-10, 214, 620, 50, "#8f8b80"))
    # the wave
    b.append(_shape("M92 264C186 258 228 204 232 124C234 86 212 70 186 80C214 48 262 38 300 46C400 28 520 18 620 22V264Z", "url(#wv)"))
    streaks = ""
    for i in range(11):
        x0 = 150 + i * 44
        streaks += _q("M{} 262Q{} {} {} {}", x0, x0 + 62 + rng.randint(-8, 8), 150 + rng.randint(-12, 12), 252 + i * 36, 60 - i * 2.4 + rng.randint(-5, 5))
    b.append(_line(streaks, "#e6f0ee", 2.2, _o(.26)))
    b.append('<g filter="url(#pf)">')
    crest = [(186 + t * 52, 80 - t * 26, rng.uniform(7, 13)) for t in (0, .35, .7, 1)] + \
            [(238 + i * 20 + rng.randint(-5, 5), 48 - i * 1.4 + rng.randint(-5, 5), rng.uniform(8, 17)) for i in range(20)]
    b += _puffs(rng, crest, ["#fbfdfb", "#eef4f1", "#dfe8e5"], .8, 1)
    b += _puffs(rng, [(x, 258 + rng.randint(-4, 5), rng.uniform(7, 13)) for x in range(96, 610, 22)], ["#f4f8f5", "#e2eae7"], .6, .9)
    b.append("</g>")
    b.append(_dots([(rng.uniform(120, 420), rng.uniform(18, 150)) for _ in range(44)], 1.3, "#f8fbf9", _o(.8)))
    b.append(_bars([(196 + rng.uniform(-14, 30), 84 + rng.uniform(0, 26), rng.uniform(8, 26)) for _ in range(14)], 2, "#f1f6f3", _o(.6)))
    b.append(_rect(-10, wl, 620, 150, "url(#wa)"))
    # moored sailboats, back row then front row
    for back in (1, 0):
        for i in range(8):
            s = rng.uniform(.6, .72) if back else rng.uniform(.9, 1.1)
            b.append(_use("s", (10 if back else 34) + i * 80 + rng.randint(-14, 14), (290 if back else 328) + rng.randint(-3, 3), s, s * rng.uniform(.8, 1.2),
                          f' fill="{rng.choice(["#ecebe4", "#dcdad0", "#f4f2ea", "#3b4a5c", "#c9c6ba"])}"'))
    b.append(f'<rect y="{wl}" width="600" height="100" filter="url(#wt)" opacity=".5"/>')
    b.append(_rect(-10, 356, 620, 54, "#b5ad9d") + _rect(-10, 356, 620, 5, "#8a8375"))
    b.append(_bars([(x, 344, 15) for x in (76, 236, 396, 546)], 12, "#3d3d3b") + _bars([(x, 342, 5) for x in (76, 236, 396, 546)], 18, "#3d3d3b"))
    return _finish("old", rng, defs, b)


def _jellyfish(rng):
    sd = rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#2a66d0"), (.6, "#8cc4ee"), (1, "#ffd8ae")], (0, 192))
            + _lg("se", [(0, "#58c4d2"), (1, "#16699b")], (190, 400))
            + _rg("jb", [(0, "#fff0fd", .9), (.55, "#de93f2", .62), (1, "#6f7dff", .6)], .42, .3, .78)
            + _rg("gl", [(0, "#d7b0ff", .75), (1, "#b9a0ff", 0)])
            + _noise("wt", ".012 .18", sd, "1 1 1", 3.2, -1.75) + _noise("pb", ".5", sd, ".45 .4 .34", 3, -1.6, 2, True) + _blur("b", 6) + _palm(rng))
    b = [_rect(-10, -10, 620, 204, "url(#sk)"),
         _poly([(210, 191), (270, 178), (336, 162), (400, 152), (470, 138), (540, 118), (620, 100), (620, 192)], "#7d8fc6"),
         _poly([(330, 191), (400, 172), (470, 162), (560, 150), (620, 146), (620, 192)], "#5f8a78"),
         _rect(-10, 190, 620, 220, "url(#se)"), '<rect y="190" width="600" height="210" filter="url(#wt)" opacity=".5"/>',
         _shape("M-30 410Q250 250 440 195L470 190H620V410Z", "#dccfb6", ' id="sa"'),
         '<use href="#sa" filter="url(#pb)" opacity=".5"/>',
         _line("M-30 410Q250 250 440 195", "#fff", 7, _o(.7)), _line("M-58 410Q236 246 436 194", "#fff", 3, _o(.4)),
         _shape("M250 410Q370 260 455 193L470 190H620V410Z", "#ecdcc6"),
         _line("M250 410Q370 260 455 193", "#fffaf0", 2.5),
         _shape("M430 410Q450 270 466 192L470 190H620V410Z", "#6c7280"),
         _line("M500 410Q480 280 469 192", "#f3efe6", 2, ' stroke-dasharray="14 12"' + _o(.7))]
    wall, _ = _wall(rng, [612, 568, 534, 510, 494, 483], (470, 190), 30, 372, ["#f4eadb", "#f1d9b6", "#e9c8a0", "#f7f0e8", "#f0c9b0"], "#56677a", rows=5,
                    roof="#b8664a")
    b += wall
    for t in (.9, .82, .7, .55, .35, .1):
        x = 430 * (1 - t) ** 2 + 2 * 450 * t * (1 - t) + 466 * t * t
        y = 410 * (1 - t) ** 2 + 2 * 270 * t * (1 - t) + 192 * t * t
        s = (y - 188) / 220
        b.append(_use("p", x, y, s * rng.choice([-1, 1]), s * rng.uniform(.85, 1.1)))
    walkers = [(x, y, (y - 188) / 220 * 46) for x, y in ((432, 222), (441, 232), (420, 246), (404, 262), (428, 272))]
    b.append(_bars([(x, y - h * .8, h * .8) for x, y, h in walkers], 2.4, "#2a2a35") + _dots([(x, y - h * .9) for x, y, h in walkers], 1.6, "#2a2a35"))
    # the jellyfish
    b.append(_ell(215, 372, 118, 15, "#3b2f4a", _o(.4) + ' filter="url(#b)"'))
    b.append(_ell(215, 245, 165, 130, "url(#gl)"))
    arms = ""
    for i in range(13):
        w = rng.uniform(5, 11)
        arms += _q("M{} 292q{} 14 0 28t0 26", 122 + i * 15.5 + rng.uniform(-4, 4), w) + (_q("q{} 8 0 16", -w) if i % 2 else "")
    b.append(_line(arms, "#f0c4ff", 2.6, _o(.75) + ' stroke-linecap="round"'))
    b.append(_line("M180 290q-14 22 2 42t-2 34M215 290q12 26-2 44t4 34M250 290q14 20-2 40t2 30", "#ff9fe0", 9, _o(.6) + ' stroke-linecap="round"'))
    bell = ("M108 290C102 214 150 168 215 168C280 168 328 214 322 290Q304 306 286 292Q268 306 250 292Q233 306 215 292"
            "Q197 306 180 292Q162 306 144 292Q126 306 108 290Z")
    b.append(_shape(bell, "url(#jb)", ' stroke="#c8f6ff" stroke-width="2.6"'))
    b.append(_line("".join(_q("M215 172Q{} 230 {} 290", 215 + k * 13, 215 + k * 25) for k in range(-4, 5)), "#fff", 1.4, _o(.3)))
    b.append(_shape("M170 226a20 13 0 1 0 40 0a20 13 0 1 0-40 0M220 226a20 13 0 1 0 40 0a20 13 0 1 0-40 0", "none", ' stroke="#ff8fd8" stroke-width="5"' + _o(.6)))
    b.append(_ell(172, 205, 34, 13, "#fff", _o(.5) + ' transform="rotate(-38 172 205)" filter="url(#b)"'))
    return _finish("ai", rng, defs, b)


def _hail_street(rng):
    vp, sd = (300, 168), rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#2b2f35"), (1, "#7b8082")], (0, 175)) + _lg("rd", [(0, "#6f7172"), (1, "#3f4143")], (168, 400))
            + _noise("cl", ".005 .014", sd, ".1 .11 .13", 2.6, -1.1) + _blur("b", 2) + CAR)
    b = [_rect(-10, -10, 620, 190, "url(#sk)"), '<rect width="600" height="175" filter="url(#cl)" opacity=".8"/>',
         _rect(-10, 166, 620, 250, "url(#rd)"), _rect(268, 138, 30, 32, "#6a6c6b") + _rect(298, 146, 36, 24, "#757672"),
         _shape("M-10 350L300 168L64 410H-10zM610 350L300 168L536 410H610z", "#8a8880")]
    cols = ["#8d877a", "#7d7a72", "#9a9483", "#6f6c66", "#a39a86"]
    left, _ = _wall(rng, [-10, 74, 138, 190, 230, 262], vp, -30, 350, cols, "#2b2c2e", rows=3, roof="#4a4d52")
    right, _ = _wall(rng, [610, 526, 462, 410, 370, 338], vp, -30, 350, cols, "#2b2c2e", rows=3, roof="#4a4d52")
    b += left + right
    for t in (.14, .24, .38, .6, .95):
        for edge in (112, 488):
            b.append(_use("k", 300 + (edge - 300) * t + rng.uniform(-3, 3) * t, 168 + 232 * t, t * 1.25,
                          extra=f' fill="{rng.choice(["#566270", "#7a3a36", "#c4c4bf", "#2f3944", "#868a85", "#4d5a4c"])}"'))
    # hail: lying on the ground (rows of dots, far to near), piled at the kerbs, falling
    for lo, hi, r, n in ((180, 230, 1, 36), (230, 300, 1.8, 40), (300, 400, 2.8, 40)):
        ys = [rng.uniform(lo, hi) for _ in range(n)]
        b.append(_dots([(300 + rng.uniform(-1, 1) * (20 + (y - 168) * 1.25), y) for y in ys], r, "#f1f3f2", _o(.9)))
    b.append(_line("M300 170L64 410M300 170L536 410", "#e9ecea", 5, _o(.5) + ' stroke-dasharray="3 5 9 4" filter="url(#b)"'))
    b.append(_rect(-10, -10, 620, 420, "#c9cfd2", _o(.1)))
    streaks = "".join(_q("M{} {}l-120 510", x + rng.randint(-12, 12), -rng.randint(20, 110)) for x in range(20, 730, 24))
    b.append(_line(streaks, "#f4f6f5", 1.6, _o(.55) + ' stroke-linecap="round" stroke-dasharray="14 83 9 131 19 57 11 167"'))
    b.append(_dots([(rng.uniform(0, 600), rng.uniform(0, 400)) for _ in range(42)], 1.9, "#fafbfa", _o(.9)))
    b.append(_dots([(rng.uniform(0, 600), rng.uniform(0, 400)) for _ in range(14)], 3.6, "#fff", _o(.75) + ' filter="url(#b)"'))
    return _finish("old", rng, defs, b)


def _inside(poly, x, y):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def _dam(rng):
    sd = rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#98a2a6"), (1, "#d0d2ca")]) + _lg("cn", [(0, "#c2bfb4"), (1, "#7f7d75")])
            + _lg("rv", [(0, "#a8977a"), (1, "#66553f")], (262, 400)) + _lg("sl", [(0, "#506b4c"), (1, "#2b402e")], (30, 400))
            + _lg("fa", [(0, "#f6f8f4", .95), (1, "#e3e9e4", .85)])
            + _warp("pf", ".03", 18, sd, 4) + _noise("wt", ".05 .012", sd, ".97 .96 .9", 3.4, -1.75)
            + _noise("tr", ".085", sd, ".08 .15 .1", 5, -2.3, 2, True) + _noise("cl", ".006 .02", sd + 3, "1 1 1", 2.2, -1))
    b = [_rect(-10, -10, 620, 300, "url(#sk)"), '<rect width="600" height="150" filter="url(#cl)" opacity=".5"/>',
         _poly([(-10, 120), (90, 96), (190, 110), (300, 92), (410, 108), (520, 90), (610, 112), (610, 200), (-10, 200)], "#8b9a90"),
         _rect(-10, 262, 620, 150, "url(#rv)"), '<rect y="262" width="600" height="138" filter="url(#wt)" opacity=".6"/>',
         _poly([(120, 150), (480, 150), (400, 264), (200, 264)], "url(#cn)"),
         _bars([(rng.uniform(150, 450), 152, rng.uniform(30, 100)) for _ in range(22)], 3, "#5d5b55", _o(.2)),
         _rect(110, 141, 380, 10, "#cfccc0") + _rect(110, 150, 380, 3, "#6d6b64"),
         _line("M110 134h380", "#55554f", 1.2) + _line("M114 138h372", "#55554f", 8, ' stroke-dasharray="1 8"'),
         _shape("M160 118h30v24h-30z", "#b9b5a8") + _shape("M157 114h36v5h-36zM166 124h4v8h-4zM179 124h4v8h-4z", "#55544f")]
    gates = [236, 268, 300, 332, 364]
    b.append(_bars([(x, 157, 14) for x in gates], 22, "#2f302e"))
    b.append(_shape("".join(f"M{x - 11} 164h22l4 100h-30z" for x in gates), "url(#fa)"))
    b.append(_bars([(x + rng.uniform(-9, 9), 168 + rng.uniform(0, 40), rng.uniform(20, 55)) for x in gates for _ in range(5)], 1.6, "#b9c6c2", _o(.6)))
    b.append(_bars([(x, 153, 111) for x in (220, 252, 284, 316, 348, 380)], 7, "#8f8d84"))
    b.append('<g filter="url(#pf)">')
    b += _puffs(rng, [(x + rng.randint(-6, 6), 262 + rng.randint(-10, 6), rng.uniform(12, 22)) for x in range(214, 392, 14)], ["#fbfcfa", "#e9eeea"], .6, .9)
    b += _puffs(rng, [(300 + rng.gauss(0, 60), 300 + rng.uniform(-14, 60), rng.uniform(8, 18)) for _ in range(12)], ["#f1efe4", "#e0dccb"], .4, .6)
    b.append("</g>")
    slopes = ([(-10, 34), (70, 66), (140, 124), (190, 176), (226, 264), (196, 330), (150, 410), (-10, 410)],
              [(610, 26), (524, 62), (456, 120), (410, 172), (376, 264), (404, 330), (452, 410), (610, 410)])
    d = "".join("M" + "L".join(_q("{} {}", x, y) for x, y in poly) + "z" for poly in slopes)
    b.append(_shape(d, "url(#sl)", ' id="w"') + '<use href="#w" filter="url(#tr)"/>')
    for col, r in (("#6f8a62", 4.5), ("#587552", 6.5)):
        pts = []
        while len(pts) < 46:
            x, y = rng.uniform(-10, 610), rng.uniform(40, 400)
            if _inside(slopes[0], x, y) or _inside(slopes[1], x, y):
                pts.append((x, y))
        b.append(_dots(pts, r, col, _o(.6)))
    return _finish("old", rng, defs, b)


BEAR = ("M8 64C6 56 14 48 26 44C28 36 34 29 43 33C54 24 70 14 88 16C110 11 140 15 160 24C182 32 195 52 192 76L190 108"
        "C190 117 172 118 168 112L166 90C150 97 132 97 118 93L112 112C110 120 90 120 90 112L88 91C80 93 74 92 68 88"
        "L62 110C60 119 42 119 42 110L46 82C40 81 34 79 30 76C22 78 12 74 8 64Z")


def _bear_village(rng):
    vp, sd = (300, 180), rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#3a74c8"), (.62, "#f5b47a"), (1, "#ffe3ab")], (0, 190)) + _lg("mt", [(0, "#6577b4"), (1, "#c09ba6")], (50, 190))
            + _lg("rd", [(0, "#d0b08e"), (1, "#66595a")], (178, 400)) + _lg("br", [(0, "#8f5a2c"), (1, "#3a2010")])
            + _rg("gl", [(0, "#fff4d0", .95), (.3, "#ffc77a", .6), (1, "#ff9a4a", 0)])
            + _noise("cl", ".006 .02", sd, "1 .82 .7", 2.4, -1.15) + _blur("b", 5))
    b = [_rect(-10, -10, 620, 200, "url(#sk)"), '<rect width="600" height="150" filter="url(#cl)" opacity=".6"/>',
         _ell(372, 128, 150, 120, "url(#gl)")]
    peaks = [(120, 190), (160, 128), (196, 96), (222, 118), (252, 70), (284, 104), (312, 84), (350, 58), (384, 102), (416, 88), (450, 132), (490, 190)]
    b.append(_poly(peaks, "url(#mt)"))
    b.append(_shape("".join(f"M{x} {y}l-12 20l8-5l6 8l6-9l6 7z" for x, y in ((196, 96), (252, 70), (312, 84), (350, 58), (416, 88))), "#fdf6ee"))
    b.append(_line("M252 70L284 104L312 84L350 58L384 102", "#ffd7a0", 1.6, _o(.8)))
    b.append(_poly([(150, 190), (210, 160), (270, 150), (330, 156), (400, 146), (470, 190)], "#587552"))
    b.append(_rect(-10, 178, 620, 240, "url(#rd)"))
    b.append(_shape("M-10 362L300 180L70 410H-10zM610 362L300 180L530 410H610z", "#dccaab"))
    b.append(_rect(291, 150, 16, 32, "#e6d3b0") + _poly([(289, 150), (299, 122), (309, 150)], "#8e4a36"))
    cols = ["#f1e3c6", "#e9d2a8", "#f6ecd6", "#e3c79b", "#eedcc0"]
    left, _ = _wall(rng, [-10, 72, 132, 182, 222, 252, 274], vp, 16, 362, cols, "#6b4636", rows=3, roof="#b5523a")
    right, _ = _wall(rng, [610, 528, 468, 418, 378, 348, 326], vp, 16, 362, cols, "#3f5f6b", rows=3, roof="#b5523a")
    b += left + right
    b.append(_poly([(300, 182), (380, 410), (610, 410), (610, 330)], "#ffd9a0", _o(.2)))
    # the bear, walking down the middle of the road
    b.append(_ell(300, 352, 112, 12, "#2a1a14", _o(.5) + ' filter="url(#b)"'))
    b.append('<g transform="translate(192 222)scale(1.12)">')
    b.append(_shape("M150 84L156 113C156 120 174 120 176 112L180 70ZM78 84L76 111C76 119 58 119 58 111L60 80Z", "#2c180c"))
    b.append(_shape(BEAR, "url(#br)") + _ell(41, 33, 7, 7, "#6d4320"))
    b.append(_line("M43 33C54 24 70 14 88 16C110 11 140 15 160 24C182 32 195 52 192 76", "#ffd49a", 2.6, _o(.9) + ' stroke-linecap="round"'))
    b.append(_ell(11, 62, 4, 3, "#1a0e08") + _ell(126, 52, 52, 26, "#b0743a", _o(.3) + ' filter="url(#b)"'))
    b.append("</g>")
    return _finish("ai", rng, defs, b)


def _subway(rng):
    sd, vx, vy = rng.randint(1, 99), 300, 186
    defs = (_lg("fl", [(0, "#63736a"), (1, "#27302b")], (240, 400)) + _lg("dl", [(0, "#f6f9ee"), (1, "#b9c6b4")])
            + _noise("wt", ".012 .18", sd, ".88 .96 .9", 3.2, -1.7) + _blur("b", 5) + _blur("c", 12))
    b = [_rect(-10, -10, 620, 420, "#343c37"),
         _shape("M-10-10L140 120V240L-10 410z", "#93a195") + _shape("M610-10L460 120V240L610 410z", "#7f8d83"),
         _shape("M-10 150L140 176V188L-10 178zM610 150L460 176V188L610 178z", "#946a49"),
         _line("M-10 60L140 152M-10 262L140 212M-10 330L140 226M610 60L460 152M610 262L460 212M610 330L460 226"
               "M30 25V365M76 65V312M110 94V274M570 25V365M524 65V312M490 94V274", "#1d2420", 1.2, _o(.3)),
         _rect(140, 120, 320, 120, "#6c786f"), _poly([(-10, 410), (140, 240), (460, 240), (610, 410)], "url(#fl)")]
    # tunnel mouth and track pit on the right
    b.append(_shape("M336 240V176A50 50 0 0 1 436 176V240Z", "#0b0e0d") + _dots([(424, 196)], 2.2, "#e0a04a")
             + _line("M362 240L374 196M408 240L398 196", "#3b4640", 1.5))
    b.append(_poly([(326, 240), (452, 240), (640, 410), (474, 410)], "#18201d"))
    b.append(_poly([(320, 240), (327, 240), (480, 410), (452, 410)], "#cfc78e", _o(.7)))
    # stairs with daylight above and water running down
    b.append(_rect(168, 96, 94, 60, "url(#dl)") + _ell(215, 126, 80, 60, "#f2f8e6", _o(.4) + ' filter="url(#c)"'))
    b.append(_shape("M168 96V156L134 264V150zM262 96V156L296 264V150z", "#525d55"))
    steps = [(134 + i * 3.5, 264 - i * 11.5, 162 - i * 7) for i in range(10)]
    b.append(_hbars([(x, y - 8.2, w) for x, y, w in steps], 6.6, "#b3b8ab") + _hbars([(x, y - 2.5, w) for x, y, w in steps], 5, "#4e5650"))
    b.append(_poly([(180, 150), (250, 150), (272, 266), (158, 266)], "#eef4ec", _o(.3)))
    b.append(_bars([(215 + rng.uniform(-46, 46), 150 + rng.uniform(0, 30), rng.uniform(56, 88)) for _ in range(20)], 3.4, "#f2f7f0", _o(.5)))
    b.append(_dots([(215 + rng.uniform(-70, 70), 264 - rng.randint(0, 8) * 11.5 + rng.uniform(-2, 2)) for _ in range(40)], 2.4, "#f6faf4", _o(.8)))
    b.append(_line("M150 150L128 262M280 150L302 262", "#252b28", 2.6))
    b.append(_ell(215, 274, 126, 17, "#eef4ec", _o(.6) + ' filter="url(#b)"') + _ell(215, 316, 62, 50, "#dfe8d8", _o(.3) + ' filter="url(#c)"'))
    # strip lights, their glow, and their soft reflection in the water on the platform
    lights = ""
    for x0 in (96, 504):
        for t in (.02, .3, .5, .64, .74):
            u = t + .17 * (1 - t)
            lights += _line(_q("M{} {}L{} {}", x0 + (vx - x0) * t, -14 + (vy + 14) * t * .78, x0 + (vx - x0) * u, -14 + (vy + 14) * u * .78),
                            "#f4fbe9", 11 * (1 - t) + 1.5)
    b.append(f'<g id="L">{lights}</g><use href="#L" filter="url(#b)" opacity=".8"/>')
    b.append('<use href="#L" transform="matrix(1 0 0 -1 0 386)" opacity=".4" filter="url(#b)"/>')
    b.append('<rect y="240" width="600" height="160" filter="url(#wt)" opacity=".45"/>')
    b.append(_hbars([(rng.randint(0, 420), rng.randint(290, 396), rng.randint(40, 120)) for _ in range(8)], 2.4, "#e4efe2", _o(.3) + ' stroke-linecap="round"'))
    b.append(_rect(-10, -10, 620, 420, "#9fb08f", _o(.1)))
    return _finish("old", rng, defs, b)


def _volcano(rng):
    wl, sd = 318, rng.randint(1, 99)
    defs = (_lg("sk", [(0, "#07050f"), (.6, "#3b0f1e"), (1, "#b23a1c")], (0, wl)) + _lg("vo", [(0, "#4a1d1d"), (1, "#110a12")])
            + _lg("wa", [(0, "#6a2216"), (1, "#080510")]) + _rg("gl", [(0, "#fff3b0"), (.22, "#ffb02e", .9), (1, "#ff4a12", 0)])
            + _warp("pf", ".02", 30, sd, 5) + _warp("rp", ".006 .1", 9, sd + 1)
            + _noise("wt", ".012 .22", sd, "1 .6 .3", 3, -1.6) + _blur("b", 4))
    b = [_rect(-10, -10, 620, wl + 10, "url(#sk)")]
    b.append('<g filter="url(#pf)">')
    b += _puffs(rng, [(304 + i * 3 + rng.randint(-10, 10), 76 - i * 13, 22 + i * 6) for i in range(8)], ["#2a2028", "#3a2a2e"], .8, 1)
    b += _puffs(rng, [(340 + i * 34 + rng.randint(-8, 8), -10 + rng.randint(-8, 26), rng.uniform(46, 70)) for i in range(9)], ["#1f1820", "#46302e", "#2a2028"], .8, 1)
    b += _puffs(rng, [(300 + rng.randint(-14, 14), 70 - i * 14, 14 + i * 3) for i in range(5)], ["#c2481e"], .5, .6)
    b.append("</g>")
    b.append(_poly([(20, wl), (176, 176), (262, 98), (284, 92), (300, 97), (320, 92), (342, 99), (432, 182), (584, wl)], "url(#vo)"))
    b.append(_line("M176 176L262 98L284 92M320 92L342 99L432 182", "#ff8a3d", 1.8, _o(.7)))
    b.append(_ell(302, 92, 130, 110, "url(#gl)"))
    lava = "M296 96q-10 34-34 62t-30 76M306 96q4 40 26 70t14 78M312 95q30 28 62 50"
    b.append(_line(lava, "#ff5a14", 9, _o(.8) + ' filter="url(#b)" stroke-linecap="round"') + _line(lava, "#ffd36a", 3, ' stroke-linecap="round"'))
    rays, bombs = "", []
    for _ in range(24):
        a, ln = math.radians(rng.uniform(-125, -55)), rng.uniform(30, 96)
        ex, ey = 302 + ln * math.cos(a), 92 + ln * math.sin(a) + ln * .2
        rays += _q("M302 92Q{} {} {} {}", 302 + ln * .5 * math.cos(a), 92 + ln * .7 * math.sin(a), ex, ey)
        bombs.append((ex, ey))
    b.append(_line(rays, "#ffc955", 1.8, _o(.85) + ' stroke-linecap="round"') + _dots(bombs, 2.4, "#fff0b8"))
    b.append('<g id="c">')
    b += _row(rng, -10, 610, wl, (44, 122), (28, 52), ["#1d1622", "#241b27", "#191320"], None, pitch=11, floors=(4, 7), lit="#ffc56e", lit_p=.3, rim="#ff8a3d")
    b += _row(rng, -10, 610, wl, (22, 70), (30, 60), ["#0b0911", "#0f0c15"], None, pitch=12, floors=(2, 4), lit="#ffe2a0", lit_p=.3)
    b.append(_shape(f"M196 {wl - 122}l4-46l4 46zM436 {wl - 100}l4-50l4 50z", "#191320"))
    b.append("</g>")
    b.append(_rect(-10, wl, 620, 100, "url(#wa)"))
    b.append(_ell(302, wl + 34, 150, 48, "url(#gl)", _o(.6)))
    b.append(f'<use href="#c" transform="matrix(1 0 0 -.6 0 {_f(wl * 1.6)})" opacity=".55" filter="url(#rp)"/>')
    b.append(f'<rect y="{wl}" width="600" height="82" filter="url(#wt)" opacity=".5"/>')
    return _finish("ai", rng, defs, b)


def _crowd(rng):
    vp = (300, 92)
    # three kinds of row of heads, drawn once at full size: dotted lines, dark hair plus one lighter colour
    kinds = ""
    for i, col in enumerate(["#6e675e", "#5a4a3c", "#84714f"]):
        dark, light = (" ".join(f"0 {rng.randint(lo, hi)}" for _ in range(n)) for lo, hi, n in ((25, 50, 4), (50, 100, 3)))
        kinds += (f'<g id="r{i}" fill="none" stroke-linecap="round" stroke-width="22"><path d="M-{436 + rng.randint(0, 24)} {rng.randint(-4, 4)}l900 {rng.randint(-6, 6)}" stroke-dasharray="{dark}"/>'
                  f'<path d="M-{436 + rng.randint(0, 40)} {rng.randint(-5, 5)}l900 {rng.randint(-7, 7)}" stroke="{col}" stroke-dasharray="{light}"/></g>')
    defs = (_lg("sk", [(0, "#b4babb"), (1, "#dcdad1")], (0, 100)) + kinds
            + '<g id="t"><path d="M0 0v-46" stroke="#3f372f" stroke-width="5"/><ellipse cy="-74" rx="44" ry="40" fill="#59634f"/>'
              '<ellipse cx="-10" cy="-84" rx="26" ry="22" fill="#6d775f"/></g>'
              '<g id="pl"><path d="M0 0v-44" stroke="#5a4a3a" stroke-width="3"/><path d="M-23-78h46v36h-46z"/></g>'
              '<g id="fg"><path d="M0 0L6-96" stroke="#4a4038" stroke-width="3"/><path d="M6-96q13-8 27 0t27 0v30q-13 8-27 0t-27 0z"/></g>')
    b = [_rect(-10, -10, 620, 130, "url(#sk)")]
    b += _row(rng, 236, 370, 98, (14, 34), (16, 30), ["#a9aba5", "#b3b3ab", "#9ea19c"], None)
    b.append(_poly([(290, 96), (310, 96), (740, 410), (-140, 410)], "#37342f"))
    rows, y = [], 103
    while y < 418:
        s = (y - vp[1]) / 308
        rows.append((y, s))
        b.append(_use(f"r{rng.randrange(3)}", 300 + rng.uniform(-16, 16) * s, y, s, extra=f' stroke="{rng.choice(["#2a2522", "#3a2f27", "#1f1d1c", "#43372d"])}"'))
        y += max(6, 21 * s)
    cols = ["#c9c0ae", "#bdb4a2", "#d3cab8", "#b3aa9a", "#c4b9a2"]
    left, _ = _wall(rng, [-10, 90, 160, 212, 250, 276], vp, -190, 318, cols, "#55524d")
    right, _ = _wall(rng, [610, 510, 440, 388, 350, 324], vp, -190, 318, cols, "#55524d")
    b += left + right
    for n, (y, s) in enumerate(rows):
        if s > .25 and n % 2:
            x = 300 + rng.uniform(-300, 300) * s
            if n % 4 == 1:
                b.append(_use("pl", x, y, s, extra=f' fill="{rng.choice(["#ebe6d8", "#d9c97a", "#c9d5d8", "#e3bca4", "#f1efe8"])}"'))
            else:
                b.append(_use("fg", x, y, s, extra=f' fill="{rng.choice(["#2f8f8a", "#c9a23a", "#7a5ea8", "#d9824a"])}"'))
    for side in (-1, 1):
        b += [_use("t", 300 + side * 368 * t, 92 + 308 * t, side * t, t) for t in (.16, .25, .38, .56, .82)]
    b.append(_rect(-10, 60, 620, 80, "#d9d8cf", _o(.3)))
    return _finish("old", rng, defs, b)


def _sinkhole(rng):
    sd, cx, cy, rx, ry, n = rng.randint(1, 99), 300, 272, 152, 64, 32
    rim = [(cx + rx * math.cos(i * math.tau / n) * rng.uniform(.95, 1.06), cy + ry * math.sin(i * math.tau / n) * rng.uniform(.93, 1.08)) for i in range(n)]
    defs = (_lg("sk", [(0, "#35508f"), (1, "#ffb37a")], (0, 60)) + _lg("rd", [(0, "#6d6f78"), (1, "#34363d")], (160, 400))
            + _lg("bu", [(0, "#35c9c0"), (1, "#0f6f7c")]) + _rg("ho", [(0, "#050404"), (.7, "#120d0a"), (1, "#3a281b")])
            + _rg("gl", [(0, "#fff3c4", .9), (1, "#ffd27a", 0)])
            + _warp("pf", ".03", 22, sd, 4) + _noise("sp", ".7", sd, ".1 .1 .12", 3, -1.6, 2, True) + _blur("b", 5)
            + f'<polygon id="rm" points="{" ".join(f"{_f(x)},{_f(y)}" for x, y in rim)}"/>')
    b = [_rect(-10, -10, 620, 80, "url(#sk)")]
    b += _row(rng, -12, 612, 132, (84, 124), (64, 104), ["#c9b7a2", "#b9a999", "#d6c6ae", "#a99a90", "#c2a98f"], "#3d4756",
              pitch=19, floors=(3, 3), lit="#ffd98f", lit_p=.3, rim="#ffc890")
    b.append(_line("M-4 119H610", "#ffd08a", 22, _o(.5) + ' stroke-dasharray="24 14"'))
    b.append(_rect(-10, 130, 620, 32, "#b7ae9f") + _rect(-10, 158, 620, 5, "#8a8378")
             + _rect(-10, 162, 620, 250, "url(#rd)", ' id="ro"') + '<use href="#ro" filter="url(#sp)" opacity=".3"/>')
    b.append(_line("M-10 186H610", "#f3efe2", 3, ' stroke-dasharray="30 22"' + _o(.7)))
    b.append(_line("M60 158V64h10M528 158V64h10", "#2b2d33", 3) + _dots([(70, 64), (538, 64)], 12, "#ffe0a0", _o(.4)) + _dots([(70, 64), (538, 64)], 4, "#fff6d8"))
    # the hole: ragged rim with cracks, lit earth on the far wall, dark below
    cracks = ""
    for x, y in rim[::3]:
        dx, dy = (x - cx) * rng.uniform(.14, .34), (y - cy) * rng.uniform(.14, .34)
        cracks += _q("M{} {}l{} {}l{} {}", x, y, dx * .5 + rng.uniform(-5, 5), dy * .5 + rng.uniform(-4, 4), dx * .5, dy * .5)
    b.append(_line(cracks, "#17171b", 1.8))
    b.append('<use href="#rm" fill="#22201f"/><use href="#rm" y="5" fill="#7a5435"/>')
    b.append(_line("M165 258Q300 208 435 258", "#9a6e45", 5, _o(.8)) + _line("M172 274Q300 228 428 274", "#5b3d27", 6, _o(.8)))
    b.append(_ell(cx, cy + 24, rx - 14, ry - 18, "url(#ho)"))
    # the bus, front end down in the hole
    b.append(_ell(196, 232, 60, 9, "#000", _o(.4) + ' filter="url(#b)"'))
    b.append('<g transform="translate(184 138)rotate(35)">')
    b.append(_rect(0, 0, 232, 72, "url(#bu)", ' rx="10"') + _rect(0, 0, 232, 11, "#e9f6f2", ' rx="6"') + _rect(0, 56, 232, 16, "#0c4f5c", ' rx="6"'))
    b.append(_bars([(24 + i * 28, 17, 26) for i in range(7)], 22, "#0d2231") + _rect(207, 14, 22, 36, "#0d2231", ' rx="4"'))
    b.append(_line("".join(f"M{16 + i * 28} 40l12-21" for i in range(7)), "#9fe6f2", 2.2, _o(.5)))
    b.append(_line("M2 12H230", "#ffd9a0", 2, _o(.9)) + _rect(0, 30, 5, 12, "#ff5a3c"))
    b.append(_dots([(50, 72), (182, 72)], 16, "#131318") + _dots([(50, 72), (182, 72)], 6, "#6a6d74"))
    b.append("</g>")
    b.append(_ell(352, 316, 46, 34, "url(#gl)", _o(.7)))
    b.append(_ell(cx + 16, cy + 34, rx - 26, ry - 26, "#060404", _o(.6) + ' filter="url(#b)"'))
    near = rim[:n // 2 + 1]
    b.append(_poly(near + [(-10, near[-1][1]), (-10, 410), (610, 410), (610, near[0][1])], "url(#rd)"))
    b.append(_line("M" + "L".join(_q("{} {}", x, y) for x, y in near), "#191a1e", 2.5))
    b.append(_line("M-10 374H610", "#f3efe2", 4, ' stroke-dasharray="46 34"' + _o(.7)))
    rubble = [(cx + (rx + rng.uniform(8, 40)) * math.cos(a), cy + (ry + rng.uniform(6, 26)) * math.sin(a)) for a in (rng.uniform(0, math.tau) for _ in range(14))]
    b.append(_dots(rubble[:7], 3.4, "#2a2a2f") + _dots(rubble[7:], 2.4, "#5d4633"))
    b.append('<g filter="url(#pf)">')
    b += _puffs(rng, [(330 + rng.gauss(0, 50), 250 - i * 10 + rng.uniform(-10, 10), rng.uniform(16, 30)) for i in range(9)], ["#d8c8b4", "#c2b19d", "#ffd3a0"], .3, .5)
    b.append("</g>")
    return _finish("ai", rng, defs, b)


SCENES = {
    "Old flood photo presented as recent in Bordeaux": _flood_houses,
    "AI-generated image of a collapsed bridge in Rouen": _broken_bridge,
    "Fireworks video shared as an explosion at a port": _port_fireworks,
    "AI-generated image of a giant shark in a flooded street": _shark_street,
    "Photo of a giant wave on the Vieux-Port in Marseille": _harbour_wave,
    "Image of a giant jellyfish on the Promenade des Anglais": _jellyfish,
    "Hailstorm video presented as recent in Limoges": _hail_street,
    "Caen dam flood: old video presented as current": _dam,
    "Image of a bear in a village street near Pau": _bear_village,
    "Old subway flooding video shared as current": _subway,
    "AI image of a volcano erupting over a city skyline": _volcano,
    "Old protest crowd photo shared as this week's march": _crowd,
    "AI image of a sinkhole swallowing a bus": _sinkhole,
}


def draw(title):
    """The picture of one story as SVG text, or None when the title has no scene."""
    scene = SCENES.get(title)
    if scene is None:
        return None
    body = scene(random.Random(zlib.crc32(title.encode("utf-8"))))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n{body}\n</svg>\n'


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    cells = []
    for n, title in enumerate(SCENES, 1):
        name, svg = f"{n:02d}.svg", draw(title)
        (out / name).write_text(svg, encoding="utf-8", newline="\n")
        cells.append(f'<figure><div><img src="{name}" width="600"><img src="{name}" width="280">'
                     f'<img src="{name}" width="96" height="96" style="object-fit:cover"></div>'
                     f"<figcaption>{n:02d}. {html.escape(title)} ({len(svg.encode('utf-8'))} bytes)</figcaption></figure>")
    (out / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Story pictures</title>'
        "<style>body{background:#f9f6ef;color:#1d1b17;font:15px/1.4 system-ui,sans-serif;margin:24px}"
        "figure{margin:0 0 28px}figure div{display:flex;gap:16px;align-items:flex-start}figcaption{margin-top:6px}</style>\n"
        + "\n".join(cells) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(cells)} pictures and index.html written to {out}")
