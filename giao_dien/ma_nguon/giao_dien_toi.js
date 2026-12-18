/* Quản lý Chế độ tối (Dark Mode - #0F172A) đồng bộ giữa Header, Cài đặt và Chart.js */

const KHOA_DARK_MODE = "vo_yeu_dark_mode";

export function dangBatDarkMode() {
  try {
    return localStorage.getItem(KHOA_DARK_MODE) === "1";
  } catch (_) {
    return document.documentElement.classList.contains("dark");
  }
}

function capNhatThemeColor(laToi) {
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) {
    meta.setAttribute("content", laToi ? "#0F172A" : "#1A1AFF");
  }
}

export function datDarkMode(bat) {
  const laToi = Boolean(bat);
  document.documentElement.classList.toggle("dark", laToi);
  capNhatThemeColor(laToi);
  try {
    localStorage.setItem(KHOA_DARK_MODE, laToi ? "1" : "0");
  } catch (_) {
    // Bỏ qua nếu trình duyệt chặn localStorage
  }
  window.dispatchEvent(new CustomEvent("vo-yeu-doi-giao-dien", { detail: { toi: laToi } }));
}

export function khoiTaoDarkMode() {
  const nutHeader = document.getElementById("nut-dark-mode");
  const iconToi = document.getElementById("icon-dark-toi");
  const iconSang = document.getElementById("icon-dark-sang");
  const nutTrongCaiDat = document.getElementById("cd-dark-mode");
  const nhanTrongCaiDat = document.getElementById("cd-nhan-dark-mode");

  function dongBoGiaoDienNut(laToi) {
    if (iconToi) iconToi.classList.toggle("hidden", laToi);
    if (iconSang) iconSang.classList.toggle("hidden", !laToi);
    if (nutHeader) {
      nutHeader.setAttribute(
        "title",
        laToi ? "Chuyển sang chế độ sáng" : "Chuyển sang chế độ tối"
      );
      nutHeader.setAttribute(
        "aria-label",
        laToi ? "Chuyển sang chế độ sáng" : "Chuyển sang chế độ tối"
      );
    }
    if (nutTrongCaiDat && nhanTrongCaiDat) {
      nhanTrongCaiDat.textContent = laToi ? "Đang bật" : "Đang tắt";
      nutTrongCaiDat.className = laToi
        ? "rounded-xl bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-chu_dao-700"
        : "rounded-xl border border-slate-200 bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-200";
    }
  }

  const batBanDau = dangBatDarkMode();
  document.documentElement.classList.toggle("dark", batBanDau);
  capNhatThemeColor(batBanDau);
  dongBoGiaoDienNut(batBanDau);

  function daoCheDo() {
    const moi = !document.documentElement.classList.contains("dark");
    datDarkMode(moi);
  }

  if (nutHeader) nutHeader.addEventListener("click", daoCheDo);
  if (nutTrongCaiDat) nutTrongCaiDat.addEventListener("click", daoCheDo);

  window.addEventListener("vo-yeu-doi-giao-dien", (e) => {
    dongBoGiaoDienNut(Boolean(e?.detail?.toi));
  });
}
