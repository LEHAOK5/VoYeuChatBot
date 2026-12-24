"""Tuyến đường CRUD và thống kê chi tiêu cá nhân."""

import csv
import io
import re
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import ngay_hom_nay_vn
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import (
    NHAN_DANH_MUC_CHI_TIEU,
    CapNhatChiTieuDinhKyYeuCau,
    CapNhatChiTieuYeuCau,
    CapNhatNganSachYeuCau,
    ChiTieuDinhKyPhanHoi,
    ChiTieuPhanHoi,
    GhiDinhKyThangNayYeuCau,
    NganSachPhanHoi,
    TaoChiTieuDinhKyYeuCau,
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


@router.get("/xuat-csv")
def xuat_csv_chi_tieu(
    thang: Optional[str] = Query(default=None),
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Xuất danh sách chi tiêu của tháng ra file CSV chuẩn UTF-8 BOM cho Microsoft Excel."""
    hom_nay = ngay_hom_nay_vn()
    thang_hop_le = _kiem_tra_thang_nam(thang) or hom_nay.strftime("%Y-%m")
    ds = kho.liet_ke_chi_tieu(thang=thang_hop_le, gioi_han=500)

    bo_dem = io.StringIO()
    bo_dem.write("\ufeff")
    writer = csv.writer(bo_dem)
    writer.writerow(["Mã", "Ngày chi", "Danh mục", "Mô tả", "Số tiền (VNĐ)"])
    for item in ds:
        ten_dm = NHAN_DANH_MUC_CHI_TIEU.get(str(item["danh_muc"]), "Khác")
        writer.writerow(
            [
                item["ma"],
                item["ngay_chi"].strftime("%d/%m/%Y"),
                ten_dm,
                item["mo_ta"],
                item["so_tien"],
            ]
        )

    return Response(
        content=bo_dem.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="chi_tieu_{thang_hop_le}.csv"'
        },
    )


def _gan_co_dinh_ky(ban_ghi: dict, thang_hien_tai: str) -> dict:
    ket_qua = dict(ban_ghi)
    ket_qua["da_ghi_thang_nay"] = ket_qua.get("thang_da_xu_ly") == thang_hien_tai
    return ket_qua


@router.get("/dinh-ky", response_model=list[ChiTieuDinhKyPhanHoi])
def danh_sach_chi_tieu_dinh_ky(
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Liệt kê các khoản chi tiêu định kỳ đang hoạt động."""
    thang_hien_tai = ngay_hom_nay_vn().strftime("%Y-%m")
    ds = kho.liet_ke_chi_tieu_dinh_ky(chi_dang_hoat_dong=True)
    return [_gan_co_dinh_ky(item, thang_hien_tai) for item in ds]


@router.post("/dinh-ky", response_model=ChiTieuDinhKyPhanHoi, status_code=status.HTTP_201_CREATED)
def tao_chi_tieu_dinh_ky(
    du_lieu: TaoChiTieuDinhKyYeuCau,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Tạo một khoản chi tiêu định kỳ hằng tháng."""
    thang_hien_tai = ngay_hom_nay_vn().strftime("%Y-%m")
    ban_ghi = kho.tao_chi_tieu_dinh_ky(
        mo_ta=du_lieu.mo_ta.strip(),
        so_tien=du_lieu.so_tien,
        danh_muc=du_lieu.danh_muc,
        ngay_trong_thang=du_lieu.ngay_trong_thang,
        tu_dong_ghi=du_lieu.tu_dong_ghi,
    )
    return _gan_co_dinh_ky(ban_ghi, thang_hien_tai)


@router.patch("/dinh-ky/{ma}", response_model=ChiTieuDinhKyPhanHoi)
def sua_chi_tieu_dinh_ky(
    ma: int,
    du_lieu: CapNhatChiTieuDinhKyYeuCau,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Chỉnh sửa thông tin khoản chi tiêu định kỳ."""
    cap_nhat: dict[str, object] = {}
    if du_lieu.mo_ta is not None:
        cap_nhat["mo_ta"] = du_lieu.mo_ta.strip()
    if du_lieu.so_tien is not None:
        cap_nhat["so_tien"] = du_lieu.so_tien
    if du_lieu.danh_muc is not None:
        cap_nhat["danh_muc"] = du_lieu.danh_muc
    if du_lieu.ngay_trong_thang is not None:
        cap_nhat["ngay_trong_thang"] = du_lieu.ngay_trong_thang
    if du_lieu.tu_dong_ghi is not None:
        cap_nhat["tu_dong_ghi"] = du_lieu.tu_dong_ghi
    if du_lieu.dang_hoat_dong is not None:
        cap_nhat["dang_hoat_dong"] = du_lieu.dang_hoat_dong

    ket_qua = kho.cap_nhat_chi_tieu_dinh_ky(ma, cap_nhat)
    if ket_qua is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy khoản chi định kỳ cần sửa.",
        )
    thang_hien_tai = ngay_hom_nay_vn().strftime("%Y-%m")
    return _gan_co_dinh_ky(ket_qua, thang_hien_tai)


@router.delete("/dinh-ky/{ma}", status_code=status.HTTP_200_OK)
def xoa_chi_tieu_dinh_ky(
    ma: int,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Xóa một khoản chi tiêu định kỳ."""
    da_xoa = kho.xoa_chi_tieu_dinh_ky(ma)
    if not da_xoa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy khoản chi định kỳ để xóa.",
        )
    return {"da_xoa": True, "ma": ma}


@router.post("/dinh-ky/{ma}/ghi-thang-nay", response_model=ChiTieuPhanHoi)
def ghi_dinh_ky_thang_nay(
    ma: int,
    du_lieu: Optional[GhiDinhKyThangNayYeuCau] = None,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Ghi nhanh 1 chạm khoản định kỳ vào bảng chi_tieu cho hôm nay."""
    dinh_ky = kho.lay_chi_tieu_dinh_ky_theo_ma(ma)
    if dinh_ky is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy khoản chi định kỳ.",
        )
    hom_nay = ngay_hom_nay_vn()
    thang_hien_tai = hom_nay.strftime("%Y-%m")
    ghi_de = bool(du_lieu and du_lieu.ghi_de)
    if dinh_ky.get("thang_da_xu_ly") == thang_hien_tai and not ghi_de:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Khoản '{dinh_ky['mo_ta']}' đã được ghi trong tháng {thang_hien_tai} rồi.",
        )

    so_tien = (
        du_lieu.so_tien_thuc_te
        if du_lieu is not None and du_lieu.so_tien_thuc_te is not None
        else int(dinh_ky["so_tien"])
    )
    chi_moi = kho.tao_chi_tieu(
        so_tien=so_tien,
        danh_muc=str(dinh_ky["danh_muc"]),
        mo_ta=str(dinh_ky["mo_ta"]),
        ngay_chi=hom_nay,
    )
    kho.cap_nhat_chi_tieu_dinh_ky(ma, {"thang_da_xu_ly": thang_hien_tai})
    return chi_moi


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
