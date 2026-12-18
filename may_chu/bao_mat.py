"""Xác thực mã PIN cá nhân bằng JWT lưu trong HttpOnly Cookie (Giai đoạn 4)."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
from typing import Optional

from fastapi import HTTPException, Request, status
import jwt

from may_chu.cau_hinh import CaiDatHeThong, lay_cai_dat

TEN_COOKIE_PHIEN = "phien_vo_yeu"
THOI_HAN_PHIEN_NGAY = 30


def _khoa_ky_jwt(cai_dat: CaiDatHeThong) -> bytes:
    """Suy xuất khóa HMAC 256-bit từ MA_PIN_CA_NHAN và CRON_SECRET."""
    du_lieu = f"vo-yeu-jwt:{cai_dat.ma_pin_ca_nhan}:{cai_dat.cron_secret}".encode("utf-8")
    return hashlib.sha256(du_lieu).digest()


def tao_token_phien(cai_dat: CaiDatHeThong) -> str:
    """Tạo JWT phiên đăng nhập có hiệu lực 30 ngày."""
    hien_tai = datetime.now(timezone.utc)
    payload = {
        "sub": "chu_so_huu",
        "iat": int(hien_tai.timestamp()),
        "exp": int((hien_tai + timedelta(days=THOI_HAN_PHIEN_NGAY)).timestamp()),
    }
    return jwt.encode(payload, _khoa_ky_jwt(cai_dat), algorithm="HS256")


def kiem_tra_token_phien(token: str, cai_dat: CaiDatHeThong) -> bool:
    """Kiểm tra JWT phiên có hợp lệ và chưa hết hạn hay không."""
    if not token:
        return False
    try:
        payload = jwt.decode(token, _khoa_ky_jwt(cai_dat), algorithms=["HS256"])
        return payload.get("sub") == "chu_so_huu"
    except jwt.PyJWTError:
        return False


def _lay_token_tu_request(request: Request) -> Optional[str]:
    cookie_token = request.cookies.get(TEN_COOKIE_PHIEN)
    if cookie_token:
        return cookie_token.strip()
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def da_xac_thuc_phien(request: Request, cai_dat: CaiDatHeThong) -> bool:
    """Trả về True nếu không bật PIN hoặc request mang token phiên hợp lệ."""
    if not cai_dat.ma_pin_ca_nhan:
        return True
    token = _lay_token_tu_request(request)
    return bool(token and kiem_tra_token_phien(token, cai_dat))


def doi_chieu_ma_pin(ma_pin_nhap: str, cai_dat: CaiDatHeThong) -> bool:
    """So sánh mã PIN bằng hàm thời gian hằng."""
    if not cai_dat.ma_pin_ca_nhan:
        return True
    return hmac.compare_digest(ma_pin_nhap.strip(), cai_dat.ma_pin_ca_nhan)


def yeu_cau_xac_thuc(request: Request) -> None:
    """Dependency FastAPI chặn truy cập trái phép khi MA_PIN_CA_NHAN đã được cấu hình."""
    if not da_xac_thuc_phien(request, lay_cai_dat()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Vui lòng nhập mã PIN cá nhân để mở khóa Vợ yêu.",
        )
