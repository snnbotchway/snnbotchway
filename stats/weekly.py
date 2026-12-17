from dataclasses import dataclass
from datetime import date, timedelta

from charting import Size

WINDOW_WEEKS = 40
RECENT_WEEKS = 4
DAYS_IN_WEEK = 7


def short_date(day: date) -> str:
    return f"{day:%b} {day.day}"


@dataclass(frozen=True)
class Week:
    start: date
    prs: int


@dataclass(frozen=True)
class Band:
    size: Size
    label: str
    count: int
    share: int


class WeeklyPrs:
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
        counts = [(Size(band["key"]), band["label"], since["sizes"][band["key"]]) for band in stats["size_bands"]]
        total = sum(count for _, _, count in counts) or 1
        self.bands = [Band(size, label, count, round(count / total * 100)) for size, label, count in counts]

    @property
    def multiple(self) -> int | None:
        return round(self.recent / self.before) if self.before else None

    @property
    def headline(self) -> str:
        if self.multiple is None:
            return f"My merged PRs a week went from {self.before:,} to {self.recent:,} after I built my agent workflow"
        return f"My merged PRs a week grew {self.multiple}x after I built my agent workflow"

    def dated(self, day: date) -> str:
        return short_date(day) if day.year == self.generated.year else f"{short_date(day)}, {day.year}"

    @property
    def since(self) -> str:
        return self.dated(self.surge)

    @property
    def surge_index(self) -> int | None:
        return next((i for i, w in enumerate(self.weeks) if w.start == self.surge), None)

    @property
    def peak_index(self) -> int:
        return self.weeks.index(self.peak)

    def span(self) -> str:
        first, last = self.weeks[0].start, self.generated
        if first.year == last.year:
            return f"{short_date(first)} to {short_date(last)}, {last.year}"
        return f"{short_date(first)}, {first.year} to {short_date(last)}, {last.year}"

    def footnote(self) -> str:
        ratio = f"{self.multiple}x = " if self.multiple is not None else ""
        return (f"{ratio}{self.recent:,} a week (average of the last {RECENT_WEEKS} full weeks) vs "
                f"{self.before:,} a week (the {self.baseline_weeks} weeks before {self.since}). Week of "
                f"{short_date(self.current.start)} is in progress: {self.days_in} of {DAYS_IN_WEEK} days.")

    def alt(self) -> str:
        mix = ", ".join(f"{band.share}% {band.label.lower()}" for band in self.bands)
        ratio = f", {self.multiple} times as many" if self.multiple is not None else ""
        return (f"Merged PRs per week, {self.span()}. About {self.before:,} a week in the {self.baseline_weeks} weeks "
                f"before {self.since}, when I started building my agent workflow, and about "
                f"{self.recent:,} a week over the last {RECENT_WEEKS} full weeks{ratio}. Busiest week: "
                f"{self.peak.prs:,} in the week of {self.dated(self.peak.start)}. This week so far: "
                f"{self.current.prs:,} in {self.days_in} of {DAYS_IN_WEEK} days. Since {self.since}: "
                f"{self.since_prs:,} PRs, median {self.median:,} lines. PR sizes: {mix}.")
