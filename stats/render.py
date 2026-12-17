import json
import math
import sys
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from html import escape
from pathlib import Path
from string import Template

STATS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(STATS_DIR))  # update.sh runs `python3 -I`, which leaves the script's folder off the path

import prs_chart  # noqa: E402
REPO_ROOT = STATS_DIR.parent
STATS_FILE = STATS_DIR / "stats.json"
TEMPLATE_FILE = STATS_DIR / "readme-template.md"
README_FILE = REPO_ROOT / "README.md"
ASSETS_DIR = REPO_ROOT / "assets"
METHOD_URL = "https://github.com/snnbotchway/snnbotchway/blob/main/stats/README.md"

CHART_WIDTH = 560
DISPLAY_WIDTH = CHART_WIDTH
PAD = 4
LABEL_SIZE = 19
TITLE_SIZE = 20
REGULAR = 400
BOLD = 600
LINE_HEIGHT = 1.3
TEXT_GAP = 4
WINDOW_MONTHS = 12
TITLE_Y = 22
UNIT_Y = 48
PLOT_TOP = 92
LINES_PLOT_HEIGHT = 190
AXIS_GAP = 28
YEAR_GAP = 22
BAR_SHARE = 0.56
LEADER = 12
DOT = 4.5
SPACE_UNDER_SUMMARY = 12
FONT = '-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif'


class Theme(StrEnum):
    LIGHT = "light"
    DARK = "dark"


class Chart(StrEnum):
    PRS = "prs"
    LINES = "lines"


PRS_DISPLAY_WIDTH = prs_chart.LAYOUTS[prs_chart.Form.DESKTOP].width
PHONE_MAX_WIDTH = 600


class LineKind(StrEnum):
    ADDITIONS = "additions"
    DELETIONS = "deletions"


LINE_NAMES = {LineKind.ADDITIONS: "added", LineKind.DELETIONS: "deleted"}


class SizeKey(StrEnum):
    S = "s"
    M = "m"
    L = "l"
    XL = "xl"


class Anchor(StrEnum):
    START = "start"
    MIDDLE = "middle"
    END = "end"


@dataclass(frozen=True)
class Palette:
    ink: str
    muted: str
    page: str
    grid: str
    rule: str
    added: str
    deleted: str


PALETTES = {
    Theme.LIGHT: Palette("#1f1c19", "#665f58", "#ffffff", "#e8e4df", "#b8afa6",
                         "#24773f", "#b5532f"),
    Theme.DARK: Palette("#efebe7", "#a39c95", "#0d1117", "#2a2928", "#57524d",
                        "#5fc68a", "#e08463"),
}


def noto_sans_width(text: str, size: float, bold: bool = False) -> float:
    em = sum(0.27 if ch == " " else 0.32 if ch in "ilI.,:;|'()[]" else 0.85 if ch in "mwMW–"
             else 0.62 if ch.isupper() or ch.isdigit() else 0.55 for ch in text)
    return em * size * (1.02 if bold else 1)


def compact(n: int) -> str:
    if n >= 999_500:
        return f"{n / 1e6:.1f}M"
    return f"{round(n / 1000)}k" if n >= 1000 else str(n)


def exact_tick(n: int) -> str:
    return f"{n / 1e6:g}M" if n >= 1_000_000 else f"{n / 1000:g}k" if n >= 1000 else str(n)


def ticks(highest: int) -> list[int]:
    raw = max(highest, 1) / 4
    magnitude = 10 ** math.floor(math.log10(raw))
    step = max(1, next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw))
    return [round(step * i) for i in range(math.ceil(max(highest, 1) / step) + 1)]


def month_start(key: str) -> date:
    return date.fromisoformat(f"{key}-01")


def spread(wanted: list[float], gap: float, low: float, high: float) -> list[float]:
    def clash(top: list[float], bottom: list[float]) -> bool:
        return sum(top) / len(top) + len(top) * gap / 2 > sum(bottom) / len(bottom) - len(bottom) * gap / 2

    touching_runs: list[list[float]] = []
    for y in wanted:
        touching_runs.append([y])
        while len(touching_runs) > 1 and clash(touching_runs[-2], touching_runs[-1]):
            touching_runs[-2:] = [touching_runs[-2] + touching_runs[-1]]
    ys = [sum(g) / len(g) + (i - (len(g) - 1) / 2) * gap for g in touching_runs for i in range(len(g))]
    for i, y in enumerate(ys):
        ys[i] = max(y, low if i == 0 else ys[i - 1] + gap)
    for i in reversed(range(len(ys))):
        ys[i] = min(ys[i], high if i == len(ys) - 1 else ys[i + 1] - gap)
    return ys


def row_height(size: float) -> float:
    return size * LINE_HEIGHT


