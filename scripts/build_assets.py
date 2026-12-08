"""Builds the README's SVGs in the luiz-data.com identity.

Tokens are copied from Portfolio-site/src/app/globals.css (:root). Text stays live <text> with the
fonts embedded as subsetted woff2, because GitHub serves the SVGs as <img> and nothing external loads.

    python3 -m venv .venv && .venv/bin/pip install fonttools brotli
    .venv/bin/python scripts/build_assets.py
"""
import base64
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets"

C = dict(
    cream="#F2E7D1", cream2="#E9DCC0", line="#D8CCB2", green="#1F4224", green2="#2D5D33",
    green_deep="#183519", ink="#141A15", muted="#4A5A4D", terra="#A3472B", terra_on_green="#E8A88F",
    cream_muted="#D2CEB7", code_str="#B9D9B0", code_ident="#E6DCC4", code_dim="#9FC0A3",
    code_gutter="#8DB493", ball_hi="#F6C4AC", ball_lo="#C0603F", ball_line="#5E2817",
)

# key: (file, family, weight)
FACES = {
    "display": ("Archivo-Black-Expanded.ttf", "Archivo", 900),
    "body": ("InterTight-Regular.ttf", "Inter Tight", 400),
    "semi": ("InterTight-SemiBold.ttf", "Inter Tight", 600),
    "bold": ("InterTight-Bold.ttf", "Inter Tight", 700),
    "mono": ("JetBrainsMono-Regular.ttf", "JetBrains Mono", 400),
    "monob": ("JetBrainsMono-Bold.ttf", "JetBrains Mono", 700),
}
_fonts = {k: TTFont(FONTS / f) for k, (f, _, _) in FACES.items()}


def width(text, face, size):
    f = _fonts[face]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(ch), cmap[ord("?")])][0] for ch in text) * size / upm


def wrap(text, face, size, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and width(trial, face, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


class Svg:
    """Collects elements and the characters each face draws, then embeds only those glyphs."""

    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.body, self.css, self.used = [], [], {}

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, face, size, fill, cls="", anchor="start", extra=""):
        self.used.setdefault(face, set()).update(s)
        fam, wt = FACES[face][1], FACES[face][2]
        c = f' class="{cls}"' if cls else ""
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}"{c}{a} fill="{fill}" font-family="{fam}" font-weight="{wt}" '
            f'font-size="{size}"{extra}>{escape(s)}</text>'
        )

    def _font_css(self):
        out = []
        for face, chars in self.used.items():
            file, fam, wt = FACES[face]
            f = TTFont(FONTS / file)
            opts = subset.Options()
            opts.flavor, opts.layout_features, opts.name_IDs = "woff2", ["kern", "liga"], []
            sub = subset.Subsetter(opts)
            sub.populate(text="".join(chars))
            sub.subset(f)
            buf = io.BytesIO()
            f.flavor = "woff2"
            f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(
                f"@font-face{{font-family:'{fam}';font-weight:{wt};"
                f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
            )
        return "".join(out)

    def save(self, name):
        css = self._font_css() + "".join(self.css)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t">'
            f"<title id=\"t\">{escape(self.label)}</title><style>{css}</style>"
            + "".join(self.body) + "</svg>"
        )
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"{name}: {len(svg.encode()) / 1024:.1f} KB")


# Same reduced-motion rule as the site: everything that moves stops, the end state shows.
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"

# ---------------------------------------------------------------- hero

OLIST = '''# a pessoa é o customer_unique_id, não o customer_id
pedidos_a_mais = (len(pedidos)
    - pedidos["customer_unique_id"].nunique())

# por pessoa: quantas fizeram mais de um pedido
pedidos_por_pessoa = (pedidos
    .groupby("customer_unique_id")["order_id"]
    .nunique())

print(f"pessoas com mais de um pedido: "
      f"{(pedidos_por_pessoa > 1).mean():.2%}")'''

KEYWORDS = re.compile(r"^(import|as|print)$")


def tokens(line):
    # The hero editor's tokenizer (hero-editor.tsx): strings and numbers, keywords, identifiers, the rest.
    for t in re.findall(r'"[^"]*"?|\d+(?:\.\d+)?|[A-Za-z_]+|\s+|.', line):
        if t[0] == '"' or t[0].isdigit():
            yield t, "mono", C["code_str"]
        elif KEYWORDS.match(t):
            yield t, "monob", C["cream"]
        elif re.match(r"^[A-Za-z_]+$", t):
            yield t, "mono", C["code_ident"]
        else:
            yield t, "mono", C["cream"]


