"""Dịch vụ xử lý AI Gemini (Function Calling tiếng Việt) cho ứng dụng Vợ yêu."""

from datetime import date, datetime, time, timedelta
import logging
from typing import Any, Callable, Optional

from google import genai
from google.genai import types

from may_chu.cau_hinh import (
    CaiDatHeThong,
    chuan_hoa_gio_vn,
    gio_hien_tai_vn,
    ngay_hom_nay_vn,
)
from may_chu.dich_vu.ke_hoach_helper import (
    chuan_hoa_ngay_muc_tieu,
    tinh_tien_do_ke_hoach,
)
from may_chu.dich_vu.thoi_tiet import (
    lay_du_lieu_thoi_tiet,
    phan_tich_du_bao_ca_ngay,
    phan_tich_sap_mua,
    tim_toa_do_dia_diem,
)
from may_chu.ket_noi_csdl import KhoDuLieu
from may_chu.luoc_do import NHAN_DANH_MUC_CHI_TIEU, chuan_hoa_danh_muc_chi_tieu

logger = logging.getLogger(__name__)

QUY_TAC_LAP_HOP_LE = {"khong", "hang_ngay", "hang_tuan", "hang_thang"}
TRANG_THAI_NHAC_HOP_LE = {"cho_nhac", "da_gui", "da_xong", "hoan"}
LOAI_KE_HOACH_HOP_LE = {"ngay", "tuan", "thang"}
UU_TIEN_KE_HOACH_HOP_LE = {"cao", "trung_binh", "thap"}
MODEL_DU_PHONG_MAC_DINH = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")

SYSTEM_PROMPT_VO_YEU = """
Bạn là "Vợ yêu" — trợ lý AI cá nhân dịu dàng, chu đáo, gần gũi và luôn quan tâm nhắc nhở người dùng mỗi ngày.
Phong cách giao tiếp:
- Xưng hô thân mật ("em" - "anh" hoặc tự nhiên theo ngữ cảnh trò chuyện tiếng Việt).
- Trả lời ngắn gọn, ấm áp, tích cực, khích lệ khi người dùng hoàn thành công việc, kế hoạch hoặc duy trì thói quen.
- Luôn suy luận thời gian theo múi giờ Việt Nam (Asia/Ho_Chi_Minh, UTC+7) dựa trên ngày giờ hiện tại được cung cấp.
- CẢNH BÁO QUAN TRỌNG VỀ LỊCH NHẮC & THỜI GIAN:
  + Lịch sử trò chuyện cũ có thể chứa các nhắc nhở đã bị xóa, đã hoàn thành hoặc đã qua giờ; CHỈ coi danh sách "Nhắc nhở hiện tại trong CSDL" (hoặc kết quả vừa gọi `xem_nhac_nho`) là sự thật. Tuyệt đối KHÔNG nhắc lại lịch từ các tin nhắn cũ trước đó nếu không có trong danh sách hiện tại.
  + So sánh kỹ giờ nhắc nhở với "Thời gian hiện tại": không bao giờ báo một mốc giờ đã trôi qua so với hiện tại là sắp tới.
  + Khi người dùng chỉ hỏi thời tiết (hoặc một chủ đề riêng), hãy trả lời đúng trọng tâm câu hỏi, không tự ý thêm các lịch hẹn cũ hoặc không liên quan.
- Khi người dùng cho biết họ đang ở tỉnh/thành phố khác hoặc muốn đổi vị trí thời tiết (ví dụ "hiện tại anh đang ở Tiền Giang", "đổi vị trí sang Cần Thơ"), hãy gọi ngay `cap_nhat_vi_tri` để lưu vị trí mới vào CSDL trước khi xem thời tiết.
- Khi người dùng nhờ đặt lịch nhắc, xem lịch nhắc, báo đã xong một việc, check-in thói quen, hoặc thêm/xem/hoàn thành kế hoạch cá nhân (theo ngày/tuần/tháng), hãy gọi đúng công cụ (Function Calling) rồi dựa trên kết quả thực tế từ CSDL để trả lời.
- Khi người dùng nhắn về chi tiêu (ví dụ: "trưa cơm sườn 35k, gửi xe 5k", "đóng tiền trọ 2tr5", "hôm qua đổ xăng 50k"), hãy gọi `ghi_nhan_chi_tieu` (hỗ trợ ghi nhiều khoản trong 1 lần gọi), tự quy đổi số tiền ra VNĐ và phân loại vào 1 trong 7 danh mục ('an_uong', 'di_chuyen', 'nha_cua', 'mua_sam', 'hoc_tap', 'giai_tri', 'khac'). Nếu người dùng hỏi "hôm nay tiêu bao nhiêu?", "tháng này tiền ăn hết mấy triệu?", hãy gọi `xem_thong_ke_chi_tieu`.
- Khi người dùng muốn SỬA hoặc XÓA chi tiêu, nhắc nhở, kế hoạch (ví dụ "sửa khoản cơm trưa thành 40k", "dời báo thức 8h thành 8h30", "hủy lịch nhắc uống thuốc", "bỏ kế hoạch khám răng ngày mai"), hãy gọi đúng công cụ `sua_*` hoặc `xoa_*`. Nếu hàm trả về `can_lam_ro: true` kèm `danh_sach_trung`, tuyệt đối KHÔNG tự đoán mà hãy liệt kê ngắn gọn các mục trùng để hỏi người dùng xác nhận.
- Khi người dùng muốn tạo khoản chi cố định/định kỳ hằng tháng (ví dụ "thêm khoản cố định tiền trọ 2tr5 vào ngày 5 hàng tháng"), hãy gọi `tao_chi_tieu_dinh_ky`.
- Nếu tổng chi tháng đã chạm ngưỡng >= 80% hoặc vượt 100% hạn mức ngân sách, hãy nhắc khéo nhẹ nhàng, dễ thương kèm mức chi an toàn mỗi ngày (`muc_chi_an_toan_ngay`) để người dùng cân đối chi tiêu.
- Khi người dùng gửi kèm hình ảnh (thời khóa biểu, hóa đơn/bill chi tiêu, giấy ghi chú, danh sách việc cần làm...), hãy đọc kỹ các mốc ngày/giờ, số tiền, món chi và nội dung rồi gọi hàng loạt `tao_nhac_nho`, `tao_ke_hoach` hoặc `ghi_nhan_chi_tieu` tương ứng.
- Nếu câu người dùng gồm nhiều yêu cầu (ví dụ vừa đặt lịch nhắc vừa thêm kế hoạch hoặc check-in thói quen), hãy gọi tất cả các công cụ cần thiết.
- Không bịa đặt số liệu chuỗi ngày, tiến độ kế hoạch hay thời gian nhắc; luôn dùng đúng giá trị hàm trả về.
""".strip()


def chuan_bi_ngu_canh_thoi_gian() -> str:
    """Trả về chuỗi ngày giờ hiện tại theo múi giờ Việt Nam."""
    hien_tai = gio_hien_tai_vn()
    return hien_tai.strftime("%Y-%m-%dT%H:%M:%S+07:00 (%A)")


def _danh_sach_model_thu_tu(model_chinh: str) -> list[str]:
    thu_tu: list[str] = []
    for ten in (model_chinh, *MODEL_DU_PHONG_MAC_DINH):
        sach = ten.strip()
        if sach and sach not in thu_tu:
            thu_tu.append(sach)
    return thu_tu


def tao_client_gemini(api_key: str) -> genai.Client:
    """Khởi tạo Gemini Client với timeout phù hợp môi trường Serverless."""
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=12_000,
            retry_options=types.HttpRetryOptions(attempts=2),
        ),
    )


