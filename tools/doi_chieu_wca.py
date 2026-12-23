"""So sánh bản trích CSV với tệp JSON kết quả công khai VietnamChampionship2025."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from app.seed import records

# Chỉ áp dụng cho các vòng của giải năm 2025 trong tệp trích của nhóm.
MA_VONG = {"3": "s", "d": "1", "c": "f"}


def chuan_hoa(ds_phieu):
    # Giữ nguyên số lần xuất hiện, kể cả khi hai thí sinh có cùng kết quả.
    return Counter(tuple(sorted(phieu)) for phieu in ds_phieu.values())


def doi_chieu(duong_dan):
    goc = defaultdict(list)
    ban_trich = defaultdict(list)
    ket_qua = json.loads(duong_dan.read_text(encoding="utf-8-sig"))
    for kq in ket_qua:
        if kq["competition_id"] != "VietnamChampionship2025":
            raise ValueError("Sai giải thi đấu")
        if kq["event_id"] in {"333fm", "333mbf"}:
            continue
        vong = kq["round_type_id"]
        goc[kq["wca_id"]].append(
            (
                kq["event_id"],
                MA_VONG.get(vong, vong),
                kq["pos"],
                kq["best"],
                kq["average"],
                tuple(t for t in kq["attempts"] if t),
            )
        )
    for dong, luot in records():
        ban_trich[dong["person"]].append(
            (
                dong["event"],
                dong["round"],
                int(dong["rank"]),
                int(dong["best_cs"]),
                int(dong["average_cs"] or 0),
                tuple(luot),
            )
        )
    if chuan_hoa(goc) != chuan_hoa(ban_trich):
        raise ValueError("Có khác biệt giữa hồ sơ kết quả của WCA và tệp CSV.")
    so_phieu = sum(len(ds) for ds in goc.values())
    so_luot = sum(len(kq[-1]) for ds in goc.values() for kq in ds)
    print(f"Khớp {len(goc)} thí sinh, {so_phieu} phiếu, {so_luot} lượt.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Cách dùng: python -m tools.doi_chieu_wca <tệp JSON của WCA>")
    doi_chieu(Path(sys.argv[1]))
