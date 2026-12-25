"""Lớp kết nối và truy vấn CSDL thống nhất (PostgreSQL Pooler / Supabase API / Lưu tạm cục bộ)."""

from abc import ABC, abstractmethod
from datetime import date, datetime, time, timedelta
from queue import Empty, Full, LifoQueue
import time as _time
from typing import Any, Callable, Optional

import psycopg2
from psycopg2.extras import Json, RealDictCursor

from may_chu.cau_hinh import chuan_hoa_gio_vn, gio_hien_tai_vn, lay_cai_dat, ngay_hom_nay_vn
from may_chu.dich_vu.ke_hoach_helper import chuan_hoa_ngay_muc_tieu, sap_xep_ke_hoach
from may_chu.dich_vu.lich_chinh_thong import khung_thang_lich
from may_chu.dich_vu.tinh_chuoi_thoi_quen import tinh_chuoi_tu_ngay

_COT_KE_HOACH = (
    "ma, tieu_de, mo_ta, loai_ke_hoach, ngay_muc_tieu, gio_bat_dau, gio_ket_thuc, "
    "da_nhac_truoc, da_nhac_ket_thuc, muc_do_uu_tien, da_hoan_thanh, "
    "thoi_gian_hoan_thanh, thoi_gian_tao"
)
_NHAN_DANH_MUC_CHI_TIEU = {
    "an_uong": "Ăn uống",
    "di_chuyen": "Di chuyển",
    "nha_cua": "Nhà cửa & Hóa đơn",
    "mua_sam": "Mua sắm",
    "hoc_tap": "Học tập",
    "giai_tri": "Giải trí",
    "khac": "Khác",
}
_HAN_MUC_CHI_TIEU_MAC_DINH = 3_000_000
_TRUONG_CAP_NHAT_CHI_TIEU = frozenset({"so_tien", "danh_muc", "mo_ta", "ngay_chi"})
_TRUONG_CAP_NHAT_CHI_TIEU_DINH_KY = frozenset(
    {
        "mo_ta",
        "so_tien",
        "danh_muc",
        "ngay_trong_thang",
        "tu_dong_ghi",
        "thang_da_xu_ly",
        "dang_hoat_dong",
    }
)
_TRUONG_CAP_NHAT_KE_HOACH = frozenset(
    {
        "tieu_de",
        "mo_ta",
        "loai_ke_hoach",
        "ngay_muc_tieu",
        "gio_bat_dau",
        "gio_ket_thuc",
        "da_nhac_truoc",
        "da_nhac_ket_thuc",
        "muc_do_uu_tien",
        "da_hoan_thanh",
    }
)


def _vi_tri_mac_dinh() -> dict[str, Any]:
    return {
        "vi_do": 10.8231,
        "kinh_do": 106.6297,
        "ten_vi_tri": "TP. Hồ Chí Minh",
        "bat_nhac_thoi_tiet": True,
        "thoi_gian_cap_nhat": gio_hien_tai_vn(),
    }


def _chuan_hoa_vi_tri(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "vi_do": float(row["vi_do"]),
        "kinh_do": float(row["kinh_do"]),
        "ten_vi_tri": str(row["ten_vi_tri"]),
        "bat_nhac_thoi_tiet": bool(row.get("bat_nhac_thoi_tiet", True)),
        "thoi_gian_cap_nhat": _chuyen_thoi_gian(row["thoi_gian_cap_nhat"]),
    }


def _chuyen_ngay(gia_tri: Any) -> date:
    if isinstance(gia_tri, datetime):
        return gia_tri.date()
    if isinstance(gia_tri, date):
        return gia_tri
    return date.fromisoformat(str(gia_tri)[:10])


def _chuyen_thoi_gian(gia_tri: Any) -> datetime:
    if isinstance(gia_tri, datetime):
        return chuan_hoa_gio_vn(gia_tri)
    chuoi = str(gia_tri).replace("Z", "+00:00")
    return chuan_hoa_gio_vn(datetime.fromisoformat(chuoi))


def _chuan_hoa_chuoi_tim(gia_tri: str) -> str:
    return " ".join(gia_tri.strip().casefold().split())


def _tim_ban_ghi_theo_tu_khoa(
    danh_sach: list[dict[str, Any]], khoa_truong: str, tu_khoa: str
) -> Optional[dict[str, Any]]:
    muc_tieu = _chuan_hoa_chuoi_tim(tu_khoa)
    if not muc_tieu:
        return None
    for item in danh_sach:
        if _chuan_hoa_chuoi_tim(str(item[khoa_truong])) == muc_tieu:
            return item
    for item in danh_sach:
        gia_tri = _chuan_hoa_chuoi_tim(str(item[khoa_truong]))
        if muc_tieu in gia_tri or gia_tri in muc_tieu:
            return item
    return None


def _chuan_hoa_gio_ngan(gia_tri: Any) -> Optional[str]:
    if gia_tri is None:
        return None
    if isinstance(gia_tri, time):
        return gia_tri.strftime("%H:%M")
    chuoi = str(gia_tri).strip()
    if len(chuoi) >= 5 and ":" in chuoi:
        return chuoi[:5]
    return None


def _chuan_hoa_chi_tieu(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "ma": int(row["ma"]),
        "so_tien": int(row["so_tien"]),
        "danh_muc": str(row["danh_muc"]),
        "mo_ta": str(row["mo_ta"]),
        "ngay_chi": _chuyen_ngay(row["ngay_chi"]),
        "thoi_gian_tao": _chuyen_thoi_gian(row["thoi_gian_tao"]),
    }


def _chuan_hoa_ngan_sach(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "ma": int(row["ma"]),
        "thang_nam": str(row["thang_nam"]),
        "han_muc_thang": int(row["han_muc_thang"]),
        "thoi_gian_cap_nhat": _chuyen_thoi_gian(row["thoi_gian_cap_nhat"]),
    }


def _chuan_hoa_chi_tieu_dinh_ky(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "ma": int(row["ma"]),
        "mo_ta": str(row["mo_ta"]),
        "so_tien": int(row["so_tien"]),
        "danh_muc": str(row["danh_muc"]),
        "ngay_trong_thang": int(row["ngay_trong_thang"]),
        "tu_dong_ghi": bool(row.get("tu_dong_ghi", False)),
        "thang_da_xu_ly": row.get("thang_da_xu_ly"),
        "dang_hoat_dong": bool(row.get("dang_hoat_dong", True)),
        "thoi_gian_tao": _chuyen_thoi_gian(row["thoi_gian_tao"]),
    }


def _khoang_ngay_theo_thang(thang_nam: str) -> tuple[date, date]:
    """Trả về [ngay_dau, ngay_dau_thang_sau) cho chuỗi YYYY-MM."""
    nam_str, thang_str = thang_nam.split("-")
    nam, thang = int(nam_str), int(thang_str)
    ngay_dau, ngay_cuoi, _ = khung_thang_lich(nam, thang)
    return ngay_dau, ngay_cuoi + timedelta(days=1)


def _tong_hop_thong_ke_chi_tieu(
    ds_thang: list[dict[str, Any]],
    han_muc_thang: int,
    thang_nam: str,
    ngay_hom_nay: date,
) -> dict[str, Any]:
    tong_hom_nay = sum(
        int(muc["so_tien"]) for muc in ds_thang if _chuyen_ngay(muc["ngay_chi"]) == ngay_hom_nay
    )
    tong_thang_nay = sum(int(muc["so_tien"]) for muc in ds_thang)
    con_lai = han_muc_thang - tong_thang_nay
    ty_le_phan_tram = round((tong_thang_nay / han_muc_thang) * 100, 1) if han_muc_thang > 0 else 0.0

    gom_nhom: dict[str, dict[str, Any]] = {}
    for muc in ds_thang:
        dm = str(muc["danh_muc"])
        so_tien = int(muc["so_tien"])
        if dm not in gom_nhom:
            gom_nhom[dm] = {
                "danh_muc": dm,
                "ten_hien_thi": _NHAN_DANH_MUC_CHI_TIEU.get(dm, "Khác"),
                "tong_tien": 0,
                "so_giao_dich": 0,
                "ty_le_phan_tram": 0.0,
            }
        gom_nhom[dm]["tong_tien"] += so_tien
        gom_nhom[dm]["so_giao_dich"] += 1

    theo_danh_muc = sorted(gom_nhom.values(), key=lambda x: x["tong_tien"], reverse=True)
    for muc_dm in theo_danh_muc:
        muc_dm["ty_le_phan_tram"] = (
            round((muc_dm["tong_tien"] / tong_thang_nay) * 100, 1)
            if tong_thang_nay > 0
            else 0.0
        )

    nam_str, thang_str = thang_nam.split("-")
    _, ngay_cuoi, tong_ngay_thang = khung_thang_lich(int(nam_str), int(thang_str))
    thang_hien_tai = ngay_hom_nay.strftime("%Y-%m")
    if thang_nam == thang_hien_tai:
        so_ngay_con_lai = max(1, ngay_cuoi.day - ngay_hom_nay.day + 1)
    elif thang_nam < thang_hien_tai:
        so_ngay_con_lai = 0
    else:
        so_ngay_con_lai = tong_ngay_thang

    muc_chi_an_toan_ngay = (
        round(con_lai / so_ngay_con_lai)
        if con_lai > 0 and so_ngay_con_lai > 0
        else 0
    )
    da_vuot_ngan_sach = tong_thang_nay > han_muc_thang

    return {
        "thang_nam": thang_nam,
        "tong_hom_nay": tong_hom_nay,
        "tong_thang_nay": tong_thang_nay,
        "han_muc_thang": han_muc_thang,
        "con_lai": con_lai,
        "ty_le_phan_tram": ty_le_phan_tram,
        "so_ngay_con_lai": so_ngay_con_lai,
        "muc_chi_an_toan_ngay": muc_chi_an_toan_ngay,
        "da_vuot_ngan_sach": da_vuot_ngan_sach,
        "theo_danh_muc": theo_danh_muc,
        "giao_dich_gan_day": ds_thang[:20],
    }


def _chuan_hoa_ke_hoach(row: dict[str, Any]) -> dict[str, Any]:
    """Chuẩn hóa kiểu dữ liệu ngày/giờ cho một bản ghi kế hoạch."""
    item = dict(row)
    item["ngay_muc_tieu"] = _chuyen_ngay(item["ngay_muc_tieu"])
    item["gio_bat_dau"] = _chuan_hoa_gio_ngan(item.get("gio_bat_dau"))
    item["gio_ket_thuc"] = _chuan_hoa_gio_ngan(item.get("gio_ket_thuc"))
    item["da_nhac_truoc"] = bool(item.get("da_nhac_truoc", False))
    item["da_nhac_ket_thuc"] = bool(item.get("da_nhac_ket_thuc", False))
    if item.get("thoi_gian_hoan_thanh") is not None:
        item["thoi_gian_hoan_thanh"] = _chuyen_thoi_gian(item["thoi_gian_hoan_thanh"])
    item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
    item["da_hoan_thanh"] = bool(item.get("da_hoan_thanh", False))
    return item


def _tinh_truong_cap_nhat_ke_hoach(
    hien_co: dict[str, Any], du_lieu: dict[str, Any]
) -> dict[str, Any]:
    """Tính tập trường cập nhật hợp lệ và đồng bộ ngày mục tiêu/khung giờ/cờ nhắc."""
    cap_nhat = {k: v for k, v in du_lieu.items() if k in _TRUONG_CAP_NHAT_KE_HOACH}
    if "loai_ke_hoach" in cap_nhat or "ngay_muc_tieu" in cap_nhat:
        loai_moi = str(cap_nhat.get("loai_ke_hoach") or hien_co["loai_ke_hoach"])
        ngay_moi = cap_nhat.get("ngay_muc_tieu", hien_co["ngay_muc_tieu"])
        cap_nhat["loai_ke_hoach"] = loai_moi
        cap_nhat["ngay_muc_tieu"] = chuan_hoa_ngay_muc_tieu(loai_moi, ngay_moi)
    if "ngay_muc_tieu" in cap_nhat or "gio_bat_dau" in cap_nhat or "gio_ket_thuc" in cap_nhat:
        cap_nhat.setdefault("da_nhac_truoc", False)
        cap_nhat.setdefault("da_nhac_ket_thuc", False)
    if "da_hoan_thanh" in cap_nhat:
        da_xong = bool(cap_nhat["da_hoan_thanh"])
        cap_nhat["da_hoan_thanh"] = da_xong
        cap_nhat["thoi_gian_hoan_thanh"] = gio_hien_tai_vn() if da_xong else None
    return cap_nhat


def _chuan_hoa_nguoi_dung(row: dict[str, Any]) -> dict[str, Any]:
    """Chuẩn hóa kiểu dữ liệu cho bản ghi người dùng."""
    item = dict(row)
    item["ma"] = int(item["ma"])
    item["ten_dang_nhap"] = str(item["ten_dang_nhap"]).strip().lower()
    item["mat_khau_bam"] = str(item["mat_khau_bam"])
    item["ten_hien_thi"] = str(item.get("ten_hien_thi") or "Chủ nhân")
    item["vai_tro"] = str(item.get("vai_tro") or "quan_tri")
    item["dang_hoat_dong"] = bool(item.get("dang_hoat_dong", True))
    item["phien_ban_token"] = int(item.get("phien_ban_token") or 1)
    item["so_lan_nhap_sai"] = int(item.get("so_lan_nhap_sai") or 0)
    if item.get("khoa_dang_nhap_den") is not None:
        item["khoa_dang_nhap_den"] = _chuyen_thoi_gian(item["khoa_dang_nhap_den"])
    if item.get("lan_dang_nhap_gan_nhat") is not None:
        item["lan_dang_nhap_gan_nhat"] = _chuyen_thoi_gian(item["lan_dang_nhap_gan_nhat"])
    item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
    return item


