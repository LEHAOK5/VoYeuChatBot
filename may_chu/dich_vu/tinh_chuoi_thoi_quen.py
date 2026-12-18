"""Logic tính toán chuỗi ngày duy trì thói quen (chuoi_hien_tai & chuoi_ky_luc)."""

from datetime import date, timedelta
from typing import Iterable


def tinh_chuoi_tu_ngay(
    danh_sach_ngay: Iterable[date],
    ngay_moc: date,
) -> tuple[int, int]:
    """Tính (chuoi_hien_tai, chuoi_ky_luc) từ tập ngày đã hoàn thành.

    Chuỗi hiện tại tính liên tiếp ngược về quá khứ bắt đầu từ `ngay_moc`
    (hoặc từ hôm qua nếu hôm nay chưa check-in để không làm đứt chuỗi sớm).
    """
    tap_ngay = sorted(set(danh_sach_ngay))
    if not tap_ngay:
        return 0, 0

    tap_set = set(tap_ngay)

    # Tính kỷ lục cao nhất qua toàn bộ lịch sử
    ky_luc = 1
    dem_tam = 1
    for i in range(1, len(tap_ngay)):
        if tap_ngay[i] - tap_ngay[i - 1] == timedelta(days=1):
            dem_tam += 1
            if dem_tam > ky_luc:
                ky_luc = dem_tam
        else:
            dem_tam = 1

    # Tính chuỗi hiện tại tính đến ngày mốc (hoặc ngày liền trước)
    if ngay_moc in tap_set:
        diem_bat_dau = ngay_moc
    elif (ngay_moc - timedelta(days=1)) in tap_set:
        diem_bat_dau = ngay_moc - timedelta(days=1)
    else:
        return 0, ky_luc

    chuoi_hien_tai = 0
    con_tro = diem_bat_dau
    while con_tro in tap_set:
        chuoi_hien_tai += 1
        con_tro -= timedelta(days=1)

    return chuoi_hien_tai, max(ky_luc, chuoi_hien_tai)
