import math
from dataclasses import dataclass
from enum import StrEnum
from html import escape

from charting import Anchor, Size, Theme
from geist import FAMILY, Weight, font_face, text_width, wrap
from weekly import RECENT_WEEKS, WeeklyPrs, short_date

FONT_STACK = f'{FAMILY},-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif'
SO_FAR = "this week, so far"
STRIP_HEIGHT = 10
TICK_SPACING = 16
SECOND_TICK_AFTER_SURGE = 9


class Form(StrEnum):
    DESKTOP = "desktop"
    PHONE = "phone"


class Role(StrEnum):
    PAGE = "page"
    INK = "ink"
    MUTED = "muted"
    FAINT = "faint"
    AXIS = "axis"
    NEUTRAL = "neutral"
    ACCENT = "accent"


type Paint = Role | Size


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
    so_far_offset: int
    surge_note: str
    crisp: bool

    @property
    def level(self) -> int:
        return self.small + 1


LAYOUTS = {
    Form.DESKTOP: Layout(820, 20, 14, 12, 12, 250, 66, 8, 2.5, 30, "started building my agent workflow", True),
    Form.PHONE: Layout(340, 17, 13, 11, 11, 210, 64, 3, 1.5, 64, "built agent workflow", False),
}


def oklch(lightness: float, chroma: float, hue: float) -> str:
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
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


COLOURS = {
    Theme.LIGHT: {
        Role.PAGE: "#ffffff", Role.INK: "#1f2328", Role.MUTED: "#59636e", Role.FAINT: "#818b98",
        Role.AXIS: "#d1d9e0", Role.NEUTRAL: "#c9d1d9", Role.ACCENT: oklch(0.60, 0.17, 38),
        Size.S: oklch(0.46, 0.14, 35), Size.M: oklch(0.60, 0.17, 38),
        Size.L: oklch(0.76, 0.10, 42), Size.XL: oklch(0.88, 0.05, 45),
    },
    Theme.DARK: {
        Role.PAGE: "#0d1117", Role.INK: "#f0f6fc", Role.MUTED: "#9198a1", Role.FAINT: "#768390",
        Role.AXIS: "#30363d", Role.NEUTRAL: "#3d444d", Role.ACCENT: oklch(0.72, 0.15, 45),
        Size.S: oklch(0.86, 0.10, 55), Size.M: oklch(0.72, 0.15, 45),
        Size.L: oklch(0.55, 0.12, 40), Size.XL: oklch(0.40, 0.07, 38),
    },
}
CURRENT_WEEK_TINT = {Theme.LIGHT: 0.22, Theme.DARK: 0.6}


def class_token(paint: Paint) -> str:
    return f"size-{paint}" if isinstance(paint, Size) else str(paint)


def bar_top_path(x: float, y: float, w: float, h: float, r: float) -> str:
    r = min(r, w / 2, h)
    return (f"M{x:g} {y + h:g}V{y + r:g}A{r:g} {r:g} 0 0 1 {x + r:g} {y:g}H{x + w - r:g}"
            f"A{r:g} {r:g} 0 0 1 {x + w:g} {y + r:g}V{y + h:g}Z")


