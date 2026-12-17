"""The merged-PRs-per-week chart: grey bars before the surge week, orange after, and the size mix since then.

Text is set in Geist, subset to the characters each SVG uses and embedded, so it looks the same everywhere and
labels can be measured exactly. The desktop chart comes in a light and a dark file, which GitHub picks by its
own theme setting. The phone chart is one file that switches colours with `prefers-color-scheme`, because
GitHub rewrites any `<source>` whose media query mentions the colour scheme and would drop the width test.
"""

import base64
import io
import math
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from functools import cache
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONT_FILE = Path(__file__).resolve().parent / "fonts" / "geist-latin.woff2"
FONT_STACK = 'G,-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif'
WINDOW_WEEKS = 40
RECENT_WEEKS = 4
REGULAR, MEDIUM, BOLD = 400, 500, 600


class Form(StrEnum):
    DESKTOP = "desktop"
    PHONE = "phone"


@dataclass(frozen=True)
class Layout:
    width: int
    title: int
    sub: int
    small: int
    tick: int
    plot_h: int
    gutter: int
    gap: int
    radius: float
    tick_gap: int
    crisp: bool


LAYOUTS = {
    Form.DESKTOP: Layout(820, 20, 14, 12, 12, 250, 66, 8, 2.5, 30, True),
    Form.PHONE: Layout(340, 17, 13, 11, 11, 210, 64, 3, 1.5, 64, False),
}


def oklch(lightness: float, c: float, h: float) -> str:
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    l_ = lightness + 0.3963377774 * a + 0.2158037573 * b
    m_ = lightness - 0.1055613458 * a - 0.0638541728 * b
    s_ = lightness - 0.0894841775 * a - 1.2914855480 * b
    lc, mc, sc = l_ ** 3, m_ ** 3, s_ ** 3
    rgb = (4.0767416621 * lc - 3.3077115913 * mc + 0.2309699292 * sc,
           -1.2684380046 * lc + 2.6097574011 * mc - 0.3413193965 * sc,
           -0.0041960863 * lc - 0.7034186147 * mc + 1.7076147010 * sc)

    def encode(x: float) -> str:
        x = min(max(x, 0), 1)
        x = 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
        return f"{round(x * 255):02x}"

    return "#" + "".join(encode(x) for x in rgb)


# Colours by role. The size mix runs darkest to lightest in light mode and the other way in dark mode, so the
# common sizes (under 100 lines, 100 to 1k) carry the most weight and 5k+ the least.
COLOURS = {
    "light": {
        "page": "#ffffff", "ink": "#1f2328", "muted": "#59636e", "faint": "#818b98", "axis": "#d1d9e0",
        "neutral": "#c9d1d9",
        "accent": oklch(0.60, 0.17, 38),
        "mix0": oklch(0.46, 0.14, 35), "mix1": oklch(0.60, 0.17, 38),
        "mix2": oklch(0.76, 0.10, 42), "mix3": oklch(0.88, 0.05, 45),
    },
    "dark": {
        "page": "#0d1117", "ink": "#f0f6fc", "muted": "#9198a1", "faint": "#768390", "axis": "#30363d",
        "neutral": "#3d444d",
        "accent": oklch(0.72, 0.15, 45),
        "mix0": oklch(0.86, 0.10, 55), "mix1": oklch(0.72, 0.15, 45),
        "mix2": oklch(0.55, 0.12, 40), "mix3": oklch(0.40, 0.07, 38),
    },
}
CURRENT_WEEK_TINT = {"light": 0.22, "dark": 0.6}


@cache
def font_at(weight: int) -> TTFont:
    return instancer.instantiateVariableFont(TTFont(FONT_FILE), {"wght": weight})


def text_width(text: str, size: float, weight: int = REGULAR) -> float:
    """Advance width with tabular digits, as the SVG sets them."""
    font = font_at(weight)
    cmap, advances, em = font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm
    total = 0
    for ch in text:
        glyph = cmap.get(ord("0") if ch.isdigit() else ord(ch))
        total += advances[glyph][0] if glyph else em / 2
    return total / em * size