class Svg:
    def __init__(self, theme: Theme, label: str, space_above: int = 0):
        self.palette, self.label, self.parts = PALETTES[theme], label, []
        self.space_above = space_above

    def text(self, x, y, text, size=LABEL_SIZE, fill="", anchor=Anchor.START, weight=REGULAR, halo=False):
        width = noto_sans_width(text, size, weight > REGULAR)
        left = {Anchor.START: x, Anchor.MIDDLE: x - width / 2, Anchor.END: x - width}[anchor]
        x += max(PAD - left, 0) + min(CHART_WIDTH - PAD - (left + width), 0)
        extra = (f' font-weight="{weight}"' if weight != REGULAR else "") + (
            f' stroke="{self.palette.page}" stroke-width="5" stroke-linejoin="round" paint-order="stroke"'
            if halo else "")
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill or self.palette.muted}" '
                          f'text-anchor="{anchor}"{extra}>{escape(text)}</text>')

    def path(self, d, fill="none", stroke="", width=1.0, dash=""):
        strokes = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
        dashes = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<path d="{d}" fill="{fill}"{strokes}{dashes} stroke-linecap="round" '
                          f'stroke-linejoin="round"/>')

    def line(self, x1, y1, x2, y2, stroke, dash=""):
        self.path(f"M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}", stroke=stroke, dash=dash)

    def dot(self, x, y, fill):
        self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{DOT}" fill="{fill}" '
                          f'stroke="{self.palette.page}" stroke-width="2"/>')

    def heading(self, title: str, unit: str) -> None:
        p = self.palette
        self.text(PAD, TITLE_Y, title, TITLE_SIZE, p.ink, weight=BOLD)
        self.text(PAD, UNIT_Y, unit)

    def render(self, bottom: float) -> str:
        style = f"text{{font-family:{FONT};font-variant-numeric:tabular-nums}}"
        height = math.ceil(bottom) + self.space_above
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CHART_WIDTH} {height}" '
                f'width="{CHART_WIDTH}" height="{height}" role="img" aria-label="{escape(self.label)}">'
                f'<style>{style}</style><g transform="translate(0 {self.space_above})">{"".join(self.parts)}</g>'
                '</svg>\n')


@dataclass(frozen=True)
class Frame:
    keys: list[str]
    surge: int | None
    left: float
    gutter: float

    @property
    def right(self) -> float:
        return CHART_WIDTH - PAD - self.gutter

    @property
    def step(self) -> float:
        return (self.right - self.left) / len(self.keys)

    @property
    def last(self) -> int:
        return len(self.keys) - 1

    def centre(self, i: int) -> float:
        return self.left + self.step * (i + 0.5)

    @property
    def bar(self) -> float:
        return self.step * BAR_SHARE

    def bar_left(self, i: int) -> float:
        return self.centre(i) - self.bar / 2

    @property
    def surge_x(self) -> float:
        return self.left + self.step * self.surge


def draw_grid(svg: Svg, frame: Frame, values: list[int], base: float, scale: float) -> None:
    for value in values:
        y = base - value * scale
        if value:
            svg.line(frame.left, y, CHART_WIDTH - PAD, y, svg.palette.grid, "2 6")
        svg.text(frame.left - 10, y + LABEL_SIZE * 0.35, exact_tick(value), anchor=Anchor.END)
    svg.line(frame.left, base, CHART_WIDTH - PAD, base, svg.palette.rule)


@dataclass(frozen=True)
class EndLabel:
    x: float
    y: float
    rows: list[str]
    color: str


def draw_direct_labels(svg: Svg, frame: Frame, labels: list[EndLabel], bold_first: bool, low: float,
                       high: float) -> None:
    rh = row_height(LABEL_SIZE)
    ordered = sorted(labels, key=lambda label: label.y)
    ys = spread([label.y for label in ordered], max(rh * len(label.rows) for label in labels), low, high)
    column = frame.right + LEADER
    for label, y in zip(ordered, ys):
        svg.path(f"M{label.x:.1f},{label.y:.1f}H{label.x + 4:.1f}L{column - 5:.1f},{y:.1f}", stroke=svg.palette.rule)
        first = y + LABEL_SIZE * 0.35 - (len(label.rows) - 1) * rh / 2
        for k, row in enumerate(label.rows):
            svg.text(column, first + k * rh, row, fill=label.color, weight=BOLD if bold_first and k == 0 else REGULAR)


def fits(texts: list[str], size: float, bold: bool, step: float) -> bool:
    widths = [noto_sans_width(text, size, bold) for text in texts]
    return all((a + b) / 2 + TEXT_GAP <= step for a, b in zip(widths, widths[1:]))


def opens_year(key: str, keys: list[str]) -> bool:
    return key == keys[0] or month_start(key).month == 1


