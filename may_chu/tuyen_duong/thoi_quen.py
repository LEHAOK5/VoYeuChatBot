"""Tuyến đường quản lý thói quen & check-in hằng ngày."""

from datetime import date
import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import ngay_hom_nay_vn
from may_chu.dich_vu.thong_ke_thoi_quen import (
    tinh_khoang_ngay_thong_ke,
    tinh_thong_ke_thoi_quen,
)
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import (
    ThoiQuenGhiNhan,
    ThoiQuenPhanHoi,
    ThoiQuenTao,
    ThongKeThoiQuenPhanHoi,
)

router = APIRouter(
    prefix="/api/thoi-quen",
    tags=["Thói quen"],
    dependencies=[Depends(yeu_cau_xac_thuc)],
)


@router.get("", response_model=list[ThoiQuenPhanHoi])
def danh_sach_thoi_quen(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Lấy danh sách thói quen đang theo dõi kèm trạng thái hoàn thành hôm nay."""
    return kho.lay_thoi_quen(ngay_kiem_tra=ngay_hom_nay_vn(), chi_dang_hoat_dong=True)


_MAU_THANG_NAM = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


@router.get("/thong-ke", response_model=ThongKeThoiQuenPhanHoi)
def thong_ke_tien_do_thoi_quen(
    pham_vi: Literal["tuan", "thang"] = Query(default="tuan"),
    thang: Optional[str] = Query(default=None),
    ngay_tham_chieu: Optional[date] = Query(default=None),
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Thống kê tỷ lệ hoàn thành thói quen theo tuần (Thứ 2–CN) hoặc tháng (01–cuối tháng)."""
    thang_hop_le: Optional[str] = None
    if thang is not None:
        sach = thang.strip()
        if not _MAU_THANG_NAM.match(sach):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Tham số tháng phải đúng định dạng YYYY-MM.",
            )
        thang_hop_le = sach

    hom_nay = ngay_hom_nay_vn()
    tu_ngay, den_ngay, _ = tinh_khoang_ngay_thong_ke(
        pham_vi, hom_nay, thang=thang_hop_le, ngay_tham_chieu=ngay_tham_chieu
    )
    ds_thoi_quen, ds_nhat_ky = kho.lay_du_lieu_thong_ke_thoi_quen(
        ngay_kiem_tra=hom_nay, tu_ngay=tu_ngay, den_ngay=den_ngay
    )
    return tinh_thong_ke_thoi_quen(
        danh_sach_thoi_quen=ds_thoi_quen,
        danh_sach_nhat_ky=ds_nhat_ky,
        pham_vi=pham_vi,
        ngay_moc=hom_nay,
        thang=thang_hop_le,
        ngay_tham_chieu=ngay_tham_chieu,
    )


@router.post("", response_model=ThoiQuenPhanHoi, status_code=status.HTTP_201_CREATED)
def tao_thoi_quen_moi(
    du_lieu: ThoiQuenTao,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Thêm thói quen mới cần theo dõi."""
    ten = " ".join(du_lieu.ten_thoi_quen.strip().split())
    if not ten:
        raise HTTPException(
            status_code=getattr(
                status, "HTTP_422_UNPROCESSABLE_CONTENT", status.HTTP_422_UNPROCESSABLE_ENTITY
            ),
            detail="Tên thói quen không được để trống.",
        )
    if kho.tim_thoi_quen_trung_ten(ten) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Thói quen '{ten}' đã tồn tại.",
        )
    return kho.tao_thoi_quen(ten_thoi_quen=ten, muc_tieu_ngay=du_lieu.muc_tieu_ngay)


@router.post("/{ma}/ghi-nhan", response_model=ThoiQuenPhanHoi)
def check_in_thoi_quen(
    ma: int,
    du_lieu: ThoiQuenGhiNhan,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Ghi nhận hoàn thành (hoặc hủy check-in) thói quen theo ngày và cập nhật chuỗi."""
    ngay_muc_tieu = du_lieu.ngay_ghi_nhan or ngay_hom_nay_vn()
    ket_qua = kho.ghi_nhan_thoi_quen(
        ma_thoi_quen=ma,
        ngay_ghi_nhan=ngay_muc_tieu,
        da_hoan_thanh=du_lieu.da_hoan_thanh,
        ghi_chu=du_lieu.ghi_chu,
    )
    if ket_qua is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thói quen.",
        )
    return ket_qua


@router.delete("/{ma}")
def xoa_thoi_quen_theo_ma(
    ma: int,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Xóa một thói quen và lịch sử check-in liên quan theo mã."""
    if not kho.xoa_thoi_quen(ma):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thói quen để xóa.",
        )
    return {"da_xoa": True, "ma": ma}
