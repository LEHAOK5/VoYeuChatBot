"""Tuyến đường CRUD quản lý kế hoạch cá nhân theo ngày, tuần và tháng."""

from datetime import date, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import ngay_hom_nay_vn
from may_chu.dich_vu.ke_hoach_helper import (
    chuan_hoa_ngay_muc_tieu,
    tinh_tien_do_ke_hoach,
)
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import (
    KeHoachCapNhat,
    KeHoachDanhSachPhanHoi,
    KeHoachPhanHoi,
    KeHoachTao,
    LoaiKeHoach,
)

router = APIRouter(
    prefix="/api/ke-hoach",
    tags=["Kế hoạch"],
    dependencies=[Depends(yeu_cau_xac_thuc)],
)


@router.get("", response_model=KeHoachDanhSachPhanHoi)
def danh_sach_ke_hoach(
    loai_ke_hoach: LoaiKeHoach = Query(default="ngay"),
    ngay_muc_tieu: Optional[date] = Query(default=None),
    trang_thai: Literal["tat_ca", "chua_xong", "da_xong"] = Query(default="tat_ca"),
    chi_ky_hien_tai: bool = Query(default=False),
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Lấy danh sách kế hoạch theo loại (ngày/tuần/tháng) kèm thống kê tiến độ."""
    hom_nay = ngay_hom_nay_vn()
    ngay_ky_hien_tai = chuan_hoa_ngay_muc_tieu(loai_ke_hoach, hom_nay)
    ngay_loc = (
        chuan_hoa_ngay_muc_tieu(loai_ke_hoach, ngay_muc_tieu)
        if ngay_muc_tieu is not None
        else (ngay_ky_hien_tai if chi_ky_hien_tai else None)
    )
    trang_thai_db = None if trang_thai == "tat_ca" else trang_thai
    danh_sach = kho.lay_ke_hoach(
        loai_ke_hoach=loai_ke_hoach,
        ngay_muc_tieu=ngay_loc,
        trang_thai=trang_thai_db,
    )
    if ngay_loc is None:
        danh_sach = [
            item
            for item in danh_sach
            if item["ngay_muc_tieu"] >= ngay_ky_hien_tai or not item["da_hoan_thanh"]
        ]

    ngay_bao_cao = ngay_loc or ngay_ky_hien_tai
    return {
        "loai_ke_hoach": loai_ke_hoach,
        "ngay_muc_tieu": ngay_bao_cao,
        "tien_do": tinh_tien_do_ke_hoach(danh_sach),
        "danh_sach": danh_sach,
    }


@router.post("", response_model=KeHoachPhanHoi, status_code=status.HTTP_201_CREATED)
def tao_ke_hoach_moi(
    du_lieu: KeHoachTao,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Thêm một mục tiêu hoặc công việc vào kế hoạch cá nhân."""
    tieu_de = " ".join(du_lieu.tieu_de.strip().split())
    if not tieu_de:
        raise HTTPException(
            status_code=getattr(
                status, "HTTP_422_UNPROCESSABLE_CONTENT", status.HTTP_422_UNPROCESSABLE_ENTITY
            ),
            detail="Tiêu đề kế hoạch không được để trống.",
        )
    mo_ta = du_lieu.mo_ta.strip() if du_lieu.mo_ta else None
    return kho.tao_ke_hoach(
        tieu_de=tieu_de,
        loai_ke_hoach=du_lieu.loai_ke_hoach,
        ngay_muc_tieu=du_lieu.ngay_muc_tieu,
        muc_do_uu_tien=du_lieu.muc_do_uu_tien,
        mo_ta=mo_ta or None,
    )


@router.patch("/{ma}", response_model=KeHoachPhanHoi)
def cap_nhat_ke_hoach(
    ma: int,
    du_lieu: KeHoachCapNhat,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Cập nhật trạng thái, ưu tiên hoặc thao tác nhanh (Làm hôm nay / Dời ngày mai)."""
    hien_co = kho.lay_ke_hoach_theo_ma(ma)
    if hien_co is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy kế hoạch.",
        )

    du_lieu_cap_nhat = du_lieu.model_dump(exclude_unset=True)
    hanh_dong_chuyen = du_lieu_cap_nhat.pop("hanh_dong_chuyen", None)
    hom_nay = ngay_hom_nay_vn()
    if hanh_dong_chuyen == "lam_hom_nay":
        du_lieu_cap_nhat["loai_ke_hoach"] = "ngay"
        du_lieu_cap_nhat["ngay_muc_tieu"] = hom_nay
        du_lieu_cap_nhat.setdefault("da_hoan_thanh", False)
    elif hanh_dong_chuyen == "doi_ngay_mai":
        du_lieu_cap_nhat["loai_ke_hoach"] = "ngay"
        du_lieu_cap_nhat["ngay_muc_tieu"] = hom_nay + timedelta(days=1)
        du_lieu_cap_nhat.setdefault("da_hoan_thanh", False)

    ket_qua = kho.cap_nhat_ke_hoach(ma=ma, du_lieu=du_lieu_cap_nhat)
    if ket_qua is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy kế hoạch.",
        )
    return ket_qua


@router.delete("/{ma}")
def xoa_ke_hoach_theo_ma(
    ma: int,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Xóa một mục kế hoạch theo mã."""
    if not kho.xoa_ke_hoach(ma):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy kế hoạch để xóa.",
        )
    return {"da_xoa": True, "ma": ma}
