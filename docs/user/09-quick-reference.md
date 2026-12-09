# Appendix: Quick reference

Everything in one place, for looking up rather than reading.

## Keyboard shortcuts

| Windows and Linux | Mac | Action |
|---|---|---|
| Ctrl+N | ⌘N | New trade (New Account in a Cash portfolio) |
| Ctrl+D | ⌘D | Move Money (Cash portfolio) |
| Ctrl+E | ⌘E | Edit the selected trade |
| Del | ⌘⌫ or Del | Delete the selected trade |
| F5 | ⌘R or F5 | Refresh prices |
| Ctrl+F | ⌘F | Search for a symbol |
| Enter or Space | Return or Space | Unfold or fold the selected position |
| Ctrl+J | ⌘J | Open or close the detail pane |
| Ctrl+0 | ⌘0 | Dashboard |
| Ctrl+1 … Ctrl+9 | ⌘1 … ⌘9 | Portfolios, in sidebar order |
| Ctrl+\\ | ⌘\\ | Collapse or expand the sidebar |
| Ctrl+B | ⌘B | Back up now |
| Ctrl+, | ⌘, | Settings |
| Ctrl+Q | ⌘Q | Quit (backs up first) |
| B / S / H / C | B / S / H / C | In the trade dialog: switch to BUY, SELL, SHORT or COVER |

**Help ▸ Keyboard shortcuts** shows the list in the app.

## Menus

**File:** New portfolio… · Backup now · Backup as… · Restore… · Export portfolio JSON… · Import portfolio JSON… ·
Export table CSV… · Import legacy spreadsheet CSV… · Quit

**Edit:** New trade… · Cash… · Edit trade… · Delete trade · Settings…

**View:** Density (Compact or Comfortable rows) · Columns… · Show closed · Show stop changes · Search symbol · Collapse
sidebar · Toggle detail pane · Alerts… · Dashboard

**Data:** Refresh prices · Pending dividends… · Stock splits… · Manual price… · Manual dividend…

**Help:** Keyboard shortcuts · Report a bug… · About Trailhead

On a Mac, **About Trailhead**, **Settings…** and **Quit Trailhead** are in the **Trailhead** menu instead.

**Profile** (the name at the top right of the header): each profile · Try the demo (until you have a demo) · Reset
demo… (while the demo is open) · Add profile… · Rename profile… · Remove a profile…

### Right-click menus

| Where | Items |
|---|---|
| Portfolio in the sidebar | Open · Rename / edit settings… · Export JSON… · Archive |
| Stock Trading position | Record sell… (Record cover… on a short) · Set stop… · Add-on buy… (Add to short…) · Rebuild stop history from ladder… · Stock splits… · Record spin-off… · Change symbol… · Override price… · Edit sector… · Copy symbol |
| Stock Trading trade or stop row | Edit trade… · Delete trade · Undo stop change |
| Long-term holding | Buy more… · Sell… · Set stop & target… · Record spin-off… · Confirm dividend… · Record dividend… · Stock splits… · Change symbol… · Override price… · Edit sector… · Copy symbol |
| Cash account | Move money… · Confirm interest… · True up… · Change rate… · Link portfolio… · Edit account… · Delete account… |

Some items only appear when they apply, for example Undo spin-off after a spin-off is recorded.

## Settings

**Portfolio settings** (File ▸ New portfolio, or right-click ▸ Rename / edit settings):

| Setting | Meaning |
|---|---|
| Name | Shown in the sidebar and on the Dashboard |
| Type | Stock Trading, Long-term Holdings or Cash; fixed once created |
| Max amount | Stock Trading: the most you plan to have invested at once |
| Risk per trade % | Stock Trading: share of the max amount risked per trade |
| Settles in / From | The cash account this portfolio's trades and dividends move money in, from a date |

**Settings** (Ctrl+,):

