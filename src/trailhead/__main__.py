"""Console entry point: `trailhead` / `python -m trailhead`."""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="trailhead")
    parser.add_argument("--gallery", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--quit-after", type=float, help=argparse.SUPPRESS)  # seconds; packaging smoke test
    parser.add_argument("--db", help="Path to a database file to open instead of the profiles")
    parser.add_argument("--profile", help="Open this profile (name or id). With --check-alerts: only this profile")
    parser.add_argument("--check-alerts", action="store_true",
                        help="No window: refresh prices, log new alerts and post them to Discord, then exit")
    parser.add_argument("--no-refresh", action="store_true", help="With --check-alerts: use the stored prices")
    parser.add_argument("--market-hours", action="store_true",
                        help="With --check-alerts: do nothing outside weekdays 9:25 AM - 4:30 PM New York time")
    args, qt_args = parser.parse_known_args(argv if argv is not None else sys.argv[1:])
    if args.check_alerts:
        return _check_alerts(args)

    from .app import run

    return run(args, [sys.argv[0], *qt_args])


def _check_alerts(args: argparse.Namespace) -> int:
    import logging
    from pathlib import Path

    from .alerts.headless import check_alerts
    from .data.db import default_data_dir
    from .data.legacy import copy_legacy_flatpak_data
    from .data.profiles import ProfileError, ProfileStore

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

    def run(db: Path, out) -> int:
        return check_alerts(db, refresh=not args.no_refresh, market_hours=args.market_hours, out=out)

    if args.db:
        return run(Path(args.db), lambda line: print(line, flush=True))
    try:
        copy_legacy_flatpak_data()  # a scheduled check may run before the app is first opened
        store = ProfileStore(default_data_dir())
    except (ProfileError, OSError) as e:
        print(e, flush=True)
        return 1
    profiles = [p for p in store.list() if not p.demo]  # made-up prices: nothing to alert anyone about
    if args.profile:
        found = store.find(args.profile)
        if found is None:
            print(f"No profile called {args.profile!r} (profiles: {', '.join(p.name for p in profiles)})", flush=True)
            return 2
        profiles = [found]
    code = 0
    for p in profiles:
        db = store.db_path(p)
        prefix = f"[{p.name}] " if store.is_multi() else ""
        if not db.exists():  # added but never opened: nothing to check yet
            print(f"{prefix}No portfolios yet", flush=True)
            continue
        code = max(code, run(db, lambda line, pre=prefix: print(pre + line.replace("\n", "\n" + pre), flush=True)))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
