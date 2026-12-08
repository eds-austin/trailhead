"""The 18-week SMA on the detail chart: one value per week, drawn as a step, shown in the readout."""

from datetime import date, timedelta
from decimal import Decimal as D

from trailhead.core.models import Bar
from trailhead.ui.charts.candle_chart import CandleChart, step_edges, weekly_sma


def _weekdays(start: date, n: int) -> list[date]:
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def _bars(closes: list[float], start: date = date(2026, 1, 5)) -> list[Bar]:  # 2026-01-05 is a Monday
    return [Bar(d, D(str(c)), D(str(c + 1)), D(str(c - 1)), D(str(c)), 1000)
            for d, c in zip(_weekdays(start, len(closes)), closes, strict=True)]


def test_weekly_sma_uses_each_weeks_last_close_across_all_its_days():
    # week k (0-based) closes at 10 + k on Friday; its other days are 0, so only the last close counts
    closes = [c for k in range(4) for c in (0, 0, 0, 0, 10 + k)]
    out = weekly_sma(_bars(closes), period=3)
    assert out[:10] == [None] * 10  # weeks 0 and 1: fewer than 3 weekly closes
    assert out[10:15] == [11.0] * 5  # week 2: (10 + 11 + 12) / 3, on every day of the week
    assert out[15:20] == [12.0] * 5


def test_current_week_moves_with_the_latest_close():
    bars = _bars([10] * 5 + [20] * 5 + [30, 60])  # the third week has only Mon and Tue so far
    assert weekly_sma(bars[:11], period=3)[-1] == 20.0  # Monday: (10 + 20 + 30) / 3
    out = weekly_sma(bars, period=3)
    assert out[-2:] == [30.0, 30.0]  # Tuesday's close 60 now stands for the whole week: (10 + 20 + 60) / 3


def test_weeks_split_at_monday_and_across_new_year():
    bars = _bars([1.0] * 3 + [2.0] * 5, start=date(2026, 12, 30))  # Wed 30 Dec – Fri 8 Jan
    assert weekly_sma(bars, period=2) == [None] * 3 + [1.5] * 5


def test_short_week_with_holiday_still_counts_as_one_week():
    days = [d for d in _weekdays(date(2026, 1, 5), 15) if d != date(2026, 1, 19)]  # Monday holiday in week 3
    bars = [Bar(d, D(1), D(1), D(1), D(i + 1), 0) for i, d in enumerate(days)]
    out = weekly_sma(bars, period=3)
    assert out[-1] == (5 + 10 + 14) / 3 and out[9] is None


def test_step_edges_spans_each_run_of_bars():
    xs, ys = step_edges([None, None, 1.0, 1.0, 1.0, 2.0, 2.0])
    assert xs == [1.5, 4.5, 6.5] and ys == [1.0, 2.0]
    assert step_edges([None, None]) == ([], [])


def test_detail_chart_draws_the_weekly_step_and_shows_both_smas(qtbot):
    chart = CandleChart()
    qtbot.addWidget(chart)
    bars = _bars([100 + (i % 7) for i in range(200)])  # 40 weeks
    chart.set_data("NVDA", bars)
    xs, ys = chart.sma_weekly_line.xData, chart.sma_weekly_line.yData
    assert len(ys) == 40 - 17 and len(xs) == len(ys) + 1
    assert xs[0] == 17 * 5 - 0.5 and xs[-1] == len(bars) - 0.5
    text = chart.readout.text()
    assert "SMA18d" in text and "SMA18w" in text
    chart._show_readout(10)  # before either SMA has a value
    assert "SMA18" not in chart.readout.text()
    chart._show_readout(17 * 5 - 1)  # day 85: the 18-day SMA, but week 17 is not in yet
    assert "SMA18d" in chart.readout.text() and "SMA18w" not in chart.readout.text()


def test_hover_peek_has_no_weekly_sma(qtbot):
    chart = CandleChart(compact=True)
    qtbot.addWidget(chart)
    chart.set_data("NVDA", _bars([100.0] * 200))
    assert chart.sma_weekly_line is None and chart.sma_weekly == []
