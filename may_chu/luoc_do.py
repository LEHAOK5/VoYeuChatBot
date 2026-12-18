"""Lược đồ Pydantic cho dữ liệu vào/ra của các API Vợ yêu."""

from datetime import date, datetime, time
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, model_validator

VaiTroTinNhan = Literal["nguoi_dung", "tro_ly"]
QuyTacLap = Literal["khong", "hang_ngay", "hang_tuan", "hang_thang"]
TrangThaiNhacNho = Literal["cho_nhac", "da_gui", "da_xong", "hoan"]
HanhDongNhacNho = Literal["da_xong", "hoan", "cho_nhac", "sua_gio"]


class TinNhanTao(BaseModel):
    noi_dung: str = Field(default="", max_length=4000)
    hinh_anh_base64: Optional[str] = Field(default=None, max_length=2_500_000)
    loai_mime_anh: Optional[str] = Field(default=None, max_length=50)


class TinNhanPhanHoi(BaseModel):
    ma: int
    vai_tro: VaiTroTinNhan
    noi_dung: str
    du_lieu_kem: Optional[list[dict[str, Any]]] = None
    thoi_gian_tao: datetime


class TroChuyenPhanHoi(BaseModel):
    tin_nhan_nguoi_dung: TinNhanPhanHoi
    tin_nhan_tro_ly: TinNhanPhanHoi
    cap_nhat_du_lieu: bool = False


class NhacNhoTao(BaseModel):
    cong_viec: str = Field(..., min_length=1, max_length=500)
    thoi_gian_nhac: datetime
    quy_tac_lap: QuyTacLap = "khong"


class NhacNhoCapNhat(BaseModel):
    hanh_dong: HanhDongNhacNho
    so_phut_hoan: int = Field(default=15, ge=1, le=1440)
    thoi_gian_nhac_moi: Optional[datetime] = None
    cong_viec_moi: Optional[str] = Field(default=None, max_length=500)


class NhacNhoPhanHoi(BaseModel):
    ma: int
    cong_viec: str
    thoi_gian_nhac: datetime
    quy_tac_lap: QuyTacLap
    trang_thai: TrangThaiNhacNho
    thoi_gian_tao: datetime


class ThoiQuenTao(BaseModel):
    ten_thoi_quen: str = Field(..., min_length=1, max_length=250)
    muc_tieu_ngay: int = Field(default=1, ge=1, le=100)


class ThoiQuenGhiNhan(BaseModel):
    da_hoan_thanh: bool = True
    ngay_ghi_nhan: Optional[date] = None
    ghi_chu: Optional[str] = Field(default=None, max_length=500)


class ThoiQuenPhanHoi(BaseModel):
    ma: int
    ten_thoi_quen: str
    muc_tieu_ngay: int
    chuoi_hien_tai: int
    chuoi_ky_luc: int
    dang_hoat_dong: bool
    thoi_gian_tao: datetime
    da_hoan_thanh_hom_nay: bool = False


class DangKyThietBiThongBao(BaseModel):
    dia_chi_push: str = Field(..., min_length=10, max_length=2000)
    khoa_p256dh: str = Field(..., min_length=10, max_length=500)
    khoa_auth: str = Field(..., min_length=5, max_length=500)
    ten_thiet_bi: Optional[str] = Field(default=None, max_length=120)


class DangNhapPin(BaseModel):
    ma_pin: str = Field(..., min_length=1, max_length=128)


class ThongKeNgay(BaseModel):
    ngay_iso: str
    nhan_ngay: str
    so_hoan_thanh: int
    ty_le_phan_tram: float


class ThongKeTungThoiQuen(BaseModel):
    ma: int
    ten_thoi_quen: str
    so_ngay_hoan_thanh: int
    tong_ngay: int
    ty_le_phan_tram: float
    chuoi_hien_tai: int
    chuoi_ky_luc: int


class ThongKeTongQuan(BaseModel):
    tong_thoi_quen: int
    ty_le_trung_binh: float
    tong_luot_hoan_thanh: int
    ky_luc_cao_nhat: int


