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

## Add a holding

Enter each holding once with the date and price you bought it at, even if that was decades ago. Trailhead keeps the
price you paid and asks about any stock splits since then (Chapter 7).

![The New trade dialog in a Long-term Holdings portfolio, buying 10 more shares of VTI at 318.95; the panel shows the cost and the new average cost](images/holding-dialog.png "Buying more of a holding: the panel under the fields shows the cost, the new share count and the new average cost.")

1. Open the portfolio and choose **＋ New Trade** (Ctrl+N).
2. Fill in **Symbol** and **Date**.
3. Choose the **Investment type**: Equity, ETF, Income (REITs, bond funds, preferreds and the like), Precious metals or
   Other. The type groups your holdings in the allocation card and the table.
4. Fill in **Shares** and **Price**. The price is filled in with the last quote; change it to what you paid.
5. If you want a warning at a level, fill in **Stop** and **Target**.
6. Click **Buy**.

### Buy more or sell part of a holding

1. Right-click the holding and choose **Buy more…** or **Sell…**.
2. Fill in the shares and price. When selling, the **All** link next to Shares (for example **All 150**) fills in
   everything you hold.
3. Click **Buy** or **Sell**.

Each buy is a separate lot; a sale is taken from the oldest lots first.

### Add precious metals

For physical gold, silver, platinum or palladium:

1. In the New trade dialog, choose **Precious metals** as the **Investment type**.
2. Under **Held as**, choose **Bullion (oz)**.
3. Enter the troy ounces of pure metal in **Shares**, and the price you paid per ounce, premium included.

Trailhead values the holding at the metal's front-month futures price, which tracks the spot price closely. A metals
ETF or a mining stock is an ordinary ticker: choose **Ticker symbol** under Held as instead.

### Set a stop or target

1. Right-click the holding and choose **Set stop & target…**.
2. Enter a **Stop**, a **Target** or both, and click **Save**. Leave a field empty to remove it.

When a holding reaches its stop or target, its status changes to **STOP HIT** or **TARGET HIT** and the Action column
offers **Record sell**. Nothing else happens: Trailhead won't sell a long-term holding for you, or nag you to.

## Read the portfolio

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

![The holdings table with KO unfolded: its buy and three dividend payments, with columns from Type to Next div](images/holdings-table.png "KO unfolded to show its buy and the dividends it paid. Some columns are hidden here with Columns, so the table fits the page.")

In the table, each holding shows its shares, average cost, value and share of the portfolio, unrealized P/L,
dividends, total return in dollars and percent, yield, yield on cost, income per year and the next dividend date. A
**~** before a date means the company hasn't announced it yet and Trailhead has projected it from the payment
history.

Unfold a holding to see its history: buys, sales, reinvested dividends (**▲ DRIP**), dividends received (**◆ DIV**),
and any splits or spin-offs.

## Dividends

Trailhead downloads each holding's dividend history with its prices. When a dividend's ex-date passes while you hold
the stock, it proposes the payment: the shares you held the day before the ex-date times the amount per share. Nothing
is recorded until you confirm it.

### Confirm a dividend

A proposed dividend shows as **Confirm div** in the Action column, and in **Needs attention** on the Dashboard.

![The KO dividend dialog: 150 shares times 0.51 per share, an amount of 76.50, the Received on date, and the Reinvest this dividend (DRIP) box unticked](images/confirm-dividend.png "The proposal shows how it was worked out. Change the amount if your broker paid something different.")

1. Click **Confirm div** in the holding's Action column.
2. Check the **Amount** against your statement, and change it if your broker paid something different, for example
   after withholding tax.
3. Set **Received on** to the date the money arrived.
4. Click **Confirm dividend**.

If a holding has several dividends waiting, Trailhead asks about each in turn.

### Reinvest a dividend

If your broker reinvests a holding's dividends:

1. In the dividend dialog, tick **Reinvest this dividend (DRIP)**.
2. Enter the **Shares received** and the **Price per share**.
3. Click **Confirm dividend**.

Trailhead records the dividend and adds the new shares to the holding as a buy. Reinvested shares count in your cost
basis but not in the money you've put in, so total return isn't inflated by your own dividends.

### Review or dismiss pending dividends

**Data ▸ Pending dividends…** lists every pending dividend in every portfolio in one place. A proposal you don't
recognize, for example one for shares you'd already sold elsewhere, can be dismissed there with **Dismiss**.

### Record a dividend Trailhead doesn't know about

To record a dividend that isn't proposed, such as a special distribution, right-click the holding and choose
**Record dividend…**, or use **Data ▸ Manual dividend…**. Enter the amount and dates and confirm.

Dividends work the same way in Stock Trading portfolios: they're proposed, you confirm them, and they count toward the
position's total P/L. Reinvesting is only offered for long-term holdings.

## Open the detail pane

Double-click a holding, or press Ctrl+J, for its chart and a summary card. The chart shows the candles with your
average cost, any stop or target, every buy, sale and reinvested dividend, and the dividend ex-dates. The card shows
how many shares you've held and for how long, the value and return figures, the income, the next dividend and your
open lots.

Chapter 6 covers cash: savings accounts, money market funds, and how the other portfolios' money moves through them.
