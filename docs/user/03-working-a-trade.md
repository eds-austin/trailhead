# 3. Working a trade

This chapter follows a Stock Trading position from the first buy to the last sale: entering it, reading it in the
positions table, acting when the ladder calls for it, and getting told when that happens.

## Enter a buy

Enter a buy when you've placed the order with your broker and know the price you got. Trailhead sizes the position
from your risk budget, so give it the stop before the share count.

![The New trade dialog for a buy of AAPL, with numbers beside Symbol (1), Initial stop (2), Shares (3), Price (4), Strategy (5) and Date (6)](images/trade-dialog-buy.png "The numbers match the steps below. The panel under the fields shows the trade before you save it.")

1. Open the portfolio and choose **＋ New Trade** (Ctrl+N). The dialog opens on **▲ BUY**. (**▼ SHORT** and
   **▲ COVER** are for short trades; see "Trade a short" below.)
2. In **Symbol**, type the ticker. Trailhead shows the company name and fetches the current price into **Price**.
3. In **Initial stop**, enter the stop the chart gives you. It's required: without it there's no R.
4. Next to **Shares**, click **Use suggested** to fill in the most shares your risk budget allows, rounded down to a
   multiple of 4. The cursor moves to Price.
5. In **Price**, type the price you actually got. The suggestion was based on the quote; the fill is what counts.
6. Choose a **Strategy** (Pullback, Breakout or Reversion), a **Timeframe** (Monthly/Weekly, Weekly/Daily,
   Daily/Hourly or Intraday) and an **Exit plan** (1-3-6 or 1-2-3, as described in Chapter 1). Strategy and
   Timeframe are optional, but the Performance view (Chapter 4) groups your results by them.
7. If you're entering an older trade, change the **Date**. It defaults to today.
8. Click **Save trade**.

The position appears in the table, selected, and a message confirms how many shares you bought.

> [!NOTE]
> **Use suggested** only appears once there's a price and an initial stop. If your budget covers fewer than 4 shares,
> it suggests the plain share count and says the position is too small to sell in quarters.

The panel under the fields shows R per share, the dollar risk and its share of your max amount, the cost, and the
price of each R level. It also warns you if:

- the stop isn't below the price (you can't save until it is);
- the risk is more than your per-trade budget;
- the buy would take the portfolio's Deployed figure past its Max amount.

The last two are warnings, not rules. The button changes to **Save anyway**, and the trade is yours to make.

### Add to a position

An add-on is a new lot with its own entry, initial stop, R and ladder; the original lot is unchanged.

1. Right-click the position and choose **Add-on buy…**.
2. Fill in the dialog as for a new buy, from step 3 above.

## Read the positions table

Each row is a position. Use the filter above the table to show **Open**, **Closed** or **All** positions, and the
search box (Ctrl+F) to narrow it to a symbol.

![The positions table with 13 open positions, the first nine showing; NVDA is unfolded to show its buy, two sells and a stop change](images/positions-table.png "Four rows have an amber bar and an action due. NVDA is unfolded. Some columns are hidden here with Columns, so the table fits the page.")

The columns that matter most while a trade is open:

- **Shares**: open shares / original shares.
- **Stop**: the current stop and its distance from the last price. The chip turns amber when the price is near the
  stop and red when the stop is hit.
- **Next target**: the next whole R above the highest close, and its distance. The chip fills in when the price is
  above it during the day (see Chapter 1).
- **R now**: the open shares' unrealized gain or loss in R.
- **Open risk**: what you'd lose if the price fell to the current stop now.
- **Action**: what the ladder says to do next, such as *Sell 12 sh @3R* or *Raise stop → $104.00*.

Two row markings tell you where to look first. A **red tint and red bar** on the left mean a stop has been hit. An
**amber bar** means an action is due.

To see a position's trades, click the arrow at the start of its row, or press Enter or Space. Underneath are its
trades, oldest first: **▲ BUY** rows for each lot, **▼ SELL** rows for each sale, and **▲ STOP** rows for each stop
change, with where it came from. To hide the stop rows, turn off **View ▸ Show stop changes**. **Columns** above the
table shows or hides columns.

## Act on the ladder

When a row has an amber bar, the ladder wants something from you. Hover over the row and its Action cell turns into a
button for the next step. The same actions are in the row's right-click menu.

![The MSFT row with the pointer over it: the Action cell shows a Record sell button](images/action-hover.png "Hover over a row to turn its Action cell into a button.")