| Section | Setting | Default | Meaning |
|---|---|---|---|
| Backups | Folder | Documents/Trailhead Backups | Where automatic backups go |
| | Keep newest | 30 | Backups kept before the oldest are deleted |
| Market data | Provider | Yahoo Finance | Or Manual prices only (offline) |
| | Refresh prices on startup | On | Fetch prices when Trailhead opens |
| | Auto refresh | Off | Every 5, 15 or 30 minutes, or every hour, weekdays 9:30–16:00 New York time |
| Alerts | Near stop % | 2 | How close to the stop counts as near |
| | Earnings within days | 7 | How early to warn about earnings |
| | Open risk warn % | 6 | Open risk above this share of value is flagged |
| | Desktop notifications | On | Show new alerts outside the app |
| Discord | Webhook URL | — | The Discord channel webhook to post alerts to |
| | Send | Stop hit, Target: sale suggested | Which alert types go to Discord |
| Display | Table density | Compact | 30 px or 36 px rows |

## Exit plans

R = entry − initial stop. Level *k*R = entry + *k* × R. A milestone is reached when a daily close is at or above its
level. The four tranches are ¼ of the original shares each; the last (the runner) takes any remainder.

For a short, everything is mirrored: R = initial stop − entry, level *k*R = entry − *k* × R, a milestone is reached
when a daily close is at or below its level, and each ladder stop is below the one before. In the tables below, read
"below" for "above".

**1-3-6**

| Milestone | Reached at | Sell | Ladder stop |
|---|---|---|---|
| M0 (entry) | — | — | entry − 1R (the initial stop) |
| M1 | 1R | tranche 1 | entry − 0.5R |
| M2 | 2R | — | entry |
| M3 | 3R | tranche 2 | entry |
| M4 | 6R | tranche 3 | 3R |
| T9, T12, T15 … | 9R, 12R, 15R … | — | 3R below the level |

**1-2-3**

| Milestone | Reached at | Sell | Ladder stop |
|---|---|---|---|
| M0 (entry) | — | — | entry − 1R |
| M1 | 1R | tranche 1 | entry |
| M2 | 2R | tranche 2 | 1R |
| M3 | 3R | tranche 3 | 2R |
| T4, T5, T6 … | 4R, 5R, 6R … | — | 1R below the level |

The **next target** shown in the table is always the next whole R beyond the best close (the highest for a long, the
lowest for a short), whether or not that level calls for an action.

## Alerts

| Alert | Raised when | Urgency | Discord category |
|---|---|---|---|
| Stop hit | The live price is at or below the current stop (at or above for a short) | Urgent | Stop hit |
| Near stop | The price is within Near stop % of the stop, not yet through it | Watch | Near stop |
| Target reached | A milestone is reached with a sale due | Due | Target: sale suggested |
| Target reached | A milestone is reached with only a stop move due | Due | Target: move stop only |
| Earnings soon | Earnings are within the set number of days | Watch | Earnings soon |

Alerts use the same words as the table's Action column. Dividends, interest and split reviews appear in the tables
and on the Dashboard but don't alert.

## Summary cards

**Stock Trading:** Portfolio value · Dividends · Unrealized P/L · Realized P/L · Open risk · Deployed / Max · Win % ·
Profit factor · Expectancy · R / StDev

**Long-term Holdings:** Portfolio value · Total return · Unrealized P/L · Realized P/L · Est. annual income · Yield on
cost · Dividends received · Next dividend

**Cash:** Total cash · Weighted APY · Interest earned · Yield earned · Net flows · Interest to confirm

## Columns

Columns marked * are hidden by default; turn them on under **Columns**.

**Stock Trading positions**

