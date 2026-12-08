# Trailhead

Trailhead tracks stock trades in R multiples, long-term holdings and cash. This glossary names the concepts the code
and the docs share.

## Portfolios

**Profile**:
One person's set of portfolios, kept in a database of its own with its own settings, alerts and backups. Nothing is
shared between profiles; the window shows one at a time.
_Avoid_: User, account (an account is a Cash portfolio's bank account)

**Loaded portfolio**:
A portfolio as of one day, read in a single call: its snapshot (positions, holdings or accounts and their figures),
the dividends and splits waiting on the user matched to the positions that held them, and its **Attention items**.
The portfolio's page, the Dashboard and alerts all start from it.
_Avoid_: Portfolio state, portfolio data

## Prices and corporate actions

**Price basis**:
The rules that turn a portfolio's trades, stops and market prices into one consistent set of prices and shares,
accounting for **Recorded splits**, **Spin-offs** and the market-data provider's own adjustments. Prices are read in
either the **Trading view** or the **Real view**.
_Avoid_: Ledger, adjustment, price factor

**Trading view**:
Prices as Stock Trading uses them: a **Spin-off** parent's earlier prices are scaled down to its post-spin-off level,
so its entry, stops, ladder and chart line up.
_Avoid_: Scaled prices, adjusted prices

**Real view**:
Prices in actual dollars as they traded that day, with the provider's spin-off adjustment undone; used for Long-term
holdings and every P/L curve.
_Avoid_: Raw prices, unadjusted prices

**Recorded split**:
A stock split the user has answered: either applied (earlier trades shown in post-split shares) or already in their
numbers (earlier trades left as entered).
_Avoid_: Split adjustment

**Spin-off**:
A company handing its shareholders shares of a new company, with a stated share of the parent's cost basis moving to
the new shares from the ex-date.
_Avoid_: Odd split, demerger

**18-day SMA**:
The average of the last 18 daily closes, drawn as a magenta line on the candle charts. Shown as `SMA18d`.
_Avoid_: SMA18, moving average (ambiguous now that there are two)

**18-week SMA**:
The average of the last 18 weekly closes (each week's last close, the current week's latest), drawn on the detail
chart as a green step that holds one value across each week. Shown as `SMA18w`.
_Avoid_: Weekly MA, 90-day SMA

## What needs doing

**Attention item**:
Something about a position or a portfolio that the user should act on now (a stop hit, a sale or stop raise due, a
dividend or interest to confirm, a split to review) or keep an eye on (near the stop, earnings or an ex-dividend
date coming up). The table, the ladder card, alerts and the Dashboard all show the same items.
_Avoid_: To-do, task, warning, notification

**Action**:
What a lot's exit ladder calls for: sell a tranche, raise the stop, or sell what's left after a stop-out. Each due
**Action** is one source of **Attention items**.
_Avoid_: Signal, instruction
