"""Tuyến đường lập lịch tự động (Vercel Cron & Google Apps Script 1 phút/lần)."""

import hmac
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from may_chu.cau_hinh import lay_cai_dat
from may_chu.dich_vu.lap_lich import (
    thuc_hien_kiem_tra_sap_mua,
    thuc_hien_nhac_gom_ke_hoach_theo_buoi,
    thuc_hien_nhac_thoi_quen_chua_xong,
    thuc_hien_nhac_thoi_tiet_sang,
    thuc_hien_quet_ke_hoach_theo_gio,
    thuc_hien_quet_nhac_nho,
    thuc_hien_tong_ket_ngay,
)
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu

router = APIRouter(prefix="/api/lich-tu-dong", tags=["Lịch tự động"])


def xac_thuc_cron(
    request: Request,
    key: Optional[str] = Query(default=None),
) -> None:
    """Xác thực khóa CRON_SECRET qua Authorization Bearer, X-Cron-Secret hoặc query ?key=."""
    bi_mat = lay_cai_dat().cron_secret
    if not bi_mat:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chưa cấu hình CRON_SECRET trên máy chủ.",
        )

    ung_vien = key or request.headers.get("x-cron-secret", "").strip()
    if not ung_vien:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            ung_vien = auth[7:].strip()

    if not ung_vien or not hmac.compare_digest(ung_vien, bi_mat):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Khóa xác thực lịch tự động không hợp lệ.",
        )


@router.get("/quet-nhac-nho", dependencies=[Depends(xac_thuc_cron)])
def quet_nhac_nho_den_han(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Quét nhắc nhở đến hạn, gửi Web Push và tạo lịch lặp kế tiếp."""
    return thuc_hien_quet_nhac_nho(kho=kho, cai_dat=lay_cai_dat(), danh_dau_cron=True)


@router.get("/tong-ket-ngay", dependencies=[Depends(xac_thuc_cron)])
def tong_ket_cuoi_ngay(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Tổng kết cuối ngày bằng Gemini AI lúc 22:00 VN, lưu tin nhắn và đẩy Web Push."""
    return thuc_hien_tong_ket_ngay(kho=kho, cai_dat=lay_cai_dat())


@router.get("/nhac-thoi-quen", dependencies=[Depends(xac_thuc_cron)])
def nhac_thoi_quen_chua_xong(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Kiểm tra thói quen chưa check-in lúc 21:00 VN và nhắc khéo trước khi hết ngày."""
    return thuc_hien_nhac_thoi_quen_chua_xong(kho=kho, cai_dat=lay_cai_dat())


@router.get("/thoi-tiet-sang", dependencies=[Depends(xac_thuc_cron)])
def gui_du_bao_thoi_tiet_sang(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Lúc 06:00 VN: gửi dự báo thời tiết cả ngày vào khung chat và nhắc mưa chiều."""
    return thuc_hien_nhac_thoi_tiet_sang(kho=kho, cai_dat=lay_cai_dat())


@router.get("/kiem-tra-sap-mua", dependencies=[Depends(xac_thuc_cron)])
def quet_troi_sap_mua(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Kiểm tra dự báo 1–3 giờ tới tại vị trí người dùng và nhắc khéo nếu sắp mưa."""
    return thuc_hien_kiem_tra_sap_mua(kho=kho, cai_dat=lay_cai_dat())


@router.get("/quet-ke-hoach", dependencies=[Depends(xac_thuc_cron)])
def quet_ke_hoach_theo_khung_gio(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Quét kế hoạch có khung giờ (nhắc trước 5 phút & hỏi thăm khi hết giờ)."""
    return thuc_hien_quet_ke_hoach_theo_gio(kho=kho, cai_dat=lay_cai_dat())


@router.get("/gom-ke-hoach", dependencies=[Depends(xac_thuc_cron)])
def gom_ke_hoach_theo_buoi(
    buoi: Optional[str] = Query(default=None),
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Nhắc gom 1 lần vào buổi sáng (08:00) hoặc chiều (15:00) cho kế hoạch chưa đặt giờ."""
    return thuc_hien_nhac_gom_ke_hoach_theo_buoi(kho=kho, cai_dat=lay_cai_dat(), buoi=buoi)
