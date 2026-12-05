# 1. R-multiple Trading

Trailhead measures every trade in R and manages every exit with a ladder. This chapter explains both, along with the
rules Trailhead follows when it decides that a milestone has been reached or a stop has been hit. The rest of the
manual assumes them.

## R: the risk you set at entry

R is the amount you stand to lose on a trade if your initial stop is hit. It's fixed the moment you enter:

- **R per share** is your entry price minus your initial stop.
- **R in dollars** is R per share times the number of shares you bought.

Buy 100 shares at $50 with an initial stop at $47 and R is $3 a share, or $300 for the position.

Every result is then expressed as a multiple of R. Sell at $56 and you've made $6 a share, which is 2R. Get stopped
out at $47 and you've lost 1R. Sell at $48.50 and you've lost 0.5R.

R stays the same for the life of the trade. Raising the stop later doesn't change it, because R measures the risk
you accepted when you entered, not the risk that's left. That's what makes it a fair yardstick across trades: a 2R
gain on a $20 stock and a 2R gain on a $400 stock are the same result.

## Expectancy: whether the system works

Once your trades are in R, their average tells you what your system earns per trade, for each dollar you risk. That
average is the **expectancy**. An expectancy of +0.5R means a typical trade makes half of what it risks; across 50
trades risking $1,000 each, that's about $25,000.

A positive expectancy over enough trades is evidence that your system has an edge. A good month isn't. Chapter 4
covers expectancy and the other statistics Trailhead keeps, including the System Quality Number (SQN), which also
accounts for how consistent your results are.

## Position size follows from risk

Each Stock Trading portfolio has two settings that decide how much you risk per trade:

- **Max amount**: the most you plan to have invested in the portfolio at once.
- **Risk per trade %**: the share of the max amount you're willing to lose on one trade.

Their product is your risk budget per trade. With a max amount of $100,000 and 1% risk per trade, every trade may
risk $1,000.

The stop then determines the size. With a $1,000 budget and $3 of risk per share, you can buy 333 shares. Trailhead
suggests 332, because it rounds down to a multiple of 4: profits are taken in quarters, and 332 shares sell in four
whole tranches of 83.

A wide stop gives you fewer shares and a tight stop gives you more, but the dollar risk stays the same. That's the
point: the chart decides where the stop goes, and the budget decides how many shares you buy.

> [!NOTE]
> The suggested size appears in the New buy dialog as a **Use suggested** link next to Shares, once there's a price
> and an initial stop. The dialog fetches the current price when you enter the symbol. Chapter 3 shows it in use.

## Lots and positions

Each buy is a **lot**, with its own entry, initial stop, R and exit ladder. If you add to a position later, the
add-on is a new lot with its own R; it doesn't change the first one.

A **position** is all the lots of one symbol from your first buy until you've sold every share. Trailhead shows
positions as rows and their lots, sales and stop changes underneath.

## The exit ladder

The ladder is a fixed schedule for taking profits and moving the stop up as a trade works. Each step is a
**milestone**: a price level, measured in R from your entry, where the plan says to act. You choose one of two plans
when you enter a trade.

### 1-3-6: the default, for trades with room to run

Sell a quarter at 1R, 3R and 6R, and let the last quarter ride with a trailing stop.

| Price reaches | Sell | Move the stop to |
|---|---|---|
| 1R | ¼ of the shares | entry − 0.5R |
| 2R | nothing | entry (break-even) |
| 3R | ¼ | entry |
| 6R | ¼ | 3R |
| 9R, 12R, 15R … | nothing | 3R below the new level |

### 1-2-3: for shorter trades

Sell a quarter at 1R, 2R and 3R, and trail the last quarter 1R behind the price.

| Price reaches | Sell | Move the stop to |
|---|---|---|
| 1R | ¼ | entry (break-even) |
| 2R | ¼ | 1R |
| 3R | ¼ | 2R |
| 4R, 5R, 6R … | nothing | 1R below the new level |

The last quarter, the **runner**, stays open until its trailing stop is hit. If the share count doesn't divide by 4,
the first three tranches are equal and the runner takes the remainder.

For the 332-share trade at $50 with a $47 stop and the 1-3-6 plan, that works out as:

| Milestone | Price | Sell | New stop |
|---|---|---|---|
| 1R | $53 | 83 | $48.50 |
| 2R | $56 | — | $50.00 |
| 3R | $59 | 83 | $50.00 |
| 6R | $68 | 83 | $59.00 |
| 9R | $77 | — | $68.00 |

## When a milestone counts, and when a stop is hit

The two sides of the ladder follow different rules, on purpose.

**Milestones count on the daily close.** A milestone is reached when a day closes at or above its level, not when
the price touches it during the day. Trailhead tracks the highest close since you entered; once that close passes a
milestone, the milestone stays reached even if the price falls back. Today's close counts after the market closes at
4 PM New York time. This keeps you from selling into an intraday spike that doesn't hold.

**Stops are checked against the live price.** A stop exists to protect you, so Trailhead flags a stop hit as soon as
the current price is at or below it, without waiting for the close.

> [!NOTE]
> If the price trades above a milestone during the day, Trailhead highlights the next-target chip in the positions
> table to show it's likely to be reached at the close. It isn't reached until then.

## Short trades

A short works the same way, upside down. You sell borrowed shares first and buy them back later, so your initial stop
sits above the entry, and R per share is the stop minus the entry. Short 100 shares at $50 with a stop at $53 and R
is $3 a share, as before. Cover at $44 and you've made 2R; get stopped out at $53 and you've lost 1R.

The ladder is mirrored. The 1R milestone is $47, 3R is $41, and each stop move brings the stop down towards the
price. A milestone counts when a day closes at or below its level, Trailhead tracks the lowest close instead of the
highest, and a stop is hit when the price is at or above it. Position size comes from the same risk budget.

## Suggestions, not orders

Trailhead never acts for you. When a milestone is reached it suggests a sale, a stop raise or both; when a stop is
hit it suggests selling the shares that are left. Each suggestion appears in the position's Action column and in the
detail pane, and as an alert in the app's bell; you can also have alerts sent as desktop notifications or to Discord.

Nothing changes until you confirm it. You record the sale you actually made, at the price you actually got, and
confirm the stop you actually set. If you deviate from the plan, sell fewer shares or skip a step, Trailhead keeps
going from what you recorded and shows how far you are from the ladder.

Chapter 2 sets up your portfolios and prices. Chapter 3 takes a trade through these steps in the app.

## Further reading

- Van K. Tharp, *Trade Your Way to Financial Freedom*. The book that made R multiples, expectancy and position sizing
  widely known.
- Van K. Tharp, *Super Trader*. Builds on the first book: position sizing to meet your objectives, system quality and
  the trader's own psychology.
- Joe Rabil, *Advanced Trend and Momentum Trading*. A video course available at
  <https://rsr-trading-course.teachable.com/p/all-the-courses>.
