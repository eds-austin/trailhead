# 8. Keeping your data safe

Everything you enter in Trailhead lives in a file on your computer. Nothing is stored online, which means nobody
else has your trading history, and also that nobody else can recover it for you. This chapter covers backups,
restoring, keeping someone else's portfolios separate from yours, and moving data in and out of Trailhead.

## Where your data lives

Trailhead keeps all of your portfolios, trades, settings and downloaded prices in one database file, named
`portfolio.db`. Where it is depends on how you installed Trailhead:

| Installed with | Database |
|---|---|
| The Windows installer | `%LOCALAPPDATA%\Trailhead\portfolio.db` |
| The Mac disk image | `~/Library/Application Support/Trailhead/portfolio.db` |
| The Linux Flatpak | `~/.var/app/io.github.eds_austin.Trailhead/data/Trailhead/portfolio.db` |
| Linux, from the source code | `~/.local/share/Trailhead/portfolio.db` |

On Windows, paste `%LOCALAPPDATA%\Trailhead` into File Explorer's address bar to open the folder. On a Mac, choose
**Go ▸ Go to Folder…** in Finder (⇧⌘G) and paste `~/Library/Application Support/Trailhead`.

You don't need to open it or know its format. Back it up, and you've backed up everything.

Each profile you add (see "Keep someone else's portfolios separate", below) has a database of its own, in a
`profiles` folder next to this one.

## Automatic backups

Trailhead backs up the database once a day while it's running, and again every time you close it. Backups go to
**Trailhead Backups** in your Documents folder, one dated file each, and Trailhead keeps the newest 30.

If the folder isn't available, for example because the NAS is offline, Trailhead skips the backup and tells you.

Each profile backs up to its own folder: your first profile to **Trailhead Backups**, and each profile you add to a
folder named after it inside that one, such as **Trailhead Backups ▸ Mom**. The folder is a setting of the profile, so
it stays put if you rename the profile.

### Choose where backups go

A backup on the same disk as the database protects you from mistakes, not from a failed disk. Put backups somewhere
that survives your computer, such as a NAS share (`\\nas\backups` on Windows, `/mnt/nas/backups` on Linux) or a
folder your cloud storage syncs.

![The Settings dialog: Backups with the folder /mnt/nas/Trailhead Backups and Keep newest 30, then Market data, Alerts, Discord and Display](images/settings-dialog.png "Settings, with backups going to a NAS share. Chapters 2 and 3 use the Market data, Alerts and Discord sections.")

1. Open **Settings** (Ctrl+,).
2. Under **Backups**, click **Browse…** next to **Folder** and choose the folder.
3. In **Keep newest**, enter how many backups to keep before the oldest are deleted.
4. Click **Save**.

### Back up now

Before a big edit or an import, choose **File ▸ Backup now** (Ctrl+B). To save a copy anywhere you choose, outside the
rotation, choose **File ▸ Backup as…**.

## Restore a backup

Restoring replaces everything in Trailhead with a backup.

> [!WARNING]
> Restoring replaces all of the open profile's data, not just one portfolio. Anything entered since the backup was made is
> gone from the app. Trailhead saves a safety copy of the current data first, in a **pre-restore** folder inside your
> backup folder, so you can go back if you restored the wrong file.

1. Choose **File ▸ Restore…**.
2. Choose the backup file. Trailhead checks that it's a valid Trailhead database and shows how many portfolios and
   trades it holds.
3. Click **Restore**.

A message confirms the restore and says where the safety copy is. A backup from an older version of Trailhead is
upgraded as it's restored.

## Keep someone else's portfolios separate

If you also track someone else's investments, such as a parent's, give them a profile of their own. A profile is a
separate set of portfolios with its own database, settings, alerts, Discord webhook and backups. Nothing is shared
between profiles: their trades never appear on your Dashboard, in your open risk or in your alerts, and yours never
appear in theirs.