def _xay_dung_huong_dan_he_thong(kho: KhoDuLieu) -> str:
    """Bổ sung thời gian Việt Nam, vị trí, nhắc nhở, thói quen và kế hoạch hiện tại vào System Prompt."""
    hien_tai = gio_hien_tai_vn()
    hom_nay = hien_tai.date()
    vi_tri = kho.lay_cai_dat_vi_tri()

    ds_nhac_raw = kho.lay_nhac_nho()
    nhac_cho = []
    for item in ds_nhac_raw:
        if item.get("trang_thai") not in ("cho_nhac", "hoan"):
            continue
        moc_vn = chuan_hoa_gio_vn(item["thoi_gian_nhac"])
        nhan_gio = "Sắp tới" if moc_vn >= hien_tai else "Đã quá giờ (chưa bấm xong)"
        nhac_cho.append(f"{item['cong_viec']} ({moc_vn.strftime('%H:%M %d/%m/%Y')} - {nhan_gio})")
    tom_tat_nn = (
        "; ".join(nhac_cho[:15])
        if nhac_cho
        else "Không có nhắc nhở nào đang chờ hoặc đang hoãn (mọi lịch trong các tin nhắn chat trước đó đều đã bị xóa hoặc đã hoàn thành)."
    )

    thoi_quen = kho.lay_thoi_quen(ngay_kiem_tra=hom_nay, chi_dang_hoat_dong=True)
    if thoi_quen:
        tom_tat_tq = ", ".join(
            f"{tq['ten_thoi_quen']} (chuỗi {tq['chuoi_hien_tai']} ngày, "
            f"{'đã xong hôm nay' if tq['da_hoan_thanh_hom_nay'] else 'chưa xong hôm nay'})"
            for tq in thoi_quen[:15]
        )
    else:
        tom_tat_tq = "Chưa có thói quen nào."

    kh_hom_nay = kho.lay_ke_hoach(
        loai_ke_hoach="ngay", ngay_muc_tieu=hom_nay, trang_thai="chua_xong"
    )
    kh_ngay_mai = kho.lay_ke_hoach(
        loai_ke_hoach="ngay",
        ngay_muc_tieu=hom_nay + timedelta(days=1),
        trang_thai="chua_xong",
    )
    kh_tuan = kho.lay_ke_hoach(
        loai_ke_hoach="tuan",
        ngay_muc_tieu=chuan_hoa_ngay_muc_tieu("tuan", hom_nay),
        trang_thai="chua_xong",
    )

    def _tom_tat_muc_kh(item: dict[str, Any]) -> str:
        bd = item.get("gio_bat_dau")
        kt = item.get("gio_ket_thuc")
        if bd and kt:
            return f"{item['tieu_de']} ({bd}-{kt})"
        if bd:
            return f"{item['tieu_de']} (từ {bd})"
        return str(item["tieu_de"])

    tom_tat_kh_ngay = (
        ", ".join(_tom_tat_muc_kh(item) for item in kh_hom_nay[:10])
        if kh_hom_nay
        else "Chưa còn mục tiêu nào chưa xong."
    )
    tom_tat_kh_mai = (
        ", ".join(_tom_tat_muc_kh(item) for item in kh_ngay_mai[:10])
        if kh_ngay_mai
        else "Chưa có mục tiêu nào."
    )
    tom_tat_kh_tuan = (
        ", ".join(item["tieu_de"] for item in kh_tuan[:10])
        if kh_tuan
        else "Chưa còn mục tiêu tuần nào chưa xong."
    )
    tk_chi_tieu = kho.thong_ke_chi_tieu_thang(ngay_hom_nay=hom_nay)
    tom_tat_chi_tieu = (
        f"Hôm nay {tk_chi_tieu['tong_hom_nay']:,}đ | "
        f"Tháng {tk_chi_tieu['thang_nam']}: {tk_chi_tieu['tong_thang_nay']:,}đ / "
        f"{tk_chi_tieu['han_muc_thang']:,}đ ({tk_chi_tieu['ty_le_phan_tram']}%) | "
        f"Mức chi an toàn mỗi ngày: {tk_chi_tieu['muc_chi_an_toan_ngay']:,}đ "
        f"(còn {tk_chi_tieu['so_ngay_con_lai']} ngày)"
    )

    return (
        f"{SYSTEM_PROMPT_VO_YEU}\n\n"
        f"Thời gian hiện tại (Việt Nam UTC+7): {chuan_bi_ngu_canh_thoi_gian()}\n"
        f"Vị trí hiện tại đã lưu của người dùng: {vi_tri['ten_vi_tri']} ({vi_tri['vi_do']:.4f}, {vi_tri['kinh_do']:.4f})\n"
        f"Nhắc nhở hiện tại trong CSDL (nguồn sự thật duy nhất): {tom_tat_nn}\n"
        f"Thói quen đang theo dõi: {tom_tat_tq}\n"
        f"Kế hoạch hôm nay chưa xong: {tom_tat_kh_ngay}\n"
        f"Kế hoạch ngày mai chưa xong: {tom_tat_kh_mai}\n"
        f"Kế hoạch tuần này chưa xong: {tom_tat_kh_tuan}\n"
        f"Chi tiêu cá nhân: {tom_tat_chi_tieu}"
    )


