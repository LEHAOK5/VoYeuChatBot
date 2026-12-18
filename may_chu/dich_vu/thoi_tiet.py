"""Dịch vụ lấy và phân tích dự báo thời tiết theo vị trí từ Open-Meteo (không cần API key)."""

from datetime import datetime, timedelta
import math
from typing import Any, Callable, Optional
import unicodedata

import httpx

from may_chu.cau_hinh import chuan_hoa_gio_vn, gio_hien_tai_vn

URL_DU_BAO_OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
URL_TIM_VI_TRI_OPEN_METEO = "https://geocoding-api.open-meteo.com/v1/search"
URL_NOMINATIM_REVERSE = "https://nominatim.openstreetmap.org/reverse"

# Bảng tọa độ chuẩn các tỉnh/thành phố & địa danh phổ biến Việt Nam
# (tránh nhầm lẫn tên trùng như "Tiền Giang" bị geocode sang Hà Tĩnh)
_DIA_DIEM_VIET_NAM: dict[str, tuple[float, float, str]] = {
    "tien giang": (10.3600, 106.3600, "Tiền Giang"),
    "my tho": (10.3600, 106.3600, "Mỹ Tho, Tiền Giang"),
    "cai lay": (10.4000, 106.1167, "Cai Lậy, Tiền Giang"),
    "cai be": (10.3350, 106.0300, "Cái Bè, Tiền Giang"),
    "go cong": (10.3653, 106.6708, "Gò Công, Tiền Giang"),
    "cho gao": (10.3510, 106.4630, "Chợ Gạo, Tiền Giang"),
    "tan phuoc": (10.4710, 106.2310, "Tân Phước, Tiền Giang"),
    "chau thanh tien giang": (10.3880, 106.2900, "Châu Thành, Tiền Giang"),
    "tp ho chi minh": (10.8231, 106.6297, "TP. Hồ Chí Minh"),
    "tp hcm": (10.8231, 106.6297, "TP. Hồ Chí Minh"),
    "ho chi minh": (10.8231, 106.6297, "TP. Hồ Chí Minh"),
    "tphcm": (10.8231, 106.6297, "TP. Hồ Chí Minh"),
    "hcm": (10.8231, 106.6297, "TP. Hồ Chí Minh"),
    "sai gon": (10.7769, 106.7009, "TP. Hồ Chí Minh"),
    "ha noi": (21.0285, 105.8542, "Hà Nội"),
    "da nang": (16.0544, 108.2022, "Đà Nẵng"),
    "can tho": (10.0452, 105.7469, "Cần Thơ"),
    "hai phong": (20.8449, 106.6881, "Hải Phòng"),
    "ben tre": (10.2434, 106.3756, "Bến Tre"),
    "long an": (10.5333, 106.4167, "Long An"),
    "tan an": (10.5333, 106.4167, "Tân An, Long An"),
    "dong thap": (10.4938, 105.6882, "Đồng Tháp"),
    "cao lanh": (10.4592, 105.6329, "Cao Lãnh, Đồng Tháp"),
    "vinh long": (10.2537, 105.9722, "Vĩnh Long"),
    "tra vinh": (9.9347, 106.3453, "Trà Vinh"),
    "soc trang": (9.6025, 105.9739, "Sóc Trăng"),
    "bac lieu": (9.2941, 105.7278, "Bạc Liêu"),
    "ca mau": (9.1768, 105.1524, "Cà Mau"),
    "an giang": (10.3864, 105.4352, "An Giang"),
    "long xuyen": (10.3864, 105.4352, "Long Xuyên, An Giang"),
    "chau doc": (10.7000, 105.1167, "Châu Đốc, An Giang"),
    "kien giang": (10.0125, 105.0809, "Kiên Giang"),
    "rach gia": (10.0125, 105.0809, "Rạch Giá, Kiên Giang"),
    "phu quoc": (10.2899, 103.9840, "Phú Quốc, Kiên Giang"),
    "hau giang": (9.7579, 105.6413, "Hậu Giang"),
    "binh duong": (11.3254, 106.4770, "Bình Dương"),
    "thu dau mot": (10.9804, 106.6519, "Thủ Dầu Một, Bình Dương"),
    "dong nai": (10.9574, 106.8427, "Đồng Nai"),
    "bien hoa": (10.9574, 106.8427, "Biên Hòa, Đồng Nai"),
    "ba ria vung tau": (10.3460, 107.0843, "Bà Rịa - Vũng Tàu"),
    "vung tau": (10.3460, 107.0843, "Vũng Tàu"),
    "tay ninh": (11.3100, 106.0983, "Tây Ninh"),
    "binh phuoc": (11.7512, 106.7235, "Bình Phước"),
    "lam dong": (11.9404, 108.4583, "Lâm Đồng"),
    "da lat": (11.9404, 108.4583, "Đà Lạt, Lâm Đồng"),
    "khanh hoa": (12.2388, 109.1967, "Khánh Hòa"),
    "nha trang": (12.2388, 109.1967, "Nha Trang, Khánh Hòa"),
    "hue": (16.4637, 107.5909, "Huế"),
    "thua thien hue": (16.4637, 107.5909, "Huế"),
    "quang nam": (15.5736, 108.4740, "Quảng Nam"),
    "hoi an": (15.8801, 108.3380, "Hội An, Quảng Nam"),
    "quang ngai": (15.1214, 108.8044, "Quảng Ngãi"),
    "binh dinh": (13.7820, 109.2197, "Bình Định"),
    "quy nhon": (13.7820, 109.2197, "Quy Nhơn, Bình Định"),
    "phu yen": (13.0955, 109.3209, "Phú Yên"),
    "ninh thuan": (11.5672, 108.9886, "Ninh Thuận"),
    "binh thuan": (10.9289, 108.1021, "Bình Thuận"),
    "phan thiet": (10.9289, 108.1021, "Phan Thiết, Bình Thuận"),
    "dak lak": (12.6667, 108.0500, "Đắk Lắk"),
    "buon ma thuot": (12.6667, 108.0500, "Buôn Ma Thuột, Đắk Lắk"),
    "gia lai": (13.9833, 108.0000, "Gia Lai"),
    "thanh hoa": (19.8067, 105.7852, "Thanh Hóa"),
    "nghe an": (18.6796, 105.6813, "Nghệ An"),
    "vinh": (18.6796, 105.6813, "Vinh, Nghệ An"),
    "ha tinh": (18.3560, 105.8877, "Hà Tĩnh"),
    "quang ninh": (20.9599, 107.0425, "Quảng Ninh"),
    "ha long": (20.9599, 107.0425, "Hạ Long, Quảng Ninh"),
    "thai nguyen": (21.5672, 105.8252, "Thái Nguyên"),
    "bac ninh": (21.1861, 106.0763, "Bắc Ninh"),
    "hai duong": (20.9373, 106.3146, "Hải Dương"),
    "nam dinh": (20.4388, 106.1621, "Nam Định"),
    "ninh binh": (20.2506, 105.9745, "Ninh Bình"),
    "lao cai": (22.4809, 103.9755, "Lào Cai"),
    "sa pa": (22.3364, 103.8438, "Sa Pa, Lào Cai"),
}


