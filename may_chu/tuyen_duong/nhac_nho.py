"""Tuyến đường CRUD quản lý nhắc nhở thông minh."""

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import chuan_hoa_gio_vn, gio_hien_tai_vn, lay_cai_dat
from may_chu.dich_vu.lap_lich import thuc_hien_quet_nhac_nho
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import (
    NhacNhoCapNhat,
    NhacNhoPhanHoi,
    NhacNhoTao,
    TrangThaiNhacNho,
)

router = APIRouter(
    prefix="/api/nhac-nho",
    tags=["Nhắc nhở"],
    dependencies=[Depends(yeu_cau_xac_thuc)],
)


@router.get("", response_model=list[NhacNhoPhanHoi])
def danh_sach_nhac_nho(
    trang_thai: Optional[TrangThaiNhacNho] = None,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Liệt kê tất cả nhắc nhở (tùy chọn lọc theo trạng thái)."""
    return kho.lay_nhac_nho(trang_thai=trang_thai)


@router.post("", response_model=NhacNhoPhanHoi, status_code=status.HTTP_201_CREATED)
def tao_nhac_nho_moi(
    du_lieu: NhacNhoTao,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Tạo một lịch nhắc mới."""
    cong_viec = du_lieu.cong_viec.strip()
    if not cong_viec:
        raise HTTPException(
            status_code=getattr(
                status, "HTTP_422_UNPROCESSABLE_CONTENT", status.HTTP_422_UNPROCESSABLE_ENTITY
            ),
            detail="Nội dung công việc cần nhắc không được để trống.",
        )

    return kho.tao_nhac_nho(
        cong_viec=cong_viec,
        thoi_gian_nhac=du_lieu.thoi_gian_nhac,
        quy_tac_lap=du_lieu.quy_tac_lap,
    )


@router.post("/kiem-tra-den-han")
def kiem_tra_nhac_nho_den_han(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Kiểm tra nhắc nhở đến hạn khi người dùng đang mở ứng dụng (chạy trên cả local & Vercel)."""
    return thuc_hien_quet_nhac_nho(kho=kho, cai_dat=lay_cai_dat())


@router.patch("/{ma}", response_model=NhacNhoPhanHoi)
def cap_nhat_trang_thai_nhac_nho(
    ma: int,
    du_lieu: NhacNhoCapNhat,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Cập nhật trạng thái nhắc nhở: hoàn thành, hoãn 15 phút hoặc kích hoạt lại."""
    if du_lieu.hanh_dong == "hoan":
        hien_tai = kho.lay_nhac_nho_theo_ma(ma)
        if hien_tai is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy nhắc nhở.",
            )
        moc_goc = max(chuan_hoa_gio_vn(hien_tai["thoi_gian_nhac"]), gio_hien_tai_vn())
        thoi_gian_moi = moc_goc + timedelta(minutes=du_lieu.so_phut_hoan)
        ket_qua = kho.cap_nhat_nhac_nho(
            ma=ma,
            trang_thai="cho_nhac",
            thoi_gian_nhac=thoi_gian_moi,
        )
    elif du_lieu.hanh_dong == "sua_gio":
        if du_lieu.thoi_gian_nhac_moi is None:
            raise HTTPException(
                status_code=getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422),
                detail="Vui lòng cung cấp thời gian nhắc mới.",
            )
        cong_viec_moi = du_lieu.cong_viec_moi.strip() if du_lieu.cong_viec_moi else None
        ket_qua = kho.cap_nhat_nhac_nho(
            ma=ma,
            trang_thai="cho_nhac",
            thoi_gian_nhac=du_lieu.thoi_gian_nhac_moi,
            cong_viec=cong_viec_moi or None,
        )
    else:
        ket_qua = kho.cap_nhat_nhac_nho(ma=ma, trang_thai=du_lieu.hanh_dong)

    if ket_qua is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy nhắc nhở.",
        )
    return ket_qua


@router.delete("/{ma}")
def xoa_nhac_nho_theo_ma(
    ma: int,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Xóa một lịch nhắc theo mã."""
    if not kho.xoa_nhac_nho(ma):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy nhắc nhở để xóa.",
        )
    return {"da_xoa": True, "ma": ma}
