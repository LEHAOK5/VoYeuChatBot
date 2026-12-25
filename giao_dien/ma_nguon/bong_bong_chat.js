/* Bong bóng chat nổi trong ứng dụng (chỉ Mobile) kèm cửa sổ Mini-Chat nhanh */

import { guiTinNhanTroChuyen, layLichSuTinNhan } from "./giao_tiep_api.js";
import { khoiTaoGiongNoi } from "./giong_noi.js";

const KHOA_BAT_BONG_BONG = "vo_yeu_bong_bong_chat";
const KHOA_VI_TRI_BONG_BONG = "vo_yeu_vi_tri_bong_bong";
const KICH_THUOC_NUT = 52;
const LE_NGANG = 12;

export function khoiTaoBongBongChat({
  khiMoTabTroChuyen,
  khiCoCapNhatDuLieu,
  khiCoLoi,
}) {
  const container = document.getElementById("bong-bong-chat-container");
  if (!container) {
    return {
      capNhatTrangThai: () => {},
      datBatBongBong: () => {},
      dangBatBongBong: () => false,
    };
  }

  let daDangNhap = false;
  let tabHienTai = "tro-chuyen";
  let coTinChuaDoc = false;
  let dangMoPopup = false;
  let batBongBong = localStorage.getItem(KHOA_BAT_BONG_BONG) !== "0";

  let viTri = { ben: "trai", topPx: null };
  try {
    const luu = JSON.parse(localStorage.getItem(KHOA_VI_TRI_BONG_BONG) || "null");
    if (luu && (luu.ben === "trai" || luu.ben === "phai")) {
      viTri = luu;
    }
  } catch (_) {
    // Dùng vị trí mặc định
  }

  // Tạo nút bong bóng nổi
  const nutBong = document.createElement("button");
  nutBong.type = "button";
  nutBong.ariaLabel = "Mở nhanh trò chuyện Vợ yêu";
  nutBong.className =
    "bong-bong-noi hidden items-center justify-center bg-chu_dao-600 p-0.5 focus:outline-none";

  const anhAvatar = document.createElement("img");
  anhAvatar.src = "/bieu_tuong/icon-192.png";
  anhAvatar.alt = "Vợ yêu";
  anhAvatar.className = "pointer-events-none h-full w-full rounded-full object-cover";

  const chamChuaDoc = document.createElement("span");
  chamChuaDoc.className =
    "pointer-events-none absolute -right-0.5 -top-0.5 hidden h-3.5 w-3.5 rounded-full border-2 border-white bg-rose-500";

  nutBong.append(anhAvatar, chamChuaDoc);

  // Tạo Mini-Chat Pop-up
  const popup = document.createElement("div");
  popup.className =
    "mini-chat-popup hidden flex-col overflow-hidden rounded-3xl border border-chu_dao-100 bg-white shadow-2xl dark:border-slate-700 dark:bg-slate-900";
  popup.innerHTML = `
    <div class="flex items-center justify-between border-b border-slate-100 px-3.5 py-2.5 dark:border-slate-800">
      <div class="flex items-center gap-2">
        <img src="/bieu_tuong/icon-192.png" alt="Vợ yêu" class="h-7 w-7 rounded-xl" />
        <div>
          <p class="text-xs font-bold text-slate-900 dark:text-slate-100">Vợ yêu</p>
          <p class="text-[10px] text-emerald-600">Nhắn nhanh không rời tab</p>
        </div>
      </div>
      <div class="flex items-center gap-1.5">
        <button type="button" data-hanh-dong="phong-to" class="rounded-xl border border-chu_dao-200 bg-chu_dao-50 px-2.5 py-1 text-[11px] font-semibold text-chu_dao-700">
          Mở rộng
        </button>
        <button type="button" data-hanh-dong="dong" aria-label="Đóng mini chat" class="inline-flex h-7 w-7 items-center justify-center rounded-xl bg-slate-100 text-xs font-bold text-slate-600">
          ✕
        </button>
      </div>
    </div>
    <div data-vung="tin-nhan" class="cuon-muot flex-1 space-y-2 overflow-y-auto bg-slate-50/70 p-3 text-xs dark:bg-slate-950/60"></div>
    <form data-vung="form" class="flex items-center gap-1.5 border-t border-slate-100 bg-white p-2.5 dark:border-slate-800 dark:bg-slate-900">
      <div class="relative flex-1">
        <input
          type="text"
          data-vung="input"
          placeholder="Nhắn nhanh: cơm 35k, nhắc 15p..."
          class="w-full rounded-2xl border border-slate-200 bg-slate-50 py-2 pl-3 pr-9 text-xs outline-none focus:border-chu_dao-400"
        />
        <button type="button" data-vung="micro" aria-label="Nói tiếng Việt" class="absolute right-1.5 top-1/2 -translate-y-1/2 rounded-full p-1 text-slate-400 hover:text-chu_dao-600">
          <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
            <path stroke-linecap="round" stroke-linejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
          </svg>
        </button>
      </div>
      <button type="submit" data-vung="gui" aria-label="Gửi" class="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-chu_dao-600 text-white disabled:opacity-50">
        <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M5 12h14M12 5l7 7-7 7" />
        </svg>
      </button>
    </form>
  `;

  container.append(nutBong, popup);

  const danhSachMiniEl = popup.querySelector('[data-vung="tin-nhan"]');
  const formMiniEl = popup.querySelector('[data-vung="form"]');
  const inputMiniEl = popup.querySelector('[data-vung="input"]');
  const nutMicroMiniEl = popup.querySelector('[data-vung="micro"]');
  const nutGuiMiniEl = popup.querySelector('[data-vung="gui"]');
  const nutPhongToEl = popup.querySelector('[data-hanh-dong="phong-to"]');
  const nutDongEl = popup.querySelector('[data-hanh-dong="dong"]');

  const giongNoiMini = khoiTaoGiongNoi({
    nutMicroEl: nutMicroMiniEl,
    inputEl: inputMiniEl,
    khiTrangThai: () => {},
    khiLoi: (msg) => {
      if (typeof khiCoLoi === "function") khiCoLoi(msg);
    },
  });

  function gioiHanToaDo() {
    const rong = window.innerWidth;
    const cao = window.innerHeight;
    const topMin = 72;
    const topMax = Math.max(topMin, cao - 156);
    const macDinhTop = Math.max(topMin, Math.min(topMax, cao - 210));
    const top = typeof viTri.topPx === "number"
      ? Math.max(topMin, Math.min(topMax, viTri.topPx))
      : macDinhTop;
    const left = viTri.ben === "phai"
      ? Math.max(LE_NGANG, rong - KICH_THUOC_NUT - LE_NGANG)
      : LE_NGANG;
    return { left, top };
  }

  function apDungViTri() {
    const { left, top } = gioiHanToaDo();
    nutBong.style.left = `${left}px`;
    nutBong.style.top = `${top}px`;
  }

  function capNhatHienThi() {
    const laMobile = window.innerWidth < 1024;
    const nenHien = daDangNhap && batBongBong && laMobile && tabHienTai !== "tro-chuyen";
    nutBong.classList.toggle("hidden", !nenHien);
    nutBong.classList.toggle("flex", nenHien);
    chamChuaDoc.classList.toggle("hidden", !coTinChuaDoc);
    if (!nenHien && dangMoPopup) {
      dongPopup();
    }
    if (nenHien) {
      apDungViTri();
    }
  }

  async function taiTinNhanMini() {
    try {
      const ds = await layLichSuTinNhan(8);
      const ganNhat = ds.slice(-4);
      danhSachMiniEl.innerHTML = "";
      if (ganNhat.length === 0) {
        danhSachMiniEl.innerHTML =
          '<p class="py-4 text-center text-slate-400">Chưa có tin nhắn nào. Anh nhắn thử cho em nhé!</p>';
        return;
      }
      ganNhat.forEach((tn) => {
        const laNguoiDung = tn.vai_tro === "nguoi_dung";
        const dong = document.createElement("div");
        dong.className = `flex ${laNguoiDung ? "justify-end" : "justify-start"}`;
        const bong = document.createElement("div");
        bong.className = laNguoiDung
          ? "max-w-[85%] rounded-2xl rounded-br-sm bg-chu_dao-600 px-3 py-1.5 text-white"
          : "max-w-[88%] rounded-2xl rounded-bl-sm border border-slate-200 bg-white px-3 py-1.5 text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100";
        bong.textContent = tn.noi_dung;
        dong.appendChild(bong);
        danhSachMiniEl.appendChild(dong);
      });
      danhSachMiniEl.scrollTop = danhSachMiniEl.scrollHeight;
    } catch (_) {
      // Bỏ qua lỗi tải nhanh
    }
  }

  function moPopup() {
    dangMoPopup = true;
    coTinChuaDoc = false;
    chamChuaDoc.classList.add("hidden");
    popup.classList.remove("hidden");
    popup.classList.add("flex");
    void taiTinNhanMini();
    window.setTimeout(() => inputMiniEl?.focus(), 60);
  }

  function dongPopup() {
    dangMoPopup = false;
    popup.classList.add("hidden");
    popup.classList.remove("flex");
  }

  // Kéo thả mượt & tự hút dính mép trái/phải
  let dangKeo = false;
  let daDiChuyen = false;
  let batDauX = 0;
  let batDauY = 0;
  let gocLeft = 0;
  let gocTop = 0;

  nutBong.addEventListener("pointerdown", (e) => {
    dangKeo = true;
    daDiChuyen = false;
    batDauX = e.clientX;
    batDauY = e.clientY;
    const rect = nutBong.getBoundingClientRect();
    gocLeft = rect.left;
    gocTop = rect.top;
    nutBong.classList.add("dang-keo");
    nutBong.setPointerCapture?.(e.pointerId);
  });

  nutBong.addEventListener("pointermove", (e) => {
    if (!dangKeo) return;
    const dx = e.clientX - batDauX;
    const dy = e.clientY - batDauY;
    if (Math.hypot(dx, dy) > 6) {
      daDiChuyen = true;
    }
    if (!daDiChuyen) return;
    const maxLeft = window.innerWidth - KICH_THUOC_NUT - LE_NGANG;
    const maxTop = window.innerHeight - 150;
    const leftMoi = Math.max(LE_NGANG, Math.min(maxLeft, gocLeft + dx));
    const topMoi = Math.max(72, Math.min(maxTop, gocTop + dy));
    nutBong.style.left = `${leftMoi}px`;
    nutBong.style.top = `${topMoi}px`;
  });

  function ketThucKeo(e) {
    if (!dangKeo) return;
    dangKeo = false;
    nutBong.classList.remove("dang-keo");
    nutBong.releasePointerCapture?.(e.pointerId);

    if (!daDiChuyen) {
      if (dangMoPopup) dongPopup();
      else moPopup();
      return;
    }

    const rect = nutBong.getBoundingClientRect();
    const giuaX = rect.left + KICH_THUOC_NUT / 2;
    viTri = {
      ben: giuaX < window.innerWidth / 2 ? "trai" : "phai",
      topPx: Math.round(rect.top),
    };
    localStorage.setItem(KHOA_VI_TRI_BONG_BONG, JSON.stringify(viTri));
    apDungViTri();
  }

  nutBong.addEventListener("pointerup", ketThucKeo);
  nutBong.addEventListener("pointercancel", ketThucKeo);

  nutDongEl.addEventListener("click", dongPopup);
  nutPhongToEl.addEventListener("click", () => {
    dongPopup();
    if (typeof khiMoTabTroChuyen === "function") {
      khiMoTabTroChuyen();
    }
  });

  formMiniEl.addEventListener("submit", async (e) => {
    e.preventDefault();
    const noiDung = inputMiniEl.value.trim();
    if (!noiDung) return;
    if (giongNoiMini) giongNoiMini.dungKhiGui();
    inputMiniEl.value = "";
    nutGuiMiniEl.disabled = true;

    const tam = document.createElement("div");
    tam.className = "flex justify-end";
    tam.innerHTML = `<div class="max-w-[85%] rounded-2xl rounded-br-sm bg-chu_dao-600 px-3 py-1.5 text-white">${noiDung.replace(/</g, "&lt;")}</div>`;
    danhSachMiniEl.appendChild(tam);
    danhSachMiniEl.scrollTop = danhSachMiniEl.scrollHeight;

    try {
      const kq = await guiTinNhanTroChuyen(noiDung);
      await taiTinNhanMini();
      if (typeof khiCoCapNhatDuLieu === "function") {
        await khiCoCapNhatDuLieu(kq.cap_nhat_du_lieu ? kq.tin_nhan_tro_ly?.du_lieu_kem || [] : []);
      }
    } catch (loi) {
      tam.remove();
      inputMiniEl.value = noiDung;
      if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
    } finally {
      nutGuiMiniEl.disabled = false;
      inputMiniEl.focus();
    }
  });

  window.addEventListener("resize", capNhatHienThi);
  window.addEventListener("vo-yeu-tin-nhan-moi", (e) => {
    const tn = e.detail;
    if (tn && tn.vai_tro === "tro_ly" && tabHienTai !== "tro-chuyen" && !dangMoPopup) {
      coTinChuaDoc = true;
      capNhatHienThi();
    }
  });

  return {
    capNhatTrangThai({ daDangNhap: moiDangNhap, tabHienTai: tabMoi } = {}) {
      if (typeof moiDangNhap === "boolean") daDangNhap = moiDangNhap;
      if (typeof tabMoi === "string") {
        tabHienTai = tabMoi;
        if (tabHienTai === "tro-chuyen") {
          coTinChuaDoc = false;
        }
      }
      capNhatHienThi();
    },
    datBatBongBong(bat) {
      batBongBong = Boolean(bat);
      localStorage.setItem(KHOA_BAT_BONG_BONG, batBongBong ? "1" : "0");
      capNhatHienThi();
    },
    dangBatBongBong() {
      return batBongBong;
    },
  };
}
