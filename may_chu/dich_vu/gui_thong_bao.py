"""Dịch vụ sinh khóa VAPID và gửi thông báo đẩy Web Push (Giai đoạn 3)."""

import base64
import json
import logging
from typing import Any, Callable, Optional

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid
from pywebpush import WebPushException, webpush

from may_chu.ket_noi_csdl import KhoDuLieu

logger = logging.getLogger(__name__)


def kiem_tra_cau_hinh_vapid(public_key: str, private_key: str, email: str) -> bool:
    """Kiểm tra đã cấu hình đủ bộ khóa VAPID và email định danh hay chưa."""
    return bool(public_key.strip() and private_key.strip() and email.strip())


def sinh_cap_khoa_vapid() -> dict[str, str]:
    """Sinh cặp khóa VAPID chuẩn Base64URL một dòng (tương thích biến môi trường Vercel)."""
    vapid = Vapid()
    vapid.generate_keys()
    raw_public = vapid.public_key.public_bytes(
        serialization.Encoding.X962,
        serialization.PublicFormat.UncompressedPoint,
    )
    raw_private = vapid.private_key.private_numbers().private_value.to_bytes(32, "big")
    return {
        "public_key": base64.urlsafe_b64encode(raw_public).rstrip(b"=").decode("ascii"),
        "private_key": base64.urlsafe_b64encode(raw_private).rstrip(b"=").decode("ascii"),
    }


def _chuan_hoa_vapid_sub(email: str) -> str:
    sach = email.strip()
    if sach.startswith(("mailto:", "https://")):
        return sach
    return f"mailto:{sach}"


def gui_web_push_hang_loat(
    kho: KhoDuLieu,
    tieu_de: str,
    noi_dung: str,
    public_key: str,
    private_key: str,
    email: str,
    ma_nhac_nho: Optional[int] = None,
    url: str = "/",
    webpush_fn: Optional[Callable[..., Any]] = None,
    ma_ke_hoach: Optional[int] = None,
    loai_thong_bao: Optional[str] = None,
) -> dict[str, Any]:
    """Gửi thông báo đẩy Web Push tới toàn bộ thiết bị đã đăng ký và dọn thiết bị 404/410."""
    danh_sach_thiet_bi = kho.lay_thiet_bi_thong_bao()
    tong = len(danh_sach_thiet_bi)

    if not kiem_tra_cau_hinh_vapid(public_key, private_key, email):
        return {
            "da_gui": 0,
            "that_bai": 0,
            "da_xoa_het_han": 0,
            "tong_thiet_bi": tong,
            "thong_bao": "Chưa cấu hình đầy đủ khóa VAPID.",
        }

    if tong == 0:
        return {
            "da_gui": 0,
            "that_bai": 0,
            "da_xoa_het_han": 0,
            "tong_thiet_bi": 0,
            "thong_bao": "Chưa có thiết bị nào đăng ký nhận thông báo.",
        }

    payload_dict: dict[str, Any] = {
        "tieu_de": tieu_de,
        "noi_dung": noi_dung,
        "url": url,
        "ma_nhac_nho": ma_nhac_nho,
    }
    if ma_ke_hoach is not None:
        payload_dict["ma_ke_hoach"] = ma_ke_hoach
    if loai_thong_bao:
        payload_dict["loai_thong_bao"] = loai_thong_bao

    payload = json.dumps(payload_dict, ensure_ascii=False)
    sub_claim = _chuan_hoa_vapid_sub(email)
    goi_webpush = webpush_fn or webpush

    da_gui = 0
    that_bai = 0
    da_xoa_het_han = 0

    for tb in danh_sach_thiet_bi:
        subscription_info = {
            "endpoint": tb["dia_chi_push"],
            "keys": {
                "p256dh": tb["khoa_p256dh"],
                "auth": tb["khoa_auth"],
            },
        }
        try:
            goi_webpush(
                subscription_info=subscription_info,
                data=payload,
                vapid_private_key=private_key,
                # Tạo dict mới cho mỗi thiết bị vì pywebpush tự ghi thêm "aud" vào vapid_claims
                vapid_claims={"sub": sub_claim},
                headers={"Urgency": "high"},
                ttl=3600,
                timeout=10,
            )
            da_gui += 1
        except WebPushException as exc:
            ma_http = getattr(getattr(exc, "response", None), "status_code", None)
            if ma_http in (404, 410):
                kho.xoa_thiet_bi_theo_dia_chi(tb["dia_chi_push"])
                da_xoa_het_han += 1
                logger.info("Đã xóa thiết bị push hết hạn (%s): %s", ma_http, tb["dia_chi_push"])
            else:
                that_bai += 1
                logger.warning("Gửi Web Push thất bại (%s): %s", ma_http, exc)
        except Exception as exc:  # noqa: BLE001
            that_bai += 1
            logger.warning("Lỗi không mong đợi khi gửi Web Push: %s", exc)

    return {
        "da_gui": da_gui,
        "that_bai": that_bai,
        "da_xoa_het_han": da_xoa_het_han,
        "tong_thiet_bi": tong,
        "thong_bao": f"Đã đẩy thông báo tới {da_gui}/{tong} thiết bị.",
    }


def gui_thong_bao_thu_nghiem(
    kho: KhoDuLieu,
    public_key: str,
    private_key: str,
    email: str,
    webpush_fn: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Gửi một thông báo Web Push thử nghiệm từ Vợ yêu tới các thiết bị đã đăng ký."""
    return gui_web_push_hang_loat(
        kho=kho,
        tieu_de="Vợ yêu thử thông báo",
        noi_dung="Tín hiệu kết nối rất tốt anh yêu ơi! Từ giờ đến hẹn em sẽ nhắc ngay nhé.",
        public_key=public_key,
        private_key=private_key,
        email=email,
        ma_nhac_nho=None,
        url="/",
        webpush_fn=webpush_fn,
    )
