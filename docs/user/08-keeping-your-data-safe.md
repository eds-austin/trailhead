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

In **Settings ▸ Backups** you can change both:

- **Folder**: put backups somewhere that survives your computer, such as a NAS share or a folder your cloud storage
  syncs. A backup on the same disk as the database protects you from mistakes, not from a failed disk.
- **Keep newest**: how many backups to keep before the oldest are deleted.

If the folder isn't available, for example because the NAS is offline, Trailhead skips the backup and tells you.

To back up right now, before a big edit or an import, choose **File ▸ Backup now** (Ctrl+B). **File ▸ Backup as…**
saves a copy anywhere you choose, outside the rotation.

## Restoring

**File ▸ Restore…** replaces everything in Trailhead with a backup. Choose the backup file; Trailhead checks that it's
a valid Trailhead database and shows how many portfolios and trades it holds before you confirm.

> [!WARNING]
> Restoring replaces all of your current data, not just one portfolio. Anything entered since the backup was made is
> gone from the app. Trailhead saves a safety copy of the current data first, in a **pre-restore** folder inside your
> backup folder, so you can go back if you restored the wrong file.

A backup from an older version of Trailhead is upgraded as it's restored.

## Exporting and importing a portfolio

To move one portfolio between computers, or share it, use JSON:

- **File ▸ Export portfolio JSON…** (or **Export JSON…** from the portfolio's right-click menu in the sidebar) saves
  the open portfolio with its trades, stop changes, dividends, splits, spin-offs and, for a Cash portfolio, its
  accounts and ledger.
- **File ▸ Import portfolio JSON…** adds it as a new portfolio. Nothing already in Trailhead is changed; if the name
  is taken, the import gets a new one.

Links between a trading portfolio and a cash account aren't exported. Link them again after importing.

## Exporting a table

**File ▸ Export table CSV…** saves the table you're looking at, as shown, as a CSV or Excel (.xlsx) file: a Stock
Trading portfolio's positions or Performance view, a Long-term portfolio's holdings, or a Cash portfolio's accounts.

## Importing from a spreadsheet

If you've been tracking trades in a spreadsheet, **File ▸ Import legacy spreadsheet CSV…** can bring them into the
open Stock Trading portfolio. It reads one trade per row: the date, symbol, shares, price and stop of the buy, and, if
the trade is closed, the sell date and exit price. The appendix lists the columns it expects.

Rows it can't read, such as headings, blank rows and spreadsheet errors like `#DIV/0!`, are skipped, and Trailhead
lists them when it's done.

> [!NOTE]
> Back up before importing. An import adds trades rather than replacing anything, so if it goes wrong, restoring the
> backup is the quickest way back.

The appendix lists every shortcut, setting, column and command in one place.
