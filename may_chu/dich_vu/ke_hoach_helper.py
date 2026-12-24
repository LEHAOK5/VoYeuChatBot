"""Tiện ích chuẩn hóa kỳ kế hoạch (ngày/tuần/tháng) và tính tiến độ."""

from datetime import date
from typing import Any, Optional

from may_chu.cau_hinh import ngay_hom_nay_vn
from may_chu.dich_vu.lich_chinh_thong import khung_thang_lich, khung_tuan_lich

THU_TU_UU_TIEN = {"cao": 0, "trung_binh": 1, "thap": 2}


def chuan_hoa_ngay_muc_tieu(
    loai_ke_hoach: str,
    ngay_tham_chieu: Optional[date] = None,
) -> date:
    """Quy chiếu ngày mục tiêu chuẩn theo kỳ:
    - 'ngay': chính ngày đó (mặc định hôm nay VN).
    - 'tuan': Thứ Hai đầu tuần của tuần chứa ngày tham chiếu.
    - 'thang': ngày mùng 1 đầu tháng chứa ngày tham chiếu.
    """
    ngay = ngay_tham_chieu or ngay_hom_nay_vn()
    if loai_ke_hoach == "tuan":
        return khung_tuan_lich(ngay)[0]
    if loai_ke_hoach == "thang":
        return khung_thang_lich(ngay.year, ngay.month)[0]
    return ngay


def sap_xep_ke_hoach(danh_sach: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sắp xếp kế hoạch: chưa hoàn thành trước -> ngày -> khung giờ -> ưu tiên -> mã."""
    return sorted(
        danh_sach,
        key=lambda x: (
            1 if x.get("da_hoan_thanh") else 0,
            str(x.get("ngay_muc_tieu") or ""),
            0 if x.get("gio_bat_dau") else 1,
            str(x.get("gio_bat_dau") or "99:99"),
            THU_TU_UU_TIEN.get(str(x.get("muc_do_uu_tien", "trung_binh")), 1),
            int(x.get("ma", 0)),
        ),
    )


def tinh_tien_do_ke_hoach(danh_sach: list[dict[str, Any]]) -> dict[str, Any]:
    """Tính tổng số, số mục đã xong và tỷ lệ phần trăm hoàn thành."""
    tong = len(danh_sach)
    da_xong = sum(1 for x in danh_sach if x.get("da_hoan_thanh"))
    ty_le = round((da_xong / tong) * 100, 1) if tong > 0 else 0.0
    return {
        "tong_so": tong,
        "da_hoan_thanh": da_xong,
        "ty_le_phan_tram": ty_le,
    }