def font_face(texts: list[str]) -> str:
    """Geist is variable, so one subset file serves every weight. The font's timestamp stays as shipped, so an
    unchanged chart writes the same bytes and the daily job has nothing to commit."""
    font = TTFont(FONT_FILE, recalcTimestamp=False)
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["tnum", "kern", "liga"]
    subsetter = subset.Subsetter(options)
    subsetter.populate(text="".join(sorted(set("".join(texts)) | set("0123456789"))))
    subsetter.subset(font)
    buffer = io.BytesIO()
    font.save(buffer)
    data = base64.b64encode(buffer.getvalue()).decode()
    return f'@font-face{{font-family:G;font-weight:100 900;src:url(data:font/woff2;base64,{data}) format("woff2")}}'


def wrap(text: str, size: float, weight: int, width: float) -> list[str]:
    rows: list[str] = []
    for word in text.split():
        if rows and text_width(f"{rows[-1]} {word}", size, weight) <= width:
            rows[-1] += f" {word}"
        else:
            rows.append(word)
    return rows


def bar_top_path(x: float, y: float, w: float, h: float, r: float) -> str:
    """A column with only its top corners rounded."""
    r = min(r, w / 2, h)
    return (f"M{x:g} {y + h:g}V{y + r:g}A{r:g} {r:g} 0 0 1 {x + r:g} {y:g}H{x + w - r:g}"
            f"A{r:g} {r:g} 0 0 1 {x + w:g} {y + r:g}V{y + h:g}Z")


def short_date(day: date) -> str:
    return f"{day:%b} {day.day}"


def band_name(key: str, label: str) -> str:
    return "under 100 lines" if key == "s" else f"{label} lines"


class Svg:
    """Colours are roles. A themed SVG writes them as attributes; an adaptive one (theme None) as classes,
    with a light and a dark rule set chosen by `prefers-color-scheme`."""

    def __init__(self, width: int, theme: str | None, label: str):
        self.width, self.theme, self.label = width, theme, label
        self.parts: list[str] = []
        self.texts: list[str] = []

    def paint(self, fill: str | None = None, stroke: str | None = None, current: bool = False) -> str:
        if self.theme:
            colours = COLOURS[self.theme]
            attrs = [f'fill="{colours[fill]}"' if fill else 'fill="none"']
            if stroke:
                attrs.append(f'stroke="{colours[stroke]}"')
            if current:
                attrs.append(f'fill-opacity="{CURRENT_WEEK_TINT[self.theme]}"')
            return " ".join(attrs)
        classes = [f"f-{fill}" if fill else ""] + ([f"s-{stroke}"] if stroke else []) + (["cur"] if current else [])
        return f'class="{" ".join(c for c in classes if c)}"' + ("" if fill else ' fill="none"')

    def text(self, x: float, y: float, s: str, size: float, colour: str = "ink", weight: int = REGULAR,
             anchor: str = "start", halo: bool = False) -> None:
        """A halo is a page-coloured outline that keeps a label readable where it overlaps a bar."""
        self.texts.append(s)
        paint = self.paint(colour, "page" if halo else None)
        outline = ' stroke-width="4" stroke-linejoin="round" paint-order="stroke"' if halo else ""
        self.parts.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" {paint}{outline}'
                          f' text-anchor="{anchor}">{escape(s)}</text>')

    def rect(self, x: float, y: float, w: float, h: float, colour: str, rx: float = 0) -> None:
        r = f' rx="{rx:g}"' if rx else ""
        self.parts.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" {self.paint(colour)}{r}/>')

    def line(self, x1: float, y1: float, x2: float, y2: float, colour: str, width: float = 1, dash: str = "",
             crisp: bool = True) -> None:
        d = f' stroke-dasharray="{dash}"' if dash else ""
        c = ' shape-rendering="crispEdges"' if crisp else ""
        self.parts.append(f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" {self.paint(stroke=colour)}'
                          f' stroke-width="{width:g}"{d}{c}/>')

    def path(self, d: str, fill: str | None, stroke: str | None = None, current: bool = False) -> None:
        width = ' stroke-width="1"' if stroke else ""
        self.parts.append(f'<path d="{d}" {self.paint(fill, stroke, current)}{width}/>')

    def style(self) -> str:
        css = font_face(self.texts) + (
            f"text{{font-family:{FONT_STACK};font-feature-settings:'tnum' 1;font-variant-numeric:tabular-nums}}")
        if self.theme:
            return css

        def rules(theme: str) -> str:
            return ("".join(f".f-{role}{{fill:{hex_}}}.s-{role}{{stroke:{hex_}}}"
                            for role, hex_ in COLOURS[theme].items())
                    + f".cur{{fill-opacity:{CURRENT_WEEK_TINT[theme]}}}")

        return css + rules("light") + f"@media (prefers-color-scheme: dark){{{rules('dark')}}}"

    def render(self, height: float) -> str:
        h = math.ceil(height)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {h}" width="{self.width}"'
                f' height="{h}" role="img" aria-label="{escape(self.label)}"><style>{self.style()}</style>'
                + "".join(self.parts) + "</svg>\n")


