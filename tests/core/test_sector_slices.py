from decimal import Decimal as D

from trailhead.portfolio_types.stock_trading.kpis import NO_SECTOR, OTHER, SectorSlice, sector_slices


def test_groups_by_sector_largest_first():
    out = sector_slices([("CVX", "Energy", D(5000)), ("KMI", "Energy", D(2000)), ("EXEL", "Health Care", D(3000)),
                         ("ZZZ", None, D(100)), ("GONE", "Tech", D(0))])
    assert out == [SectorSlice("Energy", D(7000), ("CVX", "KMI")),
                   SectorSlice("Health Care", D(3000), ("EXEL",)),
                   SectorSlice(NO_SECTOR, D(100), ("ZZZ",))]


def test_folds_the_smallest_into_other():
    rows = [(f"S{i}", f"Sector {i}", D(100 - i)) for i in range(9)]
    out = sector_slices(rows, max_slices=7)
    assert len(out) == 7
    assert [s.name for s in out[:6]] == [f"Sector {i}" for i in range(6)]
    assert out[-1] == SectorSlice(OTHER, D(94 + 93 + 92), ("S6", "S7", "S8"))
    assert sector_slices(rows[:7], max_slices=7)[-1].name == "Sector 6"  # exactly fits: no Other
