# Implementation decisions

Choices made where PLAN.md / DESIGN_SYSTEM.md were silent or ambiguous.

## Phase 1 — Scaffold & design system
- **Python 3.13 via uv** (`.python-version`). The system Python is 3.14; 3.13 has the broadest wheel coverage for
  PySide6 / pyqtgraph / pandas. `requires-python` stays `>=3.12`.
- **Icons:** Lucide (`lucide-static@0.460.0`, ISC/MIT), bundled under `ui/theme/icons/` and tinted at runtime by
  replacing `currentColor` and setting stroke width 1.75.
- **Fonts:** static TTFs (Regular/Medium/SemiBold/Bold) of Inter 4.1 and JetBrains Mono 2.304, with their OFL files.
- **No global font-size in QSS:** a QSS `font-size` on `QWidget` overrides `setFont()`, so the base size comes from
  `QApplication.setFont(theme.font("body"))` and QSS only sets sizes for specific roles.
- **QSS `url()` icons** (combo arrows, checkbox tick) are written as tinted SVGs to the platformdirs cache folder.
- **KPI strip wrapping:** equal-width columns with balanced rows (10 cards → 5+5 instead of 7+3).
- **Ruff:** line length 120; `qss.py` is exempt from E501.

## Phase 2 — Core & data
- **`core/snapshot.py`** (not in the PLAN tree) holds the market-aware evaluation: lot/position views, open risk,
  actions and portfolio totals. `positions.py` stays market-free (trades → lots → positions only).
- **No quote yet:** valuation falls back to the lot's entry price ("mark"), so portfolio value equals cost basis and
  unrealized P/L / R show "—" until a price exists.
- **Position stop distance in R** uses the R of the lot that owns the highest stop; the target distance uses the R
  of the lot that owns the lowest next target.
- **Position "R now"** = Σ unrealized P/L / Σ(remaining × R) of the open lots.
- **STOP_HIT on a position row** aggregates the remaining shares of every lot whose stop is hit.
- **Action priority:** STOP_HIT > SELL_TRANCHE > RAISE_STOP.
- **Dividends belong to a position** when their ex-date (or event date if there is no ex-date) falls between the
  position's open and close dates.
- **Stats rounding:** values are kept exact (Decimal) and only rounded for display; expectancy uses only lots with
  a defined R.
- **Decimal storage:** Decimals are bound as TEXT; SQLite's NUMERIC affinity stores them as REAL/INTEGER and they
  are read back through `str()` so cents-precision values round-trip exactly.
- **Migration 002** adds `quotes.pinned` (pinned manual overrides) and `dividend_reviews` (dismissed dividend
  proposals). `alerts_log`'s UNIQUE constraint does not deduplicate NULL `lot_id`s, so `AlertRepo.insert_if_new`
  checks with `IS` comparisons first.
