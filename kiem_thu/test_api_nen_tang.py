"""Bộ kiểm thử tự động cho nền tảng ứng dụng Vợ yêu."""

import base64
from datetime import date, datetime, timedelta
from pathlib import Path
import sys

from types import SimpleNamespace

from fastapi.testclient import TestClient
from google.genai import types
from pywebpush import WebPushException
import pytest

THU_MUC_GOC = Path(__file__).resolve().parent.parent
if str(THU_MUC_GOC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_GOC))

from api.index import app
from cong_cu.tao_icon_badge import _doc_png_rgba
from may_chu import bao_mat, cau_hinh
from may_chu.dich_vu import gui_thong_bao, ke_hoach_helper, lap_lich, thoi_tiet, thong_ke_thoi_quen, xu_ly_ai
from may_chu.tuyen_duong import thoi_tiet as tuyen_thoi_tiet
from may_chu.dich_vu.tinh_chuoi_thoi_quen import tinh_chuoi_tu_ngay
from may_chu.ket_noi_csdl import KhoTamCucBo, lay_kho_du_lieu


@pytest.fixture()
def kho_tam():
    return KhoTamCucBo()


@pytest.fixture()
def client(kho_tam: KhoTamCucBo, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MA_PIN_CA_NHAN", "")
    monkeypatch.setenv("JWT_SECRET", "jwt-secret-test-suite")
    cau_hinh.lay_cai_dat.cache_clear()
    app.dependency_overrides[lay_kho_du_lieu] = lambda: kho_tam
    app.dependency_overrides[bao_mat.yeu_cau_xac_thuc] = lambda: {
        "ma": 1,
        "ten_dang_nhap": "haole2005tg",
        "ten_hien_thi": "Chủ nhân",
        "vai_tro": "quan_tri",
        "phien_ban_token": 1,
    }
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()
    cau_hinh.lay_cai_dat.cache_clear()


@pytest.fixture()
def client_chua_dang_nhap(kho_tam: KhoTamCucBo, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("JWT_SECRET", "jwt-secret-test-suite")
    cau_hinh.lay_cai_dat.cache_clear()
    app.dependency_overrides[lay_kho_du_lieu] = lambda: kho_tam
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()
    cau_hinh.lay_cai_dat.cache_clear()


def test_tinh_chuoi_thoi_quen():
    hom_nay = date(2026, 12, 18)
    assert tinh_chuoi_tu_ngay([], hom_nay) == (0, 0)

    # Chuỗi 3 ngày liên tiếp tính tới hôm nay
    ngay_lien_tiep = [
        date(2026, 12, 16),
        date(2026, 12, 17),
        date(2026, 12, 18),
    ]
    assert tinh_chuoi_tu_ngay(ngay_lien_tiep, hom_nay) == (3, 3)

    # Hôm nay chưa check-in nhưng hôm qua có check-in -> chuỗi vẫn giữ 2
    assert tinh_chuoi_tu_ngay([date(2026, 12, 16), date(2026, 12, 17)], hom_nay) == (2, 2)

    # Chuỗi từng đạt 4 ngày trong quá khứ rồi đứt quãng
    lich_su_cu = [
        date(2026, 12, 1),
        date(2026, 12, 2),
        date(2026, 12, 3),
        date(2026, 12, 4),
        date(2026, 12, 18),
    ]
    assert tinh_chuoi_tu_ngay(lich_su_cu, hom_nay) == (1, 4)


def test_suc_khoe_va_tai_nguyen_tinh(client: TestClient):
    res = client.get("/api/suc-khoe")
    assert res.status_code == 200
    body = res.json()
    assert body["trang_thai"] == "ok"
    assert body["ten_du_an"] == "Vợ yêu"
    assert body["che_do_csdl"] == "tam_cuc_bo"

    trang_chu = client.get("/")
    assert trang_chu.status_code == 200
    assert "Vợ yêu" in trang_chu.text
    assert "#1A1AFF" in trang_chu.text
    assert "nut-micro" in trang_chu.text
    assert "tab-thong-ke" in trang_chu.text
    assert "bieu-do-xu-huong" in trang_chu.text
    assert "bieu-do-thoi-quen" in trang_chu.text

    manifest = client.get("/manifest.json")
    assert manifest.status_code == 200
    assert manifest.json()["name"] == "Vợ yêu"
    assert manifest.json()["short_name"] == "Vợ yêu"
    assert manifest.json()["theme_color"] == "#1A1AFF"

    assert client.get("/dich-vu-nen.js").status_code == 200
    assert client.get("/bieu_tuong/icon-192.png").status_code == 200


def test_luong_tro_chuyen_va_lich_su(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    cau_hinh.lay_cai_dat.cache_clear()

    assert client.get("/api/tin-nhan").json() == []

    rong = client.post("/api/tro-chuyen", json={"noi_dung": "   "})
    assert rong.status_code == 422

    gui = client.post("/api/tro-chuyen", json={"noi_dung": "Chào Vợ yêu nhé"})
    assert gui.status_code == 200
    du_lieu = gui.json()
    assert du_lieu["tin_nhan_nguoi_dung"]["vai_tro"] == "nguoi_dung"
    assert du_lieu["tin_nhan_tro_ly"]["vai_tro"] == "tro_ly"
    assert du_lieu["cap_nhat_du_lieu"] is False

    lich_su = client.get("/api/tin-nhan").json()
    assert len(lich_su) == 2
    assert lich_su[0]["noi_dung"] == "Chào Vợ yêu nhé"
    cau_hinh.lay_cai_dat.cache_clear()


def test_ai_function_calling_va_du_phong(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GEMINI_API_KEY", "khoa-gia-lap-test")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    cau_hinh.lay_cai_dat.cache_clear()

    luot_goi: list[tuple[str, int]] = []

    class FakeModels:
        def __init__(self) -> None:
            self._buoc = 0

        def generate_content(self, model: str, contents, config):
            luot_goi.append((model, len(contents)))
            # Giả lập model đầu lỗi tạm thời ở lượt 1 để kiểm tra fallback model dự phòng
            if self._buoc == 0 and model == "gemini-3.5-flash-lite":
                raise RuntimeError("503 tạm thời")

            if self._buoc == 0:
                self._buoc = 1
                fc1 = SimpleNamespace(
                    id="call_1",
                    name="tao_nhac_nho",
                    args={
                        "cong_viec": "Ôn từ vựng tiếng Anh",
                        "thoi_gian_nhac": "2026-12-18T20:00:00+07:00",
                    },
                )
                fc2 = SimpleNamespace(
                    id="call_2",
                    name="ghi_nhan_thoi_quen",
                    args={"ten_thoi_quen": "Tập thể dục", "da_hoan_thanh": True},
                )
                content = types.Content(role="model", parts=[types.Part.from_text(text="call")])
                return SimpleNamespace(
                    function_calls=[fc1, fc2],
                    candidates=[SimpleNamespace(content=content)],
                    text=None,
                )

            if self._buoc == 1:
                self._buoc = 2
                return SimpleNamespace(
                    function_calls=[],
                    candidates=[],
                    text="Em đã đặt lịch ôn từ vựng lúc 20:00 và check-in tập thể dục cho anh rồi nhé!",
                )

            if self._buoc == 2:
                self._buoc = 3
                fc3 = SimpleNamespace(
                    id="call_3",
                    name="hoan_thanh_nhac_nho",
                    args={"tu_khoa": "từ vựng"},
                )
                content = types.Content(role="model", parts=[types.Part.from_text(text="done")])
                return SimpleNamespace(
                    function_calls=[fc3],
                    candidates=[SimpleNamespace(content=content)],
                    text=None,
                )

            return SimpleNamespace(
                function_calls=[],
                candidates=[],
                text="Tuyệt quá, em đã đánh dấu xong nhắc nhở ôn từ vựng rồi ạ!",
            )

    fake_client = SimpleNamespace(models=FakeModels())
    monkeypatch.setattr(xu_ly_ai, "tao_client_gemini", lambda api_key: fake_client)

    res1 = client.post(
        "/api/tro-chuyen",
        json={"noi_dung": "Tối nay 8h nhắc ôn từ vựng tiếng Anh, hôm nay anh tập thể dục xong rồi"},
    )
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["cap_nhat_du_lieu"] is True
    assert "20:00" in body1["tin_nhan_tro_ly"]["noi_dung"]
    assert luot_goi[0][0] == "gemini-3.5-flash-lite"
    assert luot_goi[1][0] == "gemini-3.1-flash-lite"

    ds_nhac = client.get("/api/nhac-nho?trang_thai=cho_nhac").json()
    assert len(ds_nhac) == 1
    assert ds_nhac[0]["cong_viec"] == "Ôn từ vựng tiếng Anh"

    ds_tq = client.get("/api/thoi-quen").json()
    assert len(ds_tq) == 1
    assert ds_tq[0]["ten_thoi_quen"] == "Tập thể dục"
    assert ds_tq[0]["chuoi_hien_tai"] == 1
    assert ds_tq[0]["da_hoan_thanh_hom_nay"] is True

    res2 = client.post("/api/tro-chuyen", json={"noi_dung": "Anh ôn từ vựng xong rồi"})
    assert res2.status_code == 200
    assert res2.json()["cap_nhat_du_lieu"] is True
    assert client.get("/api/nhac-nho?trang_thai=da_xong").json()[0]["cong_viec"] == "Ôn từ vựng tiếng Anh"

    # Trường hợp tất cả model đều lỗi -> trả về thông điệp dự phòng thân thiện, không sập 500
    class BrokenModels:
        def generate_content(self, **kwargs):
            raise RuntimeError("Mất kết nối")

    monkeypatch.setattr(
        xu_ly_ai,
        "tao_client_gemini",
        lambda api_key: SimpleNamespace(models=BrokenModels()),
    )
    res_err = client.post("/api/tro-chuyen", json={"noi_dung": "Thử lúc mất mạng"})
    assert res_err.status_code == 200
    assert "gián đoạn" in res_err.json()["tin_nhan_tro_ly"]["noi_dung"]
    cau_hinh.lay_cai_dat.cache_clear()


def test_crud_nhac_nho(client: TestClient):
    moc_gio = datetime(2026, 12, 18, 20, 0, tzinfo=cau_hinh.MUI_GIO_VN)
    tao = client.post(
        "/api/nhac-nho",
        json={
            "cong_viec": "Ôn từ vựng tiếng Anh",
            "thoi_gian_nhac": moc_gio.isoformat(),
            "quy_tac_lap": "hang_ngay",
        },
    )
    assert tao.status_code == 201
    nhac = tao.json()
    ma = nhac["ma"]
    assert nhac["trang_thai"] == "cho_nhac"

    ds = client.get("/api/nhac-nho?trang_thai=cho_nhac").json()
    assert len(ds) == 1

    hoan = client.patch(
        f"/api/nhac-nho/{ma}",
        json={"hanh_dong": "hoan", "so_phut_hoan": 15},
    )
    assert hoan.status_code == 200
    assert hoan.json()["trang_thai"] == "cho_nhac"
    gio_sau = datetime.fromisoformat(hoan.json()["thoi_gian_nhac"])
    assert gio_sau >= moc_gio + timedelta(minutes=15)

    xong = client.patch(f"/api/nhac-nho/{ma}", json={"hanh_dong": "da_xong"})
    assert xong.status_code == 200
    assert xong.json()["trang_thai"] == "da_xong"

    xoa = client.delete(f"/api/nhac-nho/{ma}")
    assert xoa.status_code == 200
    assert xoa.json()["da_xoa"] is True
    assert client.patch(f"/api/nhac-nho/{ma}", json={"hanh_dong": "da_xong"}).status_code == 404


def test_thoi_quen_va_check_in(client: TestClient):
    tao = client.post(
        "/api/thoi-quen",
        json={"ten_thoi_quen": "Tập thể dục", "muc_tieu_ngay": 1},
    )
    assert tao.status_code == 201
    ma = tao.json()["ma"]
    assert tao.json()["da_hoan_thanh_hom_nay"] is False

    check_in = client.post(f"/api/thoi-quen/{ma}/ghi-nhan", json={"da_hoan_thanh": True})
    assert check_in.status_code == 200
    assert check_in.json()["chuoi_hien_tai"] == 1
    assert check_in.json()["chuoi_ky_luc"] == 1
    assert check_in.json()["da_hoan_thanh_hom_nay"] is True

    huy = client.post(f"/api/thoi-quen/{ma}/ghi-nhan", json={"da_hoan_thanh": False})
    assert huy.status_code == 200
    assert huy.json()["chuoi_hien_tai"] == 0
    assert huy.json()["chuoi_ky_luc"] == 1
    assert huy.json()["da_hoan_thanh_hom_nay"] is False

    assert client.post("/api/thoi-quen/9999/ghi-nhan", json={"da_hoan_thanh": True}).status_code == 404


def test_dang_ky_thiet_bi_va_xac_thuc_cron(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    dk = client.post(
        "/api/thong-bao/dang-ky",
        json={
            "dia_chi_push": "https://fcm.googleapis.com/fcm/send/example-token-123",
            "khoa_p256dh": "BExamplePublicKey1234567890",
            "khoa_auth": "AuthSecret123",
            "ten_thiet_bi": "iPhone của anh",
        },
    )
    assert dk.status_code == 200
    assert dk.json()["da_luu"] is True

    # Chưa đặt CRON_SECRET -> 503
    monkeypatch.setenv("CRON_SECRET", "")
    cau_hinh.lay_cai_dat.cache_clear()
    assert client.get("/api/lich-tu-dong/quet-nhac-nho").status_code == 503

    # Đặt CRON_SECRET -> kiểm tra từ chối sai khóa & chấp nhận đúng khóa
    monkeypatch.setenv("CRON_SECRET", "bi-mat-test-123")
    cau_hinh.lay_cai_dat.cache_clear()
    assert client.get("/api/lich-tu-dong/quet-nhac-nho?key=sai").status_code == 401
    assert client.get("/api/lich-tu-dong/quet-nhac-nho?key=bi-mat-test-123").status_code == 200
    assert (
        client.get(
            "/api/lich-tu-dong/tong-ket-ngay",
            headers={"Authorization": "Bearer bi-mat-test-123"},
        ).status_code
        == 200
    )
    cau_hinh.lay_cai_dat.cache_clear()


def test_sinh_khoa_vapid_va_gui_push_xoa_410(kho_tam: KhoTamCucBo):
    cap = gui_thong_bao.sinh_cap_khoa_vapid()
    assert len(cap["public_key"]) == 87
    assert len(cap["private_key"]) == 43

    kho_tam.luu_thiet_bi_thong_bao(
        dia_chi_push="https://push.example.com/hop-le",
        khoa_p256dh="p256dh_1",
        khoa_auth="auth_1",
        ten_thiet_bi="Thiết bị sống",
    )
    kho_tam.luu_thiet_bi_thong_bao(
        dia_chi_push="https://push.example.com/het-han",
        khoa_p256dh="p256dh_2",
        khoa_auth="auth_2",
        ten_thiet_bi="Thiết bị cũ",
    )

    da_nhan: list[str] = []
    headers_gui: list[dict] = []

    def fake_webpush(subscription_info, data, **kwargs):
        endpoint = subscription_info["endpoint"]
        if endpoint.endswith("/het-han"):
            resp_410 = SimpleNamespace(status_code=410, reason="Gone", text="Gone")
            raise WebPushException("Gone", response=resp_410)
        headers_gui.append(kwargs.get("headers") or {})
        da_nhan.append(endpoint)

    kq = gui_thong_bao.gui_web_push_hang_loat(
        kho=kho_tam,
        tieu_de="Thử nghiệm",
        noi_dung="Xin chào",
        public_key=cap["public_key"],
        private_key=cap["private_key"],
        email="ban@example.com",
        webpush_fn=fake_webpush,
    )
    assert kq["da_gui"] == 1
    assert kq["da_xoa_het_han"] == 1
    assert da_nhan == ["https://push.example.com/hop-le"]
    assert headers_gui == [{"Urgency": "high"}]
    assert len(kho_tam.lay_thiet_bi_thong_bao()) == 1


def test_quet_nhac_nho_lap_va_tong_ket_ngay(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    cap = gui_thong_bao.sinh_cap_khoa_vapid()
    monkeypatch.setenv("VAPID_PUBLIC_KEY", cap["public_key"])
    monkeypatch.setenv("VAPID_PRIVATE_KEY", cap["private_key"])
    monkeypatch.setenv("VAPID_EMAIL", "mailto:test@example.com")
    monkeypatch.setenv("CRON_SECRET", "cron-secret-test")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    cau_hinh.lay_cai_dat.cache_clear()

    # Kiểm tra tính lịch lặp hàng tháng ngày 31 -> 28/02/2027 (năm không nhuận)
    cuoi_thang_1 = datetime(2027, 1, 31, 9, 0, tzinfo=cau_hinh.MUI_GIO_VN)
    ke_tiep = lap_lich.tinh_thoi_gian_lap_ke_tiep(
        thoi_gian_goc=cuoi_thang_1,
        quy_tac_lap="hang_thang",
        moc_hien_tai=cuoi_thang_1,
    )
    assert ke_tiep == datetime(2027, 2, 28, 9, 0, tzinfo=cau_hinh.MUI_GIO_VN)

    # Tạo 1 thiết bị + 1 nhắc nhở đã đến hạn có quy tắc lặp hằng ngày
    kho_tam.luu_thiet_bi_thong_bao(
        dia_chi_push="https://push.example.com/pc",
        khoa_p256dh="p256dh_pc",
        khoa_auth="auth_pc",
        ten_thiet_bi="PC",
    )
    qua_han = cau_hinh.gio_hien_tai_vn() - timedelta(minutes=5)
    nn = kho_tam.tao_nhac_nho("Uống vitamin", qua_han, "hang_ngay")

    da_day: list[str] = []
    monkeypatch.setattr(
        gui_thong_bao,
        "webpush",
        lambda subscription_info, data, **kwargs: da_day.append(data),
    )

    res_quet = client.get("/api/lich-tu-dong/quet-nhac-nho?key=cron-secret-test")
    assert res_quet.status_code == 200
    body_quet = res_quet.json()
    assert body_quet["so_nhac_nho_den_han"] == 1
    assert body_quet["so_lich_lap_tao_moi"] == 1
    assert body_quet["tong_push_da_gui"] == 1
    assert len(da_day) == 1

    # Nhắc nhở cũ đổi thành da_gui, nhắc nhở lặp mới đang cho_nhac
    assert kho_tam.lay_nhac_nho_theo_ma(nn["ma"])["trang_thai"] == "da_gui"
    assert len(kho_tam.lay_nhac_nho(trang_thai="cho_nhac")) == 1

    # Endpoint quét cục bộ phải bị chặn 403 khi VERCEL=1, nhưng /api/nhac-nho/kiem-tra-den-han vẫn hoạt động cho app đang mở
    monkeypatch.setenv("VERCEL", "1")
    cau_hinh.lay_cai_dat.cache_clear()
    assert client.post("/api/thong-bao/quet-cuc-bo").status_code == 403

    kho_tam.tao_nhac_nho("Chuông Messenger", qua_han, "khong")
    res_fg = client.post("/api/nhac-nho/kiem-tra-den-han")
    assert res_fg.status_code == 200
    assert res_fg.json()["so_nhac_nho_den_han"] == 1
    assert res_fg.json()["danh_sach_den_han"][0]["cong_viec"] == "Chuông Messenger"

    # Kiểm tra tổng kết ngày lưu vào tin_nhan và đẩy push
    monkeypatch.setenv("VERCEL", "0")
    cau_hinh.lay_cai_dat.cache_clear()
    tq = kho_tam.tao_thoi_quen("Uống đủ nước", 1)
    kho_tam.ghi_nhan_thoi_quen(tq["ma"], cau_hinh.ngay_hom_nay_vn(), True)

    res_tk = client.get("/api/lich-tu-dong/tong-ket-ngay?key=cron-secret-test")
    assert res_tk.status_code == 200
    assert res_tk.json()["ket_qua_push"]["da_gui"] == 1
    assert len(kho_tam.lay_tin_nhan()) == 1
    assert kho_tam.lay_tin_nhan()[0]["vai_tro"] == "tro_ly"
    cau_hinh.lay_cai_dat.cache_clear()


def test_bao_mat_dang_nhap_tai_khoan(client_chua_dang_nhap: TestClient):
    # Chưa đăng nhập -> trang-thai báo yeu_cau_dang_nhap=True, da_dang_nhap=False; API nghiệp vụ trả 401
    tt = client_chua_dang_nhap.get("/api/xac-thuc/trang-thai")
    assert tt.status_code == 200
    assert tt.json() == {
        "yeu_cau_dang_nhap": True,
        "da_dang_nhap": False,
        "nguoi_dung": None,
    }
    assert client_chua_dang_nhap.get("/api/tin-nhan").status_code == 401
    assert client_chua_dang_nhap.get("/api/nhac-nho").status_code == 401
    assert client_chua_dang_nhap.get("/api/chi-tieu").status_code == 401

    # Sai mật khẩu -> 401
    sai = client_chua_dang_nhap.post(
        "/api/xac-thuc/dang-nhap",
        json={"ten_dang_nhap": "haole2005tg", "mat_khau": "sai-mat-khau"},
    )
    assert sai.status_code == 401

    # Đúng tài khoản mặc định -> nhận cookie phien_vo_yeu dài hạn (365 ngày) và vào được API nghiệp vụ
    dung = client_chua_dang_nhap.post(
        "/api/xac-thuc/dang-nhap",
        json={
            "ten_dang_nhap": "haole2005tg",
            "mat_khau": "lenhuthao2005tg",
            "ghi_nho_thiet_bi": True,
        },
    )
    assert dung.status_code == 200
    assert dung.json()["da_dang_nhap"] is True
    assert dung.json()["nguoi_dung"]["ten_dang_nhap"] == "haole2005tg"
    set_cookie = dung.headers.get("set-cookie", "")
    assert "phien_vo_yeu=" in set_cookie
    assert "Max-Age=31536000" in set_cookie

    assert client_chua_dang_nhap.get("/api/tin-nhan").status_code == 200
    assert client_chua_dang_nhap.get("/api/chi-tieu").status_code == 200
    tao = client_chua_dang_nhap.post(
        "/api/nhac-nho",
        json={
            "cong_viec": "Kiểm tra cookie SW",
            "thoi_gian_nhac": cau_hinh.gio_hien_tai_vn().isoformat(),
            "quy_tac_lap": "khong",
        },
    )
    assert tao.status_code == 201
    ma = tao.json()["ma"]
    assert client_chua_dang_nhap.patch(f"/api/nhac-nho/{ma}", json={"hanh_dong": "da_xong"}).status_code == 200

    # Đăng xuất -> cookie bị xóa -> quay lại 401
    client_chua_dang_nhap.post("/api/xac-thuc/dang-xuat")
    assert client_chua_dang_nhap.get("/api/tin-nhan").status_code == 401
    assert client_chua_dang_nhap.get("/api/thoi-quen/thong-ke").status_code == 401
    assert client_chua_dang_nhap.get("/api/ke-hoach").status_code == 401
    assert client_chua_dang_nhap.get("/api/chi-tieu").status_code == 401


def test_khoa_tai_khoan_5_lan_sai(client_chua_dang_nhap: TestClient):
    for _ in range(4):
        res = client_chua_dang_nhap.post(
            "/api/xac-thuc/dang-nhap",
            json={"ten_dang_nhap": "haole2005tg", "mat_khau": "sai-mat-khau"},
        )
        assert res.status_code == 401

    lan_5 = client_chua_dang_nhap.post(
        "/api/xac-thuc/dang-nhap",
        json={"ten_dang_nhap": "haole2005tg", "mat_khau": "sai-mat-khau"},
    )
    assert lan_5.status_code == 429

    # Kể cả nhập đúng mật khẩu trong lúc đang bị khóa vẫn trả 429
    thu_lai = client_chua_dang_nhap.post(
        "/api/xac-thuc/dang-nhap",
        json={"ten_dang_nhap": "haole2005tg", "mat_khau": "lenhuthao2005tg"},
    )
    assert thu_lai.status_code == 429


def test_dang_xuat_tat_ca_thu_hoi_token(client_chua_dang_nhap: TestClient):
    dn = client_chua_dang_nhap.post(
        "/api/xac-thuc/dang-nhap",
        json={"ten_dang_nhap": "haole2005tg", "mat_khau": "lenhuthao2005tg"},
    )
    assert dn.status_code == 200
    token_cu = client_chua_dang_nhap.cookies.get("phien_vo_yeu")
    assert token_cu

    # Thu hồi toàn bộ phiên
    dx_tat_ca = client_chua_dang_nhap.post("/api/xac-thuc/dang-xuat-tat-ca")
    assert dx_tat_ca.status_code == 200
    assert dx_tat_ca.json()["da_thu_hoi_tat_ca"] is True

    # Cookie/Bearer token cũ lập tức bị từ chối (401) do phien_ban_token đã tăng
    res = client_chua_dang_nhap.get(
        "/api/tin-nhan",
        headers={"Authorization": f"Bearer {token_cu}"},
    )
    assert res.status_code == 401


def test_thong_ke_thoi_quen_tuan_va_thang(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    import calendar as _cal

    # Cố định mốc Chủ Nhật 2026-12-27 để tuần (21-27/12) và tháng (01-31/12) chứa trọn các ngày test
    hom_nay = date(2026, 12, 27)
    monkeypatch.setattr("may_chu.tuyen_duong.thoi_quen.ngay_hom_nay_vn", lambda: hom_nay)

    # Khi chưa có thói quen nào -> không lỗi chia cho 0
    trong = client.get("/api/thoi-quen/thong-ke?pham_vi=tuan")
    assert trong.status_code == 200
    assert trong.json()["tong_quan"]["tong_thoi_quen"] == 0
    assert len(trong.json()["theo_ngay"]) == 7

    # Tạo 2 thói quen và ghi nhận 2 ngày cuối tuần
    tq1 = kho_tam.tao_thoi_quen("Đọc sách", 1)
    tq2 = kho_tam.tao_thoi_quen("Tập thể dục", 1)
    kho_tam.ghi_nhan_thoi_quen(tq1["ma"], hom_nay, True)
    kho_tam.ghi_nhan_thoi_quen(tq1["ma"], hom_nay - timedelta(days=1), True)
    kho_tam.ghi_nhan_thoi_quen(tq2["ma"], hom_nay, True)

    tuan = client.get("/api/thoi-quen/thong-ke?pham_vi=tuan")
    assert tuan.status_code == 200
    dt_tuan = tuan.json()
    assert dt_tuan["pham_vi"] == "tuan"
    assert len(dt_tuan["theo_ngay"]) == 7
    assert dt_tuan["tong_quan"]["tong_thoi_quen"] == 2
    assert dt_tuan["tong_quan"]["tong_luot_hoan_thanh"] == 3
    assert dt_tuan["theo_ngay"][-1]["ty_le_phan_tram"] == 100.0
    assert dt_tuan["theo_ngay"][-2]["ty_le_phan_tram"] == 50.0
    assert dt_tuan["theo_thoi_quen"][0]["ten_thoi_quen"] == "Đọc sách"
    assert dt_tuan["theo_thoi_quen"][0]["so_ngay_hoan_thanh"] == 2

    thang = client.get("/api/thoi-quen/thong-ke?pham_vi=thang")
    assert thang.status_code == 200
    dt_thang = thang.json()
    assert dt_thang["pham_vi"] == "thang"
    assert len(dt_thang["theo_ngay"]) == _cal.monthrange(hom_nay.year, hom_nay.month)[1]
    assert dt_thang["tong_quan"]["tong_luot_hoan_thanh"] == 3

    # Kiểm tra thuần logic khi dữ liệu nằm ngoài tuần vẫn tính đúng trong tháng 12
    ngay_xa = hom_nay - timedelta(days=10)
    kho_tam.ghi_nhan_thoi_quen(tq2["ma"], ngay_xa, True)
    kq_tuan = thong_ke_thoi_quen.tinh_thong_ke_thoi_quen(
        danh_sach_thoi_quen=kho_tam.lay_thoi_quen(hom_nay),
        danh_sach_nhat_ky=kho_tam.lay_nhat_ky_thoi_quen(date(2026, 12, 21), date(2026, 12, 27)),
        pham_vi="tuan",
        ngay_moc=hom_nay,
    )
    assert kq_tuan["tong_quan"]["tong_luot_hoan_thanh"] == 3
    kq_thang = thong_ke_thoi_quen.tinh_thong_ke_thoi_quen(
        danh_sach_thoi_quen=kho_tam.lay_thoi_quen(hom_nay),
        danh_sach_nhat_ky=kho_tam.lay_nhat_ky_thoi_quen(date(2026, 12, 1), date(2026, 12, 31)),
        pham_vi="thang",
        ngay_moc=hom_nay,
    )
    assert kq_thang["tong_quan"]["tong_luot_hoan_thanh"] == 4


def test_xoa_thoi_quen_va_chong_trung(client: TestClient):
    tao1 = client.post(
        "/api/thoi-quen",
        json={"ten_thoi_quen": "Đọc sách", "muc_tieu_ngay": 1},
    )
    assert tao1.status_code == 201
    ma1 = tao1.json()["ma"]

    # Check-in để phát sinh nhật ký
    assert client.post(f"/api/thoi-quen/{ma1}/ghi-nhan", json={"da_hoan_thanh": True}).status_code == 200

    # Trùng tên (khác hoa/thường và khoảng trắng thừa) -> 409 Conflict
    trung = client.post(
        "/api/thoi-quen",
        json={"ten_thoi_quen": "  đọc   SÁCH  ", "muc_tieu_ngay": 1},
    )
    assert trung.status_code == 409

    # Xóa thói quen -> xóa luôn nhật ký liên quan
    xoa = client.delete(f"/api/thoi-quen/{ma1}")
    assert xoa.status_code == 200
    assert xoa.json() == {"da_xoa": True, "ma": ma1}
    assert client.get("/api/thoi-quen").json() == []
    assert client.get("/api/thoi-quen/thong-ke?pham_vi=tuan").json()["tong_quan"]["tong_thoi_quen"] == 0
    assert client.delete(f"/api/thoi-quen/{ma1}").status_code == 404

    # Sau khi xóa có thể tạo lại bình thường
    tao_lai = client.post("/api/thoi-quen", json={"ten_thoi_quen": "Đọc sách"})
    assert tao_lai.status_code == 201


def test_crud_va_chuyen_ke_hoach(client: TestClient):
    hom_nay = cau_hinh.ngay_hom_nay_vn()
    ngay_mai = hom_nay + timedelta(days=1)

    kh_thap = client.post(
        "/api/ke-hoach",
        json={"tieu_de": "Dọn bàn làm việc", "loai_ke_hoach": "ngay", "muc_do_uu_tien": "thap"},
    )
    kh_cao = client.post(
        "/api/ke-hoach",
        json={
            "tieu_de": "Nộp báo cáo",
            "loai_ke_hoach": "ngay",
            "muc_do_uu_tien": "cao",
            "mo_ta": "Kiểm tra số liệu trước khi gửi",
        },
    )
    kh_tuan = client.post(
        "/api/ke-hoach",
        json={"tieu_de": "Chạy bộ 3 buổi", "loai_ke_hoach": "tuan", "muc_do_uu_tien": "cao"},
    )
    kh_thang = client.post(
        "/api/ke-hoach",
        json={"tieu_de": "Tiết kiệm 5 triệu", "loai_ke_hoach": "thang"},
    )
    assert kh_thap.status_code == 201
    assert kh_cao.status_code == 201
    assert kh_tuan.status_code == 201
    assert kh_thang.status_code == 201

    assert date.fromisoformat(kh_tuan.json()["ngay_muc_tieu"]) == ke_hoach_helper.chuan_hoa_ngay_muc_tieu(
        "tuan", hom_nay
    )
    assert date.fromisoformat(kh_thang.json()["ngay_muc_tieu"]) == ke_hoach_helper.chuan_hoa_ngay_muc_tieu(
        "thang", hom_nay
    )

    ds_ngay = client.get("/api/ke-hoach?loai_ke_hoach=ngay").json()
    assert [x["tieu_de"] for x in ds_ngay["danh_sach"]] == ["Nộp báo cáo", "Dọn bàn làm việc"]
    assert ds_ngay["tien_do"] == {"tong_so": 2, "da_hoan_thanh": 0, "ty_le_phan_tram": 0.0}

    # Đánh dấu hoàn thành mục ưu tiên cao -> tiến độ 50% và bị đẩy xuống sau mục chưa xong
    ma_cao = kh_cao.json()["ma"]
    xong = client.patch(f"/api/ke-hoach/{ma_cao}", json={"da_hoan_thanh": True})
    assert xong.status_code == 200
    assert xong.json()["da_hoan_thanh"] is True
    assert xong.json()["thoi_gian_hoan_thanh"] is not None

    ds_sau = client.get("/api/ke-hoach?loai_ke_hoach=ngay").json()
    assert ds_sau["tien_do"] == {"tong_so": 2, "da_hoan_thanh": 1, "ty_le_phan_tram": 50.0}
    assert ds_sau["danh_sach"][0]["tieu_de"] == "Dọn bàn làm việc"

    # Chuyển một kế hoạch tuần sang "Làm hôm nay"
    ma_tuan = kh_tuan.json()["ma"]
    chuyen_hom_nay = client.patch(
        f"/api/ke-hoach/{ma_tuan}",
        json={"hanh_dong_chuyen": "lam_hom_nay"},
    )
    assert chuyen_hom_nay.status_code == 200
    assert chuyen_hom_nay.json()["loai_ke_hoach"] == "ngay"
    assert date.fromisoformat(chuyen_hom_nay.json()["ngay_muc_tieu"]) == hom_nay
    assert client.get("/api/ke-hoach?loai_ke_hoach=tuan").json()["tien_do"]["tong_so"] == 0

    # Dời một kế hoạch hôm nay sang ngày mai
    ma_thap = kh_thap.json()["ma"]
    doi_mai = client.patch(
        f"/api/ke-hoach/{ma_thap}",
        json={"hanh_dong_chuyen": "doi_ngay_mai"},
    )
    assert doi_mai.status_code == 200
    assert date.fromisoformat(doi_mai.json()["ngay_muc_tieu"]) == ngay_mai
    assert len(client.get("/api/ke-hoach?loai_ke_hoach=ngay").json()["danh_sach"]) == 3
    assert len(client.get("/api/ke-hoach?loai_ke_hoach=ngay&chi_ky_hien_tai=true").json()["danh_sach"]) == 2

    # Xóa kế hoạch
    xoa = client.delete(f"/api/ke-hoach/{ma_thap}")
    assert xoa.status_code == 200
    assert xoa.json() == {"da_xoa": True, "ma": ma_thap}
    assert client.delete(f"/api/ke-hoach/{ma_thap}").status_code == 404


def test_ai_va_tong_ket_ke_hoach(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("GEMINI_API_KEY", "khoa-test-ke-hoach")
    cau_hinh.lay_cai_dat.cache_clear()

    class FakeModelsKeHoach:
        def __init__(self) -> None:
            self._buoc = 0

        def generate_content(self, *, model: str, contents, config):
            self._buoc += 1
            if self._buoc == 1:
                fc = SimpleNamespace(
                    id="kh_1",
                    name="tao_ke_hoach",
                    args={
                        "tieu_de": "Ôn thi môn Hệ phân tán",
                        "loai_ke_hoach": "tuan",
                        "muc_do_uu_tien": "cao",
                    },
                )
                content = types.Content(role="model", parts=[types.Part.from_text(text="call")])
                return SimpleNamespace(
                    function_calls=[fc],
                    candidates=[SimpleNamespace(content=content)],
                    text=None,
                )
            if self._buoc == 2:
                return SimpleNamespace(
                    function_calls=[],
                    candidates=[],
                    text="Em đã thêm mục tiêu ôn thi tuần này ở mức ưu tiên cao rồi nhé!",
                )
            if self._buoc == 3:
                fc_xem = SimpleNamespace(
                    id="kh_2",
                    name="xem_ke_hoach",
                    args={"loai_ke_hoach": "tuan", "trang_thai": "chua_xong"},
                )
                fc_xong = SimpleNamespace(
                    id="kh_3",
                    name="hoan_thanh_ke_hoach",
                    args={"tu_khoa": "Hệ phân tán", "loai_ke_hoach": "tuan"},
                )
                content = types.Content(role="model", parts=[types.Part.from_text(text="done")])
                return SimpleNamespace(
                    function_calls=[fc_xem, fc_xong],
                    candidates=[SimpleNamespace(content=content)],
                    text=None,
                )
            return SimpleNamespace(
                function_calls=[],
                candidates=[],
                text="Tuyệt vời, em đã đánh dấu hoàn thành mục tiêu Hệ phân tán rồi ạ!",
            )

    fake_client = SimpleNamespace(models=FakeModelsKeHoach())
    monkeypatch.setattr(
        xu_ly_ai,
        "tao_client_gemini",
        lambda api_key: fake_client,
    )

    res1 = client.post(
        "/api/tro-chuyen",
        json={"noi_dung": "Thêm kế hoạch tuần này ôn thi môn Hệ phân tán ưu tiên cao"},
    )
    assert res1.status_code == 200
    assert res1.json()["cap_nhat_du_lieu"] is True

    ds_tuan = client.get("/api/ke-hoach?loai_ke_hoach=tuan").json()
    assert ds_tuan["tien_do"]["tong_so"] == 1
    assert ds_tuan["danh_sach"][0]["da_hoan_thanh"] is False

    res2 = client.post(
        "/api/tro-chuyen",
        json={"noi_dung": "Em ơi anh học xong Hệ phân tán rồi"},
    )
    assert res2.status_code == 200
    assert client.get("/api/ke-hoach?loai_ke_hoach=tuan").json()["tien_do"]["da_hoan_thanh"] == 1

    # Tổng kết 22:00 VN có nhắc tới kế hoạch cá nhân
    kho_tam.tao_ke_hoach("Trả tiền điện", loai_ke_hoach="ngay")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    cau_hinh.lay_cai_dat.cache_clear()
    kq_tong_ket = lap_lich.thuc_hien_tong_ket_ngay(
        kho=kho_tam,
        cai_dat=cau_hinh.lay_cai_dat(),
    )
    assert "Kế hoạch hôm nay" in kq_tong_ket["noi_dung_tong_ket"]
    cau_hinh.lay_cai_dat.cache_clear()


def test_badge_thong_bao_android_trong_suot(client: TestClient):
    badge_path = THU_MUC_GOC / "giao_dien" / "bieu_tuong" / "badge-96.png"
    assert badge_path.is_file()

    w, h, rows = _doc_png_rgba(badge_path)
    assert (w, h) == (96, 96)
    # Góc ngoài và tâm trái tim bên trong bong bóng phải trong suốt (alpha == 0)
    assert rows[0][3] == 0
    assert rows[42][48 * 4 + 3] == 0
    # Phần viền trên thân bong bóng phải hiển thị đặc (alpha > 200)
    assert rows[24][48 * 4 + 3] > 200

    res = client.get("/bieu_tuong/badge-96.png")
    assert res.status_code == 200

    sw_js = (THU_MUC_GOC / "giao_dien" / "dich-vu-nen.js").read_text(encoding="utf-8")
    app_js = (THU_MUC_GOC / "giao_dien" / "ma_nguon" / "ung_dung.js").read_text(encoding="utf-8")
    assert 'badge: "/bieu_tuong/badge-96.png"' in sw_js
    assert 'badge: "/bieu_tuong/badge-96.png"' in app_js


def test_action_cards_sua_gio_va_vision_hinh_anh(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("GEMINI_API_KEY", "khoa-test-vision")
    cau_hinh.lay_cai_dat.cache_clear()

    # Kiểm tra lỗi đầu vào rỗng hoặc ảnh sai định dạng -> 422
    assert client.post("/api/tro-chuyen", json={"noi_dung": "   "}).status_code == 422
    assert (
        client.post(
            "/api/tro-chuyen",
            json={"noi_dung": "", "hinh_anh_base64": "khong_phai_base64", "loai_mime_anh": "image/jpeg"},
        ).status_code
        == 422
    )
    anh_gia = base64.b64encode(b"\xff\xd8\xff\xe0test-jpeg-bytes").decode("ascii")
    assert (
        client.post(
            "/api/tro-chuyen",
            json={"noi_dung": "Đọc ảnh", "hinh_anh_base64": anh_gia, "loai_mime_anh": "application/pdf"},
        ).status_code
        == 422
    )

    da_nhan_anh: list[bool] = []

    class FakeModelsVision:
        def __init__(self) -> None:
            self._buoc = 0

        def generate_content(self, *, model: str, contents, config):
            self._buoc += 1
            if self._buoc == 1:
                cac_phan = contents[-1].parts
                da_nhan_anh.append(
                    any(getattr(p, "inline_data", None) is not None for p in cac_phan)
                )
                fc1 = SimpleNamespace(
                    id="v1",
                    name="tao_nhac_nho",
                    args={
                        "cong_viec": "Báo thức họp nhóm",
                        "thoi_gian_nhac": "2026-12-19T13:20:00+07:00",
                        "quy_tac_lap": "khong",
                    },
                )
                fc2 = SimpleNamespace(
                    id="v2",
                    name="tao_nhac_nho",
                    args={
                        "cong_viec": "Đóng tiền điện",
                        "thoi_gian_nhac": "2026-12-19T19:00:00+07:00",
                        "quy_tac_lap": "khong",
                    },
                )
                content = types.Content(role="model", parts=[types.Part.from_text(text="vision")])
                return SimpleNamespace(
                    function_calls=[fc1, fc2],
                    candidates=[SimpleNamespace(content=content)],
                    text=None,
                )
            return SimpleNamespace(
                function_calls=[],
                candidates=[],
                text="Em đã đọc ảnh và tạo 2 lịch nhắc vào bảng nhắc nhở cho anh rồi nhé!",
            )

    fake_client = SimpleNamespace(models=FakeModelsVision())
    monkeypatch.setattr(xu_ly_ai, "tao_client_gemini", lambda api_key: fake_client)

    res = client.post(
        "/api/tro-chuyen",
        json={"noi_dung": "", "hinh_anh_base64": anh_gia, "loai_mime_anh": "image/jpeg"},
    )
    assert res.status_code == 200
    assert da_nhan_anh == [True]
    body = res.json()
    assert body["cap_nhat_du_lieu"] is True
    assert body["tin_nhan_nguoi_dung"]["noi_dung"] == "[Đã gửi 1 hình ảnh để phân tích]"
    action_cards = body["tin_nhan_tro_ly"]["du_lieu_kem"]
    assert isinstance(action_cards, list) and len(action_cards) == 2
    assert action_cards[0]["loai"] == "nhac_nho"
    assert action_cards[0]["tieu_de"] == "Báo thức họp nhóm"

    # Lịch sử GET /api/tin-nhan vẫn giữ nguyên du_lieu_kem (Action Cards)
    lich_su = client.get("/api/tin-nhan").json()
    assert lich_su[-1]["du_lieu_kem"][0]["ma"] == action_cards[0]["ma"]

    # Thử thao tác [Sửa giờ] từ Action Card qua PATCH sua_gio
    ma_nhac = action_cards[0]["ma"]
    assert client.patch(f"/api/nhac-nho/{ma_nhac}", json={"hanh_dong": "sua_gio"}).status_code == 422
    gio_moi = datetime(2026, 12, 19, 14, 15, tzinfo=cau_hinh.MUI_GIO_VN)
    sua = client.patch(
        f"/api/nhac-nho/{ma_nhac}",
        json={"hanh_dong": "sua_gio", "thoi_gian_nhac_moi": gio_moi.isoformat()},
    )
    assert sua.status_code == 200
    assert datetime.fromisoformat(sua.json()["thoi_gian_nhac"]) == gio_moi
    assert sua.json()["trang_thai"] == "cho_nhac"
    cau_hinh.lay_cai_dat.cache_clear()


def test_smart_nudge_thoi_quen_21h(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    cap_khoa = gui_thong_bao.sinh_cap_khoa_vapid()
    monkeypatch.setenv("VAPID_PUBLIC_KEY", cap_khoa["public_key"])
    monkeypatch.setenv("VAPID_PRIVATE_KEY", cap_khoa["private_key"])
    monkeypatch.setenv("CRON_SECRET", "cron-smart-nudge")
    cau_hinh.lay_cai_dat.cache_clear()

    # Đăng ký 1 thiết bị push và 1 thói quen chưa check-in hôm nay
    kho_tam.luu_thiet_bi_thong_bao("https://push.example/smart-nudge", "p256", "auth", "Android")
    tq = kho_tam.tao_thoi_quen("Tập thể dục", 1)

    da_day: list[dict[str, str]] = []

    def fake_webpush(subscription_info, data, **kwargs):
        import json

        da_day.append(json.loads(data))
        return SimpleNamespace(status_code=201)

    monkeypatch.setattr(gui_thong_bao, "webpush", fake_webpush)

    # Thiếu khóa -> 401
    assert client.get("/api/lich-tu-dong/nhac-thoi-quen").status_code == 401

    # Chưa check-in hôm nay -> gửi thông báo + lưu tin nhắn nhắc khéo
    lan1 = client.get("/api/lich-tu-dong/nhac-thoi-quen?key=cron-smart-nudge")
    assert lan1.status_code == 200
    assert lan1.json()["trang_thai"] == "da_nhac"
    assert "Tập thể dục" in lan1.json()["noi_dung"]
    assert len(da_day) == 1
    assert da_day[0]["url"] == "/?tab=thoi-quen"

    # Gọi lại trong cùng ngày -> bỏ qua, không gửi trùng
    lan2 = client.get("/api/lich-tu-dong/nhac-thoi-quen?key=cron-smart-nudge")
    assert lan2.status_code == 200
    assert lan2.json()["ly_do"] == "da_nhac_hom_nay"
    assert len(da_day) == 1

    # Nếu đã check-in hết -> bỏ qua
    kho_tam.ghi_nhan_thoi_quen(tq["ma"], cau_hinh.ngay_hom_nay_vn(), True)
    kq_het = lap_lich.thuc_hien_nhac_thoi_quen_chua_xong(
        kho=kho_tam,
        cai_dat=cau_hinh.lay_cai_dat(),
        webpush_fn=fake_webpush,
    )
    assert kq_het["ly_do"] == "da_hoan_thanh_het"
    cau_hinh.lay_cai_dat.cache_clear()


def _tao_du_bao_open_meteo_gia(ngay_moc: date, cac_gio_mua: set[int]) -> dict:
    times = []
    temps = []
    probs = []
    precips = []
    codes = []
    for buoc_ngay in range(2):
        ngay_hien = ngay_moc + timedelta(days=buoc_ngay)
        for gio in range(24):
            times.append(f"{ngay_hien.isoformat()}T{gio:02d}:00")
            temps.append(27.0 + (gio % 6))
            co_mua = buoc_ngay == 0 and gio in cac_gio_mua
            probs.append(85 if co_mua else 10)
            precips.append(4.2 if co_mua else 0.0)
            codes.append(63 if co_mua else 1)
    return {
        "hourly": {
            "time": times,
            "temperature_2m": temps,
            "precipitation_probability": probs,
            "precipitation": precips,
            "weather_code": codes,
        }
    }


def test_giao_dien_xoa_nhan_supabase_va_co_sua_gio_thoi_tiet():
    khung_chat_js = (THU_MUC_GOC / "giao_dien" / "ma_nguon" / "khung_chat.js").read_text(
        encoding="utf-8"
    )
    ung_dung_js = (THU_MUC_GOC / "giao_dien" / "ma_nguon" / "ung_dung.js").read_text(
        encoding="utf-8"
    )
    index_html = (THU_MUC_GOC / "giao_dien" / "index.html").read_text(encoding="utf-8")

    assert "Supabase" not in khung_chat_js
    assert "sua_gio" in ung_dung_js
    assert "cd-lay-gps" in index_html
    assert "cd-chon-khu-vuc" in index_html
    assert (THU_MUC_GOC / "giao_dien" / "ma_nguon" / "thoi_tiet_ui.js").exists()


def test_phan_tich_thoi_tiet_ca_ngay_va_sap_mua():
    ngay_test = date(2026, 12, 18)
    moc_sang = datetime(2026, 12, 18, 6, 0, tzinfo=cau_hinh.MUI_GIO_VN)

    # Trường hợp chiều có mưa lúc 15:00
    du_bao_mua = _tao_du_bao_open_meteo_gia(ngay_test, {15, 16})
    kq_mua = thoi_tiet.phan_tich_du_bao_ca_ngay(du_bao_mua, moc_hien_tai=moc_sang)
    assert kq_mua["chieu_nay_co_mua"] is True
    assert kq_mua["gio_mua_chieu"] == "15:00"
    assert kq_mua["xac_suat_mua_chieu"] == 85

    tieu_de_mua, ban_tin_mua = thoi_tiet.tao_ban_tin_thoi_tiet_sang("TP. Hồ Chí Minh", kq_mua)
    assert "có mưa" in tieu_de_mua
    assert "- Sáng:" in ban_tin_mua
    assert "- Trưa - Chiều:" in ban_tin_mua
    assert "- Tối:" in ban_tin_mua
    assert "mang theo áo mưa" in ban_tin_mua

    # Trường hợp cả ngày nắng ráo -> vẫn gửi đủ dự báo cả ngày
    du_bao_nang = _tao_du_bao_open_meteo_gia(ngay_test, set())
    kq_nang = thoi_tiet.phan_tich_du_bao_ca_ngay(du_bao_nang, moc_hien_tai=moc_sang)
    assert kq_nang["chieu_nay_co_mua"] is False
    tieu_de_nang, ban_tin_nang = thoi_tiet.tao_ban_tin_thoi_tiet_sang("TP. Hồ Chí Minh", kq_nang)
    assert "TP. Hồ Chí Minh" in tieu_de_nang
    assert "- Sáng:" in ban_tin_nang
    assert "- Trưa - Chiều:" in ban_tin_nang
    assert "- Tối:" in ban_tin_nang
    assert "trời khá đẹp" in ban_tin_nang

    # Kiểm tra sắp mưa trong 1-3 giờ tới
    moc_chieu = datetime(2026, 12, 18, 14, 0, tzinfo=cau_hinh.MUI_GIO_VN)
    sap_mua = thoi_tiet.phan_tich_sap_mua(du_bao_mua, moc_hien_tai=moc_chieu, so_gio_toi=3)
    assert sap_mua["sap_mua"] is True
    assert sap_mua["gio_bat_dau"] == "15:00"
    assert sap_mua["xac_suat_cao_nhat"] == 85


def test_api_thoi_tiet_va_cron_chu_dong(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    cap_khoa = gui_thong_bao.sinh_cap_khoa_vapid()
    monkeypatch.setenv("CRON_SECRET", "cron-weather-secret")
    monkeypatch.setenv("VAPID_PUBLIC_KEY", cap_khoa["public_key"])
    monkeypatch.setenv("VAPID_PRIVATE_KEY", cap_khoa["private_key"])
    cau_hinh.lay_cai_dat.cache_clear()

    kho_tam.luu_thiet_bi_thong_bao("https://push.example.com/weather-1", "p256", "auth", "Test")
    da_day = []

    def fake_webpush(**kwargs):
        da_day.append(kwargs)
        return SimpleNamespace(status_code=201)

    monkeypatch.setattr(gui_thong_bao, "webpush", fake_webpush)

    hom_nay = date(2026, 12, 18)
    gio_gia = [datetime(2026, 12, 18, 6, 0, tzinfo=cau_hinh.MUI_GIO_VN)]
    du_bao_mua = _tao_du_bao_open_meteo_gia(hom_nay, {15})

    monkeypatch.setattr(lap_lich, "gio_hien_tai_vn", lambda: gio_gia[0])
    monkeypatch.setattr(tuyen_thoi_tiet, "gio_hien_tai_vn", lambda: gio_gia[0])
    monkeypatch.setattr(lap_lich, "lay_du_lieu_thoi_tiet", lambda **_: du_bao_mua)
    monkeypatch.setattr(tuyen_thoi_tiet, "lay_du_lieu_thoi_tiet", lambda **_: du_bao_mua)
    monkeypatch.setattr(
        "may_chu.ket_noi_csdl.gio_hien_tai_vn",
        lambda: gio_gia[0],
    )

    # Từ chối Cron nếu sai khóa
    tu_choi = client.get("/api/lich-tu-dong/thoi-tiet-sang")
    assert tu_choi.status_code == 401

    # Lưu tọa độ mới
    cap_nhat = client.post(
        "/api/thoi-tiet/vi-tri",
        json={
            "vi_do": 10.36,
            "kinh_do": 106.36,
            "ten_vi_tri": "Mỹ Tho, Tiền Giang",
            "bat_nhac_thoi_tiet": True,
        },
    )
    assert cap_nhat.status_code == 200
    assert cap_nhat.json()["ten_vi_tri"] == "Mỹ Tho, Tiền Giang"

    # Xem dự báo hiện tại
    hien_tai = client.get("/api/thoi-tiet/hien-tai")
    assert hien_tai.status_code == 200
    assert hien_tai.json()["vi_tri"]["ten_vi_tri"] == "Mỹ Tho, Tiền Giang"
    assert hien_tai.json()["ca_ngay"]["chieu_nay_co_mua"] is True

    # Cron 06:00 sáng gửi dự báo cả ngày + cảnh báo mưa chiều
    cron1 = client.get("/api/lich-tu-dong/thoi-tiet-sang?key=cron-weather-secret")
    assert cron1.status_code == 200
    assert cron1.json()["trang_thai"] == "da_gui"
    assert "- Sáng:" in cron1.json()["noi_dung"]
    assert "áo mưa" in cron1.json()["noi_dung"]
    assert len(da_day) == 1

    # Chống gửi trùng trong cùng ngày
    cron2 = client.get("/api/lich-tu-dong/thoi-tiet-sang?key=cron-weather-secret")
    assert cron2.status_code == 200
    assert cron2.json()["ly_do"] == "da_gui_hom_nay"
    assert len(da_day) == 1

    # Sang 14:00 -> gần tới 15:00 mưa -> mở app chủ động gửi cảnh báo sắp mưa
    gio_gia[0] = datetime(2026, 12, 18, 14, 0, tzinfo=cau_hinh.MUI_GIO_VN)
    chu_dong = client.post("/api/thoi-tiet/kiem-tra-chu-dong")
    assert chu_dong.status_code == 200
    assert chu_dong.json()["trang_thai"] == "da_nhac"
    assert chu_dong.json()["gio_bat_dau"] == "15:00"
    assert len(da_day) == 2

    # Gọi Cron sắp mưa trong vòng 4 tiếng -> chống lặp
    gio_gia[0] = datetime(2026, 12, 18, 14, 30, tzinfo=cau_hinh.MUI_GIO_VN)
    lap_lai = client.get("/api/lich-tu-dong/kiem-tra-sap-mua?key=cron-weather-secret")
    assert lap_lai.status_code == 200
    assert lap_lai.json()["ly_do"] == "moi_canh_bao_gan_day"
    assert len(da_day) == 2
    cau_hinh.lay_cai_dat.cache_clear()


def test_cong_cu_ai_xem_thoi_tiet(kho_tam: KhoTamCucBo, monkeypatch: pytest.MonkeyPatch):
    kho_tam.cap_nhat_cai_dat_vi_tri(10.0452, 105.7469, "Cần Thơ", True)
    hom_nay = date(2026, 12, 18)
    du_bao = _tao_du_bao_open_meteo_gia(hom_nay, {16})
    monkeypatch.setattr(
        xu_ly_ai,
        "gio_hien_tai_vn",
        lambda: datetime(2026, 12, 18, 8, 0, tzinfo=cau_hinh.MUI_GIO_VN),
    )
    monkeypatch.setattr(xu_ly_ai, "lay_du_lieu_thoi_tiet", lambda **_: du_bao)

    _, ban_do = xu_ly_ai._tao_bo_cong_cu(kho_tam, [False], [])
    ket_qua = ban_do["xem_thoi_tiet"]()
    assert ket_qua["thanh_cong"] is True
    assert ket_qua["ten_vi_tri"] == "Cần Thơ"
    assert ket_qua["ca_ngay"]["chieu_nay_co_mua"] is True
    assert ket_qua["ca_ngay"]["gio_mua_chieu"] == "16:00"


def test_geocoding_tien_giang_va_reverse_gps(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    for tu_khoa in ("Tiền Giang", "tỉnh Tiền Giang", "Châu Thành, Tiền Giang", "Cai Lậy"):
        kq = thoi_tiet.tim_toa_do_dia_diem(tu_khoa)
        assert kq is not None
        assert 10.2 <= kq["vi_do"] <= 10.6
        assert 105.9 <= kq["kinh_do"] <= 106.8
        assert "Tiền Giang" in kq["ten_vi_tri"]

    monkeypatch.setattr(
        "may_chu.tuyen_duong.thoi_tiet.tim_ten_tu_toa_do",
        lambda lat, lon: "Mỹ Tho, Tiền Giang",
    )
    resp = client.post(
        "/api/thoi-tiet/vi-tri",
        json={
            "vi_do": 10.3601,
            "kinh_do": 106.3602,
            "ten_vi_tri": "",
            "bat_nhac_thoi_tiet": True,
        },
    )
    assert resp.status_code == 200
    assert resp.json()["ten_vi_tri"] == "Mỹ Tho, Tiền Giang"


def test_ai_su_dung_nhac_nho_thuc_te_va_cap_nhat_vi_tri(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    moc_1641 = datetime(2026, 12, 18, 16, 41, tzinfo=cau_hinh.MUI_GIO_VN)
    monkeypatch.setattr(xu_ly_ai, "gio_hien_tai_vn", lambda: moc_1641)

    huong_dan_rong = xu_ly_ai._xay_dung_huong_dan_he_thong(kho_tam)
    assert "Không có nhắc nhở nào đang chờ" in huong_dan_rong

    nn_qua_gio = kho_tam.tao_nhac_nho(
        "Tắm",
        datetime(2026, 12, 18, 15, 17, tzinfo=cau_hinh.MUI_GIO_VN),
        "khong",
    )
    kho_tam.tao_nhac_nho(
        "Ăn tối",
        datetime(2026, 12, 18, 20, 0, tzinfo=cau_hinh.MUI_GIO_VN),
        "khong",
    )
    huong_dan_co_lich = xu_ly_ai._xay_dung_huong_dan_he_thong(kho_tam)
    assert "Tắm (15:17 18/12/2026 - Đã quá giờ" in huong_dan_co_lich
    assert "Ăn tối (20:00 18/12/2026 - Sắp tới)" in huong_dan_co_lich

    kho_tam.xoa_nhac_nho(nn_qua_gio["ma"])
    huong_dan_sau_xoa = xu_ly_ai._xay_dung_huong_dan_he_thong(kho_tam)
    assert "Tắm" not in huong_dan_sau_xoa

    du_bao = _tao_du_bao_open_meteo_gia(date(2026, 12, 18), set())
    monkeypatch.setattr(xu_ly_ai, "lay_du_lieu_thoi_tiet", lambda **_: du_bao)

    co_thay_doi = [False]
    _, ban_do = xu_ly_ai._tao_bo_cong_cu(kho_tam, co_thay_doi, [])
    doi_vi_tri = ban_do["cap_nhat_vi_tri"]("Tiền Giang")
    assert doi_vi_tri["thanh_cong"] is True
    assert doi_vi_tri["ten_vi_tri"] == "Tiền Giang"
    assert co_thay_doi[0] is True
    assert kho_tam.lay_cai_dat_vi_tri()["ten_vi_tri"] == "Tiền Giang"

    suc_khoe = client.get("/api/suc-khoe")
    assert suc_khoe.status_code == 200
    assert suc_khoe.json()["phien_ban"] == cau_hinh.PHIEN_BAN_GIAO_DIEN
    index_html = (THU_MUC_GOC / "giao_dien" / "index.html").read_text(encoding="utf-8")
    assert cau_hinh.PHIEN_BAN_GIAO_DIEN in index_html


def test_ke_hoach_loc_theo_ngay_khung_gio_va_doi_khi_khac(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    import json

    cap_khoa = gui_thong_bao.sinh_cap_khoa_vapid()
    monkeypatch.setenv("VAPID_PUBLIC_KEY", cap_khoa["public_key"])
    monkeypatch.setenv("VAPID_PRIVATE_KEY", cap_khoa["private_key"])
    monkeypatch.setenv("CRON_SECRET", "cron-plan-secret")
    cau_hinh.lay_cai_dat.cache_clear()

    kho_tam.luu_thiet_bi_thong_bao("https://push.example/plan-1", "p256", "auth", "Android")
    da_day: list[dict] = []

    def fake_webpush(subscription_info, data, **kwargs):
        da_day.append(json.loads(data))
        return SimpleNamespace(status_code=201)

    monkeypatch.setattr(gui_thong_bao, "webpush", fake_webpush)

    gio_gia = [datetime(2026, 12, 18, 10, 0, tzinfo=cau_hinh.MUI_GIO_VN)]
    monkeypatch.setattr(lap_lich, "gio_hien_tai_vn", lambda: gio_gia[0])
    monkeypatch.setattr("may_chu.tuyen_duong.ke_hoach.ngay_hom_nay_vn", lambda: gio_gia[0].date())
    monkeypatch.setattr(
        "may_chu.dich_vu.ke_hoach_helper.ngay_hom_nay_vn",
        lambda: gio_gia[0].date(),
    )

    # Giờ kết thúc <= bắt đầu bị từ chối 422
    loi_gio = client.post(
        "/api/ke-hoach",
        json={
            "tieu_de": "Báo cáo lỗi giờ",
            "loai_ke_hoach": "ngay",
            "ngay_muc_tieu": "2026-12-18",
            "gio_bat_dau": "16:00",
            "gio_ket_thuc": "14:00",
        },
    )
    assert loi_gio.status_code == 422

    # Tạo kế hoạch hôm nay có khung giờ 14:00 - 16:00 & ngày mai không giờ
    kh_hom_nay = client.post(
        "/api/ke-hoach",
        json={
            "tieu_de": "Hoàn thành báo cáo",
            "loai_ke_hoach": "ngay",
            "ngay_muc_tieu": "2026-12-18",
            "gio_bat_dau": "14:00",
            "gio_ket_thuc": "16:00",
            "muc_do_uu_tien": "cao",
        },
    )
    assert kh_hom_nay.status_code == 201
    ma_kh = kh_hom_nay.json()["ma"]
    assert kh_hom_nay.json()["gio_bat_dau"] == "14:00"
    assert kh_hom_nay.json()["gio_ket_thuc"] == "16:00"

    kh_ngay_mai = client.post(
        "/api/ke-hoach",
        json={
            "tieu_de": "Chuẩn bị bài thuyết trình",
            "loai_ke_hoach": "ngay",
            "ngay_muc_tieu": "2026-12-19",
        },
    )
    assert kh_ngay_mai.status_code == 201

    # Lọc riêng ngày mai qua mũi tên ▶ không dính hôm nay
    ds_mai = client.get("/api/ke-hoach?loai_ke_hoach=ngay&ngay_muc_tieu=2026-12-19")
    assert ds_mai.status_code == 200
    assert ds_mai.json()["tien_do"]["tong_so"] == 1
    assert ds_mai.json()["danh_sach"][0]["tieu_de"] == "Chuẩn bị bài thuyết trình"

    # Lúc 13:55 -> nhắc mở màn trước 5 phút
    gio_gia[0] = datetime(2026, 12, 18, 13, 55, tzinfo=cau_hinh.MUI_GIO_VN)
    mo_man = client.get("/api/lich-tu-dong/quet-ke-hoach?key=cron-plan-secret")
    assert mo_man.status_code == 200
    assert mo_man.json()["so_nhac_mo_man"] == 1
    assert "5 phút nữa tới giờ Hoàn thành báo cáo" in da_day[-1]["noi_dung"]

    # Gọi lại ngay sau đó -> không lặp
    assert client.get("/api/lich-tu-dong/quet-ke-hoach?key=cron-plan-secret").json()["so_nhac_mo_man"] == 0

    # Lúc 16:00 -> hết giờ chưa xong -> hỏi thăm tiến độ kèm metadata [Đã xong] / [Dời khi khác]
    gio_gia[0] = datetime(2026, 12, 18, 16, 0, tzinfo=cau_hinh.MUI_GIO_VN)
    het_gio = client.get("/api/lich-tu-dong/quet-ke-hoach?key=cron-plan-secret")
    assert het_gio.status_code == 200
    assert het_gio.json()["so_nhac_het_gio"] == 1
    assert da_day[-1]["ma_ke_hoach"] == ma_kh
    assert da_day[-1]["loai_thong_bao"] == "ke_hoach_het_gio"
    assert "dời khi khác" in da_day[-1]["noi_dung"]

    # Người dùng chọn [Dời khi khác] -> sang ngày 19/12 khung 19:30 - 21:00 -> reset cờ nhắc
    doi_lich = client.patch(
        f"/api/ke-hoach/{ma_kh}",
        json={
            "ngay_muc_tieu": "2026-12-19",
            "gio_bat_dau": "19:30",
            "gio_ket_thuc": "21:00",
        },
    )
    assert doi_lich.status_code == 200
    assert doi_lich.json()["da_nhac_truoc"] is False
    assert doi_lich.json()["da_nhac_ket_thuc"] is False

    # Đến 19/12 19:25 -> nhắc mở màn lại đúng lịch mới
    gio_gia[0] = datetime(2026, 12, 19, 19, 25, tzinfo=cau_hinh.MUI_GIO_VN)
    mo_man_2 = client.get("/api/lich-tu-dong/quet-ke-hoach?key=cron-plan-secret")
    assert mo_man_2.status_code == 200
    assert mo_man_2.json()["so_nhac_mo_man"] == 1

    # Bỏ khung giờ
    bo_gio = client.patch(f"/api/ke-hoach/{ma_kh}", json={"xoa_khung_gio": True})
    assert bo_gio.status_code == 200
    assert bo_gio.json()["gio_bat_dau"] is None
    assert bo_gio.json()["gio_ket_thuc"] is None
    cau_hinh.lay_cai_dat.cache_clear()


def test_nhac_gom_ke_hoach_theo_buoi_va_giao_dien(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    from datetime import time as dt_time

    cap_khoa = gui_thong_bao.sinh_cap_khoa_vapid()
    monkeypatch.setenv("VAPID_PUBLIC_KEY", cap_khoa["public_key"])
    monkeypatch.setenv("VAPID_PRIVATE_KEY", cap_khoa["private_key"])
    monkeypatch.setenv("CRON_SECRET", "cron-digest-secret")
    cau_hinh.lay_cai_dat.cache_clear()

    kho_tam.luu_thiet_bi_thong_bao("https://push.example/digest", "p256", "auth", "Android")
    da_day: list[dict] = []

    def fake_webpush(subscription_info, data, **kwargs):
        import json

        da_day.append(json.loads(data))
        return SimpleNamespace(status_code=201)

    monkeypatch.setattr(gui_thong_bao, "webpush", fake_webpush)
    gio_gia = datetime(2026, 12, 18, 15, 0, tzinfo=cau_hinh.MUI_GIO_VN)
    monkeypatch.setattr(lap_lich, "gio_hien_tai_vn", lambda: gio_gia)

    kho_tam.tao_ke_hoach("Đi khám răng", "ngay", date(2026, 12, 18), "cao")
    kho_tam.tao_ke_hoach("Ôn bài", "ngay", date(2026, 12, 18), "trung_binh")
    kho_tam.tao_ke_hoach(
        "Họp nhóm có giờ",
        "ngay",
        date(2026, 12, 18),
        "cao",
        gio_bat_dau=dt_time(14, 0),
        gio_ket_thuc=dt_time(15, 0),
    )

    gom_chieu = client.get("/api/lich-tu-dong/gom-ke-hoach?buoi=chieu&key=cron-digest-secret")
    assert gom_chieu.status_code == 200
    assert gom_chieu.json()["trang_thai"] == "da_nhac"
    assert gom_chieu.json()["so_luong"] == 2
    assert "Đi khám răng và Ôn bài" in gom_chieu.json()["noi_dung"]
    assert "Họp nhóm có giờ" not in gom_chieu.json()["noi_dung"]
    assert len(da_day) == 1

    # Chống lặp cùng buổi
    lap_chieu = client.get("/api/lich-tu-dong/gom-ke-hoach?buoi=chieu&key=cron-digest-secret")
    assert lap_chieu.json()["ly_do"] == "da_gui_buoi_nay"
    assert len(da_day) == 1

    # AI Function Calling tạo kế hoạch ngày mai có khung giờ
    co_thay_doi = [False]
    _, ban_do = xu_ly_ai._tao_bo_cong_cu(kho_tam, co_thay_doi, [])
    kq_ai = ban_do["tao_ke_hoach"](
        tieu_de="Chạy thử tính năng",
        ngay_muc_tieu="2026-12-19",
        gio_bat_dau="09:00",
        gio_ket_thuc="10:30",
    )
    assert kq_ai["thanh_cong"] is True
    assert kq_ai["gio_bat_dau"] == "09:00"
    assert kq_ai["gio_ket_thuc"] == "10:30"

    # Kiểm tra giao diện không còn "Dời sang tối" và có đủ nút điều hướng & action mới
    index_html = (THU_MUC_GOC / "giao_dien" / "index.html").read_text(encoding="utf-8")
    sw_js = (THU_MUC_GOC / "giao_dien" / "dich-vu-nen.js").read_text(encoding="utf-8")
    kh_js = (THU_MUC_GOC / "giao_dien" / "ma_nguon" / "ke_hoach_ui.js").read_text(encoding="utf-8")
    kc_js = (THU_MUC_GOC / "giao_dien" / "ma_nguon" / "khung_chat.js").read_text(encoding="utf-8")

    assert "kh-ngay-truoc" in index_html
    assert "kh-ngay-sau" in index_html
    assert "kh_doi_khi_khac" in sw_js
    assert "Dời sang tối" not in sw_js
    assert "Dời sang tối" not in kh_js
    assert "Dời sang tối" not in kc_js
    assert "Dời khi khác" in kh_js
    assert "Dời khi khác" in kc_js
    cau_hinh.lay_cai_dat.cache_clear()


def test_nhip_tim_cron_va_nhac_tre_gio_goc(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    import json

    cap_khoa = gui_thong_bao.sinh_cap_khoa_vapid()
    monkeypatch.setenv("VAPID_PUBLIC_KEY", cap_khoa["public_key"])
    monkeypatch.setenv("VAPID_PRIVATE_KEY", cap_khoa["private_key"])
    monkeypatch.setenv("CRON_SECRET", "cron-heartbeat-secret")
    cau_hinh.lay_cai_dat.cache_clear()

    # Trước khi cron gọi -> dang_hoat_dong = False và không làm lộ CRON_SECRET khi chưa bật PIN
    tt_truoc = client.get("/api/thong-bao/trang-thai-cron")
    assert tt_truoc.status_code == 200
    assert tt_truoc.json()["dang_hoat_dong"] is False
    assert tt_truoc.json()["lan_quet_gan_nhat"] is None
    assert "cron-heartbeat-secret" not in tt_truoc.json()["duong_dan_quet"]

    # Gọi thủ công từ trình duyệt mở app (/api/nhac-nho/kiem-tra-den-han) không tính là nhịp tim Cron
    client.post("/api/nhac-nho/kiem-tra-den-han")
    assert client.get("/api/thong-bao/trang-thai-cron").json()["dang_hoat_dong"] is False

    # Đăng ký thiết bị + tạo nhắc nhở lúc 17:30, giả lập quét lúc 17:32 (trễ > 90s) qua Cron
    kho_tam.luu_thiet_bi_thong_bao("https://push.example/late-1730", "p256", "auth", "Android")
    da_day: list[dict] = []

    def fake_webpush(subscription_info, data, **kwargs):
        da_day.append(json.loads(data))
        return SimpleNamespace(status_code=201)

    monkeypatch.setattr(gui_thong_bao, "webpush", fake_webpush)
    kho_tam.tao_nhac_nho(
        "Đi ăn cơm",
        datetime(2026, 12, 18, 17, 30, tzinfo=cau_hinh.MUI_GIO_VN),
        "khong",
    )
    moc_1732 = datetime(2026, 12, 18, 17, 32, tzinfo=cau_hinh.MUI_GIO_VN)
    monkeypatch.setattr(lap_lich, "gio_hien_tai_vn", lambda: moc_1732)
    monkeypatch.setattr("may_chu.tuyen_duong.thong_bao.gio_hien_tai_vn", lambda: moc_1732)
    monkeypatch.setattr("may_chu.ket_noi_csdl.gio_hien_tai_vn", lambda: moc_1732)

    cron_res = client.get("/api/lich-tu-dong/quet-nhac-nho?key=cron-heartbeat-secret")
    assert cron_res.status_code == 200
    assert cron_res.json()["so_nhac_nho_den_han"] == 1
    assert da_day[-1]["tieu_de"] == "Vợ yêu nhắc anh (lịch 17:30)"
    assert da_day[-1]["noi_dung"] == "Đi ăn cơm"

    # Sau khi Cron quét -> dang_hoat_dong = True
    tt_sau = client.get("/api/thong-bao/trang-thai-cron")
    assert tt_sau.status_code == 200
    assert tt_sau.json()["dang_hoat_dong"] is True
    assert tt_sau.json()["lan_quet_gan_nhat"] is not None

    # Kiểm tra giao diện hiển thị trạng thái Apps Script & không còn cron-job.org
    index_html = (THU_MUC_GOC / "giao_dien" / "index.html").read_text(encoding="utf-8")
    dang_ky_js = (THU_MUC_GOC / "giao_dien" / "ma_nguon" / "dang_ky_thong_bao.js").read_text(
        encoding="utf-8"
    )
    readme_md = (THU_MUC_GOC / "README.md").read_text(encoding="utf-8")
    lich_py = (THU_MUC_GOC / "may_chu" / "tuyen_duong" / "lich_tu_dong.py").read_text(
        encoding="utf-8"
    )

    assert "cd-trang-thai-cron" in index_html
    assert "cron-job" not in index_html
    assert "cron-job" not in dang_ky_js
    assert "cron-job" not in readme_md
    assert "cron-job" not in lich_py
    assert "script.google.com" in index_html
    assert (THU_MUC_GOC / "cong_cu" / "google_apps_script_cron.gs").exists()
    cau_hinh.lay_cai_dat.cache_clear()


def test_chi_tieu_crud_va_ngan_sach(client: TestClient):
    hom_nay = cau_hinh.ngay_hom_nay_vn()
    thang_hien_tai = hom_nay.strftime("%Y-%m")

    # 1. Tạo 2 khoản chi mới (201 Created)
    res1 = client.post(
        "/api/chi-tieu",
        json={
            "so_tien": 35000,
            "danh_muc": "an_uong",
            "mo_ta": "Cơm sườn trưa",
            "ngay_chi": hom_nay.isoformat(),
        },
    )
    assert res1.status_code == 201
    khoan1 = res1.json()
    assert khoan1["so_tien"] == 35000
    assert khoan1["danh_muc"] == "an_uong"

    res2 = client.post(
        "/api/chi-tieu",
        json={
            "so_tien": 50000,
            "danh_muc": "di_chuyen",
            "mo_ta": "Đổ xăng",
        },
    )
    assert res2.status_code == 201
    khoan2 = res2.json()
    assert khoan2["ngay_chi"] == hom_nay.isoformat()

    # 2. Liệt kê có lọc theo ngày & danh mục
    ds_all = client.get(f"/api/chi-tieu?thang={thang_hien_tai}")
    assert ds_all.status_code == 200
    assert len(ds_all.json()) == 2

    ds_an = client.get(f"/api/chi-tieu?ngay={hom_nay.isoformat()}&danh_muc=an_uong")
    assert ds_an.status_code == 200
    assert len(ds_an.json()) == 1
    assert ds_an.json()[0]["mo_ta"] == "Cơm sườn trưa"

    # 3. Sửa khoản chi
    res_sua = client.patch(
        f"/api/chi-tieu/{khoan1['ma']}",
        json={"so_tien": 45000, "mo_ta": "Cơm sườn bì chả"},
    )
    assert res_sua.status_code == 200
    assert res_sua.json()["so_tien"] == 45000
    assert res_sua.json()["mo_ta"] == "Cơm sườn bì chả"

    # 4. Cập nhật ngân sách tháng
    res_ns = client.put(
        "/api/chi-tieu/ngan-sach",
        json={"thang_nam": thang_hien_tai, "han_muc_thang": 100000},
    )
    assert res_ns.status_code == 200
    assert res_ns.json()["han_muc_thang"] == 100000

    # 5. Kiểm tra thống kê
    res_tk = client.get(f"/api/chi-tieu/thong-ke?thang={thang_hien_tai}")
    assert res_tk.status_code == 200
    tk = res_tk.json()
    assert tk["tong_hom_nay"] == 95000
    assert tk["tong_thang_nay"] == 95000
    assert tk["han_muc_thang"] == 100000
    assert tk["con_lai"] == 5000
    assert tk["ty_le_phan_tram"] == 95.0
    assert len(tk["theo_danh_muc"]) == 2
    assert len(tk["giao_dich_gan_day"]) == 2

    # 6. Xóa khoản chi
    res_xoa = client.delete(f"/api/chi-tieu/{khoan2['ma']}")
    assert res_xoa.status_code == 200
    assert res_xoa.json()["da_xoa"] is True
    assert client.delete(f"/api/chi-tieu/{khoan2['ma']}").status_code == 404


def test_ai_tool_chi_tieu_va_tong_ket_toi(kho_tam: KhoTamCucBo, monkeypatch: pytest.MonkeyPatch):
    co_thay_doi = [False]
    hanh_dong: list[dict] = []
    _, ban_do = xu_ly_ai._tao_bo_cong_cu(kho_tam, co_thay_doi, hanh_dong)

    # Ghi 2 khoản trong 1 lần gọi (có chuỗi tiền tệ 35k và 2tr5)
    kq_ghi = ban_do["ghi_nhan_chi_tieu"](
        [
            {"so_tien": "35k", "danh_muc": "an_uong", "mo_ta": "Cơm sườn"},
            {"so_tien": "2tr5", "danh_muc": "nha_cua", "mo_ta": "Đóng tiền trọ"},
        ]
    )
    assert kq_ghi["thanh_cong"] is True
    assert kq_ghi["so_luong"] == 2
    assert co_thay_doi[0] is True
    assert len(hanh_dong) == 2
    assert all(m["loai"] == "chi_tieu" for m in hanh_dong)
    assert kq_ghi["tong_hom_nay"] == 2_535_000

    # Xem thống kê
    kq_xem = ban_do["xem_thong_ke_chi_tieu"](pham_vi="hom_nay")
    assert kq_xem["thanh_cong"] is True
    assert kq_xem["tong_hom_nay"] == 2_535_000

    # Xóa khoản theo từ khóa
    kq_xoa = ban_do["xoa_chi_tieu"](tu_khoa="Cơm sườn")
    assert kq_xoa["thanh_cong"] is True
    assert kq_xoa["so_tien"] == 35000

    # Kiểm tra tổng kết cuối ngày 22:00 bao gồm chi tiêu
    monkeypatch.setenv("GEMINI_API_KEY", "")
    cau_hinh.lay_cai_dat.cache_clear()
    cai_dat = cau_hinh.lay_cai_dat()
    lap_lich.thuc_hien_tong_ket_ngay(kho_tam, cai_dat)
    tin_nhan_cuoi = kho_tam.lay_tin_nhan()[-1]
    assert "Chi tiêu hôm nay: 2,500,000đ" in tin_nhan_cuoi["noi_dung"]
    cau_hinh.lay_cai_dat.cache_clear()


def test_safe_to_spend_va_xuat_csv_va_xac_thuc(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    hom_nay = cau_hinh.ngay_hom_nay_vn()
    thang = hom_nay.strftime("%Y-%m")

    client.put("/api/chi-tieu/ngan-sach", json={"thang_nam": thang, "han_muc_thang": 3_000_000})
    client.post(
        "/api/chi-tieu",
        json={"so_tien": 150000, "danh_muc": "an_uong", "mo_ta": "Bún bò Huế", "ngay_chi": hom_nay.isoformat()},
    )

    tk = client.get(f"/api/chi-tieu/thong-ke?thang={thang}").json()
    assert tk["so_ngay_con_lai"] >= 1
    assert tk["muc_chi_an_toan_ngay"] == round((3_000_000 - 150000) / tk["so_ngay_con_lai"])
    assert tk["da_vuot_ngan_sach"] is False

    # Kiểm tra xuất CSV UTF-8 BOM
    csv_res = client.get(f"/api/chi-tieu/xuat-csv?thang={thang}")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert csv_res.text.startswith("\ufeffMã,Ngày chi,Danh mục,Mô tả,Số tiền (VNĐ)")
    assert "Ăn uống,Bún bò Huế,150000" in csv_res.text

    # Kiểm tra yeu_cau_xac_thuc khi chưa đăng nhập trên /api/chi-tieu*
    app.dependency_overrides.pop(bao_mat.yeu_cau_xac_thuc, None)
    assert client.get("/api/chi-tieu").status_code == 401
    assert client.get(f"/api/chi-tieu/xuat-csv?thang={thang}").status_code == 401
    assert client.get("/api/chi-tieu/dinh-ky").status_code == 401


def test_chi_tieu_dinh_ky_va_tu_dong_lap_lich(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    hom_nay = cau_hinh.ngay_hom_nay_vn()
    res_dk1 = client.post(
        "/api/chi-tieu/dinh-ky",
        json={
            "mo_ta": "Tiền trọ",
            "so_tien": 2500000,
            "danh_muc": "nha_cua",
            "ngay_trong_thang": 1,
            "tu_dong_ghi": True,
        },
    )
    assert res_dk1.status_code == 201
    dk1 = res_dk1.json()
    assert dk1["da_ghi_thang_nay"] is False

    res_dk2 = client.post(
        "/api/chi-tieu/dinh-ky",
        json={
            "mo_ta": "Internet",
            "so_tien": 220000,
            "danh_muc": "nha_cua",
            "ngay_trong_thang": 1,
            "tu_dong_ghi": False,
        },
    )
    assert res_dk2.status_code == 201
    dk2 = res_dk2.json()

    # Chạy lap_lich.xu_ly_chi_tieu_dinh_ky_den_han -> 1 tự ghi, 1 nhắc xác nhận
    cau_hinh.lay_cai_dat.cache_clear()
    cai_dat = cau_hinh.lay_cai_dat()
    kq_lich = lap_lich.xu_ly_chi_tieu_dinh_ky_den_han(kho_tam, cai_dat)
    assert kq_lich["so_tu_dong_ghi"] == 1
    assert kq_lich["so_nhac_xac_nhan"] == 1
    assert len(kho_tam.liet_ke_chi_tieu(ngay=hom_nay)) == 1

    # Chạy lại lần 2 trong cùng tháng -> chống trùng tuyệt đối
    kq_lich_2 = lap_lich.xu_ly_chi_tieu_dinh_ky_den_han(kho_tam, cai_dat)
    assert kq_lich_2["so_tu_dong_ghi"] == 0
    assert kq_lich_2["so_nhac_xac_nhan"] == 0

    # Ghi 1 chạm khi đã xử lý -> 409 Conflict
    assert client.post(f"/api/chi-tieu/dinh-ky/{dk1['ma']}/ghi-thang-nay", json={}).status_code == 409
    # Ghi đè với số tiền thực tế khác
    res_ghi_de = client.post(
        f"/api/chi-tieu/dinh-ky/{dk2['ma']}/ghi-thang-nay",
        json={"so_tien_thuc_te": 250000, "ghi_de": True},
    )
    assert res_ghi_de.status_code == 200
    assert res_ghi_de.json()["so_tien"] == 250000

    # Sửa & xóa định kỳ
    res_sua = client.patch(f"/api/chi-tieu/dinh-ky/{dk1['ma']}", json={"so_tien": 2600000})
    assert res_sua.status_code == 200
    assert res_sua.json()["so_tien"] == 2600000
    assert client.delete(f"/api/chi-tieu/dinh-ky/{dk1['ma']}").status_code == 200


def test_ai_tools_18_sua_xoa_va_can_lam_ro(kho_tam: KhoTamCucBo):
    co_thay_doi = [False]
    hanh_dong: list[dict] = []
    danh_sach, ban_do = xu_ly_ai._tao_bo_cong_cu(kho_tam, co_thay_doi, hanh_dong)
    assert len(danh_sach) == 18

    # Tạo 2 khoản chi có cùng từ khóa "Cơm" để test can_lam_ro
    ban_do["ghi_nhan_chi_tieu"](
        [
            {"so_tien": 35000, "danh_muc": "an_uong", "mo_ta": "Cơm sườn"},
            {"so_tien": 40000, "danh_muc": "an_uong", "mo_ta": "Cơm gà"},
        ]
    )
    kq_trung = ban_do["sua_chi_tieu"](tu_khoa="Cơm", so_tien_moi=45000)
    assert kq_trung["thanh_cong"] is False
    assert kq_trung["can_lam_ro"] is True
    assert len(kq_trung["danh_sach_trung"]) == 2

    # Sửa chính xác theo từ khóa duy nhất
    kq_sua_ct = ban_do["sua_chi_tieu"](tu_khoa="Cơm gà", so_tien_moi=50000)
    assert kq_sua_ct["thanh_cong"] is True
    assert kq_sua_ct["so_tien"] == 50000

    # Nhắc nhở: tạo -> sửa -> xóa
    ban_do["tao_nhac_nho"]("Uống thuốc", "2026-12-25T20:00:00+07:00", "khong")
    kq_sua_nn = ban_do["sua_nhac_nho"](tu_khoa="Uống thuốc", thoi_gian_nhac_moi="2026-12-25T20:30:00+07:00")
    assert kq_sua_nn["thanh_cong"] is True
    assert "20:30" in kq_sua_nn["thoi_gian_nhac"]
    kq_xoa_nn = ban_do["xoa_nhac_nho"](tu_khoa="Uống thuốc")
    assert kq_xoa_nn["thanh_cong"] is True

    # Kế hoạch: tạo -> sửa -> xóa
    ban_do["tao_ke_hoach"]("Đi khám răng", "ngay", "cao", "2026-12-25")
    kq_sua_kh = ban_do["sua_ke_hoach"](tu_khoa="khám răng", gio_bat_dau_moi="09:00", gio_ket_thuc_moi="10:00")
    assert kq_sua_kh["thanh_cong"] is True
    assert kq_sua_kh["gio_bat_dau"] == "09:00"
    kq_xoa_kh = ban_do["xoa_ke_hoach"](tu_khoa="khám răng")
    assert kq_xoa_kh["thanh_cong"] is True

    # Tạo chi tiêu định kỳ qua AI
    kq_dk = ban_do["tao_chi_tieu_dinh_ky"]("Gói 4G", 90000, "nha_cua", 15, True)
    assert kq_dk["thanh_cong"] is True
    assert kq_dk["ngay_trong_thang"] == 15


def test_co_lap_du_lieu_cung_thang_khac_nam(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    # Dữ liệu tháng 01/2026 không bị lẫn hay ghi đè khi chuyển sang 01/2027
    client.put("/api/chi-tieu/ngan-sach", json={"thang_nam": "2026-01", "han_muc_thang": 2_000_000})
    client.post(
        "/api/chi-tieu",
        json={"so_tien": 100000, "danh_muc": "an_uong", "mo_ta": "Cơm 2026", "ngay_chi": "2026-01-15"},
    )
    client.put("/api/chi-tieu/ngan-sach", json={"thang_nam": "2027-01", "han_muc_thang": 5_000_000})
    client.post(
        "/api/chi-tieu",
        json={"so_tien": 250000, "danh_muc": "mua_sam", "mo_ta": "Áo 2027", "ngay_chi": "2027-01-15"},
    )

    tk_2026 = client.get("/api/chi-tieu/thong-ke?thang=2026-01").json()
    tk_2027 = client.get("/api/chi-tieu/thong-ke?thang=2027-01").json()
    assert tk_2026["tong_thang_nay"] == 100000
    assert tk_2026["han_muc_thang"] == 2_000_000
    assert tk_2027["tong_thang_nay"] == 250000
    assert tk_2027["han_muc_thang"] == 5_000_000

    # Xem một tháng chưa tạo ngân sách riêng (2027-02) -> kế thừa hiển thị 5M mà không tạo/đè dòng cũ
    tk_2027_02 = client.get("/api/chi-tieu/thong-ke?thang=2027-02").json()
    assert tk_2027_02["han_muc_thang"] == 5_000_000
    assert "2027-02" not in kho_tam._ngan_sach

    # Chi tiêu định kỳ sang năm mới 2027-01 vẫn tự ghi đúng dù đã xử lý ở 2026-01
    dk = kho_tam.tao_chi_tieu_dinh_ky("Tiền mạng", 220000, "nha_cua", 15, True)
    kho_tam.cap_nhat_chi_tieu_dinh_ky(dk["ma"], {"thang_da_xu_ly": "2026-01"})
    monkeypatch.setattr(
        lap_lich,
        "gio_hien_tai_vn",
        lambda: datetime(2027, 1, 15, 8, 0, tzinfo=cau_hinh.MUI_GIO_VN),
    )
    cau_hinh.lay_cai_dat.cache_clear()
    kq_dk = lap_lich.xu_ly_chi_tieu_dinh_ky_den_han(kho_tam, cau_hinh.lay_cai_dat())
    assert kq_dk["so_tu_dong_ghi"] == 1
    assert kho_tam.lay_chi_tieu_dinh_ky_theo_ma(dk["ma"])["thang_da_xu_ly"] == "2027-01"
    cau_hinh.lay_cai_dat.cache_clear()


def test_thong_ke_thoi_quen_lich_chinh_thong_va_nam_nhuan(
    client: TestClient,
    kho_tam: KhoTamCucBo,
    monkeypatch: pytest.MonkeyPatch,
):
    tq = kho_tam.tao_thoi_quen("Uống nước", 1)
    kho_tam.ghi_nhan_thoi_quen(tq["ma"], date(2026, 2, 1), True)
    kho_tam.ghi_nhan_thoi_quen(tq["ma"], date(2026, 12, 31), True)
    kho_tam.ghi_nhan_thoi_quen(tq["ma"], date(2027, 1, 1), True)

    # Tháng thường 28 ngày (2026-02), năm nhuận 29 ngày (2028-02), 30 ngày (2026-04), 31 ngày (2026-12)
    monkeypatch.setattr("may_chu.tuyen_duong.thoi_quen.ngay_hom_nay_vn", lambda: date(2028, 3, 5))
    assert len(client.get("/api/thoi-quen/thong-ke?pham_vi=thang&thang=2026-02").json()["theo_ngay"]) == 28
    assert len(client.get("/api/thoi-quen/thong-ke?pham_vi=thang&thang=2028-02").json()["theo_ngay"]) == 29
    assert len(client.get("/api/thoi-quen/thong-ke?pham_vi=thang&thang=2026-04").json()["theo_ngay"]) == 30
    assert len(client.get("/api/thoi-quen/thong-ke?pham_vi=thang&thang=2026-12").json()["theo_ngay"]) == 31

    # Tuần vắt ngang 2 năm (28/12/2026 - 03/01/2027)
    tuan_giao_nam = client.get("/api/thoi-quen/thong-ke?pham_vi=tuan&ngay_tham_chieu=2026-12-31").json()
    assert tuan_giao_nam["tu_ngay"] == "2026-12-28"
    assert tuan_giao_nam["den_ngay"] == "2027-01-03"
    assert tuan_giao_nam["tong_quan"]["tong_luot_hoan_thanh"] == 2

    # Ngày đầu tháng hiện tại: ngày tương lai không kéo tụt Tỷ lệ TB
    monkeypatch.setattr("may_chu.tuyen_duong.thoi_quen.ngay_hom_nay_vn", lambda: date(2026, 2, 1))
    tk_dau_thang = client.get("/api/thoi-quen/thong-ke?pham_vi=thang&thang=2026-02").json()
    assert tk_dau_thang["tong_quan"]["ty_le_trung_binh"] == 100.0
    assert tk_dau_thang["theo_ngay"][0]["la_tuong_lai"] is False
    assert tk_dau_thang["theo_ngay"][1]["la_tuong_lai"] is True
    assert tk_dau_thang["theo_ngay"][1]["ty_le_phan_tram"] is None


def test_chuoi_thoi_quen_qua_giao_thua():
    ngay_lien_tiep = [
        date(2026, 12, 30),
        date(2026, 12, 31),
        date(2027, 1, 1),
    ]
    assert tinh_chuoi_tu_ngay(ngay_lien_tiep, date(2027, 1, 1)) == (3, 3)


def test_nhac_nho_lap_hang_thang_qua_nam_va_nam_nhuan():
    moc_2026 = datetime(2026, 12, 31, 9, 0, tzinfo=cau_hinh.MUI_GIO_VN)
    ke_2027_01 = lap_lich.tinh_thoi_gian_lap_ke_tiep(
        moc_2026, "hang_thang", moc_2026, ngay_goc_ban_dau=31
    )
    assert ke_2027_01.date() == date(2027, 1, 31)

    ke_2027_02 = lap_lich.tinh_thoi_gian_lap_ke_tiep(
        ke_2027_01, "hang_thang", ke_2027_01, ngay_goc_ban_dau=31
    )
    assert ke_2027_02.date() == date(2027, 2, 28)

    # Năm nhuận 2028
    moc_2028 = datetime(2028, 1, 31, 9, 0, tzinfo=cau_hinh.MUI_GIO_VN)
    ke_2028_02 = lap_lich.tinh_thoi_gian_lap_ke_tiep(
        moc_2028, "hang_thang", moc_2028, ngay_goc_ban_dau=31
    )
    assert ke_2028_02.date() == date(2028, 2, 29)
