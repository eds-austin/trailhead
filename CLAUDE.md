# Trailhead

A PySide6 desktop app that tracks stock trades in R multiples, long-term holdings and cash. Eric uses it daily on
his own portfolios, and develops it on Fedora KDE (Linux) and a Windows laptop. Shared vocabulary: `GLOSSARY.md`; specs:
`docs/PLAN.md`; why things are the way they are: `docs/DECISIONS.md`.

## Eric's real data

Eric's installed copy (a `uv tool install` on Linux) runs on his live database: `~/.local/share/Trailhead/` (on
Windows, `%LOCALAPPDATA%\Trailhead\`), with a profile per person. Work on a copy:

- Run the dev app with `uv run trailhead --db <scratch copy>`, or on the demo data (`tools/sample_data.py <path>`).
- A schema change ships with a migration in `src/trailhead/data/migrations/` that upgrades existing databases.
- Before the first run of a new version on the live data, back up every profile's database next to it with
  SQLite's backup API, named `<name>.before-<what>-<date>.db`, and check `PRAGMA integrity_check`.
- Updating Eric's installed copy: quit Trailhead, back up as above, then `uv tool install --python 3.13 --reinstall .`
  from `main`.

## How work goes

- One branch per piece of work, committed in slices as each one is checked, and one PR at the end. Eric decides when
  a PR merges.
- Record each design decision, with its reason, in `docs/DECISIONS.md` (under "Changes after release").
- Tests run offline and never touch real data. The full suite takes about 10 minutes: run it in the background, and
  run the affected test files while working.
- UI follows Eric's soft dark house style, described in `docs/DESIGN_SYSTEM.md`: every colour, size and spacing comes
  from the tokens in `src/trailhead/ui/theme/tokens.py`. Check UI changes with screenshots.

## The manual

`docs/user/*.md`, built into one HTML page by `tools/build_manual.py` and published on ericstager.com/trailhead/guide/
(the website repo's `tools/install_guide.py` installs it). It follows Eric's manual guide
(`~/.claude/docs/USER_MANUAL_GUIDE.md` where present): task headings as verb phrases, numbered steps with exact
control names in bold, matter-of-fact voice. Show Eric a draft before committing manual text.

Screenshots come only from `tools/screenshots.py`, on the invented sample data pinned to 2026-12-01
(`trailhead.demo`). Retake them after UI changes and look at every changed image. The same script takes the store
screenshots in `packaging/screenshots/`.

## Releases

- App ID `io.github.eds_austin.Trailhead`.
- Linux: a Flatpak bundle on GitHub releases. The release recipe is in `README.md`; release notes are written once, in
  the metainfo's `<releases>`, and the workflow publishes them.
- Flathub is deferred. Its rules require the manifest and the submission to be written by a human with no AI help,
  so Eric writes those himself if he ever submits.

## Windows version (starting 2026-12-05)

Decided: an installer (Inno Setup over the PyInstaller one-folder build in `packaging/pyinstaller/`), unsigned for
now, so SmartScreen shows "Windows protected your PC" on first run; the website and release notes say how to get
past it (**More info** ▸ **Run anyway**). Build and test on native Windows, not WSL, since PyInstaller builds for the
system it runs on. Then add a Windows job to `.github/workflows/release.yml` so one tag publishes both, and turn the
website's "Planned" Windows card into a download.

## macOS version (starting 2026-12-07)

Decided: a disk image for Apple silicon (`scripts/build-macos.sh`, the same PyInstaller spec with a `BUNDLE`), macOS 14
or later, not notarized for now (ad-hoc signature; **System Settings** ▸ **Privacy & Security** ▸ **Open Anyway** on
first open). It builds only on a Mac; the `macos` job in `.github/workflows/release.yml` builds and smoke-tests it, and
Eric tests builds on his own Mac. On a Mac, shortcut text comes from `trailhead.keys` (⌘ rather than Ctrl).

## Agent skills

### Issue tracker

GitHub Issues on `eds-austin/trailhead`, through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` at the root, decisions in `docs/DECISIONS.md`. See `docs/agents/domain.md`.
