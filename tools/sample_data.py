"""Made-up sample data for screenshots: the app's demo data (trailhead.demo), pinned to 2026-12-01.

    uv run python tools/sample_data.py /tmp/sample.db
    uv run trailhead --db /tmp/sample.db

Dates are fixed around TODAY so screenshots come out the same each time. Prices are synthetic and deterministic
(seeded); don't refresh prices in the app, or Yahoo's real quotes will overwrite them.
"""

import sys
from pathlib import Path

from trailhead.demo import CASH, LONG_TERM, SAMPLE_TODAY, SWING, build_demo

TODAY = SAMPLE_TODAY
__all__ = ["CASH", "LONG_TERM", "SWING", "TODAY", "main"]


def main(out: Path) -> None:
    out = Path(out)
    for f in (out, Path(f"{out}-wal"), Path(f"{out}-shm")):
        f.unlink(missing_ok=True)
    build_demo(out, TODAY)
    print("wrote", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
