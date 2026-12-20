"""Take the user manual's screenshots from the made-up sample data, without showing a window.

    uv run python tools/screenshots.py            # → docs/user/images/*.png, packaging/screenshots/store-*.png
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
STORE = ROOT / "packaging" / "screenshots"  # whole-window shots for the AppStream metainfo (software centres)
STORE_WINDOW = (1440, 900)  # 2880×1800 at 2×; narrower windows cut the summary cards' subtitles short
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


def save(pm: QPixmap, name: str, folder: Path = OUT) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.png"
    pm.save(str(path), "PNG")
    print(f"{path.relative_to(ROOT)}  {pm.width()}×{pm.height()}  {path.stat().st_size // 1024} KB")


# ---------------------------------------------------------------------------------------------- shots
# The chapter's columns. Sector stays: a trade row shows its side there (▲ BUY #1, ▼ SELL #2).
TABLE_COLUMNS = {"symbol", "sector", "shares", "stop", "target", "r_now", "open_risk", "action"}
TABLE_WINDOW_WIDTH = 1150  # with the sidebar collapsed, the table is about 1,050 px: ~80% on the manual's page
ACTION_WIDTH = 200


def trimmed_table(s: Session, tab, keep: set[str] = TABLE_COLUMNS, columns=None) -> None:
    """Show only the columns the chapter talks about, as a user would with Columns, in a narrower window, so the
    table's text is still readable at the manual's text width. `columns`: the tab's COLUMNS (Stock Trading's by
    default)."""
    if columns is None:
        from trailhead.portfolio_types.stock_trading.table_model import COLUMNS

        columns = COLUMNS

    s.win.sidebar.set_collapsed(True)
    s.win.resize(TABLE_WINDOW_WIDTH, s.win.height())
    for i, col in enumerate(columns):
        tab.view.setColumnHidden(i, col.key not in keep)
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
    bottom = tab.view.viewport().height()
    # the last row shown in full, unfolded children included (more rows scroll on below)
    while idx.isValid() and tab.view.visualRect(idx).bottom() <= bottom:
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


SHORT_COLUMNS = {"symbol", "sector", "shares", "avg_entry", "last", "mkt_value", "stop", "target", "r_now"}


@shot("short-position")
def short_position(s: Session) -> None:
    """The INTC short unfolded, found with the search box: SHORT badge, a short sale, a cover and a lowered stop,
    with the columns that read differently for a short (Mkt value, Stop, Next target)."""
    tab = s.portfolio(sample_data.SWING)
    trimmed_table(s, tab, SHORT_COLUMNS)
    tab.search.setText("INTC")
    settle()
    idx = row_of(tab, "INTC")
    tab.view.expand(idx)
    settle()
    last = idx
    while tab.view.indexBelow(last).isValid():
        last = tab.view.indexBelow(last)
    save(grab(tab.splitter.widget(0), rows_crop(tab, tab.view.visualRect(last).bottom())), "short-position")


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


@shot("profile-menu")
def profile_menu(s: Session) -> None:
    """The right end of the header with the profile menu open under the profile name: two made-up profiles."""
    from trailhead.data.profiles import DEFAULT_ID, ProfileStore

    store = ProfileStore(s.ctx.db_path.parent / "profiles-data")
    store.rename(DEFAULT_ID, "Alex")
    store.add("Mom")
    s.ctx.profiles, s.ctx.profile = store, store.get(DEFAULT_ID)
    s.portfolio(sample_data.SWING)
    s.win.update_profiles()
    settle()
    h = s.win.header
    chip = within(h.profile_btn, h)
    left = chip.left() - 16
    bar = grab(h, QRect(left, 0, h.width() - left, h.height()))
    menu = h.profile_btn.menu()
    menu.popup(h.mapToGlobal(chip.bottomLeft()))
    settle()
    items = menu.grab()
    menu.close()
    dpr = bar.devicePixelRatio()
    gap = 4
    w = max(bar.width() / dpr, chip.left() - left + items.width() / items.devicePixelRatio())
    hgt = h.height() + gap + items.height() / items.devicePixelRatio() + 12
    out = QPixmap(int(w * dpr), int(hgt * dpr))
    out.setDevicePixelRatio(dpr)
    out.fill(QColor(tokens.DARK.bg))
    p = QPainter(out)
    p.drawPixmap(QPoint(0, 0), bar)
    p.drawPixmap(QPoint(chip.left() - left, h.height() + gap), items)
    p.end()
    save(out, "profile-menu")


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


# ---------------------------------------------------------------------------------------------- chapter 5
HOLDING_COLUMNS = {"symbol", "type", "shares", "mkt_value", "dividends", "total", "total_pct", "yoc", "income",
                   "next_div"}


@shot("holding-dialog")
def holding_dialog(s: Session) -> None:
    """New trade in a Long-term Holdings portfolio: buying more of a holding, whose type is filled in."""
    from trailhead.ui.dialogs.holding_trade_dialog import HoldingTradeDialog

    tab = s.portfolio(sample_data.LONG_TERM)
    dlg = HoldingTradeDialog(s.ctx, tab.portfolio, tab.snapshot, parent=s.win)
    dlg.show()
    dlg.symbol.setText("VTI")
    dlg.symbol.editingFinished.emit()
    settle()
    dlg.shares.set_value(D(10), 0)
    settle()
    dlg.symbol.clearFocus()
    dlg.price.deselect()
    settle()
    save(grab(dlg), "holding-dialog")
    dlg.reject()


@shot("holdings-table")
def holdings_table(s: Session) -> None:
    """The holdings table with KO unfolded: its buy and the dividends it paid."""
    from trailhead.portfolio_types.long_term.table_model import COLUMNS as LT_COLUMNS

    tab = s.portfolio(sample_data.LONG_TERM)
    trimmed_table(s, tab, HOLDING_COLUMNS, LT_COLUMNS)
    ko = row_of(tab, "KO")
    tab.view.expand(ko)
    settle()
    last = idx = tab.view.indexAt(QPoint(1, 1))
    while idx.isValid():
        last, idx = idx, tab.view.indexBelow(idx)
    panel = tab.view.parentWidget().parentWidget()  # view → its stack → the table panel
    top = within(tab.view.viewport(), panel).top()
    save(grab(panel, QRect(0, 0, panel.width(), top + tab.view.visualRect(last).bottom() + 8)), "holdings-table")


@shot("confirm-dividend")
def confirm_dividend(s: Session) -> None:
    """Confirming a proposed dividend. The sample data has none pending, so this shot adds one for KO."""
    from datetime import date

    from trailhead.core.models import Dividend
    from trailhead.ui.dialogs.confirm_dividend_dialog import ConfirmDividendDialog

    s.ctx.repos.market.upsert_dividends([Dividend("KO", date(2026, 11, 27), D("0.51"), "yfinance",
                                                  date(2026, 12, 15))])
    tab = s.portfolio(sample_data.LONG_TERM)
    tab.reload()
    settle()
    h = next(h for h in tab.snapshot.holdings if h.symbol == "KO")
    (proposal, *_) = tab.model.pending_divs[h.key]
    dlg = ConfirmDividendDialog(s.ctx, tab.portfolio, h, proposal, parent=s.win)
    dlg.show()
    settle()
    save(grab(dlg), "confirm-dividend")
    dlg.reject()


# ---------------------------------------------------------------------------------------------- chapter 6
CASH_COLUMNS = {"name", "kind", "linked", "apy", "balance", "interest", "true_up", "action"}


@shot("cash-account-dialog")
def cash_account_dialog(s: Session) -> None:
    """New cash account, filled in for a savings account."""
    from trailhead.ui.dialogs.cash_account_dialogs import CashAccountDialog

    tab = s.portfolio(sample_data.CASH)
    dlg = CashAccountDialog(s.ctx, tab.portfolio, parent=s.win)
    dlg.show()
    dlg.name.setText("Joint savings")
    dlg.institution.setText("Credit union")
    dlg.apy.set_value(D("3.75"))
    dlg.balance.set_value(D(12000))
    settle()
    dlg.name.clearFocus()
    settle()
    save(grab(dlg), "cash-account-dialog")
    dlg.reject()


@shot("cash-table")
def cash_table(s: Session) -> None:
    """The accounts table with the savings account unfolded: its ledger, with the linked portfolio's trades."""
    from trailhead.portfolio_types.cash.table_model import COLUMNS as CASH_TABLE

    tab = s.portfolio(sample_data.CASH)
    trimmed_table(s, tab, CASH_COLUMNS, CASH_TABLE)
    tab.view.expand(tab.model.index(0, 0))
    settle()
    rows, idx = [], tab.view.indexAt(QPoint(1, 1))
    while idx.isValid():
        rows.append(idx)
        idx = tab.view.indexBelow(idx)
    last = rows[min(len(rows), 9) - 1]  # the account and its newest entries; the ledger runs on below
    panel = tab.view.parentWidget().parentWidget()
    top = within(tab.view.viewport(), panel).top()
    save(grab(panel, QRect(0, 0, panel.width(), top + tab.view.visualRect(last).bottom() + 8)), "cash-table")


