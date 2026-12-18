"""Dịch vụ quét nhắc nhở đến hạn, tạo lịch lặp và tổng kết cuối ngày (Giai đoạn 4)."""

import calendar
from datetime import datetime, timedelta
from typing import Any, Callable, Optional

from may_chu.cau_hinh import (
    CaiDatHeThong,
    chuan_hoa_gio_vn,
    gio_hien_tai_vn,
    ngay_hom_nay_vn,
)
from may_chu.dich_vu.gui_thong_bao import gui_web_push_hang_loat
from may_chu.dich_vu.ke_hoach_helper import chuan_hoa_ngay_muc_tieu
from may_chu.dich_vu.xu_ly_ai import tao_tong_ket_cuoi_ngay_ai
from may_chu.ket_noi_csdl import KhoDuLieu


def _cong_mot_thang(thoi_diem: datetime) -> datetime:
    thang_moi = thoi_diem.month + 1
    nam_moi = thoi_diem.year + (thang_moi - 1) // 12
    thang_moi = ((thang_moi - 1) % 12) + 1
    ngay_toi_da = calendar.monthrange(nam_moi, thang_moi)[1]
    return thoi_diem.replace(year=nam_moi, month=thang_moi, day=min(thoi_diem.day, ngay_toi_da))


def tinh_thoi_gian_lap_ke_tiep(
    thoi_gian_goc: datetime,
    quy_tac_lap: str,
    moc_hien_tai: datetime,
    ngay_goc_ban_dau: Optional[int] = None,
) -> Optional[datetime]:
    """Tính thời điểm nhắc nhở tiếp theo (> moc_hien_tai) theo quy tắc lặp."""
    if quy_tac_lap not in {"hang_ngay", "hang_tuan", "hang_thang"}:
        return None

    ke_tiep = chuan_hoa_gio_vn(thoi_gian_goc)
    moc = chuan_hoa_gio_vn(moc_hien_tai)
    ngay_mong_muon = ngay_goc_ban_dau or ke_tiep.day

    for _ in range(1000):
        if quy_tac_lap == "hang_ngay":
            ke_tiep = ke_tiep + timedelta(days=1)
        elif quy_tac_lap == "hang_tuan":
            ke_tiep = ke_tiep + timedelta(days=7)
        else:
            ke_tiep = _cong_mot_thang(ke_tiep)
            ngay_toi_da = calendar.monthrange(ke_tiep.year, ke_tiep.month)[1]
            ke_tiep = ke_tiep.replace(day=min(ngay_mong_muon, ngay_toi_da))

        if ke_tiep > moc:
            return ke_tiep

    return ke_tiep


