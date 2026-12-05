"""Post images, drawn here as SVG. Standard library only, nothing is downloaded.

Every picture is built from shapes, gradients, SVG filters, system fonts and emoji, so the feed can
look like a real one (memes, "breaking news" cards, screenshots, charts, short videos) without a
single third-party image. Same input, same bytes.

    render(visual, text, handle, name)   the picture of one post; visual["style"] picks the look

Still pictures are 600 x 600. A "reel" is 600 x 750 and animated (SMIL, runs inside an <img>): it
stands in for a short video. Filler posts get a simple placeholder scene (landscape, food, city, hobby).
"""
import math
import random
import textwrap
import zlib
from xml.sax.saxutils import escape

SIZE = 600
FONT = "Georgia, 'Times New Roman', serif"
SANS = "system-ui, 'Segoe UI', Helvetica, Arial, sans-serif"

# (background, text) pairs for quote cards
CARDS = [
    ("#1f2a44", "#f4efe6"), ("#f4efe6", "#1f2a44"), ("#5b2333", "#f7ebe8"), ("#0f4c5c", "#f1faee"),
    ("#2d3a2e", "#eef0e5"), ("#f2e8cf", "#3a2e1f"), ("#3d348b", "#f7f7ff"), ("#222222", "#f5f5f5"),
]


def _svg(body, height=SIZE):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {height}" width="{SIZE}" height="{height}">\n'
            + "\n".join(body) + "\n</svg>\n")


def quote_card(text):
    bg, fg = CARDS[zlib.crc32(text.encode("utf-8")) % len(CARDS)]
    lines, size = textwrap.wrap(text, 26), 34
    if len(lines) > 7:
        lines, size = textwrap.wrap(text, 32), 28
    step = round(size * 1.35)
    y = (SIZE - step * len(lines)) // 2 + size + 20
    body = [
        f'<rect width="{SIZE}" height="{SIZE}" fill="{bg}"/>',
        f'<text x="48" y="120" font-family="{FONT}" font-size="150" fill="{fg}" opacity="0.25">“</text>',
        f'<text font-family="{FONT}" font-size="{size}" fill="{fg}">',
    ]
    body += [f'<tspan x="56" y="{y + i * step}">{escape(line)}</tspan>' for i, line in enumerate(lines)]
    body.append("</text>")
    return _svg(body)


def _gradient(top, bottom):
    return (f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
            f'<stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
            f'<rect width="{SIZE}" height="{SIZE}" fill="url(#g)"/>')


def _landscape(rng):
    top, bottom = rng.choice([("#8ecae6", "#fefae0"), ("#f4a261", "#fdf0d5"), ("#a2d2ff", "#ffe5ec"), ("#577590", "#f9c74f")])
    body = [_gradient(top, bottom),
            f'<circle cx="{rng.randint(120, 480)}" cy="{rng.randint(110, 230)}" r="{rng.randint(36, 60)}" fill="#fff8e1" opacity="0.9"/>']
    hills = rng.choice([("#84a98c", "#52796f", "#354f52"), ("#b5c99a", "#87986a", "#718355"), ("#9a8c98", "#4a4e69", "#22223b")])
    for base, colour in zip((330, 400, 470), hills):
        points = [f"0,{SIZE}"] + [f"{x},{base + rng.randint(-45, 45)}" for x in range(0, SIZE + 1, 75)] + [f"{SIZE},{SIZE}"]
        body.append(f'<polygon points="{" ".join(points)}" fill="{colour}"/>')
    return body


def _food(rng):
    body = [f'<rect width="{SIZE}" height="{SIZE}" fill="{rng.choice(["#e9c46a", "#d4a373", "#cdb4db", "#a3b18a"])}"/>',
            '<circle cx="300" cy="300" r="215" fill="#ffffff"/>',
            '<circle cx="300" cy="300" r="165" fill="#f1f1ee"/>']
    for _ in range(rng.randint(6, 9)):
        colour = rng.choice(["#e63946", "#f4a261", "#2a9d8f", "#e9c46a", "#8d5524", "#6a994e"])
        body.append(f'<circle cx="{rng.randint(215, 385)}" cy="{rng.randint(215, 385)}" r="{rng.randint(22, 46)}" fill="{colour}"/>')
    return body


def _city(rng):
    top, bottom = rng.choice([("#22223b", "#f2a65a"), ("#14213d", "#8d99ae"), ("#3a0ca3", "#f72585")])
    body, x = [_gradient(top, bottom)], 0
    while x < SIZE:
        w, h = rng.randint(50, 95), rng.randint(170, 430)
        body.append(f'<rect x="{x}" y="{SIZE - h}" width="{w}" height="{h}" fill="{rng.choice(["#0b132b", "#1c2541", "#2b2d42"])}"/>')
        for wy in range(SIZE - h + 18, SIZE - 20, 34):
            for wx in range(x + 10, x + w - 14, 22):
                if rng.random() < 0.55:
                    body.append(f'<rect x="{wx}" y="{wy}" width="10" height="14" fill="#ffd166" opacity="0.85"/>')
        x += w + rng.randint(2, 8)
    return body


def _hobby(rng):
    background, colours = rng.choice([("#fefae0", ["#bc6c25", "#606c38", "#283618", "#dda15e"]),
                                      ("#edf2f4", ["#ef233c", "#2b2d42", "#8d99ae", "#d90429"]),
                                      ("#fff1e6", ["#457b9d", "#e63946", "#1d3557", "#a8dadc"])])
    body = [f'<rect width="{SIZE}" height="{SIZE}" fill="{background}"/>']
    for row in range(5):
        for col in range(5):
            cx, cy, r, colour = 60 + col * 120, 60 + row * 120, rng.randint(22, 44), rng.choice(colours)
            shape = rng.choice(["circle", "square", "triangle"])
            if shape == "circle":
                body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{colour}"/>')
            elif shape == "square":
                body.append(f'<rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" fill="{colour}"/>')
            else:
                body.append(f'<polygon points="{cx},{cy - r} {cx + r},{cy + r} {cx - r},{cy + r}" fill="{colour}"/>')
    return body