def year_marks(frame: Frame) -> dict[int, str]:
    marks = {i: f"{month_start(key):%Y}" for i, key in enumerate(frame.keys) if opens_year(key, frame.keys)}
    if 1 in marks and 0 in marks and not fits([marks[0], marks[1]], LABEL_SIZE, False, frame.step):
        del marks[0]
    return marks


def draw_month_axis(svg: Svg, frame: Frame, base: float) -> float:
    names = [f"{month_start(key):%b}" for key in frame.keys]
    if not fits(names, LABEL_SIZE, False, frame.step):
        names = [name[0] for name in names]
    for i, name in enumerate(names):
        svg.text(frame.centre(i), base + AXIS_GAP, name, anchor=Anchor.MIDDLE)
    for i, year in year_marks(frame).items():
        svg.text(frame.centre(i), base + AXIS_GAP + YEAR_GAP, year, anchor=Anchor.MIDDLE)
    return base + AXIS_GAP + YEAR_GAP


def in_progress(stats: dict, keys: list[str]) -> bool:
    return is_partial(month_start(keys[-1]), date.fromisoformat(stats["generated"]))


def line_end_rows(stats: dict, keys: list[str], kind: LineKind) -> list[str]:
    month = stats["months"][keys[-1]]
    qualifier = " so far" if in_progress(stats, keys) else ""
    return [compact(month[kind]), f"{LINE_NAMES[kind]}{qualifier}"]


def lines_chart(stats: dict, frame: Frame, theme: Theme) -> str:
    months, keys = stats["months"], frame.keys
    base = PLOT_TOP + LINES_PLOT_HEIGHT
    first = month_start(keys[0])
    cap = stats["line_cap_per_pr"]
    subtitle = f"each PR counted up to {cap:,} lines"
    svg = Svg(theme, f"Lines added and deleted per month since {first:%B %Y}, {subtitle}", SPACE_UNDER_SUMMARY)
    p = svg.palette
    svg.heading("Lines shipped per month", subtitle)
    values = line_ticks(stats, keys)
    scale = LINES_PLOT_HEIGHT / values[-1]
    draw_grid(svg, frame, values, base, scale)

    if frame.surge:
        surge = surge_month(stats)
        svg.line(frame.surge_x, PLOT_TOP - 8, frame.surge_x, base, p.rule, "3 4")
        svg.text(frame.surge_x + 8, PLOT_TOP + LABEL_SIZE * 0.35 - 8, f"{surge:%b %Y}", halo=True)

    partial = in_progress(stats, keys)
    ends = []
    for kind, color in ((LineKind.DELETIONS, p.deleted), (LineKind.ADDITIONS, p.added)):
        points = [(frame.centre(i), base - months[key][kind] * scale) for i, key in enumerate(keys)]
        solid = points[:-1] if partial else points
        svg.path("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in solid), stroke=color, width=2.5)
        if partial:
            (x1, y1), (x2, y2) = points[-2:]
            svg.path(f"M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}", stroke=color, width=2.5, dash="5 5")
        for x, y in points:
            svg.dot(x, y, color)
        x, y = points[-1]
        ends.append(EndLabel(x + DOT, y, line_end_rows(stats, keys, kind), color))
    draw_direct_labels(svg, frame, ends, True, PLOT_TOP, base - row_height(LABEL_SIZE) / 2)

    return svg.render(draw_month_axis(svg, frame, base) + 8)


def prs_picture(alt: str) -> str:
    """The phone source comes first and names no colour scheme: GitHub rewrites every source that does, by its
    theme setting, and would drop the width test. The phone SVG switches colours itself."""
    return (f'<picture><source media="(max-width: {PHONE_MAX_WIDTH}px)" srcset="assets/{Chart.PRS}-phone.svg">'
            f'<source media="(prefers-color-scheme: dark)" srcset="assets/{Chart.PRS}-{Theme.DARK}.svg">'
            f'<img src="assets/{Chart.PRS}-{Theme.LIGHT}.svg" alt="{escape(alt)}" width="{PRS_DISPLAY_WIDTH}">'
            '</picture>')


def picture(chart: Chart, alt: str) -> str:
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{chart}-{Theme.DARK}.svg">'
            f'<img src="assets/{chart}-{Theme.LIGHT}.svg" alt="{escape(alt)}" width="{DISPLAY_WIDTH}"></picture>')


def is_partial(month: date, generated: date) -> bool:
    return (month.year, month.month) == (generated.year, generated.month)


def spans_years(keys: list[str]) -> bool:
    return month_start(keys[0]).year != month_start(keys[-1]).year


def spoken(key: str, keys: list[str], with_year: bool = False) -> str:
    start = month_start(key)
    named = with_year or spans_years(keys) and opens_year(key, keys)
    return f"{start:%B %Y}" if named else f"{start:%B}"


