"""Tính toán dữ liệu thống kê tiến độ thói quen theo kỳ lịch chính thống (tuần Thứ 2–CN / tháng 01–cuối tháng)."""

from datetime import date, timedelta
from typing import Any, Optional

from may_chu.dich_vu.lich_chinh_thong import khung_thang_lich, khung_tuan_lich


def tinh_khoang_ngay_thong_ke(
    pham_vi: str,
    ngay_moc: date,
    thang: Optional[str] = None,
    ngay_tham_chieu: Optional[date] = None,
) -> tuple[date, date, int]:
    """Trả về (tu_ngay, den_ngay, so_ngay) theo kỳ lịch chính thống."""
    if pham_vi == "thang":
        if thang:
            nam_str, thang_str = thang.split("-")
            nam, thang_so = int(nam_str), int(thang_str)
        else:
            nam, thang_so = ngay_moc.year, ngay_moc.month
        return khung_thang_lich(nam, thang_so)

    moc_tuan = ngay_tham_chieu or ngay_moc
    tu_ngay, den_ngay = khung_tuan_lich(moc_tuan)
    return tu_ngay, den_ngay, 7


def tinh_thong_ke_thoi_quen(
    danh_sach_thoi_quen: list[dict[str, Any]],
    danh_sach_nhat_ky: list[dict[str, Any]],
    pham_vi: str,
    ngay_moc: date,
    thang: Optional[str] = None,
    ngay_tham_chieu: Optional[date] = None,
) -> dict[str, Any]:
    """Tổng hợp tỷ lệ hoàn thành theo ngày và theo từng thói quen với 3 trạng thái kỳ."""
    tu_ngay, den_ngay, so_ngay = tinh_khoang_ngay_thong_ke(
        pham_vi, ngay_moc, thang=thang, ngay_tham_chieu=ngay_tham_chieu
    )
    cac_ma_hop_le = {int(tq["ma"]) for tq in danh_sach_thoi_quen}
    tong_thoi_quen = len(danh_sach_thoi_quen)

    # Tập (ma_thoi_quen, ngay_ghi_nhan) đã hoàn thành thuộc kỳ đang xét (tính tới hôm nay)
    gioi_han_ngay = min(den_ngay, ngay_moc)
    hoan_thanh_set: set[tuple[int, date]] = set()
    if tu_ngay <= gioi_han_ngay:
        for nk in danh_sach_nhat_ky:
            if not nk.get("da_hoan_thanh"):
                continue
            ma_tq = int(nk["ma_thoi_quen"])
            ngay = nk["ngay_ghi_nhan"]
            if ma_tq in cac_ma_hop_le and tu_ngay <= ngay <= gioi_han_ngay:
                hoan_thanh_set.add((ma_tq, ngay))

    dem_theo_ngay: dict[date, int] = {}
    dem_theo_thoi_quen: dict[int, int] = {}
    for ma_tq, ngay in hoan_thanh_set:
        dem_theo_ngay[ngay] = dem_theo_ngay.get(ngay, 0) + 1
        dem_theo_thoi_quen[ma_tq] = dem_theo_thoi_quen.get(ma_tq, 0) + 1

    theo_ngay: list[dict[str, Any]] = []
    tong_ty_le_ngay = 0.0
    so_ngay_da_qua = 0
    for buoc in range(so_ngay):
        ngay_hien_tai = tu_ngay + timedelta(days=buoc)
        la_tuong_lai = ngay_hien_tai > ngay_moc
        if la_tuong_lai:
            theo_ngay.append(
                {
                    "ngay_iso": ngay_hien_tai.isoformat(),
                    "nhan_ngay": ngay_hien_tai.strftime("%d/%m"),
                    "so_hoan_thanh": 0,
                    "ty_le_phan_tram": None,
                    "la_tuong_lai": True,
                }
            )
            continue

        so_xong = dem_theo_ngay.get(ngay_hien_tai, 0)
        ty_le = round((so_xong / tong_thoi_quen) * 100, 1) if tong_thoi_quen > 0 else 0.0
        tong_ty_le_ngay += ty_le
        so_ngay_da_qua += 1
        theo_ngay.append(
            {
                "ngay_iso": ngay_hien_tai.isoformat(),
                "nhan_ngay": ngay_hien_tai.strftime("%d/%m"),
                "so_hoan_thanh": so_xong,
                "ty_le_phan_tram": ty_le,
                "la_tuong_lai": False,
            }
        )

    theo_thoi_quen: list[dict[str, Any]] = []
    ky_luc_cao_nhat = 0
    mau_so_ngay = so_ngay_da_qua
    for tq in danh_sach_thoi_quen:
        ma_tq = int(tq["ma"])
        so_ngay_xong = dem_theo_thoi_quen.get(ma_tq, 0)
        ty_le_tq = round((so_ngay_xong / mau_so_ngay) * 100, 1) if mau_so_ngay > 0 else 0.0
        ky_luc_tq = int(tq.get("chuoi_ky_luc", 0))
        if ky_luc_tq > ky_luc_cao_nhat:
            ky_luc_cao_nhat = ky_luc_tq

        theo_thoi_quen.append(
            {
                "ma": ma_tq,
                "ten_thoi_quen": tq["ten_thoi_quen"],
                "so_ngay_hoan_thanh": so_ngay_xong,
                "tong_ngay": mau_so_ngay,
                "ty_le_phan_tram": ty_le_tq,
                "chuoi_hien_tai": int(tq.get("chuoi_hien_tai", 0)),
                "chuoi_ky_luc": ky_luc_tq,
            }
        )

    theo_thoi_quen.sort(key=lambda x: (-x["ty_le_phan_tram"], -x["chuoi_hien_tai"], x["ma"]))

    ty_le_trung_binh = (
        round(tong_ty_le_ngay / so_ngay_da_qua, 1)
        if tong_thoi_quen > 0 and so_ngay_da_qua > 0
        else 0.0
    )

    return {
        "pham_vi": "thang" if pham_vi == "thang" else "tuan",
        "tu_ngay": tu_ngay,
        "den_ngay": den_ngay,
        "tong_quan": {
            "tong_thoi_quen": tong_thoi_quen,
            "ty_le_trung_binh": ty_le_trung_binh,
            "tong_luot_hoan_thanh": len(hoan_thanh_set),
            "ky_luc_cao_nhat": ky_luc_cao_nhat,
        },
        "theo_ngay": theo_ngay,
        "theo_thoi_quen": theo_thoi_quen,
    }
