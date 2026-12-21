"""Tuyến đường CRUD và thống kê chi tiêu cá nhân."""

import re
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import ngay_hom_nay_vn
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import (
    CapNhatChiTieuYeuCau,
    CapNhatNganSachYeuCau,
    ChiTieuPhanHoi,
    NganSachPhanHoi,
    TaoChiTieuYeuCau,
    ThongKeChiTieuPhanHoi,
    chuan_hoa_danh_muc_chi_tieu,
)

router = APIRouter(
    prefix="/api/chi-tieu",
    tags=["Chi tiêu"],
    dependencies=[Depends(yeu_cau_xac_thuc)],
)

_MAU_THANG_NAM = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _kiem_tra_thang_nam(thang: Optional[str]) -> Optional[str]:
    if thang is None:
        return None
    sach = thang.strip()
    if not _MAU_THANG_NAM.match(sach):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Tham số tháng phải đúng định dạng YYYY-MM.",
        )
    return sach


@router.get("", response_model=list[ChiTieuPhanHoi])
def danh_sach_chi_tieu(
    ngay: Optional[date] = Query(default=None),
    thang: Optional[str] = Query(default=None),
    danh_muc: Optional[str] = Query(default=None),
    gioi_han: int = Query(default=50, ge=1, le=500),
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Liệt kê các khoản chi theo ngày, tháng hoặc danh mục."""
    thang_hop_le = _kiem_tra_thang_nam(thang)
    danh_muc_loc = chuan_hoa_danh_muc_chi_tieu(danh_muc) if danh_muc else None
    return kho.liet_ke_chi_tieu(
        ngay=ngay,
        thang=thang_hop_le,
        danh_muc=danh_muc_loc,
        gioi_han=gioi_han,
    )


@router.post("", response_model=ChiTieuPhanHoi, status_code=status.HTTP_201_CREATED)
def tao_khoan_chi_tieu(
    du_lieu: TaoChiTieuYeuCau,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Ghi nhận một khoản chi tiêu mới."""
    ngay_chi = du_lieu.ngay_chi or ngay_hom_nay_vn()
    return kho.tao_chi_tieu(
        so_tien=du_lieu.so_tien,
        danh_muc=du_lieu.danh_muc,
        mo_ta=du_lieu.mo_ta.strip(),
        ngay_chi=ngay_chi,
    )


@router.get("/thong-ke", response_model=ThongKeChiTieuPhanHoi)
def thong_ke_chi_tieu(
    thang: Optional[str] = Query(default=None),
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Lấy tổng hợp chi tiêu hôm nay, tháng này, hạn mức và phân bổ theo danh mục."""
    hom_nay = ngay_hom_nay_vn()
    thang_hop_le = _kiem_tra_thang_nam(thang) or hom_nay.strftime("%Y-%m")
    return kho.thong_ke_chi_tieu_thang(thang_nam=thang_hop_le, ngay_hom_nay=hom_nay)


@router.put("/ngan-sach", response_model=NganSachPhanHoi)
def cap_nhat_ngan_sach_thang(
    du_lieu: CapNhatNganSachYeuCau,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Cập nhật hạn mức chi tiêu tháng (mặc định tháng hiện tại theo giờ Việt Nam)."""
    thang_nam = _kiem_tra_thang_nam(du_lieu.thang_nam) or ngay_hom_nay_vn().strftime("%Y-%m")
    return kho.cap_nhat_ngan_sach(
        thang_nam=thang_nam,
        han_muc_thang=du_lieu.han_muc_thang,
    )


@router.patch("/{ma}", response_model=ChiTieuPhanHoi)
def sua_chi_tieu(
    ma: int,
    du_lieu: CapNhatChiTieuYeuCau,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Chỉnh sửa thông tin một khoản chi tiêu."""
    cap_nhat: dict[str, object] = {}
    if du_lieu.so_tien is not None:
        cap_nhat["so_tien"] = du_lieu.so_tien
    if du_lieu.danh_muc is not None:
        cap_nhat["danh_muc"] = du_lieu.danh_muc
    if du_lieu.mo_ta is not None:
        cap_nhat["mo_ta"] = du_lieu.mo_ta.strip()
    if du_lieu.ngay_chi is not None:
        cap_nhat["ngay_chi"] = du_lieu.ngay_chi

    ket_qua = kho.cap_nhat_chi_tieu(ma, cap_nhat)
    if ket_qua is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy khoản chi tiêu cần sửa.",
        )
    return ket_qua


@router.delete("/{ma}", status_code=status.HTTP_200_OK)
def xoa_khoan_chi_tieu(
    ma: int,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Xóa một khoản chi tiêu theo mã."""
    da_xoa = kho.xoa_chi_tieu(ma)
    if not da_xoa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy khoản chi tiêu để xóa.",
        )
    return {"da_xoa": True, "ma": ma}
