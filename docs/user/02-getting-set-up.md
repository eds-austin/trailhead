# 2. Getting set up

Before you record a trade, Trailhead needs two things: at least one portfolio to put it in, and prices to measure it
against. This chapter covers both, then walks through the Dashboard, the page that brings every portfolio together.

## Portfolios

A portfolio is a group of positions that you want to track together. It isn't a brokerage account: one portfolio can
hold positions from several accounts, and one account can feed several portfolios. Organize them the way you think
about your money, for example one for swing trades and one for long-term holdings.

Each portfolio has a type, and the type decides how its positions are measured:

| Type | For | Measures |
|---|---|---|
| **Stock Trading** | Trades with an initial stop and an exit plan | R multiples, the exit ladder, open risk, win rate, expectancy |
| **Long-term Holdings** | Buy-and-hold stocks, ETFs, income investments and precious metals | Total return, dividends, yield on cost, expected income |
| **Cash** | Savings accounts and money market funds | Balances, interest, APY |

Chapters 3 and 4 cover Stock Trading, Chapter 5 Long-term Holdings and Chapter 6 Cash.

### Creating a portfolio

Choose **File ▸ New portfolio…**, or **＋ New portfolio** in the sidebar, and fill in:

- **Name**: anything you like. It appears in the sidebar and on the Dashboard.
- **Type**: one of the three above. It can't be changed later.
- **Max amount** and **Risk per trade %** (Stock Trading only): together they set the risk budget per trade, as
  described in Chapter 1. The dialog shows the resulting amount as you type. Max amount is also the ceiling for the
  portfolio's Deployed / Max figure, and Trailhead warns you when a buy would take you past it.
- **Settles in** and **From** (only once you have a Cash portfolio): the cash account this portfolio's buys, sells and
  dividends move money in, from a given date. Chapter 6 explains how that works.

To change these settings later, right-click the portfolio in the sidebar and choose **Rename / edit settings…**. The
same menu can **Archive** a portfolio you no longer use: it disappears from the sidebar and the Dashboard, but its data
stays in your database and in your backups.

### Moving around

The sidebar lists the Dashboard and your portfolios. You can also switch pages from the menu under the page title, or
from the keyboard:

- **Ctrl+0** opens the Dashboard.
- **Ctrl+1** to **Ctrl+9** open your portfolios in sidebar order.
- **Ctrl+\\** collapses the sidebar to icons, which leaves more room for the positions table.

## Prices

Trailhead gets prices from Yahoo Finance by default. It's free and needs no account, but it's an unofficial source and
occasionally fails or changes; when it does, you can always enter prices by hand.

### Refreshing

Press **F5**, or click the refresh button next to the page title, to fetch the latest prices. A refresh covers every
symbol you hold, plus positions you closed in the last 30 days:

- **Every time:** the current quote and any new daily price bars.
- **Once a day:** the company name, sector and next earnings date, and the dividend and split history.

The chip beside the title shows when prices were last updated. It turns to a warning when they're more than one trading
day old, and to an error when the last refresh failed; hover over it for the details.

Trailhead refreshes prices when it starts. In **Settings** (Ctrl+,), under Market data, you can turn that off, and turn
on **Auto refresh** every 5, 15, 30 or 60 minutes. Auto refresh only runs on weekdays between 9:30 AM and 4:00 PM New York time.

> [!NOTE]
> Milestones count on the daily close (Chapter 1), so a position can show a new milestone the first time you refresh
> after 4 PM New York time, even though nothing changed during the day.

### When Yahoo doesn't recognize a symbol

Some symbols are spelled differently at Yahoo: Berkshire Hathaway's class B shares are **BRK-B**, not BRK.B. A
position Yahoo doesn't recognize shows a **No price** badge. Double-click the badge, or choose **Change symbol…** from
the position's right-click menu, to search for the right spelling. (Long-term Holdings also shows a **Find symbol**
button in the Action column.) Choosing a symbol renames it everywhere it appears, in every portfolio, and fetches its
prices.

### Entering a price by hand

Choose **Data ▸ Manual price…**, or **Override price…** from a position's right-click menu, to set a price yourself.
A manual price is marked with an **M** badge and is replaced by the next fresh quote, unless you tick **Pin** to keep
it.

To work without Yahoo at all, set the provider in Settings to **Manual prices only (offline)**. Trailhead then never
goes online, and every price is one you've entered.

### Sectors

Trailhead uses Yahoo's sector for each symbol in the positions table and in the allocation charts. If a sector is
missing or you'd classify a stock differently, double-click its Sector cell or choose **Edit sector…** from the
right-click menu. A sector you set yourself is kept when prices refresh.

## The Dashboard

The Dashboard shows all of your portfolios on one page. The period buttons at the top right (**MTD**, **QTD**,
**YTD**, **12M**, **All**) set the time span for every figure on the page that depends on one.

### Summary

The band at the top shows:

- **Total value** of all portfolios, with today's change.
- **P/L** for the period: realized and unrealized gains and losses plus income.
- **Income** for the period: dividends and interest received.

### Cumulative P/L chart

The chart shows how your P/L built up over the period: a white line for all portfolios together, and a colored line
for each portfolio. The area under the total is green while you're ahead and red while you're behind.

- The legend above the chart shows each line's P/L for the period. Click an entry to hide or show its line; Trailhead
  remembers your choice.
- Hover over the chart to read every line's value on that day.
- The heading shows the period's high and low for the total, with their dates.

### Portfolios table

One row per portfolio, plus a total, with its value, share of the total, today's change, P/L and income for the
period, current unrealized P/L, open risk, and a trend line of P/L over the period. Double-click a row to open the portfolio.

### Today, attention and allocation

Three panels sit below the table:

- **Today's biggest moves**: the holdings that moved most today, by percentage, across all portfolios.
- **Needs attention**: everything the portfolios' tables would show in their Action columns, across all portfolios,
  most urgent first. Red is urgent (a stop hit, a cash balance below zero); amber is due (a sale or stop raise, a
  dividend or interest to confirm, a split to review, a missing price, open risk above your limit); muted items are
  to watch (near a stop, earnings within your **Earnings within days** setting, an ex-dividend date coming up).
  When nothing is urgent or due, it says so.
- **Allocation**: how your total value splits by portfolio or, with the switch, by sector.

> [!NOTE]
> The open-risk limit in Needs attention comes from **Settings ▸ Alerts ▸ Open risk warn %**. Open risk is what you'd
> lose if every open position fell to its current stop, as a share of the portfolio's value.

Chapter 3 takes a Stock Trading position from the first buy to the last sale.
