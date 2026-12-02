# 4. Reviewing your trading

Chapter 3 was about the trade in front of you. This chapter is about the trades behind you: whether your system has an
edge, which setups earn it, and whether you have enough trades to tell. Everything here is in R, so results from
different position sizes and different stocks add up fairly.

## Two choices that apply to everything

Two controls at the top right of a Stock Trading portfolio decide what the statistics count.

**Period** limits them to trades closed in the month, quarter or year to date, the last 12 months, or all time. Open
positions don't count until they're closed.

**Stats by** sets the unit of a trade:

- **Lot**: each buy counts as one trade, closed when its last share is sold. An add-on buy is a separate trade.
- **Position**: all the lots of one symbol count as one trade, closed when the whole position is. Its R is the total
  P/L divided by the total initial risk of its lots.

Lots are the default because each lot has its own entry, stop and plan. Switch to positions to see how your trades
did as you'd describe them: "the NVDA trade", add-ons included.

## The summary strip

The cards at the top of a Stock Trading portfolio fall into two groups.

**Where things stand now:**

- **Portfolio value**: the market value of open positions, with today's change. Cash isn't included; it lives in a
  Cash portfolio (Chapter 6).
- **Unrealized P/L**: open positions' gain or loss, and as a share of their cost.
- **Open risk**: what you'd lose if every open position fell to its current stop, and that as a share of the value.
  It turns amber above the limit in Settings ▸ Alerts.
- **Deployed / Max**: the cost of your open lots against the portfolio's max amount.

**How closed trades did in the period:**

- **Realized P/L**: from every sale in the period, including partial sales of positions that are still open.
- **Dividends**: received on this portfolio's stocks.
- **Win %**: the share of closed trades that made money, with the win–loss count.
- **Profit factor**: gross profit divided by gross loss, in dollars. Above 1, the winners outweigh the losers.
- **Expectancy**: the average R of closed trades (Chapter 1).
- **R / StDev**: expectancy divided by the standard deviation of the R results; higher means more consistent.

## The R distribution

The card beside the summary is a histogram of the closed trades in the period, in half-R steps: red bars for losses,
green for wins, and a dashed line at the expectancy. It shows what the averages hide. An expectancy of +1R built on
many small wins is a different system from one built on a single 10R trade.

The switch in the card's corner changes it to a donut of your open positions by sector, so you can see at a glance
whether you're carrying several trades in the same part of the market.

## The Performance view

Switch the table from **Positions** to **Performance** to compare groups of closed trades side by side. **Group by**
sets the groups:

- **Strategy**: Pullback, Breakout, Reversion.
- **Time frame**: Monthly/Weekly, Weekly/Daily, Daily/Hourly, Intraday.
- **Exit plan**: 1-3-6 or 1-2-3.
- **Strategy × Time frame**: each strategy, with its time frames listed under it.

Trades you didn't tag appear as **(none)**, and the last row totals every group. Click a row to show that group's
trades in the R distribution card.

The columns:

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

### Reading the R range

The R range column draws each group's results on one scale. The top lane has a dot for every closed trade at its R,
green for wins and red for losses, so you can see the spread at a glance. The bottom lane has a diamond at the
expectancy and a line across the range where the true expectancy probably lies (about 95% likely: the expectancy plus
or minus two standard errors).

That range is the honest answer to "is this setup working?":

- If the whole line is above 0, the group has a measurable edge.
- If the line crosses 0, there's no evidence of an edge yet, however good the average looks.
- If two groups' lines overlap a lot, you can't yet tell which is better.

The range narrows as trades accumulate. A group with fewer than 10 closed trades is marked **LOW SAMPLE**.

### SQN

The System Quality Number, introduced by Van Tharp, combines expectancy, consistency and the number of trades into one
figure: the square root of the number of trades (up to 100) times the expectancy, divided by the standard deviation.
Trailhead shows Tharp's rating with it:

| SQN | Rating |
|---|---|
| below 1.6 | Poor |
| 1.6 | Below average |
| 2 | Average |
| 2.5 | Good |
| 3 | Excellent |
| 5 | Superb |
| 7 and up | Holy grail |

An SQN above 2 means the expectancy's range clears zero. Tharp considered fewer than 30 trades too few for the number
to mean much, and Trailhead shows it muted until a group has 30.

> [!NOTE]
> The Performance view counts only closed trades. A setup with three big winners still open can look weak here until
> they close; the **Open** column shows how many are still running.

Chapter 5 turns to long-term holdings, where the questions are total return and income rather than R.
