"""Điểm lắp ráp ứng dụng FastAPI chính cho dự án Vợ yêu."""

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles

from may_chu.cau_hinh import (
    MO_TA_DU_AN,
    PHIEN_BAN_GIAO_DIEN,
    TEN_DU_AN,
    THU_MUC_GOC,
    gio_hien_tai_vn,
    lay_cai_dat,
)
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.tuyen_duong import (
    chi_tieu,
    ke_hoach,
    lich_tu_dong,
    nhac_nho,
    thoi_quen,
    thoi_tiet,
    thong_bao,
    tro_chuyen,
    xac_thuc,
)

app = FastAPI(
    title=TEN_DU_AN,
    description=MO_TA_DU_AN,
    version="0.1.0",
)

app.include_router(xac_thuc.router)
app.include_router(tro_chuyen.router)
app.include_router(nhac_nho.router)
app.include_router(thoi_quen.router)
app.include_router(ke_hoach.router)
app.include_router(chi_tieu.router)
app.include_router(thoi_tiet.router)
app.include_router(thong_bao.router)
app.include_router(lich_tu_dong.router)


@app.get("/api/suc-khoe", tags=["Hệ thống"])
def kiem_tra_suc_khoe(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Kiểm tra trạng thái máy chủ, chế độ CSDL và các khóa tích hợp."""
    cai_dat = lay_cai_dat()
    return {
        "trang_thai": "ok",
        "phien_ban": PHIEN_BAN_GIAO_DIEN,
        "ten_du_an": cai_dat.ten_du_an,
        "che_do_csdl": kho.ten_che_do,
        "gio_viet_nam": gio_hien_tai_vn().isoformat(),
        "da_cau_hinh_gemini": bool(cai_dat.gemini_api_key),
        "da_cau_hinh_vapid": bool(cai_dat.vapid_public_key and cai_dat.vapid_private_key),
        "yeu_cau_dang_nhap": True,
        "yeu_cau_pin": bool(cai_dat.ma_pin_ca_nhan),
        "la_cuc_bo": not cai_dat.la_vercel,
    }


_THU_MUC_GIAO_DIEN = THU_MUC_GOC / "giao_dien"
if not lay_cai_dat().la_vercel and _THU_MUC_GIAO_DIEN.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=str(_THU_MUC_GIAO_DIEN), html=True),
        name="giao_dien",
    )
