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
**Data ▸ Stock splits** menu item (for example **Stock splits (1 to review)…**), and, in the position's Action column,
**Split 3-for-1?** with a **Review split** button.

### Review a split

![The Stock splits dialog with one split to review: SCHD in the Retirement portfolio, 3-for-1 on 2024-10-11, held then 800 shares becoming 2,400, with Apply and Already in my numbers buttons](images/splits-dialog.png "A split to review. Recorded decisions appear under Recorded, each with an Undo.")

1. Choose **Data ▸ Stock splits…**, click **Review split** in the Action column, or choose **Stock splits…** from the
   position's right-click menu.
2. For each split under **To review**, choose one answer:
   - **Apply**: you entered your earlier trades in the shares and prices you actually traded. Trailhead shows them in
     post-split terms, so they match today's prices: 6 shares at $2,034.50 become 300 at $40.69, for the same cost.
     Stops and targets are converted the same way.
   - **Already in my numbers**: you entered your trades already adjusted for the split, as many brokers show them.
     Trailhead leaves them as they are.
3. Click **Done**.

Either way, your trades are stored as you typed them. Applying a split changes how they're shown and calculated, not
what's saved, so it can be undone: each decision under **Recorded** in the same dialog has an **Undo**. A trade's
tooltip shows what you originally entered.

In Long-term Holdings, an applied split appears as a **⇄ SPLIT** row in the holding's history.

A sale dated before a split is typed the way it happened, in that day's shares and prices: both trade dialogs convert
it to today's shares for you.

### Record a split Yahoo doesn't list

1. Choose **Data ▸ Stock splits…** and click **Record split…**.
2. Choose the **Portfolio** and enter the **Symbol** and the **Effective date**.
3. Enter the ratio as **New shares** for **old shares**: 3 for 1 in a 3-for-1 split.
4. Tick **Apply it** if your earlier trades are in pre-split shares, and click **Record split**.

## Spin-offs

In a spin-off, a company hands its shareholders shares in a new company, and part of the value of the old shares moves
to the new ones. When FedEx spun off its freight business in June 2026, an FDX shareholder ended up with fewer dollars
in FDX and some shares of the new company, FDXF.

Yahoo records a spin-off as a split with an odd ratio, such as **1.241-for-1**. Trailhead flags those as **probably a
spin-off**, because applying one as a split would be wrong: your share count didn't change.

### Record a spin-off

1. Click **Record spin-off…** in the split review, or **Record spin-off** in the position's Action column (where it
   reads, for example, **Spin-off Jun 1?**), or choose **Record spin-off…** from the position's right-click menu.
2. In **New symbol**, enter the spun-off company's ticker. **Find symbol…** searches by name.
3. Check the **Ex-date**, filled in from Yahoo's record.
4. Enter the **Shares received**, from your brokerage statement.
5. Check **Cost moved %**: the share of your cost basis that moves to the new company. Trailhead fills it in from
   Yahoo's price adjustment (1.241-for-1 means 19.42%). The company's tax notice, Form 8937, or your broker's
   cost-basis page may give a more exact figure.
6. Click **Record spin-off**.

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

A spin-off can't be recorded on a short position: you'd owe the lender the new company's shares as well, which
Trailhead doesn't track. Cover the short first, or enter the new shares by hand as a short of their own.

### Undo a spin-off

Right-click the **⑂ SPIN-OFF** row (Long-term) or the parent position (Stock Trading) and choose **Undo spin-off of
…**. Trailhead refuses while the new shares have sales; delete those first.

Cash paid in place of fractional shares isn't recorded.

## Change a symbol

When a company changes its ticker, or Yahoo spells it differently from your broker:

1. Right-click the position and choose **Change symbol…**.
2. Type the new symbol or the company name and click **Search**.
3. Pick the right match and click **Use symbol**.

Trailhead renames it in every trade, dividend and alert, in every portfolio, keeps any sector you set by hand, and
fetches prices under the new name.

The same dialog opens when you double-click a **No price** badge (Chapter 2).

Chapter 8 covers keeping all of this safe: backups, restore, and moving your data in and out of Trailhead.
