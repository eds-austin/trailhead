# Trailhead

*Trade the plan.* (Formerly Portfolio Tracker.)

A desktop app for tracking portfolios (PySide6 / Qt Widgets). Fedora KDE first, also on Windows and macOS.
Two portfolio types: **Stock Trading** (R multiples) and **Long-term Holdings** (buy-and-hold stocks, ETFs,
income investments and precious metals).

- Spreadsheet-style positions table: one row per position, expandable to its trades and stop changes
- KPI strip: value, cash, P/L, open risk, deployed vs max, win %, profit factor, expectancy, R / StDev
- Per-lot R ladder (25 % tranches at 1R / 3R / 6R, trailing stop every 3R) with suggested actions you confirm
- Prices, sectors, earnings dates and dividends from Yahoo Finance (`yfinance`), manual overrides, offline mode
- Candle chart with entry / stop / target / R-ladder lines, equity curve, R histogram, allocation charts
- Alerts (stop hit, near stop, target reached, earnings soon) in-app and as desktop notifications
- Long-term Holdings: investment type per buy, total return, dividends, yield on cost, estimated income,
  next dividend date, optional stop / target, dividends confirmed with an optional reinvestment (DRIP)
- Automatic SQLite backups (e.g. to a NAS folder), restore, JSON export/import, legacy spreadsheet CSV import

## Install (Linux)

Download `trailhead-<version>.flatpak` from the [latest release](https://github.com/eds-austin/trailhead/releases/latest)
and open it in KDE Discover or GNOME Software, or:

```bash
flatpak install --user trailhead-<version>.flatpak
flatpak run com.ericstager.Trailhead
```

The Flatpak needs Flathub for the KDE runtime, which most distributions set up already. Its data lives in
`~/.var/app/com.ericstager.Trailhead/data/Trailhead/`; backups go to `~/Documents/Trailhead Backups`. The
user guide is at <https://ericstager.com/trailhead/guide/>.

Specs: [docs/PLAN.md](docs/PLAN.md) · design system: [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md) ·
implementation notes: [docs/DECISIONS.md](docs/DECISIONS.md).

## Run (development)

```bash
uv sync                      # Python 3.13 is managed by uv (.python-version)
uv run trailhead             # data: ~/.local/share/Trailhead/portfolio.db (first profile)
uv run trailhead --profile Mom       # open a profile by name
uv run trailhead --db /tmp/test.db   # use another database (no profiles)
uv run trailhead --gallery           # component gallery (debug)
```

Profiles keep different people's portfolios apart: each has its own database
(`~/.local/share/Trailhead/profiles/<id>.db`; the first profile stays on `portfolio.db`), listed in
`profiles.json`, with its own settings, alerts, Discord webhook and backup folder. Switch, add, rename or remove
them from the name in the header. `--check-alerts` checks every profile (or the one given with `--profile`).

The app was renamed from Portfolio Tracker. On first start it moves `~/.local/share/PortfolioTracker`,
the theme cache and `~/Documents/PortfolioTracker Backups` to their Trailhead names (only when the new
folder doesn't exist yet). JSON exports made under the old name still import.

First steps: **＋ New portfolio** → **Cash** (deposit) → **＋ New Trade**. Press **F5** to refresh prices.

## Test & lint

```bash
uv run pytest
uv run ruff check .
```

Tests run offline (fake / manual market provider) and never touch your real data or backup folder.

## Package

**Flatpak (Fedora / any Linux)**

```bash
scripts/build-flatpak.sh             # → dist/flatpak/trailhead-<version>.flatpak
scripts/build-flatpak.sh --install   # and install it for your user
```

The first run installs the KDE 6.11 runtime, the PySide base and the builder from Flathub. After changing
dependencies, regenerate the pinned wheel list: `uv run python packaging/flatpak/gen_python_deps.py`.

**Windows installer** — on Windows, with [uv](https://docs.astral.sh/uv/) and Inno Setup 6
(`winget install JRSoftware.InnoSetup`):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build-windows.ps1   # → dist\trailhead-<version>-setup.exe
```

It runs PyInstaller (`packaging/pyinstaller/trailhead.spec`, one folder in `dist\Trailhead\`) and wraps that in a
per-user installer (`packaging/windows/trailhead.iss`): `%LOCALAPPDATA%\Programs\Trailhead`, a Start menu entry, an
uninstaller, no administrator prompt. It isn't signed, so SmartScreen warns on first run.

Then test it:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\test-windows.ps1
```

That installs Trailhead, starts it on demo data and uninstalls it. If you already have Trailhead installed, it stops;
add `-Upgrade` to install the new version over yours and keep it. It never opens your portfolios or backups.

**macOS disk image** — on a Mac with Apple silicon, with [uv](https://docs.astral.sh/uv/) and the Xcode command line
tools (`xcode-select --install`):

```bash
scripts/build-macos.sh   # → dist/Trailhead.app and dist/trailhead-<version>-macos-arm64.dmg
```

It renders the icon (`render_icons.py --iconset`, then `iconutil`), runs the same PyInstaller spec, which adds an app
bundle on macOS, signs it ad hoc and packs it into a disk image with an Applications link. It isn't notarized, so
Gatekeeper blocks the first open until it's allowed in System Settings ▸ Privacy & Security.

**Linux release without GitHub:** `scripts/build-release.sh`, or `scripts/build-release.sh v0.1.0` for a tag, builds the
Flatpak from committed code, starts it once on demo data, and puts it in `dist/release-<version>/` with the release
notes and SHA-256 checksums. The Windows installer and the disk image still come from their own scripts above.

**Release:** bump the version in `pyproject.toml` and `src/trailhead/__init__.py`, add a `<release>` with notes to
`packaging/linux/com.ericstager.Trailhead.metainfo.xml`, merge, then push a tag such as `v0.1.0`. The
Packages workflow (`.github/workflows/release.yml`) builds the Flatpak, the Windows installer and the macOS disk
image, smoke-tests the installer and the disk image on Windows and macOS runners, and publishes the release with
those notes. It doesn't wait for the Mac: the Flatpak and the installer go out first, and the disk image is added when
its build finishes. GitHub's Mac runners are often busy; if the `macos` job is cancelled after waiting, re-run it
(**Re-run failed jobs**) and the disk image is added then.

## Keyboard

Ctrl+N new trade · Ctrl+D cash · F5 refresh · Ctrl+F search · Enter/Space expand row · Ctrl+E edit ·
Del delete · Ctrl+B backup now · Ctrl+J detail pane · Ctrl+1…9 switch portfolio · Ctrl+0 dashboard · Ctrl+\\ collapse sidebar ·
B / S switch BUY / SELL in the trade dialog. On a Mac, Ctrl is ⌘ Command, refresh is also ⌘R and delete is also ⌘⌫.

## Licenses

Fonts: Inter and JetBrains Mono (SIL OFL 1.1). Icons: Lucide (ISC). Market data via the unofficial `yfinance`
package; Yahoo Finance data is for personal use.

## License

Trailhead is free software: you can redistribute it and/or modify it under the terms of the
GNU General Public License, version 3 or (at your option) any later version. See [LICENSE](LICENSE).
The bundled Inter and JetBrains Mono fonts are under the SIL Open Font License 1.1, and the bundled
Lucide icons under the ISC license.