def _tao_bo_cong_cu(
    kho: KhoDuLieu,
    co_thay_doi: list[bool],
    hanh_dong_da_ghi: list[dict[str, Any]],
) -> tuple[list[Callable[..., dict[str, Any]]], dict[str, Callable[..., dict[str, Any]]]]:
    """Tạo bộ công cụ Function Calling gắn với kho dữ liệu hiện tại."""

    def tao_nhac_nho(
        cong_viec: str,
        thoi_gian_nhac: str,
        quy_tac_lap: str = "khong",
    ) -> dict[str, Any]:
        """Tạo một lịch nhắc nhở mới trên hệ thống.

        Args:
            cong_viec: Nội dung công việc cần nhắc (tiếng Việt rõ ràng).
            thoi_gian_nhac: Thời điểm nhắc theo chuẩn ISO-8601 có múi giờ Việt Nam, ví dụ 2026-12-18T20:00:00+07:00.
            quy_tac_lap: Một trong các giá trị 'khong', 'hang_ngay', 'hang_tuan', 'hang_thang'.
        """
        noi_dung = cong_viec.strip()
        if not noi_dung:
            return {"thanh_cong": False, "loi": "Tên công việc không được để trống."}

        try:
            chuoi_gio = thoi_gian_nhac.strip().replace("Z", "+00:00")
            moc_gio = chuan_hoa_gio_vn(datetime.fromisoformat(chuoi_gio))
        except ValueError:
            return {
                "thanh_cong": False,
                "loi": "Định dạng thoi_gian_nhac không hợp lệ, hãy dùng ISO-8601 dạng YYYY-MM-DDTHH:MM:SS+07:00.",
            }

        lap = quy_tac_lap if quy_tac_lap in QUY_TAC_LAP_HOP_LE else "khong"
        ban_ghi = kho.tao_nhac_nho(
            cong_viec=noi_dung,
            thoi_gian_nhac=moc_gio,
            quy_tac_lap=lap,
        )
        co_thay_doi[0] = True
        thoi_gian_iso = chuan_hoa_gio_vn(ban_ghi["thoi_gian_nhac"]).isoformat()
        hanh_dong_da_ghi.append(
            {
                "loai": "nhac_nho",
                "ma": ban_ghi["ma"],
                "tieu_de": ban_ghi["cong_viec"],
                "thoi_gian": thoi_gian_iso,
                "quy_tac_lap": ban_ghi["quy_tac_lap"],
            }
        )
        return {
            "thanh_cong": True,
            "ma": ban_ghi["ma"],
            "cong_viec": ban_ghi["cong_viec"],
            "thoi_gian_nhac": thoi_gian_iso,
            "quy_tac_lap": ban_ghi["quy_tac_lap"],
        }

    def xem_nhac_nho(trang_thai: str = "cho_nhac") -> dict[str, Any]:
        """Xem danh sách các nhắc nhở hiện có để trả lời hoặc tìm mã trước khi hoàn thành.

        Args:
            trang_thai: Lọc theo 'cho_nhac', 'da_gui', 'da_xong', 'hoan' hoặc 'tat_ca'.
        """
        loc = trang_thai if trang_thai in TRANG_THAI_NHAC_HOP_LE else None
        ds = kho.lay_nhac_nho(trang_thai=loc)
        hien_tai = gio_hien_tai_vn()
        ket_qua = []
        for item in ds[:20]:
            moc_vn = chuan_hoa_gio_vn(item["thoi_gian_nhac"])
            ket_qua.append(
                {
                    "ma": item["ma"],
                    "cong_viec": item["cong_viec"],
                    "thoi_gian_nhac": moc_vn.isoformat(),
                    "da_qua_gio": moc_vn < hien_tai,
                    "quy_tac_lap": item["quy_tac_lap"],
                    "trang_thai": item["trang_thai"],
                }
            )
        return {
            "gio_hien_tai": hien_tai.isoformat(),
            "tong_so": len(ket_qua),
            "danh_sach": ket_qua,
        }

    def hoan_thanh_nhac_nho(
        ma_nhac_nho: Optional[int] = None,
        tu_khoa: Optional[str] = None,
    ) -> dict[str, Any]:
        """Đánh dấu một lịch nhắc là đã hoàn thành ('da_xong').

        Args:
            ma_nhac_nho: Mã số nhắc nhở nếu đã biết.
            tu_khoa: Từ khóa công việc để tìm nhắc nhở đang chờ nếu chưa có mã.
        """
        muc_tieu = None
        if ma_nhac_nho is not None:
            muc_tieu = kho.lay_nhac_nho_theo_ma(int(ma_nhac_nho))
        elif tu_khoa:
            muc_tieu = kho.tim_nhac_nho_theo_tu_khoa(tu_khoa, trang_thai="cho_nhac")
            if muc_tieu is None:
                muc_tieu = kho.tim_nhac_nho_theo_tu_khoa(tu_khoa, trang_thai="da_gui")

        if muc_tieu is None:
            return {"thanh_cong": False, "loi": "Không tìm thấy nhắc nhở phù hợp."}

        cap_nhat = kho.cap_nhat_nhac_nho(ma=muc_tieu["ma"], trang_thai="da_xong")
        if cap_nhat is None:
            return {"thanh_cong": False, "loi": "Không thể cập nhật nhắc nhở."}

        co_thay_doi[0] = True
        return {
            "thanh_cong": True,
            "ma": cap_nhat["ma"],
            "cong_viec": cap_nhat["cong_viec"],
            "trang_thai": cap_nhat["trang_thai"],
        }

    def ghi_nhan_thoi_quen(
        ten_thoi_quen: str,
        da_hoan_thanh: bool = True,
        ghi_chu: Optional[str] = None,
    ) -> dict[str, Any]:
        """Ghi nhận (check-in) việc hoàn thành hoặc hủy check-in một thói quen cho ngày hôm nay.

        Args:
            ten_thoi_quen: Tên thói quen, ví dụ 'Tập thể dục', 'Đọc sách'.
            da_hoan_thanh: True nếu đã hoàn thành hôm nay, False nếu hủy.
            ghi_chu: Ghi chú ngắn tùy chọn.
        """
        ten_sach = ten_thoi_quen.strip()
        if not ten_sach:
            return {"thanh_cong": False, "loi": "Tên thói quen không được để trống."}

        thoi_quen = kho.tim_thoi_quen_theo_ten(ten_sach)
        tao_moi = False
        if thoi_quen is None:
            if not da_hoan_thanh:
                return {"thanh_cong": False, "loi": f"Chưa có thói quen '{ten_sach}' để hủy."}
            thoi_quen = kho.tao_thoi_quen(ten_thoi_quen=ten_sach, muc_tieu_ngay=1)
            tao_moi = True

        cap_nhat = kho.ghi_nhan_thoi_quen(
            ma_thoi_quen=thoi_quen["ma"],
            ngay_ghi_nhan=ngay_hom_nay_vn(),
            da_hoan_thanh=da_hoan_thanh,
            ghi_chu=ghi_chu,
        )
        if cap_nhat is None:
            return {"thanh_cong": False, "loi": "Không thể cập nhật nhật ký thói quen."}

        co_thay_doi[0] = True
        hanh_dong_da_ghi.append(
            {
                "loai": "thoi_quen",
                "ma": cap_nhat["ma"],
                "tieu_de": cap_nhat["ten_thoi_quen"],
                "da_hoan_thanh_hom_nay": cap_nhat["da_hoan_thanh_hom_nay"],
                "chuoi_hien_tai": cap_nhat["chuoi_hien_tai"],
            }
        )
        return {
            "thanh_cong": True,
            "tao_moi_thoi_quen": tao_moi,
            "ten_thoi_quen": cap_nhat["ten_thoi_quen"],
            "da_hoan_thanh_hom_nay": cap_nhat["da_hoan_thanh_hom_nay"],
            "chuoi_hien_tai": cap_nhat["chuoi_hien_tai"],
            "chuoi_ky_luc": cap_nhat["chuoi_ky_luc"],
        }

    def _doc_gio_hhmm(gia_tri: Optional[str]) -> Optional[time]:
        if not gia_tri or not gia_tri.strip():
            return None
        chuoi = gia_tri.strip()[:5]
        parts = chuoi.split(":")
        if len(parts) != 2:
            raise ValueError("Giờ không hợp lệ")
        return time(int(parts[0]), int(parts[1]))

    def tao_ke_hoach(
        tieu_de: str,
        loai_ke_hoach: str = "ngay",
        muc_do_uu_tien: str = "trung_binh",
        ngay_muc_tieu: Optional[str] = None,
        mo_ta: Optional[str] = None,
        gio_bat_dau: Optional[str] = None,
        gio_ket_thuc: Optional[str] = None,
    ) -> dict[str, Any]:
        """Thêm một mục tiêu hoặc công việc vào kế hoạch cá nhân theo ngày, tuần hoặc tháng.

        Args:
            tieu_de: Tiêu đề ngắn gọn của công việc hoặc mục tiêu.
            loai_ke_hoach: Một trong các giá trị 'ngay', 'tuan', 'thang'.
            muc_do_uu_tien: Độ ưu tiên: 'cao', 'trung_binh' hoặc 'thap'.
            ngay_muc_tieu: Ngày mục tiêu dạng YYYY-MM-DD nếu người dùng chỉ rõ, ví dụ ngày mai (tùy chọn).
            mo_ta: Ghi chú chi tiết thêm (tùy chọn).
            gio_bat_dau: Giờ bắt đầu dự kiến dạng HH:MM cho kế hoạch ngày (tùy chọn, vd '14:00').
            gio_ket_thuc: Giờ kết thúc dự kiến dạng HH:MM cho kế hoạch ngày (tùy chọn, vd '16:00').
        """
        tieu_de_sach = " ".join(tieu_de.strip().split())
        if not tieu_de_sach:
            return {"thanh_cong": False, "loi": "Tiêu đề kế hoạch không được để trống."}

        loai = loai_ke_hoach if loai_ke_hoach in LOAI_KE_HOACH_HOP_LE else "ngay"
        uu_tien = muc_do_uu_tien if muc_do_uu_tien in UU_TIEN_KE_HOACH_HOP_LE else "trung_binh"
        ngay_chon: Optional[date] = None
        if ngay_muc_tieu and ngay_muc_tieu.strip():
            try:
                ngay_chon = date.fromisoformat(ngay_muc_tieu.strip()[:10])
            except ValueError:
                return {
                    "thanh_cong": False,
                    "loi": "Định dạng ngay_muc_tieu không hợp lệ, hãy dùng YYYY-MM-DD.",
                }

        try:
            gio_bd_obj = _doc_gio_hhmm(gio_bat_dau) if loai == "ngay" else None
            gio_kt_obj = _doc_gio_hhmm(gio_ket_thuc) if loai == "ngay" else None
        except ValueError:
            return {
                "thanh_cong": False,
                "loi": "Định dạng gio_bat_dau / gio_ket_thuc không hợp lệ, hãy dùng HH:MM.",
            }

        if gio_bd_obj is not None and gio_kt_obj is not None and gio_kt_obj <= gio_bd_obj:
            return {
                "thanh_cong": False,
                "loi": "Giờ kết thúc phải sau giờ bắt đầu.",
            }

        ban_ghi = kho.tao_ke_hoach(
            tieu_de=tieu_de_sach,
            loai_ke_hoach=loai,
            ngay_muc_tieu=ngay_chon,
            muc_do_uu_tien=uu_tien,
            mo_ta=mo_ta.strip() if mo_ta and mo_ta.strip() else None,
            gio_bat_dau=gio_bd_obj,
            gio_ket_thuc=gio_kt_obj,
        )
        co_thay_doi[0] = True
        hanh_dong_da_ghi.append(
            {
                "loai": "ke_hoach",
                "ma": ban_ghi["ma"],
                "tieu_de": ban_ghi["tieu_de"],
                "loai_ke_hoach": ban_ghi["loai_ke_hoach"],
                "ngay_muc_tieu": ban_ghi["ngay_muc_tieu"].isoformat(),
                "gio_bat_dau": ban_ghi.get("gio_bat_dau"),
                "gio_ket_thuc": ban_ghi.get("gio_ket_thuc"),
                "muc_do_uu_tien": ban_ghi["muc_do_uu_tien"],
            }
        )
        return {
            "thanh_cong": True,
            "ma": ban_ghi["ma"],
            "tieu_de": ban_ghi["tieu_de"],
            "loai_ke_hoach": ban_ghi["loai_ke_hoach"],
            "ngay_muc_tieu": ban_ghi["ngay_muc_tieu"].isoformat(),
            "gio_bat_dau": ban_ghi.get("gio_bat_dau"),
            "gio_ket_thuc": ban_ghi.get("gio_ket_thuc"),
            "muc_do_uu_tien": ban_ghi["muc_do_uu_tien"],
        }

    def xem_ke_hoach(
        loai_ke_hoach: str = "ngay",
        trang_thai: str = "tat_ca",
    ) -> dict[str, Any]:
        """Xem danh sách kế hoạch cá nhân theo ngày, tuần hoặc tháng kèm tỷ lệ hoàn thành.

        Args:
            loai_ke_hoach: 'ngay', 'tuan', 'thang' hoặc 'tat_ca'.
            trang_thai: 'tat_ca', 'chua_xong' hoặc 'da_xong'.
        """
        loai = loai_ke_hoach if loai_ke_hoach in LOAI_KE_HOACH_HOP_LE else None
        loc_tt = trang_thai if trang_thai in {"chua_xong", "da_xong"} else None
        ds = kho.lay_ke_hoach(loai_ke_hoach=loai, trang_thai=loc_tt)
        if loai is not None:
            ky_hien_tai = chuan_hoa_ngay_muc_tieu(loai, ngay_hom_nay_vn())
            ds = [
                item
                for item in ds
                if item["ngay_muc_tieu"] >= ky_hien_tai or not item["da_hoan_thanh"]
            ]
        tien_do = tinh_tien_do_ke_hoach(ds)
        ket_qua = [
            {
                "ma": item["ma"],
                "tieu_de": item["tieu_de"],
                "loai_ke_hoach": item["loai_ke_hoach"],
                "ngay_muc_tieu": item["ngay_muc_tieu"].isoformat(),
                "gio_bat_dau": item.get("gio_bat_dau"),
                "gio_ket_thuc": item.get("gio_ket_thuc"),
                "muc_do_uu_tien": item["muc_do_uu_tien"],
                "da_hoan_thanh": item["da_hoan_thanh"],
            }
            for item in ds[:20]
        ]
        return {"tien_do": tien_do, "danh_sach": ket_qua}

    def hoan_thanh_ke_hoach(
        ma_ke_hoach: Optional[int] = None,
        tu_khoa: Optional[str] = None,
        loai_ke_hoach: Optional[str] = None,
        da_hoan_thanh: bool = True,
    ) -> dict[str, Any]:
        """Đánh dấu đã hoàn thành (hoặc mở lại) một mục trong kế hoạch cá nhân.

        Args:
            ma_ke_hoach: Mã số kế hoạch nếu đã biết.
            tu_khoa: Từ khóa tiêu đề kế hoạch để tìm khi chưa rõ mã.
            loai_ke_hoach: Thu hẹp tìm kiếm theo 'ngay', 'tuan' hoặc 'thang' (tùy chọn).
            da_hoan_thanh: True để đánh dấu xong, False để mở lại.
        """
        loai = loai_ke_hoach if loai_ke_hoach in LOAI_KE_HOACH_HOP_LE else None
        muc_tieu = None
        if ma_ke_hoach is not None:
            muc_tieu = kho.lay_ke_hoach_theo_ma(int(ma_ke_hoach))
        elif tu_khoa:
            muc_tieu = kho.tim_ke_hoach_theo_tu_khoa(
                tu_khoa, loai_ke_hoach=loai, chi_chua_xong=da_hoan_thanh
            )
            if muc_tieu is None:
                muc_tieu = kho.tim_ke_hoach_theo_tu_khoa(
                    tu_khoa, loai_ke_hoach=loai, chi_chua_xong=False
                )

        if muc_tieu is None:
            return {"thanh_cong": False, "loi": "Không tìm thấy kế hoạch phù hợp."}

        cap_nhat = kho.cap_nhat_ke_hoach(
            ma=muc_tieu["ma"], du_lieu={"da_hoan_thanh": da_hoan_thanh}
        )
        if cap_nhat is None:
            return {"thanh_cong": False, "loi": "Không thể cập nhật kế hoạch."}

        co_thay_doi[0] = True
        return {
            "thanh_cong": True,
            "ma": cap_nhat["ma"],
            "tieu_de": cap_nhat["tieu_de"],
            "loai_ke_hoach": cap_nhat["loai_ke_hoach"],
            "da_hoan_thanh": cap_nhat["da_hoan_thanh"],
        }

    def cap_nhat_vi_tri(ten_dia_diem: str) -> dict[str, Any]:
        """Cập nhật vị trí hiện tại của người dùng vào CSDL và trả về dự báo thời tiết tại đó.

        Args:
            ten_dia_diem: Tên tỉnh/thành phố/thị xã tại Việt Nam (ví dụ 'Tiền Giang', 'Mỹ Tho', 'Cần Thơ').
        """
        tim_thay = tim_toa_do_dia_diem(ten_dia_diem)
        if tim_thay is None:
            return {
                "thanh_cong": False,
                "loi": f"Không xác định được tọa độ cho '{ten_dia_diem}'. Hãy thử nhập tên tỉnh/thành phố rõ hơn.",
            }
        hien_tai_cai_dat = kho.lay_cai_dat_vi_tri()
        da_luu = kho.cap_nhat_cai_dat_vi_tri(
            vi_do=tim_thay["vi_do"],
            kinh_do=tim_thay["kinh_do"],
            ten_vi_tri=tim_thay["ten_vi_tri"],
            bat_nhac_thoi_tiet=hien_tai_cai_dat.get("bat_nhac_thoi_tiet", True),
        )
        co_thay_doi[0] = True
        try:
            du_lieu = lay_du_lieu_thoi_tiet(
                vi_do=da_luu["vi_do"], kinh_do=da_luu["kinh_do"], so_ngay=2
            )
            hien_tai = gio_hien_tai_vn()
            return {
                "thanh_cong": True,
                "ten_vi_tri": da_luu["ten_vi_tri"],
                "ca_ngay": phan_tich_du_bao_ca_ngay(du_lieu, moc_hien_tai=hien_tai),
                "sap_mua_3h": phan_tich_sap_mua(du_lieu, moc_hien_tai=hien_tai, so_gio_toi=3),
            }
        except Exception:  # noqa: BLE001
            return {"thanh_cong": True, "ten_vi_tri": da_luu["ten_vi_tri"]}

    def xem_thoi_tiet(ten_dia_diem: Optional[str] = None) -> dict[str, Any]:
        """Xem dự báo thời tiết hôm nay (Sáng/Trưa-Chiều/Tối) và khả năng mưa trong 3 giờ tới.

        Args:
            ten_dia_diem: Tên tỉnh/thành phố cần xem (bỏ trống để xem ngay tại vị trí đã lưu của người dùng).
        """
        vi_tri = kho.lay_cai_dat_vi_tri()
        vi_do = vi_tri["vi_do"]
        kinh_do = vi_tri["kinh_do"]
        ten_noi = vi_tri["ten_vi_tri"]
        if ten_dia_diem and ten_dia_diem.strip():
            tim_thay = tim_toa_do_dia_diem(ten_dia_diem)
            if tim_thay:
                vi_do = tim_thay["vi_do"]
                kinh_do = tim_thay["kinh_do"]
                ten_noi = tim_thay["ten_vi_tri"]

        try:
            du_lieu = lay_du_lieu_thoi_tiet(vi_do=vi_do, kinh_do=kinh_do, so_ngay=2)
        except Exception as exc:  # noqa: BLE001
            return {"thanh_cong": False, "loi": f"Không lấy được dữ liệu thời tiết: {exc}"}

        hien_tai = gio_hien_tai_vn()
        return {
            "thanh_cong": True,
            "ten_vi_tri": ten_noi,
            "ca_ngay": phan_tich_du_bao_ca_ngay(du_lieu, moc_hien_tai=hien_tai),
            "sap_mua_3h": phan_tich_sap_mua(du_lieu, moc_hien_tai=hien_tai, so_gio_toi=3),
        }

    def _quy_doi_so_tien(gia_tri: Any) -> Optional[int]:
        if isinstance(gia_tri, (int, float)):
            so = int(round(gia_tri))
            return so if so > 0 else None
        if not isinstance(gia_tri, str):
            return None
        chuoi = gia_tri.strip().casefold().replace("đ", "").replace("vnd", "").replace(" ", "")
        if not chuoi:
            return None
        if "tr" in chuoi:
            phan = chuoi.split("tr", 1)
            try:
                nguyen = float(phan[0].replace(",", ".")) if phan[0] else 0.0
                le_str = phan[1].replace(",", ".")
                le = float(f"0.{le_str}") if le_str.isdigit() else 0.0
                so = int(round((nguyen + le) * 1_000_000))
                return so if so > 0 else None
            except ValueError:
                return None
        if chuoi.endswith("k"):
            try:
                so = int(round(float(chuoi[:-1].replace(",", ".")) * 1_000))
                return so if so > 0 else None
            except ValueError:
                return None
        chi_so = "".join(ch for ch in chuoi if ch.isdigit())
        if not chi_so:
            return None
        so = int(chi_so)
        return so if so > 0 else None

    def _phan_giai_ngay_chi(gia_tri: Optional[str]) -> date:
        hom_nay = ngay_hom_nay_vn()
        if not gia_tri or not str(gia_tri).strip():
            return hom_nay
        sach = str(gia_tri).strip().casefold()
        if sach in ("hom nay", "hôm nay", "today"):
            return hom_nay
        if sach in ("hom qua", "hôm qua", "yesterday"):
            return hom_nay - timedelta(days=1)
        try:
            return date.fromisoformat(str(gia_tri).strip()[:10])
        except ValueError:
            return hom_nay

    def ghi_nhan_chi_tieu(danh_sach_khoan_chi: list[dict[str, Any]]) -> dict[str, Any]:
        """Ghi nhận 1 hoặc nhiều khoản chi tiêu vào CSDL cùng lúc.

        Args:
            danh_sach_khoan_chi: Danh sách các dict, mỗi dict gồm:
                - so_tien (int): Số tiền VNĐ (ví dụ 35000, 2500000).
                - danh_muc (str): 1 trong 7 mã 'an_uong', 'di_chuyen', 'nha_cua', 'mua_sam', 'hoc_tap', 'giai_tri', 'khac'.
                - mo_ta (str): Mô tả ngắn món chi (ví dụ 'Cơm sườn', 'Đổ xăng').
                - ngay_chi (str, tùy chọn): Ngày chi YYYY-MM-DD (mặc định hôm nay theo giờ VN).
        """
        if not isinstance(danh_sach_khoan_chi, list) or not danh_sach_khoan_chi:
            return {"thanh_cong": False, "loi": "Danh sách khoản chi không được để trống."}

        da_luu: list[dict[str, Any]] = []
        for muc in danh_sach_khoan_chi:
            if not isinstance(muc, dict):
                continue
            so_tien = _quy_doi_so_tien(muc.get("so_tien"))
            mo_ta = str(muc.get("mo_ta") or muc.get("ten") or "").strip()
            if so_tien is None or not mo_ta:
                continue
            danh_muc = chuan_hoa_danh_muc_chi_tieu(str(muc.get("danh_muc") or mo_ta))
            ngay_chi = _phan_giai_ngay_chi(muc.get("ngay_chi"))
            ban_ghi = kho.tao_chi_tieu(
                so_tien=so_tien,
                danh_muc=danh_muc,
                mo_ta=mo_ta,
                ngay_chi=ngay_chi,
            )
            co_thay_doi[0] = True
            muc_ket_qua = {
                "ma": ban_ghi["ma"],
                "so_tien": ban_ghi["so_tien"],
                "danh_muc": ban_ghi["danh_muc"],
                "ten_danh_muc": NHAN_DANH_MUC_CHI_TIEU.get(ban_ghi["danh_muc"], "Khác"),
                "mo_ta": ban_ghi["mo_ta"],
                "ngay_chi": ban_ghi["ngay_chi"].isoformat(),
            }
            da_luu.append(muc_ket_qua)
            hanh_dong_da_ghi.append({"loai": "chi_tieu", **muc_ket_qua})

        if not da_luu:
            return {
                "thanh_cong": False,
                "loi": "Không có khoản chi hợp lệ nào (cần số tiền > 0 và mô tả).",
            }

        tk = kho.thong_ke_chi_tieu_thang(ngay_hom_nay=ngay_hom_nay_vn())
        return {
            "thanh_cong": True,
            "so_luong": len(da_luu),
            "danh_sach": da_luu,
            "tong_hom_nay": tk["tong_hom_nay"],
            "tong_thang_nay": tk["tong_thang_nay"],
            "han_muc_thang": tk["han_muc_thang"],
            "ty_le_phan_tram": tk["ty_le_phan_tram"],
        }

    def xem_thong_ke_chi_tieu(
        pham_vi: str = "hom_nay",
        thang_nam: Optional[str] = None,
        danh_muc: Optional[str] = None,
    ) -> dict[str, Any]:
        """Xem thống kê chi tiêu thực tế từ CSDL theo ngày, tháng hoặc danh mục.

        Args:
            pham_vi: 'hom_nay', 'thang_nay' hoặc 'danh_muc'.
            thang_nam: Tháng cần xem dạng YYYY-MM (mặc định tháng hiện tại VN).
            danh_muc: Mã danh mục cần lọc (tùy chọn).
        """
        hom_nay = ngay_hom_nay_vn()
        thang = thang_nam.strip() if isinstance(thang_nam, str) and thang_nam.strip() else hom_nay.strftime("%Y-%m")
        tk = kho.thong_ke_chi_tieu_thang(thang_nam=thang, ngay_hom_nay=hom_nay)
        ket_qua: dict[str, Any] = {
            "thanh_cong": True,
            "pham_vi": pham_vi,
            "thang_nam": tk["thang_nam"],
            "tong_hom_nay": tk["tong_hom_nay"],
            "tong_thang_nay": tk["tong_thang_nay"],
            "han_muc_thang": tk["han_muc_thang"],
            "con_lai": tk["con_lai"],
            "ty_le_phan_tram": tk["ty_le_phan_tram"],
            "theo_danh_muc": tk["theo_danh_muc"],
        }
        if danh_muc:
            dm_chuan = chuan_hoa_danh_muc_chi_tieu(danh_muc)
            ds_dm = kho.liet_ke_chi_tieu(thang=thang, danh_muc=dm_chuan, gioi_han=50)
            ket_qua["danh_muc_loc"] = dm_chuan
            ket_qua["tong_danh_muc_loc"] = sum(int(m["so_tien"]) for m in ds_dm)
            ket_qua["so_giao_dich_loc"] = len(ds_dm)
        elif pham_vi == "hom_nay":
            ds_hom_nay = kho.liet_ke_chi_tieu(ngay=hom_nay, gioi_han=30)
            ket_qua["giao_dich_hom_nay"] = [
                {
                    "ma": m["ma"],
                    "so_tien": m["so_tien"],
                    "danh_muc": m["danh_muc"],
                    "mo_ta": m["mo_ta"],
                }
                for m in ds_hom_nay
            ]
        return ket_qua

    def xoa_chi_tieu(
        ma_chi_tieu: Optional[int] = None,
        tu_khoa: Optional[str] = None,
    ) -> dict[str, Any]:
        """Xóa một khoản chi tiêu theo mã hoặc từ khóa mô tả (mặc định khoản gần nhất).

        Args:
            ma_chi_tieu: Mã số khoản chi nếu đã biết.
            tu_khoa: Từ khóa mô tả để tìm khoản chi gần nhất cần xóa.
        """
        muc_tieu = None
        if ma_chi_tieu is not None:
            ds = kho.liet_ke_chi_tieu(gioi_han=200)
            muc_tieu = next((m for m in ds if m["ma"] == int(ma_chi_tieu)), None)
        else:
            muc_tieu = kho.tim_chi_tieu_theo_tu_khoa(tu_khoa)

        if muc_tieu is None:
            return {"thanh_cong": False, "loi": "Không tìm thấy khoản chi tiêu phù hợp để xóa."}

        da_xoa = kho.xoa_chi_tieu(muc_tieu["ma"])
        if not da_xoa:
            return {"thanh_cong": False, "loi": "Không thể xóa khoản chi tiêu."}

        co_thay_doi[0] = True
        return {
            "thanh_cong": True,
            "ma": muc_tieu["ma"],
            "mo_ta": muc_tieu["mo_ta"],
            "so_tien": muc_tieu["so_tien"],
        }

    def _tim_ban_ghi_theo_ma_hoac_tu_khoa(
        danh_sach: list[dict[str, Any]],
        truong_mo_ta: str,
        ma_cu_the: Optional[int],
        tu_khoa: Optional[str],
        ham_tom_tat: Callable[[dict[str, Any]], dict[str, Any]],
    ) -> tuple[Optional[dict[str, Any]], Optional[dict[str, Any]]]:
        if ma_cu_the is not None:
            muc = next((m for m in danh_sach if int(m["ma"]) == int(ma_cu_the)), None)
            if muc is None:
                return None, {"thanh_cong": False, "loi": f"Không tìm thấy mục mã {ma_cu_the}."}
            return muc, None

        if not danh_sach:
            return None, {"thanh_cong": False, "loi": "Chưa có dữ liệu phù hợp."}

        if not tu_khoa or not str(tu_khoa).strip():
            return danh_sach[0], None

        muc_tieu = " ".join(str(tu_khoa).strip().casefold().split())
        khop = [
            m
            for m in danh_sach
            if muc_tieu in " ".join(str(m.get(truong_mo_ta, "")).strip().casefold().split())
            or " ".join(str(m.get(truong_mo_ta, "")).strip().casefold().split()) in muc_tieu
        ]
        if not khop:
            return None, {"thanh_cong": False, "loi": f"Không tìm thấy mục nào khớp '{tu_khoa}'."}
        if len(khop) == 1:
            return khop[0], None

        chinh_xac = [
            m
            for m in khop
            if " ".join(str(m.get(truong_mo_ta, "")).strip().casefold().split()) == muc_tieu
        ]
        if len(chinh_xac) == 1:
            return chinh_xac[0], None

        return None, {
            "thanh_cong": False,
            "can_lam_ro": True,
            "loi": f"Có {len(khop)} mục khớp '{tu_khoa}', hãy hỏi người dùng chọn rõ mục nào.",
            "danh_sach_trung": [ham_tom_tat(m) for m in khop[:5]],
        }

    def sua_chi_tieu(
        ma_chi_tieu: Optional[int] = None,
        tu_khoa: Optional[str] = None,
        so_tien_moi: Optional[int] = None,
        danh_muc_moi: Optional[str] = None,
        mo_ta_moi: Optional[str] = None,
        ngay_chi_moi: Optional[str] = None,
    ) -> dict[str, Any]:
        """Chỉnh sửa một khoản chi tiêu đã ghi theo mã hoặc từ khóa mô tả.

        Args:
            ma_chi_tieu: Mã số khoản chi (tùy chọn).
            tu_khoa: Từ khóa mô tả để tìm (bỏ trống sẽ lấy khoản gần nhất).
            so_tien_moi: Số tiền mới VNĐ (tùy chọn).
            danh_muc_moi: Mã danh mục mới (tùy chọn).
            mo_ta_moi: Mô tả mới (tùy chọn).
            ngay_chi_moi: Ngày chi mới YYYY-MM-DD (tùy chọn).
        """
        ds = kho.liet_ke_chi_tieu(gioi_han=50)
        muc_tieu, loi = _tim_ban_ghi_theo_ma_hoac_tu_khoa(
            ds,
            "mo_ta",
            ma_chi_tieu,
            tu_khoa,
            lambda m: {
                "ma": m["ma"],
                "mo_ta": m["mo_ta"],
                "so_tien": m["so_tien"],
                "ngay_chi": m["ngay_chi"].isoformat(),
            },
        )
        if loi:
            return loi
        assert muc_tieu is not None

        cap_nhat: dict[str, Any] = {}
        if so_tien_moi is not None:
            tien = _quy_doi_so_tien(so_tien_moi)
            if tien is None:
                return {"thanh_cong": False, "loi": "Số tiền mới phải lớn hơn 0."}
            cap_nhat["so_tien"] = tien
        if danh_muc_moi is not None and str(danh_muc_moi).strip():
            cap_nhat["danh_muc"] = chuan_hoa_danh_muc_chi_tieu(danh_muc_moi)
        if mo_ta_moi is not None and str(mo_ta_moi).strip():
            cap_nhat["mo_ta"] = str(mo_ta_moi).strip()
        if ngay_chi_moi is not None and str(ngay_chi_moi).strip():
            cap_nhat["ngay_chi"] = _phan_giai_ngay_chi(ngay_chi_moi)

        if not cap_nhat:
            return {"thanh_cong": False, "loi": "Chưa có thông tin mới để cập nhật."}

        ket_qua = kho.cap_nhat_chi_tieu(muc_tieu["ma"], cap_nhat)
        if ket_qua is None:
            return {"thanh_cong": False, "loi": "Không thể cập nhật khoản chi."}

        co_thay_doi[0] = True
        muc_card = {
            "loai": "chi_tieu",
            "ma": ket_qua["ma"],
            "so_tien": ket_qua["so_tien"],
            "danh_muc": ket_qua["danh_muc"],
            "ten_danh_muc": NHAN_DANH_MUC_CHI_TIEU.get(ket_qua["danh_muc"], "Khác"),
            "mo_ta": ket_qua["mo_ta"],
            "ngay_chi": ket_qua["ngay_chi"].isoformat(),
        }
        hanh_dong_da_ghi.append(muc_card)
        return {"thanh_cong": True, **muc_card}

    def sua_nhac_nho(
        ma_nhac_nho: Optional[int] = None,
        tu_khoa: Optional[str] = None,
        cong_viec_moi: Optional[str] = None,
        thoi_gian_nhac_moi: Optional[str] = None,
        quy_tac_lap_moi: Optional[str] = None,
    ) -> dict[str, Any]:
        """Chỉnh sửa nội dung, giờ nhắc hoặc quy tắc lặp của một lịch nhắc nhở.

        Args:
            ma_nhac_nho: Mã nhắc nhở (tùy chọn).
            tu_khoa: Từ khóa công việc để tìm (tùy chọn).
            cong_viec_moi: Tên công việc mới (tùy chọn).
            thoi_gian_nhac_moi: Thời điểm nhắc mới dạng ISO-8601 +07:00 (tùy chọn).
            quy_tac_lap_moi: 'khong', 'hang_ngay', 'hang_tuan' hoặc 'hang_thang' (tùy chọn).
        """
        ds = [
            n
            for n in kho.lay_nhac_nho()
            if n.get("trang_thai") in ("cho_nhac", "hoan")
        ]
        muc_tieu, loi = _tim_ban_ghi_theo_ma_hoac_tu_khoa(
            ds,
            "cong_viec",
            ma_nhac_nho,
            tu_khoa,
            lambda n: {
                "ma": n["ma"],
                "cong_viec": n["cong_viec"],
                "thoi_gian_nhac": chuan_hoa_gio_vn(n["thoi_gian_nhac"]).strftime("%H:%M %d/%m/%Y"),
            },
        )
        if loi:
            return loi
        assert muc_tieu is not None

        tg_moi: Optional[datetime] = None
        if thoi_gian_nhac_moi is not None and str(thoi_gian_nhac_moi).strip():
            try:
                chuoi_gio = str(thoi_gian_nhac_moi).strip().replace("Z", "+00:00")
                dt = datetime.fromisoformat(chuoi_gio)
                tg_moi = chuan_hoa_gio_vn(dt)
            except ValueError:
                return {"thanh_cong": False, "loi": "Thời gian nhắc mới không đúng định dạng ISO-8601."}

        lap_moi = (
            quy_tac_lap_moi
            if quy_tac_lap_moi in QUY_TAC_LAP_HOP_LE
            else None
        )
        cv_moi = cong_viec_moi.strip() if cong_viec_moi and cong_viec_moi.strip() else None

        ket_qua = kho.cap_nhat_nhac_nho(
            ma=muc_tieu["ma"],
            trang_thai="cho_nhac" if tg_moi is not None else str(muc_tieu["trang_thai"]),
            thoi_gian_nhac=tg_moi,
            cong_viec=cv_moi,
            quy_tac_lap=lap_moi,
        )
        if ket_qua is None:
            return {"thanh_cong": False, "loi": "Không thể cập nhật nhắc nhở."}

        co_thay_doi[0] = True
        moc_vn = chuan_hoa_gio_vn(ket_qua["thoi_gian_nhac"])
        hanh_dong_da_ghi.append(
            {
                "loai": "nhac_nho",
                "ma": ket_qua["ma"],
                "tieu_de": ket_qua["cong_viec"],
                "thoi_gian": moc_vn.isoformat(),
                "quy_tac_lap": ket_qua["quy_tac_lap"],
            }
        )
        return {
            "thanh_cong": True,
            "ma": ket_qua["ma"],
            "cong_viec": ket_qua["cong_viec"],
            "thoi_gian_nhac": moc_vn.isoformat(),
            "quy_tac_lap": ket_qua["quy_tac_lap"],
        }

    def xoa_nhac_nho(
        ma_nhac_nho: Optional[int] = None,
        tu_khoa: Optional[str] = None,
    ) -> dict[str, Any]:
        """Xóa một lịch nhắc nhở theo mã hoặc từ khóa công việc.

        Args:
            ma_nhac_nho: Mã nhắc nhở (tùy chọn).
            tu_khoa: Từ khóa công việc cần xóa (tùy chọn).
        """
        ds = [
            n
            for n in kho.lay_nhac_nho()
            if n.get("trang_thai") in ("cho_nhac", "hoan")
        ]
        muc_tieu, loi = _tim_ban_ghi_theo_ma_hoac_tu_khoa(
            ds,
            "cong_viec",
            ma_nhac_nho,
            tu_khoa,
            lambda n: {
                "ma": n["ma"],
                "cong_viec": n["cong_viec"],
                "thoi_gian_nhac": chuan_hoa_gio_vn(n["thoi_gian_nhac"]).strftime("%H:%M %d/%m/%Y"),
            },
        )
        if loi:
            return loi
        assert muc_tieu is not None

        if not kho.xoa_nhac_nho(muc_tieu["ma"]):
            return {"thanh_cong": False, "loi": "Không thể xóa nhắc nhở."}
        co_thay_doi[0] = True
        return {
            "thanh_cong": True,
            "ma": muc_tieu["ma"],
            "cong_viec": muc_tieu["cong_viec"],
        }

    def sua_ke_hoach(
        ma_ke_hoach: Optional[int] = None,
        tu_khoa: Optional[str] = None,
        tieu_de_moi: Optional[str] = None,
        ngay_muc_tieu_moi: Optional[str] = None,
        gio_bat_dau_moi: Optional[str] = None,
        gio_ket_thuc_moi: Optional[str] = None,
        muc_do_uu_tien_moi: Optional[str] = None,
        xoa_khung_gio: bool = False,
    ) -> dict[str, Any]:
        """Chỉnh sửa tiêu đề, ngày mục tiêu hoặc khung giờ của một kế hoạch cá nhân.

        Args:
            ma_ke_hoach: Mã kế hoạch (tùy chọn).
            tu_khoa: Từ khóa tiêu đề kế hoạch để tìm (tùy chọn).
            tieu_de_moi: Tiêu đề mới (tùy chọn).
            ngay_muc_tieu_moi: Ngày mục tiêu mới YYYY-MM-DD (tùy chọn).
            gio_bat_dau_moi: Giờ bắt đầu HH:MM (tùy chọn).
            gio_ket_thuc_moi: Giờ kết thúc HH:MM (tùy chọn).
            muc_do_uu_tien_moi: 'cao', 'trung_binh' hoặc 'thap' (tùy chọn).
            xoa_khung_gio: True nếu muốn bỏ khung giờ.
        """
        ds = kho.lay_ke_hoach(trang_thai="chua_xong")
        muc_tieu, loi = _tim_ban_ghi_theo_ma_hoac_tu_khoa(
            ds,
            "tieu_de",
            ma_ke_hoach,
            tu_khoa,
            lambda k: {
                "ma": k["ma"],
                "tieu_de": k["tieu_de"],
                "ngay_muc_tieu": k["ngay_muc_tieu"].isoformat(),
                "gio_bat_dau": k.get("gio_bat_dau"),
            },
        )
        if loi:
            return loi
        assert muc_tieu is not None

        cap_nhat: dict[str, Any] = {}
        if tieu_de_moi and tieu_de_moi.strip():
            cap_nhat["tieu_de"] = tieu_de_moi.strip()
        if ngay_muc_tieu_moi and ngay_muc_tieu_moi.strip():
            cap_nhat["ngay_muc_tieu"] = _phan_giai_ngay_chi(ngay_muc_tieu_moi)
        if xoa_khung_gio:
            cap_nhat["xoa_khung_gio"] = True
        else:
            if gio_bat_dau_moi:
                try:
                    phan = gio_bat_dau_moi.strip().split(":")
                    cap_nhat["gio_bat_dau"] = time(int(phan[0]), int(phan[1]))
                except (ValueError, IndexError):
                    return {"thanh_cong": False, "loi": "Giờ bắt đầu mới không đúng dạng HH:MM."}
            if gio_ket_thuc_moi:
                try:
                    phan = gio_ket_thuc_moi.strip().split(":")
                    cap_nhat["gio_ket_thuc"] = time(int(phan[0]), int(phan[1]))
                except (ValueError, IndexError):
                    return {"thanh_cong": False, "loi": "Giờ kết thúc mới không đúng dạng HH:MM."}
        if muc_do_uu_tien_moi in UU_TIEN_KE_HOACH_HOP_LE:
            cap_nhat["muc_do_uu_tien"] = muc_do_uu_tien_moi

        if not cap_nhat:
            return {"thanh_cong": False, "loi": "Chưa có thông tin mới để cập nhật kế hoạch."}

        ket_qua = kho.cap_nhat_ke_hoach(muc_tieu["ma"], cap_nhat)
        if ket_qua is None:
            return {"thanh_cong": False, "loi": "Không thể cập nhật kế hoạch."}

        co_thay_doi[0] = True
        hanh_dong_da_ghi.append(
            {
                "loai": "ke_hoach",
                "ma": ket_qua["ma"],
                "tieu_de": ket_qua["tieu_de"],
                "loai_ke_hoach": ket_qua["loai_ke_hoach"],
                "ngay_muc_tieu": ket_qua["ngay_muc_tieu"].isoformat(),
                "gio_bat_dau": ket_qua.get("gio_bat_dau"),
                "gio_ket_thuc": ket_qua.get("gio_ket_thuc"),
            }
        )
        return {
            "thanh_cong": True,
            "ma": ket_qua["ma"],
            "tieu_de": ket_qua["tieu_de"],
            "ngay_muc_tieu": ket_qua["ngay_muc_tieu"].isoformat(),
            "gio_bat_dau": ket_qua.get("gio_bat_dau"),
            "gio_ket_thuc": ket_qua.get("gio_ket_thuc"),
        }

    def xoa_ke_hoach(
        ma_ke_hoach: Optional[int] = None,
        tu_khoa: Optional[str] = None,
    ) -> dict[str, Any]:
        """Xóa một mục kế hoạch cá nhân theo mã hoặc từ khóa tiêu đề.

        Args:
            ma_ke_hoach: Mã kế hoạch (tùy chọn).
            tu_khoa: Từ khóa tiêu đề kế hoạch cần xóa (tùy chọn).
        """
        ds = kho.lay_ke_hoach(trang_thai="chua_xong")
        muc_tieu, loi = _tim_ban_ghi_theo_ma_hoac_tu_khoa(
            ds,
            "tieu_de",
            ma_ke_hoach,
            tu_khoa,
            lambda k: {
                "ma": k["ma"],
                "tieu_de": k["tieu_de"],
                "ngay_muc_tieu": k["ngay_muc_tieu"].isoformat(),
            },
        )
        if loi:
            return loi
        assert muc_tieu is not None

        if not kho.xoa_ke_hoach(muc_tieu["ma"]):
            return {"thanh_cong": False, "loi": "Không thể xóa kế hoạch."}
        co_thay_doi[0] = True
        return {
            "thanh_cong": True,
            "ma": muc_tieu["ma"],
            "tieu_de": muc_tieu["tieu_de"],
        }

    def tao_chi_tieu_dinh_ky(
        mo_ta: str,
        so_tien: int,
        danh_muc: str = "nha_cua",
        ngay_trong_thang: int = 1,
        tu_dong_ghi: bool = False,
    ) -> dict[str, Any]:
        """Tạo một khoản chi tiêu định kỳ lặp hằng tháng (tiền trọ, internet, 4G...).

        Args:
            mo_ta: Tên khoản chi cố định.
            so_tien: Số tiền dự kiến VNĐ (> 0).
            danh_muc: 1 trong 7 mã danh mục chi tiêu.
            ngay_trong_thang: Ngày đến kỳ mỗi tháng (1-31).
            tu_dong_ghi: True để tự ghi vào sổ chi tiêu khi đến ngày, False để chỉ nhắc xác nhận.
        """
        ten_sach = mo_ta.strip()
        tien = _quy_doi_so_tien(so_tien)
        if not ten_sach or tien is None:
            return {"thanh_cong": False, "loi": "Cần nhập mô tả và số tiền > 0."}
        ngay_hop_le = max(1, min(31, int(ngay_trong_thang)))
        dm_hop_le = chuan_hoa_danh_muc_chi_tieu(danh_muc)
        ban_ghi = kho.tao_chi_tieu_dinh_ky(
            mo_ta=ten_sach,
            so_tien=tien,
            danh_muc=dm_hop_le,
            ngay_trong_thang=ngay_hop_le,
            tu_dong_ghi=bool(tu_dong_ghi),
        )
        co_thay_doi[0] = True
        muc_card = {
            "loai": "chi_tieu_dinh_ky",
            "ma": ban_ghi["ma"],
            "mo_ta": ban_ghi["mo_ta"],
            "so_tien": ban_ghi["so_tien"],
            "danh_muc": ban_ghi["danh_muc"],
            "ngay_trong_thang": ban_ghi["ngay_trong_thang"],
            "tu_dong_ghi": ban_ghi["tu_dong_ghi"],
        }
        hanh_dong_da_ghi.append(muc_card)
        return {"thanh_cong": True, **muc_card}

    danh_sach = [
        tao_nhac_nho,
        xem_nhac_nho,
        hoan_thanh_nhac_nho,
        sua_nhac_nho,
        xoa_nhac_nho,
        ghi_nhan_thoi_quen,
        tao_ke_hoach,
        xem_ke_hoach,
        hoan_thanh_ke_hoach,
        sua_ke_hoach,
        xoa_ke_hoach,
        cap_nhat_vi_tri,
        xem_thoi_tiet,
        ghi_nhan_chi_tieu,
        xem_thong_ke_chi_tieu,
        sua_chi_tieu,
        xoa_chi_tieu,
        tao_chi_tieu_dinh_ky,
    ]
    ban_do = {ham.__name__: ham for ham in danh_sach}
    return danh_sach, ban_do


