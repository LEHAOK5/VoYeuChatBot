"""Dịch vụ xử lý AI Gemini (Function Calling tiếng Việt) cho ứng dụng Vợ yêu."""

from datetime import datetime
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
from may_chu.ket_noi_csdl import KhoDuLieu

logger = logging.getLogger(__name__)

QUY_TAC_LAP_HOP_LE = {"khong", "hang_ngay", "hang_tuan", "hang_thang"}
TRANG_THAI_NHAC_HOP_LE = {"cho_nhac", "da_gui", "da_xong", "hoan"}
MODEL_DU_PHONG_MAC_DINH = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")

SYSTEM_PROMPT_VO_YEU = """
Bạn là "Vợ yêu" — trợ lý AI cá nhân dịu dàng, chu đáo, gần gũi và luôn quan tâm nhắc nhở người dùng mỗi ngày.
Phong cách giao tiếp:
- Xưng hô thân mật ("em" - "anh" hoặc tự nhiên theo ngữ cảnh trò chuyện tiếng Việt).
- Trả lời ngắn gọn, ấm áp, tích cực, khích lệ khi người dùng hoàn thành công việc hoặc duy trì thói quen.
- Luôn suy luận thời gian theo múi giờ Việt Nam (Asia/Ho_Chi_Minh, UTC+7) dựa trên ngày giờ hiện tại được cung cấp.
- Khi người dùng nhờ đặt lịch nhắc, xem lịch nhắc, báo đã xong một việc hoặc check-in thói quen, hãy gọi đúng công cụ (Function Calling) rồi dựa trên kết quả thực tế từ CSDL để trả lời.
- Nếu câu người dùng gồm nhiều yêu cầu (ví dụ vừa đặt lịch nhắc vừa check-in thói quen), hãy gọi tất cả các công cụ cần thiết.
- Không bịa đặt số liệu chuỗi ngày hay thời gian nhắc; luôn dùng đúng giá trị hàm trả về.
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
    """Bổ sung thời gian Việt Nam hiện tại và danh mục thói quen vào System Prompt."""
    thoi_quen = kho.lay_thoi_quen(ngay_kiem_tra=ngay_hom_nay_vn(), chi_dang_hoat_dong=True)
    if thoi_quen:
        tom_tat_tq = ", ".join(
            f"{tq['ten_thoi_quen']} (chuỗi {tq['chuoi_hien_tai']} ngày, "
            f"{'đã xong hôm nay' if tq['da_hoan_thanh_hom_nay'] else 'chưa xong hôm nay'})"
            for tq in thoi_quen[:15]
        )
    else:
        tom_tat_tq = "Chưa có thói quen nào."

    return (
        f"{SYSTEM_PROMPT_VO_YEU}\n\n"
        f"Thời gian hiện tại (Việt Nam UTC+7): {chuan_bi_ngu_canh_thoi_gian()}\n"
        f"Thói quen đang theo dõi: {tom_tat_tq}"
    )


def _tao_bo_cong_cu(
    kho: KhoDuLieu,
    co_thay_doi: list[bool],
) -> tuple[list[Callable[..., dict[str, Any]]], dict[str, Callable[..., dict[str, Any]]]]:
    """Tạo 4 công cụ Function Calling gắn với kho dữ liệu hiện tại."""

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
        return {
            "thanh_cong": True,
            "ma": ban_ghi["ma"],
            "cong_viec": ban_ghi["cong_viec"],
            "thoi_gian_nhac": chuan_hoa_gio_vn(ban_ghi["thoi_gian_nhac"]).isoformat(),
            "quy_tac_lap": ban_ghi["quy_tac_lap"],
        }

    def xem_nhac_nho(trang_thai: str = "cho_nhac") -> dict[str, Any]:
        """Xem danh sách các nhắc nhở hiện có để trả lời hoặc tìm mã trước khi hoàn thành.

        Args:
            trang_thai: Lọc theo 'cho_nhac', 'da_gui', 'da_xong', 'hoan' hoặc 'tat_ca'.
        """
        loc = trang_thai if trang_thai in TRANG_THAI_NHAC_HOP_LE else None
        ds = kho.lay_nhac_nho(trang_thai=loc)
        ket_qua = [
            {
                "ma": item["ma"],
                "cong_viec": item["cong_viec"],
                "thoi_gian_nhac": chuan_hoa_gio_vn(item["thoi_gian_nhac"]).isoformat(),
                "quy_tac_lap": item["quy_tac_lap"],
                "trang_thai": item["trang_thai"],
            }
            for item in ds[:20]
        ]
        return {"tong_so": len(ket_qua), "danh_sach": ket_qua}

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
        return {
            "thanh_cong": True,
            "tao_moi_thoi_quen": tao_moi,
            "ten_thoi_quen": cap_nhat["ten_thoi_quen"],
            "da_hoan_thanh_hom_nay": cap_nhat["da_hoan_thanh_hom_nay"],
            "chuoi_hien_tai": cap_nhat["chuoi_hien_tai"],
            "chuoi_ky_luc": cap_nhat["chuoi_ky_luc"],
        }

    danh_sach = [tao_nhac_nho, xem_nhac_nho, hoan_thanh_nhac_nho, ghi_nhan_thoi_quen]
    ban_do = {ham.__name__: ham for ham in danh_sach}
    return danh_sach, ban_do


def _chuyen_lich_su_sang_contents(
    lich_su_gan_nhat: list[dict[str, Any]],
    noi_dung_moi: str,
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

    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=noi_dung_moi)],
        )
    )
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
            f"Em đã ghi nhớ lời nhắn lúc {gio_hien_tai} vào nhật ký rồi ạ: "
            f"\"{noi_dung_sach}\".\n"
            "Hiện chưa gắn GEMINI_API_KEY nên em chưa tự phân tích lịch hẹn từ câu chat được; "
            "anh có thể tạo nhanh ở hai tab Nhắc nhở và Thói quen nhé!"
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
) -> tuple[str, bool]:
    """Xử lý hội thoại với Gemini Function Calling; trả về (cau_tra_loi, co_cap_nhat_csdl)."""
    if not cai_dat.gemini_api_key:
        return tao_phan_hoi_du_phong(noi_dung_moi, co_gemini_key=False), False

    co_thay_doi = [False]
    danh_sach_ham, ban_do_ham = _tao_bo_cong_cu(kho, co_thay_doi)
    huong_dan = _xay_dung_huong_dan_he_thong(kho)
    contents = _chuyen_lich_su_sang_contents(lich_su_gan_nhat, noi_dung_moi)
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
        for _ in range(4):
            phan_hoi = _goi_gemini_co_du_phong(client, danh_sach_model, contents, config)
            cac_lenh_goi = list(getattr(phan_hoi, "function_calls", None) or [])

            if not cac_lenh_goi:
                van_ban = (getattr(phan_hoi, "text", None) or "").strip()
                if van_ban:
                    return van_ban, co_thay_doi[0]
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
        return tao_phan_hoi_du_phong(noi_dung_moi, co_gemini_key=True), co_thay_doi[0]

    return (
        "Em đã ghi nhận xong yêu cầu của anh rồi ạ!"
        if co_thay_doi[0]
        else tao_phan_hoi_du_phong(noi_dung_moi, co_gemini_key=True)
    ), co_thay_doi[0]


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

    ban_du_phong = (
        f"Tổng kết ngày {ngay_str} của anh nè:\n"
        f"- Thói quen hoàn thành: {len(tq_xong)}/{len(tq_xong) + len(tq_chua)}.\n"
        f"- Nhắc nhở đã xong: {len(nn_xong)}, còn chờ: {len(nn_con)}.\n"
        "Anh nghỉ ngơi sớm giữ sức khỏe nhé, mai mình tiếp tục cố gắng cùng nhau!"
    )

    if not cai_dat.gemini_api_key:
        return ban_du_phong

    prompt_tong_ket = (
        f"Hãy viết bản tổng kết cuối ngày {ngay_str} ngắn gọn (3-5 câu), dịu dàng và động viên "
        "dựa trên dữ liệu thực tế sau (không bịa số liệu):\n"
        f"- Thói quen đã hoàn thành hôm nay ({len(tq_xong)}): {', '.join(tq_xong) if tq_xong else 'Chưa có'}\n"
        f"- Thói quen chưa làm hôm nay ({len(tq_chua)}): {', '.join(tq_chua) if tq_chua else 'Không còn'}\n"
        f"- Việc nhắc nhở đã xong trong ngày ({len(nn_xong)}): {', '.join(nn_xong) if nn_xong else 'Chưa có'}\n"
        f"- Việc nhắc nhở còn chờ/chưa xong ({len(nn_con)}): {', '.join(nn_con) if nn_con else 'Không còn'}"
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