def _chuan_hoa_ten_dia_diem(chuoi: str) -> str:
    khong_dau = unicodedata.normalize("NFKD", chuoi)
    khong_dau = "".join(c for c in khong_dau if not unicodedata.combining(c))
    khong_dau = khong_dau.replace("đ", "d").replace("Đ", "d").lower()
    for ky_tu in (",", ".", "-", ";"):
        khong_dau = khong_dau.replace(ky_tu, " ")
    return " ".join(khong_dau.split())


def _tra_cuu_vn_noi_bo(ten_dia_diem: str) -> Optional[dict[str, Any]]:
    chuan = _chuan_hoa_ten_dia_diem(ten_dia_diem)
    for tien_to in ("tinh ", "thanh pho ", "tp ", "thi xa ", "tx ", "huyen ", "quan ", "khu vuc "):
        if chuan.startswith(tien_to):
            chuan = chuan[len(tien_to) :].strip()

    if chuan in _DIA_DIEM_VIET_NAM:
        vi_do, kinh_do, ten = _DIA_DIEM_VIET_NAM[chuan]
        return {"vi_do": vi_do, "kinh_do": kinh_do, "ten_vi_tri": ten}

    for khoa in sorted(_DIA_DIEM_VIET_NAM.keys(), key=len, reverse=True):
        if len(khoa) >= 5 and (f" {khoa} " in f" {chuan} "):
            vi_do, kinh_do, ten = _DIA_DIEM_VIET_NAM[khoa]
            return {"vi_do": vi_do, "kinh_do": kinh_do, "ten_vi_tri": ten}
    return None