def hero():
    s = Svg(1200, 640, "Luiz Trajano. Data analyst in Porto. I clean, analyze and present data with SQL, "
            "Python, Excel, A/B testing and Tableau. 14 TripleTen sprints, Portuguese and English, "
            "10 public projects. Beside it, a code editor types a Python cell from the Olist project.")
    s.add(f'<rect width="1200" height="640" fill="{C["cream"]}"/>')
    x, col = 56, 500

    badge = "Open to roles and freelance work"
    bw = width(badge, "semi", 17) + 32
    s.add(f'<rect x="{x}" y="56" width="{bw:.1f}" height="38" fill="{C["terra"]}"/>')
    s.text(x + 16, 81, badge, "semi", 17, C["cream"])

    size = 104
    while width("Trajano", "display", size) > col:
        size -= 2
    s.text(x - 3, 108 + size * 0.78, "Luiz", "display", size, C["green"], extra=' letter-spacing="-2"')
    s.text(x - 3, 108 + size * 1.64, "Trajano", "display", size, C["green"], extra=' letter-spacing="-2"')

    y = 108 + size * 1.64 + 58
    s.text(x, y, "Data analyst in Porto.", "bold", 24, C["ink"])
    for line in wrap("I clean, analyze and present data with SQL, Python, Excel, A/B testing and Tableau.",
                     "body", 24, col):
        y += 32
        s.text(x, y, line, "body", 24, C["ink"])

    # stats row: hairline on top, 1 : 1.5 : 1 columns with hairline dividers, as in the site's <dl>
    top = 532
    s.add(f'<path d="M{x} {top}H{x + col}" stroke="{C["line"]}" stroke-width="1.5"/>')
    stats = [("14", "TripleTen sprints"), ("PT and EN", "native and fluent"), ("10", "public projects")]
    cx = x
    for i, (v, lab) in enumerate(stats):
        w = col * (1.5 if i == 1 else 1) / 3.5
        pad = 16 if i else 0
        if i:
            s.add(f'<path d="M{cx:.1f} {top + 18}V{top + 82}" stroke="{C["line"]}" stroke-width="1.5"/>')
        s.text(cx + pad, top + 50, v, "display", 26, C["green"])
        s.text(cx + pad, top + 76, lab, "body", 15, C["muted"])
        cx += w

    # editor: green box, hard terracotta shadow, tabs, the olist cell typing line by line
    ex, ey, ew, eh, sh = 610, 56, 534, 520, 14
    s.add(f'<rect x="{ex + sh}" y="{ey + sh}" width="{ew}" height="{eh}" fill="{C["terra"]}"/>')
    s.add(f'<rect x="{ex}" y="{ey}" width="{ew}" height="{eh}" fill="{C["green"]}"/>')
    s.add(f'<rect x="{ex}" y="{ey}" width="{ew}" height="50" fill="{C["green_deep"]}"/>')
    tx = ex
    for i, tab in enumerate(["olist.py", "queries.sql", "findings.xlsx"]):
        tw = width(tab, "monob", 14) + 40
        if i == 0:
            s.add(f'<rect x="{tx}" y="{ey}" width="{tw:.1f}" height="50" fill="{C["green"]}"/>')
            s.add(f'<rect x="{tx}" y="{ey + 47}" width="{tw:.1f}" height="3" fill="{C["cream"]}"/>')
        s.text(tx + 20, ey + 30, tab, "monob", 14, C["cream"] if i == 0 else C["code_dim"])
        tx += tw

    size, lh, gx, cx0 = 14, 25, ex + 24, ex + 62
    delay, speed = 0.5, 0.022
    y = ey + 50 + 34
    for n, line in enumerate(OLIST.split("\n"), 1):
        s.text(gx + 18, y, str(n), "mono", size, C["code_gutter"], anchor="end")
        if line.strip():
            dur = len(line) * speed
            parts, px = [], cx0
            for t, face, fill in tokens(line):
                if t.strip():
                    s.used.setdefault(face, set()).update(t)
                    parts.append(
                        f'<tspan x="{px:.1f}" fill="{fill}" font-family="{FACES[face][1]}" '
                        f'font-weight="{FACES[face][2]}">{escape(t)}</tspan>'
                    )
                px += width(t, face, size)
            s.add(
                f'<text y="{y}" font-size="{size}" class="type" xml:space="preserve" '
                f'style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s;'
                f'animation-timing-function:steps({len(line)})">{"".join(parts)}</text>'
            )
            delay += dur + 0.08
        y += lh
    ry = ey + eh - 54
    s.add(f'<g class="result" style="animation-delay:{delay + 0.2:.2f}s">'
          f'<rect x="{ex}" y="{ry}" width="{ew}" height="54" fill="{C["green2"]}"/>')
    s.text(ex + 24, ry + 33, "result", "mono", 14, C["code_str"])
    s.text(ex + 24 + width("result", "mono", 14) + 14, ry + 33,
           "people with more than one order: 3.12%", "monob", 14, C["cream"])
    s.add("</g>")
    s.css.append(
        ".type{animation-name:type;animation-fill-mode:both}"
        "@keyframes type{from{clip-path:inset(-6px 100% -6px 0)}to{clip-path:inset(-6px -24px -6px 0)}}"
        ".result{animation:show .3s cubic-bezier(.23,1,.32,1) both}"
        "@keyframes show{from{opacity:0}}" + REDUCED
    )
    s.save("hero.svg")