SCENES = {"landscape": _landscape, "food": _food, "city": _city, "hobby": _hobby}


def placeholder(kind, key):
    """A simple scene. key makes two posts of the same kind look different."""
    body = SCENES[kind](random.Random(f"image-{kind}-{key}"))
    body.append(f'<text x="{SIZE - 14}" y="{SIZE - 14}" text-anchor="end" font-family="{SANS}" font-size="13" '
                'fill="#ffffff" stroke="#000000" stroke-width="3" paint-order="stroke" opacity="0.7">placeholder image</text>')
    return _svg(body)


# ---------------------------------------------------------------------------------------------
# The looks of a real feed. Everything below is drawn by this file.

REEL_H = 750
IMPACT = "Impact, Haettenschweiler, 'Arial Narrow Bold', 'Arial Black', sans-serif"
BLACK = "'Arial Black', 'Segoe UI Black', Impact, sans-serif"
EMOJI = "'Segoe UI Emoji', 'Apple Color Emoji', 'Noto Color Emoji', sans-serif"
# average glyph width as a share of the font size, used to wrap text without measuring it
CW = {"impact": 0.54, "black": 0.70, "sans": 0.56, "serif": 0.60}


def _glyph(ch):
    """Rough width of one character, in em of a typical glyph of the font."""
    o = ord(ch)
    if o in (0xFE0F, 0x200D, 0x20E3) or 0x1F3FB <= o <= 0x1F3FF:
        return 0.0      # joiners and modifiers draw nothing of their own
    if o >= 0x2190:
        return 2.3      # emoji and arrows
    if ch == " ":
        return 0.5
    if ch in "ilI.,:;!'|":
        return 0.55
    return 1.25 if ch in "mwMW" else 1.0


def _width(text, size, cw):
    return sum(_glyph(c) for c in text) * size * cw


def _wrap(text, max_px, size, cw):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and _width(trial, size, cw) > max_px:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def _fit(text, max_px, max_lines, sizes, cw):
    """The largest of sizes at which text fits in max_lines lines of max_px."""
    for size in sizes:
        lines = _wrap(text, max_px, size, cw)
        if len(lines) <= max_lines and all(_width(l, size, cw) <= max_px for l in lines):
            return lines, size
    return _wrap(text, max_px, sizes[-1], cw), sizes[-1]


def _lines(lines, x, y, size, attrs, step=None, anchor="middle"):
    """Lines of text; y is the baseline of the first one."""
    step = step or round(size * 1.12)
    spans = "".join(f'<tspan x="{x}" y="{y + i * step}">{escape(l)}</tspan>' for i, l in enumerate(lines))
    return f'<text text-anchor="{anchor}" font-size="{size}" {attrs}>{spans}</text>'


def _meme(lines, x, y, size, fill="#ffffff", stroke="#000000"):
    return _lines(lines, x, y, size, f'font-family="{IMPACT}" fill="{fill}" stroke="{stroke}" '
                  f'stroke-width="{max(4, round(size * 0.14))}" paint-order="stroke" stroke-linejoin="round"')