class Svg:
    def __init__(self, width: int, theme: Theme | None, label: str):
        self.width, self.theme, self.label = width, theme, label
        self.parts: list[str] = []
        self.texts: list[str] = []

    def paint(self, fill: Paint | None = None, stroke: Paint | None = None, current: bool = False) -> str:
        if self.theme:
            colours = COLOURS[self.theme]
            attrs = [f'fill="{colours[fill]}"' if fill else 'fill="none"']
            if stroke:
                attrs.append(f'stroke="{colours[stroke]}"')
            if current:
                attrs.append(f'fill-opacity="{CURRENT_WEEK_TINT[self.theme]}"')
            return " ".join(attrs)
        classes = (([f"f-{class_token(fill)}"] if fill else []) + ([f"s-{class_token(stroke)}"] if stroke else [])
                   + (["cur"] if current else []))
        return f'class="{" ".join(classes)}"' + ("" if fill else ' fill="none"')

    def text(self, x: float, y: float, s: str, size: float, colour: Role = Role.INK,
             weight: Weight = Weight.REGULAR, anchor: Anchor = Anchor.START, halo: bool = False) -> None:
        self.texts.append(s)
        paint = self.paint(colour, Role.PAGE if halo else None)
        outline = ' stroke-width="4" stroke-linejoin="round" paint-order="stroke"' if halo else ""
        self.parts.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" {paint}{outline}'
                          f' text-anchor="{anchor}">{escape(s)}</text>')

    def rect(self, x: float, y: float, w: float, h: float, colour: Paint, rx: float = 0) -> None:
        r = f' rx="{rx:g}"' if rx else ""
        self.parts.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" {self.paint(colour)}{r}/>')

    def line(self, x1: float, y1: float, x2: float, y2: float, colour: Role, width: float = 1, dash: str = "",
             crisp: bool = True) -> None:
        d = f' stroke-dasharray="{dash}"' if dash else ""
        c = ' shape-rendering="crispEdges"' if crisp else ""
        self.parts.append(f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" {self.paint(stroke=colour)}'
                          f' stroke-width="{width:g}"{d}{c}/>')

    def path(self, d: str, fill: Role, stroke: Role | None = None, current: bool = False) -> None:
        width = ' stroke-width="1"' if stroke else ""
        self.parts.append(f'<path d="{d}" {self.paint(fill, stroke, current)}{width}/>')

    def style(self) -> str:
        css = font_face(self.texts) + (
            f"text{{font-family:{FONT_STACK};font-feature-settings:'tnum' 1;font-variant-numeric:tabular-nums}}")
        if self.theme:
            return css

        def rules(theme: Theme) -> str:
            return ("".join(f".f-{class_token(key)}{{fill:{hex_}}}.s-{class_token(key)}{{stroke:{hex_}}}"
                            for key, hex_ in COLOURS[theme].items())
                    + f".cur{{fill-opacity:{CURRENT_WEEK_TINT[theme]}}}")

        return css + rules(Theme.LIGHT) + f"@media (prefers-color-scheme: dark){{{rules(Theme.DARK)}}}"

    def render(self, height: float) -> str:
        h = math.ceil(height)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {h}" width="{self.width}"'
                f' height="{h}" role="img" aria-label="{escape(self.label)}"><style>{self.style()}</style>'
                + "".join(self.parts) + "</svg>\n")


@dataclass(frozen=True)
class Plot:
    data: WeeklyPrs
    layout: Layout
    top: float

    @property
    def base(self) -> float:
        return self.top + self.layout.plot_h

    @property
    def scale(self) -> float:
        return self.layout.plot_h / max(self.data.peak.prs, 1)

    @property
    def recent_label(self) -> str:
        return f"about {self.data.recent:,}"

    @property
    def pitch(self) -> float:
        label_room = math.ceil(text_width(self.recent_label, self.layout.level, Weight.MEDIUM)) + 11 - self.layout.gap
        inner = self.layout.width - max(self.layout.gutter, label_room)
        n = len(self.data.weeks)
        return math.floor(inner / n) if self.layout.crisp else inner / n

    @property
    def bar(self) -> float:
        return self.pitch - self.layout.gap

    def x(self, i: int) -> float:
        return i * self.pitch

    def centre(self, i: int) -> float:
        return self.x(i) + self.bar / 2

    def top_of(self, prs: int) -> float:
        h = prs * self.scale
        return self.base - (round(h) if self.layout.crisp else h)


def draw_header(svg: Svg, layout: Layout, headline: str, sub: str) -> float:
    y = 0.0
    for row in wrap(headline, layout.title, Weight.BOLD, layout.width):
        y += layout.title
        svg.text(0, y, row, layout.title, weight=Weight.BOLD)
        y += layout.title * 0.3
    y += 4
    for row in wrap(sub, layout.sub, Weight.REGULAR, layout.width):
        y += layout.sub
        svg.text(0, y, row, layout.sub, Role.MUTED)
        y += layout.sub * 0.45
    return y