- **SELL validation** lives in `TradeRepo` (no oversell, no sell before its lot's BUY, symbol must match the lot).
  `add_many` inserts a split sell atomically.

## Phase 3 — Trade entry & table
- **Child rows** (trades and stop changes) span the full row and are painted as a fixed-width segment line
  (date · ▲BUY/▼SELL · #id · shares @ price · stop / lot · R/risk or P/L/R · strategy · notes), matching the §7.1
  mock, instead of reusing the parent columns.
- **"Open" filter** = open positions plus positions closed in the current month (the §7.3 default).
- **Row click** toggles expansion after the double-click interval so a double-click can open the detail pane (parent)
  or edit the trade (child) without toggling twice.
- **Numeric inputs** use a validated `QLineEdit` (`NumberEdit`) rather than `QDoubleSpinBox`, so fields can be blank
  and show placeholders; it still accepts typed input only, uses the mono font and selects all on focus.
- **Warnings don't block:** when sizing warnings exist, the primary button reads "Save anyway". STOP_INVALID blocks.
- **Split sells** show the FIFO split plan in the dialog with a "Split across lots" checkbox (checked by default).
  Editing an existing SELL never splits.
- **Cash dialog** stays open after adding an entry and shows the ledger with delete buttons.
- **Stop dialog / price override** were added now (small) since the context menu needs them; `Set stop…` records
  `LADDER_CONFIRMED` when the value equals the ladder stop, else `MANUAL`.
- **UI state** kept in settings: `ui.column_state.<pid>` (header state incl. sort), `ui.tab.<pid>` (period, stats unit,
  filter, splitter), `ui.last_page`, `ui.window_geometry`, `ui.table_density`.
- **Shortcuts** use window context (not application) so they don't fire while a modal dialog is open.

## Phase 4 — Market data
- **Providers return `list[Bar]`** instead of a pandas DataFrame from `history()`, so the service and repos stay
  pandas-free; yfinance's frames are converted inside `YFinanceProvider`. Provider prices are rounded to 4 decimals.
- **Sectors are mapped to S&P (GICS) names** (Yahoo "Technology" → "Information Technology", etc.).
- **Dividend yield** = `dividendRate / currentPrice` when available (Yahoo's `dividendYield` field changed units
  between versions), else `trailingAnnualDividendYield`.
- **History start** = min(earliest entry date of the position, 1 year back), so the high-water mark covers the whole
  holding period; afterwards it is incremental, and today's partial bar is re-fetched on each refresh.
- **Profile once per day** is keyed on `instruments.updated_at`; **dividends once per day** on the
  `market.div_checked` setting.
- **Refresh status** is stored in the `market.status` setting (last attempt, last success, errors). The chip is
  green when the last success is ≤ 1 trading day old, amber when stale or when the latest attempt failed.
- **Timeouts:** yfinance calls pass `timeout=10`; each provider call is retried once (`with_retry`).
- **Worker threads open their own SQLite connection** (WAL allows concurrent readers/writers); the UI connection
  re-reads after `market_updated`.
- **"Manual prices only"** provider option for fully offline use.
- **Settings dialog** was implemented in this phase (all keys from PLAN §5 plus `alerts.open_risk_warn_pct`).

## Phase 5 — Strategy UX & alerts
- **Inline action buttons:** hovering a row replaces the Action badge with **Confirm stop** (amber, when a
  RAISE_STOP is due) and **Record sell** (when SELL_TRANCHE or STOP_HIT is due). Clicks are handled in the
  delegate's `editorEvent` and do not toggle row expansion.
- **Confirm stop** writes one `LADDER_CONFIRMED` stop change per lot with a RAISE_STOP action, dated today.
- **Record sell** pre-fills lot, suggested shares (tranche, or all remaining shares of hit lots) and last price.
- **TARGET_REACHED** fires when a lot's highest reached milestone (≥ M1) still has a pending sell or stop raise; its
  level is that milestone's trigger price, so it fires once per milestone.
- **NEAR_STOP** is not raised when STOP_HIT already applies to the lot.
- **EARNINGS_SOON** has no lot; its level is the earnings date encoded as `yyyymmdd`, so it fires once per date.
- **Alert evaluation** runs (debounced 250 ms) after market refreshes, data changes and settings changes, for every
  non-archived stock-trading portfolio. New alerts: toast (first 3), desktop notification (first 5, if enabled),
  bell count, and the row already shows the STOP HIT / action accent.
- **Notifications** run on a daemon thread via `DesktopNotifierSync`; if that fails, a `QSystemTrayIcon` balloon is
  shown from the GUI thread.
- **Alerts drawer** lists unacknowledged alerts (toggle to include acknowledged), grouped by severity; clicking an
  alert selects that position.
- `alerts/engine.py` imports `ui/format.py` for message text; that module is pure Python (no Qt).

## Phase 6 — Dashboard & charts
- **`core/equity.py`** rebuilds the daily equity curve: cash(d) + Σ open shares(d) × close(d), carrying the last
  close forward, valuing at entry before any close exists, and using the live quote on the last day. Weekends are
  skipped. Deposits/withdrawals form the step line.
- **Candle x-axis is a bar index** (no weekend gaps) with date tick labels. Stop and target lines count toward the
  y auto-range so they are always visible; the R-ladder lines do not.
- **The R ladder on the chart** shows −1R, −0.5R, 0, 1R, 2R, 3R, 6R and continues to the next milestone (9R, 12R …)
  for the lot that owns the position's stop.
- **Detail pane** opens on double-click (or Ctrl+J) in the bottom splitter and remembers its size. Missing history
  is fetched in the background (`MarketService.fetch_history`) and the chart redraws when it arrives.
- **Ladder cards** list milestones M1 → next target (✓ reached, ◆ next, ○ pending), sold vs expected shares, the
  ladder stop, and Confirm / Record sell buttons.
- **Sector donut** is painted with QPainter (PyQtGraph has no pie item); it uses only the categorical palette.
- **Dashboard** has a portfolio selector (stock-trading portfolios) and its own period filter; with more than one
  portfolio a cross-portfolio total is shown via each type's `summary_metrics()` (since replaced by
  `dashboard_summary()` built from `load()`).
- **pyqtgraph 0.14** crashes on `BarGraphItem` with empty `pens`/`brushes` lists; empty data is set without them.

## Phase 7 — Dividends, backup & import
- **Dividend eligibility:** shares held at the end of the day before the ex-date (`core/dividends.py`); future
  ex-dates are not proposed. A proposal is resolved when a DIVIDEND cash event links to it (`symbol` +
  `dividend_ex_date`) or it is dismissed (`dividend_reviews`, migration 002).
- **Accepted dividends** are dated on the pay date when known and not in the future, else the ex-date. The amount
  is editable before accepting. The Data menu shows the pending count; a toast announces new proposals after a
  refresh.
- **Automatic backup:** on close and at most once per day while running (hourly check, `backup.last_auto`).
  An unavailable folder (e.g. NAS not mounted) gives a warning toast and never blocks.
- **Restore:** validate (integrity, expected tables, schema version) → safety backup into
  `<backup dir>/pre-restore/` → copy the backup into a staged file with the SQLite backup API → close → remove
  `-wal`/`-shm` → swap → reopen (migrations run) → rebuild every page in place (no restart).
- **JSON import** runs in one explicit transaction and inserts BUYs before SELLs so lot ids can be remapped;
  any error rolls the whole import back. Name clashes become "Name (imported)", then "(imported 2)", …
  Instruments are only added when unknown locally.
- **Legacy CSV import** targets the currently open portfolio; dates accept ISO and US formats; rows with spreadsheet
  errors, missing shares/price or an invalid stop are skipped and listed in the result dialog.
- **Tests never touch the network or the real Documents folder:** the UI fixture forces the manual provider and a
  temp backup folder.

## Phase 8 — Packaging
- **App id** `io.github.trailhead.Trailhead` is a placeholder reverse-DNS id; change it (desktop file,
  metainfo, icon names, manifest, `setDesktopFileName`) once the project has a real home page / repository.
  The metainfo also lacks a homepage URL and developer info (AppStream reports these as warning/info).
- **Flatpak:** `org.kde.Platform//6.11` + `io.qt.PySide.BaseApp//6.11` (PySide6 6.11 from the base; Python 3.13
  from freedesktop 25.08). Python dependencies are pinned wheels with sha256 in `python3-deps.json`, generated
  from `uv export` by `gen_python_deps.py` (wheels for x86_64 and aarch64; hatchling included so the app installs
  offline). Permissions: network (prices), `--filesystem=home` (backup folder / NAS under home, import/export),
  notifications, Wayland with X11 fallback.
- **Not verified here:** `flatpak-builder` and the KDE 6.11 SDK are not installed on the dev machine, so the
  Flatpak manifest was written and its desktop/metainfo files validated, but not built.
- **PyInstaller:** one-folder spec; excludes unused Qt modules and pyqtgraph examples. Smoke-built and launched on
  Linux (≈ 336 MB, dominated by curl_cffi, libpython, ICU and OpenBLAS). The Windows build must be run on Windows.
- **Icon:** candles between an amber stop line and a cyan target line, from the design tokens; SVG plus PNG sizes and
  a Windows `.ico`.

## Changes after release
- **No available-cash check on trades (2026-11-20, user request).** Entering a BUY never requires or warns about
  available cash; `EXCEEDS_CASH` was removed from `core/sizing.py` and PLAN §6.4. (Superseded below: cash no
  longer goes negative.)
- **Level pills show price and % distance only (2026-11-20, user request);** the R distance moved to the tooltip
  context and the Stop / Next target columns were narrowed to 142 px.
- **Trade rows are column-aligned (2026-11-20, user request),** replacing the spanned free-form line from phase 3.
  Each value sits under the heading it belongs to and other cells stay blank: BUY → date, ▲ BUY #id, strategy/TF,
  remaining/original shares, entry (Avg entry), current stop, lot R, lot unrealized P/L, lot open risk, days;
  SELL → date, ▼ SELL #id, lot #, shares, exit price (Last), realized R (R now), realized P/L; stop changes →
  date, ■ STOP, lot #, new stop, reason (Action). Notes appear in the Action column; R/share and initial risk are in
  the BUY row tooltip. Saved column layouts get the new default widths once (`ui.columns_rev.<pid>`).
- **Per-stock trade numbers (2026-11-20, user request).** BUYs and SELLs are numbered separately for each symbol
  (BUY #1, #2 …; SELL #1, #2 …) in trade-date order, ties by entry order, across all positions of that symbol in the
  portfolio. "lot #n" is the BUY number. Numbers are derived (`trade_numbers()` in `core/positions.py`), never
  stored, so a back-dated trade renumbers later ones. Database ids remain internal.
- **No cash in a Stock Trading portfolio (2026-11-20, user request; replaces the short-lived "cash never negative"
  ledger).** A stock-trading portfolio tracks positions that may be spread across accounts, not an account balance.
  Portfolio value = market value of open positions; % of portfolio is each position's share of that. There are no
  deposits/withdrawals: the Cash button and Ctrl+D are hidden via `PortfolioType.has_cash_ledger = False`
  (the cash dialog is kept for the future Cash portfolio type). Deposits already stored are ignored, not deleted.
  Dividends are still recorded per stock (Dividends KPI card, position Total P/L) so they can later be routed to a
  Cash portfolio. The dashboard's equity curve became a **cumulative P/L curve** (realized + unrealized at daily
  closes + dividends, rebased to the period start).
- **Dividends confirmed from the Action cell (2026-11-20, user request).** Pending dividends are assigned to the
  position that held the shares the day before the ex-date and shown as a "Dividend $x" badge (info color) when no
  strategy action is due; hovering shows **Confirm div** (one click, proposed amount, dated on the pay date when
  known). Editing or dismissing stays in Data ▸ Pending dividends.
- **Stop-outs ask for the actual sell price (2026-11-20, user request).** When a stop is hit, the Action cell / lot
  card button is **Record stop-out**: a small dialog pre-filled with the stop price and today's date sells all
  remaining shares of the hit lots at the entered price (note "Stopped out"). Action column widened to 260 px.
- **Exit plans per BUY (2026-11-20, user request).** "1-3-6" (existing ladder, unchanged, default for new and existing
  lots) and "1-2-3" (¼ at 1R/2R/3R; stop → BE at 1R, 1R at 2R, 2R at 3R, then 1R below each new whole R). Stored in
  `trades.exit_plan` (migration 003; NULL = 1-3-6), exported/imported in JSON, editable on the BUY. Shown in the
  Strategy / TF column, BUY rows and lot cards. Next target = next whole R regardless of whether action is due.
- **Threading fix (2026-11-20):** `MarketService` resolves the provider (which reads settings) on the UI thread before
  submitting a job; worker threads never touch the UI thread's SQLite connection. This removed an intermittent
  segfault. Late history callbacks are ignored once the detail pane is hidden.
- **Manual sector (2026-11-21, user request).** Right-click › Edit sector… or double-click the Sector cell. The
  value is stored with `instruments.sector_manual = 1` (migration 004) and refreshes keep it; "Clear (use provider)"
  unlocks it. The refresh now also covers any traded symbol that still has no sector (even long-closed positions),
  and the trade dialog's symbol lookup saves the profile it fetched.
- **Only BUY / SELL rows under a position (2026-11-21, user request).** Stop changes are no longer child rows; each
  BUY row's tooltip lists its stop history and the context menu offers "Undo stop change". BUY rows show the shares
  bought (not remaining).
- **Stop changes back as rows, with a toggle (2026-11-26, user request; reverses the entry above).** Each stop change
  is a child row after the same day's trades: date, "▲ STOP #lot" in the stop colour, the new stop under Stop, and
  "from <previous> · ladder|manual" in italics under Strategy; its tooltip says what the new stop locks in (break-even,
  +xR) on the shares still held. View › Show stop changes (on by default) hides them again; remembered per portfolio
  in `ui.tab.<pid>.stop_rows`. Del on a stop row undoes that stop change (after confirming); the context menu's
  Record sell / Set stop target its lot. The BUY row's tooltip keeps the full stop history.
- **Stop-outs are flagged (2026-11-21, user request).** `trades.exit_reason = 'STOP'` (migration 005, backfilled from
  the earlier "Stopped out" note). Set by Record stop-out, or by the SELL dialog's "Stop-out" checkbox, which ticks
  itself when the price is at or below the lot's current stop (until the user changes it). Shown as a red STOP-OUT
  badge in the SELL row's Status cell.
- **Dashboard redesign (2026-11-23, user request).** Chosen from three mockups: a summary band (total value of all
  portfolios, today's change, period P/L, period income) with a short cumulative P/L chart (all portfolios solid,
  each portfolio dashed when there are several); a Portfolios table (Value, Share, Today, P/L, Unrealized, Income,
  Open risk, Trend; Total row when there are several; double-click/Enter opens the portfolio); and a right rail with
  **Today** (5 biggest % moves across all holdings; needs attention: stop hits, sells and stop raises due, open risk
  over the limit, missing prices, earnings in the next 60 days (widened from 30 on 2026-11-23), or "on plan") above **Allocation** (by portfolio or
  sector). Period is a MTD / QTD / YTD / 12M / All switch. A portfolio value view of the chart was considered and
  left out for now (cleaner with P/L only). Each type supplies a `DashboardSummary` via
  `PortfolioType.dashboard_summary()`; cross-portfolio sums live in `portfolio_types/totals.py`. The KPI strip,
  position bars and sector donut are no longer on the Dashboard; the R histogram moved to the Stock Trading page as an
  "R distribution" panel beside the KPI cards, following their Period and Lot / Position switches.
- **Performance view (2026-11-23, user request).** The Stock Trading table panel has a **Positions | Performance**
  switch. Performance compares closed trades grouped by **Strategy, Time frame or Exit plan** (one grouping at a
  time; tags come from each BUY, so lots are the natural unit; in Position mode a position whose lots differ is
  "Mixed"). Columns: Closed, Open, Win % (W–L), Avg win / Avg loss (R), Profit factor, Expectancy ± 2 standard
  errors with a range plot on a shared axis, StDev, R / StDev, P/L (closed trades only), Avg days; "(none)" row for
  untagged trades; total row last. Groups with fewer than 10 closed trades get a LOW SAMPLE badge. Default sort is
  most closed trades first; headers sort. Selecting a row points the R distribution panel at that group. It follows
  the Period and Lot / Position switches; the view and grouping are remembered per portfolio; Export CSV exports the
  performance table while it is shown. Grouping logic: `core/performance.py`.
- **Performance view: Strategy × Time frame, R strip, SQN (2026-11-26, user request).** A fourth grouping,
  **Strategy × Time frame**, lists each strategy followed by its time frames (indented, same columns; header sorts
  each level separately, total stays last). A nested row's name for selection, the histogram title and CSV is
  "Strategy · Time frame". The Range column became **R range**: top lane one dot per closed trade at its R (green
  win, red loss), bottom lane the expectancy as a diamond with its ± 2 SE range as a capped error bar (a filled bar
  with a dot read as a slider); a legend for both sits in the toolbar while the table is shown; the shared axis covers every trade
  (clamped to −4R…+10R). New **SQN** column (Van Tharp): √min(N, 100) × expectancy ÷ StDev, with Tharp's rating
  word underneath; muted under 30 trades, where Tharp says it isn't reliable. SQN is the expectancy divided by its
  standard error, so SQN > 2 ⇔ the ≈95% bar clears 0. SQN replaces the table's R / StDev column (R / StDev × √N); the
  R / StDev KPI card stays.
- **Long-term Holdings portfolio type (2026-11-24, user request).** For buy-and-hold stocks, ETFs, income
  investments (REITs, bond funds …) and precious metals. No R multiples, ladder or risk settings (the portfolio
  dialog hides Max amount / Risk %; `PortfolioType.uses_risk_settings = False`). Migration 006 adds
  `trades.asset_type` (Equity, ETF, Income, Precious metals, Other; chosen on each BUY, prefilled from the holding),
  `trades.target_price`, `trades.drip`, and `instruments.ex_div_date / div_pay_date` (from the provider's calendar).
  - **Stop and target are optional and belong to the holding.** They are stored on its open BUY lots
    (`initial_stop`, `target_price`) and set together (Set stop & target…, or the BUY dialog), so a stop may sit
    above cost (trailing a winner). `TradeRepo` only requires a stop below the price for `stock_trading`
    portfolios. Stop hit / target reached show as a status badge, a row bar, the Action cell (Record sell), the
    Dashboard and desktop alerts.
  - **Metrics** (`core/holdings.py`): total return = unrealized + realized + dividends received; total return % =
    total return ÷ money invested (every BUY except DRIP buys). Estimated annual income = shares × annual dividend
    per share (provider's forward rate, else the last 12 months of ex-dates). Yield on cost = income ÷ cost basis
    of the shares held (reinvested shares included, the brokerage convention); current yield = income ÷ value.
    Next dividend = the announced ex-date, or the pay date once ex has passed, else projected from the median gap
    of the last payments (shown with "~"). Dividend history is now fetched 400 days back for every symbol.
  - **Dividends:** pending dividends work as in Stock Trading, but **Confirm div** (and Accept… in Data ▸ Pending
    dividends) opens a dialog: amount, received-on date, and **Reinvest (DRIP)** with the shares received and the
    price (pre-filled with the close on the pay date and amount ÷ price). It records the DIVIDEND cash event plus a
    `drip` BUY dated on the pay date that inherits the holding's type, stop and target. Reinvest is pre-ticked
    for holdings that reinvested before. Dividends are child rows (◆ DIV) under the holding, before the DRIP buy
    they paid for, and can be deleted from the context menu (the DRIP row is separate).
  - **Page:** KPI cards (value, total return, unrealized, est. annual income, yield on cost, dividends received
    and realized P/L for the period, next dividend) with an Allocation by type panel; a holdings table (type,
    shares, avg cost, last, market value, unrealized, dividends, total return $ / %, yield, YoC, income / yr,
    next div, stop, target, action; sector, cost basis, realized and days are optional columns). Sells are
    split across lots FIFO automatically. Detail pane since 2026-12-01 (see below).
  - **Dashboard:** open risk is "—" for this type; the sector allocation falls back to the investment type for
    ETFs and metals; attention lists stop / target hits, dividends to confirm (one line when there are 3 or
    more) and announced ex-dividend dates in the next 14 days.
- **Symbols the data provider spells differently (2026-11-24, user request).** Yahoo writes share classes with a
  dash (BRK-B), and its search does not find BRK-B for "BRK.B", "BRK/B" or "BRKB". `symbol_variants()` turns
  those spellings into the dash form; each variant is checked with the provider's profile and, if known, listed
  first as a "Likely match", followed by Yahoo search results (equities, ETFs, funds; no options, futures or crypto).
  The picker (`SymbolPickerDialog`) also searches by company name. It appears (1) in the trade dialogs: when a NEW
  symbol is unknown a "Find symbol…" link shows, and saving a BUY pops the picker once ("Keep BRK.B" saves it as
  typed); (2) for existing positions: right-click ▸ Change symbol…, and on a Long-term holding with no price the
  Action cell shows "No price" with a Find symbol button (not in manual mode). Choosing renames the symbol in
  trades, dividends, dividend reviews and alerts in every portfolio (`TradeRepo.rename_symbol`; a manual sector
  moves with it) and starts a price refresh.
- **Stock splits (2026-11-24, user request).** Stored trades keep the values as typed. Splits are recorded per
  portfolio (migration 007, table `splits`) as APPLIED (earlier trades are shown and computed in post-split
  shares: shares × factor, price / stop / target ÷ factor, cost unchanged; `core/splits.py`) or IGNORED (the user
  entered them split-adjusted). Adjustment happens when a portfolio is loaded (both types, pending dividends,
  P/L curve), so it can be undone; the data provider's prices and per-share dividends are split-adjusted, which
  the adjusted trades now match. `TradeRepo` validates sells in post-split shares. Yahoo's split history
  (`market_splits`) is fetched daily per symbol and a split on which shares were held is proposed, never applied
  silently: Data ▸ Stock splits (count in the menu, toast when new), a "Split 50-for-1?" action on Long-term
  rows, right-click ▸ Stock splits…. Ratios that aren't whole (FDX 1.241, GE 1.253) are Yahoo's way of recording
  spin-offs: they are flagged "probably a spin-off" with Already in my numbers as the default. Editing a trade
  opens it as typed. Long-term holdings show applied splits as ⇄ SPLIT child rows; trade tooltips say "Entered as
  …". The Stock Trading trade dialog does not convert a back-dated sell typed in pre-split shares (the repo still
  refuses an oversell); the Long-term dialog does.
- **Spin-offs (2026-11-24, user request; e.g. FDX → FDXF on 2026-06-01).** Long-term Holdings: right-click ▸ Record
  spin-off…, the "Spin-off Jun 1?" action, or Record spin-off… in Data ▸ Stock splits. The user enters the new
  symbol (same portfolio), the shares received and the % of cost moved, pre-filled from Yahoo's price factor
  (1 − 1/1.241 = 19.42%; the user chose this default over entering Form 8937 figures). Stored: a `spinoffs` row
  (migration 008) and the new company's shares as a real BUY lot (`trades.spinoff_of`) dated on the ex-date with
  the moved cost, so it can be sold. Derived at load: parent lots held the day before get a per-share basis cut
  (`Lot.basis_cuts`; `Lot.entry_at(d)` so sells before the ex-date keep the full cost); invested moves with the
  cost, so total value / return don't jump and invested is unchanged. Yahoo records spin-offs as odd-ratio
  'splits' and scales the parent's earlier closes and per-share dividends by that factor: recording the spin-off
  marks the 'split' done and undoes the scaling for that portfolio (pending FDX dividends from before June are
  proposed at the real $1.45, not 1.1684; the Dashboard curve uses unscaled closes and moves cost on the ex-date).
  Shown as a ⑂ SPIN-OFF row under the parent and ▲ SPIN-OFF on the new lot; undo from the row's context menu
  (refused once the new shares have sells). Cash in lieu of fractional shares is not modelled. Exported/imported
  in JSON.
- **Spin-offs in Stock Trading (2026-12-01, user request; his FDX lot held into FDXF).** Same dialog and storage
  (right-click ▸ Record spin-off…, or Data ▸ Stock splits). The parent lot is worked in its post-spin-off prices:
  from the ex-date its entry, initial stop, recorded stops and so its ladder are × (1 − cost %) (FDX 372 / 334 →
  299.76 / 269.14), and its earlier closes and chart bars are rescaled the same way (Yahoo's own ×1/1.241 undone,
  the user's cost % applied), so milestones already reached stay reached. Stops stored before the ex-date are kept
  as typed and scaled at load; a back-dated stop is stored in that day's prices. Realized P/L stays in dollars
  (`Lot.entry_at`): sells before the ex-date keep the full cost. Initial risk moves with the cost: the parent keeps
  R × (N − cost moved / entry), i.e. full R on shares sold before; the new company's lot (its own lot, same
  strategy / time frame / exit plan, ▲ SPIN-OFF) gets entry and initial stop = Σ held × price × cost % / shares
  received, so the two lots' initial risk adds up to the original. A stop already raised on the parent carries to
  the new lot the same way (stop change on the ex-date). The new lot's ladder starts fresh from the ex-date. The
  Dashboard P/L curve uses real closes and the cost move, as in Long-term. Undo from the position's context menu.
- **Cash portfolio type (2026-11-26, user request).** Each row is a cash account or pool of cash: **Savings** (APY
  entered by the user) or **Money market fund** (symbol; 1 share = $1; its yield is Yahoo's `yield`, refreshed
  with prices, unless "Enter the yield myself" is ticked). No checking type (user's choice). Migration 009 adds
  `cash_accounts`, `cash_rates` (dated rate history, source MANUAL or the provider), `cash_txns` and `cash_links`;
  logic in `core/cash.py`, the type in `portfolio_types/cash/`. Yahoo has no dividend history for money market
  funds (checked: SPAXX, VMFXX, SWVXX, FDRXX), so funds accrue like savings at their yield.
  - **Opening:** an account is opened with today's balance (an OPENING entry; user's choice over entering history).
  - **Moving money:** deposit, withdrawal, transfer between accounts (stored as a linked pair; deleting one side
    deletes both; deleting an account turns the other side into a plain deposit / withdrawal). Header button
    **Move Money** (Ctrl+D) and **New Account** (Ctrl+N) replace Cash / New Trade on this type's page
    (`PortfolioType.cash_label`, `entry_label`).
  - **Interest is proposed, never posted** (user's choice). Interest is paid monthly on the account's payout day
    (default: month end). Expected interest = daily compounding at `(1+APY)^(1/365)−1` on each day's end-of-day
    balance, using the rate in effect that day; the first period starts on the opening day. Each payout date with
    no INTEREST entry shows as "Interest Oct 31 ~$81.40" with a Confirm interest button; the dialog takes the
    statement amount and date, or **Skip this month** (records $0 so it isn't proposed again).
  - **True up:** enter the bank's balance on a date; the app shows its own balance then and the difference, booked
    as **Interest** (default when positive) or **Adjustment**, and stores the stated balance on that entry
    (`true_up_balance`; a $0 adjustment when it matched). A true-up settles every payout period ending on or
    before its date (the difference includes interest the bank had paid). Accounts not trued up (or opened) in 30
    days show "True up due" and a Dashboard line; a later edit before the true-up date shows the drift in the
    Last true-up tooltip.
  - **Page:** KPI cards (total cash, weighted APY with the estimated yearly interest, interest earned and yield
    earned in the period, net flows, interest to confirm) and an accounts table (type, institution · symbol,
    linked portfolios, APY, change over the period, balance, interest, yield earned = interest ÷ average daily
    balance annualized, last true-up, action) whose child rows are the ledger, newest first, with the running
    balance. Right-click: Move money, Confirm interest, True up, Change rate (dated), Edit / Delete account.
    Closed accounts are kept (hidden unless All; no interest proposed).
  - **Linking (Stock Trading and Long-term).** From the Cash page: **Link portfolio** (toolbar), right-click ▸
    Link portfolio…, or double-click the Linked to cell (added 2026-11-26 because the portfolio-settings route
    wasn't discoverable); it lists current links with Unlink. The portfolio dialog's **Settles in** also picks an
    account (any Cash portfolio) and a **From** date. From that date its sells (+proceeds), buys (−cost) and confirmed cash
    dividends (+) are **derived from the trades at load time, not copied** into the ledger, so editing a trade
    fixes the balance; they appear in the ledger tagged with the portfolio's name and are edited there. A
    dividend fully reinvested (DRIP buy of the same cost on its date) and spin-off shares move no cash; a partial
    reinvestment shows both lines and the remainder settles. One account can serve several
    portfolios. The cash balance is **not** part of Deployed / Max; the linked portfolio's page shows a "Cash ·
    Schwab sweep $10,000" chip (click opens the Cash page). A buy larger than the account's balance shows a
    warning in the trade dialog but is never blocked (keeps "no cash check on trades").
  - **Dashboard:** value = total balance; P/L and income = interest received in the period (stock dividends stay
    in their own portfolio, so nothing is counted twice); attention lists interest to confirm, true-ups due and
    balances below zero. JSON export/import includes accounts, rates and the ledger (links are not exported; a
    transfer to another portfolio's account becomes a deposit / withdrawal).
- **Dashboard layout (2026-11-26, user request).** The right rail (fixed 340 px; it clipped at the window edge and
  left empty space under a short portfolio table) is gone. The Portfolios table spans the full width, and under
  it three equal panels share a row: **Today's biggest moves**, **Needs attention** (coming up, all portfolios)
  and **Allocation** (by portfolio or sector).
- **Bullion in ounces (2026-11-26, user request: "just an oz unit tied to the metal's price").** In the
  Long-term trade dialog a **Held as: Ticker symbol | Bullion (oz)** row, shown only when the investment type is
  Precious metals (and on a sell when bullion is held; user request the same day); Bullion picks Gold, Silver, Platinum or
  Palladium and takes **Ounces** (troy oz of pure metal, worked out by the user) and **Price / oz** (premium
  included). Stored as an ordinary lot whose symbol is the metal's Yahoo front-month futures symbol (GC=F, SI=F,
  PL=F, PA=F; close to spot, priced by the normal refresh, no dividends or splits), type Precious metals; no
  migration (`core/metals.py`). Shown as "Gold" with "5 oz" in the table, Dashboard and toasts; search matches the
  metal name; Find symbol, spin-off, dividends, splits, Change symbol and Edit sector are not offered for metals.
  No coin / bar presets or premium tracking.
- **Discord alerts (2026-11-26, user request).** Alerts can also go to a Discord channel through a webhook, so
  they reach the phone. The user picks which **categories** are sent; target alerts split into "sale suggested"
  (a tranche is due, or a Long-term holding hit its target) and "raise stop only", so the default can be as
  narrow as Stop hit + Target: sale suggested. Sent once per alert, from the same dedup as the bell, and only
  while the app runs (a headless `--check-alerts` for a timer is still a possible follow-up). No new dependency
  (stdlib `urllib`); `post()` refuses anything that isn't a Discord webhook URL; messages never @mention. The URL
  is stored in the local settings table like other settings and shown masked.
- **Hover price peek (2026-11-27, user request: a chart of the price against the stop and next target without
  cluttering the table).** Resting the mouse on a holding's **Symbol** cell for 450 ms (Stock Trading and
  Long-term) shows a read-only card beside the row: symbol, name, last and day %, about 3 months of daily candles
  (`CandleChart(compact=True)`: no volume, crosshair, readout or R ladder) with the STOP and TGT pills and the
  entry (Avg / Avg cost) line, and a footer in words: "−4.2% to stop", "+8.9% to 2R target", "Stop hit · …",
  "Target reached", "No stop set". Only the Symbol cell triggers it, so moving across the table doesn't flash
  cards; once one is showing, moving to another symbol switches at once. It hides on leaving the cell, clicking,
  scrolling, typing, a refresh or the window losing focus, and replaces the symbol cell's tooltip (the name is in
  its header). Bars come from local `price_history`; a symbol missing them gets one background fetch per session.
  Closed positions show the chart up to the close date with the entry line only. The Stock Trading card points to
  the detail pane ("double-click for the full chart"); Long-term has one since 2026-12-01.
  Same day (user request): the peek's candles run to the right edge, with the stop / target / entry prices as tags
  on the price axis instead of labels on the lines; both candle charts draw a subtle magenta **18-day SMA**
  (new `sma` chart token, Trailhead only, so not mirrored to the house style); the peek loads a month more history
  so the average spans its whole width.
  Entry line (same day, user question "why do only some charts show the entry?"): it used to be drawn but never
  stretched the price range, so an entry outside the shown prices was silently off-chart. Now an entry within 25%
  of the shown price span (candles plus stop and target) stretches the range and is drawn; one further away (an
  old Long-term average cost, a swing trade that has run) is a tag pinned to the top or bottom-left edge,
  "▼ Avg cost 60.00 · −20.2%" (distance from the last close), so the candles are not squashed. Both charts.
  The candle item now reports `dataBounds`, so the y range fits only the bars in view (the peek's warm-up bars
  had been stretching it; the full chart now refits when panned).
- **Position size in multiples of 4 and a fresh price in the trade dialog (2026-11-27, user request).** Profits
  are taken in quarters, so the suggested size is now the most shares whose risk stays within the per-trade
  budget, **rounded down to a multiple of 4** (342 → 340); never rounded up over the budget. If the budget covers
  fewer than 4 shares the plain count is suggested and the link says "(too few to split in quarters)". Still
  offered through the **Use suggested** link (user choice), not filled in automatically. Entering a symbol in a
  new trade now also fetches its **current price** from the provider (`MarketService.fetch_quote`, stored like a
  refresh, so a held symbol's quote is updated too; a pinned manual price is kept) and fills Price / Sell price
  unless the user typed one. Once per symbol per dialog; offline or in manual mode the stored price stays.
  Follow-up (same day, user request): once the size is set (Use suggested, or Enter in Shares on a buy), focus
  moves to **Price** with the fetched quote selected, since the actual fill price is typed after the order
  executes. Enter in Shares therefore no longer saves a buy. The link reserves room for its focus ring (it was
  clipped to "Jse suggested" when focused).
- **Funds priced once a day on the candle charts (2026-11-27, user report: VWEAX's hover chart was solid
  green).** Mutual funds have one NAV a day, so Yahoo's bars are open = high = low = close. Each wick was a
  zero-length line, which Qt paints as garbage when recorded in a QPicture (it filled the whole plot). Wicks are
  now skipped when high = low, and when every bar is flat the chart draws an `accent` closing-price line instead
  of candles (they'd only be identical green ticks). The SMA, level lines and entry tag work as before.
- **Child-row numbering and the Stop column (2026-11-27, user request).** In Stock Trading the number after
  BUY / SELL / STOP used to mean different things (BUY and STOP: the lot; SELL: the sale within its lot). It now
  counts that kind of event across the whole position in date order (SELL #3 = the 3rd sale, STOP #2 = the 2nd
  stop change, whichever lot), and the lot is in the Status column on every child row ("lot #1"; a stop-out sell
  keeps its Stop-out badge). The Stop column reads as the stop's history: the BUY row shows the lot's **initial**
  stop (it showed the current one, so PSX listed 204.84 three times), each STOP row the stop it set, and only the
  stop still in effect is in the `stop` colour; the position row keeps the current stop pill. Long-term
  holdings still number sells per lot.
- **Ladder stop history dated by trigger (2026-11-27, user request).** Confirm used to save one stop change
  dated today at the current ladder stop, so trades entered after the fact (PSX) showed a single jump
  (140.84 → 204.84 "on 11/23") instead of −0.5R, break-even, 3R. Now Confirm saves **one raise per milestone the
  stop is behind**, each dated the first day the price **closed** at or above that milestone's trigger (see the next
  entry; never before the latest stop change already recorded). Milestones that leave the stop where it
  was (1-3-6 at 3R) add no row. Right-click ▸ **Rebuild stop history from ladder…** replaces a lot's
  ladder-confirmed changes with those steps after showing old and new, keeping stops set by hand; it works on
  closed positions too. Raises dated before an applied split are stored in that day's prices. Logic in
  `core/r_engine.py` (`ladder_stop_steps`, `steps_to_record`) and `stock_trading/service.py`
  (`stop_history_plans`, `apply_stop_history`); a rebuild never lowers a confirmed stop (the lot is left alone and
  reported). The user's open positions were rebuilt the same day (KMI, PSX,
  EXEL, STGW, XNCR; current stops unchanged; backup `portfolio.before-stop-history-2026-11-27.db`); the 8 closed
  positions with no recorded raises were left as they are.
- **Milestones trigger on a daily close (2026-11-27, user rule: "stop raises and sells are triggered when the
  price *closes* above the target the first time, not when the target price is crossed intraday").** Replaces
  PLAN's "HWM = max(daily highs, last quote)". The high-water mark is now the highest daily close since the entry
  date (`MarketView.closes`, via `completed_closes`, which leaves out today's bar until 4 PM New York because its
  close is the live price). The live quote no longer counts, except a hand-entered manual price (it stands in for
  a close; manual mode has no history). This drives the reached milestone, next target, SELL_TRANCHE /
  RAISE_STOP actions, target alerts and the dated stop history. **Stop hits are unchanged** (live price ≤ stop),
  like a broker's stop order. Long-term holdings' own stop / target badges are unchanged (they compare the last
  price). The open positions' stop history, first rebuilt on highs the same day, was rebuilt again on closes.
- **Sector view on the R distribution card (2026-11-30, user request: "a pie chart of my open holdings by S&P
  sector … can we make the card with the R Distribution dual purpose").** Stock Trading only. A compact icon
  switch (chart-column | chart-pie, Lucide) in the card header flips between the R histogram and a sector donut
  (the house `SectorDonut`, reworked: legend lines shrink to fit, hover a slice or legend line for its value,
  share and symbols). Open positions are weighted by market value (entry price until a quote arrives); no sector →
  "No sector"; past 7 slices the smallest fold into "Other", kept last, and the centre counts every sector.
  Logic in `stock_trading/kpis.py` (`sector_slices`, `open_sector_slices`). The card's caption moved to its own
  line under the title, because the switch left no room for it beside the title. The choice is saved per portfolio
  (`ui.tab.<id>.card`). The Stats by / Period controls don't apply to the sector view.
- **Status stays OPEN when a stop is hit (2026-11-30, user request).** Stock Trading positions table: the Status
  column shows only Open / Closed (and sorts that way); a hit stop is shown by the red row tint and the red stop
  chip in the Stop column, which already carried it. `PositionView.status` still reports STOP_HIT for alerts and
  the row tint. Long-term holdings keep their own "Stop hit" status.
- **Target chip highlights a likely close above it (2026-12-01, user request).** Targets still count only on a
  daily close, but when the live price is at or above the next target during the day, the Next target chip
  turns solid cyan (like a near stop), its distance reads "1.8% above", and its tooltip explains that the target
  is reached if the price closes there (`PositionView.target_pending`). After the close counts, the next target
  moves up and the chip returns to normal.

- **Alerts with the app closed (2026-12-01, user request): `trailhead --check-alerts`.** No window: refreshes prices
  like F5 (`run_refresh`), evaluates every portfolio with the same engine and the same `alerts_log` dedup as the app
  (`alerts.service.collect_new_alerts`), posts the new ones in the Discord categories chosen in Settings, prints a
  summary and exits 1 when prices or Discord failed. Whichever of the app or the command finds an alert first
  announces it; it still waits unread in the app's bell. `--market-hours` does nothing outside weekdays 9:25 AM –
  4:30 PM New York time (late enough for the close that triggers targets), so a timer can fire every 15 minutes in
  any time zone; `--no-refresh` uses stored prices. No desktop notifications from it. systemd user units in
  `packaging/systemd/`.

- **Long-term detail pane (2026-12-01, user request).** Same place and gestures as Stock Trading: double-click a
  holding (or Ctrl+J) opens a bottom splitter, remembered per tab; the row's arrow still expands its lots;
  double-clicking the Sector cell edits it. Left: the candle chart (up to two years of bars, opening on the last ~6
  months) with the average cost (a pinned edge tag when far away, e.g. BRK-B at 40.69), the optional stop / target,
  BUY / SELL / DRIP / SPIN-OFF markers and dividend ex-dates; a spin-off parent's earlier bars are restored to real
  prices like the trades (`core.spinoffs.restore_bars`). Right: a holding card (shares held since, stop / target
  pills, avg cost, cost basis, value, unrealized, realized, dividends, total return, income, yield and yield on
  cost, next dividend, the latest 8 open lots). No R ladder: Long-term has none.

- **Dashboard cumulative P/L chart redone (2026-12-01, user request: "more useful, bigger").** Moved out of the
  summary band into its own full-width panel (280px); the band now shows total value, P/L and income in one row.
  The total is drawn in `text` (not `accent`) so the portfolio lines can use blue, orange and pink from the
  categorical palette: with the near-white total, that set passes the data-viz palette checks on `surface` for all
  pairs (worst colour-blind ΔE 13.9, normal 16.0); violet or aqua next to the accent blue did not. Colour follows
  the portfolio (its order), never its rank; from a 4th portfolio on, the rest fold into "Other". Header shows the
  period's high and low of the total; legend chips show each line's P/L and hide / show it (remembered in
  `ui.dashboard.hidden_lines`, never all of them); hover reads out every visible line on that day. Gains / losses are
  shown only by the total's green / red fill and the signed values, never by a series colour.

- **Price basis (2026-12-01, architecture review).** Every conversion between "as typed" and "as shown and computed"
  now lives in one module, `core/price_basis.py` (`PriceBasis`, built once per portfolio from its stored trades,
  stops, recorded splits and spin-offs; loader `portfolio_types/price_basis.load_price_basis`). It hands out finished
  lots (post-split shares, spin-off cost cuts, rescaled stops and levels; nothing mutates them afterwards), trades in
  today's terms, `as_entered` for tooltips, closes / bars / dividends in a **trading view** (Stock Trading: a
  spin-off parent's earlier prices in post-spin-off terms) or a **real view** (actual dollars: Long-term and every
  P/L curve), and the inverse for anything dated in the past (`price_to_store`, `shares_to_store`). Before, about 20
  call sites in 12 files combined eight free functions themselves. Stored data is unchanged (no migration). The P/L
  curve takes the basis (`portfolio_types/price_basis.pl_points`, shared by both portfolio types). Terms are in
  GLOSSARY.md. Behaviour changes that came with it:
  - **Read-side rounding.** Prices read out in today's terms are rounded to 0.0001; prices stored for a past date
    keep full precision. A stop stored before a 1-for-3 consolidation used to read back as 3.0999… (1/3 isn't exact
    in Decimal), so the ladder kept proposing a raise already confirmed; it now reads back as typed.
  - **Long-term stops and targets rescale after a spin-off**, like Stock Trading's stops, so the spin-off's price
    drop can't show STOP HIT. A level set from the dialog is stored on each buy in its date's terms (this also
    fixes levels set after an applied split, which were stored in the wrong terms).
  - **Back-dated sales in the Stock Trading trade dialog** are typed in that day's shares and prices and converted,
    as the Long-term dialog already did; the realized preview uses the entry as of that day.
  - **Dividend reinvestment price** uses the real view, so a pay date before a recorded spin-off gets the actual
    price, not Yahoo's adjusted one.

- **Attention items (2026-12-01, architecture review).** "What needs doing" is decided and worded once:
  `core/attention.py` (the item type, urgencies urgent / due / watch / clear, ordering, the row helper) and one
  builder per portfolio type (`portfolio_types/<type>/attention.py`, shared pieces in `portfolio_types/attention.py`).
  The table's Action column (top urgent or due item, every due item's button), the ladder card (items for its lot),
  alerts (`alerts.engine.from_items`: the alertable kinds, same log keys as before so nothing is re-announced) and the
  Dashboard's Needs attention panel (all items; three or more dividends or interest payments, and missing prices,
  fold into one line) all read it. Thresholds come from one `AttentionSettings`. Before, six places decided and
  phrased it separately and had drifted. Behaviour changes:
  - Earnings use the one "Earnings within days" setting everywhere (the Dashboard's fixed 60 days is gone).
  - Stock Trading shows dividends to confirm on the Dashboard and split / spin-off reviews and missing prices in its
    Action column, as Long-term did. The green all-clear line shows only when nothing is urgent or due.
  - Alerts use the table's wording ("NVDA — Stop hit — sell 100 sh"); severity follows urgency, so a near-stop alert
    is info and a target alert is a warning.
  - Dividends and split reviews of positions sold since still show until answered (they did on the Dashboard only).
  - In manual-price mode there is no "No price" item. Ex-dividend watch items stay Long-term only.

- **Short selling (2026-12-02/03, Stock Trading only).** A short lot is a BUY row with direction SHORT; its SELL rows
  are the covers (migration 010). Every R, P/L and ladder formula carries the direction d = ±1, so the stop sits above
  the entry, targets go down, the "high-water mark" is the lowest close and a ladder stop is lowered. Value nets shorts
  against longs; Deployed, open risk, % port. and allocation count a short as positive. Dividends while short are
  proposed as owed, linked cash is credited by the short sale and debited by the cover, borrow fees and margin
  interest are ignored (like commissions), and a spin-off on a short is refused. A portfolio holds a symbol long or
  short, never both at once. On screen:
  - The trade dialog has four sides, as a broker's ticket does: BUY, SELL, SHORT, COVER (keys B, S, H, C). SELL lists
    long lots only and COVER short lots only; a prefilled BUY or SELL for a symbol held short becomes SHORT or COVER,
    and a BUY of a symbol held short shows a blocking strip.
  - Rows say ▼ SHORT #n and ▲ COVER #n (the arrow is the direction of the trade, as for BUY and SELL), and the
    position's symbol carries a SHORT badge (info colour: a short is not good or bad). Mkt value is negative.
  - Day % stays the stock's own move, as a quote shows it; on a short its tooltip says whether that is a gain or a
    loss. The Dashboard's Today list colours the amount by its own sign.
  - Ladder cards, stop dialogs, the stop-out dialog, the context menu and toasts say cover / lower stop; the chart
    draws a short sale as a sale (▼ above the bar) and a cover as a buy.
  - Performance has a fifth Group by option, Direction. To keep the toolbar from overflowing at 1280 px the switch
    says "Strategy × TF" (the table heading keeps the full name) and the R range legend is left out when there is no
    room even for its symbols.

- **Demo (2026-12-04).** A built-in demo: the made-up data the manual's screenshots use, as a profile of its own, so
  trying Trailhead never touches anyone's real portfolios.
  - The data lives in `trailhead.demo` (`tools/sample_data.py` is a wrapper). `build_demo(path, today)` moves the
    sample, written around 2026-12-01, to any day: trades, stops and price anchors by whole weeks (they stay on
    weekdays), dividends and interest by whole months (interest stays on month ends), and prices carry on flat to
    today. On 2026-12-01 nothing moves, so the screenshots don't change. It's built on first use, not shipped as a
    database file, so it always matches the current schema; dates are set when it's built or reset, not on every
    open, so trades added while trying it stay put.
  - Real tickers with made-up prices, kept apart from Yahoo by the Manual price source; refresh (button and F5) is
    off. Fictional tickers would have meant retaking every screenshot.
  - The profile carries `"demo": true` in profiles.json (at most one; "Demo", or "Demo 2" if the name is taken). Its
    database sets `demo`, no startup refresh, no desktop or Discord notifications and `backup.auto` false (a new
    setting: no daily or on-close backup). `--check-alerts` skips it, and removing it saves no final backup.
  - Try the demo on the empty Dashboard and in the profile menu (until there is a demo); Reset demo… while it's open
    rebuilds it in a separate file and copies it in with SQLite's backup, so it works with the demo open, then
    reopens the window. A DEMO badge (info colour) sits beside the profile name, the price chip reads "Made-up
    prices", and Swing trades starts on Period All, since YTD shows few trades early in a year.

- **Linux distribution (2026-12-04).** Trailhead ships for Linux as a Flatpak bundle on GitHub releases, built by
  `.github/workflows/release.yml` when a `v*` tag is pushed (as DiscProof's, without the RPM and .deb: yfinance,
  curl_cffi and desktop-notifier aren't packaged in Fedora or Debian, so those would have to bundle them).
  - App ID `io.github.eds_austin.Trailhead`, from the GitHub repo, replacing the Phase 8 placeholder.
  - Release notes are written once, in the metainfo's `<releases>`; `packaging/release_notes.py` turns them into the
    GitHub release text, and the workflow refuses a tag without them or with a version that doesn't match.
  - Store screenshots are whole-window shots at 1440×900 (narrower cuts the summary cards' subtitles short), taken
    by `tools/screenshots.py` from the sample data into `packaging/screenshots/`.
  - Not on Flathub for now. Its requirements (checked 2026-12-04) ask for disclosure of AI-written code, which
    reviewers may reject; forbid AI-written manifests and submissions; want some release history; and prefer
    portals to `--filesystem=home`.
  - The KDE 6.11 SDK's pip has no `--exec-prefix`; the wheel generator no longer passes it.
- **Windows distribution (2026-12-05).** Trailhead ships for Windows as an Inno Setup installer around the
  PyInstaller one-folder build, built and smoke-tested on a GitHub Windows runner by the same tag-triggered workflow
  as the Flatpak, so one tag publishes both. Eric chose an installer over a zip or MSIX (2026-12-04).
  - Per-user (`PrivilegesRequired=lowest`): `%LOCALAPPDATA%\Programs\Trailhead`, no administrator prompt, which
    also keeps an unsigned installer to a single SmartScreen warning. The data stays in `%LOCALAPPDATA%\Trailhead`
    and Documents, and the uninstaller removes only the program, its cache and its notification registration.
  - Unsigned for now: SmartScreen says "Windows protected your PC"; the release notes say how to get past it.
  - The app sets its AppUserModelID to the app ID, and the Start menu shortcut carries the same one, so a pinned
    taskbar icon and the running window stay one button.
  - Windows toasts register their sender with an icon; desktop-notifier's default is the Python logo, so the app
    hands it a PNG rendered from the app icon (Windows can't use the SVG).
  - The cache folder now has no app author, so on Windows it is `%LOCALAPPDATA%\Trailhead\Cache` rather than
    `Trailhead\Trailhead\Cache`. Linux is unchanged.
  - A hidden `--quit-after SECONDS` lets the smoke test start the installed app on demo data and expect it to exit 0
    by itself. A windowed build that crashes shows a message box and never exits, so the test has a time limit.
  - Python 3.13, matching the Linux installs; no openpyxl, as in the Flatpak.
- **Version details in the Windows .exe (2026-12-05).** `Trailhead.exe` carries a version resource built by the
  PyInstaller spec from `pyproject.toml` (product and company name, version, copyright), so Properties ▸ Details and
  Task Manager show "Trailhead" and its version instead of nothing. The installer carries the same. The release
  workflow's smoke test checks both. Code signing was considered and skipped for now (Eric, 2026-12-05).
- **The manual covers Windows and the Flatpak (2026-12-06).** It had been written for a source install on Linux.
  Paths and commands are now given per install (Windows installer, Linux Flatpak, Linux from source), and Chapter 2
  opens with installing, including the unsigned-installer warning. Alerts on a schedule get a Task Scheduler recipe
  (`schtasks`, every 15 minutes with `--market-hours`) next to systemd units the reader writes directly, since
  Flatpak users don't have the source's `packaging/systemd` files. The Windows exe has no console, so the manual
  points to Task Scheduler's Last Run Result for the outcome. Eric rewrote the preface's opening (2026-12-06).
- **macOS distribution (started 2026-12-07).** Trailhead ships for Macs with Apple silicon as a disk image
  (`trailhead-<version>-macos-arm64.dmg`) holding `Trailhead.app` next to an Applications link, built from the same
  PyInstaller spec by `scripts/build-macos.sh` and smoke-tested on a GitHub `macos-15` runner by the tag workflow,
  so one tag publishes all three platforms. Eric tests builds on his own Apple silicon Mac.
  - Apple silicon only (Eric, 2026-12-07): every Mac sold since 2021, and the scientific wheels are per
    architecture, so Intel would need a second build on runners GitHub is retiring.
  - Not notarized for now (Eric, 2026-12-07), as on Windows: an ad-hoc signature, which Apple silicon needs to run
    anything. Gatekeeper refuses the first open; the release notes say how to allow it (Privacy & Security ▸ Open
    Anyway). Developer ID signing and notarization ($99 a year) can be added to the script later without other
    changes.
  - macOS 14 Sonoma or later: PySide6 6.12's wheels need it.
  - The icon is rendered at build time from the same hand-tuned SVGs into an iconset for `iconutil`, on Apple's grid
    (artwork 824 px of 1024), so it matches other apps' size in the Dock. No binary icon is committed.
  - Shortcuts: Qt binds Ctrl to ⌘. Mac keyboards send media keys from F5 and their delete key is Backspace, so on a
    Mac refresh is also ⌘R and delete trade also ⌘⌫; F5 and Del still work. Shortcut text in tooltips, placeholders
    and the shortcuts dialog comes from `trailhead.keys`, so a Mac shows ⌘N rather than Ctrl+N.
  - Settings, About and Quit carry explicit menu roles, so macOS puts them in the application menu; every other
    action has no role, so Qt doesn't move anything else by guessing from its text.
  - The app asks for a dark colour scheme on macOS, so the native title bar stays dark when the Mac is in light mode.
  - First released in 0.1.3 (Eric, 2026-12-08), after his test of a CI build on his Mac: Gatekeeper's first-open
    flow matched the manual, menus and drawing looked right, and a stop alert's notification arrived with the ad-hoc
    signature. The ⌘ shortcuts and updating over an existing install weren't tested yet; problems found later go into
    the next release.
- **18-week SMA on the detail chart (2026-12-08).** Eric asked for an 18-week SMA beside the 18-day one, designed
  with him on 2026-12-07. A week's close is its last bar's close, and every day of the week is drawn at that week's
  own 18-week SMA, as TradingView does, so the line is a step and the current week's step moves with each new close
  (rather than holding last week's value). Weeks are ISO weeks, so a holiday-short week still counts as one.
  - Its own Trailhead-only token, `sma_weekly` (`#5FD3A0`, 1.5px, 70% alpha): a green distinct from `positive`
    so it doesn't read as an up candle. Not part of the house style, like `sma`.
  - Detail chart only (Stock Trading and Long-term). The hover peek is too small for two averages and keeps the
    18-day SMA and its legend.
  - The readout shows `SMA18d` and `SMA18w`, each in its line's colour, and leaves `SMA18w` out until 18 weeks are in.
  - Stock Trading's detail loads 130 more days of bars so the weekly line spans the visible chart; it asks the
    provider for them once per session, since a young stock has none. Long-term already loads two years.
- **Field labels line up across a dialog (2026-12-08).** Eric spotted that Notes in the holding dialog started to the
  right of the fields above it. A dialog that stacks several `FieldGrid`s (fields, a summary panel, then Notes) gave
  each grid its own label width, because a grid shared spare width among all its columns, labels included. Now only
  the field columns stretch (the second one only once a field reaches it, so a lone field next to a full-width one
  stays half as wide), and `align_labels()` gives a dialog's grids one label width, the widest label's, hidden ones
  included so nothing moves when a row appears. Used by the trade, holding, dividend, true-up and Settings dialogs;
  the sell form gives Shares twice Price's share of the width, since the tranche link sits in its column.
- **Releases don't wait for the Mac build (2026-12-08).** GitHub's Apple silicon runners were busy for three of the
  first five macOS runs, and a job that waits 15 minutes for one is cancelled, which held back the whole release:
  v0.1.3's Linux and Windows builds were published by hand from the workflow's artifacts. Eric chose to publish
  Linux and Windows without waiting. The `release` job now needs only the Flatpak and the installer, and a
  `release-macos` job uploads the disk image to the published release once the `macos` job succeeds; re-running a
  cancelled `macos` job runs it again. The release notes still describe all three, so a Mac user may briefly find no
  disk image.
- **Wider Account column in Cash (2026-12-08, user request).** At 180 px, names like "Personal Brokerage Cash" were
  cut off once the tree's expander took its share. The default is now 240 px, and restoring a saved layout widens
  the column to at least that, so existing layouts pick it up; it can still be dragged wider.
- **Agent skills come from the plugin (2026-12-20, user request).** Matt Pocock's skills are enabled for this repo
  as the Claude Code plugin `mattpocock-skills@claude-plugins-official`, in `.claude/settings.json`, rather than
  copied into the repo with `npx skills`. The plugin updates itself and travels with the repo to the Windows laptop
  and the Mac; `docs/agents/` keeps the repo's own settings for it.
- **A fuller demo book, on a $125,000 max (2026-12-20, user request).** The demo's Swing trades had 5 open
  positions worth about $44,000. It now has 13 worth about $95,000, across all three strategies, three time frames
  and both exit plans: long-held winners with sales taken, flat new entries, and one below its entry. INTC stays
  the only open short, because a second short lowers the value and adds to Deployed. The new positions get their
  own seeded price generator, so the existing prices and the screenshots built on them don't change. At a value
  near $100,000, Deployed would have been 98% of a $100,000 max: the card turns amber above 90%, and the manual's
  buy dialog warned "Deployed would be > max" and offered **Save anyway**. Eric chose to raise the demo's max to
  $125,000, which puts Deployed at 79% and the risk per trade at $1,250. Chapter 1's $100,000 example and the New
  portfolio dialog shot are separate and stay at $100,000.
- **The last stored bar is always fetched again (2026-12-23).** A refresh started from the day after the last stored
  bar, so a day whose last refresh came before the close kept a mid-day price as its close for good. Refreshes and
  chart fetches now start from the last stored bar. To correct bars already stored, each symbol's whole stored
  history is fetched again once, at the first refresh (`market.bars_repaired` lists the symbols done). That includes
  symbols closed long ago, because the P/L curve still uses their closes, so the first refresh takes longer.
- **JSON keeps shorts (2026-12-23).** The export left out a trade's direction, so a portfolio with shorts couldn't be
  imported. It is now exported, and a file without it (made before short selling) imports as long. Import goes lot by
  lot, each BUY followed by its SELLs, instead of all BUYs first: a symbol closed long and later shorted would
  otherwise look held both ways. The format version stays 1: an older app refuses a file with shorts anyway, because
  a short's stop is above its price, and still reads every other file.
- **Discord alerts wait in an outbox until sent (2026-12-23).** An alert was logged as announced before it was posted,
  so one found while Discord was unreachable never got there. The alerts meant for Discord now also go in
  `discord_outbox` (migration 011) and leave it once Discord has accepted them; every later check, in the app or by
  `--check-alerts`, sends what is still waiting. The outbox keeps the finished embed, so a late message shows the
  alert as it was, with its own time. A sender claims rows before posting, so the app and a timer running together
  don't both send one; a claim runs out after 5 minutes in case the sender was closed. If it closes just after
  posting, that alert can arrive twice, which is better than not at all. Alerts older than 7 days are dropped. The
  app shows the "not sent" toast when a new alert fails, not at every retry.

- **App ID `com.ericstager.Trailhead` (2027-01-01).** It replaces `io.github.eds_austin.Trailhead`, so that the app
  doesn't depend on a GitHub address. Changed early, while almost nobody has Trailhead installed.
  - Flatpak treats it as a new app. On its first run it copies the old one's data and leaves the original. If the copy
    fails, Trailhead says so and doesn't start, since an empty portfolio would look like lost data.
  - On Windows and macOS the data folders are named after the app, so nothing moves. The installer's own `AppId` GUID
    is unchanged, so upgrades still replace the old version.

- **Bug reports by email (2027-01-01).** Help ▸ Report a bug… starts an email to bugs@ericstager.com with the version
  and system filled in, in place of the GitHub form. Trailhead is moving off GitHub, and nobody should need an account
  to report a problem. If no email program opens, Trailhead shows the address.

- **Releases can be built without GitHub (2027-01-01).** `scripts/build-release.sh` does the Linux part of the Packages
  workflow locally, as a step towards leaving GitHub. It builds from a fresh clone, so a release never contains
  uncommitted changes, and starts the Flatpak with a throwaway home folder, away from any real portfolios. The workflow
  stays until the Windows installer has been built and compared the same way.

- **The installer test is a script (2027-01-01).** `scripts/test-windows.ps1` was written out in the Packages workflow;
  now the workflow and the Windows laptop run the same test. On a computer with Trailhead installed it stops unless
  given `-Upgrade`, because the test ends by uninstalling. It uses the demo profile's data, which has backups off:
  with `tools/sample_data.py`, closing the app would save a backup of made-up data among the real ones.