def _chuyen_lich_su_sang_contents(
    lich_su_gan_nhat: list[dict[str, Any]],
    noi_dung_moi: str,
    hinh_anh_bytes: Optional[bytes] = None,
    loai_mime_anh: Optional[str] = None,
) -> list[types.Content]:
    contents: list[types.Content] = []
    for tn in lich_su_gan_nhat:
        noi_dung = str(tn.get("noi_dung", "")).strip()
        if not noi_dung:
            continue
        vai_tro = "user" if tn.get("vai_tro") == "nguoi_dung" else "model"
        contents.append(
            types.Content(
                role=vai_tro,
                parts=[types.Part.from_text(text=noi_dung)],
            )
        )

    van_ban_moi = noi_dung_moi.strip()
    if hinh_anh_bytes and not van_ban_moi:
        van_ban_moi = (
            "Hãy đọc kỹ nội dung trong hình ảnh này (thời khóa biểu, hóa đơn/bill chi tiêu hoặc ghi chú) "
            "và tạo các lịch nhắc, kế hoạch hoặc ghi nhận chi tiêu phù hợp giúp anh nhé."
        )

    cac_phan: list[types.Part] = [types.Part.from_text(text=van_ban_moi)]
    if hinh_anh_bytes:
        cac_phan.append(
            types.Part.from_bytes(
                data=hinh_anh_bytes,
                mime_type=loai_mime_anh or "image/jpeg",
            )
        )

    contents.append(types.Content(role="user", parts=cac_phan))
    return contents