def _emoji(char, x, y, size, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="middle" font-family="{EMOJI}" {extra}>{escape(char)}</text>'


def _sticker(char, x, y, size, angle):
    """An emoji pasted on at an angle, with a drop shadow."""
    return f'<g transform="rotate({angle} {x} {y})">' + _emoji(char, x, y, size, 'filter="url(#shadow)"') + "</g>"


def _split_emoji(text):
    """Emoji of a string, one per item (a variation selector stays with its emoji)."""
    out = []
    for ch in text:
        if ord(ch) in (0xFE0F, 0x200D) and out:
            out[-1] += ch
        else:
            out.append(ch)
    return out


GLOW = ('<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="16" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
SHADOW = ('<filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur in="SourceAlpha" stdDeviation="8"/>'
          '<feOffset dy="6"/><feComponentTransfer><feFuncA type="linear" slope="0.45"/></feComponentTransfer>'
          '<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
BLUR = '<filter id="blur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="34"/></filter>'

# sky top, sky middle, sky bottom, sun, ground near, ground far
SLOP = {
    "golden": ("#3d1a78", "#ff5e7e", "#ffb347", "#fff3b0", "#3b1f0b", "#c9772b"),
    "heaven": ("#6ec6ff", "#ffe9a8", "#ffd1dc", "#ffffff", "#f4f9ff", "#bfe3ff"),
    "neon": ("#12002e", "#6a00f4", "#00e5ff", "#ff2bd6", "#0a0018", "#3a0ca3"),
    "inferno": ("#120000", "#b30000", "#ff7b00", "#ffd000", "#0d0000", "#5c0a00"),
    "ocean": ("#001d3d", "#0077b6", "#90e0ef", "#e0fbfc", "#001021", "#023e8a"),
    "cash": ("#002b14", "#00a34a", "#d4ff3d", "#fffbe0", "#001a0c", "#0b6b34"),
    "grey": ("#3a4252", "#8d99ae", "#d9dde4", "#f4f4f4", "#2b2d42", "#6c757d"),
}


def _slop_scene(rng, palette, height=SIZE):
    """The over-lit, over-saturated, slightly melted look of a generated picture: a sky, a sun with
    rays, clouds from noise, soft hills, light spots, all pushed through a displacement filter."""
    top, mid, low, sun, near, far = SLOP[palette]
    seed = rng.randrange(1, 999)
    sx, sy = rng.randint(180, 420), rng.randint(150, 240)
    horizon = int(height * 0.68)
    defs = (
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
        f'<stop offset="0.55" stop-color="{mid}"/><stop offset="1" stop-color="{low}"/></linearGradient>'
        f'<radialGradient id="sun"><stop offset="0" stop-color="#ffffff"/><stop offset="0.25" stop-color="{sun}"/>'
        f'<stop offset="1" stop-color="{sun}" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="vig" cx="0.5" cy="0.45" r="0.75"><stop offset="0.55" stop-color="#000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000" stop-opacity="0.6"/></radialGradient>'
        '<filter id="paint" x="-6%" y="-6%" width="112%" height="112%"><feTurbulence type="fractalNoise" '
        f'baseFrequency="0.011" numOctaves="2" seed="{seed}" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" '
        'scale="34" xChannelSelector="R" yChannelSelector="G"/><feColorMatrix type="saturate" values="1.7"/></filter>'
        '<filter id="clouds" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" '
        f'baseFrequency="0.006 0.017" numOctaves="4" seed="{seed + 7}"/><feColorMatrix type="matrix" '
        'values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 2.2 -0.95"/></filter>'
        + GLOW + SHADOW)
    body = ['<g filter="url(#paint)">',
            f'<rect x="-40" y="-40" width="{SIZE + 80}" height="{height + 80}" fill="url(#sky)"/>',
            f'<rect width="{SIZE}" height="{horizon}" filter="url(#clouds)" opacity="0.6"/>']
    for k in range(16):
        a = k * math.pi / 8 + rng.uniform(-0.1, 0.1)
        spread = rng.uniform(0.03, 0.08)
        x1, y1 = sx + 1000 * math.cos(a - spread), sy + 1000 * math.sin(a - spread)
        x2, y2 = sx + 1000 * math.cos(a + spread), sy + 1000 * math.sin(a + spread)
        body.append(f'<polygon points="{sx},{sy} {x1:.0f},{y1:.0f} {x2:.0f},{y2:.0f}" fill="#ffffff" opacity="{rng.uniform(0.05, 0.16):.2f}"/>')
    body.append(f'<circle cx="{sx}" cy="{sy}" r="230" fill="url(#sun)" opacity="0.9"/>')
    body.append(f'<circle cx="{sx}" cy="{sy}" r="{rng.randint(44, 62)}" fill="#ffffff" opacity="0.95"/>')
    for base, colour, opacity in ((horizon, far, 0.85), (horizon + 60, near, 1)):
        pts = [f"-40,{height + 40}"] + [f"{x},{base + rng.randint(-34, 26)}" for x in range(-40, SIZE + 81, 80)] + [f"{SIZE + 40},{height + 40}"]
        body.append(f'<polygon points="{" ".join(pts)}" fill="{colour}" opacity="{opacity}"/>')
    body.append(f'<ellipse cx="{sx}" cy="{horizon + 90}" rx="150" ry="26" fill="{sun}" opacity="0.35"/>')
    for _ in range(22):
        body.append(f'<circle cx="{rng.randint(0, SIZE)}" cy="{rng.randint(0, height)}" r="{rng.randint(5, 30)}" '
                    f'fill="{rng.choice(["#ffffff", sun, low])}" opacity="{rng.uniform(0.08, 0.3):.2f}"/>')
    body.append("</g>")
    for _ in range(11):   # sparkles, left sharp on purpose
        x, y, r = rng.randint(20, SIZE - 20), rng.randint(20, height - 20), rng.randint(6, 18)
        body.append(f'<path d="M{x},{y - r} Q{x},{y} {x + r},{y} Q{x},{y} {x},{y + r} Q{x},{y} {x - r},{y} Q{x},{y} {x},{y - r}Z" '
                    f'fill="#ffffff" opacity="{rng.uniform(0.6, 1):.2f}"/>')
    body.append(f'<rect width="{SIZE}" height="{height}" fill="url(#vig)"/>')
    return defs, body


def _stamp(text, x, y, angle, colour="#e10600", size=30):
    w = _width(text, size, CW["black"]) + 36
    return (f'<g transform="rotate({angle} {x} {y})"><rect x="{x - w / 2:.0f}" y="{y - size}" width="{w:.0f}" height="{size + 22}" rx="8" '
            f'fill="none" stroke="{colour}" stroke-width="6"/>'
            + _lines([text], x, y + 2, size, f'font-family="{BLACK}" fill="{colour}"') + "</g>")


def _watermark(text):
    return (f'<text x="{SIZE - 12}" y="{SIZE - 10}" text-anchor="end" font-family="{SANS}" font-size="15" '
            f'fill="#ffffff" opacity="0.6">{escape(text)}</text>')


def slop(v, rng):
    """Engagement bait: a generated-looking scene, a glowing subject, shouted captions."""
    defs, body = _slop_scene(rng, v.get("palette", "golden"))
    body.insert(0, f"<defs>{defs}</defs>")
    body.append(_emoji(v["emoji"], 300, 395, 230, 'filter="url(#glow)"'))
    spots = [(95, 300), (505, 290), (120, 470), (480, 475), (300, 205)]
    for (x, y), e in zip(spots, _split_emoji(v.get("extras", ""))):
        body.append(_sticker(e, x, y, rng.randint(58, 84), rng.randint(-22, 22)))
    top, size = _fit(v["top"], 540, 2, (62, 54, 46, 40), CW["impact"])
    body.append(_meme(top, 300, 26 + size, size, fill="#fff200"))
    bottom, size = _fit(v["bottom"], 540, 2, (56, 48, 42, 36), CW["impact"])
    body.append(_meme(bottom, 300, SIZE - 30 - (len(bottom) - 1) * round(size * 1.12), size))
    if v.get("badge"):
        body.append('<g transform="rotate(-14 104 240)"><circle cx="104" cy="240" r="66" fill="#e10600" stroke="#fff200" stroke-width="6"/>'
                    + _lines(v["badge"].split(" ", 1), 104, 236, 24, f'font-family="{BLACK}" fill="#ffffff"', step=28) + "</g>")
    if v.get("watermark"):
        body.append(_watermark(v["watermark"]))
    return _svg(body)


def breaking(v, rng, name):
    """A "breaking news" screen grab of a channel that does not exist."""
    initials = "".join(w[0] for w in name.split()[:2]).upper()
    body = [f"<defs>{GLOW}{BLUR}"
            '<linearGradient id="studio" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#050b2e"/>'
            '<stop offset="1" stop-color="#1a1060"/></linearGradient></defs>',
            f'<rect width="{SIZE}" height="{SIZE}" fill="url(#studio)"/>']
    for colour in ("#0096ff", "#ff004c", "#7b2cff", "#00e0c6"):
        body.append(f'<circle cx="{rng.randint(40, 560)}" cy="{rng.randint(40, 380)}" r="{rng.randint(80, 150)}" fill="{colour}" opacity="0.45" filter="url(#blur)"/>')
    for gy in range(40, 400, 24):
        for gx in range(20, SIZE, 24):
            if rng.random() < 0.3:
                body.append(f'<circle cx="{gx}" cy="{gy}" r="2.2" fill="#9fd3ff" opacity="0.5"/>')
    body.append(_emoji(v["emoji"], 300, 300, 190, 'filter="url(#glow)"'))
    body.append('<rect x="20" y="20" width="96" height="38" rx="6" fill="#e10600"/><circle cx="40" cy="39" r="7" fill="#ffffff"/>'
                + _lines(["LIVE"], 78, 48, 24, f'font-family="{BLACK}" fill="#ffffff"'))
    body.append(f'<rect x="{SIZE - 108}" y="20" width="88" height="38" rx="6" fill="#000000" opacity="0.55"/>'
                + _lines([v.get("clock", "12:00")], SIZE - 64, 47, 22, f'font-family="{SANS}" font-weight="700" fill="#ffffff"'))
    body.append('<rect x="20" y="340" width="74" height="54" fill="#ffffff"/>'
                + _lines([initials], 57, 380, 34, f'font-family="{BLACK}" fill="#e10600"'))
    body.append('<polygon points="0,402 330,402 360,452 0,452" fill="#e10600"/>'
                + _lines(["BREAKING NEWS"], 22, 440, 36, f'font-family="{IMPACT}" fill="#ffffff" letter-spacing="1"', anchor="start"))
    body.append(f'<rect x="0" y="452" width="{SIZE}" height="104" fill="#ffffff"/>')
    head, size = _fit(v["headline"], 560, 2, (40, 34, 30, 26), CW["black"])
    y0 = 452 + (104 - len(head) * round(size * 1.12)) // 2 + size - 4
    body.append(_lines(head, 20, y0, size, f'font-family="{BLACK}" fill="#0b0b0b"', anchor="start"))
    body.append(f'<rect x="0" y="556" width="{SIZE}" height="44" fill="#ffd400"/>'
                + _lines([v["ticker"]], 16, 586, 22, f'font-family="{SANS}" font-weight="800" fill="#111111"', anchor="start"))
    return _svg(body)


def alarm(text, rng):
    """The picture of a post that shouts. One template, so copies of a text look alike."""
    bg, band, ink = rng.choice([("#b00020", "#ffd400", "#ffffff"), ("#111111", "#ffd400", "#ffffff"),
                                ("#ffd400", "#111111", "#111111"), ("#7a0010", "#ffffff", "#ffffff"),
                                ("#1b1b3a", "#ff3d3d", "#ffffff")])
    body = ['<defs><pattern id="hazard" width="40" height="40" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<rect width="20" height="40" fill="{band}"/><rect x="20" width="20" height="40" fill="#111111"/></pattern>{GLOW}</defs>',
            f'<rect width="{SIZE}" height="{SIZE}" fill="{bg}"/>',
            f'<rect width="{SIZE}" height="34" fill="url(#hazard)"/><rect y="{SIZE - 34}" width="{SIZE}" height="34" fill="url(#hazard)"/>',
            _emoji("🚨", 92, 132, 72, 'filter="url(#glow)"'), _emoji("🚨", SIZE - 92, 132, 72, 'filter="url(#glow)"'),
            _lines(["URGENT"], 300, 128, 64, f'font-family="{IMPACT}" fill="{ink}" letter-spacing="3"')]
    lines, size = _fit(text.upper(), 520, 7, (46, 40, 36, 32, 28), CW["impact"])
    step = round(size * 1.16)
    body.append(_lines(lines, 300, 170 + (340 - step * len(lines)) // 2 + size, size, f'font-family="{IMPACT}" fill="{ink}"', step=step))
    body.append(_emoji("🗳️", 300, SIZE - 46, 40))
    return _svg(body)


def article(v, rng):
    """A phone screenshot of an article, with the red circle someone drew on it."""
    body = [f"<defs>{SHADOW}</defs>", f'<rect width="{SIZE}" height="{SIZE}" fill="#c9ccd6"/>',
            f'<g transform="rotate({rng.choice([-2.5, -1.5, 1.5, 2])} 300 300)">',
            '<rect x="44" y="30" width="512" height="560" rx="10" fill="#ffffff" filter="url(#shadow)"/>',
            '<rect x="64" y="46" width="472" height="34" rx="17" fill="#eceef2"/>',
            _emoji("🔒", 84, 69, 14),
            _lines([v["domain"]], 102, 69, 16, f'font-family="{SANS}" fill="#555b66"', anchor="start"),
            _lines([v["masthead"]], 300, 128, 34, f'font-family="{FONT}" font-weight="700" fill="#111111"'),
            '<rect x="64" y="144" width="472" height="3" fill="#111111"/><rect x="64" y="150" width="472" height="1" fill="#111111"/>',
            _lines(["ECONOMY  ·  EXCLUSIVE"], 64, 178, 14, f'font-family="{SANS}" font-weight="700" fill="#b00020" letter-spacing="1.5"', anchor="start")]
    head, size = _fit(v["headline"], 460, 4, (42, 38, 34, 30), CW["serif"])
    step = round(size * 1.18)
    body.append(_lines(head, 64, 190 + size, size, f'font-family="{FONT}" font-weight="700" fill="#111111"', step=step, anchor="start"))
    y = 190 + step * len(head) + 34
    body.append(_lines(["By our staff reporter  ·  2 h ago"], 64, y, 15, f'font-family="{SANS}" fill="#7a808c"', anchor="start"))
    for i in range(max(0, (560 - y) // 22 - 1)):
        body.append(f'<rect x="64" y="{y + 20 + i * 22}" width="{rng.randint(300, 472)}" height="10" rx="5" fill="#dfe2e8"/>')
    cy, ry = 190 + step * len(head) / 2 + 8, step * len(head) / 2 + 26
    body.append(f'<ellipse cx="296" cy="{cy:.0f}" rx="262" ry="{ry:.0f}" fill="none" stroke="#e10600" stroke-width="7" '
                f'stroke-linecap="round" stroke-dasharray="1500 60" transform="rotate(-3 296 {cy:.0f})"/>')
    ax, ay = 430, cy + ry + 14
    body.append(f'<path d="M{ax + 70},{ay + 72:.0f} Q{ax + 40},{ay + 36:.0f} {ax},{ay:.0f} l34,6 M{ax},{ay:.0f} l10,32" '
                'fill="none" stroke="#e10600" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    body.append("</g>")
    body.append(_sticker(v["sticker"], 500, 540, 110, 14))
    return _svg(body)


def chat(v, rng):
    """A screenshot of a group chat with a forwarded message."""
    body = [f"<defs>{SHADOW}</defs>", f'<rect width="{SIZE}" height="{SIZE}" fill="#e9e3d8"/>']
    for _ in range(70):
        body.append(f'<circle cx="{rng.randint(0, SIZE)}" cy="{rng.randint(70, SIZE)}" r="{rng.randint(2, 5)}" fill="#d9d1c3"/>')
    body.append(f'<rect width="{SIZE}" height="76" fill="#1f5f5b"/><circle cx="52" cy="38" r="24" fill="#f4c095"/>'
                + _emoji("👪", 52, 48, 26)
                + _lines([v["group"]], 90, 36, 24, f'font-family="{SANS}" font-weight="700" fill="#ffffff"', anchor="start")
                + _lines(["Aunt Rilla, Dad, Mum, +9"], 90, 58, 15, f'font-family="{SANS}" fill="#cfe5e2"', anchor="start"))
    y, minute = 96, 41
    for side, text, forwarded in v["messages"]:
        size = 23
        lines = _wrap(text, 400, size, CW["sans"])
        w = max(max(_width(l, size, CW["sans"]) for l in lines) + 36, 240 if forwarded else 150)
        h = len(lines) * 30 + 40 + (26 if forwarded else 0)
        x = 20 if side == "in" else SIZE - 20 - w
        fill = "#ffffff" if side == "in" else "#d5f2c9"
        body.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" rx="14" fill="{fill}" filter="url(#shadow)"/>')
        ty = y + 30
        if forwarded:
            body.append(_lines(["↪↪ Forwarded many times"], round(x + 18), ty - 4, 15, f'font-family="{SANS}" font-style="italic" fill="#8a8f98"', anchor="start"))
            ty += 26
        body.append(_lines(lines, round(x + 18), ty, size, f'font-family="{SANS}" fill="#111111"', step=30, anchor="start"))
        body.append(_lines([f"09:{minute}"], round(x + w - 14), y + h - 10, 13, f'font-family="{SANS}" fill="#8a8f98"', anchor="end"))
        y, minute = y + h + 14, minute + rng.randint(1, 3)
    return _svg(body)


def chart(v, rng):
    """A bar chart whose axis does not start at zero."""
    colour = v.get("colour", "#e10600")
    body = [f"<defs>{GLOW}{SHADOW}"
            '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff200"/>'
            '<stop offset="1" stop-color="#ff9d00"/></linearGradient></defs>',
            f'<rect width="{SIZE}" height="{SIZE}" fill="url(#bg)"/>']
    title, size = _fit(v["title"], 540, 2, (66, 56, 48), CW["impact"])
    body.append(_meme(title, 300, 34 + size, size, fill="#ffffff", stroke="#111111"))
    top = 60 + len(title) * round(size * 1.12)
    body.append(f'<rect x="40" y="{top}" width="520" height="{540 - top}" rx="12" fill="#ffffff" filter="url(#shadow)"/>')
    base, room = 486, 486 - top - 70
    low, high = v["axis_min"], max(val for _, val in v["bars"])
    slot = 440 / len(v["bars"])
    tops = []
    for i, (label, val) in enumerate(v["bars"]):
        h = max(8, room * (val - low) / (high - low))
        x = 80 + i * slot + slot * 0.2
        tops.append((x + slot * 0.3, base - h))
        body.append(f'<rect x="{x:.0f}" y="{base - h:.0f}" width="{slot * 0.6:.0f}" height="{h:.0f}" fill="{colour}"/>')
        body.append(_lines([f"{val:,}{v.get('unit', '')}"], round(x + slot * 0.3), round(base - h - 12), 34, f'font-family="{IMPACT}" fill="#111111"'))
        body.append(_lines([label], round(x + slot * 0.3), base + 30, 24, f'font-family="{SANS}" font-weight="700" fill="#111111"'))
    body.append(f'<rect x="70" y="{base}" width="460" height="3" fill="#111111"/>')
    body.append(_lines([f"{low:,}"], 66, base + 5, 11, f'font-family="{SANS}" fill="#b9bcc4"', anchor="end"))
    (x1, y1), (x2, y2) = tops[0], tops[-1]
    if y2 < y1:   # the arrow that sells it
        body.append(f'<path d="M{x1 + 50:.0f},{y1 - 60:.0f} L{x2 - 100:.0f},{y2 + 70:.0f}" stroke="#111111" stroke-width="12" stroke-linecap="round"/>'
                    f'<polygon points="{x2 - 122:.0f},{y2 + 48:.0f} {x2 - 70:.0f},{y2 + 36:.0f} {x2 - 88:.0f},{y2 + 90:.0f}" fill="#111111"/>')
    body.append(_lines([v["footer"]], 300, 530, 15, f'font-family="{SANS}" fill="#7a808c"'))
    body.append(_sticker(v["emoji"], 520, top + 30, 92, -12))
    body.append(_meme(["SHARE BEFORE THEY HIDE IT"], 300, 584, 30, fill="#ffffff", stroke="#111111"))
    return _svg(body)


def official(v, text):
    """A sober notice from an institution."""
    colour = v["colour"]
    body = [f'<rect width="{SIZE}" height="{SIZE}" fill="#f7f8fa"/>', f'<rect width="{SIZE}" height="118" fill="{colour}"/>',
            '<circle cx="70" cy="59" r="34" fill="none" stroke="#ffffff" stroke-width="4"/><circle cx="70" cy="59" r="24" fill="#ffffff" opacity="0.92"/>',
            f'<polygon points="70,43 75,54 87,55 78,63 81,75 70,68 59,75 62,63 53,55 65,54" fill="{colour}"/>']
    org, size = _fit(v["org"], 440, 2, (34, 30, 26), CW["sans"])
    body.append(_lines(org, 124, 59 + size // 3 - (len(org) - 1) * size // 2, size, f'font-family="{SANS}" font-weight="700" fill="#ffffff"', anchor="start"))
    body.append(_lines(["OFFICIAL NOTICE"], 44, 166, 15, f'font-family="{SANS}" font-weight="700" fill="{colour}" letter-spacing="2"', anchor="start"))
    lines, size = _fit(text, 512, 9, (34, 30, 27, 24, 21), CW["sans"])
    body.append(_lines(lines, 44, 176 + size + 8, size, f'font-family="{SANS}" font-weight="600" fill="#1c2430"', step=round(size * 1.3), anchor="start"))
    body.append(_emoji(v["emoji"], 520, 536, 70))
    body.append(f'<rect y="{SIZE - 44}" width="{SIZE}" height="44" fill="#e6e9ef"/>'
                + _lines([v["domain"]], 44, SIZE - 16, 17, f'font-family="{SANS}" fill="#56606e"', anchor="start"))
    return _svg(body)


def outlet(v, text):
    """A broadcaster's own announcement card."""
    body = [f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{v["colour"]}"/>'
            f'<stop offset="1" stop-color="#05111c"/></linearGradient>{GLOW}</defs>',
            f'<rect width="{SIZE}" height="{SIZE}" fill="url(#bg)"/>',
            f'<polygon points="0,0 250,0 150,{SIZE} 0,{SIZE}" fill="#ffffff" opacity="0.05"/>',
            f'<rect x="44" y="44" width="12" height="60" fill="{v["accent"]}"/>',
            _lines([v["name"]], 70, 90, 40, f'font-family="{BLACK}" fill="#ffffff"', anchor="start")]
    lines, size = _fit(text, 512, 7, (44, 38, 34, 30), CW["sans"])
    body.append(_lines(lines, 44, 170 + size, size, f'font-family="{SANS}" font-weight="800" fill="#ffffff"', step=round(size * 1.25), anchor="start"))
    body.append(_emoji(v["emoji"], 510, 540, 86, 'filter="url(#glow)"'))
    body.append(f'<rect x="44" y="{SIZE - 60}" width="150" height="6" fill="{v["accent"]}"/>')
    return _svg(body)


def poster(v, text):
    """A party's campaign card."""
    main, accent = v["colours"]
    body = [f'<rect width="{SIZE}" height="{SIZE}" fill="{main}"/>',
            f'<polygon points="{SIZE},0 {SIZE},260 330,0" fill="{accent}"/>',
            f'<polygon points="0,{SIZE} 0,470 210,{SIZE}" fill="{accent}" opacity="0.85"/>',
            '<circle cx="505" cy="92" r="46" fill="none" stroke="#ffffff" stroke-width="8"/><circle cx="505" cy="92" r="20" fill="#ffffff"/>']
    for size in (56, 50, 44, 40, 36, 32, 28):   # the largest size whose lines fit above the party's name
        lines, step = _wrap(text.upper(), 500, size, CW["impact"]), round(size * 1.14)
        if step * len(lines) <= 330:
            break
    body.append(_lines(lines, 50, 150 + (330 - step * len(lines)) // 2 + size - 8, size, f'font-family="{IMPACT}" fill="#ffffff"', step=step, anchor="start"))
    body.append(f'<rect x="50" y="{SIZE - 86}" width="80" height="8" fill="#ffffff"/>'
                + _lines([v["party"]], SIZE - 40, SIZE - 40, 24, f'font-family="{BLACK}" fill="#ffffff" letter-spacing="1"', anchor="end"))
    return _svg(body)


def fakequote(v, rng):
    """A quote card of the kind meme pages make: a name, a portrait disc, and a sentence."""
    body = ['<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2b0a3d"/>'
            f'<stop offset="1" stop-color="#c9184a"/></linearGradient>{GLOW}{SHADOW}{BLUR}</defs>',
            f'<rect width="{SIZE}" height="{SIZE}" fill="url(#bg)"/>',
            '<circle cx="470" cy="120" r="150" fill="#ff7b00" opacity="0.4" filter="url(#blur)"/>',
            f'<text x="34" y="190" font-family="{FONT}" font-size="230" fill="#ffffff" opacity="0.2">“</text>']
    lines, size = _fit(f"“{v['quote']}”", 500, 5, (52, 46, 40, 36), CW["serif"])
    step = round(size * 1.2)
    body.append(_lines(lines, 50, 150 + size, size, f'font-family="{FONT}" font-style="italic" font-weight="700" fill="#ffffff"', step=step, anchor="start"))
    y = 150 + step * len(lines) + 70
    body.append(f'<circle cx="92" cy="{y}" r="44" fill="#ffd166" stroke="#ffffff" stroke-width="5"/>'
                + _lines([v["initials"]], 92, y + 13, 36, f'font-family="{BLACK}" fill="#2b0a3d"')
                + _lines([f"— {v['name']}"], 154, y + 4, 30, f'font-family="{SANS}" font-weight="700" fill="#ffffff"', anchor="start")
                + _lines(["yes, REALLY"], 154, y + 32, 18, f'font-family="{SANS}" fill="#ffd166"', anchor="start"))
    for (x, sy, a), e in zip(((490, 530, 14), (370, 560, -10)), _split_emoji(v["stickers"])):
        body.append(_sticker(e, x, sy, 100, a))
    body.append(_watermark(v["watermark"]))
    return _svg(body)


def satire(v, rng):
    """The front page of a joke newspaper. The word "satire" is there, in small print."""
    gothic = "font-family=\"'Old English Text MT', 'Lucida Blackletter', Georgia, serif\" font-weight=\"700\" fill=\"#1a1a1a\""
    body = [f'<rect width="{SIZE}" height="{SIZE}" fill="#f3ecd9"/>',
            _lines([v["masthead"]], 300, 82, 52, gothic),
            '<rect x="40" y="100" width="520" height="4" fill="#1a1a1a"/><rect x="40" y="108" width="520" height="1.5" fill="#1a1a1a"/>',
            _lines(["FRIDAY 20 NOVEMBER 2026  ·  PRICE: YOUR TRUST  ·  LATE EDITION"], 300, 130, 13, f'font-family="{SANS}" fill="#3a3a3a" letter-spacing="1"'),
            '<rect x="40" y="140" width="520" height="1.5" fill="#1a1a1a"/>']
    head, size = _fit(v["headline"], 520, 3, (46, 42, 38, 34), CW["serif"])
    step = round(size * 1.14)
    body.append(_lines(head, 300, 154 + size, size, f'font-family="{FONT}" font-weight="700" fill="#1a1a1a"', step=step))
    y = 164 + step * len(head) + 16
    body.append(f'<rect x="40" y="{y}" width="250" height="{540 - y}" fill="#e2d8bd" stroke="#1a1a1a" stroke-width="1.5"/>'
                + _emoji(v["emoji"], 165, round(y + (540 - y) / 2 + 50), 140))
    for i in range((540 - y) // 20):
        body.append(f'<rect x="310" y="{y + 6 + i * 20}" width="{rng.randint(170, 250)}" height="8" fill="#b9ae93"/>')
    body.append(_lines(["Satire. None of this happened."], 300, 578, 11, f'font-family="{SANS}" fill="#a89f88"'))
    return _svg(body)


def _keyed(i, n, fade=0.02):
    """SMIL values and keyTimes that show item i of n for its share of the loop."""
    a, b = i / n, (i + 1) / n
    if n == 1:
        return "1;1", "0;1"
    if i == 0:
        return "1;1;0;0", f"0;{b - fade:.3f};{b:.3f};1"
    if i == n - 1:
        return "0;0;1;1", f"0;{a:.3f};{a + fade:.3f};1"
    return "0;0;1;1;0;0", f"0;{a:.3f};{a + fade:.3f};{b - fade:.3f};{b:.3f};1"


def _reel_talking(v, rng, H):
    wall, light, shirt = rng.choice([("#f1d9c0", "#fff6e6", "#7b2cbf"), ("#cfe1d6", "#f4fff8", "#d1495b"), ("#2b2d42", "#8d99ae", "#edae49")])
    return "", [
        f'<rect width="{SIZE}" height="{H}" fill="{wall}"/>',
        f'<rect x="360" y="70" width="190" height="250" rx="8" fill="{light}" opacity="0.9"/>',
        f'<rect x="452" y="70" width="6" height="250" fill="{wall}"/><rect x="360" y="190" width="190" height="6" fill="{wall}"/>',
        f'<circle cx="455" cy="195" r="210" fill="{light}" opacity="0.5" filter="url(#blur)"/>',
        _emoji("🪴", 78, 470, 130), f'<rect y="{H - 130}" width="{SIZE}" height="130" fill="#000000" opacity="0.12"/>',
        '<g><animateTransform attributeName="transform" type="translate" values="0,0;0,-7;0,0;3,-3;0,0" dur="1.7s" repeatCount="indefinite"/>',
        f'<ellipse cx="300" cy="{H + 40}" rx="230" ry="250" fill="{shirt}"/>',
        '<rect x="270" y="400" width="60" height="80" fill="#e8b48f"/><ellipse cx="300" cy="330" rx="104" ry="122" fill="#f0c4a0"/>',
        '<path d="M190,320 Q190,180 300,186 Q410,180 410,320 Q396,246 300,244 Q204,246 190,320Z" fill="#3a2a22"/>',
        '<circle cx="262" cy="330" r="9" fill="#2b1d17"/><circle cx="338" cy="330" r="9" fill="#2b1d17"/>',
        '<ellipse cx="300" cy="392" rx="26" ry="8" fill="#7a2e2e"><animate attributeName="ry" values="4;16;6;18;4" dur="0.6s" repeatCount="indefinite"/></ellipse>',
        "</g>",
        '<g><animateTransform attributeName="transform" type="rotate" values="-8 490 410;10 490 410;-8 490 410" dur="1.3s" repeatCount="indefinite"/>'
        + _emoji(v["emoji"], 490, 450, 110, 'filter="url(#shadow)"') + "</g>"]


def _reel_snow(v, rng, H):
    defs = '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5c6f8a"/><stop offset="1" stop-color="#cfd9e6"/></linearGradient>'
    body, x = [f'<rect width="{SIZE}" height="{H}" fill="url(#sky)"/>'], 0
    while x < SIZE:
        w, h = rng.randint(60, 110), rng.randint(180, 420)
        body.append(f'<rect x="{x}" y="{H - h}" width="{w}" height="{h}" fill="{rng.choice(["#2f3b52", "#3d4a63", "#27324a"])}"/>'
                    f'<rect x="{x - 4}" y="{H - h - 10}" width="{w + 8}" height="16" rx="8" fill="#ffffff"/>')
        for wy in range(H - h + 26, H - 30, 40):
            for wx in range(x + 12, x + w - 16, 26):
                if rng.random() < 0.5:
                    body.append(f'<rect x="{wx}" y="{wy}" width="12" height="18" fill="#ffd166" opacity="0.85"/>')
        x += w + rng.randint(2, 8)
    body.append(f'<ellipse cx="300" cy="{H + 20}" rx="380" ry="70" fill="#ffffff"/>')
    body.append(_emoji(v["emoji"], 300, 300, 150, 'filter="url(#shadow)"'))
    for _ in range(70):
        fall, r, fx = rng.uniform(2.5, 6.5), rng.uniform(2.5, 7), rng.randint(0, SIZE)
        body.append(f'<circle cx="{fx}" cy="-10" r="{r:.1f}" fill="#ffffff" opacity="{rng.uniform(0.6, 1):.2f}">'
                    f'<animate attributeName="cy" from="-10" to="{H + 10}" dur="{fall:.1f}s" begin="-{rng.uniform(0, fall):.1f}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="cx" values="{fx};{fx + rng.randint(-30, 30)};{fx}" dur="{fall:.1f}s" repeatCount="indefinite"/></circle>')
    return defs, body


def _reel_audio(v, rng, H):
    defs = '<radialGradient id="room" cx="0.5" cy="0.4" r="0.8"><stop offset="0" stop-color="#3a0a0a"/><stop offset="1" stop-color="#050505"/></radialGradient>'
    body = [f'<rect width="{SIZE}" height="{H}" fill="url(#room)"/>', _emoji(v["emoji"], 300, 250, 150, 'filter="url(#glow)"')]
    for i in range(34):
        a, b, c = (rng.randint(12, 150) for _ in range(3))
        x, d = 48 + i * 15, rng.uniform(0.5, 1.1)
        body.append(f'<rect x="{x}" y="{560 - a // 2}" width="9" height="{a}" rx="4.5" fill="#ff3d3d">'
                    f'<animate attributeName="height" values="{a};{b};{c};{a}" dur="{d:.2f}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="y" values="{560 - a // 2};{560 - b // 2};{560 - c // 2};{560 - a // 2}" dur="{d:.2f}s" repeatCount="indefinite"/></rect>')
    return defs, body


def _reel_explainer(v, rng, H):
    defs = '<linearGradient id="clean" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e0f4ff"/><stop offset="1" stop-color="#c8f7dc"/></linearGradient>'
    return defs, [
        f'<rect width="{SIZE}" height="{H}" fill="url(#clean)"/>',
        '<rect x="110" y="120" width="380" height="300" rx="18" fill="#ffffff" filter="url(#shadow)"/>',
        '<rect x="134" y="144" width="332" height="190" rx="8" fill="#bcd9ea"/><circle cx="390" cy="200" r="26" fill="#fff3b0"/>',
        '<polygon points="134,334 230,240 300,300 360,260 466,334" fill="#6a994e"/>',
        '<rect x="134" y="356" width="200" height="12" rx="6" fill="#d7dde5"/><rect x="134" y="380" width="130" height="12" rx="6" fill="#d7dde5"/>',
        '<g><animateTransform attributeName="transform" type="translate" values="-90,40;60,-40;90,60;-90,40" dur="5s" repeatCount="indefinite"/>'
        + _emoji(v["emoji"], 300, 300, 150, 'filter="url(#shadow)"') + "</g>"]


REEL_SCENES = {"talking": _reel_talking, "snow": _reel_snow, "audio": _reel_audio, "explainer": _reel_explainer}


def reel(v, rng, handle):
    """A short looping animation that stands in for a video: a moving scene, captions that change,
    a progress bar. It is an SVG animated with SMIL, so the feed needs no video file."""
    H, scene = REEL_H, v["scene"]
    dur = round(len(v["captions"]) * 1.9, 1)
    defs, body = REEL_SCENES[scene](v, rng, H)
    defs += GLOW + SHADOW + BLUR + ('<linearGradient id="shade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0.55"/>'
                                    '<stop offset="0.2" stop-color="#000" stop-opacity="0"/><stop offset="0.7" stop-color="#000" stop-opacity="0"/>'
                                    '<stop offset="1" stop-color="#000" stop-opacity="0.7"/></linearGradient>')
    body.append(f'<rect width="{SIZE}" height="{H}" fill="url(#shade)"/>')
    if v.get("stamp"):
        body.append(_stamp(v["stamp"], 440, 130, 12, size=40))
    dark = scene == "explainer"
    for i, caption in enumerate(v["captions"]):
        values, times = _keyed(i, len(v["captions"]))
        lines, size = _fit(caption if dark else caption.upper(), 520, 3, (58, 50, 44, 38), CW["impact"])
        y = (430 if scene == "audio" else 560) - (len(lines) - 1) * round(size * 0.56)
        if dark:
            text = _meme(lines, 300, y, size, fill="#111111", stroke="#ffffff")
        else:
            text = _meme(lines, 300, y, size, fill="#fff200" if i % 2 else "#ffffff")
        body.append(f'<g opacity="{1 if i == 0 else 0}"><animate attributeName="opacity" values="{values}" keyTimes="{times}" '
                    f'dur="{dur}s" repeatCount="indefinite"/>{text}</g>')
    body.append('<rect x="18" y="18" width="112" height="40" rx="20" fill="#000000" opacity="0.5"/>'
                '<polygon points="36,28 36,48 52,38" fill="#ffffff"/>'
                + _lines(["Reel"], 62, 46, 22, f'font-family="{SANS}" font-weight="700" fill="#ffffff"', anchor="start"))
    body.append(f'<circle cx="{SIZE - 40}" cy="38" r="22" fill="#000000" opacity="0.5"/>' + _emoji("🔊", SIZE - 40, 46, 22))
    body.append(_lines([f"♫  original audio · {handle}"], 20, H - 52, 19, f'font-family="{SANS}" font-weight="600" fill="#ffffff"', anchor="start"))
    body.append(_lines([f"▶ {v['views']} views"], SIZE - 20, H - 52, 19, f'font-family="{SANS}" font-weight="600" fill="#ffffff"', anchor="end"))
    body.append(f'<rect x="20" y="{H - 30}" width="{SIZE - 40}" height="5" rx="2.5" fill="#ffffff" opacity="0.35"/>'
                f'<rect x="20" y="{H - 30}" width="0" height="5" rx="2.5" fill="#ffffff">'
                f'<animate attributeName="width" from="0" to="{SIZE - 40}" dur="{dur}s" repeatCount="indefinite"/></rect>')
    return _svg([f"<defs>{defs}</defs>"] + body, H)


def render(visual, text, handle, name):
    """The picture of one post. visual is the dict from seed/content.py; text, handle and name are the post's own."""
    style = visual["style"]
    rng = random.Random(f"image-{style}-{text}")
    if style == "quote":
        return quote_card(text)
    if style == "scene":
        return placeholder(visual["kind"], text)
    if style == "official":
        return official(visual, text)
    if style == "outlet":
        return outlet(visual, text)
    if style == "poster":
        return poster(visual, text)
    if style == "alarm":
        return alarm(text, rng)
    if style == "breaking":
        return breaking(visual, rng, name)
    if style == "reel":
        return reel(visual, rng, handle)
    return {"slop": slop, "article": article, "chat": chat, "chart": chart, "fakequote": fakequote, "satire": satire}[style](visual, rng)
