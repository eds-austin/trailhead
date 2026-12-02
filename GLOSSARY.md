# Trailhead

Trailhead tracks stock trades in R multiples, long-term holdings and cash. This glossary names the concepts the code
and the docs share.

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