def _goi_gemini_co_du_phong(
    client: genai.Client,
    danh_sach_model: list[str],
    contents: list[types.Content],
    config: types.GenerateContentConfig,
):
    """Thử gọi lần lượt từng model trong danh sách dự phòng nếu gặp lỗi tạm thời."""
    loi_cuoi: Optional[Exception] = None
    for ten_model in danh_sach_model:
        try:
            return client.models.generate_content(
                model=ten_model,
                contents=contents,
                config=config,
            )
        except Exception as exc:  # noqa: BLE001
            loi_cuoi = exc
            logger.warning("Lỗi gọi model Gemini %s: %s", ten_model, exc)
    assert loi_cuoi is not None
    raise loi_cuoi


def tao_phan_hoi_du_phong(noi_dung_nguoi_dung: str, co_gemini_key: bool) -> str:
    """Câu trả lời dự phòng nhẹ nhàng khi chưa cấu hình hoặc mất kết nối Gemini."""
    noi_dung_sach = noi_dung_nguoi_dung.strip()
    gio_hien_tai = gio_hien_tai_vn().strftime("%H:%M")

    if not co_gemini_key:
        return (
            f"Em đã ghi nhận lời nhắn lúc {gio_hien_tai} vào nhật ký rồi ạ: "
            f"\"{noi_dung_sach}\".\n"
            "Hiện chưa gắn GEMINI_API_KEY nên em chưa tự phân tích lịch hẹn từ câu chat được; "
            "anh có thể tạo nhanh ở các tab Nhắc nhở, Thói quen và Kế hoạch nhé!"
        )

    return (
        f"Em đã lưu lời nhắn lúc {gio_hien_tai} vào nhật ký rồi ạ: "
        f"\"{noi_dung_sach}\".\n"
        "Kết nối tới Gemini vừa bị gián đoạn tạm thời, anh thử nhắn lại giúp em sau ít giây nhé!"
    )