def lines_alt(months: dict, keys: list[str], partial: bool, cap: int) -> str:
    entries = [f"{compact(months[key][LineKind.ADDITIONS])} added and "
               f"{compact(months[key][LineKind.DELETIONS])} deleted "
               f"{'so far ' if partial and key == keys[-1] else ''}in {spoken(key, keys, key == keys[0])}"
               for key in keys]
    return f"Lines shipped per month, each PR counted up to {cap:,} lines: " + "; ".join(entries)


def readme(stats: dict, frame: Frame, weekly: prs_chart.WeeklyPrs) -> str:
    months, since = stats["months"], stats["since_surge"]
    generated = date.fromisoformat(stats["generated"])
    surge = date.fromisoformat(stats["surge_week"])
    surge_name = f"{surge:%B}" if surge.year == generated.year else f"{surge:%B %Y}"
    partial = in_progress(stats, frame.keys)
    lines_alt_text = lines_alt(months, frame.keys, partial, stats["line_cap_per_pr"])
    floors = {band["key"]: band["floor"] for band in stats["size_bands"]}
    return Template(TEMPLATE_FILE.read_text()).substitute(
        surge_month=surge_name,
        surge_day=prs_chart.short_date(surge),
        prs_chart=prs_picture(weekly.alt()),
        lines_chart=picture(Chart.LINES, lines_alt_text),
        private=f"{since['private_prs']:,}",
        prs=f"{since['prs']:,}",
        repos=since["repos"],
        private_projects=f"{since['private_projects']} private "
                         f"project{'' if since['private_projects'] == '1' else 's'}",
        tests=math.floor(since["test_share"] * 100 + 0.5),
        shipped=compact(since["lines_shipped"]),
        large=f"{since['large']:,}",
        large_floor=f"{floors[SizeKey.L]:,}",
        extra_large=f"{since['extra_large']:,}",
        extra_large_floor=f"{floors[SizeKey.XL]:,}",
        updated=f"{generated.day} {generated:%b %Y}",
        method_url=METHOD_URL,
    )


def charted_months(stats: dict) -> list[str]:
    keys = sorted(key for key in stats["months"] if key >= stats["baseline"]["first_month"])
    latest, previous = keys[-1], keys[-2]
    partial = in_progress(stats, keys)
    still_catching_up = partial and stats["months"][latest]["prs"] <= stats["months"][previous]["prs"]
    return (keys[:-1] if still_catching_up else keys)[-WINDOW_MONTHS:]


def line_ticks(stats: dict, keys: list[str]) -> list[int]:
    return ticks(max(stats["months"][key][kind] for key in keys for kind in LineKind))


def surge_month(stats: dict) -> date:
    return date.fromisoformat(stats["surge_week"]).replace(day=1)


# The end-label column keeps the width it had when this chart sat under the monthly PR chart and shared its
# "100–1k lines" labels, so the lines chart looks as it did.
END_LABEL_MIN_WIDTH = noto_sans_width("100–1k lines", LABEL_SIZE)


def frame_for(stats: dict, keys: list[str]) -> Frame:
    months = stats["months"]
    left = PAD + max(noto_sans_width(exact_tick(value), LABEL_SIZE) for value in line_ticks(stats, keys)) + 10
    last = months[keys[-1]]
    labels = [row for kind in LineKind for row in line_end_rows(stats, keys, kind)[1:]]
    widest = max(END_LABEL_MIN_WIDTH, *(noto_sans_width(label, LABEL_SIZE) for label in labels),
                 *(noto_sans_width(compact(last[kind]), LABEL_SIZE, True) for kind in LineKind))
    surge_key = f"{surge_month(stats):%Y-%m}"
    surge = keys.index(surge_key) if surge_key in keys[1:] else None
    return Frame(keys, surge, left, LEADER + widest)


def main() -> None:
    stats = json.loads(STATS_FILE.read_text())
    keys = charted_months(stats)
    frame = frame_for(stats, keys)
    weekly = prs_chart.WeeklyPrs(stats)
    ASSETS_DIR.mkdir(exist_ok=True)
    for theme in Theme:
        (ASSETS_DIR / f"{Chart.PRS}-{theme}.svg").write_text(prs_chart.draw(weekly, theme, prs_chart.Form.DESKTOP))
        (ASSETS_DIR / f"{Chart.LINES}-{theme}.svg").write_text(lines_chart(stats, frame, theme))
    (ASSETS_DIR / f"{Chart.PRS}-phone.svg").write_text(prs_chart.draw(weekly, None, prs_chart.Form.PHONE))
    README_FILE.write_text(readme(stats, frame, weekly))


if __name__ == "__main__":
    main()
