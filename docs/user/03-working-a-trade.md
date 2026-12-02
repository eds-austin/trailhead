# 3. Working a trade

This chapter follows a Stock Trading position from the first buy to the last sale: entering it, reading it in the
positions table, acting when the ladder calls for it, and getting told when that happens.

## Entering a buy

Open the portfolio and choose **＋ New Trade** (Ctrl+N). The dialog opens on **▲ BUY**; press **B** or **S** to
switch sides.

1. **Symbol.** Type the ticker. Trailhead shows the company name and fetches the current price into **Price**.
2. **Initial stop.** Enter the stop the chart gives you. It's required: without it there's no R.
3. **Shares.** Click **Use suggested** next to the field to fill in the most shares your risk budget allows,
   rounded down to a multiple of 4. The cursor moves to Price.
4. **Price.** Place your order with your broker, then type the price you actually got. The suggestion was based on
   the quote; the fill is what counts.
5. **Strategy, Timeframe and Exit plan.** Strategy is Pullback, Breakout or Reversion; Timeframe is Monthly/Weekly,
   Weekly/Daily, Daily/Hourly or Intraday. Both are optional, but the Performance view (Chapter 4) groups your
   results by them, so they're worth filling in. Exit plan is 1-3-6 or 1-2-3, as described in Chapter 1.
6. **Date** defaults to today. Change it if you're entering an older trade.

> [!NOTE]
> **Use suggested** is the quickest way to size a trade by risk, and it's hidden until it can work: it only appears once
> there's a price and an initial stop. If your budget covers fewer than 4 shares, it suggests the plain share count
> and says the position is too small to sell in quarters.

The panel under the fields shows the trade before you save it: R per share, the dollar risk and its share of your max
amount, the cost, and the price of each R level. It also warns you if:

- the stop isn't below the price (you can't save until it is);
- the risk is more than your per-trade budget;
- the buy would take the portfolio's Deployed figure past its Max amount.

The last two are warnings, not rules. The button changes to **Save anyway**, and the trade is yours to make.

### Adding to a position

To buy more of something you already hold, right-click the position and choose **Add-on buy…**. The add-on is a new
lot with its own entry, initial stop, R and ladder; the original lot is unchanged.

## Reading the positions table

Each row is a position. The filter above the table shows **Open**, **Closed** or **All** positions, and the search
box (Ctrl+F) narrows it to a symbol.

The columns that matter most while a trade is open:

- **Shares**: open shares / original shares.
- **Stop**: the current stop and its distance from the last price. The chip turns amber when the price is near the
  stop and red when the stop is hit.
- **Next target**: the next whole R above the highest close, and its distance. The chip fills in when the price is
  above it during the day (see Chapter 1).
- **R now**: the open shares' unrealized gain or loss in R.
- **Open risk**: what you'd lose if the price fell to the current stop now.
- **Action**: what the ladder says to do next, such as *Sell 83 sh @1R* or *Raise stop → $50.00*.

Two row markings tell you where to look first. A **red tint and red bar** on the left mean a stop has been hit. An
**amber bar** means an action is due.

Click the arrow at the start of a row, or press Enter or Space, to unfold the position. Underneath are its trades,
oldest first: **▲ BUY** rows for each lot, **▼ SELL** rows for each sale, and **▲ STOP** rows for each stop change,
with where it came from. To hide the stop rows, turn off **View ▸ Show stop changes**. **Columns** above the table
shows or hides columns.

## Acting on the ladder

When a position has something to do, hover over its Action cell and use the button that appears, or right-click the
row.

### Recording a sale

Click **Record sell**. The dialog opens on **▼ SELL** with the lot, the tranche size and the last price filled in.
Change the price to what you actually got, and the share count if you sold a different amount, then save. The
**Use tranche** link puts the suggested tranche size back.

You can sell at any time, not only when the ladder says so: right-click the position and choose **Record sell…**. If
you sell more shares than the chosen lot has open, Trailhead offers to split the sale across lots, oldest first.

### Confirming a stop raise

Click **Confirm stop** after you've moved the stop at your broker. Trailhead records the new stop. If it's behind by
more than one milestone, it records one raise per milestone, each dated the day the price first closed there, so
the stop history stays accurate even if you confirm a few days late.

To set a stop that isn't on the ladder, for example a tighter one after an earnings warning, right-click and choose
**Set stop…**. Stop changes appear as **▲ STOP** rows; right-click one to undo it.

> [!NOTE]
> If you entered a trade after the fact, or confirmed raises late, **Rebuild stop history from ladder…** in the
> right-click menu re-dates every ladder raise to the day its milestone was reached. Stops you set by hand are kept.

### Recording a stop-out

When a stop is hit, the Action column shows **Stop hit — sell N sh** and the button is **Record stop-out**. Enter
the price you actually sold at. The sale is recorded with a **Stop-out** badge, so the trade history shows which exits
the stop made for you.

### Fixing mistakes

Double-click a trade row, or select it and press Ctrl+E, to edit it. Press Del, or choose **Delete trade** from the
right-click menu, to remove it. A buy can't be deleted while it has sales; delete those first.

## The detail pane

Double-click a position, or press Ctrl+J, to open the detail pane below the table. Press Ctrl+J again to close it.

The chart on the left shows daily candles with an 18-day moving average and volume, and the trade's levels: the entry,
the current stop, the next target and the R ladder. Buys and sells are marked on the candles, an **E** marks the next
earnings date, and small ticks mark dividend ex-dates. Hover over the chart to read a day's prices.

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

An alert says the same thing as the position's Action cell, for example *Stop hit — sell 9 sh*. The bell at the top
right shows how many alerts you haven't acknowledged. Click it to open the list, grouped by urgency (a stop hit first,
then targets, then near-stop and earnings warnings); click an alert to jump to the position, or **Ack** to clear it.
Each alert is raised once, so a stop that stays hit doesn't keep alerting.

Dividends, split reviews and cash interest show in the tables and on the Dashboard, but don't alert.

### Desktop notifications and Discord

New alerts also appear as desktop notifications, so you see them while you're in another app. Turn them off under
**Settings ▸ Alerts ▸ Desktop notifications**.

To get them on your phone, use Discord. Create a webhook for a channel in your Discord server (Server settings ▸
Integrations ▸ Webhooks), paste its URL into **Settings ▸ Discord**, and choose which kinds of alert to send. **Send
test** checks the connection.

### Alerts while Trailhead is closed

Trailhead can also check for alerts with no window open, so they reach Discord while you're away from your desk.
The command

```bash
trailhead --check-alerts --market-hours
```

refreshes prices, checks every portfolio, posts new alerts to Discord and exits. With `--market-hours` it does
nothing outside weekdays 9:25 AM to 4:30 PM New York time, so you can run it every 15 minutes around the clock. The
appendix shows how to schedule it with a systemd timer.

> [!NOTE]
> The app and the command share one alert log. Whichever finds an alert first announces it; the other stays quiet,
> so you don't get the same alert twice.

Chapter 4 looks back at closed trades: the statistics and the Performance view.
