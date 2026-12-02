"""Console entry point: `trailhead` / `python -m trailhead`."""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="trailhead")
    parser.add_argument("--gallery", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--db", help="Path to the database file (default: user data dir)")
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
    from .data.db import default_db_path

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    db = Path(args.db) if args.db else default_db_path()
    return check_alerts(db, refresh=not args.no_refresh, market_hours=args.market_hours,
                        out=lambda line: print(line, flush=True))


if __name__ == "__main__":
    raise SystemExit(main())
