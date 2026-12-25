/* Đăng ký Service Worker, PushSubscription VAPID, phục hồi lỗi & quét nhắc nhở khi mở app */

import {
  dangKyThietBiThongBao,
  guiThongBaoThuNghiem,
  kiemTraKeHoachThongMinh,
  kiemTraNhacNhoDenHan,
  layKhoaCongKhaiThongBao,
  layTrangThaiCron,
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

function giaiThichLoiDangKyPush(loi) {
  const msg = String(loi && loi.message ? loi.message : loi || "");
  if (/push service error|aborterror/i.test(msg)) {
    return (
      "Điện thoại đang chặn kết nối tới dịch vụ Push của Google (FCM). " +
      "Hãy thử: tắt VPN / AdGuard / Private DNS, mở bằng Google Chrome chính thức, " +
      "và bật Dịch vụ Google Play. Khi đang mở app, chuông reo vẫn hoạt động bình thường."
    );
  }
  return `Không thể bật thông báo: ${msg}`;
}

export function khoiTaoDangKyThongBao({
  hienThongBao,
  khiCoCapNhatNhacNho,
  khiCoCapNhatDuLieu,
  khiCoNhacNhoDenHan,
  khiThuChuong,
  khiCanMoTab,
  khiCoDoiKeHoach,
}) {
  const nutThongBao = document.getElementById("nut-bat-thong-bao");
  const chamThongBao = document.getElementById("cham-trang-thai-thong-bao");
  const nutThuGui = document.getElementById("nut-thu-thong-bao");
  const dongTrangThaiPush = document.getElementById("cd-trang-thai-push");
  const trangThaiCronEl = document.getElementById("cd-trang-thai-cron");
  const huongDanCronEl = document.getElementById("cd-huong-dan-cron");
  const nutChepCronEl = document.getElementById("cd-chep-link-cron");
  let boDemQuetNhacHen = null;
  let boDemMocChinhXac = null;
  let duongDanCronHienTai = `${window.location.origin}/api/lich-tu-dong/quet-nhac-nho?key=DIEN_CRON_SECRET`;

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker
      .register("/dich-vu-nen.js", { scope: "/", updateViaCache: "none" })
      .then((reg) => reg.update().catch(() => undefined))
      .catch(() => {
        // Bỏ qua nếu trình duyệt chặn ở môi trường không an toàn
      });

    navigator.serviceWorker.addEventListener("message", async (event) => {
      const duLieu = event.data || {};
      if (duLieu.loai === "cap_nhat_nhac_nho" && typeof khiCoCapNhatNhacNho === "function") {
        await khiCoCapNhatNhacNho();
      } else if (duLieu.loai === "cap_nhat_du_lieu" && typeof khiCoCapNhatDuLieu === "function") {
        await khiCoCapNhatDuLieu();
      } else if (
        duLieu.loai === "co_nhac_nho_den_han" &&
        duLieu.nhac_nho &&
        typeof khiCoNhacNhoDenHan === "function"
      ) {
        khiCoNhacNhoDenHan([duLieu.nhac_nho], { tuWebPush: true });
      } else if (duLieu.loai === "mo_tab_theo_url" && typeof khiCanMoTab === "function") {
        try {
          const urlDich = new URL(duLieu.url || "/", window.location.origin);
          const tab = urlDich.searchParams.get("tab");
          const doiKh = urlDich.searchParams.get("doi_kh");
          if (tab) khiCanMoTab(tab);
          if (doiKh && typeof khiCoDoiKeHoach === "function") {
            khiCoDoiKeHoach(Number(doiKh));
          }
        } catch (_) {
          // Bỏ qua URL không hợp lệ
        }
      } else if (
        duLieu.loai === "mo_doi_ke_hoach" &&
        duLieu.ma &&
        typeof khiCoDoiKeHoach === "function"
      ) {
        khiCoDoiKeHoach(Number(duLieu.ma));
      }
    });
  }

  function capNhatTrangThaiNut(daBat) {
    if (nutThongBao) {
      nutThongBao.className = daBat
        ? "relative inline-flex h-9 w-9 items-center justify-center rounded-xl border border-chu_dao-200 bg-chu_dao-50 text-chu_dao-600 transition hover:bg-chu_dao-100 active:scale-[0.98]"
        : "relative inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-500 transition hover:bg-slate-50 active:scale-[0.98]";
      nutThongBao.setAttribute(
        "title",
        daBat ? "Thông báo đẩy đang bật" : "Bấm để bật thông báo đẩy"
      );
      nutThongBao.setAttribute(
        "aria-label",
        daBat ? "Thông báo đẩy đang bật" : "Bấm để bật thông báo đẩy"
      );
    }
    if (chamThongBao) {
      chamThongBao.classList.toggle("hidden", !daBat);
    }
    if (dongTrangThaiPush) {
      dongTrangThaiPush.textContent = daBat
        ? "Đã kết nối thông báo đẩy trên thiết bị này"
        : "Chưa bật thông báo đẩy (bấm biểu tượng Chuông để bật)";
    }
    if (nutThuGui) {
      nutThuGui.disabled = !daBat;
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

  async function dangKyPushCoTuPhucHoi(reg, applicationServerKey) {
    let sub = await reg.pushManager.getSubscription();
    if (sub) return sub;

    try {
      return await reg.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey,
      });
    } catch (loiLan1) {
      // Thử dọn subscription kẹt & cập nhật Service Worker rồi đăng ký lại 1 lần
      try {
        const subCu = await reg.pushManager.getSubscription();
        if (subCu) await subCu.unsubscribe();
        await reg.update();
        return await reg.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey,
        });
      } catch (_) {
        throw loiLan1;
      }
    }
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

        await navigator.serviceWorker.register("/dich-vu-nen.js", { scope: "/" });
        const reg = await navigator.serviceWorker.ready;
        const appKey = urlBase64SangUint8Array(cauHinh.vapid_public_key);
        const sub = await dangKyPushCoTuPhucHoi(reg, appKey);
        await dongBoSubscriptionLenServer(sub);
        capNhatTrangThaiNut(true);
        hienThongBao("Đã bật thông báo cho thiết bị này.");
      } catch (loi) {
        hienThongBao(giaiThichLoiDangKyPush(loi));
      }
    });
  }

  if (nutThuGui) {
    nutThuGui.addEventListener("click", async () => {
      nutThuGui.disabled = true;
      if (typeof khiThuChuong === "function") {
        khiThuChuong();
      }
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

  async function kiemTraDenHanNgay() {
    try {
      const [kqNhacRes, kqKeHoachRes] = await Promise.allSettled([
        kiemTraNhacNhoDenHan(),
        kiemTraKeHoachThongMinh(),
      ]);
      const ketQua = kqNhacRes.status === "fulfilled" ? kqNhacRes.value : null;
      if (ketQua && ketQua.so_nhac_nho_den_han > 0) {
        if (
          Array.isArray(ketQua.danh_sach_den_han) &&
          ketQua.danh_sach_den_han.length > 0 &&
          typeof khiCoNhacNhoDenHan === "function"
        ) {
          khiCoNhacNhoDenHan(ketQua.danh_sach_den_han, { tuWebPush: false });
        }
        if (typeof khiCoCapNhatNhacNho === "function") {
          await khiCoCapNhatNhacNho();
        }
      }

      const khInfo = kqKeHoachRes.status === "fulfilled" ? kqKeHoachRes.value : null;
      const coNhacKh =
        (khInfo?.theo_gio?.so_nhac_mo_man || 0) > 0 ||
        (khInfo?.theo_gio?.so_nhac_het_gio || 0) > 0 ||
        khInfo?.theo_buoi?.trang_thai === "da_nhac" ||
        (ketQua?.ke_hoach_thong_minh?.theo_gio?.so_nhac_mo_man || 0) > 0 ||
        (ketQua?.ke_hoach_thong_minh?.theo_gio?.so_nhac_het_gio || 0) > 0 ||
        ketQua?.ke_hoach_thong_minh?.theo_buoi?.trang_thai === "da_nhac";
      if (coNhacKh && typeof khiCoCapNhatDuLieu === "function") {
        await khiCoCapNhatDuLieu();
      }
    } catch (_) {
      // Bỏ qua lỗi mạng tạm thời hoặc khi đang ở màn hình khóa PIN
    }
  }

  function batDauQuetNhacHen() {
    if (boDemQuetNhacHen !== null) return;
    kiemTraDenHanNgay();
    boDemQuetNhacHen = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        kiemTraDenHanNgay();
      }
    }, 20_000);
  }

  async function kiemTraTrangThaiCron() {
    if (!trangThaiCronEl) return;
    try {
      const tt = await layTrangThaiCron();
      if (tt?.duong_dan_quet) {
        duongDanCronHienTai = tt.duong_dan_quet;
      }
      if (tt?.dang_hoat_dong) {
        const gioVn = tt.lan_quet_gan_nhat
          ? new Date(tt.lan_quet_gan_nhat).toLocaleTimeString("vi-VN", {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
              timeZone: "Asia/Ho_Chi_Minh",
            })
          : "";
        trangThaiCronEl.textContent = gioVn
          ? `Đang chạy ngầm 24/7 (quét lúc ${gioVn})`
          : "Đang chạy ngầm 24/7";
        trangThaiCronEl.className = "text-[11px] font-medium text-emerald-600";
        if (huongDanCronEl) huongDanCronEl.classList.add("hidden");
      } else {
        trangThaiCronEl.textContent = tt?.lan_quet_gan_nhat
          ? "Tạm gián đoạn (chỉ báo khi đang mở app)"
          : "Chưa bật Google Apps Script 1 phút (chỉ báo khi mở app)";
        trangThaiCronEl.className = "text-[11px] font-medium text-amber-600";
        if (huongDanCronEl) huongDanCronEl.classList.remove("hidden");
      }
    } catch (_) {
      trangThaiCronEl.textContent = "Chưa kiểm tra được trạng thái Cron.";
      trangThaiCronEl.className = "text-[11px] text-slate-500";
    }
  }

  if (nutChepCronEl) {
    nutChepCronEl.addEventListener("click", async () => {
      const endpointQuet = `${window.location.origin}/api/lich-tu-dong/quet-nhac-nho`;
      const khoaHienThi =
        duongDanCronHienTai.includes("?key=") && !duongDanCronHienTai.includes("DIEN_CRON_SECRET")
          ? duongDanCronHienTai.split("?key=")[1]
          : "DIEN_CRON_SECRET_CUA_BAN";
      const maAppsScript = [
        "function quetNhacHenVoYeu() {",
        `  var URL_API = "${endpointQuet}";`,
        `  var CRON_SECRET = "${khoaHienThi}";`,
        "  UrlFetchApp.fetch(URL_API, {",
        '    method: "get",',
        '    headers: { Authorization: "Bearer " + CRON_SECRET },',
        "    muteHttpExceptions: true,",
        "  });",
        "}",
      ].join("\n");
      try {
        await navigator.clipboard.writeText(maAppsScript);
        hienThongBao("Đã chép mã Google Apps Script! Hãy dán vào script.google.com.");
      } catch (_) {
        hienThongBao(`Endpoint quét: ${endpointQuet}`);
      }
    });
  }

  function capNhatLichHenTiepTheo(danhSachNhacNho) {
    if (boDemMocChinhXac !== null) {
      window.clearTimeout(boDemMocChinhXac);
      boDemMocChinhXac = null;
    }
    if (!Array.isArray(danhSachNhacNho) || danhSachNhacNho.length === 0) return;
    const bayGio = Date.now();
    let mocSomNhat = null;
    for (const nn of danhSachNhacNho) {
      if (!nn || nn.trang_thai !== "cho_nhac" || !nn.thoi_gian_nhac) continue;
      const ms = new Date(nn.thoi_gian_nhac).getTime();
      if (Number.isNaN(ms)) continue;
      if (ms >= bayGio - 1000 && ms <= bayGio + 3600_000) {
        if (mocSomNhat === null || ms < mocSomNhat) {
          mocSomNhat = ms;
        }
      }
    }
    if (mocSomNhat !== null) {
      const choMs = Math.max(400, mocSomNhat - bayGio + 250);
      boDemMocChinhXac = window.setTimeout(() => {
        boDemMocChinhXac = null;
        void kiemTraDenHanNgay();
      }, choMs);
    }
  }

  function dungQuetNhacHen() {
    if (boDemQuetNhacHen !== null) {
      window.clearInterval(boDemQuetNhacHen);
      boDemQuetNhacHen = null;
    }
    if (boDemMocChinhXac !== null) {
      window.clearTimeout(boDemMocChinhXac);
      boDemMocChinhXac = null;
    }
  }

  async function huyDangKyThongBao() {
    try {
      if (!("serviceWorker" in navigator) || !("PushManager" in window)) return;
      const reg = await navigator.serviceWorker.getRegistration("/");
      if (!reg) return;
      const sub = await reg.pushManager.getSubscription();
      if (sub) {
        await sub.unsubscribe();
      }
      capNhatTrangThaiNut(false);
    } catch (_) {
      // Không chặn đăng xuất nếu trình duyệt không hỗ trợ hủy push
    }
  }

  return {
    kiemTraSubscriptionHienCo,
    huyDangKyThongBao,
    batDauQuetNhacHen,
    dungQuetNhacHen,
    kiemTraDenHanNgay,
    kiemTraTrangThaiCron,
    capNhatLichHenTiepTheo,
  };
}