# ---------------------------------------------------------------- project cards

CARDS = [
    ("sprint-14", "Sprint 14, final project", "Customer repurchase at Olist", "75.63%",
     "of ratings land between 1 and 3 when the first delivery is late", True, "Python, SciPy, Tableau"),
    ("sprint-14-parte-2", "Sprint 14, part 2", "A/B test and SQL", "55.64%",
     "reached the product page in group B, against 64.77% in group A", True, "Python, SciPy, PostgreSQL"),
    ("sprint-13", "Sprint 13", "Gym churn and customer segments", "52.6%",
     "of low-engagement customers left within the month, against 2.2% on annual contracts", True,
     "scikit-learn, pandas"),
    ("sprint-12", "Sprint 12", "Trending YouTube dashboard", "27.9%",
     "of all trending video-days belong to Entertainment", False, "Tableau, pandas"),
    ("sprint-11", "Sprint 11", "Sales funnel and A/A/B test", "45.51%",
     "of users go from the first event to payment", False, "Python, SciPy, Plotly"),
    ("sprint-9", "Sprint 9", "Business decisions (A/B)", "+16.0%",
     "conversion for group B, with no one-off event behind it", False, "pandas, SciPy"),
]


def card(slug, eyebrow, title, fig, label, bad, tools):
    W, H, p = 410, 300, 26
    s = Svg(W, H, f"{title}. {fig} {label}. {tools}. Opens the case study on luiz-data.com.")
    s.add(f'<rect width="{W}" height="{H}" fill="{C["cream"]}"/>')
    s.text(p, 44, eyebrow, "semi", 14, C["muted"])
    y = 78
    for line in wrap(title, "display", 21, W - 2 * p):
        s.text(p, y, line, "display", 21, C["green"])
        y += 26
    s.text(p - 2, 174, fig, "display", 50, C["terra"] if bad else C["green"])
    y = 204
    for line in wrap(label, "body", 16, W - 2 * p)[:2]:
        s.text(p, y, line, "body", 16, C["ink"])
        y += 22
    s.add(f'<path d="M{p} 246H{W - p}" stroke="{C["line"]}" stroke-width="1.5"/>')
    s.text(p, 274, tools, "body", 14, C["muted"])
    cta = "Case study"
    s.text(W - p - 22, 274, cta, "semi", 15, C["green"], anchor="end")
    s.add(f'<path d="M{W - p - 16} 269h14M{W - p - 7} 263l6 6-6 6" fill="none" stroke="{C["green"]}" '
          f'stroke-width="2.2" stroke-linecap="square"/>')
    s.save(f"card-{slug}.svg")


# ---------------------------------------------------------------- how I work

STEPS = [
    ("Question", "what decides it?"), ("Data", "clean, join, check"), ("SQL + Python", "cohorts and funnels"),
    ("Test", "p-value, power, Holm"), ("Dashboard", "Tableau, Streamlit"), ("Decision", "what to do next"),
]