class KhoDuLieu(ABC):
    """Giao diện lưu trữ chung cho toàn bộ ứng dụng Vợ yêu."""

    ten_che_do: str = "chua_xac_dinh"

    @abstractmethod
    def lay_tin_nhan(self, gioi_han: int = 100) -> list[dict[str, Any]]: ...

    @abstractmethod
    def luu_tin_nhan(
        self,
        vai_tro: str,
        noi_dung: str,
        du_lieu_kem: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def lay_nhac_nho(self, trang_thai: Optional[str] = None) -> list[dict[str, Any]]: ...

    @abstractmethod
    def lay_nhac_nho_theo_ma(self, ma: int) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def tao_nhac_nho(
        self, cong_viec: str, thoi_gian_nhac: datetime, quy_tac_lap: str
    ) -> dict[str, Any]: ...

    @abstractmethod
    def cap_nhat_nhac_nho(
        self,
        ma: int,
        trang_thai: str,
        thoi_gian_nhac: Optional[datetime] = None,
        cong_viec: Optional[str] = None,
        quy_tac_lap: Optional[str] = None,
    ) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def da_gui_nhac_thoi_quen_hom_nay(self, ngay: date) -> bool: ...

    @abstractmethod
    def lay_du_lieu_kem_gan_nhat(self, loai_muc: str) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def lay_cai_dat_vi_tri(self) -> dict[str, Any]: ...

    @abstractmethod
    def cap_nhat_cai_dat_vi_tri(
        self,
        vi_do: float,
        kinh_do: float,
        ten_vi_tri: str,
        bat_nhac_thoi_tiet: bool = True,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def ghi_nhan_nhip_tim_cron(self) -> datetime: ...

    @abstractmethod
    def lay_nhip_tim_cron(self) -> Optional[datetime]: ...

    @abstractmethod
    def xoa_nhac_nho(self, ma: int) -> bool: ...

    @abstractmethod
    def lay_thoi_quen(
        self, ngay_kiem_tra: date, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    def tao_thoi_quen(self, ten_thoi_quen: str, muc_tieu_ngay: int) -> dict[str, Any]: ...

    @abstractmethod
    def ghi_nhan_thoi_quen(
        self,
        ma_thoi_quen: int,
        ngay_ghi_nhan: date,
        da_hoan_thanh: bool,
        ghi_chu: Optional[str] = None,
    ) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def xoa_thoi_quen(self, ma: int) -> bool: ...

    @abstractmethod
    def lay_ke_hoach(
        self,
        loai_ke_hoach: Optional[str] = None,
        ngay_muc_tieu: Optional[date] = None,
        trang_thai: Optional[str] = None,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    def lay_ke_hoach_theo_ma(self, ma: int) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def tao_ke_hoach(
        self,
        tieu_de: str,
        loai_ke_hoach: str = "ngay",
        ngay_muc_tieu: Optional[date] = None,
        muc_do_uu_tien: str = "trung_binh",
        mo_ta: Optional[str] = None,
        gio_bat_dau: Optional[time] = None,
        gio_ket_thuc: Optional[time] = None,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def cap_nhat_ke_hoach(
        self, ma: int, du_lieu: dict[str, Any]
    ) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def xoa_ke_hoach(self, ma: int) -> bool: ...

    @abstractmethod
    def luu_thiet_bi_thong_bao(
        self,
        dia_chi_push: str,
        khoa_p256dh: str,
        khoa_auth: str,
        ten_thiet_bi: Optional[str] = None,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def lay_thiet_bi_thong_bao(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    def lay_nhac_nho_den_han(self, moc_thoi_gian: datetime) -> list[dict[str, Any]]: ...

    @abstractmethod
    def xoa_thiet_bi_theo_dia_chi(self, dia_chi_push: str) -> bool: ...

    @abstractmethod
    def lay_nhat_ky_thoi_quen(
        self, tu_ngay: date, den_ngay: date
    ) -> list[dict[str, Any]]: ...

    def lay_du_lieu_thong_ke_thoi_quen(
        self, ngay_kiem_tra: date, tu_ngay: date, den_ngay: date
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Lấy đồng thời thói quen đang theo dõi và nhật ký trong khoảng ngày."""
        return (
            self.lay_thoi_quen(ngay_kiem_tra=ngay_kiem_tra, chi_dang_hoat_dong=True),
            self.lay_nhat_ky_thoi_quen(tu_ngay=tu_ngay, den_ngay=den_ngay),
        )

    def tim_thoi_quen_theo_ten(self, ten_thoi_quen: str) -> Optional[dict[str, Any]]:
        """Tìm thói quen đang hoạt động khớp theo tên (ưu tiên khớp chính xác, rồi chứa từ khóa)."""
        danh_sach = self.lay_thoi_quen(ngay_kiem_tra=ngay_hom_nay_vn(), chi_dang_hoat_dong=True)
        return _tim_ban_ghi_theo_tu_khoa(danh_sach, "ten_thoi_quen", ten_thoi_quen)

    def tim_thoi_quen_trung_ten(self, ten_thoi_quen: str) -> Optional[dict[str, Any]]:
        """Kiểm tra xem đã có thói quen trùng tên chính xác hay chưa."""
        muc_tieu = _chuan_hoa_chuoi_tim(ten_thoi_quen)
        if not muc_tieu:
            return None
        danh_sach = self.lay_thoi_quen(ngay_kiem_tra=ngay_hom_nay_vn(), chi_dang_hoat_dong=True)
        return next(
            (item for item in danh_sach if _chuan_hoa_chuoi_tim(str(item["ten_thoi_quen"])) == muc_tieu),
            None,
        )

    def tim_nhac_nho_theo_tu_khoa(
        self, tu_khoa: str, trang_thai: Optional[str] = "cho_nhac"
    ) -> Optional[dict[str, Any]]:
        """Tìm nhắc nhở khớp theo từ khóa trong công việc."""
        danh_sach = self.lay_nhac_nho(trang_thai=trang_thai)
        return _tim_ban_ghi_theo_tu_khoa(danh_sach, "cong_viec", tu_khoa)

    def tim_ke_hoach_theo_tu_khoa(
        self,
        tu_khoa: str,
        loai_ke_hoach: Optional[str] = None,
        chi_chua_xong: bool = True,
    ) -> Optional[dict[str, Any]]:
        """Tìm kế hoạch khớp theo từ khóa trong tiêu đề."""
        trang_thai = "chua_xong" if chi_chua_xong else None
        danh_sach = self.lay_ke_hoach(loai_ke_hoach=loai_ke_hoach, trang_thai=trang_thai)
        return _tim_ban_ghi_theo_tu_khoa(danh_sach, "tieu_de", tu_khoa)

    @abstractmethod
    def tao_chi_tieu(
        self,
        so_tien: int,
        danh_muc: str,
        mo_ta: str,
        ngay_chi: date,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def liet_ke_chi_tieu(
        self,
        ngay: Optional[date] = None,
        thang: Optional[str] = None,
        danh_muc: Optional[str] = None,
        gioi_han: int = 50,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    def cap_nhat_chi_tieu(self, ma: int, cap_nhat: dict[str, Any]) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def xoa_chi_tieu(self, ma: int) -> bool: ...

    @abstractmethod
    def lay_hoac_tao_ngan_sach(self, thang_nam: str) -> dict[str, Any]: ...

    @abstractmethod
    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int: ...

    @abstractmethod
    def cap_nhat_ngan_sach(self, thang_nam: str, han_muc_thang: int) -> dict[str, Any]: ...

    def thong_ke_chi_tieu_thang(
        self,
        thang_nam: Optional[str] = None,
        ngay_hom_nay: Optional[date] = None,
    ) -> dict[str, Any]:
        """Tổng hợp thống kê chi tiêu trong tháng và so sánh ngân sách."""
        hom_nay = ngay_hom_nay or ngay_hom_nay_vn()
        thang = thang_nam or hom_nay.strftime("%Y-%m")
        ds_thang = self.liet_ke_chi_tieu(thang=thang, gioi_han=500)
        han_muc = self.lay_ngan_sach_hien_thi(thang)
        return _tong_hop_thong_ke_chi_tieu(
            ds_thang=ds_thang,
            han_muc_thang=han_muc,
            thang_nam=thang,
            ngay_hom_nay=hom_nay,
        )

    def tim_chi_tieu_theo_tu_khoa(
        self, tu_khoa: Optional[str] = None
    ) -> Optional[dict[str, Any]]:
        """Tìm khoản chi gần nhất khớp từ khóa mô tả (hoặc khoản mới nhất nếu bỏ trống)."""
        danh_sach = self.liet_ke_chi_tieu(gioi_han=50)
        if not danh_sach:
            return None
        if not tu_khoa or not tu_khoa.strip():
            return danh_sach[0]
        return _tim_ban_ghi_theo_tu_khoa(danh_sach, "mo_ta", tu_khoa)

    @abstractmethod
    def liet_ke_chi_tieu_dinh_ky(
        self, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    def lay_chi_tieu_dinh_ky_theo_ma(self, ma: int) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def tao_chi_tieu_dinh_ky(
        self,
        mo_ta: str,
        so_tien: int,
        danh_muc: str,
        ngay_trong_thang: int,
        tu_dong_ghi: bool = False,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def cap_nhat_chi_tieu_dinh_ky(
        self, ma: int, cap_nhat: dict[str, Any]
    ) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def xoa_chi_tieu_dinh_ky(self, ma: int) -> bool: ...

    @abstractmethod
    def lay_nguoi_dung_theo_ten(self, ten_dang_nhap: str) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def lay_nguoi_dung_theo_ma(self, ma: int) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def tao_nguoi_dung(
        self,
        ten_dang_nhap: str,
        mat_khau_bam: str,
        ten_hien_thi: str = "Chủ nhân",
        vai_tro: str = "quan_tri",
    ) -> dict[str, Any]: ...

    @abstractmethod
    def cap_nhat_dang_nhap_sai(
        self,
        ma: int,
        so_lan_nhap_sai: int,
        khoa_dang_nhap_den: Optional[datetime],
    ) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def cap_nhat_dang_nhap_thanh_cong(self, ma: int) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def tang_phien_ban_token(self, ma: int) -> Optional[dict[str, Any]]: ...


class KhoPostgres(KhoDuLieu):
    """Truy vấn trực tiếp PostgreSQL (Supabase Shared Pooler) qua psycopg2."""

    ten_che_do = "supabase_postgres"

    def __init__(self, database_url: str) -> None:
        la_vercel = lay_cai_dat().la_vercel
        # Trên Vercel Serverless, ưu tiên Transaction Pooler (cổng 6543) của Supabase
        # để tránh giới hạn max 15 kết nối của Session Pooler (cổng 5432).
        if la_vercel and "pooler.supabase.com:5432/" in database_url:
            database_url = database_url.replace("pooler.supabase.com:5432/", "pooler.supabase.com:6543/", 1)
        self._database_url = database_url
        self._giu_ket_noi_pool = not la_vercel
        self._pool: LifoQueue[Any] = LifoQueue(maxsize=3 if self._giu_ket_noi_pool else 0)

    def _ket_noi(self):
        tham_so: dict[str, Any] = {"connect_timeout": 10}
        la_cuc_bo = "localhost" in self._database_url or "127.0.0.1" in self._database_url
        if "sslmode=" not in self._database_url and not la_cuc_bo:
            tham_so["sslmode"] = "require"
        loi_cuoi: Optional[Exception] = None
        for lan in range(4):
            try:
                return psycopg2.connect(self._database_url, **tham_so)
            except psycopg2.OperationalError as exc:
                loi_cuoi = exc
                thong_diep = str(exc)
                if (
                    "EMAXCONNSESSION" in thong_diep or "max clients" in thong_diep
                ) and lan < 3:
                    _time.sleep(0.15 * (lan + 1))
                    continue
                raise
        assert loi_cuoi is not None
        raise loi_cuoi

    @staticmethod
    def _dong_an_toan(conn: Any) -> None:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass

    def _lay_ket_noi_tu_pool(self) -> tuple[Any, bool]:
        while True:
            try:
                conn = self._pool.get_nowait()
            except Empty:
                return self._ket_noi(), False
            if getattr(conn, "closed", 1) == 0:
                return conn, True
            self._dong_an_toan(conn)

    def _tra_ket_noi(self, conn: Any) -> None:
        if not self._giu_ket_noi_pool or getattr(conn, "closed", 1) != 0:
            self._dong_an_toan(conn)
            return
        try:
            self._pool.put_nowait(conn)
        except Full:
            self._dong_an_toan(conn)

    def _chay_giao_dich(self, ham_xu_ly: Callable[[Any], Any]) -> Any:
        """Chạy hàm trên kết nối PostgreSQL từ pool; tự kết nối lại 1 lần nếu socket idle bị đóng."""
        conn, tu_pool = self._lay_ket_noi_tu_pool()
        da_commit = False
        try:
            with conn:
                ket_qua = ham_xu_ly(conn)
            da_commit = True
            self._tra_ket_noi(conn)
            return ket_qua
        except (psycopg2.OperationalError, psycopg2.InterfaceError):
            self._dong_an_toan(conn)
            if not tu_pool or da_commit:
                raise
            conn_moi = self._ket_noi()
            try:
                with conn_moi:
                    ket_qua = ham_xu_ly(conn_moi)
                self._tra_ket_noi(conn_moi)
                return ket_qua
            except Exception:
                self._dong_an_toan(conn_moi)
                raise
        except Exception:
            self._tra_ket_noi(conn)
            raise

    def _thuc_thi(self, sql: str, params: tuple[Any, ...] = (), lay_mot: bool = False):
        def _chay(conn: Any):
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, params)
                if cur.description is None:
                    return None
                if lay_mot:
                    row = cur.fetchone()
                    return dict(row) if row is not None else None
                return [dict(r) for r in cur.fetchall()]

        return self._chay_giao_dich(_chay)

    def lay_tin_nhan(self, gioi_han: int = 100) -> list[dict[str, Any]]:
        rows = self._thuc_thi(
            """
            SELECT ma, vai_tro, noi_dung, du_lieu_kem, thoi_gian_tao
            FROM (
                SELECT ma, vai_tro, noi_dung, du_lieu_kem, thoi_gian_tao
                FROM public.tin_nhan
                ORDER BY thoi_gian_tao DESC, ma DESC
                LIMIT %s
            ) sub
            ORDER BY thoi_gian_tao ASC, ma ASC
            """,
            (gioi_han,),
        )
        return rows or []

    def luu_tin_nhan(
        self,
        vai_tro: str,
        noi_dung: str,
        du_lieu_kem: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        kem_json = Json(du_lieu_kem) if du_lieu_kem is not None else None
        row = self._thuc_thi(
            """
            INSERT INTO public.tin_nhan (vai_tro, noi_dung, du_lieu_kem)
            VALUES (%s, %s, %s)
            RETURNING ma, vai_tro, noi_dung, du_lieu_kem, thoi_gian_tao
            """,
            (vai_tro, noi_dung, kem_json),
            lay_mot=True,
        )
        assert row is not None
        return row

    def da_gui_nhac_thoi_quen_hom_nay(self, ngay: date) -> bool:
        mau = Json([{"loai": "nhac_thoi_quen_21h", "ngay": ngay.isoformat()}])
        row = self._thuc_thi(
            """
            SELECT EXISTS (
                SELECT 1
                FROM public.tin_nhan
                WHERE vai_tro = 'tro_ly' AND du_lieu_kem @> %s::jsonb
            ) AS da_co
            """,
            (mau,),
            lay_mot=True,
        )
        return bool(row and row.get("da_co"))

    def lay_nhac_nho(self, trang_thai: Optional[str] = None) -> list[dict[str, Any]]:
        if trang_thai:
            rows = self._thuc_thi(
                """
                SELECT ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao
                FROM public.nhac_nho
                WHERE trang_thai = %s
                ORDER BY thoi_gian_nhac ASC, ma ASC
                """,
                (trang_thai,),
            )
        else:
            rows = self._thuc_thi(
                """
                SELECT ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao
                FROM public.nhac_nho
                ORDER BY
                    CASE WHEN trang_thai = 'da_xong' THEN 1 ELSE 0 END ASC,
                    thoi_gian_nhac ASC,
                    ma ASC
                """
            )
        return rows or []

    def lay_nhac_nho_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        return self._thuc_thi(
            """
            SELECT ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao
            FROM public.nhac_nho
            WHERE ma = %s
            """,
            (ma,),
            lay_mot=True,
        )

    def tao_nhac_nho(
        self, cong_viec: str, thoi_gian_nhac: datetime, quy_tac_lap: str
    ) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.nhac_nho (cong_viec, thoi_gian_nhac, quy_tac_lap)
            VALUES (%s, %s, %s)
            RETURNING ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao
            """,
            (cong_viec, chuan_hoa_gio_vn(thoi_gian_nhac), quy_tac_lap),
            lay_mot=True,
        )
        assert row is not None
        return row

    def cap_nhat_nhac_nho(
        self,
        ma: int,
        trang_thai: str,
        thoi_gian_nhac: Optional[datetime] = None,
        cong_viec: Optional[str] = None,
        quy_tac_lap: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        cot_set = ["trang_thai = %s"]
        tham_so: list[Any] = [trang_thai]
        if thoi_gian_nhac is not None:
            cot_set.append("thoi_gian_nhac = %s")
            tham_so.append(chuan_hoa_gio_vn(thoi_gian_nhac))
        if cong_viec is not None:
            cot_set.append("cong_viec = %s")
            tham_so.append(cong_viec)
        if quy_tac_lap is not None:
            cot_set.append("quy_tac_lap = %s")
            tham_so.append(quy_tac_lap)
        tham_so.append(ma)
        return self._thuc_thi(
            f"""
            UPDATE public.nhac_nho
            SET {', '.join(cot_set)}
            WHERE ma = %s
            RETURNING ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao
            """,
            tuple(tham_so),
            lay_mot=True,
        )

    def xoa_nhac_nho(self, ma: int) -> bool:
        row = self._thuc_thi(
            "DELETE FROM public.nhac_nho WHERE ma = %s RETURNING ma",
            (ma,),
            lay_mot=True,
        )
        return row is not None

    def lay_thoi_quen(
        self, ngay_kiem_tra: date, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        dieu_kien = "WHERE tq.dang_hoat_dong = TRUE" if chi_dang_hoat_dong else ""
        rows = self._thuc_thi(
            f"""
            SELECT
                tq.ma,
                tq.ten_thoi_quen,
                tq.muc_tieu_ngay,
                tq.chuoi_hien_tai,
                tq.chuoi_ky_luc,
                tq.dang_hoat_dong,
                tq.thoi_gian_tao,
                COALESCE(nk.da_hoan_thanh, FALSE) AS da_hoan_thanh_hom_nay
            FROM public.thoi_quen tq
            LEFT JOIN public.nhat_ky_thoi_quen nk
                ON nk.ma_thoi_quen = tq.ma AND nk.ngay_ghi_nhan = %s
            {dieu_kien}
            ORDER BY tq.ma ASC
            """,
            (ngay_kiem_tra,),
        )
        return rows or []

    def tao_thoi_quen(self, ten_thoi_quen: str, muc_tieu_ngay: int) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.thoi_quen (ten_thoi_quen, muc_tieu_ngay)
            VALUES (%s, %s)
            RETURNING ma, ten_thoi_quen, muc_tieu_ngay, chuoi_hien_tai, chuoi_ky_luc,
                      dang_hoat_dong, thoi_gian_tao
            """,
            (ten_thoi_quen, muc_tieu_ngay),
            lay_mot=True,
        )
        assert row is not None
        row["da_hoan_thanh_hom_nay"] = False
        return row

    def ghi_nhan_thoi_quen(
        self,
        ma_thoi_quen: int,
        ngay_ghi_nhan: date,
        da_hoan_thanh: bool,
        ghi_chu: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        def _chay(conn: Any):
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT ma, chuoi_ky_luc FROM public.thoi_quen WHERE ma = %s",
                    (ma_thoi_quen,),
                )
                thoi_quen = cur.fetchone()
                if thoi_quen is None:
                    return None

                cur.execute(
                    """
                    INSERT INTO public.nhat_ky_thoi_quen
                        (ma_thoi_quen, ngay_ghi_nhan, da_hoan_thanh, ghi_chu)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (ma_thoi_quen, ngay_ghi_nhan)
                    DO UPDATE SET
                        da_hoan_thanh = EXCLUDED.da_hoan_thanh,
                        ghi_chu = COALESCE(EXCLUDED.ghi_chu, public.nhat_ky_thoi_quen.ghi_chu)
                    """,
                    (ma_thoi_quen, ngay_ghi_nhan, da_hoan_thanh, ghi_chu),
                )

                cur.execute(
                    """
                    SELECT ngay_ghi_nhan
                    FROM public.nhat_ky_thoi_quen
                    WHERE ma_thoi_quen = %s AND da_hoan_thanh = TRUE
                    """,
                    (ma_thoi_quen,),
                )
                cac_ngay = [_chuyen_ngay(r["ngay_ghi_nhan"]) for r in cur.fetchall()]
                chuoi_hien_tai, ky_luc_tinh = tinh_chuoi_tu_ngay(
                    cac_ngay, ngay_moc=ngay_hom_nay_vn()
                )
                ky_luc_moi = max(int(thoi_quen["chuoi_ky_luc"]), ky_luc_tinh)

                cur.execute(
                    """
                    UPDATE public.thoi_quen
                    SET chuoi_hien_tai = %s, chuoi_ky_luc = %s
                    WHERE ma = %s
                    RETURNING ma, ten_thoi_quen, muc_tieu_ngay, chuoi_hien_tai,
                              chuoi_ky_luc, dang_hoat_dong, thoi_gian_tao
                    """,
                    (chuoi_hien_tai, ky_luc_moi, ma_thoi_quen),
                )
                cap_nhat = dict(cur.fetchone())
                cap_nhat["da_hoan_thanh_hom_nay"] = da_hoan_thanh
                return cap_nhat

        return self._chay_giao_dich(_chay)

    def lay_du_lieu_thong_ke_thoi_quen(
        self, ngay_kiem_tra: date, tu_ngay: date, den_ngay: date
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Gộp truy vấn thói quen và nhật ký thống kê trên đúng 1 kết nối PostgreSQL."""
        def _chay(conn: Any):
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT
                        tq.ma,
                        tq.ten_thoi_quen,
                        tq.muc_tieu_ngay,
                        tq.chuoi_hien_tai,
                        tq.chuoi_ky_luc,
                        tq.dang_hoat_dong,
                        tq.thoi_gian_tao,
                        COALESCE(nk.da_hoan_thanh, FALSE) AS da_hoan_thanh_hom_nay
                    FROM public.thoi_quen tq
                    LEFT JOIN public.nhat_ky_thoi_quen nk
                        ON nk.ma_thoi_quen = tq.ma AND nk.ngay_ghi_nhan = %s
                    WHERE tq.dang_hoat_dong = TRUE
                    ORDER BY tq.ma ASC
                    """,
                    (ngay_kiem_tra,),
                )
                ds_tq = [dict(r) for r in cur.fetchall()]

                cur.execute(
                    """
                    SELECT ma_thoi_quen, ngay_ghi_nhan, da_hoan_thanh
                    FROM public.nhat_ky_thoi_quen
                    WHERE ngay_ghi_nhan BETWEEN %s AND %s AND da_hoan_thanh = TRUE
                    ORDER BY ngay_ghi_nhan ASC, ma_thoi_quen ASC
                    """,
                    (tu_ngay, den_ngay),
                )
                ds_nk = [
                    {
                        "ma_thoi_quen": int(r["ma_thoi_quen"]),
                        "ngay_ghi_nhan": _chuyen_ngay(r["ngay_ghi_nhan"]),
                        "da_hoan_thanh": bool(r["da_hoan_thanh"]),
                    }
                    for r in cur.fetchall()
                ]
                return ds_tq, ds_nk

        return self._chay_giao_dich(_chay)

    def xoa_thoi_quen(self, ma: int) -> bool:
        row = self._thuc_thi(
            "DELETE FROM public.thoi_quen WHERE ma = %s RETURNING ma",
            (ma,),
            lay_mot=True,
        )
        return row is not None

    def lay_ke_hoach(
        self,
        loai_ke_hoach: Optional[str] = None,
        ngay_muc_tieu: Optional[date] = None,
        trang_thai: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        dieu_kien: list[str] = []
        tham_so: list[Any] = []
        if loai_ke_hoach:
            dieu_kien.append("loai_ke_hoach = %s")
            tham_so.append(loai_ke_hoach)
        if ngay_muc_tieu is not None:
            dieu_kien.append("ngay_muc_tieu = %s")
            tham_so.append(ngay_muc_tieu)
        if trang_thai == "chua_xong":
            dieu_kien.append("da_hoan_thanh = FALSE")
        elif trang_thai == "da_xong":
            dieu_kien.append("da_hoan_thanh = TRUE")

        where_sql = f"WHERE {' AND '.join(dieu_kien)}" if dieu_kien else ""
        rows = self._thuc_thi(
            f"SELECT {_COT_KE_HOACH} FROM public.ke_hoach {where_sql}",
            tuple(tham_so),
        )
        return sap_xep_ke_hoach([_chuan_hoa_ke_hoach(r) for r in (rows or [])])

    def lay_ke_hoach_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        row = self._thuc_thi(
            f"SELECT {_COT_KE_HOACH} FROM public.ke_hoach WHERE ma = %s",
            (ma,),
            lay_mot=True,
        )
        return _chuan_hoa_ke_hoach(row) if row else None

    def tao_ke_hoach(
        self,
        tieu_de: str,
        loai_ke_hoach: str = "ngay",
        ngay_muc_tieu: Optional[date] = None,
        muc_do_uu_tien: str = "trung_binh",
        mo_ta: Optional[str] = None,
        gio_bat_dau: Optional[time] = None,
        gio_ket_thuc: Optional[time] = None,
    ) -> dict[str, Any]:
        ngay_chuan = chuan_hoa_ngay_muc_tieu(loai_ke_hoach, ngay_muc_tieu)
        row = self._thuc_thi(
            f"""
            INSERT INTO public.ke_hoach
                (tieu_de, mo_ta, loai_ke_hoach, ngay_muc_tieu, gio_bat_dau, gio_ket_thuc, muc_do_uu_tien)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING {_COT_KE_HOACH}
            """,
            (tieu_de, mo_ta, loai_ke_hoach, ngay_chuan, gio_bat_dau, gio_ket_thuc, muc_do_uu_tien),
            lay_mot=True,
        )
        assert row is not None
        return _chuan_hoa_ke_hoach(row)

    def cap_nhat_ke_hoach(
        self, ma: int, du_lieu: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        if not du_lieu:
            return self.lay_ke_hoach_theo_ma(ma)

        can_doc_hien_co = (
            "loai_ke_hoach" in du_lieu and "ngay_muc_tieu" not in du_lieu
        ) or (
            "ngay_muc_tieu" in du_lieu and "loai_ke_hoach" not in du_lieu
        )
        if not can_doc_hien_co:
            truong_moi = _tinh_truong_cap_nhat_ke_hoach({}, du_lieu)
            if not truong_moi:
                return self.lay_ke_hoach_theo_ma(ma)
            cot_set = ", ".join(f"{cot} = %s" for cot in truong_moi)
            tham_so = (*truong_moi.values(), ma)
            row = self._thuc_thi(
                f"UPDATE public.ke_hoach SET {cot_set} WHERE ma = %s RETURNING {_COT_KE_HOACH}",
                tham_so,
                lay_mot=True,
            )
            return _chuan_hoa_ke_hoach(row) if row else None

        def _chay(conn: Any):
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    f"SELECT {_COT_KE_HOACH} FROM public.ke_hoach WHERE ma = %s",
                    (ma,),
                )
                hien_co_row = cur.fetchone()
                if hien_co_row is None:
                    return None
                hien_co = _chuan_hoa_ke_hoach(dict(hien_co_row))
                truong_moi = _tinh_truong_cap_nhat_ke_hoach(hien_co, du_lieu)
                if not truong_moi:
                    return hien_co
                cot_set = ", ".join(f"{cot} = %s" for cot in truong_moi)
                cur.execute(
                    f"UPDATE public.ke_hoach SET {cot_set} WHERE ma = %s RETURNING {_COT_KE_HOACH}",
                    (*truong_moi.values(), ma),
                )
                row = cur.fetchone()
                return _chuan_hoa_ke_hoach(dict(row)) if row else None

        return self._chay_giao_dich(_chay)

    def xoa_ke_hoach(self, ma: int) -> bool:
        row = self._thuc_thi(
            "DELETE FROM public.ke_hoach WHERE ma = %s RETURNING ma",
            (ma,),
            lay_mot=True,
        )
        return row is not None

    def luu_thiet_bi_thong_bao(
        self,
        dia_chi_push: str,
        khoa_p256dh: str,
        khoa_auth: str,
        ten_thiet_bi: Optional[str] = None,
    ) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.thiet_bi_thong_bao
                (dia_chi_push, khoa_p256dh, khoa_auth, ten_thiet_bi)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (dia_chi_push)
            DO UPDATE SET
                khoa_p256dh = EXCLUDED.khoa_p256dh,
                khoa_auth = EXCLUDED.khoa_auth,
                ten_thiet_bi = COALESCE(EXCLUDED.ten_thiet_bi, public.thiet_bi_thong_bao.ten_thiet_bi)
            RETURNING ma, dia_chi_push, khoa_p256dh, khoa_auth, ten_thiet_bi, thoi_gian_tao
            """,
            (dia_chi_push, khoa_p256dh, khoa_auth, ten_thiet_bi),
            lay_mot=True,
        )
        assert row is not None
        return row

    def lay_thiet_bi_thong_bao(self) -> list[dict[str, Any]]:
        rows = self._thuc_thi(
            """
            SELECT ma, dia_chi_push, khoa_p256dh, khoa_auth, ten_thiet_bi, thoi_gian_tao
            FROM public.thiet_bi_thong_bao
            ORDER BY ma ASC
            """
        )
        return rows or []

    def lay_nhac_nho_den_han(self, moc_thoi_gian: datetime) -> list[dict[str, Any]]:
        rows = self._thuc_thi(
            """
            SELECT ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao
            FROM public.nhac_nho
            WHERE trang_thai = 'cho_nhac' AND thoi_gian_nhac <= %s
            ORDER BY thoi_gian_nhac ASC, ma ASC
            """,
            (chuan_hoa_gio_vn(moc_thoi_gian),),
        )
        return rows or []

    def xoa_thiet_bi_theo_dia_chi(self, dia_chi_push: str) -> bool:
        row = self._thuc_thi(
            "DELETE FROM public.thiet_bi_thong_bao WHERE dia_chi_push = %s RETURNING ma",
            (dia_chi_push,),
            lay_mot=True,
        )
        return row is not None

    def lay_nhat_ky_thoi_quen(
        self, tu_ngay: date, den_ngay: date
    ) -> list[dict[str, Any]]:
        rows = self._thuc_thi(
            """
            SELECT ma_thoi_quen, ngay_ghi_nhan, da_hoan_thanh
            FROM public.nhat_ky_thoi_quen
            WHERE ngay_ghi_nhan >= %s AND ngay_ghi_nhan <= %s AND da_hoan_thanh = TRUE
            ORDER BY ngay_ghi_nhan ASC, ma_thoi_quen ASC
            """,
            (tu_ngay, den_ngay),
        )
        ket_qua = []
        for r in rows or []:
            ket_qua.append(
                {
                    "ma_thoi_quen": int(r["ma_thoi_quen"]),
                    "ngay_ghi_nhan": _chuyen_ngay(r["ngay_ghi_nhan"]),
                    "da_hoan_thanh": bool(r["da_hoan_thanh"]),
                }
            )
        return ket_qua


    def lay_du_lieu_kem_gan_nhat(self, loai_muc: str) -> Optional[dict[str, Any]]:
        mau = Json([{"loai": loai_muc}])
        row = self._thuc_thi(
            """
            SELECT ma, du_lieu_kem, thoi_gian_tao
            FROM public.tin_nhan
            WHERE vai_tro = 'tro_ly' AND du_lieu_kem @> %s::jsonb
            ORDER BY thoi_gian_tao DESC, ma DESC
            LIMIT 1
            """,
            (mau,),
            lay_mot=True,
        )
        if not row:
            return None
        for muc in row.get("du_lieu_kem") or []:
            if isinstance(muc, dict) and muc.get("loai") == loai_muc:
                kq = dict(muc)
                kq["thoi_gian_tao"] = _chuyen_thoi_gian(row["thoi_gian_tao"])
                return kq
        return None

    def lay_cai_dat_vi_tri(self) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            SELECT vi_do, kinh_do, ten_vi_tri, bat_nhac_thoi_tiet, thoi_gian_cap_nhat
            FROM public.cai_dat_nguoi_dung
            WHERE ma = 'mac_dinh'
            """,
            lay_mot=True,
        )
        return _chuan_hoa_vi_tri(row) if row else _vi_tri_mac_dinh()

    def cap_nhat_cai_dat_vi_tri(
        self,
        vi_do: float,
        kinh_do: float,
        ten_vi_tri: str,
        bat_nhac_thoi_tiet: bool = True,
    ) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.cai_dat_nguoi_dung
                (ma, vi_do, kinh_do, ten_vi_tri, bat_nhac_thoi_tiet, thoi_gian_cap_nhat)
            VALUES ('mac_dinh', %s, %s, %s, %s, NOW())
            ON CONFLICT (ma) DO UPDATE SET
                vi_do = EXCLUDED.vi_do,
                kinh_do = EXCLUDED.kinh_do,
                ten_vi_tri = EXCLUDED.ten_vi_tri,
                bat_nhac_thoi_tiet = EXCLUDED.bat_nhac_thoi_tiet,
                thoi_gian_cap_nhat = NOW()
            RETURNING vi_do, kinh_do, ten_vi_tri, bat_nhac_thoi_tiet, thoi_gian_cap_nhat
            """,
            (vi_do, kinh_do, ten_vi_tri, bat_nhac_thoi_tiet),
            lay_mot=True,
        )
        assert row is not None
        return _chuan_hoa_vi_tri(row)

    def ghi_nhan_nhip_tim_cron(self) -> datetime:
        moc = gio_hien_tai_vn()
        row = self._thuc_thi(
            """
            INSERT INTO public.cai_dat_nguoi_dung (ma, lan_quet_cron_gan_nhat)
            VALUES ('mac_dinh', %s)
            ON CONFLICT (ma) DO UPDATE SET
                lan_quet_cron_gan_nhat = EXCLUDED.lan_quet_cron_gan_nhat
            RETURNING lan_quet_cron_gan_nhat
            """,
            (moc,),
            lay_mot=True,
        )
        assert row is not None
        return _chuyen_thoi_gian(row["lan_quet_cron_gan_nhat"])

    def lay_nhip_tim_cron(self) -> Optional[datetime]:
        row = self._thuc_thi(
            """
            SELECT lan_quet_cron_gan_nhat
            FROM public.cai_dat_nguoi_dung
            WHERE ma = 'mac_dinh'
            """,
            lay_mot=True,
        )
        if not row or row.get("lan_quet_cron_gan_nhat") is None:
            return None
        return _chuyen_thoi_gian(row["lan_quet_cron_gan_nhat"])

    def tao_chi_tieu(
        self,
        so_tien: int,
        danh_muc: str,
        mo_ta: str,
        ngay_chi: date,
    ) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.chi_tieu (so_tien, danh_muc, mo_ta, ngay_chi)
            VALUES (%s, %s, %s, %s)
            RETURNING ma, so_tien, danh_muc, mo_ta, ngay_chi, thoi_gian_tao
            """,
            (so_tien, danh_muc, mo_ta, ngay_chi),
            lay_mot=True,
        )
        assert row is not None
        return _chuan_hoa_chi_tieu(row)

    def liet_ke_chi_tieu(
        self,
        ngay: Optional[date] = None,
        thang: Optional[str] = None,
        danh_muc: Optional[str] = None,
        gioi_han: int = 50,
    ) -> list[dict[str, Any]]:
        dieu_kien: list[str] = []
        tham_so: list[Any] = []
        if ngay is not None:
            dieu_kien.append("ngay_chi = %s")
            tham_so.append(ngay)
        elif thang is not None:
            ngay_dau, ngay_sau = _khoang_ngay_theo_thang(thang)
            dieu_kien.append("ngay_chi >= %s AND ngay_chi < %s")
            tham_so.extend([ngay_dau, ngay_sau])
        if danh_muc is not None:
            dieu_kien.append("danh_muc = %s")
            tham_so.append(danh_muc)

        menh_de_where = f"WHERE {' AND '.join(dieu_kien)}" if dieu_kien else ""
        tham_so.append(max(1, gioi_han))
        rows = self._thuc_thi(
            f"""
            SELECT ma, so_tien, danh_muc, mo_ta, ngay_chi, thoi_gian_tao
            FROM public.chi_tieu
            {menh_de_where}
            ORDER BY ngay_chi DESC, ma DESC
            LIMIT %s
            """,
            tuple(tham_so),
        )
        return [_chuan_hoa_chi_tieu(r) for r in rows]

    def cap_nhat_chi_tieu(self, ma: int, cap_nhat: dict[str, Any]) -> Optional[dict[str, Any]]:
        cap_nhat_hop_le = {k: v for k, v in cap_nhat.items() if k in _TRUONG_CAP_NHAT_CHI_TIEU}
        if not cap_nhat_hop_le:
            row = self._thuc_thi(
                """
                SELECT ma, so_tien, danh_muc, mo_ta, ngay_chi, thoi_gian_tao
                FROM public.chi_tieu
                WHERE ma = %s
                """,
                (ma,),
                lay_mot=True,
            )
            return _chuan_hoa_chi_tieu(row) if row else None

        cac_gan = [f"{cot} = %s" for cot in cap_nhat_hop_le]
        tham_so = list(cap_nhat_hop_le.values()) + [ma]
        row = self._thuc_thi(
            f"""
            UPDATE public.chi_tieu
            SET {', '.join(cac_gan)}
            WHERE ma = %s
            RETURNING ma, so_tien, danh_muc, mo_ta, ngay_chi, thoi_gian_tao
            """,
            tuple(tham_so),
            lay_mot=True,
        )
        return _chuan_hoa_chi_tieu(row) if row else None

    def xoa_chi_tieu(self, ma: int) -> bool:
        row = self._thuc_thi(
            "DELETE FROM public.chi_tieu WHERE ma = %s RETURNING ma",
            (ma,),
            lay_mot=True,
        )
        return row is not None

    def lay_hoac_tao_ngan_sach(self, thang_nam: str) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.ngan_sach_chi_tieu (thang_nam, han_muc_thang)
            VALUES (%s, %s)
            ON CONFLICT (thang_nam) DO NOTHING
            RETURNING ma, thang_nam, han_muc_thang, thoi_gian_cap_nhat
            """,
            (thang_nam, _HAN_MUC_CHI_TIEU_MAC_DINH),
            lay_mot=True,
        )
        if row is None:
            row = self._thuc_thi(
                """
                SELECT ma, thang_nam, han_muc_thang, thoi_gian_cap_nhat
                FROM public.ngan_sach_chi_tieu
                WHERE thang_nam = %s
                """,
                (thang_nam,),
                lay_mot=True,
            )
        assert row is not None
        return _chuan_hoa_ngan_sach(row)

    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int:
        row = self._thuc_thi(
            "SELECT han_muc_thang FROM public.ngan_sach_chi_tieu WHERE thang_nam = %s",
            (thang_nam,),
            lay_mot=True,
        )
        if row:
            return int(row["han_muc_thang"])
        row_truoc = self._thuc_thi(
            """
            SELECT han_muc_thang
            FROM public.ngan_sach_chi_tieu
            WHERE thang_nam < %s
            ORDER BY thang_nam DESC
            LIMIT 1
            """,
            (thang_nam,),
            lay_mot=True,
        )
        return int(row_truoc["han_muc_thang"]) if row_truoc else _HAN_MUC_CHI_TIEU_MAC_DINH

    def liet_ke_chi_tieu_dinh_ky(
        self, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        menh_de = "WHERE dang_hoat_dong = TRUE" if chi_dang_hoat_dong else ""
        rows = self._thuc_thi(
            f"""
            SELECT ma, mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi,
                   thang_da_xu_ly, dang_hoat_dong, thoi_gian_tao
            FROM public.chi_tieu_dinh_ky
            {menh_de}
            ORDER BY ngay_trong_thang ASC, ma ASC
            """
        )
        return [_chuan_hoa_chi_tieu_dinh_ky(r) for r in rows]

    def lay_chi_tieu_dinh_ky_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        row = self._thuc_thi(
            """
            SELECT ma, mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi,
                   thang_da_xu_ly, dang_hoat_dong, thoi_gian_tao
            FROM public.chi_tieu_dinh_ky
            WHERE ma = %s
            """,
            (ma,),
            lay_mot=True,
        )
        return _chuan_hoa_chi_tieu_dinh_ky(row) if row else None

    def tao_chi_tieu_dinh_ky(
        self,
        mo_ta: str,
        so_tien: int,
        danh_muc: str,
        ngay_trong_thang: int,
        tu_dong_ghi: bool = False,
    ) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.chi_tieu_dinh_ky
                (mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING ma, mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi,
                      thang_da_xu_ly, dang_hoat_dong, thoi_gian_tao
            """,
            (mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi),
            lay_mot=True,
        )
        assert row is not None
        return _chuan_hoa_chi_tieu_dinh_ky(row)

    def cap_nhat_chi_tieu_dinh_ky(
        self, ma: int, cap_nhat: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        hop_le = {k: v for k, v in cap_nhat.items() if k in _TRUONG_CAP_NHAT_CHI_TIEU_DINH_KY}
        if not hop_le:
            return self.lay_chi_tieu_dinh_ky_theo_ma(ma)
        cac_gan = [f"{cot} = %s" for cot in hop_le]
        tham_so = list(hop_le.values()) + [ma]
        row = self._thuc_thi(
            f"""
            UPDATE public.chi_tieu_dinh_ky
            SET {', '.join(cac_gan)}
            WHERE ma = %s
            RETURNING ma, mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi,
                      thang_da_xu_ly, dang_hoat_dong, thoi_gian_tao
            """,
            tuple(tham_so),
            lay_mot=True,
        )
        return _chuan_hoa_chi_tieu_dinh_ky(row) if row else None

    def xoa_chi_tieu_dinh_ky(self, ma: int) -> bool:
        row = self._thuc_thi(
            "DELETE FROM public.chi_tieu_dinh_ky WHERE ma = %s RETURNING ma",
            (ma,),
            lay_mot=True,
        )
        return row is not None

    def cap_nhat_ngan_sach(self, thang_nam: str, han_muc_thang: int) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.ngan_sach_chi_tieu (thang_nam, han_muc_thang, thoi_gian_cap_nhat)
            VALUES (%s, %s, NOW())
            ON CONFLICT (thang_nam) DO UPDATE
            SET han_muc_thang = EXCLUDED.han_muc_thang,
                thoi_gian_cap_nhat = NOW()
            RETURNING ma, thang_nam, han_muc_thang, thoi_gian_cap_nhat
            """,
            (thang_nam, han_muc_thang),
            lay_mot=True,
        )
        assert row is not None
        return _chuan_hoa_ngan_sach(row)

    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int:
        row = self._thuc_thi(
            "SELECT han_muc_thang FROM public.ngan_sach_chi_tieu WHERE thang_nam = %s",
            (thang_nam,),
            lay_mot=True,
        )
        if row:
            return int(row["han_muc_thang"])
        row_truoc = self._thuc_thi(
            """
            SELECT han_muc_thang
            FROM public.ngan_sach_chi_tieu
            WHERE thang_nam < %s
            ORDER BY thang_nam DESC
            LIMIT 1
            """,
            (thang_nam,),
            lay_mot=True,
        )
        return int(row_truoc["han_muc_thang"]) if row_truoc else _HAN_MUC_CHI_TIEU_MAC_DINH

    def liet_ke_chi_tieu_dinh_ky(
        self, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        menh_de = "WHERE dang_hoat_dong = TRUE" if chi_dang_hoat_dong else ""
        rows = self._thuc_thi(
            f"""
            SELECT ma, mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi,
                   thang_da_xu_ly, dang_hoat_dong, thoi_gian_tao
            FROM public.chi_tieu_dinh_ky
            {menh_de}
            ORDER BY ngay_trong_thang ASC, ma ASC
            """
        )
        return [_chuan_hoa_chi_tieu_dinh_ky(r) for r in rows]

    def lay_chi_tieu_dinh_ky_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        row = self._thuc_thi(
            """
            SELECT ma, mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi,
                   thang_da_xu_ly, dang_hoat_dong, thoi_gian_tao
            FROM public.chi_tieu_dinh_ky
            WHERE ma = %s
            """,
            (ma,),
            lay_mot=True,
        )
        return _chuan_hoa_chi_tieu_dinh_ky(row) if row else None

    def tao_chi_tieu_dinh_ky(
        self,
        mo_ta: str,
        so_tien: int,
        danh_muc: str,
        ngay_trong_thang: int,
        tu_dong_ghi: bool = False,
    ) -> dict[str, Any]:
        row = self._thuc_thi(
            """
            INSERT INTO public.chi_tieu_dinh_ky
                (mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING ma, mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi,
                      thang_da_xu_ly, dang_hoat_dong, thoi_gian_tao
            """,
            (mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi),
            lay_mot=True,
        )
        assert row is not None
        return _chuan_hoa_chi_tieu_dinh_ky(row)

    def cap_nhat_chi_tieu_dinh_ky(
        self, ma: int, cap_nhat: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        hop_le = {k: v for k, v in cap_nhat.items() if k in _TRUONG_CAP_NHAT_CHI_TIEU_DINH_KY}
        if not hop_le:
            return self.lay_chi_tieu_dinh_ky_theo_ma(ma)
        cac_gan = [f"{cot} = %s" for cot in hop_le]
        tham_so = list(hop_le.values()) + [ma]
        row = self._thuc_thi(
            f"""
            UPDATE public.chi_tieu_dinh_ky
            SET {', '.join(cac_gan)}
            WHERE ma = %s
            RETURNING ma, mo_ta, so_tien, danh_muc, ngay_trong_thang, tu_dong_ghi,
                      thang_da_xu_ly, dang_hoat_dong, thoi_gian_tao
            """,
            tuple(tham_so),
            lay_mot=True,
        )
        return _chuan_hoa_chi_tieu_dinh_ky(row) if row else None

    def xoa_chi_tieu_dinh_ky(self, ma: int) -> bool:
        row = self._thuc_thi(
            "DELETE FROM public.chi_tieu_dinh_ky WHERE ma = %s RETURNING ma",
            (ma,),
            lay_mot=True,
        )
        return row is not None

    def lay_nguoi_dung_theo_ten(self, ten_dang_nhap: str) -> Optional[dict[str, Any]]:
        ten_chuan = ten_dang_nhap.strip().lower()
        row = self._thuc_thi(
            """
            SELECT ma, ten_dang_nhap, mat_khau_bam, ten_hien_thi, vai_tro,
                   dang_hoat_dong, phien_ban_token, so_lan_nhap_sai,
                   khoa_dang_nhap_den, lan_dang_nhap_gan_nhat, thoi_gian_tao
            FROM public.nguoi_dung
            WHERE ten_dang_nhap = %s
            LIMIT 1
            """,
            (ten_chuan,),
            lay_mot=True,
        )
        return _chuan_hoa_nguoi_dung(row) if row else None

    def lay_nguoi_dung_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        row = self._thuc_thi(
            """
            SELECT ma, ten_dang_nhap, mat_khau_bam, ten_hien_thi, vai_tro,
                   dang_hoat_dong, phien_ban_token, so_lan_nhap_sai,
                   khoa_dang_nhap_den, lan_dang_nhap_gan_nhat, thoi_gian_tao
            FROM public.nguoi_dung
            WHERE ma = %s
            LIMIT 1
            """,
            (ma,),
            lay_mot=True,
        )
        return _chuan_hoa_nguoi_dung(row) if row else None

    def tao_nguoi_dung(
        self,
        ten_dang_nhap: str,
        mat_khau_bam: str,
        ten_hien_thi: str = "Chủ nhân",
        vai_tro: str = "quan_tri",
    ) -> dict[str, Any]:
        ten_chuan = ten_dang_nhap.strip().lower()
        row = self._thuc_thi(
            """
            INSERT INTO public.nguoi_dung
                (ten_dang_nhap, mat_khau_bam, ten_hien_thi, vai_tro)
            VALUES (%s, %s, %s, %s)
            RETURNING ma, ten_dang_nhap, mat_khau_bam, ten_hien_thi, vai_tro,
                      dang_hoat_dong, phien_ban_token, so_lan_nhap_sai,
                      khoa_dang_nhap_den, lan_dang_nhap_gan_nhat, thoi_gian_tao
            """,
            (ten_chuan, mat_khau_bam, ten_hien_thi, vai_tro),
            lay_mot=True,
        )
        assert row is not None
        return _chuan_hoa_nguoi_dung(row)

    def cap_nhat_dang_nhap_sai(
        self,
        ma: int,
        so_lan_nhap_sai: int,
        khoa_dang_nhap_den: Optional[datetime],
    ) -> Optional[dict[str, Any]]:
        row = self._thuc_thi(
            """
            UPDATE public.nguoi_dung
            SET so_lan_nhap_sai = %s,
                khoa_dang_nhap_den = %s
            WHERE ma = %s
            RETURNING ma, ten_dang_nhap, mat_khau_bam, ten_hien_thi, vai_tro,
                      dang_hoat_dong, phien_ban_token, so_lan_nhap_sai,
                      khoa_dang_nhap_den, lan_dang_nhap_gan_nhat, thoi_gian_tao
            """,
            (so_lan_nhap_sai, khoa_dang_nhap_den, ma),
            lay_mot=True,
        )
        return _chuan_hoa_nguoi_dung(row) if row else None

    def cap_nhat_dang_nhap_thanh_cong(self, ma: int) -> Optional[dict[str, Any]]:
        row = self._thuc_thi(
            """
            UPDATE public.nguoi_dung
            SET so_lan_nhap_sai = 0,
                khoa_dang_nhap_den = NULL,
                lan_dang_nhap_gan_nhat = now()
            WHERE ma = %s
            RETURNING ma, ten_dang_nhap, mat_khau_bam, ten_hien_thi, vai_tro,
                      dang_hoat_dong, phien_ban_token, so_lan_nhap_sai,
                      khoa_dang_nhap_den, lan_dang_nhap_gan_nhat, thoi_gian_tao
            """,
            (ma,),
            lay_mot=True,
        )
        return _chuan_hoa_nguoi_dung(row) if row else None

    def tang_phien_ban_token(self, ma: int) -> Optional[dict[str, Any]]:
        row = self._thuc_thi(
            """
            UPDATE public.nguoi_dung
            SET phien_ban_token = phien_ban_token + 1
            WHERE ma = %s
            RETURNING ma, ten_dang_nhap, mat_khau_bam, ten_hien_thi, vai_tro,
                      dang_hoat_dong, phien_ban_token, so_lan_nhap_sai,
                      khoa_dang_nhap_den, lan_dang_nhap_gan_nhat, thoi_gian_tao
            """,
            (ma,),
            lay_mot=True,
        )
        return _chuan_hoa_nguoi_dung(row) if row else None


class KhoSupabase(KhoDuLieu):
    """Truy vấn Supabase qua supabase-py (HTTPS API)."""

    ten_che_do = "supabase_api"

    def __init__(self, supabase_url: str, supabase_key: str) -> None:
        from supabase import create_client

        self._client = create_client(supabase_url, supabase_key)

    def lay_tin_nhan(self, gioi_han: int = 100) -> list[dict[str, Any]]:
        res = (
            self._client.table("tin_nhan")
            .select("ma, vai_tro, noi_dung, du_lieu_kem, thoi_gian_tao")
            .order("thoi_gian_tao", desc=True)
            .order("ma", desc=True)
            .limit(gioi_han)
            .execute()
        )
        rows = list(reversed(res.data or []))
        for r in rows:
            r["thoi_gian_tao"] = _chuyen_thoi_gian(r["thoi_gian_tao"])
        return rows

    def luu_tin_nhan(
        self,
        vai_tro: str,
        noi_dung: str,
        du_lieu_kem: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"vai_tro": vai_tro, "noi_dung": noi_dung}
        if du_lieu_kem is not None:
            payload["du_lieu_kem"] = du_lieu_kem
        res = self._client.table("tin_nhan").insert(payload).execute()
        row = dict(res.data[0])
        row["thoi_gian_tao"] = _chuyen_thoi_gian(row["thoi_gian_tao"])
        return row

    def da_gui_nhac_thoi_quen_hom_nay(self, ngay: date) -> bool:
        res = (
            self._client.table("tin_nhan")
            .select("ma")
            .eq("vai_tro", "tro_ly")
            .contains("du_lieu_kem", [{"loai": "nhac_thoi_quen_21h", "ngay": ngay.isoformat()}])
            .limit(1)
            .execute()
        )
        return bool(res.data)

    def lay_nhac_nho(self, trang_thai: Optional[str] = None) -> list[dict[str, Any]]:
        q = self._client.table("nhac_nho").select(
            "ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao"
        )
        if trang_thai:
            q = q.eq("trang_thai", trang_thai)
        res = q.order("thoi_gian_nhac", desc=False).execute()
        rows = []
        for r in res.data or []:
            item = dict(r)
            item["thoi_gian_nhac"] = _chuyen_thoi_gian(item["thoi_gian_nhac"])
            item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
            rows.append(item)
        return rows

    def lay_nhac_nho_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        res = (
            self._client.table("nhac_nho")
            .select("ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao")
            .eq("ma", ma)
            .limit(1)
            .execute()
        )
        if not res.data:
            return None
        item = dict(res.data[0])
        item["thoi_gian_nhac"] = _chuyen_thoi_gian(item["thoi_gian_nhac"])
        item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
        return item

    def tao_nhac_nho(
        self, cong_viec: str, thoi_gian_nhac: datetime, quy_tac_lap: str
    ) -> dict[str, Any]:
        res = (
            self._client.table("nhac_nho")
            .insert(
                {
                    "cong_viec": cong_viec,
                    "thoi_gian_nhac": chuan_hoa_gio_vn(thoi_gian_nhac).isoformat(),
                    "quy_tac_lap": quy_tac_lap,
                }
            )
            .execute()
        )
        item = dict(res.data[0])
        item["thoi_gian_nhac"] = _chuyen_thoi_gian(item["thoi_gian_nhac"])
        item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
        return item

    def cap_nhat_nhac_nho(
        self,
        ma: int,
        trang_thai: str,
        thoi_gian_nhac: Optional[datetime] = None,
        cong_viec: Optional[str] = None,
        quy_tac_lap: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        du_lieu: dict[str, Any] = {"trang_thai": trang_thai}
        if thoi_gian_nhac is not None:
            du_lieu["thoi_gian_nhac"] = chuan_hoa_gio_vn(thoi_gian_nhac).isoformat()
        if cong_viec is not None:
            du_lieu["cong_viec"] = cong_viec
        if quy_tac_lap is not None:
            du_lieu["quy_tac_lap"] = quy_tac_lap
        res = (
            self._client.table("nhac_nho").update(du_lieu).eq("ma", ma).execute()
        )
        if not res.data:
            return None
        item = dict(res.data[0])
        item["thoi_gian_nhac"] = _chuyen_thoi_gian(item["thoi_gian_nhac"])
        item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
        return item

    def xoa_nhac_nho(self, ma: int) -> bool:
        res = self._client.table("nhac_nho").delete().eq("ma", ma).execute()
        return bool(res.data)

    def lay_thoi_quen(
        self, ngay_kiem_tra: date, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        q = self._client.table("thoi_quen").select(
            "ma, ten_thoi_quen, muc_tieu_ngay, chuoi_hien_tai, chuoi_ky_luc, dang_hoat_dong, thoi_gian_tao"
        )
        if chi_dang_hoat_dong:
            q = q.eq("dang_hoat_dong", True)
        res = q.order("ma", desc=False).execute()

        nhat_ky = (
            self._client.table("nhat_ky_thoi_quen")
            .select("ma_thoi_quen, da_hoan_thanh")
            .eq("ngay_ghi_nhan", ngay_kiem_tra.isoformat())
            .execute()
        )
        trang_thai_ngay = {
            r["ma_thoi_quen"]: bool(r["da_hoan_thanh"]) for r in (nhat_ky.data or [])
        }
        ket_qua = []
        for r in res.data or []:
            item = dict(r)
            item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
            item["da_hoan_thanh_hom_nay"] = trang_thai_ngay.get(item["ma"], False)
            ket_qua.append(item)
        return ket_qua

    def tao_thoi_quen(self, ten_thoi_quen: str, muc_tieu_ngay: int) -> dict[str, Any]:
        res = (
            self._client.table("thoi_quen")
            .insert({"ten_thoi_quen": ten_thoi_quen, "muc_tieu_ngay": muc_tieu_ngay})
            .execute()
        )
        item = dict(res.data[0])
        item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
        item["da_hoan_thanh_hom_nay"] = False
        return item

    def ghi_nhan_thoi_quen(
        self,
        ma_thoi_quen: int,
        ngay_ghi_nhan: date,
        da_hoan_thanh: bool,
        ghi_chu: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        tq_res = (
            self._client.table("thoi_quen")
            .select("ma, chuoi_ky_luc")
            .eq("ma", ma_thoi_quen)
            .limit(1)
            .execute()
        )
        if not tq_res.data:
            return None
        ky_luc_cu = int(tq_res.data[0]["chuoi_ky_luc"])

        self._client.table("nhat_ky_thoi_quen").upsert(
            {
                "ma_thoi_quen": ma_thoi_quen,
                "ngay_ghi_nhan": ngay_ghi_nhan.isoformat(),
                "da_hoan_thanh": da_hoan_thanh,
                "ghi_chu": ghi_chu,
            },
            on_conflict="ma_thoi_quen,ngay_ghi_nhan",
        ).execute()

        logs = (
            self._client.table("nhat_ky_thoi_quen")
            .select("ngay_ghi_nhan")
            .eq("ma_thoi_quen", ma_thoi_quen)
            .eq("da_hoan_thanh", True)
            .execute()
        )
        cac_ngay = [_chuyen_ngay(r["ngay_ghi_nhan"]) for r in (logs.data or [])]
        chuoi_hien_tai, ky_luc_tinh = tinh_chuoi_tu_ngay(
            cac_ngay, ngay_moc=ngay_hom_nay_vn()
        )
        ky_luc_moi = max(ky_luc_cu, ky_luc_tinh)

        upd = (
            self._client.table("thoi_quen")
            .update({"chuoi_hien_tai": chuoi_hien_tai, "chuoi_ky_luc": ky_luc_moi})
            .eq("ma", ma_thoi_quen)
            .execute()
        )
        item = dict(upd.data[0])
        item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
        item["da_hoan_thanh_hom_nay"] = da_hoan_thanh
        return item

    def xoa_thoi_quen(self, ma: int) -> bool:
        res = self._client.table("thoi_quen").delete().eq("ma", ma).execute()
        return bool(res.data)

    def lay_ke_hoach(
        self,
        loai_ke_hoach: Optional[str] = None,
        ngay_muc_tieu: Optional[date] = None,
        trang_thai: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        q = self._client.table("ke_hoach").select(_COT_KE_HOACH)
        if loai_ke_hoach:
            q = q.eq("loai_ke_hoach", loai_ke_hoach)
        if ngay_muc_tieu is not None:
            q = q.eq("ngay_muc_tieu", ngay_muc_tieu.isoformat())
        if trang_thai == "chua_xong":
            q = q.eq("da_hoan_thanh", False)
        elif trang_thai == "da_xong":
            q = q.eq("da_hoan_thanh", True)
        res = q.execute()
        return sap_xep_ke_hoach([_chuan_hoa_ke_hoach(r) for r in (res.data or [])])

    def lay_ke_hoach_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        res = (
            self._client.table("ke_hoach")
            .select(_COT_KE_HOACH)
            .eq("ma", ma)
            .limit(1)
            .execute()
        )
        return _chuan_hoa_ke_hoach(res.data[0]) if res.data else None

    def tao_ke_hoach(
        self,
        tieu_de: str,
        loai_ke_hoach: str = "ngay",
        ngay_muc_tieu: Optional[date] = None,
        muc_do_uu_tien: str = "trung_binh",
        mo_ta: Optional[str] = None,
        gio_bat_dau: Optional[time] = None,
        gio_ket_thuc: Optional[time] = None,
    ) -> dict[str, Any]:
        ngay_chuan = chuan_hoa_ngay_muc_tieu(loai_ke_hoach, ngay_muc_tieu)
        res = (
            self._client.table("ke_hoach")
            .insert(
                {
                    "tieu_de": tieu_de,
                    "mo_ta": mo_ta,
                    "loai_ke_hoach": loai_ke_hoach,
                    "ngay_muc_tieu": ngay_chuan.isoformat(),
                    "gio_bat_dau": gio_bat_dau.strftime("%H:%M:%S") if gio_bat_dau else None,
                    "gio_ket_thuc": gio_ket_thuc.strftime("%H:%M:%S") if gio_ket_thuc else None,
                    "muc_do_uu_tien": muc_do_uu_tien,
                }
            )
            .execute()
        )
        return _chuan_hoa_ke_hoach(res.data[0])

    def cap_nhat_ke_hoach(
        self, ma: int, du_lieu: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        hien_co = self.lay_ke_hoach_theo_ma(ma)
        if hien_co is None:
            return None
        truong_moi = _tinh_truong_cap_nhat_ke_hoach(hien_co, du_lieu)
        if not truong_moi:
            return hien_co
        du_lieu_gui: dict[str, Any] = {}
        for k, v in truong_moi.items():
            if isinstance(v, (date, datetime)):
                du_lieu_gui[k] = v.isoformat()
            elif isinstance(v, time):
                du_lieu_gui[k] = v.strftime("%H:%M:%S")
            else:
                du_lieu_gui[k] = v
        res = self._client.table("ke_hoach").update(du_lieu_gui).eq("ma", ma).execute()
        if not res.data:
            return None
        return _chuan_hoa_ke_hoach(res.data[0])

    def xoa_ke_hoach(self, ma: int) -> bool:
        res = self._client.table("ke_hoach").delete().eq("ma", ma).execute()
        return bool(res.data)

    def luu_thiet_bi_thong_bao(
        self,
        dia_chi_push: str,
        khoa_p256dh: str,
        khoa_auth: str,
        ten_thiet_bi: Optional[str] = None,
    ) -> dict[str, Any]:
        res = (
            self._client.table("thiet_bi_thong_bao")
            .upsert(
                {
                    "dia_chi_push": dia_chi_push,
                    "khoa_p256dh": khoa_p256dh,
                    "khoa_auth": khoa_auth,
                    "ten_thiet_bi": ten_thiet_bi,
                },
                on_conflict="dia_chi_push",
            )
            .execute()
        )
        item = dict(res.data[0])
        item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
        return item

    def lay_thiet_bi_thong_bao(self) -> list[dict[str, Any]]:
        res = (
            self._client.table("thiet_bi_thong_bao")
            .select("ma, dia_chi_push, khoa_p256dh, khoa_auth, ten_thiet_bi, thoi_gian_tao")
            .order("ma", desc=False)
            .execute()
        )
        return [dict(r) for r in (res.data or [])]

    def lay_nhac_nho_den_han(self, moc_thoi_gian: datetime) -> list[dict[str, Any]]:
        res = (
            self._client.table("nhac_nho")
            .select("ma, cong_viec, thoi_gian_nhac, quy_tac_lap, trang_thai, thoi_gian_tao")
            .eq("trang_thai", "cho_nhac")
            .lte("thoi_gian_nhac", chuan_hoa_gio_vn(moc_thoi_gian).isoformat())
            .order("thoi_gian_nhac", desc=False)
            .execute()
        )
        rows = []
        for r in res.data or []:
            item = dict(r)
            item["thoi_gian_nhac"] = _chuyen_thoi_gian(item["thoi_gian_nhac"])
            item["thoi_gian_tao"] = _chuyen_thoi_gian(item["thoi_gian_tao"])
            rows.append(item)
        return rows

    def xoa_thiet_bi_theo_dia_chi(self, dia_chi_push: str) -> bool:
        res = (
            self._client.table("thiet_bi_thong_bao")
            .delete()
            .eq("dia_chi_push", dia_chi_push)
            .execute()
        )
        return bool(res.data)

    def lay_nhat_ky_thoi_quen(
        self, tu_ngay: date, den_ngay: date
    ) -> list[dict[str, Any]]:
        res = (
            self._client.table("nhat_ky_thoi_quen")
            .select("ma_thoi_quen, ngay_ghi_nhan, da_hoan_thanh")
            .gte("ngay_ghi_nhan", tu_ngay.isoformat())
            .lte("ngay_ghi_nhan", den_ngay.isoformat())
            .eq("da_hoan_thanh", True)
            .order("ngay_ghi_nhan", desc=False)
            .execute()
        )
        return [
            {
                "ma_thoi_quen": int(r["ma_thoi_quen"]),
                "ngay_ghi_nhan": _chuyen_ngay(r["ngay_ghi_nhan"]),
                "da_hoan_thanh": bool(r["da_hoan_thanh"]),
            }
            for r in (res.data or [])
        ]

    def lay_du_lieu_kem_gan_nhat(self, loai_muc: str) -> Optional[dict[str, Any]]:
        res = (
            self._client.table("tin_nhan")
            .select("ma, du_lieu_kem, thoi_gian_tao")
            .eq("vai_tro", "tro_ly")
            .contains("du_lieu_kem", [{"loai": loai_muc}])
            .order("thoi_gian_tao", desc=True)
            .order("ma", desc=True)
            .limit(1)
            .execute()
        )
        if not res.data:
            return None
        row = res.data[0]
        for muc in row.get("du_lieu_kem") or []:
            if isinstance(muc, dict) and muc.get("loai") == loai_muc:
                kq = dict(muc)
                kq["thoi_gian_tao"] = _chuyen_thoi_gian(row["thoi_gian_tao"])
                return kq
        return None

    def lay_cai_dat_vi_tri(self) -> dict[str, Any]:
        res = (
            self._client.table("cai_dat_nguoi_dung")
            .select("vi_do, kinh_do, ten_vi_tri, bat_nhac_thoi_tiet, thoi_gian_cap_nhat")
            .eq("ma", "mac_dinh")
            .limit(1)
            .execute()
        )
        return _chuan_hoa_vi_tri(res.data[0])

    def ghi_nhan_nhip_tim_cron(self) -> datetime:
        moc = gio_hien_tai_vn()
        moc_iso = moc.isoformat()
        hien_co = (
            self._client.table("cai_dat_nguoi_dung")
            .select("ma")
            .eq("ma", "mac_dinh")
            .limit(1)
            .execute()
        )
        if hien_co.data:
            self._client.table("cai_dat_nguoi_dung").update(
                {"lan_quet_cron_gan_nhat": moc_iso}
            ).eq("ma", "mac_dinh").execute()
        else:
            mac_dinh = _vi_tri_mac_dinh()
            self._client.table("cai_dat_nguoi_dung").upsert(
                {
                    "ma": "mac_dinh",
                    "vi_do": mac_dinh["vi_do"],
                    "kinh_do": mac_dinh["kinh_do"],
                    "ten_vi_tri": mac_dinh["ten_vi_tri"],
                    "bat_nhac_thoi_tiet": mac_dinh["bat_nhac_thoi_tiet"],
                    "lan_quet_cron_gan_nhat": moc_iso,
                    "thoi_gian_cap_nhat": moc_iso,
                },
                on_conflict="ma",
            ).execute()
        return moc

    def lay_nhip_tim_cron(self) -> Optional[datetime]:
        res = (
            self._client.table("cai_dat_nguoi_dung")
            .select("lan_quet_cron_gan_nhat")
            .eq("ma", "mac_dinh")
            .limit(1)
            .execute()
        )
        if not res.data or res.data[0].get("lan_quet_cron_gan_nhat") is None:
            return None
        return _chuyen_thoi_gian(res.data[0]["lan_quet_cron_gan_nhat"])

    def tao_chi_tieu(
        self,
        so_tien: int,
        danh_muc: str,
        mo_ta: str,
        ngay_chi: date,
    ) -> dict[str, Any]:
        res = (
            self._client.table("chi_tieu")
            .insert(
                {
                    "so_tien": so_tien,
                    "danh_muc": danh_muc,
                    "mo_ta": mo_ta,
                    "ngay_chi": ngay_chi.isoformat(),
                }
            )
            .execute()
        )
        return _chuan_hoa_chi_tieu(res.data[0])

    def liet_ke_chi_tieu(
        self,
        ngay: Optional[date] = None,
        thang: Optional[str] = None,
        danh_muc: Optional[str] = None,
        gioi_han: int = 50,
    ) -> list[dict[str, Any]]:
        query = (
            self._client.table("chi_tieu")
            .select("ma, so_tien, danh_muc, mo_ta, ngay_chi, thoi_gian_tao")
            .order("ngay_chi", desc=True)
            .order("ma", desc=True)
        )
        if ngay is not None:
            query = query.eq("ngay_chi", ngay.isoformat())
        elif thang is not None:
            ngay_dau, ngay_sau = _khoang_ngay_theo_thang(thang)
            query = query.gte("ngay_chi", ngay_dau.isoformat()).lt(
                "ngay_chi", ngay_sau.isoformat()
            )
        if danh_muc is not None:
            query = query.eq("danh_muc", danh_muc)
        res = query.limit(max(1, gioi_han)).execute()
        return [_chuan_hoa_chi_tieu(r) for r in (res.data or [])]

    def cap_nhat_chi_tieu(self, ma: int, cap_nhat: dict[str, Any]) -> Optional[dict[str, Any]]:
        du_lieu = {}
        for khoa, gia_tri in cap_nhat.items():
            if khoa not in _TRUONG_CAP_NHAT_CHI_TIEU:
                continue
            du_lieu[khoa] = gia_tri.isoformat() if isinstance(gia_tri, date) else gia_tri
        if not du_lieu:
            res = self._client.table("chi_tieu").select("*").eq("ma", ma).limit(1).execute()
            return _chuan_hoa_chi_tieu(res.data[0]) if res.data else None
        res = self._client.table("chi_tieu").update(du_lieu).eq("ma", ma).execute()
        return _chuan_hoa_chi_tieu(res.data[0]) if res.data else None

    def xoa_chi_tieu(self, ma: int) -> bool:
        res = self._client.table("chi_tieu").delete().eq("ma", ma).execute()
        return bool(res.data)

    def lay_hoac_tao_ngan_sach(self, thang_nam: str) -> dict[str, Any]:
        res = (
            self._client.table("ngan_sach_chi_tieu")
            .select("*")
            .eq("thang_nam", thang_nam)
            .limit(1)
            .execute()
        )
        if res.data:
            return _chuan_hoa_ngan_sach(res.data[0])
        res_moi = (
            self._client.table("ngan_sach_chi_tieu")
            .upsert(
                {
                    "thang_nam": thang_nam,
                    "han_muc_thang": _HAN_MUC_CHI_TIEU_MAC_DINH,
                    "thoi_gian_cap_nhat": gio_hien_tai_vn().isoformat(),
                },
                on_conflict="thang_nam",
            )
            .execute()
        )
        return _chuan_hoa_ngan_sach(res_moi.data[0])

    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int:
        res = (
            self._client.table("ngan_sach_chi_tieu")
            .select("han_muc_thang")
            .eq("thang_nam", thang_nam)
            .limit(1)
            .execute()
        )
        if res.data:
            return int(res.data[0]["han_muc_thang"])
        res_truoc = (
            self._client.table("ngan_sach_chi_tieu")
            .select("han_muc_thang")
            .lt("thang_nam", thang_nam)
            .order("thang_nam", desc=True)
            .limit(1)
            .execute()
        )
        if res_truoc.data:
            return int(res_truoc.data[0]["han_muc_thang"])
        return _HAN_MUC_CHI_TIEU_MAC_DINH

    def cap_nhat_ngan_sach(self, thang_nam: str, han_muc_thang: int) -> dict[str, Any]:
        res = (
            self._client.table("ngan_sach_chi_tieu")
            .upsert(
                {
                    "thang_nam": thang_nam,
                    "han_muc_thang": han_muc_thang,
                    "thoi_gian_cap_nhat": gio_hien_tai_vn().isoformat(),
                },
                on_conflict="thang_nam",
            )
            .execute()
        )
        return _chuan_hoa_ngan_sach(res.data[0])

    def liet_ke_chi_tieu_dinh_ky(
        self, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        query = (
            self._client.table("chi_tieu_dinh_ky")
            .select("*")
            .order("ngay_trong_thang", desc=False)
            .order("ma", desc=False)
        )
        if chi_dang_hoat_dong:
            query = query.eq("dang_hoat_dong", True)
        res = query.execute()
        return [_chuan_hoa_chi_tieu_dinh_ky(r) for r in (res.data or [])]

    def lay_chi_tieu_dinh_ky_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        res = (
            self._client.table("chi_tieu_dinh_ky")
            .select("*")
            .eq("ma", ma)
            .limit(1)
            .execute()
        )
        return _chuan_hoa_chi_tieu_dinh_ky(res.data[0]) if res.data else None

    def tao_chi_tieu_dinh_ky(
        self,
        mo_ta: str,
        so_tien: int,
        danh_muc: str,
        ngay_trong_thang: int,
        tu_dong_ghi: bool = False,
    ) -> dict[str, Any]:
        res = (
            self._client.table("chi_tieu_dinh_ky")
            .insert(
                {
                    "mo_ta": mo_ta,
                    "so_tien": so_tien,
                    "danh_muc": danh_muc,
                    "ngay_trong_thang": ngay_trong_thang,
                    "tu_dong_ghi": tu_dong_ghi,
                }
            )
            .execute()
        )
        return _chuan_hoa_chi_tieu_dinh_ky(res.data[0])

    def cap_nhat_chi_tieu_dinh_ky(
        self, ma: int, cap_nhat: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        hop_le = {k: v for k, v in cap_nhat.items() if k in _TRUONG_CAP_NHAT_CHI_TIEU_DINH_KY}
        if not hop_le:
            return self.lay_chi_tieu_dinh_ky_theo_ma(ma)
        res = self._client.table("chi_tieu_dinh_ky").update(hop_le).eq("ma", ma).execute()
        return _chuan_hoa_chi_tieu_dinh_ky(res.data[0]) if res.data else None

    def xoa_chi_tieu_dinh_ky(self, ma: int) -> bool:
        res = self._client.table("chi_tieu_dinh_ky").delete().eq("ma", ma).execute()
        return bool(res.data) if res.data else _vi_tri_mac_dinh()

    def cap_nhat_cai_dat_vi_tri(
        self,
        vi_do: float,
        kinh_do: float,
        ten_vi_tri: str,
        bat_nhac_thoi_tiet: bool = True,
    ) -> dict[str, Any]:
        res = (
            self._client.table("cai_dat_nguoi_dung")
            .upsert(
                {
                    "ma": "mac_dinh",
                    "vi_do": vi_do,
                    "kinh_do": kinh_do,
                    "ten_vi_tri": ten_vi_tri,
                    "bat_nhac_thoi_tiet": bat_nhac_thoi_tiet,
                    "thoi_gian_cap_nhat": gio_hien_tai_vn().isoformat(),
                },
                on_conflict="ma",
            )
            .execute()
        )
        return _chuan_hoa_vi_tri(res.data[0])

    def ghi_nhan_nhip_tim_cron(self) -> datetime:
        moc = gio_hien_tai_vn()
        moc_iso = moc.isoformat()
        hien_co = (
            self._client.table("cai_dat_nguoi_dung")
            .select("ma")
            .eq("ma", "mac_dinh")
            .limit(1)
            .execute()
        )
        if hien_co.data:
            self._client.table("cai_dat_nguoi_dung").update(
                {"lan_quet_cron_gan_nhat": moc_iso}
            ).eq("ma", "mac_dinh").execute()
        else:
            mac_dinh = _vi_tri_mac_dinh()
            self._client.table("cai_dat_nguoi_dung").upsert(
                {
                    "ma": "mac_dinh",
                    "vi_do": mac_dinh["vi_do"],
                    "kinh_do": mac_dinh["kinh_do"],
                    "ten_vi_tri": mac_dinh["ten_vi_tri"],
                    "bat_nhac_thoi_tiet": mac_dinh["bat_nhac_thoi_tiet"],
                    "lan_quet_cron_gan_nhat": moc_iso,
                    "thoi_gian_cap_nhat": moc_iso,
                },
                on_conflict="ma",
            ).execute()
        return moc

    def lay_nhip_tim_cron(self) -> Optional[datetime]:
        res = (
            self._client.table("cai_dat_nguoi_dung")
            .select("lan_quet_cron_gan_nhat")
            .eq("ma", "mac_dinh")
            .limit(1)
            .execute()
        )
        if not res.data or res.data[0].get("lan_quet_cron_gan_nhat") is None:
            return None
        return _chuyen_thoi_gian(res.data[0]["lan_quet_cron_gan_nhat"])

    def tao_chi_tieu(
        self,
        so_tien: int,
        danh_muc: str,
        mo_ta: str,
        ngay_chi: date,
    ) -> dict[str, Any]:
        res = (
            self._client.table("chi_tieu")
            .insert(
                {
                    "so_tien": so_tien,
                    "danh_muc": danh_muc,
                    "mo_ta": mo_ta,
                    "ngay_chi": ngay_chi.isoformat(),
                }
            )
            .execute()
        )
        return _chuan_hoa_chi_tieu(res.data[0])

    def liet_ke_chi_tieu(
        self,
        ngay: Optional[date] = None,
        thang: Optional[str] = None,
        danh_muc: Optional[str] = None,
        gioi_han: int = 50,
    ) -> list[dict[str, Any]]:
        query = (
            self._client.table("chi_tieu")
            .select("ma, so_tien, danh_muc, mo_ta, ngay_chi, thoi_gian_tao")
            .order("ngay_chi", desc=True)
            .order("ma", desc=True)
        )
        if ngay is not None:
            query = query.eq("ngay_chi", ngay.isoformat())
        elif thang is not None:
            ngay_dau, ngay_sau = _khoang_ngay_theo_thang(thang)
            query = query.gte("ngay_chi", ngay_dau.isoformat()).lt(
                "ngay_chi", ngay_sau.isoformat()
            )
        if danh_muc is not None:
            query = query.eq("danh_muc", danh_muc)
        res = query.limit(max(1, gioi_han)).execute()
        return [_chuan_hoa_chi_tieu(r) for r in (res.data or [])]

    def cap_nhat_chi_tieu(self, ma: int, cap_nhat: dict[str, Any]) -> Optional[dict[str, Any]]:
        du_lieu = {}
        for khoa, gia_tri in cap_nhat.items():
            if khoa not in _TRUONG_CAP_NHAT_CHI_TIEU:
                continue
            du_lieu[khoa] = gia_tri.isoformat() if isinstance(gia_tri, date) else gia_tri
        if not du_lieu:
            res = self._client.table("chi_tieu").select("*").eq("ma", ma).limit(1).execute()
            return _chuan_hoa_chi_tieu(res.data[0]) if res.data else None
        res = self._client.table("chi_tieu").update(du_lieu).eq("ma", ma).execute()
        return _chuan_hoa_chi_tieu(res.data[0]) if res.data else None

    def xoa_chi_tieu(self, ma: int) -> bool:
        res = self._client.table("chi_tieu").delete().eq("ma", ma).execute()
        return bool(res.data)

    def lay_hoac_tao_ngan_sach(self, thang_nam: str) -> dict[str, Any]:
        res = (
            self._client.table("ngan_sach_chi_tieu")
            .select("*")
            .eq("thang_nam", thang_nam)
            .limit(1)
            .execute()
        )
        if res.data:
            return _chuan_hoa_ngan_sach(res.data[0])
        res_moi = (
            self._client.table("ngan_sach_chi_tieu")
            .upsert(
                {
                    "thang_nam": thang_nam,
                    "han_muc_thang": _HAN_MUC_CHI_TIEU_MAC_DINH,
                    "thoi_gian_cap_nhat": gio_hien_tai_vn().isoformat(),
                },
                on_conflict="thang_nam",
            )
            .execute()
        )
        return _chuan_hoa_ngan_sach(res_moi.data[0])

    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int:
        res = (
            self._client.table("ngan_sach_chi_tieu")
            .select("han_muc_thang")
            .eq("thang_nam", thang_nam)
            .limit(1)
            .execute()
        )
        if res.data:
            return int(res.data[0]["han_muc_thang"])
        res_truoc = (
            self._client.table("ngan_sach_chi_tieu")
            .select("han_muc_thang")
            .lt("thang_nam", thang_nam)
            .order("thang_nam", desc=True)
            .limit(1)
            .execute()
        )
        if res_truoc.data:
            return int(res_truoc.data[0]["han_muc_thang"])
        return _HAN_MUC_CHI_TIEU_MAC_DINH

    def cap_nhat_ngan_sach(self, thang_nam: str, han_muc_thang: int) -> dict[str, Any]:
        res = (
            self._client.table("ngan_sach_chi_tieu")
            .upsert(
                {
                    "thang_nam": thang_nam,
                    "han_muc_thang": han_muc_thang,
                    "thoi_gian_cap_nhat": gio_hien_tai_vn().isoformat(),
                },
                on_conflict="thang_nam",
            )
            .execute()
        )
        return _chuan_hoa_ngan_sach(res.data[0])

    def liet_ke_chi_tieu_dinh_ky(
        self, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        query = (
            self._client.table("chi_tieu_dinh_ky")
            .select("*")
            .order("ngay_trong_thang", desc=False)
            .order("ma", desc=False)
        )
        if chi_dang_hoat_dong:
            query = query.eq("dang_hoat_dong", True)
        res = query.execute()
        return [_chuan_hoa_chi_tieu_dinh_ky(r) for r in (res.data or [])]

    def lay_chi_tieu_dinh_ky_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        res = (
            self._client.table("chi_tieu_dinh_ky")
            .select("*")
            .eq("ma", ma)
            .limit(1)
            .execute()
        )
        return _chuan_hoa_chi_tieu_dinh_ky(res.data[0]) if res.data else None

    def tao_chi_tieu_dinh_ky(
        self,
        mo_ta: str,
        so_tien: int,
        danh_muc: str,
        ngay_trong_thang: int,
        tu_dong_ghi: bool = False,
    ) -> dict[str, Any]:
        res = (
            self._client.table("chi_tieu_dinh_ky")
            .insert(
                {
                    "mo_ta": mo_ta,
                    "so_tien": so_tien,
                    "danh_muc": danh_muc,
                    "ngay_trong_thang": ngay_trong_thang,
                    "tu_dong_ghi": tu_dong_ghi,
                }
            )
            .execute()
        )
        return _chuan_hoa_chi_tieu_dinh_ky(res.data[0])

    def cap_nhat_chi_tieu_dinh_ky(
        self, ma: int, cap_nhat: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        hop_le = {k: v for k, v in cap_nhat.items() if k in _TRUONG_CAP_NHAT_CHI_TIEU_DINH_KY}
        if not hop_le:
            return self.lay_chi_tieu_dinh_ky_theo_ma(ma)
        res = self._client.table("chi_tieu_dinh_ky").update(hop_le).eq("ma", ma).execute()
        return _chuan_hoa_chi_tieu_dinh_ky(res.data[0]) if res.data else None

    def xoa_chi_tieu_dinh_ky(self, ma: int) -> bool:
        res = self._client.table("chi_tieu_dinh_ky").delete().eq("ma", ma).execute()
        return bool(res.data)

    def lay_nguoi_dung_theo_ten(self, ten_dang_nhap: str) -> Optional[dict[str, Any]]:
        ten_chuan = ten_dang_nhap.strip().lower()
        res = (
            self._client.table("nguoi_dung")
            .select("*")
            .eq("ten_dang_nhap", ten_chuan)
            .limit(1)
            .execute()
        )
        return _chuan_hoa_nguoi_dung(res.data[0]) if res.data else None

    def lay_nguoi_dung_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        res = self._client.table("nguoi_dung").select("*").eq("ma", ma).limit(1).execute()
        return _chuan_hoa_nguoi_dung(res.data[0]) if res.data else None

    def tao_nguoi_dung(
        self,
        ten_dang_nhap: str,
        mat_khau_bam: str,
        ten_hien_thi: str = "Chủ nhân",
        vai_tro: str = "quan_tri",
    ) -> dict[str, Any]:
        ten_chuan = ten_dang_nhap.strip().lower()
        res = (
            self._client.table("nguoi_dung")
            .insert(
                {
                    "ten_dang_nhap": ten_chuan,
                    "mat_khau_bam": mat_khau_bam,
                    "ten_hien_thi": ten_hien_thi,
                    "vai_tro": vai_tro,
                }
            )
            .execute()
        )
        return _chuan_hoa_nguoi_dung(res.data[0])

    def cap_nhat_dang_nhap_sai(
        self,
        ma: int,
        so_lan_nhap_sai: int,
        khoa_dang_nhap_den: Optional[datetime],
    ) -> Optional[dict[str, Any]]:
        res = (
            self._client.table("nguoi_dung")
            .update(
                {
                    "so_lan_nhap_sai": so_lan_nhap_sai,
                    "khoa_dang_nhap_den": (
                        khoa_dang_nhap_den.isoformat() if khoa_dang_nhap_den else None
                    ),
                }
            )
            .eq("ma", ma)
            .execute()
        )
        return _chuan_hoa_nguoi_dung(res.data[0]) if res.data else None

    def cap_nhat_dang_nhap_thanh_cong(self, ma: int) -> Optional[dict[str, Any]]:
        res = (
            self._client.table("nguoi_dung")
            .update(
                {
                    "so_lan_nhap_sai": 0,
                    "khoa_dang_nhap_den": None,
                    "lan_dang_nhap_gan_nhat": gio_hien_tai_vn().isoformat(),
                }
            )
            .eq("ma", ma)
            .execute()
        )
        return _chuan_hoa_nguoi_dung(res.data[0]) if res.data else None

    def tang_phien_ban_token(self, ma: int) -> Optional[dict[str, Any]]:
        hien_co = self.lay_nguoi_dung_theo_ma(ma)
        if not hien_co:
            return None
        res = (
            self._client.table("nguoi_dung")
            .update({"phien_ban_token": hien_co["phien_ban_token"] + 1})
            .eq("ma", ma)
            .execute()
        )
        return _chuan_hoa_nguoi_dung(res.data[0]) if res.data else None


class KhoTamCucBo(KhoDuLieu):
    """Kho lưu trữ tạm trong RAM dành riêng cho kiểm thử tự động và chạy thử khi chưa nối DB."""

    ten_che_do = "tam_cuc_bo"

    def __init__(self) -> None:
        self._tin_nhan: list[dict[str, Any]] = []
        self._nhac_nho: list[dict[str, Any]] = []
        self._thoi_quen: list[dict[str, Any]] = []
        self._nhat_ky: dict[tuple[int, date], dict[str, Any]] = {}
        self._ke_hoach: list[dict[str, Any]] = []
        self._chi_tieu: list[dict[str, Any]] = []
        self._ngan_sach: dict[str, dict[str, Any]] = {}
        self._chi_tieu_dinh_ky: list[dict[str, Any]] = []
        self._nguoi_dung: list[dict[str, Any]] = []
        self._thiet_bi: dict[str, dict[str, Any]] = {}
        self._vi_tri: dict[str, Any] = _vi_tri_mac_dinh()
        self._lan_quet_cron_gan_nhat: Optional[datetime] = None
        self._dem = {
            "tin_nhan": 0,
            "nhac_nho": 0,
            "thoi_quen": 0,
            "ke_hoach": 0,
            "chi_tieu": 0,
            "ngan_sach": 0,
            "chi_tieu_dinh_ky": 0,
            "nguoi_dung": 0,
            "thiet_bi": 0,
        }
        self._nap_tai_khoan_mac_dinh()

    def _nap_tai_khoan_mac_dinh(self) -> None:
        import os
        from cong_cu.tao_tai_khoan_sql import bam_mat_khau_scrypt

        ten = os.getenv("TAI_KHOAN_MAC_DINH", "haole2005tg").strip().lower() or "haole2005tg"
        mat_khau = os.getenv("MAT_KHAU_MAC_DINH", "lenhuthao2005tg")
        self.tao_nguoi_dung(
            ten_dang_nhap=ten,
            mat_khau_bam=bam_mat_khau_scrypt(mat_khau),
            ten_hien_thi="Chủ nhân",
            vai_tro="quan_tri",
        )

    def _ma_ke_tiep(self, bang: str) -> int:
        self._dem[bang] += 1
        return self._dem[bang]

    def lay_tin_nhan(self, gioi_han: int = 100) -> list[dict[str, Any]]:
        return [dict(x) for x in self._tin_nhan[-gioi_han:]]

    def luu_tin_nhan(
        self,
        vai_tro: str,
        noi_dung: str,
        du_lieu_kem: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        item = {
            "ma": self._ma_ke_tiep("tin_nhan"),
            "vai_tro": vai_tro,
            "noi_dung": noi_dung,
            "du_lieu_kem": list(du_lieu_kem) if du_lieu_kem is not None else None,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._tin_nhan.append(item)
        return dict(item)

    def da_gui_nhac_thoi_quen_hom_nay(self, ngay: date) -> bool:
        ngay_iso = ngay.isoformat()
        for tn in self._tin_nhan:
            if tn.get("vai_tro") != "tro_ly":
                continue
            for muc in tn.get("du_lieu_kem") or []:
                if (
                    isinstance(muc, dict)
                    and muc.get("loai") == "nhac_thoi_quen_21h"
                    and muc.get("ngay") == ngay_iso
                ):
                    return True
        return False

    def lay_nhac_nho(self, trang_thai: Optional[str] = None) -> list[dict[str, Any]]:
        ds = [
            dict(x)
            for x in self._nhac_nho
            if trang_thai is None or x["trang_thai"] == trang_thai
        ]
        ds.sort(key=lambda x: (1 if x["trang_thai"] == "da_xong" else 0, x["thoi_gian_nhac"], x["ma"]))
        return ds

    def lay_nhac_nho_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        for item in self._nhac_nho:
            if item["ma"] == ma:
                return dict(item)
        return None

    def tao_nhac_nho(
        self, cong_viec: str, thoi_gian_nhac: datetime, quy_tac_lap: str
    ) -> dict[str, Any]:
        item = {
            "ma": self._ma_ke_tiep("nhac_nho"),
            "cong_viec": cong_viec,
            "thoi_gian_nhac": chuan_hoa_gio_vn(thoi_gian_nhac),
            "quy_tac_lap": quy_tac_lap,
            "trang_thai": "cho_nhac",
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._nhac_nho.append(item)
        return dict(item)

    def cap_nhat_nhac_nho(
        self,
        ma: int,
        trang_thai: str,
        thoi_gian_nhac: Optional[datetime] = None,
        cong_viec: Optional[str] = None,
        quy_tac_lap: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        for item in self._nhac_nho:
            if item["ma"] == ma:
                item["trang_thai"] = trang_thai
                if thoi_gian_nhac is not None:
                    item["thoi_gian_nhac"] = chuan_hoa_gio_vn(thoi_gian_nhac)
                if cong_viec is not None:
                    item["cong_viec"] = cong_viec
                if quy_tac_lap is not None:
                    item["quy_tac_lap"] = quy_tac_lap
                return dict(item)
        return None

    def xoa_nhac_nho(self, ma: int) -> bool:
        for i, item in enumerate(self._nhac_nho):
            if item["ma"] == ma:
                self._nhac_nho.pop(i)
                return True
        return False

    def lay_thoi_quen(
        self, ngay_kiem_tra: date, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        ket_qua = []
        for item in self._thoi_quen:
            if chi_dang_hoat_dong and not item["dang_hoat_dong"]:
                continue
            ban_sao = dict(item)
            nk = self._nhat_ky.get((item["ma"], ngay_kiem_tra))
            ban_sao["da_hoan_thanh_hom_nay"] = bool(nk and nk["da_hoan_thanh"])
            ket_qua.append(ban_sao)
        return ket_qua

    def tao_thoi_quen(self, ten_thoi_quen: str, muc_tieu_ngay: int) -> dict[str, Any]:
        item = {
            "ma": self._ma_ke_tiep("thoi_quen"),
            "ten_thoi_quen": ten_thoi_quen,
            "muc_tieu_ngay": muc_tieu_ngay,
            "chuoi_hien_tai": 0,
            "chuoi_ky_luc": 0,
            "dang_hoat_dong": True,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._thoi_quen.append(item)
        ban_sao = dict(item)
        ban_sao["da_hoan_thanh_hom_nay"] = False
        return ban_sao

    def ghi_nhan_thoi_quen(
        self,
        ma_thoi_quen: int,
        ngay_ghi_nhan: date,
        da_hoan_thanh: bool,
        ghi_chu: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        thoi_quen = next((x for x in self._thoi_quen if x["ma"] == ma_thoi_quen), None)
        if thoi_quen is None:
            return None

        self._nhat_ky[(ma_thoi_quen, ngay_ghi_nhan)] = {
            "da_hoan_thanh": da_hoan_thanh,
            "ghi_chu": ghi_chu,
        }
        cac_ngay = [
            ngay
            for (ma_tq, ngay), nk in self._nhat_ky.items()
            if ma_tq == ma_thoi_quen and nk["da_hoan_thanh"]
        ]
        chuoi_hien_tai, ky_luc_tinh = tinh_chuoi_tu_ngay(
            cac_ngay, ngay_moc=ngay_hom_nay_vn()
        )
        thoi_quen["chuoi_hien_tai"] = chuoi_hien_tai
        thoi_quen["chuoi_ky_luc"] = max(thoi_quen["chuoi_ky_luc"], ky_luc_tinh)
        ban_sao = dict(thoi_quen)
        ban_sao["da_hoan_thanh_hom_nay"] = da_hoan_thanh
        return ban_sao

    def xoa_thoi_quen(self, ma: int) -> bool:
        for i, item in enumerate(self._thoi_quen):
            if item["ma"] == ma:
                self._thoi_quen.pop(i)
                for khoa in [k for k in self._nhat_ky if k[0] == ma]:
                    del self._nhat_ky[khoa]
                return True
        return False

    def lay_ke_hoach(
        self,
        loai_ke_hoach: Optional[str] = None,
        ngay_muc_tieu: Optional[date] = None,
        trang_thai: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        ket_qua = []
        for item in self._ke_hoach:
            if loai_ke_hoach and item["loai_ke_hoach"] != loai_ke_hoach:
                continue
            if ngay_muc_tieu is not None and item["ngay_muc_tieu"] != ngay_muc_tieu:
                continue
            if trang_thai == "chua_xong" and item["da_hoan_thanh"]:
                continue
            if trang_thai == "da_xong" and not item["da_hoan_thanh"]:
                continue
            ket_qua.append(_chuan_hoa_ke_hoach(item))
        return sap_xep_ke_hoach(ket_qua)

    def lay_ke_hoach_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        for item in self._ke_hoach:
            if item["ma"] == ma:
                return _chuan_hoa_ke_hoach(item)
        return None

    def tao_ke_hoach(
        self,
        tieu_de: str,
        loai_ke_hoach: str = "ngay",
        ngay_muc_tieu: Optional[date] = None,
        muc_do_uu_tien: str = "trung_binh",
        mo_ta: Optional[str] = None,
        gio_bat_dau: Optional[time] = None,
        gio_ket_thuc: Optional[time] = None,
    ) -> dict[str, Any]:
        item = {
            "ma": self._ma_ke_tiep("ke_hoach"),
            "tieu_de": tieu_de,
            "mo_ta": mo_ta,
            "loai_ke_hoach": loai_ke_hoach,
            "ngay_muc_tieu": chuan_hoa_ngay_muc_tieu(loai_ke_hoach, ngay_muc_tieu),
            "gio_bat_dau": _chuan_hoa_gio_ngan(gio_bat_dau),
            "gio_ket_thuc": _chuan_hoa_gio_ngan(gio_ket_thuc),
            "da_nhac_truoc": False,
            "da_nhac_ket_thuc": False,
            "muc_do_uu_tien": muc_do_uu_tien,
            "da_hoan_thanh": False,
            "thoi_gian_hoan_thanh": None,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._ke_hoach.append(item)
        return _chuan_hoa_ke_hoach(item)

    def cap_nhat_ke_hoach(
        self, ma: int, du_lieu: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        for item in self._ke_hoach:
            if item["ma"] == ma:
                truong_moi = _tinh_truong_cap_nhat_ke_hoach(item, du_lieu)
                item.update(truong_moi)
                return _chuan_hoa_ke_hoach(item)
        return None

    def xoa_ke_hoach(self, ma: int) -> bool:
        for i, item in enumerate(self._ke_hoach):
            if item["ma"] == ma:
                self._ke_hoach.pop(i)
                return True
        return False

    def luu_thiet_bi_thong_bao(
        self,
        dia_chi_push: str,
        khoa_p256dh: str,
        khoa_auth: str,
        ten_thiet_bi: Optional[str] = None,
    ) -> dict[str, Any]:
        hien_co = self._thiet_bi.get(dia_chi_push)
        ma = hien_co["ma"] if hien_co else self._ma_ke_tiep("thiet_bi")
        item = {
            "ma": ma,
            "dia_chi_push": dia_chi_push,
            "khoa_p256dh": khoa_p256dh,
            "khoa_auth": khoa_auth,
            "ten_thiet_bi": ten_thiet_bi,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._thiet_bi[dia_chi_push] = item
        return dict(item)

    def lay_thiet_bi_thong_bao(self) -> list[dict[str, Any]]:
        return [dict(x) for x in self._thiet_bi.values()]

    def lay_nhac_nho_den_han(self, moc_thoi_gian: datetime) -> list[dict[str, Any]]:
        moc = chuan_hoa_gio_vn(moc_thoi_gian)
        ds = [
            dict(x)
            for x in self._nhac_nho
            if x["trang_thai"] == "cho_nhac" and chuan_hoa_gio_vn(x["thoi_gian_nhac"]) <= moc
        ]
        ds.sort(key=lambda x: (x["thoi_gian_nhac"], x["ma"]))
        return ds

    def xoa_thiet_bi_theo_dia_chi(self, dia_chi_push: str) -> bool:
        return self._thiet_bi.pop(dia_chi_push, None) is not None

    def lay_nhat_ky_thoi_quen(
        self, tu_ngay: date, den_ngay: date
    ) -> list[dict[str, Any]]:
        ket_qua = []
        for (ma_tq, ngay), nk in self._nhat_ky.items():
            if nk.get("da_hoan_thanh") and tu_ngay <= ngay <= den_ngay:
                ket_qua.append(
                    {
                        "ma_thoi_quen": ma_tq,
                        "ngay_ghi_nhan": ngay,
                        "da_hoan_thanh": True,
                    }
                )
        ket_qua.sort(key=lambda x: (x["ngay_ghi_nhan"], x["ma_thoi_quen"]))
        return ket_qua

    def lay_du_lieu_kem_gan_nhat(self, loai_muc: str) -> Optional[dict[str, Any]]:
        for tn in reversed(self._tin_nhan):
            if tn.get("vai_tro") != "tro_ly":
                continue
            for muc in tn.get("du_lieu_kem") or []:
                if isinstance(muc, dict) and muc.get("loai") == loai_muc:
                    kq = dict(muc)
                    kq["thoi_gian_tao"] = tn["thoi_gian_tao"]
                    return kq
        return None

    def lay_cai_dat_vi_tri(self) -> dict[str, Any]:
        return dict(self._vi_tri)

    def ghi_nhan_nhip_tim_cron(self) -> datetime:
        self._lan_quet_cron_gan_nhat = gio_hien_tai_vn()
        return self._lan_quet_cron_gan_nhat

    def lay_nhip_tim_cron(self) -> Optional[datetime]:
        return self._lan_quet_cron_gan_nhat

    def tao_chi_tieu(
        self,
        so_tien: int,
        danh_muc: str,
        mo_ta: str,
        ngay_chi: date,
    ) -> dict[str, Any]:
        ban_ghi = {
            "ma": self._ma_ke_tiep("chi_tieu"),
            "so_tien": int(so_tien),
            "danh_muc": danh_muc,
            "mo_ta": mo_ta,
            "ngay_chi": ngay_chi,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._chi_tieu.append(ban_ghi)
        return dict(ban_ghi)

    def liet_ke_chi_tieu(
        self,
        ngay: Optional[date] = None,
        thang: Optional[str] = None,
        danh_muc: Optional[str] = None,
        gioi_han: int = 50,
    ) -> list[dict[str, Any]]:
        ket_qua = list(self._chi_tieu)
        if ngay is not None:
            ket_qua = [m for m in ket_qua if m["ngay_chi"] == ngay]
        elif thang is not None:
            ngay_dau, ngay_sau = _khoang_ngay_theo_thang(thang)
            ket_qua = [m for m in ket_qua if ngay_dau <= m["ngay_chi"] < ngay_sau]
        if danh_muc is not None:
            ket_qua = [m for m in ket_qua if m["danh_muc"] == danh_muc]
        ket_qua.sort(key=lambda m: (m["ngay_chi"], m["ma"]), reverse=True)
        return [dict(m) for m in ket_qua[: max(1, gioi_han)]]

    def cap_nhat_chi_tieu(self, ma: int, cap_nhat: dict[str, Any]) -> Optional[dict[str, Any]]:
        for muc in self._chi_tieu:
            if muc["ma"] == ma:
                for khoa, gia_tri in cap_nhat.items():
                    if khoa in _TRUONG_CAP_NHAT_CHI_TIEU:
                        muc[khoa] = gia_tri
                return dict(muc)
        return None

    def xoa_chi_tieu(self, ma: int) -> bool:
        for chi_so, muc in enumerate(self._chi_tieu):
            if muc["ma"] == ma:
                self._chi_tieu.pop(chi_so)
                return True
        return False

    def lay_hoac_tao_ngan_sach(self, thang_nam: str) -> dict[str, Any]:
        if thang_nam not in self._ngan_sach:
            self._ngan_sach[thang_nam] = {
                "ma": self._ma_ke_tiep("ngan_sach"),
                "thang_nam": thang_nam,
                "han_muc_thang": _HAN_MUC_CHI_TIEU_MAC_DINH,
                "thoi_gian_cap_nhat": gio_hien_tai_vn(),
            }
        return dict(self._ngan_sach[thang_nam])

    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int:
        if thang_nam in self._ngan_sach:
            return int(self._ngan_sach[thang_nam]["han_muc_thang"])
        cac_thang_truoc = sorted(
            (k for k in self._ngan_sach if k < thang_nam),
            reverse=True,
        )
        if cac_thang_truoc:
            return int(self._ngan_sach[cac_thang_truoc[0]]["han_muc_thang"])
        return _HAN_MUC_CHI_TIEU_MAC_DINH

    def cap_nhat_ngan_sach(self, thang_nam: str, han_muc_thang: int) -> dict[str, Any]:
        hien_tai = self._ngan_sach.get(thang_nam)
        if hien_tai is None:
            self._ngan_sach[thang_nam] = {
                "ma": self._ma_ke_tiep("ngan_sach"),
                "thang_nam": thang_nam,
                "han_muc_thang": int(han_muc_thang),
                "thoi_gian_cap_nhat": gio_hien_tai_vn(),
            }
        else:
            hien_tai["han_muc_thang"] = int(han_muc_thang)
            hien_tai["thoi_gian_cap_nhat"] = gio_hien_tai_vn()
        return dict(self._ngan_sach[thang_nam])

    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int:
        if thang_nam in self._ngan_sach:
            return int(self._ngan_sach[thang_nam]["han_muc_thang"])
        cac_thang_truoc = sorted(
            (k for k in self._ngan_sach if k < thang_nam),
            reverse=True,
        )
        if cac_thang_truoc:
            return int(self._ngan_sach[cac_thang_truoc[0]]["han_muc_thang"])
        return _HAN_MUC_CHI_TIEU_MAC_DINH

    def liet_ke_chi_tieu_dinh_ky(
        self, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        ket_qua = list(self._chi_tieu_dinh_ky)
        if chi_dang_hoat_dong:
            ket_qua = [m for m in ket_qua if m["dang_hoat_dong"]]
        ket_qua.sort(key=lambda m: (m["ngay_trong_thang"], m["ma"]))
        return [dict(m) for m in ket_qua]

    def lay_chi_tieu_dinh_ky_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        for muc in self._chi_tieu_dinh_ky:
            if muc["ma"] == ma:
                return dict(muc)
        return None

    def tao_chi_tieu_dinh_ky(
        self,
        mo_ta: str,
        so_tien: int,
        danh_muc: str,
        ngay_trong_thang: int,
        tu_dong_ghi: bool = False,
    ) -> dict[str, Any]:
        ban_ghi = {
            "ma": self._ma_ke_tiep("chi_tieu_dinh_ky"),
            "mo_ta": mo_ta,
            "so_tien": int(so_tien),
            "danh_muc": danh_muc,
            "ngay_trong_thang": int(ngay_trong_thang),
            "tu_dong_ghi": bool(tu_dong_ghi),
            "thang_da_xu_ly": None,
            "dang_hoat_dong": True,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._chi_tieu_dinh_ky.append(ban_ghi)
        return dict(ban_ghi)

    def cap_nhat_chi_tieu_dinh_ky(
        self, ma: int, cap_nhat: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        for muc in self._chi_tieu_dinh_ky:
            if muc["ma"] == ma:
                for khoa, gia_tri in cap_nhat.items():
                    if khoa in _TRUONG_CAP_NHAT_CHI_TIEU_DINH_KY:
                        muc[khoa] = gia_tri
                return dict(muc)
        return None

    def xoa_chi_tieu_dinh_ky(self, ma: int) -> bool:
        for chi_so, muc in enumerate(self._chi_tieu_dinh_ky):
            if muc["ma"] == ma:
                self._chi_tieu_dinh_ky.pop(chi_so)
                return True
        return False

    def lay_nguoi_dung_theo_ten(self, ten_dang_nhap: str) -> Optional[dict[str, Any]]:
        ten_chuan = ten_dang_nhap.strip().lower()
        for muc in self._nguoi_dung:
            if muc["ten_dang_nhap"] == ten_chuan:
                return dict(muc)
        return None

    def lay_nguoi_dung_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        for muc in self._nguoi_dung:
            if muc["ma"] == ma:
                return dict(muc)
        return None

    def tao_nguoi_dung(
        self,
        ten_dang_nhap: str,
        mat_khau_bam: str,
        ten_hien_thi: str = "Chủ nhân",
        vai_tro: str = "quan_tri",
    ) -> dict[str, Any]:
        ten_chuan = ten_dang_nhap.strip().lower()
        ban_ghi = {
            "ma": self._ma_ke_tiep("nguoi_dung"),
            "ten_dang_nhap": ten_chuan,
            "mat_khau_bam": mat_khau_bam,
            "ten_hien_thi": ten_hien_thi,
            "vai_tro": vai_tro,
            "dang_hoat_dong": True,
            "phien_ban_token": 1,
            "so_lan_nhap_sai": 0,
            "khoa_dang_nhap_den": None,
            "lan_dang_nhap_gan_nhat": None,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._nguoi_dung.append(ban_ghi)
        return dict(ban_ghi)

    def cap_nhat_dang_nhap_sai(
        self,
        ma: int,
        so_lan_nhap_sai: int,
        khoa_dang_nhap_den: Optional[datetime],
    ) -> Optional[dict[str, Any]]:
        for muc in self._nguoi_dung:
            if muc["ma"] == ma:
                muc["so_lan_nhap_sai"] = so_lan_nhap_sai
                muc["khoa_dang_nhap_den"] = khoa_dang_nhap_den
                return dict(muc)
        return None

    def cap_nhat_dang_nhap_thanh_cong(self, ma: int) -> Optional[dict[str, Any]]:
        for muc in self._nguoi_dung:
            if muc["ma"] == ma:
                muc["so_lan_nhap_sai"] = 0
                muc["khoa_dang_nhap_den"] = None
                muc["lan_dang_nhap_gan_nhat"] = gio_hien_tai_vn()
                return dict(muc)
        return None

    def tang_phien_ban_token(self, ma: int) -> Optional[dict[str, Any]]:
        for muc in self._nguoi_dung:
            if muc["ma"] == ma:
                muc["phien_ban_token"] = int(muc["phien_ban_token"]) + 1
                return dict(muc)
        return None

    def cap_nhat_cai_dat_vi_tri(
        self,
        vi_do: float,
        kinh_do: float,
        ten_vi_tri: str,
        bat_nhac_thoi_tiet: bool = True,
    ) -> dict[str, Any]:
        self._vi_tri = {
            "vi_do": float(vi_do),
            "kinh_do": float(kinh_do),
            "ten_vi_tri": ten_vi_tri,
            "bat_nhac_thoi_tiet": bool(bat_nhac_thoi_tiet),
            "thoi_gian_cap_nhat": gio_hien_tai_vn(),
        }
        return dict(self._vi_tri)

    def ghi_nhan_nhip_tim_cron(self) -> datetime:
        self._lan_quet_cron_gan_nhat = gio_hien_tai_vn()
        return self._lan_quet_cron_gan_nhat

    def lay_nhip_tim_cron(self) -> Optional[datetime]:
        return self._lan_quet_cron_gan_nhat

    def tao_chi_tieu(
        self,
        so_tien: int,
        danh_muc: str,
        mo_ta: str,
        ngay_chi: date,
    ) -> dict[str, Any]:
        ban_ghi = {
            "ma": self._ma_ke_tiep("chi_tieu"),
            "so_tien": int(so_tien),
            "danh_muc": danh_muc,
            "mo_ta": mo_ta,
            "ngay_chi": ngay_chi,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._chi_tieu.append(ban_ghi)
        return dict(ban_ghi)

    def liet_ke_chi_tieu(
        self,
        ngay: Optional[date] = None,
        thang: Optional[str] = None,
        danh_muc: Optional[str] = None,
        gioi_han: int = 50,
    ) -> list[dict[str, Any]]:
        ket_qua = list(self._chi_tieu)
        if ngay is not None:
            ket_qua = [m for m in ket_qua if m["ngay_chi"] == ngay]
        elif thang is not None:
            ngay_dau, ngay_sau = _khoang_ngay_theo_thang(thang)
            ket_qua = [m for m in ket_qua if ngay_dau <= m["ngay_chi"] < ngay_sau]
        if danh_muc is not None:
            ket_qua = [m for m in ket_qua if m["danh_muc"] == danh_muc]
        ket_qua.sort(key=lambda m: (m["ngay_chi"], m["ma"]), reverse=True)
        return [dict(m) for m in ket_qua[: max(1, gioi_han)]]

    def cap_nhat_chi_tieu(self, ma: int, cap_nhat: dict[str, Any]) -> Optional[dict[str, Any]]:
        for muc in self._chi_tieu:
            if muc["ma"] == ma:
                for khoa, gia_tri in cap_nhat.items():
                    if khoa in _TRUONG_CAP_NHAT_CHI_TIEU:
                        muc[khoa] = gia_tri
                return dict(muc)
        return None

    def xoa_chi_tieu(self, ma: int) -> bool:
        for chi_so, muc in enumerate(self._chi_tieu):
            if muc["ma"] == ma:
                self._chi_tieu.pop(chi_so)
                return True
        return False

    def lay_hoac_tao_ngan_sach(self, thang_nam: str) -> dict[str, Any]:
        if thang_nam not in self._ngan_sach:
            self._ngan_sach[thang_nam] = {
                "ma": self._ma_ke_tiep("ngan_sach"),
                "thang_nam": thang_nam,
                "han_muc_thang": _HAN_MUC_CHI_TIEU_MAC_DINH,
                "thoi_gian_cap_nhat": gio_hien_tai_vn(),
            }
        return dict(self._ngan_sach[thang_nam])

    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int:
        if thang_nam in self._ngan_sach:
            return int(self._ngan_sach[thang_nam]["han_muc_thang"])
        cac_thang_truoc = sorted(
            (k for k in self._ngan_sach if k < thang_nam),
            reverse=True,
        )
        if cac_thang_truoc:
            return int(self._ngan_sach[cac_thang_truoc[0]]["han_muc_thang"])
        return _HAN_MUC_CHI_TIEU_MAC_DINH

    def cap_nhat_ngan_sach(self, thang_nam: str, han_muc_thang: int) -> dict[str, Any]:
        hien_tai = self._ngan_sach.get(thang_nam)
        if hien_tai is None:
            self._ngan_sach[thang_nam] = {
                "ma": self._ma_ke_tiep("ngan_sach"),
                "thang_nam": thang_nam,
                "han_muc_thang": int(han_muc_thang),
                "thoi_gian_cap_nhat": gio_hien_tai_vn(),
            }
        else:
            hien_tai["han_muc_thang"] = int(han_muc_thang)
            hien_tai["thoi_gian_cap_nhat"] = gio_hien_tai_vn()
        return dict(self._ngan_sach[thang_nam])

    def lay_ngan_sach_hien_thi(self, thang_nam: str) -> int:
        if thang_nam in self._ngan_sach:
            return int(self._ngan_sach[thang_nam]["han_muc_thang"])
        cac_thang_truoc = sorted(
            (k for k in self._ngan_sach if k < thang_nam),
            reverse=True,
        )
        if cac_thang_truoc:
            return int(self._ngan_sach[cac_thang_truoc[0]]["han_muc_thang"])
        return _HAN_MUC_CHI_TIEU_MAC_DINH

    def liet_ke_chi_tieu_dinh_ky(
        self, chi_dang_hoat_dong: bool = True
    ) -> list[dict[str, Any]]:
        ket_qua = list(self._chi_tieu_dinh_ky)
        if chi_dang_hoat_dong:
            ket_qua = [m for m in ket_qua if m["dang_hoat_dong"]]
        ket_qua.sort(key=lambda m: (m["ngay_trong_thang"], m["ma"]))
        return [dict(m) for m in ket_qua]

    def lay_chi_tieu_dinh_ky_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        for muc in self._chi_tieu_dinh_ky:
            if muc["ma"] == ma:
                return dict(muc)
        return None

    def tao_chi_tieu_dinh_ky(
        self,
        mo_ta: str,
        so_tien: int,
        danh_muc: str,
        ngay_trong_thang: int,
        tu_dong_ghi: bool = False,
    ) -> dict[str, Any]:
        ban_ghi = {
            "ma": self._ma_ke_tiep("chi_tieu_dinh_ky"),
            "mo_ta": mo_ta,
            "so_tien": int(so_tien),
            "danh_muc": danh_muc,
            "ngay_trong_thang": int(ngay_trong_thang),
            "tu_dong_ghi": bool(tu_dong_ghi),
            "thang_da_xu_ly": None,
            "dang_hoat_dong": True,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._chi_tieu_dinh_ky.append(ban_ghi)
        return dict(ban_ghi)

    def cap_nhat_chi_tieu_dinh_ky(
        self, ma: int, cap_nhat: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        for muc in self._chi_tieu_dinh_ky:
            if muc["ma"] == ma:
                for khoa, gia_tri in cap_nhat.items():
                    if khoa in _TRUONG_CAP_NHAT_CHI_TIEU_DINH_KY:
                        muc[khoa] = gia_tri
                return dict(muc)
        return None

    def xoa_chi_tieu_dinh_ky(self, ma: int) -> bool:
        for chi_so, muc in enumerate(self._chi_tieu_dinh_ky):
            if muc["ma"] == ma:
                self._chi_tieu_dinh_ky.pop(chi_so)
                return True
        return False

    def lay_nguoi_dung_theo_ten(self, ten_dang_nhap: str) -> Optional[dict[str, Any]]:
        ten_chuan = ten_dang_nhap.strip().lower()
        for muc in self._nguoi_dung:
            if muc["ten_dang_nhap"] == ten_chuan:
                return dict(muc)
        return None

    def lay_nguoi_dung_theo_ma(self, ma: int) -> Optional[dict[str, Any]]:
        for muc in self._nguoi_dung:
            if muc["ma"] == ma:
                return dict(muc)
        return None

    def tao_nguoi_dung(
        self,
        ten_dang_nhap: str,
        mat_khau_bam: str,
        ten_hien_thi: str = "Chủ nhân",
        vai_tro: str = "quan_tri",
    ) -> dict[str, Any]:
        ten_chuan = ten_dang_nhap.strip().lower()
        ban_ghi = {
            "ma": self._ma_ke_tiep("nguoi_dung"),
            "ten_dang_nhap": ten_chuan,
            "mat_khau_bam": mat_khau_bam,
            "ten_hien_thi": ten_hien_thi,
            "vai_tro": vai_tro,
            "dang_hoat_dong": True,
            "phien_ban_token": 1,
            "so_lan_nhap_sai": 0,
            "khoa_dang_nhap_den": None,
            "lan_dang_nhap_gan_nhat": None,
            "thoi_gian_tao": gio_hien_tai_vn(),
        }
        self._nguoi_dung.append(ban_ghi)
        return dict(ban_ghi)

    def cap_nhat_dang_nhap_sai(
        self,
        ma: int,
        so_lan_nhap_sai: int,
        khoa_dang_nhap_den: Optional[datetime],
    ) -> Optional[dict[str, Any]]:
        for muc in self._nguoi_dung:
            if muc["ma"] == ma:
                muc["so_lan_nhap_sai"] = so_lan_nhap_sai
                muc["khoa_dang_nhap_den"] = khoa_dang_nhap_den
                return dict(muc)
        return None

    def cap_nhat_dang_nhap_thanh_cong(self, ma: int) -> Optional[dict[str, Any]]:
        for muc in self._nguoi_dung:
            if muc["ma"] == ma:
                muc["so_lan_nhap_sai"] = 0
                muc["khoa_dang_nhap_den"] = None
                muc["lan_dang_nhap_gan_nhat"] = gio_hien_tai_vn()
                return dict(muc)
        return None

    def tang_phien_ban_token(self, ma: int) -> Optional[dict[str, Any]]:
        for muc in self._nguoi_dung:
            if muc["ma"] == ma:
                muc["phien_ban_token"] = int(muc["phien_ban_token"]) + 1
                return dict(muc)
        return None


_kho_mac_dinh: Optional[KhoDuLieu] = None


def tao_kho_mac_dinh() -> KhoDuLieu:
    """Khởi tạo kho dữ liệu phù hợp theo biến môi trường."""
    cai_dat = lay_cai_dat()
    if cai_dat.database_url:
        return KhoPostgres(cai_dat.database_url)
    if cai_dat.supabase_url and cai_dat.supabase_key:
        return KhoSupabase(cai_dat.supabase_url, cai_dat.supabase_key)
    if cai_dat.la_vercel:
        raise RuntimeError(
            "Thiếu biến môi trường DATABASE_URL hoặc SUPABASE_URL/SUPABASE_KEY trên Vercel."
        )
    return KhoTamCucBo()


def lay_kho_du_lieu() -> KhoDuLieu:
    """Dependency FastAPI trả về kho dữ liệu hiện hành."""
    global _kho_mac_dinh
    if _kho_mac_dinh is None:
        _kho_mac_dinh = tao_kho_mac_dinh()
    return _kho_mac_dinh
