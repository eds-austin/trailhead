"""Take the user manual's screenshots from the made-up sample data, without showing a window.

    uv run python tools/screenshots.py            # → docs/user/images/*.png
    uv run python tools/screenshots.py --only trade-dialog-buy

Each shot opens the app on a fresh copy of tools/sample_data.py's database, drives it to one state, and saves a
cropped PNG at 2× for sharp text on high-DPI screens. Numbered markers are drawn from the widgets' own geometry, so
they stay in place when the layout changes: rerun this script after a UI change and review the diff.

Dates are pinned to the sample data's TODAY and prices are never fetched, so the images come out the same each run.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = os.environ.get("SHOT_SCALE", "2")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from decimal import Decimal as D  # noqa: E402, N817

import sample_data  # noqa: E402
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QThreadPool  # noqa: E402
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

from trailhead.app import create_app, create_context  # noqa: E402
from trailhead.ui.theme import tokens  # noqa: E402

OUT = ROOT / "docs" / "user" / "images"
WINDOW = tuple(int(x) for x in os.environ.get("SHOT_WINDOW", "1480x920").split("x"))
SHOTS: dict[str, Callable] = {}


def shot(name: str):
    def deco(fn):
        SHOTS[name] = fn
        return fn
    return deco


# ---------------------------------------------------------------------------------------------- helpers
def settle(rounds: int = 6) -> None:
    for _ in range(rounds):
        QThreadPool.globalInstance().waitForDone(5000)
        QApplication.processEvents()


class Session:
    """A main window on a fresh sample database."""

    def __init__(self, tmp: Path):
        db = tmp / "sample.db"
        sample_data.main(db)
        self.ctx = create_context(db)
        self.ctx.today_fn = lambda: sample_data.TODAY
        s = self.ctx.repos.settings
        s.set("market.provider", "manual")  # never fetch: Yahoo's real quotes would replace the sample prices
        s.set("alerts.desktop", False)
        s.set("backup.dir", str(tmp / "backups"))
        from trailhead.ui.main_window import MainWindow

        self.win = MainWindow(self.ctx)
        self.win.resize(*WINDOW)
        self.win.show()
        settle()

    def portfolio(self, name: str):
        pid = next(p.id for p in self.ctx.repos.portfolios.list() if p.name == name)
        self.win.show_page(f"portfolio:{pid}")
        settle()
        return self.win.pages[f"portfolio:{pid}"]

    def close(self) -> None:
        from PySide6.QtCore import QTimer

        for w in QApplication.topLevelWidgets():  # timers that would save UI state after the database closes
            for t in w.findChildren(QTimer):
                t.stop()
        self.win.close()
        settle()
        self.ctx.repos.conn.close()


def within(w: QWidget, root: QWidget) -> QRect:
    """`w`'s rectangle in `root`'s coordinates."""
    return QRect(w.mapTo(root, QPoint(0, 0)), w.size())


def grab(root: QWidget, crop: QRect | None = None) -> QPixmap:
    """`root` (or `crop` of it) on the window background: a widget that leaves its background to its parent, like
    the Dashboard's scrolled content, would otherwise come out transparent, which shows as white."""
    pm = root.grab(crop if crop is not None else QRect(QPoint(0, 0), root.size()))
    out = QPixmap(pm.size())
    out.setDevicePixelRatio(pm.devicePixelRatio())
    out.fill(QColor(tokens.DARK.bg))
    p = QPainter(out)
    p.drawPixmap(QPoint(0, 0), pm)
    p.end()
    return out


def markers(pm: QPixmap, points: list[tuple[int, QPoint]]) -> QPixmap:
    """Draw numbered accent circles centred on `points` (logical coordinates of the grabbed area)."""
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    font = QFont("Inter")
    font.setPixelSize(12)
    font.setWeight(QFont.Weight.DemiBold)
    p.setFont(font)
    r = 11
    for n, pt in points:
        c = QPointF(pt)
        p.setPen(QPen(QColor(tokens.DARK.bg), 2))
        p.setBrush(QColor(tokens.DARK.accent))
        p.drawEllipse(c, r, r)
        p.setPen(QColor(tokens.DARK.text_on_accent))
        p.drawText(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), Qt.AlignmentFlag.AlignCenter, str(n))
    p.end()
    return pm