@shot("true-up-dialog")
def true_up_dialog(s: Session) -> None:
    """True up, with the bank's balance a little above Trailhead's."""
    from trailhead.ui.dialogs.cash_account_dialogs import TrueUpDialog

    tab = s.portfolio(sample_data.CASH)
    v = tab.snapshot.accounts[0]
    dlg = TrueUpDialog(s.ctx, tab.portfolio, v, parent=s.win)
    dlg.show()
    dlg.actual.set_value(v.balance_on(sample_data.TODAY) + D("6.42"))
    settle()
    dlg.actual.clearFocus()
    settle()
    save(grab(dlg), "true-up-dialog")
    dlg.reject()


# ---------------------------------------------------------------------------------------------- chapter 7
@shot("splits-dialog")
def splits_dialog(s: Session) -> None:
    """Stock splits with one to review: SCHD's 3-for-1 split of October 2024 (a real one), while the sample
    Retirement portfolio held it. The sample data has no splits, so this shot adds Yahoo's record of it."""
    from datetime import date

    from trailhead.ui.dialogs.splits_dialog import SplitsDialog

    s.ctx.repos.splits.upsert_market([("SCHD", date(2024, 10, 11), D(3), "yfinance")])
    s.portfolio(sample_data.LONG_TERM)
    dlg = SplitsDialog(s.ctx, parent=s.win)
    dlg.show()
    settle()
    save(grab(dlg), "splits-dialog")
    dlg.reject()


