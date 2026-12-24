"""Dịch vụ quét nhắc nhở đến hạn, tạo lịch lặp và tổng kết cuối ngày (Giai đoạn 4)."""

import calendar
from datetime import date, datetime, time, timedelta
from typing import Any, Callable, Optional

from may_chu.cau_hinh import (
    CaiDatHeThong,
    chuan_hoa_gio_vn,
    gio_hien_tai_vn,
    ngay_hom_nay_vn,
)
from may_chu.dich_vu.gui_thong_bao import gui_web_push_hang_loat
from may_chu.dich_vu.ke_hoach_helper import chuan_hoa_ngay_muc_tieu
from may_chu.dich_vu.thoi_tiet import (
    lay_du_lieu_thoi_tiet,
    phan_tich_du_bao_ca_ngay,
    phan_tich_sap_mua,
    tao_ban_tin_thoi_tiet_sang,
)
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
    danh_dau_cron: bool = False,
) -> dict[str, Any]:
    """Quét toàn bộ nhắc nhở đến hạn, đẩy Web Push, cập nhật 'da_gui' và tạo lịch lặp mới."""
    hien_tai = gio_hien_tai_vn()
    if danh_dau_cron:
        kho.ghi_nhan_nhip_tim_cron()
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

        moc_nhac = chuan_hoa_gio_vn(nn["thoi_gian_nhac"])
        tre_giay = (hien_tai - moc_nhac).total_seconds()
        tieu_de_push = (
            f"Vợ yêu nhắc anh (lịch {moc_nhac.strftime('%H:%M')})"
            if tre_giay > 90
            else "Vợ yêu nhắc anh"
        )

        ket_qua_push = gui_web_push_hang_loat(
            kho=kho,
            tieu_de=tieu_de_push,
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

    ke_hoach_thong_minh = thuc_hien_quet_ke_hoach_thong_minh(
        kho=kho,
        cai_dat=cai_dat,
        webpush_fn=webpush_fn,
    )
    dinh_ky_chi_tieu = xu_ly_chi_tieu_dinh_ky_den_han(
        kho=kho,
        cai_dat=cai_dat,
        webpush_fn=webpush_fn,
    )

    return {
        "trang_thai": "ok",
        "thoi_gian_vn": hien_tai.isoformat(),
        "so_nhac_nho_den_han": so_nhac_da_xu_ly,
        "so_lich_lap_tao_moi": so_lich_lap_moi,
        "tong_push_da_gui": tong_push_thanh_cong,
        "da_xoa_thiet_bi_het_han": tong_xoa_het_han,
        "danh_sach_den_han": danh_sach_den_han,
        "ke_hoach_thong_minh": ke_hoach_thong_minh,
        "chi_tieu_dinh_ky": dinh_ky_chi_tieu,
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

    tk_chi_tieu = kho.thong_ke_chi_tieu_thang(ngay_hom_nay=hom_nay)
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
        "chi_tieu_hom_nay": tk_chi_tieu["tong_hom_nay"],
        "chi_tieu_thang_nay": tk_chi_tieu["tong_thang_nay"],
        "han_muc_thang": tk_chi_tieu["han_muc_thang"],
        "ty_le_ngan_sach": tk_chi_tieu["ty_le_phan_tram"],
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


def _luu_tin_va_push_chu_dong(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    tieu_de_push: str,
    noi_dung_chat: str,
    du_lieu_kem: list[dict[str, Any]],
    url: str = "/?tab=tro-chuyen",
    webpush_fn: Optional[Callable[..., Any]] = None,
    ma_ke_hoach: Optional[int] = None,
    loai_thong_bao: Optional[str] = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    tin_nhan = kho.luu_tin_nhan("tro_ly", noi_dung_chat, du_lieu_kem=du_lieu_kem)
    tom_tat = noi_dung_chat if len(noi_dung_chat) <= 180 else noi_dung_chat[:177] + "..."
    ket_qua_push = gui_web_push_hang_loat(
        kho=kho,
        tieu_de=tieu_de_push,
        noi_dung=tom_tat,
        public_key=cai_dat.vapid_public_key,
        private_key=cai_dat.vapid_private_key,
        email=cai_dat.vapid_email,
        ma_nhac_nho=None,
        url=url,
        webpush_fn=webpush_fn,
        ma_ke_hoach=ma_ke_hoach,
        loai_thong_bao=loai_thong_bao,
    )
    return tin_nhan, ket_qua_push


def thuc_hien_nhac_thoi_tiet_sang(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    webpush_fn: Optional[Callable[..., Any]] = None,
    http_get: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Lúc 06:00 sáng mỗi ngày: lấy dự báo cả ngày tại vị trí người dùng, gửi khung chat & đẩy Web Push."""
    vi_tri = kho.lay_cai_dat_vi_tri()
    if not vi_tri.get("bat_nhac_thoi_tiet", True):
        return {"trang_thai": "bo_qua", "ly_do": "da_tat_nhac_thoi_tiet"}

    hien_tai = gio_hien_tai_vn()
    hom_nay_iso = hien_tai.date().isoformat()
    gan_nhat = kho.lay_du_lieu_kem_gan_nhat("thoi_tiet_sang")
    if gan_nhat and gan_nhat.get("ngay") == hom_nay_iso:
        return {"trang_thai": "bo_qua", "ly_do": "da_gui_hom_nay", "ngay": hom_nay_iso}

    du_lieu = lay_du_lieu_thoi_tiet(
        vi_do=vi_tri["vi_do"],
        kinh_do=vi_tri["kinh_do"],
        so_ngay=1,
        http_get=http_get,
    )
    phan_tich = phan_tich_du_bao_ca_ngay(du_lieu, moc_hien_tai=hien_tai)
    tieu_de_push, noi_dung_chat = tao_ban_tin_thoi_tiet_sang(vi_tri["ten_vi_tri"], phan_tich)

    tin_nhan, ket_qua_push = _luu_tin_va_push_chu_dong(
        kho=kho,
        cai_dat=cai_dat,
        tieu_de_push=tieu_de_push,
        noi_dung_chat=noi_dung_chat,
        du_lieu_kem=[
            {
                "loai": "thoi_tiet_sang",
                "ngay": hom_nay_iso,
                "ten_vi_tri": vi_tri["ten_vi_tri"],
                "chieu_nay_co_mua": phan_tich["chieu_nay_co_mua"],
            }
        ],
        url="/?tab=tro-chuyen",
        webpush_fn=webpush_fn,
    )
    dinh_ky_chi_tieu = xu_ly_chi_tieu_dinh_ky_den_han(
        kho=kho,
        cai_dat=cai_dat,
        webpush_fn=webpush_fn,
    )
    return {
        "trang_thai": "da_gui",
        "ngay": hom_nay_iso,
        "ma_tin_nhan": tin_nhan["ma"],
        "noi_dung": noi_dung_chat,
        "phan_tich": phan_tich,
        "ket_qua_push": ket_qua_push,
        "chi_tieu_dinh_ky": dinh_ky_chi_tieu,
    }


def xu_ly_chi_tieu_dinh_ky_den_han(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    webpush_fn: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Quét chi tiêu định kỳ đến kỳ trong tháng (chống đúp theo thang_da_xu_ly)."""
    hien_tai = gio_hien_tai_vn()
    hom_nay = hien_tai.date()
    thang_hien_tai = hom_nay.strftime("%Y-%m")
    ngay_cuoi_thang = calendar.monthrange(hom_nay.year, hom_nay.month)[1]

    ds_dinh_ky = kho.liet_ke_chi_tieu_dinh_ky(chi_dang_hoat_dong=True)
    so_tu_dong_ghi = 0
    so_nhac_xac_nhan = 0

    for dk in ds_dinh_ky:
        if dk.get("thang_da_xu_ly") == thang_hien_tai:
            continue
        ngay_ky = min(int(dk["ngay_trong_thang"]), ngay_cuoi_thang)
        if hom_nay.day < ngay_ky:
            continue

        # Đánh dấu trước để chống trùng tuyệt đối giữa các lần cron
        kho.cap_nhat_chi_tieu_dinh_ky(dk["ma"], {"thang_da_xu_ly": thang_hien_tai})

        if dk.get("tu_dong_ghi"):
            chi_moi = kho.tao_chi_tieu(
                so_tien=int(dk["so_tien"]),
                danh_muc=str(dk["danh_muc"]),
                mo_ta=str(dk["mo_ta"]),
                ngay_chi=hom_nay,
            )
            so_tu_dong_ghi += 1
            noi_dung = (
                f"Hôm nay đến kỳ chi định kỳ, em đã tự động ghi khoản "
                f"\"{dk['mo_ta']}\" ({int(dk['so_tien']):,}đ) vào sổ chi tiêu giúp anh rồi nha."
            )
            _luu_tin_va_push_chu_dong(
                kho=kho,
                cai_dat=cai_dat,
                tieu_de_push=f"Đã tự ghi chi định kỳ: {dk['mo_ta']}",
                noi_dung_chat=noi_dung,
                du_lieu_kem=[
                    {
                        "loai": "chi_tieu",
                        "ma": chi_moi["ma"],
                        "so_tien": chi_moi["so_tien"],
                        "danh_muc": chi_moi["danh_muc"],
                        "mo_ta": chi_moi["mo_ta"],
                        "ngay_chi": chi_moi["ngay_chi"].isoformat(),
                    }
                ],
                url="/?tab=thong-ke",
                webpush_fn=webpush_fn,
            )
        else:
            so_nhac_xac_nhan += 1
            noi_dung = (
                f"Hôm nay đến kỳ đóng \"{dk['mo_ta']}\" ({int(dk['so_tien']):,}đ) rồi anh nhé, "
                "anh đóng xong báo em ghi nhận nha!"
            )
            _luu_tin_va_push_chu_dong(
                kho=kho,
                cai_dat=cai_dat,
                tieu_de_push=f"Đến kỳ chi: {dk['mo_ta']}",
                noi_dung_chat=noi_dung,
                du_lieu_kem=[
                    {
                        "loai": "chi_tieu_dinh_ky",
                        "ma": dk["ma"],
                        "mo_ta": dk["mo_ta"],
                        "so_tien": int(dk["so_tien"]),
                        "ngay_trong_thang": int(dk["ngay_trong_thang"]),
                    }
                ],
                url="/?tab=thong-ke",
                webpush_fn=webpush_fn,
            )

    return {
        "thang": thang_hien_tai,
        "so_tu_dong_ghi": so_tu_dong_ghi,
        "so_nhac_xac_nhan": so_nhac_xac_nhan,
    }


def thuc_hien_kiem_tra_sap_mua(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    webpush_fn: Optional[Callable[..., Any]] = None,
    http_get: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Kiểm tra dự báo 1–3 giờ tới; nếu trời sắp mưa thì nhắc khéo (tối đa 1 lần mỗi 4 tiếng)."""
    vi_tri = kho.lay_cai_dat_vi_tri()
    if not vi_tri.get("bat_nhac_thoi_tiet", True):
        return {"trang_thai": "bo_qua", "ly_do": "da_tat_nhac_thoi_tiet"}

    hien_tai = gio_hien_tai_vn()
    gan_nhat = kho.lay_du_lieu_kem_gan_nhat("canh_bao_sap_mua")
    if gan_nhat and gan_nhat.get("thoi_gian_tao") is not None:
        moc_cu = chuan_hoa_gio_vn(gan_nhat["thoi_gian_tao"])
        if hien_tai - moc_cu < timedelta(hours=4):
            return {"trang_thai": "bo_qua", "ly_do": "moi_canh_bao_gan_day"}

    du_lieu = lay_du_lieu_thoi_tiet(
        vi_do=vi_tri["vi_do"],
        kinh_do=vi_tri["kinh_do"],
        so_ngay=2,
        http_get=http_get,
    )
    sap_mua = phan_tich_sap_mua(du_lieu, moc_hien_tai=hien_tai, so_gio_toi=3)
    if not sap_mua.get("sap_mua"):
        return {"trang_thai": "bo_qua", "ly_do": "troi_khong_mua", "chi_tiet": sap_mua}

    gio_bat_dau = sap_mua.get("gio_bat_dau") or "sắp tới"
    xs = sap_mua.get("xac_suat_cao_nhat") or 0
    noi_dung_chat = (
        f"Anh ơi, tầm {gio_bat_dau} ở {vi_tri['ten_vi_tri']} trời sắp có mưa (~{xs}%) đó! "
        "Nếu đang chuẩn bị ra ngoài hoặc có phơi đồ thì anh nhớ mang áo mưa / thu vào nha ☔❤️"
    )
    tin_nhan, ket_qua_push = _luu_tin_va_push_chu_dong(
        kho=kho,
        cai_dat=cai_dat,
        tieu_de_push=f"Trời sắp mưa lúc {gio_bat_dau}",
        noi_dung_chat=noi_dung_chat,
        du_lieu_kem=[
            {
                "loai": "canh_bao_sap_mua",
                "gio": gio_bat_dau,
                "ten_vi_tri": vi_tri["ten_vi_tri"],
            }
        ],
        url="/?tab=tro-chuyen",
        webpush_fn=webpush_fn,
    )
    return {
        "trang_thai": "da_nhac",
        "ma_tin_nhan": tin_nhan["ma"],
        "gio_bat_dau": gio_bat_dau,
        "noi_dung": noi_dung_chat,
        "ket_qua_push": ket_qua_push,
    }


def _ghep_ngay_gio_vn(ngay_val: date, gio_str: Optional[str]) -> Optional[datetime]:
    if not gio_str or ":" not in str(gio_str):
        return None
    try:
        parts = str(gio_str).strip().split(":")
        gio_obj = time(int(parts[0]), int(parts[1]))
        return chuan_hoa_gio_vn(datetime.combine(ngay_val, gio_obj))
    except (ValueError, TypeError):
        return None


def _noi_ten_muc_tieu(cac_ten: list[str]) -> str:
    if not cac_ten:
        return ""
    if len(cac_ten) == 1:
        return cac_ten[0]
    if len(cac_ten) == 2:
        return f"{cac_ten[0]} và {cac_ten[1]}"
    return ", ".join(cac_ten[:-1]) + f" và {cac_ten[-1]}"


def thuc_hien_quet_ke_hoach_theo_gio(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    webpush_fn: Optional[Callable[..., Any]] = None,
    phut_nhac_truoc: int = 5,
) -> dict[str, Any]:
    """Quét kế hoạch có khung giờ: nhắc mở màn trước 5–10 phút & hỏi thăm khi hết giờ."""
    hien_tai = gio_hien_tai_vn()
    hom_nay = hien_tai.date()
    ds = kho.lay_ke_hoach(
        loai_ke_hoach="ngay",
        ngay_muc_tieu=hom_nay,
        trang_thai="chua_xong",
    )

    so_mo_man = 0
    so_hoi_tham = 0
    for kh in ds:
        bat_dau_dt = _ghep_ngay_gio_vn(hom_nay, kh.get("gio_bat_dau"))
        ket_thuc_dt = _ghep_ngay_gio_vn(hom_nay, kh.get("gio_ket_thuc"))

        # 1. Nhắc mở màn trước giờ bắt đầu (mặc định cửa sổ 1–10 phút; thực tế ưu tiên mốc 5 phút khi cron/app chạy)
        if bat_dau_dt is not None and not kh.get("da_nhac_truoc"):
            con_lai_giay = (bat_dau_dt - hien_tai).total_seconds()
            gioi_han_giay = phut_nhac_truoc * 60 + 30
            if 0 < con_lai_giay <= gioi_han_giay:
                kho.cap_nhat_ke_hoach(kh["ma"], {"da_nhac_truoc": True})
                so_phut = max(1, round(con_lai_giay / 60))
                noi_dung = (
                    f"{so_phut} phút nữa tới giờ {kh['tieu_de']} rồi đó anh, "
                    "uống ngụm nước rồi bắt đầu cho kịp tiến độ nha!"
                )
                _luu_tin_va_push_chu_dong(
                    kho=kho,
                    cai_dat=cai_dat,
                    tieu_de_push=f"Sắp tới giờ: {kh['tieu_de']}",
                    noi_dung_chat=noi_dung,
                    du_lieu_kem=[
                        {
                            "loai": "ke_hoach_mo_man",
                            "ma": kh["ma"],
                            "tieu_de": kh["tieu_de"],
                            "gio_bat_dau": kh.get("gio_bat_dau"),
                        }
                    ],
                    url="/?tab=ke-hoach",
                    webpush_fn=webpush_fn,
                )
                so_mo_man += 1

        # 2. Hỏi thăm tiến độ khi hết giờ dự kiến mà vẫn Chưa xong
        if ket_thuc_dt is not None and not kh.get("da_nhac_ket_thuc"):
            qua_giay = (hien_tai - ket_thuc_dt).total_seconds()
            if 0 <= qua_giay <= 3 * 3600:
                kho.cap_nhat_ke_hoach(kh["ma"], {"da_nhac_ket_thuc": True})
                noi_dung = (
                    f"Hết khung giờ {kh['tieu_de']} rồi nè, "
                    "anh xong chưa để em đánh dấu, hay muốn dời khi khác?"
                )
                _luu_tin_va_push_chu_dong(
                    kho=kho,
                    cai_dat=cai_dat,
                    tieu_de_push=f"Hết giờ: {kh['tieu_de']}",
                    noi_dung_chat=noi_dung,
                    du_lieu_kem=[
                        {
                            "loai": "ke_hoach_hoi_tham",
                            "ma": kh["ma"],
                            "tieu_de": kh["tieu_de"],
                            "ngay_muc_tieu": hom_nay.isoformat(),
                            "gio_bat_dau": kh.get("gio_bat_dau"),
                            "gio_ket_thuc": kh.get("gio_ket_thuc"),
                        }
                    ],
                    url=f"/?tab=ke-hoach&doi_kh={kh['ma']}",
                    webpush_fn=webpush_fn,
                    ma_ke_hoach=kh["ma"],
                    loai_thong_bao="ke_hoach_het_gio",
                )
                so_hoi_tham += 1

    return {"so_nhac_mo_man": so_mo_man, "so_nhac_het_gio": so_hoi_tham}


def thuc_hien_nhac_gom_ke_hoach_theo_buoi(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    buoi: Optional[str] = None,
    webpush_fn: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Gom nhắc 1 lần vào đầu buổi sáng (08:00) hoặc giữa chiều (15:00) cho kế hoạch không đặt giờ."""
    hien_tai = gio_hien_tai_vn()
    hom_nay = hien_tai.date()
    hom_nay_iso = hom_nay.isoformat()

    if buoi in ("sang", "chieu"):
        buoi_chon = buoi
    elif hien_tai.hour == 8 and hien_tai.minute < 35:
        buoi_chon = "sang"
    elif hien_tai.hour == 15 and hien_tai.minute < 35:
        buoi_chon = "chieu"
    else:
        return {"trang_thai": "bo_qua", "ly_do": "ngoai_khung_gio_buoi"}

    gan_nhat = kho.lay_du_lieu_kem_gan_nhat("gom_ke_hoach_buoi")
    if (
        gan_nhat
        and gan_nhat.get("ngay") == hom_nay_iso
        and gan_nhat.get("buoi") == buoi_chon
    ):
        return {"trang_thai": "bo_qua", "ly_do": "da_gui_buoi_nay", "buoi": buoi_chon}

    ds = [
        item
        for item in kho.lay_ke_hoach(
            loai_ke_hoach="ngay", ngay_muc_tieu=hom_nay, trang_thai="chua_xong"
        )
        if not item.get("gio_bat_dau")
    ]
    if not ds:
        return {"trang_thai": "bo_qua", "ly_do": "khong_co_muc_chua_xong_khong_gio"}

    ten_muc = _noi_ten_muc_tieu([str(item["tieu_de"]) for item in ds[:6]])
    so_luong = len(ds)
    if buoi_chon == "sang":
        noi_dung = (
            f"Sáng nay anh có {so_luong} mục tiêu chưa đặt giờ cố định là {ten_muc} đó nhé."
        )
        tieu_de_push = f"Kế hoạch sáng nay ({so_luong} mục)"
    else:
        noi_dung = f"Chiều nay anh còn {so_luong} mục tiêu chưa xong là {ten_muc} đó nhé."
        tieu_de_push = f"Nhắc nhẹ chiều nay ({so_luong} mục)"

    tin_nhan, ket_qua_push = _luu_tin_va_push_chu_dong(
        kho=kho,
        cai_dat=cai_dat,
        tieu_de_push=tieu_de_push,
        noi_dung_chat=noi_dung,
        du_lieu_kem=[
            {
                "loai": "gom_ke_hoach_buoi",
                "ngay": hom_nay_iso,
                "buoi": buoi_chon,
                "so_luong": so_luong,
            }
        ],
        url="/?tab=ke-hoach",
        webpush_fn=webpush_fn,
    )
    return {
        "trang_thai": "da_nhac",
        "buoi": buoi_chon,
        "so_luong": so_luong,
        "ma_tin_nhan": tin_nhan["ma"],
        "noi_dung": noi_dung,
        "ket_qua_push": ket_qua_push,
    }


def thuc_hien_quet_ke_hoach_thong_minh(
    kho: KhoDuLieu,
    cai_dat: CaiDatHeThong,
    webpush_fn: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Chạy đồng thời quét kế hoạch theo khung giờ và nhắc gom theo buổi (nếu đang đúng khung giờ)."""
    theo_gio = thuc_hien_quet_ke_hoach_theo_gio(
        kho=kho,
        cai_dat=cai_dat,
        webpush_fn=webpush_fn,
    )
    theo_buoi = thuc_hien_nhac_gom_ke_hoach_theo_buoi(
        kho=kho,
        cai_dat=cai_dat,
        buoi=None,
        webpush_fn=webpush_fn,
    )
    return {"theo_gio": theo_gio, "theo_buoi": theo_buoi}