def save(pm: QPixmap, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    pm.save(str(path), "PNG")
    print(f"{path.relative_to(ROOT)}  {pm.width()}×{pm.height()}  {path.stat().st_size // 1024} KB")


# ---------------------------------------------------------------------------------------------- shots
# The chapter's columns. Sector stays: a trade row shows its side there (▲ BUY #1, ▼ SELL #2).
TABLE_COLUMNS = {"symbol", "sector", "shares", "stop", "target", "r_now", "open_risk", "action"}
TABLE_WINDOW_WIDTH = 1150  # with the sidebar collapsed, the table is about 1,050 px: ~80% on the manual's page
ACTION_WIDTH = 200


def trimmed_table(s: Session, tab) -> None:
    """Show only the columns the chapter talks about, as a user would with Columns, in a narrower window, so the
    table's text is still readable at the manual's text width."""
    from trailhead.portfolio_types.stock_trading.table_model import COLUMNS

    s.win.sidebar.set_collapsed(True)
    s.win.resize(TABLE_WINDOW_WIDTH, s.win.height())
    for i, col in enumerate(COLUMNS):
        tab.view.setColumnHidden(i, col.key not in TABLE_COLUMNS)
        if col.key == "action":
            tab.view.header().resizeSection(i, ACTION_WIDTH)
    settle()


def row_of(tab, symbol: str):
    m = tab.model
    for r in range(m.rowCount()):
        idx = m.index(r, 0)
        if m.data(idx) == symbol or symbol in str(m.data(idx)):
            return idx
    raise LookupError(symbol)


def gutter(pm: QPixmap, left: int) -> QPixmap:
    """`pm` with a strip of window background on the left, for markers that mustn't cover the UI."""
    dpr = pm.devicePixelRatio()
    out = QPixmap(int((pm.width() / dpr + left) * dpr), pm.height())
    out.setDevicePixelRatio(dpr)
    out.fill(QColor(tokens.DARK.bg))
    p = QPainter(out)
    p.drawPixmap(QPoint(left, 0), pm)
    p.end()
    return out


@shot("trade-dialog-buy")
def trade_dialog_buy(s: Session) -> None:
    """The New trade dialog filled in for a buy, numbered as the chapter's steps."""
    from trailhead.ui.dialogs.trade_dialog import TradeDialog

    tab = s.portfolio(sample_data.SWING)
    dlg = TradeDialog(s.ctx, tab.portfolio, tab.snapshot, parent=s.win)
    dlg.show()
    dlg.symbol.setText("AAPL")
    dlg.symbol.editingFinished.emit()
    settle()
    dlg.stop.set_value(D("221.00"))
    settle()
    dlg._apply_suggested()
    dlg.strategy.setCurrentText("Pullback")
    dlg.timeframe.setCurrentText("Weekly/Daily")
    settle()
    dlg.price.clearFocus()  # the field selects its text on focus; the step shows the value, not a selection
    dlg.price.deselect()
    settle()
    pm = grab(dlg)
    g = 36
    pm = gutter(pm, g)

    def at(w: QWidget) -> QPoint:
        r = within(w, dlg)
        return QPoint(g // 2, r.center().y())

    steps = [(1, dlg.symbol), (2, dlg.stop), (3, dlg.shares), (4, dlg.price), (5, dlg.strategy), (6, dlg.date)]
    save(markers(pm, [(n, at(w)) for n, w in steps]), "trade-dialog-buy")
    dlg.reject()


def rows_crop(tab, last_row_bottom: int, pad: int = 8) -> QRect:
    """The table panel from its toolbar down to `last_row_bottom` (viewport y), without the empty space below."""
    panel = tab.splitter.widget(0)
    top = within(tab.view.viewport(), panel).top()
    return QRect(0, 0, panel.width(), top + last_row_bottom + pad)


@shot("positions-table")
def positions_table(s: Session) -> None:
    """The positions table with one position unfolded, trimmed to the columns the chapter describes."""
    tab = s.portfolio(sample_data.SWING)
    trimmed_table(s, tab)
    nv = row_of(tab, "NVDA")
    tab.view.expand(nv)
    settle()
    last = idx = tab.view.indexAt(QPoint(1, 1))
    while idx.isValid():  # the last visible row, unfolded children included
        last, idx = idx, tab.view.indexBelow(idx)
    save(grab(tab.splitter.widget(0), rows_crop(tab, tab.view.visualRect(last).bottom())), "positions-table")


@shot("action-hover")
def action_hover(s: Session) -> None:
    """A row's Action cell with its button showing, as when the pointer is over the row."""
    from PySide6.QtCore import QPersistentModelIndex

    tab = s.portfolio(sample_data.SWING)
    trimmed_table(s, tab)
    idx = row_of(tab, "MSFT")
    tab.view._delegate.hover_row = QPersistentModelIndex(idx)
    tab.view.viewport().update()
    settle()
    save(grab(tab.splitter.widget(0), rows_crop(tab, tab.view.visualRect(idx).bottom(), pad=1)), "action-hover")


@shot("sell-dialog")
def sell_dialog(s: Session) -> None:
    """Record sell, opened from the ladder: lot, tranche and price filled in."""
    from trailhead.portfolio_types.stock_trading.ladder import next_sale
    from trailhead.ui.dialogs.trade_dialog import TradeDialog

    tab = s.portfolio(sample_data.SWING)
    pv = next(p for p in tab.snapshot.positions if p.symbol == "MSFT")
    sale = next_sale(pv, None)
    dlg = TradeDialog(s.ctx, tab.portfolio, tab.snapshot, parent=s.win,
                      prefill={"side": "SELL", "symbol": pv.symbol, "lot_id": sale.lot_id, "shares": sale.shares,
                               "price": sale.price})
    dlg.show()
    settle()
    save(grab(dlg), "sell-dialog")
    dlg.reject()


@shot("detail-pane")
def detail_pane(s: Session) -> None:
    """The detail pane for an open position: chart on the left, a ladder card per lot on the right."""
    tab = s.portfolio(sample_data.SWING)
    nv = row_of(tab, "NVDA")
    tab.view.setCurrentIndex(nv)
    tab._on_position_activated(nv)
    settle(12)
    save(grab(tab.detail), "detail-pane")


# ---------------------------------------------------------------------------------------------- chapter 2
@shot("portfolio-dialog")
def portfolio_dialog(s: Session) -> None:
    """New portfolio, filled in for a Stock Trading portfolio: the risk per trade shows under the fields."""
    from trailhead.ui.dialogs.portfolio_dialog import PortfolioDialog

    dlg = PortfolioDialog(s.ctx, parent=s.win)
    dlg.show()
    dlg.name.setText(sample_data.SWING)
    dlg.type.setCurrentIndex(dlg.type.findData("stock_trading"))
    dlg.max_amount.set_value(D(100000))
    dlg.risk.set_value(D(1))
    settle()
    dlg.name.clearFocus()
    settle()
    save(grab(dlg), "portfolio-dialog")
    dlg.reject()


@shot("header")
def header(s: Session) -> None:
    """The left end of the header: page switcher, price status and refresh."""
    s.portfolio(sample_data.SWING)
    h = s.win.header
    right = within(h.refresh_btn, h).right() + 12
    save(grab(h, QRect(0, 0, right, h.height())), "header")


def dashboard_body(s: Session) -> QWidget:
    """The Dashboard's scrolled content in a narrow window. Grabbing it shows all of it, not only the part
    scrolled into view."""
    s.win.sidebar.set_collapsed(True)
    s.win.resize(TABLE_WINDOW_WIDTH, s.win.height())  # narrower clips the Portfolio column's subtitles
    s.win.show_page("dashboard")
    settle(12)
    return s.win.dashboard.table.parentWidget().parentWidget()  # table → its panel → the scrolled body


@shot("dashboard-top")
def dashboard_top(s: Session) -> None:
    """Period switch, the summary band and the cumulative P/L chart."""
    body = dashboard_body(s)
    bottom = within(s.win.dashboard.chart.parentWidget(), body).bottom() + 1
    save(grab(body, QRect(0, 0, body.width(), bottom)), "dashboard-top")


@shot("dashboard-bottom")
def dashboard_bottom(s: Session) -> None:
    """The portfolios table and the three panels under it."""
    body = dashboard_body(s)
    top = within(s.win.dashboard.table.parentWidget(), body).top()
    save(grab(body, QRect(0, top, body.width(), body.height() - top)), "dashboard-bottom")


# ---------------------------------------------------------------------------------------------- chapter 4
def narrow(s: Session) -> None:
    """The table shots' window: sidebar collapsed, about 1,050 px of content."""
    s.win.sidebar.set_collapsed(True)
    s.win.resize(TABLE_WINDOW_WIDTH, s.win.height())
    settle()


@shot("summary-strip")
def summary_strip(s: Session) -> None:
    """The Stats by and Period controls, the summary cards and the R distribution card."""
    tab = s.portfolio(sample_data.SWING)
    narrow(s)
    bottom = within(tab.splitter, tab).top() - 4
    save(grab(tab, QRect(0, 0, tab.width(), bottom)), "summary-strip")


@shot("performance-view")
def performance_view(s: Session) -> None:
    """The Performance view grouped by strategy, as it looks at the table shots' width: the table runs on past the
    right edge (StDev, SQN, P/L, Avg days) and scrolls. Cropping it narrower cuts the toolbar's right-hand label;
    a narrower window squeezes the toolbar into its legend."""
    tab = s.portfolio(sample_data.SWING)
    narrow(s)
    tab.view_mode.set_value("performance")
    tab.group_by.set_value("strategy")
    settle()
    perf = tab.perf
    last = perf.rowCount() - 1
    bottom = perf.rowViewportPosition(last) + perf.rowHeight(last)
    panel = tab.splitter.widget(0)
    top = within(perf.viewport(), panel).top()
    save(grab(panel, QRect(0, 0, panel.width(), top + bottom + 8)), "performance-view")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="shot names (default: all)")
    args = ap.parse_args()
    names = args.only or list(SHOTS)
    create_app()
    for name in names:
        with tempfile.TemporaryDirectory() as tmp:
            s = Session(Path(tmp))
            try:
                SHOTS[name](s)
            finally:
                s.close()


if __name__ == "__main__":
    main()
