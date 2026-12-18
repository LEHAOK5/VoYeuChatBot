"""Tuyến đường đăng ký thiết bị Web Push, thử nghiệm & quét cục bộ."""

from fastapi import APIRouter, Depends, HTTPException, status

from may_chu.bao_mat import yeu_cau_xac_thuc
from may_chu.cau_hinh import lay_cai_dat
from may_chu.dich_vu.gui_thong_bao import gui_thong_bao_thu_nghiem, kiem_tra_cau_hinh_vapid
from may_chu.dich_vu.lap_lich import thuc_hien_quet_nhac_nho
from may_chu.ket_noi_csdl import KhoDuLieu, lay_kho_du_lieu
from may_chu.luoc_do import DangKyThietBiThongBao

router = APIRouter(
    prefix="/api/thong-bao",
    tags=["Thông báo"],
    dependencies=[Depends(yeu_cau_xac_thuc)],
)


@router.get("/khoa-cong-khai")
def lay_khoa_cong_khai():
    """Trả về VAPID Public Key để trình duyệt đăng ký PushSubscription."""
    cai_dat = lay_cai_dat()
    return {
        "vapid_public_key": cai_dat.vapid_public_key,
        "da_cau_hinh": kiem_tra_cau_hinh_vapid(
            cai_dat.vapid_public_key,
            cai_dat.vapid_private_key,
            cai_dat.vapid_email,
        ),
    }


@router.post("/dang-ky")
def dang_ky_thiet_bi(
    du_lieu: DangKyThietBiThongBao,
    kho: KhoDuLieu = Depends(lay_kho_du_lieu),
):
    """Lưu thông tin PushSubscription của thiết bị vào CSDL."""
    ban_ghi = kho.luu_thiet_bi_thong_bao(
        dia_chi_push=du_lieu.dia_chi_push,
        khoa_p256dh=du_lieu.khoa_p256dh,
        khoa_auth=du_lieu.khoa_auth,
        ten_thiet_bi=du_lieu.ten_thiet_bi,
    )
    return {"da_luu": True, "ma": ban_ghi["ma"]}


@router.post("/thu-nghiem")
def gui_thu_nghiem(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Gửi thông báo Web Push thử nghiệm tới các thiết bị đã đăng ký."""
    cai_dat = lay_cai_dat()
    return gui_thong_bao_thu_nghiem(
        kho=kho,
        public_key=cai_dat.vapid_public_key,
        private_key=cai_dat.vapid_private_key,
        email=cai_dat.vapid_email,
    )


@router.post("/quet-cuc-bo")
def quet_nhac_nho_cuc_bo(kho: KhoDuLieu = Depends(lay_kho_du_lieu)):
    """Endpoint tiện ích chỉ chạy ở máy cục bộ (not VERCEL) để quét lịch đến hạn khi đang mở app."""
    cai_dat = lay_cai_dat()
    if cai_dat.la_vercel:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Trên Vercel vui lòng dùng /api/lich-tu-dong/quet-nhac-nho kèm CRON_SECRET.",
        )
    return thuc_hien_quet_nhac_nho(kho=kho, cai_dat=cai_dat)
