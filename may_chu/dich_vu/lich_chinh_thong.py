"""Tiện ích lịch chính thống dùng chung cho mọi năm (Thứ Hai–Chủ Nhật, tháng theo monthrange)."""

import calendar
from datetime import date, timedelta
from typing import Optional


def khung_thang_lich(nam: int, thang: int) -> tuple[date, date, int]:
    """Trả về (ngay_dau_thang, ngay_cuoi_thang, so_ngay_trong_thang) của năm/tháng."""
    so_ngay = calendar.monthrange(nam, thang)[1]
    ngay_dau = date(nam, thang, 1)
    ngay_cuoi = date(nam, thang, so_ngay)
    return ngay_dau, ngay_cuoi, so_ngay


def khung_tuan_lich(ngay: date) -> tuple[date, date]:
    """Trả về (thu_hai, chu_nhat) của tuần chứa `ngay`, hỗ trợ tuần vắt ngang 2 năm."""
    thu_hai = ngay - timedelta(days=ngay.weekday())
    chu_nhat = thu_hai + timedelta(days=6)
    return thu_hai, chu_nhat


def cong_thang_lich(
    ngay_goc: date,
    so_thang: int = 1,
    ngay_uu_tien: Optional[int] = None,
) -> date:
    """Cộng/trừ số tháng qua biên năm và kẹp ngày cuối tháng (28/29/30/31)."""
    tong_thang = (ngay_goc.year * 12 + (ngay_goc.month - 1)) + so_thang
    nam_moi = tong_thang // 12
    thang_moi = (tong_thang % 12) + 1
    ngay_toi_da = calendar.monthrange(nam_moi, thang_moi)[1]
    ngay_muc_tieu = ngay_uu_tien if ngay_uu_tien is not None else ngay_goc.day
    return date(nam_moi, thang_moi, min(max(1, ngay_muc_tieu), ngay_toi_da))


def dinh_dang_khoang_ngay_vn(ngay_dau: date, ngay_cuoi: date) -> str:
    """Định dạng khoảng ngày tiếng Việt chuẩn (cùng năm bỏ năm đầu, khác năm hiện đủ)."""
    if ngay_dau.year == ngay_cuoi.year:
        return f"{ngay_dau.strftime('%d/%m')} – {ngay_cuoi.strftime('%d/%m/%Y')}"
    return f"{ngay_dau.strftime('%d/%m/%Y')} – {ngay_cuoi.strftime('%d/%m/%Y')}"
