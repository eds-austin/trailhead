# Trailhead

A PySide6 desktop app that tracks stock trades in R multiples, long-term holdings and cash. Eric uses it daily on
his own portfolios, and develops it on Fedora KDE (Linux) and a Windows laptop. Shared vocabulary: `GLOSSARY.md`; specs:
`docs/PLAN.md`; why things are the way they are: `docs/DECISIONS.md`.

## Eric's real data

Eric's installed copy (a `uv tool install` on Linux) runs on his live database: `~/.local/share/Trailhead/` (on
Windows, `%LOCALAPPDATA%\Trailhead\`), with a profile per person. Work on a copy:

- Plain `uv run trailhead` opens the live database. Always run the dev app with `uv run trailhead --db <path>`, on a
  scratch copy or on demo data made with `uv run python tools/sample_data.py <path>`.
- A schema change ships with a migration in `src/trailhead/data/migrations/` that upgrades existing databases.
- Before the first run of a new version on the live data, back up every profile's database next to it with
  SQLite's backup API, named `<name>.before-<what>-<date>.db`, and check `PRAGMA integrity_check`.
- Updating Eric's installed copy: quit Trailhead, back up as above, then `uv tool install --python 3.13 --reinstall .`
  from `main`.

## How work goes

- One branch per piece of work, committed in slices as each one is checked, and one PR at the end. Eric decides when
  a PR merges.
- Record each design decision, with its reason, in `docs/DECISIONS.md` (under "Changes after release").
- Tests run offline and never touch real data. Run the affected test files while working. Before opening a PR
  that changes code, the full suite (`uv run pytest`, about 10 minutes, so run it in the background) and
  `uv run ruff check .` both pass.
- UI follows Eric's soft dark house style, described in `docs/DESIGN_SYSTEM.md`: every colour, size and spacing comes
  from the tokens in `src/trailhead/ui/theme/tokens.py`. Shortcut text comes from `trailhead.keys`, which shows ⌘
  on a Mac and Ctrl elsewhere. A UI change is done when you've taken a screenshot of every screen it affects, looked
  at each one, and it matches the design system.

## The manual

`docs/user/*.md`, built into one HTML page by `tools/build_manual.py` and published on ericstager.com/trailhead/guide/
(the website repo's `tools/install_guide.py` installs it). Before changing it, read Eric's manual guide,
`~/.claude/docs/USER_MANUAL_GUIDE.md`; if it's missing, match the existing chapters. Show Eric a draft before
committing manual text.

Screenshots come only from `tools/screenshots.py`, on the invented sample data pinned to 2026-12-01
(`trailhead.demo`). Retake them after UI changes and look at every changed image. The same script takes the store
screenshots in `packaging/screenshots/`.

## Releases

One `v*` tag publishes all three platforms through `.github/workflows/release.yml`: the Flatpak and the Windows
installer first, then the macOS disk image when its build finishes. Follow the release recipe in `README.md`. Release
notes are written once, in the metainfo's `<releases>`.

- App ID: `io.github.eds_austin.Trailhead`.
- PyInstaller builds only for the system it runs on: build and test the installer on native Windows (not WSL), and the
  disk image on a Mac. Eric tests Mac builds on his own Mac.
- The Windows installer is unsigned and the Mac app isn't notarized, both by choice; the reasons are in
  `docs/DECISIONS.md`.
- Flathub is deferred. It forbids AI-written manifests and submissions, so Eric writes those himself if he submits.

## Agent skills

- **Issue tracker:** GitHub Issues on `eds-austin/trailhead`, through the `gh` CLI. See `docs/agents/issue-tracker.md`.
- **Triage labels:** see `docs/agents/triage-labels.md`.
- **Domain docs:** single-context, with `GLOSSARY.md` and `docs/DECISIONS.md`. See `docs/agents/domain.md`.