def mo_ta_thoi_tiet_wmo(ma_wmo: int) -> tuple[str, bool]:
    """Chuyển mã thời tiết WMO sang mô tả tiếng Việt và cờ có phải dạng mưa hay không."""
    if ma_wmo == 0:
        return "Trời quang", False
    if ma_wmo in (1, 2):
        return "Ít mây, nắng nhẹ", False
    if ma_wmo == 3:
        return "Nhiều mây", False
    if ma_wmo in (45, 48):
        return "Sương mù", False
    if 51 <= ma_wmo <= 57:
        return "Mưa phùn", True
    if 61 <= ma_wmo <= 67:
        return "Mưa vừa đến to" if ma_wmo >= 63 else "Có mưa", True
    if 80 <= ma_wmo <= 82:
        return "Mưa rào", True
    if 95 <= ma_wmo <= 99:
        return "Mưa dông", True
    return "Có mây", False


def _la_gio_co_mua(
    xac_suat: int, luong_mua: float, la_ma_mua: bool, nguong_xac_suat: int
) -> bool:
    return (
        xac_suat >= nguong_xac_suat
        or luong_mua >= 0.5
        or (la_ma_mua and xac_suat >= 35)
    )


def lay_du_lieu_thoi_tiet(
    vi_do: float,
    kinh_do: float,
    so_ngay: int = 2,
    http_get: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Gọi Open-Meteo Forecast API theo múi giờ Việt Nam cho tọa độ đã lưu."""
    ham_get = http_get or httpx.get
    resp = ham_get(
        URL_DU_BAO_OPEN_METEO,
        params={
            "latitude": vi_do,
            "longitude": kinh_do,
            "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code",
            "timezone": "Asia/Ho_Chi_Minh",
            "forecast_days": so_ngay,
        },
        timeout=10.0,
    )
    resp.raise_for_status()
    return resp.json()


def tim_toa_do_dia_diem(
    ten_dia_diem: str,
    http_get: Optional[Callable[..., Any]] = None,
) -> Optional[dict[str, Any]]:
    """Tra cứu tọa độ theo tên tỉnh/thành phố (ưu tiên bảng Việt Nam, fallback Open-Meteo VN)."""
    ten_sach = ten_dia_diem.strip()
    if not ten_sach:
        return None

    noi_bo = _tra_cuu_vn_noi_bo(ten_sach)
    if noi_bo is not None:
        return noi_bo

    ham_get = http_get or httpx.get
    cac_ten_thu = [ten_sach]
    if "," in ten_sach:
        cac_ten_thu.append(ten_sach.split(",", 1)[0].strip())

    for tu_khoa in cac_ten_thu:
        if not tu_khoa:
            continue
        resp = ham_get(
            URL_TIM_VI_TRI_OPEN_METEO,
            params={
                "name": tu_khoa,
                "count": 5,
                "language": "vi",
                "countryCode": "VN",
                "format": "json",
            },
            timeout=10.0,
        )
        resp.raise_for_status()
        ket_qua = resp.json().get("results") or []
        if not ket_qua:
            resp_toan_cau = ham_get(
                URL_TIM_VI_TRI_OPEN_METEO,
                params={"name": tu_khoa, "count": 5, "language": "vi", "format": "json"},
                timeout=10.0,
            )
            resp_toan_cau.raise_for_status()
            ket_qua = resp_toan_cau.json().get("results") or []
        if ket_qua:
            uu_tien_vn = [r for r in ket_qua if r.get("country_code") == "VN"] or ket_qua
            dau = max(uu_tien_vn, key=lambda r: r.get("population") or 0)
            ten_hien_thi = dau.get("name") or tu_khoa
            tinh = dau.get("admin1")
            ten_day_du = (
                f"{ten_hien_thi}, {tinh}" if tinh and tinh != ten_hien_thi else str(ten_hien_thi)
            )
            return {
                "vi_do": float(dau["latitude"]),
                "kinh_do": float(dau["longitude"]),
                "ten_vi_tri": ten_day_du,
            }
    return None


def tim_ten_tu_toa_do(
    vi_do: float,
    kinh_do: float,
    http_get: Optional[Callable[..., Any]] = None,
) -> str:
    """Chuyển tọa độ GPS sang tên khu vực dễ đọc tại Việt Nam."""
    ham_get = http_get or httpx.get
    try:
        resp = ham_get(
            URL_NOMINATIM_REVERSE,
            params={
                "format": "jsonv2",
                "lat": vi_do,
                "lon": kinh_do,
                "accept-language": "vi",
            },
            headers={"User-Agent": "VoYeuChatBot/1.0"},
            timeout=5.0,
        )
        resp.raise_for_status()
        dia_chi = resp.json().get("address") or {}
        diem = (
            dia_chi.get("city")
            or dia_chi.get("town")
            or dia_chi.get("village")
            or dia_chi.get("suburb")
            or dia_chi.get("county")
        )
        tinh = dia_chi.get("state") or dia_chi.get("province")
        if diem and tinh and str(diem) != str(tinh):
            tinh_gon = str(tinh).removeprefix("Tỉnh ").removeprefix("Thành phố ").strip()
            return f"{diem}, {tinh_gon}"
        if diem or tinh:
            return str(diem or tinh)
    except Exception:  # noqa: BLE001
        pass

    # Fallback tìm điểm gần nhất trong bảng Việt Nam nếu trong bán kính ~35km
    diem_gan_nhat = None
    khoang_cach_min = 0.35
    for lat, lon, ten in set(_DIA_DIEM_VIET_NAM.values()):
        kc = math.hypot(lat - vi_do, lon - kinh_do)
        if kc < khoang_cach_min:
            khoang_cach_min = kc
            diem_gan_nhat = ten
    return diem_gan_nhat or "Vị trí hiện tại (GPS)"


def _trich_cac_diem_gio(du_lieu_api: dict[str, Any]) -> list[dict[str, Any]]:
    hourly = du_lieu_api.get("hourly") or {}
    times = hourly.get("time") or []
    temps = hourly.get("temperature_2m") or []
    probs = hourly.get("precipitation_probability") or []
    precips = hourly.get("precipitation") or []
    codes = hourly.get("weather_code") or []

    diem_gio: list[dict[str, Any]] = []
    for i, chuoi_gio in enumerate(times):
        try:
            dt = chuan_hoa_gio_vn(datetime.fromisoformat(str(chuoi_gio)))
        except ValueError:
            continue
        nhiet_do = float(temps[i]) if i < len(temps) and temps[i] is not None else 28.0
        xac_suat = int(probs[i]) if i < len(probs) and probs[i] is not None else 0
        luong_mua = float(precips[i]) if i < len(precips) and precips[i] is not None else 0.0
        ma_wmo = int(codes[i]) if i < len(codes) and codes[i] is not None else 0
        mo_ta, la_ma_mua = mo_ta_thoi_tiet_wmo(ma_wmo)
        diem_gio.append(
            {
                "dt": dt,
                "gio_str": dt.strftime("%H:%M"),
                "nhiet_do": nhiet_do,
                "xac_suat": xac_suat,
                "luong_mua": luong_mua,
                "ma_wmo": ma_wmo,
                "mo_ta": mo_ta,
                "la_ma_mua": la_ma_mua,
            }
        )
    return diem_gio


def _tom_tat_khung_buoi(cac_diem: list[dict[str, Any]], nguong_mua: int = 50) -> dict[str, Any]:
    if not cac_diem:
        return {"mo_ta": "Không rõ", "nhiet_do": None, "xac_suat_mua": 0, "co_mua": False}

    nhiet_tb = round(sum(d["nhiet_do"] for d in cac_diem) / len(cac_diem))
    diem_mua = [
        d
        for d in cac_diem
        if _la_gio_co_mua(d["xac_suat"], d["luong_mua"], d["la_ma_mua"], nguong_mua)
    ]
    if diem_mua:
        dinh = max(diem_mua, key=lambda d: (d["xac_suat"], d["luong_mua"]))
        return {
            "mo_ta": f"{dinh['mo_ta']} (~{dinh['xac_suat']}%, {nhiet_tb}°C)",
            "nhiet_do": nhiet_tb,
            "xac_suat_mua": dinh["xac_suat"],
            "co_mua": True,
            "gio_dinh_mua": dinh["gio_str"],
        }

    cac_diem_khong_mua = [d for d in cac_diem if not d["la_ma_mua"]] or cac_diem
    giua = cac_diem_khong_mua[len(cac_diem_khong_mua) // 2]
    max_xs = max(d["xac_suat"] for d in cac_diem)
    return {
        "mo_ta": f"{giua['mo_ta']} ({nhiet_tb}°C)",
        "nhiet_do": nhiet_tb,
        "xac_suat_mua": max_xs,
        "co_mua": False,
        "gio_dinh_mua": None,
    }


def phan_tich_du_bao_ca_ngay(
    du_lieu_api: dict[str, Any],
    moc_hien_tai: Optional[datetime] = None,
) -> dict[str, Any]:
    """Phân tích dự báo cả ngày (Sáng/Trưa-Chiều/Tối), nhiệt độ min-max và mưa chiều."""
    moc = chuan_hoa_gio_vn(moc_hien_tai or gio_hien_tai_vn())
    ngay_hom_nay = moc.date()
    cac_diem = [d for d in _trich_cac_diem_gio(du_lieu_api) if d["dt"].date() == ngay_hom_nay]

    if not cac_diem:
        return {
            "ngay": ngay_hom_nay.isoformat(),
            "nhiet_do_thap": None,
            "nhiet_do_cao": None,
            "buoi_sang": _tom_tat_khung_buoi([]),
            "buoi_chieu": _tom_tat_khung_buoi([]),
            "buoi_toi": _tom_tat_khung_buoi([]),
            "chieu_nay_co_mua": False,
            "trong_ngay_co_mua": False,
            "gio_mua_chieu": None,
            "xac_suat_mua_chieu": 0,
        }

    sang = [d for d in cac_diem if 6 <= d["dt"].hour <= 11]
    chieu = [d for d in cac_diem if 12 <= d["dt"].hour <= 17]
    toi = [d for d in cac_diem if 18 <= d["dt"].hour <= 22]
    khung_chieu_rong = [d for d in cac_diem if 12 <= d["dt"].hour <= 19]
    diem_mua_chieu = [
        d
        for d in khung_chieu_rong
        if _la_gio_co_mua(d["xac_suat"], d["luong_mua"], d["la_ma_mua"], 50)
    ]

    info_sang = _tom_tat_khung_buoi(sang)
    info_chieu = _tom_tat_khung_buoi(chieu)
    info_toi = _tom_tat_khung_buoi(toi)

    nhiet_thap = round(min(d["nhiet_do"] for d in cac_diem))
    nhiet_cao = round(max(d["nhiet_do"] for d in cac_diem))

    gio_mua_chieu = None
    xs_chieu = 0
    if diem_mua_chieu:
        dinh_chieu = max(diem_mua_chieu, key=lambda d: (d["xac_suat"], d["luong_mua"]))
        gio_mua_chieu = diem_mua_chieu[0]["gio_str"]
        xs_chieu = dinh_chieu["xac_suat"]

    return {
        "ngay": ngay_hom_nay.isoformat(),
        "nhiet_do_thap": nhiet_thap,
        "nhiet_do_cao": nhiet_cao,
        "buoi_sang": info_sang,
        "buoi_chieu": info_chieu,
        "buoi_toi": info_toi,
        "chieu_nay_co_mua": bool(diem_mua_chieu),
        "trong_ngay_co_mua": bool(info_sang["co_mua"] or diem_mua_chieu or info_toi["co_mua"]),
        "gio_mua_chieu": gio_mua_chieu,
        "xac_suat_mua_chieu": xs_chieu,
    }


def phan_tich_sap_mua(
    du_lieu_api: dict[str, Any],
    moc_hien_tai: Optional[datetime] = None,
    so_gio_toi: int = 3,
) -> dict[str, Any]:
    """Kiểm tra trong 1–3 giờ tới tại vị trí hiện tại có khả năng mưa sắp kéo đến không."""
    moc = chuan_hoa_gio_vn(moc_hien_tai or gio_hien_tai_vn())
    bat_dau = moc.replace(minute=0, second=0, microsecond=0)
    ket_thuc = bat_dau + timedelta(hours=so_gio_toi)

    cua_so = [
        d for d in _trich_cac_diem_gio(du_lieu_api) if bat_dau <= d["dt"] <= ket_thuc
    ]
    if not cua_so:
        return {
            "sap_mua": False,
            "gio_bat_dau": None,
            "xac_suat_cao_nhat": 0,
            "mo_ta": None,
            "nhiet_do_hien_tai": None,
        }

    nhiet_hien_tai = round(cua_so[0]["nhiet_do"])
    cac_gio_mua = [
        d
        for d in cua_so
        if _la_gio_co_mua(d["xac_suat"], d["luong_mua"], d["la_ma_mua"], 60)
    ]
    if not cac_gio_mua:
        return {
            "sap_mua": False,
            "gio_bat_dau": None,
            "xac_suat_cao_nhat": max(d["xac_suat"] for d in cua_so),
            "mo_ta": cua_so[0]["mo_ta"],
            "nhiet_do_hien_tai": nhiet_hien_tai,
        }

    dinh = max(cac_gio_mua, key=lambda d: (d["xac_suat"], d["luong_mua"]))
    return {
        "sap_mua": True,
        "gio_bat_dau": cac_gio_mua[0]["gio_str"],
        "xac_suat_cao_nhat": dinh["xac_suat"],
        "mo_ta": dinh["mo_ta"],
        "nhiet_do_hien_tai": nhiet_hien_tai,
    }


def tao_ban_tin_thoi_tiet_sang(
    ten_vi_tri: str,
    phan_tich: dict[str, Any],
) -> tuple[str, str]:
    """Dựng tiêu đề Push & nội dung dự báo cả ngày gửi vào khung chat lúc 06:00 sáng."""
    ngay_parts = str(phan_tich.get("ngay") or "").split("-")
    ngay_vn = f"{ngay_parts[2]}/{ngay_parts[1]}" if len(ngay_parts) == 3 else "hôm nay"
    t_min = phan_tich.get("nhiet_do_thap")
    t_max = phan_tich.get("nhiet_do_cao")
    nhiet_chuoi = f"{t_min}–{t_max}°C" if t_min is not None and t_max is not None else "mát mẻ"

    sang = phan_tich["buoi_sang"]["mo_ta"]
    chieu = phan_tich["buoi_chieu"]["mo_ta"]
    toi = phan_tich["buoi_toi"]["mo_ta"]

    than_du_bao = (
        f"Chào buổi sáng anh yêu! Dự báo thời tiết {ten_vi_tri} ngày {ngay_vn} ({nhiet_chuoi}):\n"
        f"- Sáng: {sang}\n"
        f"- Trưa - Chiều: {chieu}\n"
        f"- Tối: {toi}\n"
    )

    if phan_tich.get("chieu_nay_co_mua"):
        gio_mua = phan_tich.get("gio_mua_chieu") or "buổi chiều"
        xs = phan_tich.get("xac_suat_mua_chieu") or 0
        loi_dan = (
            f"Chiều nay khoảng {gio_mua} có mưa (~{xs}%), đi làm anh nhớ mang theo áo mưa nha! ☔❤️"
        )
        tieu_de_push = f"Chiều nay {ten_vi_tri} có mưa ({xs}%)"
        return tieu_de_push, than_du_bao + loi_dan

    if phan_tich.get("trong_ngay_co_mua"):
        loi_dan = "Hôm nay có lúc có mưa, anh nhớ mang sẵn áo mưa dự phòng khi ra ngoài nhé! ☔❤️"
        tieu_de_push = f"Thời tiết {ten_vi_tri} hôm nay có mưa"
        return tieu_de_push, than_du_bao + loi_dan

    loi_dan = "Hôm nay trời khá đẹp để đi làm, anh nhớ uống đủ nước và giữ sức khỏe nha! ☀️❤️"
    tieu_de_push = f"Thời tiết {ten_vi_tri} ngày {ngay_vn} ({nhiet_chuoi})"
    return tieu_de_push, than_du_bao + loi_dan
