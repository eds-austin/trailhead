# 8. Keeping your data safe

Everything you enter in Trailhead lives in one file on your computer. Nothing is stored online, which means nobody
else has your trading history, and also that nobody else can recover it for you. This chapter covers backups,
restoring, and moving data in and out of Trailhead.

## Where your data lives

Trailhead keeps all of your portfolios, trades, settings and downloaded prices in one database file. On Linux it's:

```text
~/.local/share/Trailhead/portfolio.db
```

You don't need to open it or know its format. Back it up, and you've backed up everything.

## Automatic backups

Trailhead backs up the database once a day while it's running, and again every time you close it. Backups go to
**Trailhead Backups** in your Documents folder, one dated file each, and Trailhead keeps the newest 30.

If the folder isn't available, for example because the NAS is offline, Trailhead skips the backup and tells you.

### Choose where backups go

A backup on the same disk as the database protects you from mistakes, not from a failed disk. Put backups somewhere
that survives your computer, such as a NAS share or a folder your cloud storage syncs.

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
> Restoring replaces all of your current data, not just one portfolio. Anything entered since the backup was made is
> gone from the app. Trailhead saves a safety copy of the current data first, in a **pre-restore** folder inside your
> backup folder, so you can go back if you restored the wrong file.

1. Choose **File ▸ Restore…**.
2. Choose the backup file. Trailhead checks that it's a valid Trailhead database and shows how many portfolios and
   trades it holds.
3. Click **Restore**.

A message confirms the restore and says where the safety copy is. A backup from an older version of Trailhead is
upgraded as it's restored.

## Move a portfolio with JSON

To move one portfolio between computers, or share it, export it as JSON on one and import it on the other.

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