def draw_bars(svg: Svg, plot: Plot) -> None:
    data, layout = plot.data, plot.layout
    last = len(data.weeks) - 1
    for i, week in enumerate(data.weeks):
        x, top = plot.x(i), plot.top_of(week.prs)
        h = plot.base - top
        if h < 1:
            svg.rect(x, plot.base - 1, plot.bar, 1, Role.ACCENT if i == last else Role.NEUTRAL)
        elif i == last:
            svg.path(bar_top_path(x + 0.5, top + 0.5, plot.bar - 1, h - 0.5, layout.radius), Role.ACCENT,
                     Role.ACCENT, current=True)
        else:
            colour = Role.ACCENT if week.start >= data.surge else Role.NEUTRAL
            svg.path(bar_top_path(x, top, plot.bar, h, layout.radius), colour)
    svg.line(0, plot.base + 0.5, layout.width, plot.base + 0.5, Role.AXIS)


def draw_surge(svg: Svg, plot: Plot) -> None:
    data, layout = plot.data, plot.layout
    surge_at = data.surge_index
    if surge_at:
        flag_x = plot.x(surge_at) - layout.gap / 2 + 0.5
        svg.line(flag_x, plot.top - 30, flag_x, plot.base, Role.FAINT, dash="2 3")
        svg.text(flag_x + 6.5, plot.top - 20, f"{short_date(data.surge)}: {layout.surge_note}", layout.small,
                 Role.MUTED, Weight.MEDIUM)
    if surge_at is not None and surge_at >= data.baseline_weeks:
        tallest_before = max(w.prs for w in data.weeks[:surge_at])
        svg.text(0, plot.base - tallest_before * plot.scale - 9, f"about {data.before:,} a week", layout.level,
                 Role.MUTED, Weight.MEDIUM)


def draw_recent_level(svg: Svg, plot: Plot) -> None:
    data, layout = plot.data, plot.layout
    n = len(data.weeks)
    rule_start = plot.x(n - 1 - RECENT_WEEKS)
    rule_end = plot.x(n - 2) + plot.bar
    level = plot.base - data.recent * plot.scale
    rule_y = round(level) + 0.5 if layout.crisp else level
    svg.line(rule_start, rule_y, rule_end, rule_y, Role.INK, 1.5 if layout.crisp else 1.2, crisp=False)
    bars_end = plot.x(n) - layout.gap
    svg.line(rule_end + 2, rule_y, bars_end + 6, rule_y, Role.FAINT, dash="1 3", crisp=False)
    svg.text(bars_end + 10, rule_y - 2, plot.recent_label, layout.level, Role.MUTED, Weight.MEDIUM)
    svg.text(bars_end + 10, rule_y - 2 + layout.level * 1.2, "a week", layout.level, Role.MUTED, Weight.MEDIUM)


def draw_value_labels(svg: Svg, plot: Plot) -> None:
    data, layout = plot.data, plot.layout
    last = len(data.weeks) - 1

    def label(i: int) -> None:
        prs = data.weeks[i].prs
        svg.text(plot.centre(i), plot.base - prs * plot.scale - 7, f"{prs:,}", layout.level, weight=Weight.BOLD,
                 anchor=Anchor.MIDDLE, halo=True)

    peak = data.peak_index
    near_rule = peak >= last - RECENT_WEEKS and abs(data.peak.prs - data.recent) * plot.scale < layout.level + 8
    if peak != last and not near_rule:
        label(peak)
    label(last)


