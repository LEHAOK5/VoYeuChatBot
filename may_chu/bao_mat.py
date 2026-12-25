"""Xác thực tài khoản người dùng bằng mật khẩu scrypt và JWT lưu lâu dài trong HttpOnly Cookie."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Any, Optional

from fastapi import Depends, HTTPException, Request, status
import jwt

from may_chu.cau_hinh import CaiDatHeThong, lay_cai_dat
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu

TEN_COOKIE_PHIEN = "phien_vo_yeu"
THOI_HAN_PHIEN_NGAY = 365
THOI_HAN_PHIEN_NGAN_NGAY = 1
NGUONG_GIA_HAN_NGAY = 180
SO_LAN_SAI_TOI_DA = 5
PHUT_KHOA_TAM = 15


def bam_mat_khau(mat_khau: str) -> str:
    """Băm mật khẩu bằng scrypt (n=16384, r=8, p=1) trả về dạng scrypt$salt$hash."""
    muoi = secrets.token_bytes(16)
    khoa = hashlib.scrypt(
        mat_khau.encode("utf-8"),
        salt=muoi,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${muoi.hex()}${khoa.hex()}"


def kiem_tra_mat_khau(mat_khau: str, mat_khau_bam: str) -> bool:
    """Kiểm tra mật khẩu thuần với chuỗi băm scrypt$salt$hash bằng so sánh thời gian hằng."""
    if not mat_khau or not mat_khau_bam:
        return False
    cac_phan = mat_khau_bam.split("$")
    if len(cac_phan) != 3 or cac_phan[0] != "scrypt":
        return False
    try:
        muoi = bytes.fromhex(cac_phan[1])
        hash_luu = bytes.fromhex(cac_phan[2])
    except ValueError:
        return False
    hash_tinh = hashlib.scrypt(
        mat_khau.encode("utf-8"),
        salt=muoi,
        n=16384,
        r=8,
        p=1,
        dklen=len(hash_luu) or 32,
    )
    return hmac.compare_digest(hash_tinh, hash_luu)


def _khoa_ky_jwt(cai_dat: CaiDatHeThong) -> bytes:
    """Suy xuất khóa HMAC 256-bit từ JWT_SECRET (hoặc fallback an toàn từ CRON_SECRET)."""
    bi_mat = cai_dat.jwt_secret or f"vo-yeu-jwt:{cai_dat.ma_pin_ca_nhan}:{cai_dat.cron_secret}:dev"
    return hashlib.sha256(bi_mat.encode("utf-8")).digest()


def tao_token_nguoi_dung(
    nguoi_dung: dict[str, Any],
    cai_dat: CaiDatHeThong,
    so_ngay: int = THOI_HAN_PHIEN_NGAY,
) -> str:
    """Tạo JWT phiên đăng nhập cho tài khoản người dùng."""
    hien_tai = datetime.now(timezone.utc)
    payload = {
        "sub": str(nguoi_dung["ma"]),
        "u": str(nguoi_dung["ten_dang_nhap"]),
        "role": str(nguoi_dung.get("vai_tro") or "quan_tri"),
        "ver": int(nguoi_dung.get("phien_ban_token") or 1),
        "iat": int(hien_tai.timestamp()),
        "exp": int((hien_tai + timedelta(days=so_ngay)).timestamp()),
    }
    return jwt.encode(payload, _khoa_ky_jwt(cai_dat), algorithm="HS256")


def giai_ma_token_nguoi_dung(
    token: str, cai_dat: CaiDatHeThong
) -> Optional[dict[str, Any]]:
    """Giải mã và kiểm tra tính hợp lệ của JWT phiên."""
    if not token:
        return None
    try:
        payload = jwt.decode(token, _khoa_ky_jwt(cai_dat), algorithms=["HS256"])
        if not payload.get("sub") or not payload.get("u"):
            return None
        return payload
    except jwt.PyJWTError:
        return None


def _lay_token_tu_request(request: Request) -> Optional[str]:
    cookie_token = request.cookies.get(TEN_COOKIE_PHIEN)
    if cookie_token:
        return cookie_token.strip()
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def xac_thuc_nguoi_dung_hien_tai(
    request: Request,
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
) -> tuple[Optional[dict[str, Any]], bool]:
    """Trả về (nguoi_dung, can_gia_han) nếu request mang JWT hợp lệ và khớp phien_ban_token."""
    token = _lay_token_tu_request(request)
    if not token:
        return None, False
    payload = giai_ma_token_nguoi_dung(token, cai_dat)
    if not payload:
        return None, False
    try:
        ma_nd = int(payload["sub"])
    except (TypeError, ValueError):
        return None, False
    nguoi_dung = kho.lay_nguoi_dung_theo_ma(ma_nd)
    if not nguoi_dung or not nguoi_dung.get("dang_hoat_dong", True):
        return None, False
    if int(payload.get("ver") or 0) != int(nguoi_dung.get("phien_ban_token") or 1):
        return None, False

    exp_ts = int(payload.get("exp") or 0)
    con_lai_giay = exp_ts - int(datetime.now(timezone.utc).timestamp())
    can_gia_han = con_lai_giay < NGUONG_GIA_HAN_NGAY * 86400
    return nguoi_dung, can_gia_han


def yeu_cau_xac_thuc(
    request: Request,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
) -> dict[str, Any]:
    """Dependency FastAPI chặn truy cập trái phép trên toàn bộ endpoint nghiệp vụ."""
    nguoi_dung, _ = xac_thuc_nguoi_dung_hien_tai(request, kho, lay_cai_dat())
    if not nguoi_dung:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Vui lòng đăng nhập để sử dụng Vợ yêu.",
        )
    return nguoi_dung
