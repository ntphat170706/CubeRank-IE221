"""Kiểm chứng độc lập các trường hợp biên của thuật toán."""

from dataclasses import replace

import pytest

from app.engine.giai_thich import giai_thich
from app.engine.phan_tich import PhanTichLuotCuoi
from app.engine.xep_hang import BoXepHang
from app.models.the_thuc import DNF, DNS, FORMATS, MAX_CS, LuotThi, PhieuThi
from app.models.vong_thi import VongThi


def phieu(*values):
    return PhieuThi(7, "Hà", tuple(LuotThi(n) for n in values))


@pytest.mark.parametrize(
    "ma,times,giu",
    [
        ("ao5", [500] * 5, [2, 3, 4]),
        ("ao5", [600, DNF, 500, 600, 750], [1, 4, 5]),
        ("ao5", [DNF, 500, DNS, 600, 750], []),
        ("ao5", [600, 500], []),
        ("bo3", [700, 700, 800], [1]),
        ("mo3", [711, 722, 733], [1, 2, 3]),
        ("mo3", [DNS, DNS, DNS], []),
    ],
)
def test_luot_duoc_chon(ma, times, giu):
    fmt = FORMATS[ma]
    kq = BoXepHang(fmt).xep_hang([phieu(*times)])[0]
    result = giai_thich(kq, [kq], ma, fmt.so_luot)
    assert [a["number"] for a in result["attempts"] if a["counted"]] == giu


@pytest.mark.parametrize(
    "bon_luot,diem_doi_thu",
    [
        ([503, 620, 490, 714], (601, 571)),
        ([700] * 4, (700, 700)),
        ([500] * 4, (700, 700)),
        ([900] * 4, (700, 700)),
        ([500, DNF, 670, 630], (680, 500)),
        ([DNF, DNF, 630, 620], (650, 510)),
    ],
)
def test_nhi_phan_so_voi_duyet_tuan_tu(bon_luot, diem_doi_thu):
    fmt = FORMATS["ao5"]
    tb, best = diem_doi_thu
    doi_thu = fmt.cham_phieu(phieu(best, tb, tb, tb, tb))
    moc = PhanTichLuotCuoi(fmt).tim_moc_vuot(phieu(*bon_luot), doi_thu)["limit_cs"]
    # Duyệt toàn miền, dùng round và sắp xếp độc lập với bộ chấm chính.
    dap_an = None
    for cs in range(1, MAX_CS + 1):
        ds = sorted(t if t > 0 else float("inf") for t in [*bon_luot, cs])
        if ds[3] != float("inf") and (round(sum(ds[1:4]) / 3), ds[0]) < diem_doi_thu:
            dap_an = cs
    assert moc == dap_an


def test_hoa_tuyet_doi():
    p = phieu(700, 700, 700)
    bang = BoXepHang(FORMATS["bo3"]).xep_hang([p, replace(p, ma_phieu=8, ten_thi_sinh="Vân")])
    assert "Đồng hạng 1" in giai_thich(bang[0], bang, "bo3", 3)["ranking_reason"]


def test_phat_doi_luot_duoc_tinh():
    p = phieu(500, 510, 520, 530, 540)
    kq = FORMATS["ao5"].cham_phieu(replace(p, cac_luot=(LuotThi(500, 200), *p.cac_luot[1:])))
    assert kq.luot_duoc_tinh == (3, 4, 5)
    assert kq.thanh_tich == 530


@pytest.mark.parametrize("ds", [[], [1, 1], [1, 2]])
def test_cam_mo_vong_sai_danh_sach(ds):
    with pytest.raises(ValueError):
        VongThi("draft", 0, True, False).kiem_tra_mo(ds, {1})