class ThongKeThoiQuenPhanHoi(BaseModel):
    pham_vi: Literal["tuan", "thang"]
    tu_ngay: date
    den_ngay: date
    tong_quan: ThongKeTongQuan
    theo_ngay: list[ThongKeNgay]
    theo_thoi_quen: list[ThongKeTungThoiQuen]


LoaiKeHoach = Literal["ngay", "tuan", "thang"]
MucDoUuTien = Literal["cao", "trung_binh", "thap"]


class KeHoachTao(BaseModel):
    tieu_de: str = Field(..., min_length=1, max_length=300)
    mo_ta: Optional[str] = Field(default=None, max_length=1000)
    loai_ke_hoach: LoaiKeHoach = "ngay"
    ngay_muc_tieu: Optional[date] = None
    gio_bat_dau: Optional[time] = None
    gio_ket_thuc: Optional[time] = None
    muc_do_uu_tien: MucDoUuTien = "trung_binh"

    @model_validator(mode="after")
    def kiem_tra_khung_gio(self) -> "KeHoachTao":
        if (
            self.gio_bat_dau is not None
            and self.gio_ket_thuc is not None
            and self.gio_ket_thuc <= self.gio_bat_dau
        ):
            raise ValueError("Giờ kết thúc phải sau giờ bắt đầu.")
        return self


class KeHoachCapNhat(BaseModel):
    tieu_de: Optional[str] = Field(default=None, min_length=1, max_length=300)
    mo_ta: Optional[str] = Field(default=None, max_length=1000)
    da_hoan_thanh: Optional[bool] = None
    muc_do_uu_tien: Optional[MucDoUuTien] = None
    loai_ke_hoach: Optional[LoaiKeHoach] = None
    ngay_muc_tieu: Optional[date] = None
    gio_bat_dau: Optional[time] = None
    gio_ket_thuc: Optional[time] = None
    xoa_khung_gio: bool = False
    hanh_dong_chuyen: Optional[Literal["lam_hom_nay", "doi_ngay_mai"]] = None

    @model_validator(mode="after")
    def kiem_tra_khung_gio(self) -> "KeHoachCapNhat":
        if (
            not self.xoa_khung_gio
            and self.gio_bat_dau is not None
            and self.gio_ket_thuc is not None
            and self.gio_ket_thuc <= self.gio_bat_dau
        ):
            raise ValueError("Giờ kết thúc phải sau giờ bắt đầu.")
        return self


class KeHoachPhanHoi(BaseModel):
    ma: int
    tieu_de: str
    mo_ta: Optional[str] = None
    loai_ke_hoach: LoaiKeHoach
    ngay_muc_tieu: date
    gio_bat_dau: Optional[str] = None
    gio_ket_thuc: Optional[str] = None
    da_nhac_truoc: bool = False
    da_nhac_ket_thuc: bool = False
    muc_do_uu_tien: MucDoUuTien
    da_hoan_thanh: bool
    thoi_gian_hoan_thanh: Optional[datetime] = None
    thoi_gian_tao: datetime


class KeHoachTienDo(BaseModel):
    tong_so: int
    da_hoan_thanh: int
    ty_le_phan_tram: float


class KeHoachDanhSachPhanHoi(BaseModel):
    loai_ke_hoach: LoaiKeHoach
    ngay_muc_tieu: date
    tien_do: KeHoachTienDo
    danh_sach: list[KeHoachPhanHoi]


class ViTriCapNhat(BaseModel):
    vi_do: float = Field(..., ge=-90.0, le=90.0)
    kinh_do: float = Field(..., ge=-180.0, le=180.0)
    ten_vi_tri: str = Field(default="", max_length=120)
    bat_nhac_thoi_tiet: bool = True


class ViTriPhanHoi(BaseModel):
    vi_do: float
    kinh_do: float
    ten_vi_tri: str
    bat_nhac_thoi_tiet: bool
    thoi_gian_cap_nhat: datetime
