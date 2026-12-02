# 5. Long-term holdings and income

Not everything you own is a trade. Stocks you plan to hold for years, dividend funds and bullion don't have an initial
stop or an exit ladder, and measuring them in R would make no sense. A Long-term Holdings portfolio measures them the
way you think about them: what they've returned and what they pay you.

## What's different from Stock Trading

A Long-term Holdings portfolio has no max amount, no risk per trade and no R. Instead, each holding is measured by:

- **Total return**: unrealized gain, plus realized gains from sales, plus dividends received while you held it.
- **Income**: what it pays you in a year at the current dividend rate.

Stops and targets are optional. Set them if you want a warning when a holding falls or rises to a level, and leave
them blank otherwise.

## Adding a holding

Choose **＋ New Trade** (Ctrl+N) and fill in:

- **Symbol** and **Date**.
- **Investment type**: Equity, ETF, Income (REITs, bond funds, preferreds and the like), Precious metals or Other.
  The type groups your holdings in the allocation card and the table.
- **Shares** and **Price**.
- **Stop** and **Target**, if you want them.

You can enter a holding you've owned for decades. Trailhead keeps the price you paid and asks about any stock splits
since then (Chapter 7).

To buy more or sell part of a holding, right-click it and choose **Buy more…** or **Sell…**. Each buy is a separate
lot; a sale is taken from the oldest lots first. When selling, the **All** link next to Shares (for example **All
150**) fills in everything you hold.

### Precious metals

For physical gold, silver, platinum or palladium, choose **Precious metals** as the type and **Bullion (oz)** under
**Held as**. Enter the troy ounces of pure metal and the price you paid per ounce, premium included. Trailhead values
the holding at the metal's front-month futures price, which tracks the spot price closely. A metals ETF or a mining
stock is an ordinary ticker: choose **Ticker symbol** instead.

## Reading the portfolio

The summary cards cover both halves of the picture:

- **Portfolio value**, **Unrealized P/L** and **Realized P/L**.
- **Total return** for the period you pick at the top right, with the all-time figure underneath.
- **Est. annual income**: what your holdings would pay over the next year at their current dividend rates.
- **Yield on cost**: that income as a share of what you paid. A stock bought years ago can yield far more on your
  cost than on today's price.
- **Dividends received** in the period.
- **Next dividend**: the next ex-date across your holdings, and the expected amount.

Beside them, **Allocation by type** shows how your value splits between equities, income investments, metals and the
rest.

In the table, each holding shows its shares, average cost, value and share of the portfolio, unrealized P/L,
dividends, total return in dollars and percent, yield, yield on cost, income per year and the next dividend date. A
**~** before a date means the company hasn't announced it yet and Trailhead has projected it from the payment
history.

Unfold a holding to see its history: buys, sales, reinvested dividends (**▲ DRIP**), dividends received, and any
splits or spin-offs.

When a holding reaches its stop or target, its status changes to **STOP HIT** or **TARGET HIT** and the Action column
offers **Record sell**. Nothing else happens: Trailhead won't sell a long-term holding for you, or nag you to.

## Dividends

Trailhead downloads each holding's dividend history with its prices. When a dividend's ex-date passes while you hold
the stock, it proposes the payment: the shares you held the day before the ex-date times the amount per share.

A proposed dividend shows as **Confirm div** in the Action column, and in **Needs attention** on the Dashboard. Click
it to check the amount and the date it arrived, then confirm. You can change the amount if your broker paid something
different, for example after withholding tax.

> [!NOTE]
> Nothing is recorded until you confirm it. A proposal you don't recognize can be dismissed under **Data ▸ Pending
> dividends…**, which also lists every pending dividend in every portfolio in one place.

### Reinvesting

If your broker reinvests a holding's dividends, tick **Reinvest this dividend (DRIP)** when you confirm it, and enter
the shares bought and their price. Trailhead records the dividend and adds the new shares to the holding as a buy.
Reinvested shares count in your cost basis but not in the money you've put in, so total return isn't inflated by
your own dividends.

### Dividends Trailhead doesn't know about

To record a dividend that isn't proposed, such as a special distribution, right-click the holding and choose
**Record dividend…**, or use **Data ▸ Manual dividend…**.

Dividends work the same way in Stock Trading portfolios: they're proposed, you confirm them, and they count toward the
position's total P/L. Reinvesting is only offered for long-term holdings.

## The detail pane

Double-click a holding, or press Ctrl+J, for its chart and a summary card. The chart shows the candles with your
average cost, any stop or target, every buy, sale and reinvested dividend, and the dividend ex-dates. The card shows
how many shares you've held and for how long, the value and return figures, the income, the next dividend and your
open lots.

Chapter 6 covers cash: savings accounts, money market funds, and how the other portfolios' money moves through them.
