"""Đọc biến môi trường và thiết lập cấu hình múi giờ cho dự án Vợ yêu."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

THU_MUC_GOC = Path(__file__).resolve().parent.parent
load_dotenv(THU_MUC_GOC / ".env")

TEN_DU_AN = "Vợ yêu"
MO_TA_DU_AN = "Trợ lý nhắc nhở & theo dõi thói quen cá nhân"
PHIEN_BAN_GIAO_DIEN = "2026.12.25.1"

try:
    MUI_GIO_VN = ZoneInfo("Asia/Ho_Chi_Minh")
except ZoneInfoNotFoundError:
    MUI_GIO_VN = timezone(timedelta(hours=7))


@dataclass(frozen=True)
class CaiDatHeThong:
    """Chứa toàn bộ biến môi trường và thông số vận hành hệ thống."""

    ten_du_an: str
    database_url: str
    supabase_url: str
    supabase_key: str
    gemini_api_key: str
    gemini_model: str
    vapid_public_key: str
    vapid_private_key: str
    vapid_email: str
    cron_secret: str
    jwt_secret: str
    ma_pin_ca_nhan: str
    la_vercel: bool


@lru_cache(maxsize=1)
def lay_cai_dat() -> CaiDatHeThong:
    """Nạp cấu hình từ biến môi trường (được cache trong phiên chạy)."""
    return CaiDatHeThong(
        ten_du_an=TEN_DU_AN,
        database_url=os.getenv("DATABASE_URL", "").strip(),
        supabase_url=os.getenv("SUPABASE_URL", "").strip(),
        supabase_key=os.getenv("SUPABASE_KEY", "").strip(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite",
        vapid_public_key=os.getenv("VAPID_PUBLIC_KEY", "").strip(),
        vapid_private_key=os.getenv("VAPID_PRIVATE_KEY", "").strip(),
        vapid_email=os.getenv("VAPID_EMAIL", "").strip(),
        cron_secret=os.getenv("CRON_SECRET", "").strip(),
        jwt_secret=os.getenv("JWT_SECRET", "").strip(),
        ma_pin_ca_nhan=os.getenv("MA_PIN_CA_NHAN", "").strip(),
        la_vercel=os.getenv("VERCEL", "") == "1",
    )


def gio_hien_tai_vn() -> datetime:
    """Trả về thời điểm hiện tại theo múi giờ Việt Nam (UTC+7)."""
    return datetime.now(MUI_GIO_VN)


def ngay_hom_nay_vn() -> date:
    """Trả về ngày hiện tại theo múi giờ Việt Nam (UTC+7)."""
    return gio_hien_tai_vn().date()


def chuan_hoa_gio_vn(thoi_gian: datetime) -> datetime:
    """Đảm bảo đối tượng datetime luôn có thông tin múi giờ UTC+7."""
    if thoi_gian.tzinfo is None:
        return thoi_gian.replace(tzinfo=MUI_GIO_VN)
    return thoi_gian.astimezone(MUI_GIO_VN)