# ---------------------------------------------------------------------------------------------- chapter 8
@shot("settings-dialog")
def settings_dialog(s: Session) -> None:
    """Settings at their defaults, with backups going to a NAS share. Without that, the folder would show the shot's
    temporary path, and the placeholder the real home folder."""
    from trailhead.ui.dialogs.settings_dialog import SettingsDialog

    st = s.ctx.repos.settings
    st.set("backup.dir", "/mnt/nas/Trailhead Backups")
    # The session runs offline and without notifications; show the defaults a user sees. The dialog is only shown
    # and cancelled, so nothing goes online.
    st.set("market.provider", "yfinance")
    st.set("alerts.desktop", True)
    dlg = SettingsDialog(s.ctx, parent=s.win)
    dlg.show()
    settle()
    save(grab(dlg), "settings-dialog")
    dlg.reject()


# ---------------------------------------------------------------------------------------------- store (metainfo)
def store_window(s: Session, page: str | None = None):
    """The whole window at the store size, on a portfolio (by name) or the Dashboard."""
    s.win.resize(*STORE_WINDOW)
    settle()
    if page is None:
        s.win.show_page("dashboard")
        settle(12)
        return None
    return s.portfolio(page)


@shot("store-positions")
def store_positions(s: Session) -> None:
    """Swing trades with NVDA selected: summary cards, the positions table and the detail pane's chart and ladder."""
    tab = store_window(s, sample_data.SWING)
    nv = row_of(tab, "NVDA")
    tab.view.setCurrentIndex(nv)
    tab._on_position_activated(nv)
    settle()
    rows = tab.view.header().height() + 5 * tab.view.rowHeight(nv) + 8  # all five open positions
    toolbar = within(tab.view, tab.splitter.widget(0)).top()
    total = sum(tab.splitter.sizes())
    tab.splitter.setSizes([toolbar + rows, total - toolbar - rows])
    settle(12)
    save(grab(s.win), "store-positions", STORE)


@shot("store-dashboard")
def store_dashboard(s: Session) -> None:
    store_window(s)
    save(grab(s.win), "store-dashboard", STORE)


@shot("store-performance")
def store_performance(s: Session) -> None:
    tab = store_window(s, sample_data.SWING)
    s.win.sidebar.set_collapsed(True)  # room for the P/L and Avg days columns
    tab.view_mode.set_value("performance")
    tab.group_by.set_value("strategy")
    settle(12)
    save(grab(s.win), "store-performance", STORE)


@shot("store-holdings")
def store_holdings(s: Session) -> None:
    tab = store_window(s, sample_data.LONG_TERM)
    s.win.sidebar.set_collapsed(True)  # room for the income columns
    tab.view.expand(row_of(tab, "KO"))  # its buy and the dividends it paid
    settle(12)
    save(grab(s.win), "store-holdings", STORE)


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
