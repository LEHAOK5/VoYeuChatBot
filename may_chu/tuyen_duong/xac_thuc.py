"""Tuyến đường xác thực mã PIN cá nhân (Giai đoạn 4)."""

from fastapi import APIRouter, HTTPException, Request, Response, status

from may_chu.bao_mat import (
    TEN_COOKIE_PHIEN,
    THOI_HAN_PHIEN_NGAY,
    da_xac_thuc_phien,
    doi_chieu_ma_pin,
    tao_token_phien,
)
from may_chu.cau_hinh import lay_cai_dat
from may_chu.luoc_do import DangNhapPin

router = APIRouter(prefix="/api/xac-thuc", tags=["Xác thực"])


@router.get("/trang-thai")
def trang_thai_xac_thuc(request: Request):
    """Kiểm tra ứng dụng có yêu cầu PIN và phiên hiện tại đã mở khóa hay chưa."""
    cai_dat = lay_cai_dat()
    return {
        "yeu_cau_pin": bool(cai_dat.ma_pin_ca_nhan),
        "da_dang_nhap": da_xac_thuc_phien(request, cai_dat),
    }


@router.post("/dang-nhap")
def dang_nhap_bang_pin(
    du_lieu: DangNhapPin,
    request: Request,
    response: Response,
):
    """Xác thực mã PIN cá nhân và cấp HttpOnly Cookie phiên."""
    cai_dat = lay_cai_dat()
    if not cai_dat.ma_pin_ca_nhan:
        return {"da_dang_nhap": True, "yeu_cau_pin": False}

    if not doi_chieu_ma_pin(du_lieu.ma_pin, cai_dat):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Mã PIN không đúng, anh kiểm tra lại nhé.",
        )

    token = tao_token_phien(cai_dat)
    la_https = request.url.scheme == "https" or cai_dat.la_vercel
    response.set_cookie(
        key=TEN_COOKIE_PHIEN,
        value=token,
        max_age=THOI_HAN_PHIEN_NGAY * 86400,
        httponly=True,
        samesite="lax",
        secure=la_https,
        path="/",
    )
    return {"da_dang_nhap": True, "yeu_cau_pin": True}


@router.post("/dang-xuat")
def dang_xuat(response: Response):
    """Xóa cookie phiên đăng nhập."""
    response.delete_cookie(key=TEN_COOKIE_PHIEN, path="/")
    return {"da_dang_nhap": False}
