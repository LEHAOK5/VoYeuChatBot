"""Tuyến đường trò chuyện, gửi ảnh Vision & lịch sử tin nhắn."""

import base64
import binascii
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import lay_cai_dat
from may_chu.dich_vu.xu_ly_ai import xu_ly_tro_chuyen_ai
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import TinNhanPhanHoi, TinNhanTao, TroChuyenPhanHoi

_MIME_ANH_HOP_LE = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
_GIOI_HAN_BYTE_ANH = 2 * 1024 * 1024


def _ma_loi_422() -> int:
    return getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)


def _giai_ma_hinh_anh(
    hinh_anh_base64: Optional[str],
    loai_mime_anh: Optional[str],
) -> tuple[Optional[bytes], Optional[str]]:
    if not hinh_anh_base64 or not hinh_anh_base64.strip():
        return None, None

    chuoi = hinh_anh_base64.strip()
    mime = (loai_mime_anh or "image/jpeg").strip().lower()
    if chuoi.startswith("data:") and ";base64," in chuoi:
        phan_dau, chuoi = chuoi.split(";base64,", 1)
        mime = phan_dau[5:].strip().lower() or mime

    if mime == "image/jpg":
        mime = "image/jpeg"
    if mime not in _MIME_ANH_HOP_LE:
        raise HTTPException(
            status_code=_ma_loi_422(),
            detail="Chỉ hỗ trợ định dạng ảnh JPEG, PNG hoặc WebP.",
        )

    try:
        du_lieu = base64.b64decode(chuoi, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(
            status_code=_ma_loi_422(),
            detail="Dữ liệu hình ảnh gửi lên không hợp lệ.",
        ) from exc

    if not du_lieu or len(du_lieu) > _GIOI_HAN_BYTE_ANH:
        raise HTTPException(
            status_code=_ma_loi_422(),
            detail="Ảnh gửi lên vượt quá giới hạn tối đa 2 MB sau khi nén.",
        )
    return du_lieu, mime

router = APIRouter(
    prefix="/api",
    tags=["Trò chuyện"],
    dependencies=[Depends(yeu_cau_xac_thuc)],
)


@router.get("/tin-nhan", response_model=list[TinNhanPhanHoi])
def lay_lich_su_tin_nhan(
    gioi_han: int = Query(default=100, ge=1, le=500),
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Lấy danh sách tin nhắn trò chuyện theo thứ tự thời gian tăng dần."""
    return kho.lay_tin_nhan(gioi_han=gioi_han)


@router.post("/tro-chuyen", response_model=TroChuyenPhanHoi)
def gui_tin_nhan_tro_chuyen(
    du_lieu: TinNhanTao,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Lưu tin nhắn người dùng (hỗ trợ ảnh Vision), xử lý AI Function Calling và trả lời."""
    noi_dung = du_lieu.noi_dung.strip()
    hinh_anh_bytes, loai_mime = _giai_ma_hinh_anh(
        du_lieu.hinh_anh_base64,
        du_lieu.loai_mime_anh,
    )
    if not noi_dung and hinh_anh_bytes is None:
        raise HTTPException(
            status_code=_ma_loi_422(),
            detail="Nội dung tin nhắn hoặc hình ảnh không được để trống.",
        )

    lich_su_gan_nhat = kho.lay_tin_nhan(gioi_han=16)
    if hinh_anh_bytes is not None:
        van_ban_luu = (
            f"[Đã gửi kèm 1 hình ảnh]\n{noi_dung}"
            if noi_dung
            else "[Đã gửi 1 hình ảnh để phân tích]"
        )
    else:
        van_ban_luu = noi_dung

    tin_nguoi_dung = kho.luu_tin_nhan("nguoi_dung", van_ban_luu)

    cai_dat = lay_cai_dat()
    noi_dung_tra_loi, co_thay_doi, hanh_dong_da_ghi = xu_ly_tro_chuyen_ai(
        kho=kho,
        noi_dung_moi=noi_dung,
        lich_su_gan_nhat=lich_su_gan_nhat,
        cai_dat=cai_dat,
        hinh_anh_bytes=hinh_anh_bytes,
        loai_mime_anh=loai_mime,
    )
    tin_tro_ly = kho.luu_tin_nhan(
        "tro_ly",
        noi_dung_tra_loi,
        du_lieu_kem=hanh_dong_da_ghi or None,
    )

    return TroChuyenPhanHoi(
        tin_nhan_nguoi_dung=tin_nguoi_dung,
        tin_nhan_tro_ly=tin_tro_ly,
        cap_nhat_du_lieu=co_thay_doi,
    )