| Column | Shows |
|---|---|
| Symbol | Ticker, with a SHORT badge for a short position; hover for the price peek |
| Sector | From Yahoo, or as you set it; on trade rows, the trade type (▲ BUY, ▼ SELL, ▼ SHORT, ▲ COVER, and ▲ STOP or ▼ STOP for a stop moved up or down) |
| Status | OPEN or CLOSED; on trade rows, the lot number or Stop-out |
| Strategy / TF | Strategy · time frame · exit plan |
| Shares | Open / original shares |
| Avg entry | Average entry of the open lots |
| Last | Last price; M = manual |
| Day % | Today's change in the price |
| Mkt value | Open shares × last; negative for a short |
| % port. | Share of the portfolio's gross value (a short counts at its full size) |
| Stop | Current stop (the nearest exit among open lots) and distance from last |
| Next target | Next whole R beyond the best close (the nearest among open lots) and distance |
| R now | Unrealized R of the open lots |
| Unreal. P/L | Unrealized gain or loss |
| Real. P/L | Realized gain or loss from sales |
| Total P/L | Unrealized + realized + dividends |
| Open risk | Open shares × the distance from last to the current stop |
| Earnings | Next earnings date |
| Div yield * | Annual dividend ÷ last price |
| Days | Days held |
| Action | What to do next, with buttons on hover |

**Performance view:** Group · Closed · Open · Win % · Avg win · Avg loss · Profit factor · Expectancy · R range · StDev ·
SQN · P/L · Avg days (Chapter 4 describes each).

**Long-term Holdings**

| Column | Shows |
|---|---|
| Symbol | Ticker or metal |
| Type | Investment type |
| Sector * | From Yahoo, or as you set it |
| Status | OPEN, STOP HIT, TARGET HIT or CLOSED |
| Shares | Shares held (ounces for bullion) |
| Avg cost | Average cost per share of the shares held |
| Last, Day %, Mkt value, % port. | As for Stock Trading |
| Cost basis * | Cost of the shares held |
| Unreal. P/L | Market value − cost basis |
| Real. P/L * | Realized gain or loss from sales |
| Dividends | Received while held |
| Total return | Unrealized + realized + dividends |
| Return % | Total return ÷ money put in |
| Yield | Annual dividend ÷ last price |
| YoC | Yield on cost: annual income ÷ cost basis |
| Income / yr | Shares × annual dividend per share |
| Next div | Next ex-date, or the pay date once the ex-date has passed; ~ = estimated |
| Stop, Target | Optional levels and distance from last |
| Days * | Days held |
| Action | Record sell, Confirm div, Find symbol, Review split, Record spin-off |

**Cash accounts**

| Column | Shows |
|---|---|
| Account | Name |
| Type | Savings or Money market |
| Institution | Bank or broker, and the fund's symbol |
| Linked to | Portfolios that settle in the account |
| APY | Current APY or the fund's yield |
| Change | Change in balance over the period |
| Balance | Balance today; on a ledger line, the balance after it |
| Est. / month * | Balance × APY ÷ 12 |
| Interest | Interest received in the period |
| Yield earned | Interest ÷ average daily balance, annualized |
| Net flows * | Money in minus money out over the period |
| Pays * | Day of the month interest is paid |
| Last true-up | When the balance was last checked against the bank |
| Action | Confirm interest, True up |

## Command line

How you run Trailhead from a command line depends on how you installed it:

| Installed with | Command |
|---|---|
| The Windows installer | `"%LOCALAPPDATA%\Programs\Trailhead\Trailhead.exe"` (in Command Prompt) |
| The Mac disk image | `/Applications/Trailhead.app/Contents/MacOS/Trailhead` (in Terminal) |
| The Linux Flatpak | `flatpak run io.github.eds_austin.Trailhead` |
| Linux, from the source code | `trailhead` |

The table below writes it as `trailhead`; use the command for your system in its place.

| Command | What it does |
|---|---|
| `trailhead` | Starts Trailhead with the profile used last |
| `trailhead --profile NAME` | Starts Trailhead with that profile |
| `trailhead --db FILE` | Opens one database file directly, without profiles, for example to try something on a copy |
| `trailhead --check-alerts` | No window: refreshes prices, records new alerts, posts them to Discord, exits; does this for every profile except the demo, each to its own webhook |
| `trailhead --check-alerts --profile NAME` | The same, for that profile only |
| `trailhead --check-alerts --market-hours` | The same, but does nothing outside weekdays 9:25 AM – 4:30 PM New York time |
| `trailhead --check-alerts --no-refresh` | Checks alerts against the prices already stored |