def workflow():
    W, H = 1200, 210
    s = Svg(W, H, "How I work: question, data, SQL and Python, statistical test, dashboard, decision.")
    s.add(f'<rect width="{W}" height="{H}" fill="{C["cream"]}"/>')
    x0, span, track = 150, 900, 70
    step = span / 5
    s.add(f'<path d="M{x0} {track}H{x0 + span}" stroke="{C["green"]}" stroke-width="3"/>')
    for i, (name, sub) in enumerate(STEPS):
        x = x0 + i * step
        s.add(f'<rect x="{x - 9:.1f}" y="{track - 9}" width="18" height="18" fill="{C["green"]}" '
              f'class="node" style="animation-delay:{i * 1.2:.1f}s"/>')
        s.text(x, 132, name, "bold", 26, C["ink"], anchor="middle")
        s.text(x, 162, sub, "body", 17, C["muted"], anchor="middle")
    # loops are capped (WCAG 2.2.2: an <img> has no pause button)
    # the terracotta point travels the line at constant speed, so it meets node i at 1.2 s * i and lights it
    s.add(f'<rect x="-7" y="{track - 7}" width="14" height="14" fill="{C["terra"]}" class="pkt"/>')
    s.css.append(
        f".pkt{{animation:run 7.2s linear 2 forwards}}"
        f"@keyframes run{{0%{{transform:translateX({x0}px)}}83.3%,100%{{transform:translateX({x0 + span}px)}}}}"
        f".node{{animation:hit 7.2s linear 2}}"
        f"@keyframes hit{{0%,4%{{fill:{C['terra']}}}12%,100%{{fill:{C['green']}}}}}" + REDUCED
        + f"@media (prefers-reduced-motion:reduce){{.pkt{{transform:translateX({x0 + span}px)}}}}"
    )
    s.save("workflow.svg")


# ---------------------------------------------------------------- footer

def footer():
    W, H = 1200, 540
    s = Svg(W, H, "Got data to analyze? A role or a freelance project, I reply by email. "
            "LUIZ in giant letters with a basketball over the U.")
    s.add(f'<rect width="{W}" height="{H}" fill="{C["green"]}"/>')
    s.text(56, 92, "Got data to analyze?", "display", 34, C["cream"])
    s.text(56, 128, "A role or a freelance project, I reply by email.", "body", 20, C["cream_muted"])
    word, span = "LUIZ", 1088
    size = span / width(word, "display", 1)
    base = H - 40
    s.text(56, base, word, "display", round(size, 1), C["cream"])
    # ball over the U: same gradient, seams and hop as the site's footer ball
    u = 56 + width("L", "display", size) + width("U", "display", size) / 2
    cap = size * 0.72  # Archivo cap height, measured
    r = cap * 0.15  # the site's ball is about 0.15 of the cap height
    cy = base - cap - r - 4
    s.add(
        f'<defs><radialGradient id="ball" cx=".35" cy=".3" r=".75">'
        f'<stop offset="0" stop-color="{C["ball_hi"]}"/><stop offset=".55" stop-color="{C["terra_on_green"]}"/>'
        f'<stop offset="1" stop-color="{C["ball_lo"]}"/></radialGradient></defs>'
        f'<g class="ball" transform="translate({u:.1f} {cy:.1f})"><g class="hop">'
        f'<circle r="{r:.1f}" fill="url(#ball)" stroke="{C["ball_line"]}" stroke-width="2.5"/>'
        f'<g transform="scale({r / 32:.3f}) translate(-32 -32)"><path d="M2 32h60M32 2v60M10 10c12 10 12 34 0 44'
        f'M54 10c-12 10-12 34 0 44" fill="none" stroke="{C["ball_line"]}" stroke-width="2.5"/></g></g></g>'
    )
    hop = cap * 0.2
    s.css.append(
        ".hop{transform-box:fill-box;transform-origin:50% 100%;"
        "animation:hop 5s cubic-bezier(.33,0,.67,1) 1.5s 3}"
        f"@keyframes hop{{0%,82%{{transform:translateY(0)}}90%{{transform:translateY(-{hop:.0f}px)}}"
        "98%{transform:translateY(0)}99%{transform:translateY(0) scaleY(.82)}100%{transform:translateY(0)}}"
        + REDUCED
    )
    s.save("footer.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    hero()
    for c in CARDS:
        card(*c)
    workflow()
    footer()