def date_ticks(plot: Plot, form: Form, right_limit: float) -> list[tuple[float, str, Anchor]]:
    data, size = plot.data, plot.layout.tick
    n, surge_at = len(data.weeks), data.surge_index
    picks = [0] + ([surge_at] if surge_at else [])
    if form == Form.DESKTOP:
        picks.append(n // 2 if surge_at is None else surge_at + SECOND_TICK_AFTER_SURGE)
    ticks, taken = [], 0.0
    for i in picks:
        if i >= n:
            continue
        label = short_date(data.weeks[i].start)
        w = text_width(label, size)
        x, anchor = (0.0, Anchor.START) if i == 0 else (plot.centre(i), Anchor.MIDDLE)
        left = x if anchor == Anchor.START else x - w / 2
        if ticks and left < taken + TICK_SPACING or left + w > right_limit - TICK_SPACING:
            continue
        ticks.append((x, label, anchor))
        taken = left + w
    return ticks


def draw_axis(svg: Svg, plot: Plot, form: Form) -> float:
    layout = plot.layout
    y = plot.base + layout.tick + 9
    so_far_right = plot.centre(len(plot.data.weeks) - 1) + layout.so_far_offset
    svg.text(so_far_right, y, SO_FAR, layout.tick, Role.MUTED, Weight.MEDIUM, Anchor.END)
    right_limit = so_far_right - text_width(SO_FAR, layout.tick, Weight.MEDIUM)
    for x, label, anchor in date_ticks(plot, form, right_limit):
        svg.text(x, y, label, layout.tick, Role.FAINT, anchor=anchor)
    return y


def draw_size_strip(svg: Svg, layout: Layout, data: WeeklyPrs, y: float) -> float:
    total = sum(band.count for band in data.bands) or 1
    x, segments = 0.0, []
    for band in data.bands:
        w = band.count / total * layout.width
        segments.append((x, w))
        x += w
    for j, (x, w) in enumerate(segments):
        if w <= 0:
            continue
        g = 2 if j < len(segments) - 1 else 0
        x0, x1 = (round(x), round(x + w) - g) if layout.crisp else (x, x + w - g)
        svg.rect(x0, y, max(x1 - x0, 1), STRIP_HEIGHT, data.bands[j].size)
    y += STRIP_HEIGHT + layout.small + 8
    if layout.crisp:
        taken = -math.inf
        for band, (x, _) in zip(data.bands, segments, strict=True):
            pct = f"{band.share}%"
            pct_w = text_width(pct, layout.small, Weight.BOLD) + 4
            w = pct_w + text_width(band.label, layout.small)
            left = min(max(round(x), taken + 12), layout.width - w)
            svg.text(left, y, pct, layout.small, weight=Weight.BOLD)
            svg.text(left + pct_w, y, band.label, layout.small, Role.MUTED)
            taken = left + w
        return y
    for j, band in enumerate(data.bands):
        cx, ry = (0 if j % 2 == 0 else layout.width / 2), y + (j // 2) * (layout.small + 8)
        pct = f"{band.share}%"
        svg.rect(cx, ry - 8, 8, 8, band.size, rx=1.5)
        svg.text(cx + 13, ry, pct, layout.small, weight=Weight.BOLD)
        svg.text(cx + 13 + text_width(pct, layout.small, Weight.BOLD) + 4, ry, band.label, layout.small, Role.MUTED)
    return y + layout.small + 8


def draw(data: WeeklyPrs, theme: Theme | None, form: Form) -> str:
    layout = LAYOUTS[form]
    svg = Svg(layout.width, theme, data.alt())
    plot = Plot(data, layout, draw_header(svg, layout, data.headline, f"Merged PRs by week, {data.span()}") + 44)
    draw_bars(svg, plot)
    draw_surge(svg, plot)
    draw_recent_level(svg, plot)
    draw_value_labels(svg, plot)
    y = draw_axis(svg, plot, form) + 34
    svg.text(0, y, f"Since {data.since}: {data.since_prs:,} PRs, median {data.median:,} lines", layout.sub,
             weight=Weight.BOLD)
    y = draw_size_strip(svg, layout, data, y + 12) + 24
    for row in wrap(data.footnote(), layout.small, Weight.REGULAR, layout.width):
        svg.text(0, y, row, layout.small, Role.FAINT)
        y += layout.small * 1.45
    return svg.render(y)
