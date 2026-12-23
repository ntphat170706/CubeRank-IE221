import pytest

from app.engine.phan_tich import PhanTichLuotCuoi
from app.engine.xep_hang import BoXepHang
from app.models.the_thuc import DNF, DNS, FORMATS, LuotThi, PhieuThi


def card(*values):
    return PhieuThi(1, "An", tuple(LuotThi(t) for t in values))


@pytest.mark.parametrize(
    "code,values,score",
    [
        ("ao5", [389, 398, 642, 466, 658], 502),
        ("ao5", [627, 689, 824, 633, DNF], 715),
        ("ao5", [627, 689, 824, 633, DNS], 715),
        ("ao5", [DNF, 689, 824, 633, DNS], DNF),
        ("ao5", [500, 500, 501, 501, 501], 501),
        ("ao5", [500, 500, 500, 501, 501], 500),
        ("mo3", [7342, 6710, 6936], 6996),
        ("mo3", [7342, 6710, DNF], DNF),
        ("bo3", [600, DNF, 590], 590),
        ("bo3", [DNF, DNF, DNF], DNF),
    ],
)
def test_formats(code, values, score):
    assert FORMATS[code].cham_phieu(card(*values)).thanh_tich == score


@pytest.mark.parametrize("invalid", [(0, 0), (-3, 0), (DNF, 200), (DNS, 200), (530, 2)])
def test_bad_attempt(invalid):
    with pytest.raises(ValueError):
        LuotThi(*invalid)


def test_ties_and_absent():
    cards = [card(*([x] * 3)) for x in (DNS, 600, 500, 500)] + [card(200)]
    assert [r.thu_hang for r in BoXepHang(FORMATS["bo3"]).xep_hang(cards)] == [1, 1, 3, None, None]


def test_adjustment_changes_rank_only_when_counted():
    fmt = FORMATS["ao5"]
    other = [card(763, 580, 815, 650, 635), card(627, 689, 824, 633, DNF)]
    for index, expected in [(0, 1), (3, 3)]:
        times = [775, 744, 564, 630, 670]
        attempts = tuple(LuotThi(t, 200 if i == index else 0) for i, t in enumerate(times))
        rows = BoXepHang(fmt).xep_hang([PhieuThi(7, "M", attempts), *other])
        assert next(r.thu_hang for r in rows if r.phieu.ma_phieu == 7) == expected


def test_chase_and_tiebreak():
    fmt = FORMATS["ao5"]
    f = fmt.cham_phieu(card(571, 634, 581, 749, 587))
    xs = [503, 620, 490, 714]
    out = PhanTichLuotCuoi(fmt).tim_moc_vuot(card(*xs), f)
    assert out["limit_cs"] == 681
    assert out["best_possible_cs"] == 538
    assert out["worst_possible_cs"] == 612
    assert (
        BoXepHang.khoa_xep_hang(fmt.cham_phieu(card(*xs, 681)))
        < BoXepHang.khoa_xep_hang(f)
        < BoXepHang.khoa_xep_hang(fmt.cham_phieu(card(*xs, 682)))
    )


def test_chase_extremes():
    fmt = FORMATS["ao5"]
    other = fmt.cham_phieu(card(*([700] * 5)))
    assert PhanTichLuotCuoi(fmt).tim_moc_vuot(card(*([500] * 4)), other)["wins_even_dnf"]
    assert PhanTichLuotCuoi(fmt).tim_moc_vuot(card(*([700] * 4)), other)["limit_cs"] == 699
    assert PhanTichLuotCuoi(fmt).tim_moc_vuot(card(900, 900, 900, 900), other)["limit_cs"] is None


def test_pending_and_overflow():
    fmt = FORMATS["ao5"]
    for n in range(5):
        assert fmt.cham_phieu(card(*([100] * n))).trang_thai == "pending"
    with pytest.raises(ValueError):
        fmt.cham_phieu(card(*([100] * 6)))