@dataclass(frozen=True)
class Week:
    start: date
    prs: int


class WeeklyPrs:
    """The numbers the chart and the README show, from stats.json."""

    def __init__(self, stats: dict):
        self.generated = date.fromisoformat(stats["generated"])
        self.surge = date.fromisoformat(stats["surge_week"])
        every = [Week(date.fromisoformat(key), prs) for key, prs in sorted(stats["weeks"].items())]
        self.weeks = every[-WINDOW_WEEKS:]
        self.current = every[-1]
        baseline_start = self.surge - timedelta(weeks=stats["baseline_weeks"])
        baseline = [w.prs for w in every if baseline_start <= w.start < self.surge]
        recent = [w.prs for w in every[-1 - RECENT_WEEKS:-1]]
        self.before = round(sum(baseline) / len(baseline))
        self.recent = round(sum(recent) / len(recent))
        self.baseline_weeks = len(baseline)
        self.days_in = (self.generated - self.current.start).days + 1
        self.peak = max(self.weeks, key=lambda w: w.prs)
        since = stats["since_surge"]
        self.since_prs, self.median = since["prs"], since["median"]
        self.bands = [(band["key"], band["label"], since["sizes"][band["key"]]) for band in stats["size_bands"]]

    @property
    def multiple(self) -> int | None:
        return round(self.recent / self.before) if self.before else None

    @property
    def headline(self) -> str:
        if self.multiple is None:
            return f"My merged PRs a week went from {self.before} to {self.recent} after I built my agent workflow"
        return f"My merged PRs a week grew {self.multiple}x after I built my agent workflow"

    @property
    def since(self) -> str:
        """The surge week's date, with its year once the stats are from a later year."""
        day = short_date(self.surge)
        return day if self.surge.year == self.generated.year else f"{day}, {self.surge.year}"

    @property
    def surge_index(self) -> int | None:
        return next((i for i, w in enumerate(self.weeks) if w.start == self.surge), None)

    def span(self) -> str:
        first, last = self.weeks[0].start, self.generated
        if first.year == last.year:
            return f"{short_date(first)} to {short_date(last)}, {last.year}"
        return f"{short_date(first)}, {first.year} to {short_date(last)}, {last.year}"

    def shares(self) -> list[tuple[str, str, int]]:
        total = sum(count for _, _, count in self.bands) or 1
        return [(key, label, round(count / total * 100)) for key, label, count in self.bands]

    def footnote(self) -> str:
        ratio = f"{self.multiple}x = " if self.multiple is not None else ""
        return (f"{ratio}{self.recent} a week (average of the last {RECENT_WEEKS} full weeks) vs {self.before} a week "
                f"(the {self.baseline_weeks} weeks before {self.since}). Week of "
                f"{short_date(self.current.start)} is in progress: {self.days_in} of 7 days.")

    def alt(self) -> str:
        mix = ", ".join(f"{share}% {band_name(key, label)}" for key, label, share in self.shares())
        ratio = f", {self.multiple} times as many" if self.multiple is not None else ""
        return (f"Merged PRs per week, {self.span()}. About {self.before} a week in the {self.baseline_weeks} weeks "
                f"before {self.since}, when I started building my agent workflow, and about "
                f"{self.recent} a week over the last {RECENT_WEEKS} full weeks{ratio}. Busiest week: {self.peak.prs} "
                f"in the week of {short_date(self.peak.start)}. This week so far: {self.current.prs} in "
                f"{self.days_in} of 7 days. Since {self.since}: {self.since_prs:,} PRs, median "
                f"{self.median:,} lines; {mix}.")


