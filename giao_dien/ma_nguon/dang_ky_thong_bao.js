/* Đăng ký Service Worker, PushSubscription VAPID, gửi thử và quét nhắc nhở cục bộ */

import {
  dangKyThietBiThongBao,
  guiThongBaoThuNghiem,
  layKhoaCongKhaiThongBao,
  quetNhacNhoCucBo,
} from "./giao_tiep_api.js";

function urlBase64SangUint8Array(base64String) {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const rawData = window.atob(base64);
  const ketQua = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; i += 1) {
    ketQua[i] = rawData.charCodeAt(i);
  }
  return ketQua;
}

function layTenThietBi() {
  const ua = navigator.userAgent || "";
  if (/Android/i.test(ua)) return "Điện thoại Android";
  if (/iPhone|iPad/i.test(ua)) return "iPhone / iPad";
  if (/Windows/i.test(ua)) return "Máy tính Windows";
  if (/Mac/i.test(ua)) return "Máy tính Mac";
  return "Trình duyệt Web";
}

export function khoiTaoDangKyThongBao({
  hienThongBao,
  khiCoCapNhatNhacNho,
  khiCoCapNhatDuLieu,
}) {
  const nutThongBao = document.getElementById("nut-bat-thong-bao");
  const nutThuGui = document.getElementById("nut-thu-thong-bao");
  let boDemQuetCucBo = null;

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/dich-vu-nen.js").catch(() => {
      // Bỏ qua nếu trình duyệt chặn ở môi trường không an toàn
    });

    navigator.serviceWorker.addEventListener("message", async (event) => {
      const loai = event.data && event.data.loai;
      if (loai === "cap_nhat_nhac_nho" && typeof khiCoCapNhatNhacNho === "function") {
        await khiCoCapNhatNhacNho();
      } else if (loai === "cap_nhat_du_lieu" && typeof khiCoCapNhatDuLieu === "function") {
        await khiCoCapNhatDuLieu();
      }
    });
  }

  function capNhatTrangThaiNut(daBat) {
    if (!nutThongBao) return;
    const nhan = nutThongBao.querySelector("span");
    if (nhan) {
      nhan.textContent = daBat ? "Đã bật" : "Thông báo";
    }
    if (nutThuGui) {
      nutThuGui.classList.toggle("hidden", !daBat);
      nutThuGui.classList.toggle("inline-flex", daBat);
    }
  }

  async function dongBoSubscriptionLenServer(subscription) {
    const jsonSub = subscription.toJSON();
    const keys = jsonSub.keys || {};
    if (!jsonSub.endpoint || !keys.p256dh || !keys.auth) {
      throw new Error("Trình duyệt không trả về đầy đủ khóa PushSubscription.");
    }
    await dangKyThietBiThongBao({
      dia_chi_push: jsonSub.endpoint,
      khoa_p256dh: keys.p256dh,
      khoa_auth: keys.auth,
      ten_thiet_bi: layTenThietBi(),
    });
  }

  async function kiemTraSubscriptionHienCo() {
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) return;
    try {
      const reg = await navigator.serviceWorker.ready;
      const subHienTai = await reg.pushManager.getSubscription();
      if (subHienTai) {
        capNhatTrangThaiNut(true);
        await dongBoSubscriptionLenServer(subHienTai);
      }
    } catch (_) {
      // Bỏ qua khi chưa đăng nhập hoặc chưa hỗ trợ push
    }
  }

  if (nutThongBao) {
    nutThongBao.addEventListener("click", async () => {
      if (!("Notification" in window) || !("serviceWorker" in navigator) || !("PushManager" in window)) {
        hienThongBao("Trình duyệt này chưa hỗ trợ thông báo đẩy Web Push.");
        return;
      }

      try {
        const cauHinh = await layKhoaCongKhaiThongBao();
        if (!cauHinh.da_cau_hinh || !cauHinh.vapid_public_key) {
          hienThongBao("Tính năng thông báo hiện chưa sẵn sàng.");
          return;
        }

        const quyen = await Notification.requestPermission();
        if (quyen !== "granted") {
          hienThongBao("Anh chưa cấp quyền thông báo cho trình duyệt.");
          return;
        }

        const reg = await navigator.serviceWorker.ready;
        let sub = await reg.pushManager.getSubscription();
        if (!sub) {
          sub = await reg.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: urlBase64SangUint8Array(cauHinh.vapid_public_key),
          });
        }
        await dongBoSubscriptionLenServer(sub);
        capNhatTrangThaiNut(true);
        hienThongBao("Đã bật thông báo cho thiết bị này.");
      } catch (loi) {
        hienThongBao(`Không thể bật thông báo: ${loi.message}`);
      }
    });
  }

  if (nutThuGui) {
    nutThuGui.addEventListener("click", async () => {
      nutThuGui.disabled = true;
      try {
        const ketQua = await guiThongBaoThuNghiem();
        hienThongBao(ketQua.thong_bao || "Đã gửi thông báo thử nghiệm.");
      } catch (loi) {
        hienThongBao(`Gửi thử thất bại: ${loi.message}`);
      } finally {
        nutThuGui.disabled = false;
      }
    });
  }

  function batDauQuetCucBo() {
    const laMayCucBo =
      window.location.hostname === "127.0.0.1" ||
      window.location.hostname === "localhost";
    if (!laMayCucBo || boDemQuetCucBo !== null) return;

    const chayQuet = async () => {
      try {
        const ketQua = await quetNhacNhoCucBo();
        if (
          ketQua &&
          ketQua.so_nhac_nho_den_han > 0 &&
          typeof khiCoCapNhatNhacNho === "function"
        ) {
          await khiCoCapNhatNhacNho();
        }
      } catch (_) {
        // Bỏ qua lỗi mạng tạm thời hoặc khi đang ở màn hình khóa PIN
      }
    };

    chayQuet();
    boDemQuetCucBo = window.setInterval(chayQuet, 30_000);
  }

  function dungQuetCucBo() {
    if (boDemQuetCucBo !== null) {
      window.clearInterval(boDemQuetCucBo);
      boDemQuetCucBo = null;
    }
  }

  return {
    kiemTraSubscriptionHienCo,
    batDauQuetCucBo,
    dungQuetCucBo,
  };
}
