"""Tuyến đường quản lý vị trí GPS & dự báo thời tiết chủ động."""

from fastapi import APIRouter, Depends, HTTPException, Query

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import gio_hien_tai_vn, lay_cai_dat
from may_chu.dich_vu.lap_lich import thuc_hien_kiem_tra_sap_mua
from may_chu.dich_vu.thoi_tiet import (
    lay_du_lieu_thoi_tiet,
    phan_tich_du_bao_ca_ngay,
    phan_tich_sap_mua,
    tim_ten_tu_toa_do,
    tim_toa_do_dia_diem,
)
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import ViTriCapNhat, ViTriPhanHoi

router = APIRouter(
    prefix="/api/thoi-tiet",
    tags=["Thời tiết"],
    dependencies=[Depends(yeu_cau_xac_thuc)],
)


@router.get("/hien-tai")
def lay_thoi_tiet_hien_tai(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Lấy tọa độ đã lưu cùng dự báo thời tiết hôm nay & 3 giờ tới."""
    vi_tri = kho.lay_cai_dat_vi_tri()
    try:
        du_lieu = lay_du_lieu_thoi_tiet(vi_do=vi_tri["vi_do"], kinh_do=vi_tri["kinh_do"], so_ngay=2)
        hien_tai = gio_hien_tai_vn()
        return {
            "vi_tri": vi_tri,
            "ca_ngay": phan_tich_du_bao_ca_ngay(du_lieu, moc_hien_tai=hien_tai),
            "sap_mua": phan_tich_sap_mua(du_lieu, moc_hien_tai=hien_tai, so_gio_toi=3),
            "loi_ket_noi": None,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "vi_tri": vi_tri,
            "ca_ngay": None,
            "sap_mua": None,
            "loi_ket_noi": str(exc),
        }


@router.post("/vi-tri", response_model=ViTriPhanHoi)
def cap_nhat_vi_tri_nguoi_dung(
    du_lieu: ViTriCapNhat,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Lưu tọa độ GPS hoặc khu vực thành phố và bật/tắt nhắc thời tiết."""
    ten = " ".join(du_lieu.ten_vi_tri.strip().split())
    if not ten or ten.lower() in {"vị trí hiện tại", "vị trí hiện tại (gps)"}:
        ten = tim_ten_tu_toa_do(du_lieu.vi_do, du_lieu.kinh_do)
    return kho.cap_nhat_cai_dat_vi_tri(
        vi_do=du_lieu.vi_do,
        kinh_do=du_lieu.kinh_do,
        ten_vi_tri=ten,
        bat_nhac_thoi_tiet=du_lieu.bat_nhac_thoi_tiet,
    )


@router.get("/tim-dia-diem")
def tra_cuu_toa_do_dia_diem(ten: str = Query(..., min_length=1, max_length=120)):
    """Tìm tọa độ từ tên quận/tỉnh/thành phố khi không tiện bật GPS."""
    ket_qua = tim_toa_do_dia_diem(ten)
    if ket_qua is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy địa điểm phù hợp.")
    return ket_qua


@router.post("/kiem-tra-chu-dong")
def kiem_tra_sap_mua_chu_dong(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Kiểm tra trời sắp mưa trong 1–3 giờ tới khi mở app (chống gửi lặp trong 4 giờ)."""
    try:
        return thuc_hien_kiem_tra_sap_mua(kho=kho, cai_dat=lay_cai_dat())
    except Exception as exc:  # noqa: BLE001
        return {"trang_thai": "bo_qua", "ly_do": str(exc)}