`--check-alerts` exits with code 1 if prices couldn't be fetched or Discord couldn't be reached, so a scheduler's log
shows the failure.

> [!NOTE]
> On Windows, `Trailhead.exe` has no console window, so `--check-alerts` prints nothing and Command Prompt doesn't wait
> for it to finish. Run it from Task Scheduler instead (below), which records whether it succeeded.

### Check alerts on a schedule (Windows)

This creates a task that runs the check every 15 minutes while you're signed in. With `--market-hours` it does
nothing outside market hours, whatever your time zone.

1. Open Command Prompt.
2. Paste this and press Enter:

   ```bat
   schtasks /Create /TN "Trailhead alerts" /SC MINUTE /MO 15 /TR "\"%LOCALAPPDATA%\Programs\Trailhead\Trailhead.exe\" --check-alerts --market-hours"
   ```

Windows answers **SUCCESS: The scheduled task "Trailhead alerts" has successfully been created.** The task also
appears in Task Scheduler, where **Last Run Result** shows `(0x0)` after a check that worked and `(0x1)` after one
that failed.

To see when it last ran and how it went:

```bat
schtasks /Query /TN "Trailhead alerts" /V /FO LIST
```

To stop it:

```bat
schtasks /Delete /TN "Trailhead alerts" /F
```

### Check alerts on a schedule (Mac)

This sets up a launchd job that runs the check every 15 minutes while you're logged in. With `--market-hours` it does
nothing outside market hours, whatever your time zone.

1. Open Terminal.
2. Paste this and press Return:

   ```bash
   mkdir -p ~/Library/LaunchAgents
   cat > ~/Library/LaunchAgents/io.github.eds_austin.Trailhead.alerts.plist <<EOF
   <?xml version="1.0" encoding="UTF-8"?>
   <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
   <plist version="1.0">
   <dict>
     <key>Label</key><string>io.github.eds_austin.Trailhead.alerts</string>
     <key>ProgramArguments</key>
     <array>
       <string>/Applications/Trailhead.app/Contents/MacOS/Trailhead</string>
       <string>--check-alerts</string>
       <string>--market-hours</string>
     </array>
     <key>StartInterval</key><integer>900</integer>
     <key>StandardOutPath</key><string>$HOME/Library/Logs/Trailhead alerts.log</string>
     <key>StandardErrorPath</key><string>$HOME/Library/Logs/Trailhead alerts.log</string>
   </dict>
   </plist>
   EOF
   launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/io.github.eds_austin.Trailhead.alerts.plist
   ```

It runs once straight away, then every 15 minutes, and starts again by itself when you next log in. While the Mac is
asleep it doesn't run; it catches up once when the Mac wakes.

To see what it's been doing, open **Trailhead alerts.log** in the Console app (under **Log Reports**), or:

```bash
tail ~/Library/Logs/"Trailhead alerts.log"
```

To stop it:

```bash
launchctl bootout gui/$(id -u)/io.github.eds_austin.Trailhead.alerts
rm ~/Library/LaunchAgents/io.github.eds_austin.Trailhead.alerts.plist
```

### Check alerts on a schedule (Linux)

This sets up a systemd timer that runs the check every 15 minutes on weekdays.

1. Create the service. For the Flatpak, paste this into a terminal (from source, replace the `ExecStart` line with
   `ExecStart=%h/.local/bin/trailhead --check-alerts --market-hours`):

   ```bash
   mkdir -p ~/.config/systemd/user
   cat > ~/.config/systemd/user/trailhead-alerts.service <<'EOF'
   [Unit]
   Description=Trailhead: check alerts and post them to Discord
   After=network-online.target

   [Service]
   Type=oneshot
   ExecStart=/usr/bin/flatpak run io.github.eds_austin.Trailhead --check-alerts --market-hours
   TimeoutStartSec=5min
   EOF
   ```

