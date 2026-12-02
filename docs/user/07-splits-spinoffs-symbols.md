# 7. Splits, spin-offs and symbol changes

Companies don't sit still. They split their shares, spin off divisions and change their tickers, and each of these
changes the numbers behind your trades without you doing anything. This chapter explains how Trailhead notices them,
what it asks you, and what it changes when you answer.

## Why these need your attention

Yahoo Finance adjusts a stock's whole price history after a split or a spin-off, so that old charts line up with
today's price. Your trades aren't adjusted: you bought 6 shares at $2,034.50, not 300 at $40.69. Left alone, the two
disagree, and every figure that compares your entry with the price, from R to total return, goes wrong.

Trailhead never fixes this silently. It finds the event in Yahoo's records and asks you what to do.

## Stock splits

When Yahoo lists a split on a stock you held at the time, Trailhead tells you three ways: a toast, a count in the
**Data ▸ Stock splits** menu item, and, for long-term holdings, a **Split 50-for-1?** button in the Action column.
Open **Data ▸ Stock splits…**, or **Stock splits…** from the position's right-click menu, to review it. You have two
answers:

- **Apply**: you entered your earlier trades in the shares and prices you actually traded. Trailhead shows them in
  post-split terms, so they match today's prices: 6 shares at $2,034.50 become 300 at $40.69, for the same cost.
  Stops and targets are converted the same way.
- **Already in my numbers**: you entered your trades already adjusted for the split, as many brokers show them.
  Trailhead leaves them as they are.

Either way, your trades are stored as you typed them. Applying a split changes how they're shown and calculated, not
what's saved, so it can be undone: the **Recorded** list in the same dialog has an **Undo** for each decision. A
trade's tooltip shows what you originally entered.

In Long-term Holdings, an applied split appears as a **⇄ SPLIT** row in the holding's history.

A sale dated before a split is typed the way it happened, in that day's shares and prices: both trade dialogs convert
it to today's shares for you.

## Spin-offs

In a spin-off, a company hands its shareholders shares in a new company, and part of the value of the old shares moves
to the new ones. When FedEx spun off its freight business in June 2026, an FDX shareholder ended up with fewer dollars
in FDX and some shares of the new company, FDXF.

Yahoo records a spin-off as a split with an odd ratio, such as **1.241-for-1**. Trailhead flags those as **probably a
spin-off**, because applying one as a split would be wrong: your share count didn't change.

To record it, click **Record spin-off…** in the split review, or **Spin-off Jun 1?** in a long-term holding's Action
column, or choose **Record spin-off…** from the position's right-click menu. Enter:

- **New symbol**: the spun-off company's ticker. **Find symbol…** searches by name.
- **Ex-date**: filled in from Yahoo's record.
- **Shares received**: from your brokerage statement.
- **Cost moved %**: the share of your cost basis that moves to the new company. Trailhead fills it in from Yahoo's
  price adjustment (1.241-for-1 means 19.42%). The company's tax notice, Form 8937, or your broker's cost-basis page
  may give a more exact figure.

Trailhead then adds the new shares to the same portfolio as a lot dated on the ex-date, marked **▲ SPIN-OFF**, and
moves the cost. Your total value and total return don't jump on the day: the value has moved from one holding to two.
Dividends from before the spin-off keep their real amounts, not Yahoo's adjusted ones.

### In a Long-term Holdings portfolio

The parent's cost basis falls by the cost moved, and the new holding starts with exactly that cost. A sale from
before the spin-off keeps its original cost. A stop or target you set before the spin-off moves down with the price,
by the cost moved %, so the spin-off itself can't trigger it.

### In a Stock Trading portfolio

A trade has more than a cost: it has an R, a stop and a ladder. From the ex-date, Trailhead works with the parent in
its new, lower prices: its entry, initial stop, any stops you set and the ladder levels all move down by the cost
moved %, and its chart is rescaled to match. Milestones you'd already reached stay reached, and your realized P/L from
sales before the spin-off doesn't change.

The new shares become their own lot with the same strategy, time frame and exit plan as the parent. They take the
same share of the parent's initial risk as of its cost, so the two lots together still risk what the original trade
did. If you'd already raised the parent's stop, the new lot gets a matching stop.

> [!NOTE]
> The new lot's ladder starts on the ex-date. If its price is already above 1R, it suggests selling the first
> quarter, even though you already took that profit on the parent.

To take a spin-off back, right-click the ⑂ spin-off row (Long-term) or the parent position (Stock Trading) and choose
**Undo spin-off of …**. Trailhead refuses while the new shares have sales; delete those first.

Cash paid in place of fractional shares isn't recorded.

## Symbol changes

When a company changes its ticker, or Yahoo spells it differently from your broker, right-click the position and
choose **Change symbol…**. Search for the new symbol by ticker or company name and choose it. Trailhead renames it in
every trade, dividend and alert, in every portfolio, keeps any sector you set by hand, and fetches prices under the
new name.

The same dialog opens when you double-click a **No price** badge (Chapter 2).

Chapter 8 covers keeping all of this safe: backups, restore, and moving your data in and out of Trailhead.