The window shows one profile at a time. Your name at the top right of the header, next to the bell, says which one
is open and opens the profile menu.

![The right end of the header with the profile menu open under the name Alex: the profiles Alex (ticked) and Mom, then Try the demo, Add profile…, Rename profile… and Remove a profile…](images/profile-menu.png "The profile menu. The tick marks the open profile; choose another name to switch.")

### Add a profile

1. Click the profile name at the top right of the header. Until you name it, your own profile is called **Me**.
2. Choose **Add profile…**.
3. In **Name**, enter the person's name.
4. The first time you add a profile, **Your profile** asks what to call yours. Enter your name, or leave it as Me.
5. Click **Add profile**.

Trailhead switches to the new profile, which has no portfolios yet. The window title now shows whose portfolios are
open, for example "Trailhead — Mom". Set the profile up as in Chapter 2.

> [!NOTE]
> A new profile starts with Trailhead's default settings. Your Discord webhook isn't copied, so the new profile's
> alerts only reach Discord after you enter a webhook in its **Settings** (Ctrl+,). Enter yours to get both
> profiles' alerts in the same channel.

### Switch between profiles

Click the profile name at the top right and choose the profile. Trailhead saves the profile you're leaving and backs it
up, then opens the other in the same window position. The next time you start Trailhead, it opens the
profile you used last.

### Rename or remove a profile

- To rename the open profile, choose **Rename profile…** from the profile menu.
- To remove a profile, choose **Remove a profile…**, pick it in **Profile**, click **Remove profile**, and confirm.
  The open profile can't be removed: switch to another one first.

> [!WARNING]
> Removing a profile deletes its portfolios, settings and alerts from Trailhead. A final backup is saved first, in a
> **removed** folder inside that profile's backup folder. To get the profile back, add a new profile and restore that
> backup into it. The demo (Chapter 2) is the exception: it's removed without a backup, because **Try the demo**
> builds it again.

## Move a portfolio with JSON

To move one portfolio between computers or profiles, or share it, export it as JSON from one and import it into the
other.

### Export a portfolio

1. Open the portfolio.
2. Choose **File ▸ Export portfolio JSON…**, or **Export JSON…** from the portfolio's right-click menu in the sidebar.
3. Choose where to save the file.

The file holds the portfolio with its trades, stop changes, dividends, splits, spin-offs and, for a Cash portfolio,
its accounts and ledger. Links between a trading portfolio and a cash account aren't exported.

### Import a portfolio

1. Choose **File ▸ Import portfolio JSON…**.
2. Choose the file.

Trailhead adds it as a new portfolio. Nothing already in Trailhead is changed; if the name is taken, the import gets a
new one. Link it to its cash account again if it had one (Chapter 6).

## Export a table

1. Open the table you want: a Stock Trading portfolio's positions or Performance view, a Long-term portfolio's
   holdings, or a Cash portfolio's accounts.
2. Choose **File ▸ Export table CSV…**.
3. Choose a CSV or Excel (.xlsx) file and where to save it.

The file holds the table as shown.

## Import from a spreadsheet

If you've been tracking trades in a spreadsheet, Trailhead can bring them into a Stock Trading portfolio. It reads one
trade per row: the date, symbol, shares, price and stop of the buy, and, if the trade is closed, the sell date and
exit price. The appendix lists the columns it expects.

> [!NOTE]
> Back up before importing. An import adds trades rather than replacing anything, so if it goes wrong, restoring the
> backup is the quickest way back.

1. Save the spreadsheet as CSV.
2. Open the Stock Trading portfolio the trades belong in.
3. Choose **File ▸ Import legacy spreadsheet CSV…** and choose the file.

Rows it can't read, such as headings, blank rows and spreadsheet errors like `#DIV/0!`, are skipped, and Trailhead
lists them when it's done.

The appendix lists every shortcut, setting, column and command in one place.