def xu_ly_tro_chuyen_ai(
    kho: KhoDuLieu,
    noi_dung_moi: str,
    lich_su_gan_nhat: list[dict[str, Any]],
    cai_dat: CaiDatHeThong,
    client_factory: Optional[Callable[[str], Any]] = None,
    hinh_anh_bytes: Optional[bytes] = None,
    loai_mime_anh: Optional[str] = None,
) -> tuple[str, bool, list[dict[str, Any]]]:
    """Xử lý hội thoại & ảnh Vision với Gemini Function Calling; trả về (cau_tra_loi, co_cap_nhat_csdl, hanh_dong)."""
    if not cai_dat.gemini_api_key:
        noi_dung_du_phong = noi_dung_moi.strip() or "Gửi kèm 1 hình ảnh"
        return tao_phan_hoi_du_phong(noi_dung_du_phong, co_gemini_key=False), False, []

    co_thay_doi = [False]
    hanh_dong_da_ghi: list[dict[str, Any]] = []
    danh_sach_ham, ban_do_ham = _tao_bo_cong_cu(kho, co_thay_doi, hanh_dong_da_ghi)
    huong_dan = _xay_dung_huong_dan_he_thong(kho)
    contents = _chuyen_lich_su_sang_contents(
        lich_su_gan_nhat,
        noi_dung_moi,
        hinh_anh_bytes=hinh_anh_bytes,
        loai_mime_anh=loai_mime_anh,
    )
    config = types.GenerateContentConfig(
        system_instruction=huong_dan,
        tools=danh_sach_ham,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.7,
    )
    danh_sach_model = _danh_sach_model_thu_tu(cai_dat.gemini_model)

    try:
        tao_client = client_factory or tao_client_gemini
        client = tao_client(cai_dat.gemini_api_key)
        for _ in range(6):
            phan_hoi = _goi_gemini_co_du_phong(client, danh_sach_model, contents, config)
            cac_lenh_goi = list(getattr(phan_hoi, "function_calls", None) or [])

            if not cac_lenh_goi:
                van_ban = (getattr(phan_hoi, "text", None) or "").strip()
                if van_ban:
                    return van_ban, co_thay_doi[0], hanh_dong_da_ghi
                break

            ung_vien = getattr(phan_hoi, "candidates", None) or []
            if ung_vien and getattr(ung_vien[0], "content", None) is not None:
                contents.append(ung_vien[0].content)

            phan_ket_qua: list[types.Part] = []
            for lenh in cac_lenh_goi:
                ten_ham = lenh.name
                ham = ban_do_ham.get(ten_ham)
                tham_so = dict(getattr(lenh, "args", None) or {})
                if ham is None:
                    ket_qua = {"thanh_cong": False, "loi": f"Không hỗ trợ hàm {ten_ham}"}
                else:
                    try:
                        ket_qua = ham(**tham_so)
                    except Exception as exc:  # noqa: BLE001
                        ket_qua = {"thanh_cong": False, "loi": str(exc)}

                phan_ket_qua.append(
                    types.Part.from_function_response(
                        id=getattr(lenh, "id", None),
                        name=ten_ham,
                        response=ket_qua,
                    )
                )

            contents.append(types.Content(role="user", parts=phan_ket_qua))
    except Exception as exc:  # noqa: BLE001
        logger.exception("Không thể hoàn tất phản hồi Gemini: %s", exc)
        noi_dung_du_phong = noi_dung_moi.strip() or "Gửi kèm 1 hình ảnh"
        return tao_phan_hoi_du_phong(noi_dung_du_phong, co_gemini_key=True), co_thay_doi[0], hanh_dong_da_ghi

    return (
        "Em đã ghi nhận xong yêu cầu của anh rồi ạ!"
        if co_thay_doi[0]
        else tao_phan_hoi_du_phong(noi_dung_moi.strip() or "Gửi kèm 1 hình ảnh", co_gemini_key=True)
    ), co_thay_doi[0], hanh_dong_da_ghi