def thuc_hien_quet_nhac_nho(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    webpush_fn: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Quét toàn bộ nhắc nhở đến hạn, đẩy Web Push, cập nhật 'da_gui' và tạo lịch lặp mới."""
    hien_tai = gio_hien_tai_vn()
    den_han = kho.lay_nhac_nho_den_han(hien_tai)

    so_nhac_da_xu_ly = 0
    so_lich_lap_moi = 0
    tong_push_thanh_cong = 0
    tong_xoa_het_han = 0
    danh_sach_den_han: list[dict[str, Any]] = []

    for nn in den_han:
        # Chuyển sang 'da_gui' trước để tránh trùng lặp nếu hai phiên quét chạy sát nhau
        kho.cap_nhat_nhac_nho(ma=nn["ma"], trang_thai="da_gui")
        so_nhac_da_xu_ly += 1
        danh_sach_den_han.append(
            {
                "ma": nn["ma"],
                "cong_viec": nn["cong_viec"],
                "thoi_gian_nhac": chuan_hoa_gio_vn(nn["thoi_gian_nhac"]).isoformat(),
            }
        )

        if nn["quy_tac_lap"] != "khong":
            thoi_gian_moi = tinh_thoi_gian_lap_ke_tiep(
                thoi_gian_goc=nn["thoi_gian_nhac"],
                quy_tac_lap=nn["quy_tac_lap"],
                moc_hien_tai=hien_tai,
            )
            if thoi_gian_moi is not None:
                kho.tao_nhac_nho(
                    cong_viec=nn["cong_viec"],
                    thoi_gian_nhac=thoi_gian_moi,
                    quy_tac_lap=nn["quy_tac_lap"],
                )
                so_lich_lap_moi += 1

        ket_qua_push = gui_web_push_hang_loat(
            kho=kho,
            tieu_de="Vợ yêu nhắc anh",
            noi_dung=nn["cong_viec"],
            public_key=cai_dat.vapid_public_key,
            private_key=cai_dat.vapid_private_key,
            email=cai_dat.vapid_email,
            ma_nhac_nho=nn["ma"],
            url="/",
            webpush_fn=webpush_fn,
        )
        tong_push_thanh_cong += ket_qua_push["da_gui"]
        tong_xoa_het_han += ket_qua_push["da_xoa_het_han"]

    return {
        "trang_thai": "ok",
        "thoi_gian_vn": hien_tai.isoformat(),
        "so_nhac_nho_den_han": so_nhac_da_xu_ly,
        "so_lich_lap_tao_moi": so_lich_lap_moi,
        "tong_push_da_gui": tong_push_thanh_cong,
        "da_xoa_thiet_bi_het_han": tong_xoa_het_han,
        "danh_sach_den_han": danh_sach_den_han,
    }


def thuc_hien_tong_ket_ngay(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    client_factory: Optional[Callable[[str], Any]] = None,
    webpush_fn: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Gom dữ liệu ngày hôm nay, nhờ AI tổng kết, lưu vào tin_nhan và đẩy Web Push."""
    hom_nay = ngay_hom_nay_vn()
    ds_thoi_quen = kho.lay_thoi_quen(ngay_kiem_tra=hom_nay, chi_dang_hoat_dong=True)
    ds_nhac_nho = kho.lay_nhac_nho()

    thoi_quen_hoan_thanh = [
        f"{tq['ten_thoi_quen']} (chuỗi {tq['chuoi_hien_tai']} ngày)"
        for tq in ds_thoi_quen
        if tq["da_hoan_thanh_hom_nay"]
    ]
    thoi_quen_chua_xong = [
        tq["ten_thoi_quen"] for tq in ds_thoi_quen if not tq["da_hoan_thanh_hom_nay"]
    ]

    nhac_nho_da_xong = []
    nhac_nho_con_lai = []
    for nn in ds_nhac_nho:
        ngay_nhac = chuan_hoa_gio_vn(nn["thoi_gian_nhac"]).date()
        if nn["trang_thai"] == "da_xong" and ngay_nhac == hom_nay:
            nhac_nho_da_xong.append(nn["cong_viec"])
        elif nn["trang_thai"] in ("cho_nhac", "da_gui", "hoan") and ngay_nhac <= hom_nay:
            nhac_nho_con_lai.append(nn["cong_viec"])

    ds_kh_ngay = kho.lay_ke_hoach(loai_ke_hoach="ngay", ngay_muc_tieu=hom_nay)
    ds_kh_tuan = kho.lay_ke_hoach(
        loai_ke_hoach="tuan",
        ngay_muc_tieu=chuan_hoa_ngay_muc_tieu("tuan", hom_nay),
        trang_thai="chua_xong",
    )
    ds_kh_thang = kho.lay_ke_hoach(
        loai_ke_hoach="thang",
        ngay_muc_tieu=chuan_hoa_ngay_muc_tieu("thang", hom_nay),
        trang_thai="chua_xong",
    )

    du_lieu_ngay = {
        "ngay": hom_nay.strftime("%d/%m/%Y"),
        "thoi_quen_hoan_thanh": thoi_quen_hoan_thanh,
        "thoi_quen_chua_xong": thoi_quen_chua_xong,
        "nhac_nho_da_xong": nhac_nho_da_xong,
        "nhac_nho_con_lai": nhac_nho_con_lai,
        "ke_hoach_ngay_xong": [kh["tieu_de"] for kh in ds_kh_ngay if kh["da_hoan_thanh"]],
        "ke_hoach_ngay_chua_xong": [
            kh["tieu_de"] for kh in ds_kh_ngay if not kh["da_hoan_thanh"]
        ],
        "ke_hoach_tuan_chua_xong": [kh["tieu_de"] for kh in ds_kh_tuan],
        "ke_hoach_thang_chua_xong": [kh["tieu_de"] for kh in ds_kh_thang],
    }

    noi_dung_tong_ket = tao_tong_ket_cuoi_ngay_ai(
        du_lieu_ngay=du_lieu_ngay,
        cai_dat=cai_dat,
        client_factory=client_factory,
    )
    tin_nhan = kho.luu_tin_nhan("tro_ly", noi_dung_tong_ket)

    tom_tat_ngan = (
        noi_dung_tong_ket
        if len(noi_dung_tong_ket) <= 180
        else noi_dung_tong_ket[:177] + "..."
    )
    ket_qua_push = gui_web_push_hang_loat(
        kho=kho,
        tieu_de="Tổng kết cuối ngày từ Vợ yêu",
        noi_dung=tom_tat_ngan,
        public_key=cai_dat.vapid_public_key,
        private_key=cai_dat.vapid_private_key,
        email=cai_dat.vapid_email,
        ma_nhac_nho=None,
        url="/",
        webpush_fn=webpush_fn,
    )

    return {
        "trang_thai": "ok",
        "ngay": hom_nay.isoformat(),
        "ma_tin_nhan": tin_nhan["ma"],
        "noi_dung_tong_ket": noi_dung_tong_ket,
        "ket_qua_push": ket_qua_push,
    }


def thuc_hien_nhac_thoi_quen_chua_xong(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    webpush_fn: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Nhắc khéo lúc 21:00 VN nếu vẫn còn thói quen đang theo dõi chưa check-in hôm nay."""
    hom_nay = ngay_hom_nay_vn()
    ds_thoi_quen = kho.lay_thoi_quen(ngay_kiem_tra=hom_nay, chi_dang_hoat_dong=True)
    chua_xong = [tq for tq in ds_thoi_quen if not tq.get("da_hoan_thanh_hom_nay")]
    if not chua_xong:
        return {
            "trang_thai": "bo_qua",
            "ly_do": "da_hoan_thanh_het",
            "ngay": hom_nay.isoformat(),
        }

    if kho.da_gui_nhac_thoi_quen_hom_nay(hom_nay):
        return {
            "trang_thai": "bo_qua",
            "ly_do": "da_nhac_hom_nay",
            "ngay": hom_nay.isoformat(),
        }

    chua_xong_sap_xep = sorted(
        chua_xong,
        key=lambda tq: (-int(tq.get("chuoi_hien_tai") or 0), int(tq.get("ma") or 0)),
    )
    mo_ta_tq = [
        f"{tq['ten_thoi_quen']} (đang giữ chuỗi {tq['chuoi_hien_tai']} ngày)"
        if int(tq.get("chuoi_hien_tai") or 0) > 0
        else str(tq["ten_thoi_quen"])
        for tq in chua_xong_sap_xep[:5]
    ]
    if len(chua_xong_sap_xep) == 1:
        noi_dung = (
            f"Anh ơi, 21:00 rồi nè! Hôm nay mình vẫn chưa check-in {mo_ta_tq[0]}. "
            "Tranh thủ ít phút hoàn thành để giữ nhịp trước khi hết ngày nhé anh ❤️"
        )
    else:
        noi_dung = (
            f"Anh ơi, 21:00 rồi nè! Hôm nay mình vẫn còn {len(chua_xong_sap_xep)} thói quen chưa check-in: "
            f"{', '.join(mo_ta_tq)}. Tranh thủ hoàn thành trước khi hết ngày nhé anh ❤️"
        )

    tin_nhan = kho.luu_tin_nhan(
        "tro_ly",
        noi_dung,
        du_lieu_kem=[{"loai": "nhac_thoi_quen_21h", "ngay": hom_nay.isoformat()}],
    )
    tom_tat_push = noi_dung if len(noi_dung) <= 180 else noi_dung[:177] + "..."
    ket_qua_push = gui_web_push_hang_loat(
        kho=kho,
        tieu_de="Vợ yêu nhắc thói quen 21:00",
        noi_dung=tom_tat_push,
        public_key=cai_dat.vapid_public_key,
        private_key=cai_dat.vapid_private_key,
        email=cai_dat.vapid_email,
        ma_nhac_nho=None,
        url="/?tab=thoi-quen",
        webpush_fn=webpush_fn,
    )
    return {
        "trang_thai": "da_nhac",
        "ngay": hom_nay.isoformat(),
        "ma_tin_nhan": tin_nhan["ma"],
        "so_thoi_quen_chua_xong": len(chua_xong_sap_xep),
        "noi_dung": noi_dung,
        "ket_qua_push": ket_qua_push,
    }
