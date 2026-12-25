"""Tuyến đường xác thực tài khoản và quản lý phiên đăng nhập lâu dài."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from may_chu.bao_mat import (
    PHUT_KHOA_TAM,
    SO_LAN_SAI_TOI_DA,
    TEN_COOKIE_PHIEN,
    THOI_HAN_PHIEN_NGAN_NGAY,
    THOI_HAN_PHIEN_NGAY,
    kiem_tra_mat_khau,
    tao_token_nguoi_dung,
    xac_thuc_nguoi_dung_hien_tai,
    yeu_cau_xac_thuc,
)
from may_chu.cau_hinh import lay_cai_dat
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import DangNhapTaiKhoan

router = APIRouter(prefix="/api/xac-thuc", tags=["Xác thực"])


def _dinh_dang_nguoi_dung(nguoi_dung: dict) -> dict:
    return {
        "ma": int(nguoi_dung["ma"]),
        "ten_dang_nhap": str(nguoi_dung["ten_dang_nhap"]),
        "ten_hien_thi": str(nguoi_dung.get("ten_hien_thi") or "Chủ nhân"),
        "vai_tro": str(nguoi_dung.get("vai_tro") or "quan_tri"),
    }


def _gan_cookie_phien(
    response: Response,
    request: Request,
    token: str,
    so_ngay: int,
    la_vercel: bool,
) -> None:
    la_https = request.url.scheme == "https" or la_vercel
    response.set_cookie(
        key=TEN_COOKIE_PHIEN,
        value=token,
        max_age=so_ngay * 86400,
        httponly=True,
        samesite="lax",
        secure=la_https,
        path="/",
    )


@router.get("/trang-thai")
def trang_thai_xac_thuc(
    request: Request,
    response: Response,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Kiểm tra trạng thái phiên đăng nhập và tự động gia hạn (sliding refresh) nếu sắp hết hạn."""
    cai_dat = lay_cai_dat()
    nguoi_dung, can_gia_han = xac_thuc_nguoi_dung_hien_tai(request, kho, cai_dat)
    if not nguoi_dung:
        return {
            "yeu_cau_dang_nhap": True,
            "da_dang_nhap": False,
            "nguoi_dung": None,
        }

    if can_gia_han:
        token_moi = tao_token_nguoi_dung(nguoi_dung, cai_dat, THOI_HAN_PHIEN_NGAY)
        _gan_cookie_phien(
            response, request, token_moi, THOI_HAN_PHIEN_NGAY, cai_dat.la_vercel
        )

    return {
        "yeu_cau_dang_nhap": True,
        "da_dang_nhap": True,
        "nguoi_dung": _dinh_dang_nguoi_dung(nguoi_dung),
    }


@router.post("/dang-nhap")
def dang_nhap(
    du_lieu: DangNhapTaiKhoan,
    request: Request,
    response: Response,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Xác thực tài khoản và cấp HttpOnly Cookie phiên lâu dài."""
    cai_dat = lay_cai_dat()
    ten_chuan = du_lieu.ten_dang_nhap.strip().lower()
    nguoi_dung = kho.lay_nguoi_dung_theo_ten(ten_chuan)
    if not nguoi_dung or not nguoi_dung.get("dang_hoat_dong", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tên đăng nhập hoặc mật khẩu không đúng.",
        )

    hien_tai = datetime.now(timezone.utc)
    khoa_den = nguoi_dung.get("khoa_dang_nhap_den")
    if khoa_den is not None:
        khoa_utc = khoa_den.astimezone(timezone.utc)
        if khoa_utc > hien_tai:
            con_lai_phut = max(1, int((khoa_utc - hien_tai).total_seconds() // 60) + 1)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Tài khoản đang tạm khóa do nhập sai nhiều lần. Vui lòng thử lại sau {con_lai_phut} phút.",
            )

    if not kiem_tra_mat_khau(du_lieu.mat_khau, nguoi_dung["mat_khau_bam"]):
        so_lan_sai = int(nguoi_dung.get("so_lan_nhap_sai") or 0) + 1
        if so_lan_sai >= SO_LAN_SAI_TOI_DA:
            khoa_moi = hien_tai + timedelta(minutes=PHUT_KHOA_TAM)
            kho.cap_nhat_dang_nhap_sai(nguoi_dung["ma"], so_lan_sai, khoa_moi)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Bạn đã nhập sai {SO_LAN_SAI_TOI_DA} lần liên tiếp. Tài khoản tạm khóa {PHUT_KHOA_TAM} phút.",
            )
        kho.cap_nhat_dang_nhap_sai(nguoi_dung["ma"], so_lan_sai, None)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Tên đăng nhập hoặc mật khẩu không đúng (còn {SO_LAN_SAI_TOI_DA - so_lan_sai} lần thử).",
        )

    nguoi_dung_cap_nhat = kho.cap_nhat_dang_nhap_thanh_cong(nguoi_dung["ma"]) or nguoi_dung
    so_ngay = THOI_HAN_PHIEN_NGAY if du_lieu.ghi_nho_thiet_bi else THOI_HAN_PHIEN_NGAN_NGAY
    token = tao_token_nguoi_dung(nguoi_dung_cap_nhat, cai_dat, so_ngay=so_ngay)
    _gan_cookie_phien(response, request, token, so_ngay, cai_dat.la_vercel)

    return {
        "yeu_cau_dang_nhap": True,
        "da_dang_nhap": True,
        "nguoi_dung": _dinh_dang_nguoi_dung(nguoi_dung_cap_nhat),
    }


@router.post("/dang-xuat")
def dang_xuat(response: Response):
    """Xóa cookie phiên đăng nhập trên thiết bị hiện tại."""
    response.delete_cookie(key=TEN_COOKIE_PHIEN, path="/")
    return {"da_dang_nhap": False}


@router.post("/dang-xuat-tat-ca")
def dang_xuat_tat_ca(
    response: Response,
    nguoi_dung: dict = Depends(yeu_cau_xac_thuc),
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Tăng phien_ban_token để thu hồi mọi phiên trên tất cả thiết bị."""
    kho.tang_phien_ban_token(int(nguoi_dung["ma"]))
    response.delete_cookie(key=TEN_COOKIE_PHIEN, path="/")
    return {"da_dang_nhap": False, "da_thu_hoi_tat_ca": True}