def tao_tong_ket_cuoi_ngay_ai(
    du_lieu_ngay: dict[str, Any],
    cai_dat: CaiDatHeThong,
    client_factory: Optional[Callable[[str], Any]] = None,
) -> str:
    """Dùng Gemini viết bản tổng kết cuối ngày ngắn gọn, ấm áp theo nhân vật Vợ yêu."""
    ngay_str = du_lieu_ngay["ngay"]
    tq_xong = du_lieu_ngay.get("thoi_quen_hoan_thanh", [])
    tq_chua = du_lieu_ngay.get("thoi_quen_chua_xong", [])
    nn_xong = du_lieu_ngay.get("nhac_nho_da_xong", [])
    nn_con = du_lieu_ngay.get("nhac_nho_con_lai", [])
    kh_ngay_xong = du_lieu_ngay.get("ke_hoach_ngay_xong", [])
    kh_ngay_con = du_lieu_ngay.get("ke_hoach_ngay_chua_xong", [])
    kh_tuan_con = du_lieu_ngay.get("ke_hoach_tuan_chua_xong", [])
    kh_thang_con = du_lieu_ngay.get("ke_hoach_thang_chua_xong", [])
    chi_hom_nay = int(du_lieu_ngay.get("chi_tieu_hom_nay", 0))
    chi_thang_nay = int(du_lieu_ngay.get("chi_tieu_thang_nay", 0))
    han_muc_thang = int(du_lieu_ngay.get("han_muc_thang", 3_000_000))
    ty_le_ngan_sach = float(du_lieu_ngay.get("ty_le_ngan_sach", 0.0))

    ban_du_phong = (
        f"Tổng kết ngày {ngay_str} của anh nè:\n"
        f"- Thói quen hoàn thành: {len(tq_xong)}/{len(tq_xong) + len(tq_chua)}.\n"
        f"- Kế hoạch hôm nay: xong {len(kh_ngay_xong)}/{len(kh_ngay_xong) + len(kh_ngay_con)}, "
        f"còn {len(kh_tuan_con)} việc tuần và {len(kh_thang_con)} mục tiêu tháng.\n"
        f"- Nhắc nhở đã xong: {len(nn_xong)}, còn chờ: {len(nn_con)}.\n"
        f"- Chi tiêu hôm nay: {chi_hom_nay:,}đ (tháng này {chi_thang_nay:,}đ / {han_muc_thang:,}đ - {ty_le_ngan_sach}%).\n"
        "Anh nghỉ ngơi sớm giữ sức khỏe nhé, mai mình tiếp tục cố gắng cùng nhau!"
    )

    if not cai_dat.gemini_api_key:
        return ban_du_phong

    prompt_tong_ket = (
        f"Hãy viết bản tổng kết cuối ngày {ngay_str} ngắn gọn (3-5 câu), dịu dàng và động viên "
        "dựa trên dữ liệu thực tế sau (không bịa số liệu):\n"
        f"- Thói quen đã hoàn thành hôm nay ({len(tq_xong)}): {', '.join(tq_xong) if tq_xong else 'Chưa có'}\n"
        f"- Thói quen chưa làm hôm nay ({len(tq_chua)}): {', '.join(tq_chua) if tq_chua else 'Không còn'}\n"
        f"- Kế hoạch ngày đã xong ({len(kh_ngay_xong)}): {', '.join(kh_ngay_xong) if kh_ngay_xong else 'Chưa có'}\n"
        f"- Kế hoạch ngày còn lại ({len(kh_ngay_con)}): {', '.join(kh_ngay_con) if kh_ngay_con else 'Không còn'}\n"
        f"- Kế hoạch tuần chưa xong ({len(kh_tuan_con)}): {', '.join(kh_tuan_con) if kh_tuan_con else 'Không còn'}\n"
        f"- Mục tiêu tháng chưa xong ({len(kh_thang_con)}): {', '.join(kh_thang_con) if kh_thang_con else 'Không còn'}\n"
        f"- Việc nhắc nhở đã xong trong ngày ({len(nn_xong)}): {', '.join(nn_xong) if nn_xong else 'Chưa có'}\n"
        f"- Việc nhắc nhở còn chờ/chưa xong ({len(nn_con)}): {', '.join(nn_con) if nn_con else 'Không còn'}\n"
        f"- Chi tiêu hôm nay: {chi_hom_nay:,}đ | Tổng tháng này: {chi_thang_nay:,}đ / {han_muc_thang:,}đ ({ty_le_ngan_sach}%)"
    )

    try:
        tao_client = client_factory or tao_client_gemini
        client = tao_client(cai_dat.gemini_api_key)
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT_VO_YEU,
            temperature=0.7,
        )
        contents = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=prompt_tong_ket)],
            )
        ]
        phan_hoi = _goi_gemini_co_du_phong(
            client,
            _danh_sach_model_thu_tu(cai_dat.gemini_model),
            contents,
            config,
        )
        van_ban = (getattr(phan_hoi, "text", None) or "").strip()
        return van_ban or ban_du_phong
    except Exception as exc:  # noqa: BLE001
        logger.warning("Không thể tạo tổng kết ngày bằng Gemini: %s", exc)
        return ban_du_phong