2. Create the timer:

   ```bash
   cat > ~/.config/systemd/user/trailhead-alerts.timer <<'EOF'
   [Unit]
   Description=Trailhead: check alerts every 15 minutes on weekdays

   [Timer]
   OnCalendar=Mon..Fri *:00/15
   RandomizedDelaySec=60

   [Install]
   WantedBy=timers.target
   EOF
   ```

3. Start it:

   ```bash
   systemctl --user daemon-reload
   systemctl --user enable --now trailhead-alerts.timer
   ```

To see what it's been doing:

```bash
journalctl --user -u trailhead-alerts
```

To stop it:

```bash
systemctl --user disable --now trailhead-alerts.timer
```

## Files and folders

Trailhead keeps its files in a data folder, which depends on how you installed it:

| Installed with | Data folder | Program |
|---|---|---|
| The Windows installer | `%LOCALAPPDATA%\Trailhead\` | `%LOCALAPPDATA%\Programs\Trailhead\` |
| The Mac disk image | `~/Library/Application Support/Trailhead/` | `/Applications/Trailhead.app` |
| The Linux Flatpak | `~/.var/app/io.github.eds_austin.Trailhead/data/Trailhead/` | Managed by Flatpak |
| Linux, from the source code | `~/.local/share/Trailhead/` | Wherever you installed it |

Automatic backups go to **Trailhead Backups** in your Documents folder on every system.

| What | Where |
|---|---|
| Database (your first profile) | `portfolio.db` in the data folder |
| Databases of profiles you add | `profiles` in the data folder |
| List of profiles | `profiles.json` in the data folder |
| The demo's database | `profiles/demo.db` in the data folder (no backups) |
| Automatic backups | `Trailhead Backups` in Documents, and a folder per added profile inside it (or the folder in that profile's Settings) |
| Safety copies made before a restore | `pre-restore` inside the profile's backup folder |
| Final backup of a removed profile | `removed` inside that profile's backup folder (none for the demo) |

## Spreadsheet import columns

**File ▸ Import legacy spreadsheet CSV…** reads one trade per row, by column position:

| Column | Contents |
|---|---|
| B | Buy date |
| C | Symbol |
| E | Shares |
| F | Buy price |
| I | Initial stop |
| K | Sell date (blank while open) |
| L | Exit price (blank while open) |

Dates can be written as 2026-03-15, 03/15/2026, 03/15/26, 15.03.2026, 2026/03/15, 15-Mar-2026 or 15-Mar-26. A row
with a sell date and exit price becomes a buy and a sale of all its shares.

## Glossary

| Term | Meaning |
|---|---|
| R | The risk on a trade at entry: entry − initial stop (initial stop − entry for a short), per share or times the shares |
| R multiple | A result expressed in R: +2R made twice the risk |
| Lot | One buy, with its own entry, stop, R and ladder |
| Position | All the lots of one symbol from the first buy until every share is sold |
| Short | A position opened by selling borrowed shares; it gains when the price falls |
| Cover | Buying back shares you've sold short, closing part or all of a short lot |
| Milestone | A level in R where the exit plan says to act |
| Tranche | One quarter of a lot's original shares, sold at a milestone |
| Runner | The last tranche, which rides a trailing stop |
| Ladder stop | Where the exit plan puts the stop at the highest milestone reached |
| Expectancy | The average R of closed trades |
| SQN | System Quality Number: √(trades, up to 100) × expectancy ÷ standard deviation |
| Open risk | What you'd lose if every open position moved to its current stop |
| Deployed | The cost of open lots in a Stock Trading portfolio; a short at the value it was sold for |
| Yield on cost | Annual income ÷ what you paid |
| True-up | Checking a cash account's balance against the bank's and recording the difference |
| Profile | One person's separate set of portfolios, with its own database, settings, alerts and backups |
| Demo | A profile of made-up portfolios to try Trailhead with; its prices never refresh and it's never backed up |
