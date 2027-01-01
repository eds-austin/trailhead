# 2. Getting set up

Before you record a trade, Trailhead needs two things: at least one portfolio to put it in, and prices to measure it
against. This chapter installs Trailhead, covers both, then walks through the Dashboard, the page that brings every
portfolio together. If you'd like to look around first, start with the demo.

## Install Trailhead

Trailhead runs on Windows 10 and 11 (64-bit), on Macs with Apple silicon (M1 or later, macOS 14 Sonoma or later),
and on Linux. All three downloads are on the [download page](https://ericstager.com/trailhead/download/).

### On Windows

1. On the download page, click **Download for Windows**.
2. Open the downloaded file.
3. Windows says **Windows protected your PC**, because the installer isn't signed yet. Click **More info**, then
   **Run anyway**.
4. Follow the installer. It installs Trailhead for your user only, so it doesn't ask for an administrator password.

Trailhead opens when the installer finishes, and it's in the Start menu from then on.

### On Linux

1. On the download page, click **Download for Linux**.
2. Open it in KDE Discover or GNOME Software and click **Install**. Or, in a terminal:

   ```bash
   flatpak install --user trailhead-<version>.flatpak
   ```

3. Start Trailhead from your application menu.

The Flatpak uses the KDE runtime from Flathub, which most distributions already have set up.

### On a Mac

1. On the download page, click **Download for Mac**.
2. Open the downloaded file, and drag **Trailhead** onto **Applications** in the window that appears.
3. Open Trailhead from Applications or Launchpad. macOS won't open it the first time, because Trailhead isn't
   notarized by Apple yet. Click **Done**.
4. Open **System Settings ▸ Privacy & Security**, scroll down to **Security**, and click **Open Anyway** next to the
   message about Trailhead. Confirm with **Open Anyway** and your password or Touch ID.

Trailhead opens, and from then on it opens like any other app. You can eject the disk image and delete it.

> [!NOTE]
> Trailhead's shortcuts are written here as they are on Windows and Linux. On a Mac, press ⌘ Command wherever this
> manual says Ctrl: ⌘N for a new trade, ⌘, for Settings. Refresh prices is ⌘R as well as F5, and Delete trade is
> ⌘⌫ as well as Del. Settings and Quit are in the **Trailhead** menu rather than **Edit** and **File**.

> [!NOTE]
> To update, install the new version the same way, over the old one; on a Mac, choose **Replace** when Finder asks.
> If a version needs anything more, the download page says so. Your portfolios aren't part of the program, so
> updating, or uninstalling, leaves them where they are. Chapter 8 says where that is.

## Try the demo

The demo is a separate profile with three portfolios of made-up trades: **Swing trades** (Stock Trading, with open
positions, closed trades and a short), **Retirement** (Long-term Holdings) and **Emergency fund** (Cash). Use it to see
what the tables, charts and statistics look like with a year of trading in them, before you enter your own.

1. On the empty Dashboard, click **Try the demo**. If you already have portfolios, click your name at the top right of
   the header and choose **Try the demo** from the profile menu.
2. Look around: open the portfolios, add a trade, record a sale, move a stop. Nothing you do here reaches your own
   portfolios.
3. To go back to your own portfolios, click **Demo** at the top right and choose your name.

The header shows a **DEMO** badge beside the profile name while the demo is open, and the price chip reads
**Made-up prices**. Once you've tried it, the demo stays in the profile menu as **Demo** until you remove it.

The tickers are real companies, but the prices, trades and dividends are invented, so the demo never fetches prices:
the refresh button and **F5** are turned off. It sends no desktop or Discord notifications and makes no backups.

- **Start over:** choose **Reset demo…** from the profile menu while the demo is open. Trailhead builds it again with
  the trades dated up to today, and anything you added or changed in it is gone.
- **Remove it:** from your own profile, choose **Remove a profile…** and pick **Demo**. You can add it again later
  with **Try the demo**.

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

### Create a portfolio

Create one portfolio for each way you manage money. The type can't be changed later, so pick it with the table above
in mind.

![The New portfolio dialog for a Stock Trading portfolio named Swing trades, with a max amount of 100000 and 1% risk per trade; the line under the fields reads Risk per trade = $1,000.00](images/portfolio-dialog.png "For a Stock Trading portfolio, the line under the fields shows the risk budget per trade as you type.")

1. Choose **File ▸ New portfolio…**, or **＋ New portfolio** in the sidebar.
2. In **Name**, type a name. It appears in the sidebar and on the Dashboard.
3. Choose a **Type**.
4. For a Stock Trading portfolio, fill in **Max amount** and **Risk per trade %**. Together they set your risk budget
   per trade, as described in Chapter 1, and the dialog shows the amount as you type. Max amount is also the ceiling
   for the portfolio's Deployed / Max figure; Trailhead warns you when a buy would take you past it.
5. If you have a Cash portfolio, choose the account this portfolio's money moves through in **Settles in**, and the
   date it starts in **From**. Chapter 6 explains how that works. Otherwise leave it at **No cash account**.
6. Click **Create portfolio**.

Trailhead opens the new portfolio, ready for its first trade.

### Edit or archive a portfolio

1. Right-click the portfolio in the sidebar.
2. Choose **Rename / edit settings…** to change its name, max amount, risk or cash account, or **Archive** to hide a
   portfolio you no longer use.

An archived portfolio disappears from the sidebar and the Dashboard, but its data stays in your database and in your
backups.

### Move between pages

The sidebar lists the Dashboard and your portfolios. You can also:

- choose a page from the menu under the page title;
- press **Ctrl+0** for the Dashboard, or **Ctrl+1** to **Ctrl+9** for your portfolios in sidebar order;
- press **Ctrl+\\** to collapse the sidebar to icons, which leaves more room for the positions table.

## Prices

Trailhead gets prices from Yahoo Finance by default. It's free and needs no account, but it's an unofficial source and
occasionally fails or changes; when it does, you can always enter prices by hand.

![The left end of the header over a portfolio named Swing trades: its name with a menu, a chip reading Prices updated Dec 1, 3:30 PM, and the refresh button](images/header.png "The header over a portfolio named Swing trades: the portfolio's name, the price chip and the refresh button.")

The chip beside the page title (the open portfolio's name) shows when prices were last updated. It turns to a warning when they're more than one
trading day old, and to an error when the last refresh failed; hover over it for the details.

### Refresh prices

Press **F5**, or click the refresh button next to the price chip.

A refresh covers every symbol you hold, plus positions you closed in the last 30 days:

- **Every time:** the current quote and any new daily price bars.
- **Once a day:** the company name, sector and next earnings date, and the dividend and split history.

> [!NOTE]
> Milestones count on the daily close (Chapter 1), so a position can show a new milestone the first time you refresh
> after 4 PM New York time, even though nothing changed during the day.

### Refresh automatically

Trailhead refreshes prices when it starts. To change that, or to refresh during the day as well:

1. Open **Settings** (Ctrl+,).
2. Under **Market data**, tick or untick **Refresh prices on startup**.
3. In **Auto refresh**, choose how often: every 5, 15 or 30 minutes, or every hour.
4. Click **Save**.

Auto refresh only runs on weekdays between 9:30 AM and 4:00 PM New York time.

### Fix a symbol Yahoo doesn't recognize

Some symbols are spelled differently at Yahoo: Berkshire Hathaway's class B shares are **BRK-B**, not BRK.B. A position
Yahoo doesn't recognize shows a **No price** badge.

1. Double-click the **No price** badge, or choose **Change symbol…** from the position's right-click menu. (Long-term
   Holdings also shows a **Find symbol** button in the Action column.)
2. Type the symbol or the company name and click **Search**.
3. Pick the right match and click **Use symbol**.

Trailhead renames the symbol everywhere it appears, in every portfolio, and fetches its prices.

### Enter a price by hand

1. Choose **Data ▸ Manual price…**, or **Override price…** from a position's right-click menu.
2. Enter the **Symbol** (already filled in from the right-click menu), the **Price** and, if it isn't now, the time
   in **As of**.
3. To keep this price even when a fresh quote arrives, tick **Pin**.
4. Click **Set price**.

A manual price is marked with an **M** badge. Without Pin, the next fresh quote replaces it.

To work without Yahoo at all, set **Provider** in Settings to **Manual prices only (offline)**. Trailhead then never
goes online, and every price is one you've entered.

### Change a sector

Trailhead uses Yahoo's sector for each symbol in the positions table and in the allocation charts. If a sector is
missing or you'd classify a stock differently:

1. Double-click the position's **Sector** cell, or choose **Edit sector…** from its right-click menu.
2. Choose a sector from the list, or type your own.
3. Click **Save**.

A sector you set yourself is kept when prices refresh.

## Read the Dashboard

The Dashboard shows all of your portfolios on one page. Press **Ctrl+0** to open it. The period buttons at the top
right (**MTD**, **QTD**, **YTD**, **12M**, **All**) set the time span for every figure on the page that depends on one.

![The top of the Dashboard: the period buttons with YTD selected, a band with total value, P/L and income, and the cumulative P/L chart with a line for all portfolios and one for each portfolio](images/dashboard-top.png "The summary band and the cumulative P/L chart, for the year to date.")

The band at the top shows:

- **Total value** of all portfolios, with today's change.
- **P/L** for the period: realized and unrealized gains and losses plus income.
- **Income** for the period: dividends and interest received.

The **Cumulative P/L** chart shows how your P/L built up over the period: a white line for all portfolios together, and
a colored line for each portfolio. The area under the total is green while you're ahead and red while you're behind.

- The legend above the chart shows each line's P/L for the period. Click an entry to hide or show its line; Trailhead
  remembers your choice.
- Hover over the chart to read every line's value on that day.
- The heading shows the period's high and low for the total, with their dates.

![The bottom of the Dashboard: the Portfolios table with a row for each portfolio and a Total row, and under it the Today's biggest moves, Needs attention and Allocation panels](images/dashboard-bottom.png "The Portfolios table and the three panels under it. Needs attention lists every action due, across all portfolios.")

The **Portfolios** table has one row per portfolio, plus a total, with its value, share of the total, today's change,
P/L and income for the period, current unrealized P/L, open risk, and a trend line of P/L over the period.
Double-click a row to open the portfolio.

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
