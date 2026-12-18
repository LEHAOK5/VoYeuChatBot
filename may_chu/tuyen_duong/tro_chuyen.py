"""Tuyến đường trò chuyện & lịch sử tin nhắn."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import lay_cai_dat
from may_chu.dich_vu.xu_ly_ai import xu_ly_tro_chuyen_ai
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import TinNhanPhanHoi, TinNhanTao, TroChuyenPhanHoi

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
    """Lưu tin nhắn người dùng, xử lý AI Function Calling và trả lời."""
    noi_dung = du_lieu.noi_dung.strip()
    if not noi_dung:
        raise HTTPException(
            status_code=getattr(
                status, "HTTP_422_UNPROCESSABLE_CONTENT", status.HTTP_422_UNPROCESSABLE_ENTITY
            ),
            detail="Nội dung tin nhắn không được để trống.",
        )

    lich_su_gan_nhat = kho.lay_tin_nhan(gioi_han=16)
    tin_nguoi_dung = kho.luu_tin_nhan("nguoi_dung", noi_dung)

    cai_dat = lay_cai_dat()
    noi_dung_tra_loi, co_thay_doi = xu_ly_tro_chuyen_ai(
        kho=kho,
        noi_dung_moi=noi_dung,
        lich_su_gan_nhat=lich_su_gan_nhat,
        cai_dat=cai_dat,
    )
    tin_tro_ly = kho.luu_tin_nhan("tro_ly", noi_dung_tra_loi)

    return TroChuyenPhanHoi(
        tin_nhan_nguoi_dung=tin_nguoi_dung,
        tin_nhan_tro_ly=tin_tro_ly,
        cap_nhat_du_lieu=co_thay_doi,
    )