def header(svg: Svg, layout: Layout, headline: str, sub: str) -> float:
    y = 0.0
    for row in wrap(headline, layout.title, BOLD, layout.width):
        y += layout.title
        svg.text(0, y, row, layout.title, weight=BOLD)
        y += layout.title * 0.3
    y += 4
    for row in wrap(sub, layout.sub, REGULAR, layout.width):
        y += layout.sub
        svg.text(0, y, row, layout.sub, "muted")
        y += layout.sub * 0.45
    return y


def date_ticks(data: WeeklyPrs, form: Form, pitch: float, bar: float, right_label_left: float,
               size: float) -> list[tuple[float, str, str]]:
    """First week, the surge week and (on desktop) one more, dropping any that would touch a neighbour."""
    n, si = len(data.weeks), data.surge_index
    picks = [0] + ([si] if si else []) + ([si + 9] if si is not None and form == Form.DESKTOP else [])
    if si is None and form == Form.DESKTOP:
        picks.append(n // 2)
    ticks, taken = [], 0.0
    for i in picks:
        if i >= n:
            continue
        label = short_date(data.weeks[i].start)
        w = text_width(label, size)
        x, anchor = (0, "start") if i == 0 else (i * pitch + bar / 2, "middle")
        left = x if anchor == "start" else x - w / 2
        if ticks and left < taken + 16 or left + w > right_label_left - 16:
            continue
        ticks.append((x, label, anchor))
        taken = left + w
    return ticks


def draw(data: WeeklyPrs, theme: str | None, form: Form) -> str:
    layout = LAYOUTS[form]
    svg = Svg(layout.width, theme, data.alt())
    crisp = layout.crisp
    top = header(svg, layout, data.headline, f"Merged PRs by week, {data.span()}") + 44
    plot_h = layout.plot_h
    base = top + plot_h
    k = plot_h / max(data.peak.prs, 1)
    n = len(data.weeks)
    level_size = layout.small + 1
    recent_label = f"about {data.recent:,}"
    # the recent level's label starts 10px past the last bar's right edge, in the gutter; widen the gutter
    # when a longer number would run past the edge
    gutter = max(layout.gutter, math.ceil(text_width(recent_label, level_size, MEDIUM)) + 11 - layout.gap)
    inner = layout.width - gutter
    pitch = math.floor(inner / n) if crisp else inner / n
    gap = layout.gap
    bar = pitch - gap
    si = data.surge_index

    def height(prs: int) -> float:
        return round(prs * k) if crisp else prs * k

    for i, week in enumerate(data.weeks):
        x = i * pitch
        h = height(week.prs)
        is_current = week is data.weeks[-1]
        after = week.start >= data.surge
        if h < 1:
            svg.rect(x, base - 1, bar, 1, "accent" if is_current else "neutral")
        elif is_current:
            svg.path(bar_top_path(x + 0.5, base - h + 0.5, bar - 1, h - 0.5, layout.radius), "accent", "accent",
                     current=True)
        else:
            svg.path(bar_top_path(x, base - h, bar, h, layout.radius), "accent" if after else "neutral")
    svg.line(0, base + 0.5, layout.width, base + 0.5, "axis")

    if si:
        fx = si * pitch - gap / 2 + 0.5
        svg.line(fx, top - 30, fx, base, "faint", dash="2 3")
        note = "started building my agent workflow" if crisp else "built agent workflow"
        svg.text(fx + 6.5, top - 20, f"{short_date(data.surge)}: {note}", layout.small, "muted", MEDIUM)
    if si is not None and si >= data.baseline_weeks:
        tallest_before = max(w.prs for w in data.weeks[:si])
        svg.text(0, base - tallest_before * k - 9, f"about {data.before:,} a week", level_size, "muted", MEDIUM)

    # the recent level: a solid rule over the last full weeks, dotted out to its label in the gutter
    a0 = (n - 1 - RECENT_WEEKS) * pitch
    a1 = (n - 2) * pitch + bar
    ay = round(base - data.recent * k) + 0.5 if crisp else base - data.recent * k
    svg.line(a0, ay, a1, ay, "ink", 1.5 if crisp else 1.2, crisp=False)
    end = n * pitch - gap
    svg.line(a1 + 2, ay, end + 6, ay, "faint", dash="1 3", crisp=False)
    svg.text(end + 10, ay - 2, recent_label, level_size, "muted", MEDIUM)
    svg.text(end + 10, ay - 2 + level_size * 1.2, "a week", level_size, "muted", MEDIUM)

    def value_label(i: int) -> None:
        week = data.weeks[i]
        x, y = i * pitch + bar / 2, base - week.prs * k - 7
        svg.text(x, y, f"{week.prs:,}", level_size, weight=BOLD, anchor="middle", halo=True)

    peak = data.weeks.index(data.peak)
    under_recent_rule = peak >= n - 1 - RECENT_WEEKS and abs(data.peak.prs - data.recent) * k < level_size + 8
    if peak != n - 1 and not under_recent_rule:
        value_label(peak)
    value_label(n - 1)

    y = base + layout.tick + 9
    so_far = "this week, so far"
    so_far_right = (n - 1) * pitch + bar / 2 + layout.tick_gap
    svg.text(so_far_right, y, so_far, layout.tick, "muted", MEDIUM, "end")
    for x, label, anchor in date_ticks(data, form, pitch, bar, so_far_right - text_width(so_far, layout.tick, MEDIUM),
                                       layout.tick):
        svg.text(x, y, label, layout.tick, "faint", anchor=anchor)

    y += 34
    svg.text(0, y, f"Since {data.since}: {data.since_prs:,} PRs, median {data.median:,} lines",
             layout.sub, weight=BOLD)
    y = size_strip(svg, layout, data, y + 12) + 24
    for row in wrap(data.footnote(), layout.small, REGULAR, layout.width):
        svg.text(0, y, row, layout.small, "faint")
        y += layout.small * 1.45
    return svg.render(y)


def size_strip(svg: Svg, layout: Layout, data: WeeklyPrs, y: float) -> float:
    """One bar split by PR size since the surge, labelled under it on desktop and in a two-column key on phones."""
    total = sum(count for _, _, count in data.bands) or 1
    shares = data.shares()
    x, segments = 0.0, []
    for _, _, count in data.bands:
        w = count / total * layout.width
        segments.append((x, w))
        x += w
    strip_h = 10
    for j, (x, w) in enumerate(segments):
        if w <= 0:
            continue
        g = 2 if j < len(segments) - 1 else 0
        x0, x1 = (round(x), round(x + w) - g) if layout.crisp else (x, x + w - g)
        svg.rect(x0, y, max(x1 - x0, 1), strip_h, f"mix{j}")
    y += strip_h + layout.small + 8
    if layout.crisp:
        taken = -math.inf
        for (key, label, share), (x, _) in zip(shares, segments, strict=True):
            pct, name = f"{share}%", label + (" lines" if key == "s" else "")
            pct_w = text_width(pct, layout.small, BOLD) + 4
            w = pct_w + text_width(name, layout.small)
            lx = min(max(round(x), taken + 12), layout.width - w)
            svg.text(lx, y, pct, layout.small, weight=BOLD)
            svg.text(lx + pct_w, y, name, layout.small, "muted")
            taken = lx + w
        return y
    for j, (key, label, share) in enumerate(shares):
        cx, ry = (0 if j % 2 == 0 else layout.width / 2), y + (j // 2) * (layout.small + 8)
        pct = f"{share}%"
        name = "Under 100 lines" if key == "s" else label
        svg.rect(cx, ry - 8, 8, 8, f"mix{j}", rx=1.5)
        svg.text(cx + 13, ry, pct, layout.small, weight=BOLD)
        svg.text(cx + 13 + text_width(pct, layout.small, BOLD) + 4, ry, name, layout.small, "muted")
    return y + layout.small + 8
