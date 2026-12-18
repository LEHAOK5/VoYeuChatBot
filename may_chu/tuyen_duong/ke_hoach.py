"""Tuyến đường CRUD quản lý kế hoạch cá nhân theo ngày, tuần và tháng."""

from datetime import date, time, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import lay_cai_dat, ngay_hom_nay_vn
from may_chu.dich_vu.ke_hoach_helper import (
    chuan_hoa_ngay_muc_tieu,
    tinh_tien_do_ke_hoach,
)
from may_chu.dich_vu.lap_lich import thuc_hien_quet_ke_hoach_thong_minh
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
    gio_bat_dau = du_lieu.gio_bat_dau if du_lieu.loai_ke_hoach == "ngay" else None
    gio_ket_thuc = du_lieu.gio_ket_thuc if du_lieu.loai_ke_hoach == "ngay" else None
    return kho.tao_ke_hoach(
        tieu_de=tieu_de,
        loai_ke_hoach=du_lieu.loai_ke_hoach,
        ngay_muc_tieu=du_lieu.ngay_muc_tieu,
        muc_do_uu_tien=du_lieu.muc_do_uu_tien,
        mo_ta=mo_ta or None,
        gio_bat_dau=gio_bat_dau,
        gio_ket_thuc=gio_ket_thuc,
    )


@router.post("/kiem-tra-thong-minh")
def kiem_tra_ke_hoach_thong_minh(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Quét nhắc mở màn, hỏi thăm hết giờ & nhắc gom theo buổi khi mở ứng dụng."""
    return thuc_hien_quet_ke_hoach_thong_minh(kho=kho, cai_dat=lay_cai_dat())


def _tach_gio_hh_mm(gia_tri: Optional[str]) -> Optional[time]:
    if not gia_tri:
        return None
    parts = str(gia_tri).split(":")
    if len(parts) < 2:
        return None
    return time(int(parts[0]), int(parts[1]))


@router.patch("/{ma}", response_model=KeHoachPhanHoi)
def cap_nhat_ke_hoach(
    ma: int,
    du_lieu: KeHoachCapNhat,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Cập nhật trạng thái, khung giờ, dời khi khác hoặc chuyển nhanh (Làm hôm nay / Dời ngày mai)."""
    du_lieu_cap_nhat = du_lieu.model_dump(exclude_unset=True)
    xoa_khung_gio = bool(du_lieu_cap_nhat.pop("xoa_khung_gio", False))
    hanh_dong_chuyen = du_lieu_cap_nhat.pop("hanh_dong_chuyen", None)

    if "tieu_de" in du_lieu_cap_nhat and du_lieu_cap_nhat["tieu_de"] is not None:
        tieu_de_sach = " ".join(str(du_lieu_cap_nhat["tieu_de"]).strip().split())
        if not tieu_de_sach:
            raise HTTPException(
                status_code=getattr(
                    status, "HTTP_422_UNPROCESSABLE_CONTENT", status.HTTP_422_UNPROCESSABLE_ENTITY
                ),
                detail="Tiêu đề kế hoạch không được để trống.",
            )
        du_lieu_cap_nhat["tieu_de"] = tieu_de_sach

    if xoa_khung_gio:
        du_lieu_cap_nhat["gio_bat_dau"] = None
        du_lieu_cap_nhat["gio_ket_thuc"] = None
        du_lieu_cap_nhat["da_nhac_truoc"] = False
        du_lieu_cap_nhat["da_nhac_ket_thuc"] = False
    elif ("gio_bat_dau" in du_lieu_cap_nhat) ^ ("gio_ket_thuc" in du_lieu_cap_nhat):
        hien_co = kho.lay_ke_hoach_theo_ma(ma)
        if hien_co is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy kế hoạch.",
            )
        bd = (
            du_lieu_cap_nhat["gio_bat_dau"]
            if "gio_bat_dau" in du_lieu_cap_nhat
            else _tach_gio_hh_mm(hien_co.get("gio_bat_dau"))
        )
        kt = (
            du_lieu_cap_nhat["gio_ket_thuc"]
            if "gio_ket_thuc" in du_lieu_cap_nhat
            else _tach_gio_hh_mm(hien_co.get("gio_ket_thuc"))
        )
        if bd is not None and kt is not None and kt <= bd:
            raise HTTPException(
                status_code=getattr(
                    status, "HTTP_422_UNPROCESSABLE_CONTENT", status.HTTP_422_UNPROCESSABLE_ENTITY
                ),
                detail="Giờ kết thúc phải sau giờ bắt đầu.",
            )

    hom_nay = ngay_hom_nay_vn()
    if hanh_dong_chuyen == "lam_hom_nay":
        du_lieu_cap_nhat["loai_ke_hoach"] = "ngay"
        du_lieu_cap_nhat["ngay_muc_tieu"] = hom_nay
        du_lieu_cap_nhat.setdefault("da_hoan_thanh", False)
    elif hanh_dong_chuyen == "doi_ngay_mai":
        du_lieu_cap_nhat["loai_ke_hoach"] = "ngay"
        du_lieu_cap_nhat["ngay_muc_tieu"] = hom_nay + timedelta(days=1)
        du_lieu_cap_nhat.setdefault("da_hoan_thanh", False)

    if any(k in du_lieu_cap_nhat for k in ("ngay_muc_tieu", "gio_bat_dau", "gio_ket_thuc")):
        du_lieu_cap_nhat.setdefault("da_hoan_thanh", False)
        du_lieu_cap_nhat.setdefault("da_nhac_truoc", False)
        du_lieu_cap_nhat.setdefault("da_nhac_ket_thuc", False)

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