### Record a sale

1. Sell at your broker.
2. Click **Record sell** in the position's Action cell. The dialog opens on **▼ SELL** with the lot, the tranche size
   and the last price filled in.
3. Change **Price** to what you actually got.
4. If you sold a different number of shares, change **Shares**. The **Suggested tranche** link puts the ladder's
   amount back.
5. Click **Save trade**.

![The sell dialog for MSFT, with lot #1, 12 shares and a price of 432.72 filled in](images/sell-dialog.png "Record sell fills in the lot, the tranche and the last price. The panel shows what the sale realizes.")

You can sell at any time, not only when the ladder says so: right-click the position and choose **Record sell…**. If
you sell more shares than the chosen lot has open, Trailhead offers to split the sale across lots, oldest first.

### Confirm a stop raise

1. Move the stop at your broker.
2. Click **Confirm stop** in the position's Action cell.

Trailhead records the new stop. If it's behind by more than one milestone, it records one raise per milestone, each
dated the day the price first closed there, so the stop history stays accurate even if you confirm a few days late.

> [!NOTE]
> If you entered a trade after the fact, or confirmed raises late, **Rebuild stop history from ladder…** in the
> right-click menu re-dates every ladder raise to the day its milestone was reached. Stops you set by hand are kept.

### Set a stop by hand

Use this for a stop that isn't on the ladder, such as a tighter one after an earnings warning.

1. Right-click the position and choose **Set stop…**.
2. Enter the new stop and click **Set stop**.

Stop changes appear as **▲ STOP** rows. To undo one, right-click it.

### Record a stop-out

When a stop is hit, the row turns red, the Action column shows **Stop hit — sell N sh**, and the button is
**Record stop-out**.

1. Sell at your broker, if the stop order hasn't already.
2. Click **Record stop-out**.
3. Enter the price you actually sold at and click **Record sale**.

The sale is recorded with a **Stop-out** badge, so the trade history shows which exits the stop made for you.

### Fix a mistake

- **Edit a trade:** double-click its row, or select it and press Ctrl+E.
- **Delete a trade:** select it and press Del, or choose **Delete trade** from the right-click menu. A buy can't be
  deleted while it has sales; delete those first.

## Trade a short

A short makes money when the price falls. Trailhead handles it as the mirror image of a long trade: the initial stop
sits above the entry, R is the distance up to it, and the ladder's targets step down, 1R below the entry, then 2R,
and so on. A ladder stop is lowered rather than raised. Everything else in this chapter applies, with "cover" in
place of "sell".

### Open a short

Enter the short once your broker has filled the short sale.

1. Choose **＋ New Trade** (Ctrl+N) and click **▼ SHORT**, or press **H**.
2. In **Symbol**, type the ticker.
3. In **Initial stop**, enter a stop **above** the price. The dialog won't save a stop below it.
4. Click **Use suggested** next to **Shares**. The size comes from your risk budget, as for a buy, with R measured
   from the price up to the stop.
5. In **Price**, type the price you actually got, and fill in the rest as for a buy.
6. Click **Save trade**.

The position appears with a **SHORT** badge next to its symbol. The panel under the fields shows **Proceeds**, what
the sale brought in, where a buy shows its cost, and the R levels below the price.

### Read a short in the table

![The INTC short, found with the search box and unfolded: a SHORT badge, a negative market value, the stop above the price and the target below it, then its short sale, a cover and a lowered stop](images/short-position.png "A short is read the other way up: the stop is above the price, the target below it, and the market value is negative.")

- The opening trade is a **▼ SHORT** row and each buy-back a **▲ COVER** row. The arrow shows whether you sold or
  bought, as it does for BUY and SELL.
- **Mkt value** is negative: it's what buying the shares back would cost. The portfolio's value nets shorts against
  longs, while Deployed, Open risk and % port. count a short at its full size.
- **Stop** is above the price, so its distance is positive. **Next target** is below it.
- **R now** and the P/L columns are positive when the price has fallen.
- **Day %** is the stock's own move, so a falling price shows in red even though it's a gain for you. Hover over the
  cell to see which it is.

### Cover a short

1. Buy to cover at your broker.
2. Click **Record cover** in the position's Action cell, or right-click the position and choose **Record cover…**. The
   dialog opens on **▲ COVER** with the lot, the tranche size and the last price filled in.
3. Change **Price** to what you actually paid, and **Shares** if you covered a different number.
4. Click **Save trade**.

The rest of the ladder works as for a long position, with short wording:

- **Lower the stop:** the Action cell says *Lower stop → $24.75*. Move the stop at your broker, then click
  **Confirm stop**.
- **Stop-out:** the Action cell says *Stop hit — cover N sh*. Click **Record stop-out**, enter the price you paid and
  click **Record cover**.
- **Add to the short:** right-click the position and choose **Add to short…**.

> [!NOTE]
> A portfolio holds a symbol one way at a time. To go from long to short in the same stock, sell the long position
> first: the dialog won't save a SHORT while you hold the stock long, or a BUY while you hold it short.

A few things work differently in money terms:

- **Dividends:** if a stock goes ex-dividend while you're short, you owe the dividend to the lender. Trailhead
  proposes it as a negative amount; confirm it as usual, and it lowers the position's P/L.
- **Linked cash account:** the short sale adds its proceeds to the account and a cover takes its cost out (Chapter 6).
- **Not tracked:** borrow fees and margin interest, like commissions.
- **Spin-offs** can't be recorded on a short position (Chapter 7).

## Open the detail pane

The detail pane shows one position's chart and ladder. Double-click a position, or press Ctrl+J, to open it below the
table. Press Ctrl+J again to close it.

![The detail pane for NVDA: a candle chart with the target, stop and entry lines on the left, and the lot's ladder card on the right](images/detail-pane.png "The chart shows the trade's levels; the card shows the lot's ladder, with ✓ for milestones reached and ◆ for the next one.")

The chart on the left shows daily candles with volume, the 18-day moving average in magenta and the 18-week moving
average as a green step, and the trade's levels: the entry, the current stop, the next target and the R ladder. Buys
and sells are marked on the candles, an **E** marks the next earnings date, and small ticks mark dividend ex-dates.
Hover over the chart to read a day's prices.

On the right is a card for each open lot:

- the current stop and next target;
- the ladder as a checklist: ✓ for milestones reached, ◆ for the next one, ○ for the rest, each with its price, the
  shares to sell and the stop that follows;
- how many shares you've sold against how many the ladder expects by now;
- **Confirm** and **Record** buttons when an action is due.

### The price peek

For a quick look without opening the pane, hover over a symbol in the table. After a moment, a small card shows
about three months of candles, the last price and day's change, and how far the price is from the stop and the next
target.

## Alerts

Trailhead checks every portfolio whenever prices refresh or your data changes, and raises an alert when:

- **a stop is hit**;
- **the price is near the stop**, within the **Near stop %** set in Settings (2% by default);
- **a target is reached**, either with a sale suggested or with only a stop raise;
- **earnings are coming up**, within the number of days set in Settings (7 by default).

An alert says the same thing as the position's Action cell, for example *Stop hit — sell 9 sh*. Each alert is raised
once, so a stop that stays hit doesn't keep alerting. Dividends, split reviews and cash interest show in the tables and
on the Dashboard, but don't alert.

### Work through your alerts

The bell at the top right shows how many alerts you haven't acknowledged.

1. Click the bell. The list is grouped by urgency: a stop hit first, then targets, then near-stop and earnings
   warnings.
2. Click an alert to jump to its position, and act on it as described in "Act on the ladder".
3. Click **Ack** to clear the alert.

### Get alerts on your phone

New alerts appear as desktop notifications, so you see them while you're in another app. (Turn them off under
**Settings ▸ Alerts ▸ Desktop notifications**.) To get them on your phone as well, send them to Discord:

1. In your Discord server, create a webhook for a channel: **Server settings ▸ Integrations ▸ Webhooks**.
2. Copy the webhook's URL and paste it into **Settings ▸ Discord**.
3. Choose which kinds of alert to send.
4. Click **Send test** to check the connection.

### Check for alerts while Trailhead is closed

Trailhead can also check for alerts with no window open, so they reach Discord while you're away from your desk.
The command

```bash
trailhead --check-alerts --market-hours
```

refreshes prices, checks every portfolio, posts new alerts to Discord and exits. With `--market-hours` it does
nothing outside weekdays 9:25 AM to 4:30 PM New York time, so you can run it every 15 minutes around the clock. The
appendix shows how to schedule it with Task Scheduler on Windows, launchd on a Mac or a systemd timer on Linux.

> [!NOTE]
> The app and the command share one alert log. Whichever finds an alert first announces it; the other stays quiet,
> so you don't get the same alert twice.

Chapter 4 looks back at closed trades: the statistics and the Performance view.
