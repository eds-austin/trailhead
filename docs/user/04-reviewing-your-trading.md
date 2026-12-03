# 4. Reviewing your trading

Chapter 3 was about the trade in front of you. This chapter is about the trades behind you: whether your system has an
edge, which setups earn it, and whether you have enough trades to tell. Everything here is in R, so results from
different position sizes and different stocks add up fairly.

## Choose what the statistics count

Two controls at the top right of a Stock Trading portfolio decide which closed trades every figure in this chapter
counts, and what counts as one trade. Set them before you read anything else.

1. In **Period**, choose the trades closed in the month, quarter or year to date (**MTD**, **QTD**, **YTD**), the
   **Last 12 months**, or **All**. Open positions don't count until they're closed.
2. In **Stats by**, choose **Lot** or **Position**:
   - **Lot**: each buy counts as one trade, closed when its last share is sold. An add-on buy is a separate trade.
   - **Position**: all the lots of one symbol count as one trade, closed when the whole position is. Its R is the
     total P/L divided by the total initial risk of its lots.

Lots are the default because each lot has its own entry, stop and plan. Switch to positions to see how your trades
did as you'd describe them: "the NVDA trade", add-ons included.

## Read the summary strip

The cards at the top of a Stock Trading portfolio fall into two groups: where things stand now, and how the closed
trades did in the period.

![The top of a Stock Trading portfolio: Stats by set to Lot and Period to YTD, ten summary cards from Portfolio value to R / StDev, and the R distribution card with a histogram of closed trades](images/summary-strip.png "The summary cards and the R distribution card. In a narrower window, like this one, the cards wrap onto three rows.")

**Where things stand now:**

- **Portfolio value**: the market value of open positions, with today's change. A short counts as negative, so
  shorts are netted against longs. Cash isn't included; it lives in a Cash portfolio (Chapter 6).
- **Unrealized P/L**: open positions' gain or loss, and as a share of their cost.
- **Open risk**: what you'd lose if every open position moved to its current stop, and that as a share of the value.
  It turns amber above the limit in **Settings ▸ Alerts ▸ Open risk warn %**. With shorts open, the share is of the
  gross value, where a short counts at its full size.
- **Deployed / Max**: the cost of your open lots against the portfolio's max amount. A short counts at the value you
  sold it for.

**How closed trades did in the period:**

- **Realized P/L**: from every sale in the period, including partial sales of positions that are still open.
- **Dividends**: received on this portfolio's stocks.
- **Win %**: the share of closed trades that made money, with the win–loss count.
- **Profit factor**: gross profit divided by gross loss, in dollars. Above 1, the winners outweigh the losers.
- **Expectancy**: the average R of closed trades (Chapter 1).
- **R / StDev**: expectancy divided by the standard deviation of the R results; higher means more consistent.

## Read the R distribution

The card beside the summary is a histogram of the closed trades in the period, in half-R steps: red bars for losses,
green for wins, and a dashed line at the expectancy. It shows what the averages hide. An expectancy of +1R built on
many small wins is a different system from one built on a single 10R trade.

To see your open positions by sector instead, click the pie-chart icon in the card's corner. The donut shows at a
glance whether you're carrying several trades in the same part of the market. The bar-chart icon brings the histogram
back.

## Compare setups in the Performance view

The Performance view puts groups of closed trades side by side, so you can see which setups earn your edge and which
don't.

1. Above the positions table, click **Performance**.
2. In **Group by**, choose how to group the trades:
   - **Strategy**: Pullback, Breakout, Reversion.
   - **Time frame**: Monthly/Weekly, Weekly/Daily, Daily/Hourly, Intraday.
   - **Exit plan**: 1-3-6 or 1-2-3.
   - **Strategy × TF**: each strategy, with its time frames listed under it.
   - **Direction**: long trades and short trades.
3. To see one group's trades in the R distribution card, click its row.
4. To go back to the positions, click **Positions**.

![The Performance view grouped by strategy: rows for Breakout, Pullback and Reversion, each marked LOW SAMPLE, and an All strategies total row, with columns from Closed to R range](images/performance-view.png "Grouped by strategy. The table continues to the right with StDev, SQN, P/L and Avg days.")

Trades you didn't tag appear as **(none)**, and the last row totals every group. The columns:

| Column | Shows |
|---|---|
| Closed / Open | Trades closed in the period, and trades still open |
| Win % | Share of winners, with the win–loss count |
| Avg win / Avg loss | Average R of the winning and of the losing trades |
| Profit factor | Gross profit ÷ gross loss |
| Expectancy | Average R, with its ± range underneath |
| R range | Every trade's R, and the expectancy with its range (below) |
| StDev | How widely the R results vary |
| SQN | System Quality Number, with its rating underneath |
| P/L | Realized dollars from the closed trades |
| Avg days | Average time from entry to close |

> [!NOTE]
> The Performance view counts only closed trades. A setup with three big winners still open can look weak here until
> they close; the **Open** column shows how many are still running.

### Read the R range

The R range column draws each group's results on one scale. The top lane has a dot for every closed trade at its R,
green for wins and red for losses, so you can see the spread at a glance. The bottom lane has a diamond at the
expectancy and a line across the range where the true expectancy probably lies (about 95% likely: the expectancy plus
or minus two standard errors).

That range is the honest answer to "is this setup working?":

- If the whole line is above 0, the group has a measurable edge.
- If the line crosses 0, there's no evidence of an edge yet, however good the average looks.
- If two groups' lines overlap a lot, you can't yet tell which is better.

The range narrows as trades accumulate. A group with fewer than 10 closed trades is marked **LOW SAMPLE**. In the
screenshot above, Breakout's and Reversion's lines cross 0, so neither has shown an edge yet. Pullback's sits above 0,
but on four trades it's still marked LOW SAMPLE: a promising start, not a proven edge.

### Read the SQN

The System Quality Number, introduced by Van Tharp, combines expectancy, consistency and the number of trades into one
figure: the square root of the number of trades (up to 100) times the expectancy, divided by the standard deviation.
Trailhead shows Tharp's rating with it:

| SQN | Rating |
|---|---|
| below 1.6 | Poor |
| 1.6 | Below avg |
| 2 | Average |
| 2.5 | Good |
| 3 | Excellent |
| 5 | Superb |
| 7 and up | Holy grail |

An SQN above 2 means the expectancy's range clears zero. Tharp considered fewer than 30 trades too few for the number
to mean much, and Trailhead shows it muted until a group has 30.

Chapter 5 turns to long-term holdings, where the questions are total return and income rather than R.
