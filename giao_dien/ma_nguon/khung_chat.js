/* Quản lý khung chat, gửi ảnh Vision & hiển thị Action Cards (Sửa giờ / Hủy) */

import {
  capNhatChiTieu,
  capNhatKeHoach,
  capNhatNhacNho,
  guiTinNhanTroChuyen,
  layLichSuTinNhan,
  xoaChiTieu,
  xoaNhacNho,
} from "./giao_tiep_api.js";
import { NHAN_DANH_MUC, dinhDangNgayChiVN, dinhDangTienVND } from "./chi_tieu_ui.js";
import { khoiTaoGiongNoi } from "./giong_noi.js";
import { nenHinhAnhChoChat } from "./hinh_anh.js";

function _layNgayVN(isoString) {
  if (!isoString) return "";
  try {
    const d = new Date(isoString);
    if (Number.isNaN(d.getTime())) return "";
    return new Intl.DateTimeFormat("en-CA", {
      timeZone: "Asia/Ho_Chi_Minh",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(d);
  } catch (_) {
    return "";
  }
}

function _dinhDangNgayGioDayDuVN(isoString) {
  if (!isoString) return "";
  try {
    const d = new Date(isoString);
    if (Number.isNaN(d.getTime())) return "";
    const gio = d.toLocaleTimeString("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "Asia/Ho_Chi_Minh",
    });
    const ngay = d.toLocaleDateString("vi-VN", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      timeZone: "Asia/Ho_Chi_Minh",
    });
    return `${gio} • ${ngay}`;
  } catch (_) {
    return "";
  }
}

function _dinhDangNhanVachNgay(ngayYMD) {
  if (!ngayYMD) return "";
  const homNayYMD = _layNgayVN(new Date().toISOString());
  const homQuaYMD = _layNgayVN(new Date(Date.now() - 86400_000).toISOString());
  if (ngayYMD === homNayYMD) return "Hôm nay";
  if (ngayYMD === homQuaYMD) return "Hôm qua";

  const [namStr, thangStr, ngayStr] = ngayYMD.split("-");
  const namHienTai = homNayYMD.split("-")[0];
  const mocGiuaTrua = new Date(`${ngayYMD}T12:00:00+07:00`);
  const thu = new Intl.DateTimeFormat("vi-VN", {
    weekday: "long",
    timeZone: "Asia/Ho_Chi_Minh",
  }).format(mocGiuaTrua);
  if (namStr === namHienTai) {
    return `${thu}, ${ngayStr}/${thangStr}`;
  }
  return `${thu}, ${ngayStr}/${thangStr}/${namStr}`;
}

function _taoVachChiaNgay(ngayYMD) {
  const boc = document.createElement("div");
  boc.className = "vach-chia-ngay";
  boc.dataset.ngay = ngayYMD;
  const nhan = document.createElement("span");
  nhan.textContent = _dinhDangNhanVachNgay(ngayYMD);
  boc.appendChild(nhan);
  return boc;
}

function dinhDangGioVN(isoString) {
  if (!isoString) return "";
  try {
    return new Date(isoString).toLocaleTimeString("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "Asia/Ho_Chi_Minh",
    });
  } catch (_) {
    return "";
  }
}

function dinhDangNgayNganVN(isoString) {
  if (!isoString) return "";
  try {
    const vnHienTai = new Date(Date.now() + 7 * 3600 * 1000).toISOString().slice(0, 10);
    const vnMai = new Date(Date.now() + 31 * 3600 * 1000).toISOString().slice(0, 10);
    const ngayVN = new Date(new Date(isoString).getTime() + 7 * 3600 * 1000)
      .toISOString()
      .slice(0, 10);
    if (ngayVN === vnHienTai) return "Hôm nay";
    if (ngayVN === vnMai) return "Ngày mai";
    const [, thang, ngay] = ngayVN.split("-");
    return `${ngay}/${thang}`;
  } catch (_) {
    return "";
  }
}

function sangDatetimeLocalVN(isoString) {
  try {
    const ms = (isoString ? new Date(isoString).getTime() : Date.now()) + 7 * 3600 * 1000;
    return new Date(ms).toISOString().slice(0, 16);
  } catch (_) {
    return new Date(Date.now() + 7 * 3600 * 1000).toISOString().slice(0, 16);
  }
}

export function khoiTaoKhungChat({ khiCoCapNhatDuLieu, khiCoLoi, khiCanMoTab }) {
  const danhSachEl = document.getElementById("danh-sach-tin-nhan");
  const dangTraLoiEl = document.getElementById("trang-thai-dang-tra-loi");
  const formEl = document.getElementById("bieu-mau-chat");
  const inputEl = document.getElementById("o-nhap-tin-nhan");
  const nutGuiEl = document.getElementById("nut-gui-tin-nhan");
  const nutMicroEl = document.getElementById("nut-micro");
  const trangThaiGhiAmEl = document.getElementById("trang-thai-ghi-am");
  const cacNutGoiY = document.querySelectorAll(".nut-goi-y");
  const nutMenuNhanhEl = document.getElementById("nut-menu-nhanh-chat");
  const menuNhanhEl = document.getElementById("menu-nhanh-chat");
  const cacNutMenuNhanh = document.querySelectorAll(".nut-menu-nhanh-chat");

  const nutChonAnhEl = document.getElementById("nut-chon-anh");
  const inputAnhEl = document.getElementById("nhap-anh-chat");
  const khungXemTruocEl = document.getElementById("khung-xem-truoc-anh");
  const anhXemTruocEl = document.getElementById("anh-xem-truoc-chat");
  const thongTinAnhEl = document.getElementById("thong-tin-anh-chat");
  const nutXoaAnhEl = document.getElementById("nut-xoa-anh");

  let anhDangCho = null;
  const trangThaiTheCucBo = new Map();

  const giongNoi = khoiTaoGiongNoi({
    inputEl,
    nutMicroEl,
    trangThaiEl: trangThaiGhiAmEl,
    khiCoLoi,
  });

  function datAnhDangCho(duLieuAnh) {
    anhDangCho = duLieuAnh;
    if (!khungXemTruocEl || !anhXemTruocEl) return;
    if (!duLieuAnh) {
      khungXemTruocEl.classList.add("hidden");
      khungXemTruocEl.classList.remove("flex");
      anhXemTruocEl.src = "";
      if (thongTinAnhEl) thongTinAnhEl.textContent = "";
      if (inputAnhEl) inputAnhEl.value = "";
      return;
    }
    anhXemTruocEl.src = duLieuAnh.previewDataUrl;
    if (thongTinAnhEl) {
      thongTinAnhEl.textContent = `${duLieuAnh.chieuRong}×${duLieuAnh.chieuCao} • ~${duLieuAnh.kichThuocKB} KB`;
    }
    khungXemTruocEl.classList.remove("hidden");
    khungXemTruocEl.classList.add("flex");
  }

  if (nutChonAnhEl && inputAnhEl) {
    nutChonAnhEl.addEventListener("click", () => inputAnhEl.click());
    inputAnhEl.addEventListener("change", async () => {
      const file = inputAnhEl.files && inputAnhEl.files[0];
      if (!file) return;
      try {
        const anhNen = await nenHinhAnhChoChat(file);
        datAnhDangCho(anhNen);
      } catch (loi) {
        datAnhDangCho(null);
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      }
    });
  }

  if (nutXoaAnhEl) {
    nutXoaAnhEl.addEventListener("click", () => datAnhDangCho(null));
  }

  function dongMenuNhanh() {
    if (menuNhanhEl) menuNhanhEl.classList.add("hidden");
  }

  if (nutMenuNhanhEl && menuNhanhEl) {
    nutMenuNhanhEl.addEventListener("click", (e) => {
      e.stopPropagation();
      menuNhanhEl.classList.toggle("hidden");
    });
    document.addEventListener("click", (e) => {
      if (!menuNhanhEl.contains(e.target) && e.target !== nutMenuNhanhEl) {
        dongMenuNhanh();
      }
    });
  }

  function dienGoiY(vanBan, tuDongGui = false) {
    if (!inputEl) return;
    inputEl.value = vanBan || "";
    inputEl.dispatchEvent(new Event("input"));
    if (tuDongGui && formEl) {
      formEl.requestSubmit();
    } else {
      inputEl.focus();
    }
  }

  const MAU_DIEN_SAN = {
    nhac_nho: "Nhắc anh lúc ",
    chi_tieu: "Hôm nay anh chi ",
    ke_hoach: "Thêm kế hoạch hôm nay: ",
    thoi_quen: "Hôm nay anh đã hoàn thành ",
  };

  cacNutMenuNhanh.forEach((nut) => {
    nut.addEventListener("click", () => {
      const loai = nut.dataset.hanhDongChat;
      dongMenuNhanh();
      if (loai === "anh") {
        if (inputAnhEl) inputAnhEl.click();
        return;
      }
      if (loai === "thoi_tiet") {
        dienGoiY("Thời tiết hôm nay thế nào em?", true);
        return;
      }
      if (MAU_DIEN_SAN[loai]) {
        dienGoiY(MAU_DIEN_SAN[loai], false);
      }
    });
  });

  function taoTheNhacNho(muc) {
    const daSua = trangThaiTheCucBo.get(muc.ma) || {};
    let thoiGianHienTai = daSua.thoi_gian || muc.thoi_gian;
    let daHuy = Boolean(daSua.daHuy);

    const the = document.createElement("div");
    the.className =
      "mt-2 rounded-xl border border-slate-200 border-l-[3px] border-l-chu_dao-600 bg-slate-50/90 p-2.5 text-xs dark:bg-slate-800/90";

    const dongChinh = document.createElement("div");
    dongChinh.className = "flex items-start justify-between gap-2";

    const benTrai = document.createElement("div");
    benTrai.className = "min-w-0 flex-1";

    const tieuDeEl = document.createElement("p");
    tieuDeEl.className = daHuy
      ? "font-semibold text-slate-400 line-through"
      : "cursor-pointer font-semibold text-slate-800 hover:text-chu_dao-600";
    tieuDeEl.textContent = `⏰ ${muc.tieu_de}`;
    if (!daHuy && typeof khiCanMoTab === "function") {
      tieuDeEl.title = "Bấm để mở tab Nhắc nhở";
      tieuDeEl.addEventListener("click", () => khiCanMoTab("nhac-nho"));
    }

    const thoiGianEl = document.createElement("p");
    thoiGianEl.className = "mt-0.5 text-[11px] text-chu_dao-700 font-medium";

    function capNhatNhanThoiGian() {
      const gio = dinhDangGioVN(thoiGianHienTai);
      const ngay = dinhDangNgayNganVN(thoiGianHienTai);
      thoiGianEl.textContent = daHuy
        ? "Đã hủy nhắc nhở này"
        : `${gio}${ngay ? ` • ${ngay}` : ""}`;
    }
    capNhatNhanThoiGian();

    benTrai.append(tieuDeEl, thoiGianEl);

    const nhanTrangThai = document.createElement("span");
    nhanTrangThai.className = daHuy
      ? "shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-500"
      : "shrink-0 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700";
    nhanTrangThai.textContent = daHuy ? "Đã hủy" : "Đã đặt";

    dongChinh.append(benTrai, nhanTrangThai);
    the.appendChild(dongChinh);

    if (daHuy || !muc.ma) return the;

    const hangNut = document.createElement("div");
    hangNut.className = "mt-2 flex flex-wrap items-center gap-1.5";

    const nutSuaGio = document.createElement("button");
    nutSuaGio.type = "button";
    nutSuaGio.className =
      "rounded-lg border border-chu_dao-200 bg-white px-2 py-1 text-[11px] font-medium text-chu_dao-700 transition hover:bg-chu_dao-100";
    nutSuaGio.textContent = "Sửa giờ";

    const nutHuy = document.createElement("button");
    nutHuy.type = "button";
    nutHuy.className =
      "rounded-lg border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] font-medium text-rose-600 transition hover:bg-rose-100";
    nutHuy.textContent = "Hủy";

    const khungSuaGio = document.createElement("div");
    khungSuaGio.className = "mt-2 hidden flex-wrap items-center gap-1.5";

    const inputGio = document.createElement("input");
    inputGio.type = "datetime-local";
    inputGio.className =
      "min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-800 outline-none";
    inputGio.value = sangDatetimeLocalVN(thoiGianHienTai);

    const nutLuuGio = document.createElement("button");
    nutLuuGio.type = "button";
    nutLuuGio.className =
      "rounded-lg bg-chu_dao-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-chu_dao-700";
    nutLuuGio.textContent = "Lưu";

    const nutDongSua = document.createElement("button");
    nutDongSua.type = "button";
    nutDongSua.className =
      "rounded-lg border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-600";
    nutDongSua.textContent = "Đóng";

    khungSuaGio.append(inputGio, nutLuuGio, nutDongSua);

    nutSuaGio.addEventListener("click", () => {
      inputGio.value = sangDatetimeLocalVN(thoiGianHienTai);
      khungSuaGio.classList.remove("hidden");
      khungSuaGio.classList.add("flex");
    });

    nutDongSua.addEventListener("click", () => {
      khungSuaGio.classList.add("hidden");
      khungSuaGio.classList.remove("flex");
    });

    nutLuuGio.addEventListener("click", async () => {
      if (!inputGio.value) return;
      nutLuuGio.disabled = true;
      try {
        const moiIso = `${inputGio.value}:00+07:00`;
        const kq = await capNhatNhacNho(muc.ma, "sua_gio", 15, {
          thoi_gian_nhac_moi: moiIso,
        });
        thoiGianHienTai = kq.thoi_gian_nhac;
        trangThaiTheCucBo.set(muc.ma, { thoi_gian: thoiGianHienTai, daHuy: false });
        capNhatNhanThoiGian();
        khungSuaGio.classList.add("hidden");
        khungSuaGio.classList.remove("flex");
        if (typeof khiCoCapNhatDuLieu === "function") {
          await khiCoCapNhatDuLieu();
        }
      } catch (loi) {
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      } finally {
        nutLuuGio.disabled = false;
      }
    });

    nutHuy.addEventListener("click", async () => {
      nutHuy.disabled = true;
      nutSuaGio.disabled = true;
      try {
        await xoaNhacNho(muc.ma);
      } catch (loi) {
        // Nếu đã bị xóa ở tab Nhắc nhở trước đó vẫn đánh dấu Đã hủy trên thẻ
        if (!String(loi.message || "").includes("404") && !String(loi.message || "").includes("Không tìm thấy")) {
          nutHuy.disabled = false;
          nutSuaGio.disabled = false;
          if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
          return;
        }
      }
      daHuy = true;
      trangThaiTheCucBo.set(muc.ma, { thoi_gian: thoiGianHienTai, daHuy: true });
      tieuDeEl.className = "font-semibold text-slate-400 line-through";
      nhanTrangThai.className =
        "shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-500";
      nhanTrangThai.textContent = "Đã hủy";
      capNhatNhanThoiGian();
      hangNut.remove();
      khungSuaGio.remove();
      if (typeof khiCoCapNhatDuLieu === "function") {
        await khiCoCapNhatDuLieu();
      }
    });

    hangNut.append(nutSuaGio, nutHuy);
    the.append(hangNut, khungSuaGio);
    return the;
  }

  function taoTheHoiThamKeHoach(muc) {
    const the = document.createElement("div");
    the.className =
      "mt-2 rounded-xl border border-chu_dao-200 bg-chu_dao-50/70 p-2.5 text-xs";

    const dongDau = document.createElement("div");
    dongDau.className = "flex items-center justify-between gap-2";

    const tieuDeEl = document.createElement("p");
    tieuDeEl.className = "font-semibold text-slate-800";
    tieuDeEl.textContent = `📋 ${muc.tieu_de}`;

    const badge = document.createElement("span");
    badge.className =
      "shrink-0 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700";
    badge.textContent = "Chờ xác nhận";

    dongDau.append(tieuDeEl, badge);
    the.appendChild(dongDau);

    const khungGio =
      muc.gio_bat_dau && muc.gio_ket_thuc
        ? `${muc.gio_bat_dau} – ${muc.gio_ket_thuc}`
        : muc.gio_bat_dau || muc.gio_ket_thuc || "";
    if (khungGio) {
      const dongGio = document.createElement("p");
      dongGio.className = "mt-0.5 text-[11px] font-medium text-chu_dao-700";
      dongGio.textContent = `🕒 ${khungGio}`;
      the.appendChild(dongGio);
    }

    if (!muc.ma) return the;

    const hangNut = document.createElement("div");
    hangNut.className = "mt-2 flex flex-wrap items-center gap-1.5";

    const nutXong = document.createElement("button");
    nutXong.type = "button";
    nutXong.className =
      "rounded-lg bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white transition hover:bg-emerald-700";
    nutXong.textContent = "Đã xong";

    const nutDoi = document.createElement("button");
    nutDoi.type = "button";
    nutDoi.className =
      "rounded-lg border border-chu_dao-200 bg-white px-2.5 py-1 text-[11px] font-medium text-chu_dao-700 transition hover:bg-chu_dao-100";
    nutDoi.textContent = "Dời khi khác";

    const formDoi = document.createElement("form");
    formDoi.className =
      "mt-2 hidden space-y-1.5 rounded-lg border border-slate-200 bg-white p-2";

    const homNayIso = new Date(Date.now() + 7 * 3600 * 1000).toISOString().slice(0, 10);
    const ngayMaiIso = new Date(Date.now() + 31 * 3600 * 1000).toISOString().slice(0, 10);

    const hangNgay = document.createElement("div");
    hangNgay.className = "flex items-center gap-1";
    const inputNgay = document.createElement("input");
    inputNgay.type = "date";
    inputNgay.required = true;
    inputNgay.value = muc.ngay_muc_tieu || homNayIso;
    inputNgay.className =
      "min-w-0 flex-1 rounded-md border border-slate-200 px-1.5 py-1 text-[11px] text-slate-700 outline-none";

    const nutNgayMai = document.createElement("button");
    nutNgayMai.type = "button";
    nutNgayMai.className =
      "shrink-0 rounded-md border border-chu_dao-200 bg-chu_dao-50 px-2 py-1 text-[10px] font-medium text-chu_dao-700";
    nutNgayMai.textContent = "Ngày mai";
    nutNgayMai.addEventListener("click", () => {
      inputNgay.value = ngayMaiIso;
    });
    hangNgay.append(inputNgay, nutNgayMai);

    const hangGio = document.createElement("div");
    hangGio.className = "flex items-center gap-1";
    const inputBd = document.createElement("input");
    inputBd.type = "time";
    inputBd.value = muc.gio_bat_dau || "";
    inputBd.className =
      "min-w-0 flex-1 rounded-md border border-slate-200 px-1.5 py-1 text-[11px] text-slate-700 outline-none";
    const dau = document.createElement("span");
    dau.className = "text-[11px] text-slate-400";
    dau.textContent = "–";
    const inputKt = document.createElement("input");
    inputKt.type = "time";
    inputKt.value = muc.gio_ket_thuc || "";
    inputKt.className =
      "min-w-0 flex-1 rounded-md border border-slate-200 px-1.5 py-1 text-[11px] text-slate-700 outline-none";
    hangGio.append(inputBd, dau, inputKt);

    const hangLuu = document.createElement("div");
    hangLuu.className = "flex items-center gap-1.5";
    const nutLuu = document.createElement("button");
    nutLuu.type = "submit";
    nutLuu.className =
      "rounded-md bg-chu_dao-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-chu_dao-700";
    nutLuu.textContent = "Lưu lịch mới";
    const nutDong = document.createElement("button");
    nutDong.type = "button";
    nutDong.className =
      "rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600";
    nutDong.textContent = "Đóng";
    nutDong.addEventListener("click", () => formDoi.classList.add("hidden"));
    hangLuu.append(nutLuu, nutDong);

    formDoi.append(hangNgay, hangGio, hangLuu);

    nutXong.addEventListener("click", async () => {
      nutXong.disabled = true;
      nutDoi.disabled = true;
      try {
        await capNhatKeHoach(muc.ma, { da_hoan_thanh: true });
        tieuDeEl.className = "font-semibold text-slate-400 line-through";
        badge.className =
          "shrink-0 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700";
        badge.textContent = "Đã xong";
        hangNut.remove();
        formDoi.remove();
        if (typeof khiCoCapNhatDuLieu === "function") await khiCoCapNhatDuLieu();
      } catch (loi) {
        nutXong.disabled = false;
        nutDoi.disabled = false;
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      }
    });

    nutDoi.addEventListener("click", () => {
      formDoi.classList.toggle("hidden");
    });

    formDoi.addEventListener("submit", async (e) => {
      e.preventDefault();
      const bd = inputBd.value || null;
      const kt = inputKt.value || null;
      if (bd && kt && kt <= bd) {
        if (typeof khiCoLoi === "function") khiCoLoi("Giờ kết thúc phải sau giờ bắt đầu.");
        return;
      }
      nutLuu.disabled = true;
      try {
        const xoaGio = !bd && !kt;
        await capNhatKeHoach(muc.ma, {
          ngay_muc_tieu: inputNgay.value,
          da_hoan_thanh: false,
          ...(xoaGio ? { xoa_khung_gio: true } : { gio_bat_dau: bd, gio_ket_thuc: kt }),
        });
        badge.className =
          "shrink-0 rounded-full bg-chu_dao-50 px-2 py-0.5 text-[10px] font-semibold text-chu_dao-700";
        badge.textContent = "Đã dời lịch";
        formDoi.classList.add("hidden");
        if (typeof khiCoCapNhatDuLieu === "function") await khiCoCapNhatDuLieu();
      } catch (loi) {
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      } finally {
        nutLuu.disabled = false;
      }
    });

    hangNut.append(nutXong, nutDoi);
    the.append(hangNut, formDoi);
    return the;
  }

  function taoTheActionCard(muc, thoiGianGui = "") {
    if (!muc || typeof muc !== "object") return null;
    if (muc.loai === "nhac_nho") {
      return taoTheNhacNho(muc);
    }
    if (muc.loai === "ke_hoach_hoi_tham") {
      return taoTheHoiThamKeHoach(muc);
    }
    if (muc.loai === "ke_hoach") {
      const the = document.createElement("div");
      the.className =
        "mt-2 flex items-center justify-between gap-2 rounded-xl border border-slate-200 border-l-[3px] border-l-purple-500 bg-slate-50/90 px-2.5 py-2 text-xs dark:bg-slate-800/90";
      const nhan = document.createElement("span");
      nhan.className = "cursor-pointer font-medium text-slate-800 hover:text-chu_dao-600";
      const khung =
        muc.gio_bat_dau && muc.gio_ket_thuc
          ? ` (${muc.gio_bat_dau}–${muc.gio_ket_thuc})`
          : muc.gio_bat_dau
            ? ` (từ ${muc.gio_bat_dau})`
            : "";
      nhan.textContent = `${muc.tieu_de}${khung}`;
      if (typeof khiCanMoTab === "function") {
        nhan.addEventListener("click", () => khiCanMoTab("ke-hoach"));
      }
      const badge = document.createElement("span");
      badge.className = "shrink-0 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700";
      badge.textContent = "Đã thêm";
      the.append(nhan, badge);
      return the;
    }
    if (muc.loai === "thoi_quen") {
      const the = document.createElement("div");
      the.className =
        "mt-2 flex items-center justify-between gap-2 rounded-xl border border-slate-200 border-l-[3px] border-l-emerald-500 bg-slate-50/90 px-2.5 py-2 text-xs dark:bg-slate-800/90";
      const nhan = document.createElement("span");
      nhan.className = "cursor-pointer font-medium text-emerald-700 tabular-nums";
      nhan.textContent = `${muc.tieu_de} · Chuỗi ${muc.chuoi_hien_tai} ngày`;
      if (typeof khiCanMoTab === "function") {
        nhan.addEventListener("click", () => khiCanMoTab("thoi-quen"));
      }
      the.appendChild(nhan);
      return the;
    }
    if (muc.loai === "chi_tieu") {
      return taoTheChiTieu(muc, thoiGianGui);
    }
    if (muc.loai === "chi_tieu_dinh_ky") {
      const the = document.createElement("div");
      the.className =
        "mt-2 flex items-center justify-between gap-2 rounded-xl border border-slate-200 border-l-[3px] border-l-orange-500 bg-slate-50/90 px-2.5 py-2 text-xs dark:bg-slate-800/90";
      const nhan = document.createElement("span");
      nhan.className = "cursor-pointer font-medium text-slate-800 hover:text-chu_dao-600 tabular-nums";
      nhan.textContent = `${muc.mo_ta} · Ngày ${muc.ngay_trong_thang} (${dinhDangTienVND(muc.so_tien)})`;
      if (typeof khiCanMoTab === "function") {
        nhan.addEventListener("click", () => khiCanMoTab("thong-ke", { mucCon: "chi-tieu" }));
      }
      const badge = document.createElement("span");
      badge.className = "shrink-0 rounded-full bg-orange-50 px-2 py-0.5 text-[10px] font-semibold text-orange-700";
      badge.textContent = muc.tu_dong_ghi ? "Định kỳ tự động" : "Định kỳ nhắc";
      the.append(nhan, badge);
      return the;
    }
    return null;
  }

  function taoTheChiTieu(muc, thoiGianGui = "") {
    let soTienHienTai = Number(muc.so_tien || 0);
    let danhMucHienTai = muc.danh_muc || "khac";
    let moTaHienTai = muc.mo_ta || "";
    const ngayChiHienTai = muc.ngay_chi || "";

    const the = document.createElement("div");
    the.className =
      "mt-2 rounded-xl border border-slate-200 border-l-[3px] border-l-orange-500 bg-slate-50/90 px-2.5 py-2 text-xs dark:bg-slate-800/90";

    const dong1 = document.createElement("div");
    dong1.className = "flex items-center justify-between gap-2";

    const benTraiDong1 = document.createElement("div");
    benTraiDong1.className = "flex min-w-0 flex-1 items-center gap-1.5";
    const iconSvg = document.createElement("span");
    iconSvg.className = "shrink-0 text-orange-500";
    iconSvg.innerHTML =
      '<svg class="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z" /></svg>';

    const tieuDe = document.createElement("p");
    tieuDe.className = "min-w-0 flex-1 cursor-pointer truncate font-semibold text-slate-800 hover:text-chu_dao-600";
    if (typeof khiCanMoTab === "function") {
      tieuDe.title = "Bấm để xem Chi tiêu";
      tieuDe.addEventListener("click", () => khiCanMoTab("thong-ke", { mucCon: "chi-tieu" }));
    }
    benTraiDong1.append(iconSvg, tieuDe);

    const soTienEl = document.createElement("span");
    soTienEl.className = "shrink-0 font-bold text-slate-900 tabular-nums";
    dong1.append(benTraiDong1, soTienEl);

    const dong2 = document.createElement("div");
    dong2.className = "mt-1.5 flex items-center justify-between gap-2";
    const phu = document.createElement("span");
    phu.className = "text-[11px] text-slate-500 tabular-nums";

    function capNhatHienThiChiTieu() {
      const info = NHAN_DANH_MUC[danhMucHienTai] || NHAN_DANH_MUC.khac;
      tieuDe.textContent = `${moTaHienTai} · ${info.ten}`;
      phu.textContent = dinhDangNgayChiVN(ngayChiHienTai);
      soTienEl.textContent = dinhDangTienVND(soTienHienTai);
    }
    capNhatHienThiChiTieu();

    the.appendChild(dong1);
    if (!muc.ma) {
      dong2.appendChild(phu);
      the.appendChild(dong2);
      return the;
    }

    const hangNut = document.createElement("div");
    hangNut.className = "flex items-center gap-2";

    const nutSua = document.createElement("button");
    nutSua.type = "button";
    nutSua.className =
      "rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[11px] font-medium text-slate-700 transition hover:bg-slate-100";
    nutSua.textContent = "Sửa";

    const nutXoa = document.createElement("button");
    nutXoa.type = "button";
    nutXoa.className =
      "px-1 py-0.5 text-[11px] font-medium text-rose-500 transition hover:text-rose-600";
    nutXoa.textContent = "Xóa";

    hangNut.append(nutSua, nutXoa);
    if (thoiGianGui) {
      const gioSpan = document.createElement("span");
      gioSpan.className = "text-[10px] text-slate-400 tabular-nums";
      gioSpan.textContent = thoiGianGui;
      hangNut.appendChild(gioSpan);
    }
    dong2.append(phu, hangNut);
    the.appendChild(dong2);

    const formSua = document.createElement("form");
    formSua.className =
      "mt-2 hidden space-y-1.5 rounded-lg border border-slate-200 bg-white p-2";

    const inputMoTa = document.createElement("input");
    inputMoTa.type = "text";
    inputMoTa.required = true;
    inputMoTa.value = moTaHienTai;
    inputMoTa.className =
      "w-full rounded-md border border-slate-200 px-2 py-1 text-[11px] text-slate-800 outline-none";

    const hangTienDm = document.createElement("div");
    hangTienDm.className = "grid grid-cols-2 gap-1.5";
    const inputTien = document.createElement("input");
    inputTien.type = "number";
    inputTien.min = "1000";
    inputTien.step = "1000";
    inputTien.required = true;
    inputTien.value = String(soTienHienTai);
    inputTien.className =
      "w-full rounded-md border border-slate-200 px-2 py-1 text-[11px] text-slate-800 outline-none";

    const selectDm = document.createElement("select");
    selectDm.className =
      "w-full rounded-md border border-slate-200 px-2 py-1 text-[11px] text-slate-800 outline-none";
    Object.entries(NHAN_DANH_MUC).forEach(([maDm, info]) => {
      const opt = document.createElement("option");
      opt.value = maDm;
      opt.textContent = info.ten;
      if (maDm === danhMucHienTai) opt.selected = true;
      selectDm.appendChild(opt);
    });
    hangTienDm.append(inputTien, selectDm);

    const hangLuu = document.createElement("div");
    hangLuu.className = "flex items-center gap-1.5";
    const nutLuu = document.createElement("button");
    nutLuu.type = "submit";
    nutLuu.className =
      "rounded-md bg-chu_dao-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-chu_dao-700";
    nutLuu.textContent = "Lưu";
    const nutDong = document.createElement("button");
    nutDong.type = "button";
    nutDong.className =
      "rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600";
    nutDong.textContent = "Đóng";
    nutDong.addEventListener("click", () => formSua.classList.add("hidden"));
    hangLuu.append(nutLuu, nutDong);

    formSua.append(inputMoTa, hangTienDm, hangLuu);

    nutSua.addEventListener("click", () => {
      formSua.classList.toggle("hidden");
    });

    formSua.addEventListener("submit", async (e) => {
      e.preventDefault();
      nutLuu.disabled = true;
      try {
        const kq = await capNhatChiTieu(muc.ma, {
          mo_ta: inputMoTa.value.trim(),
          so_tien: Number(inputTien.value),
          danh_muc: selectDm.value,
        });
        soTienHienTai = Number(kq.so_tien);
        danhMucHienTai = kq.danh_muc;
        moTaHienTai = kq.mo_ta;
        capNhatHienThiChiTieu();
        formSua.classList.add("hidden");
        if (typeof khiCoCapNhatDuLieu === "function") {
          await khiCoCapNhatDuLieu();
        }
      } catch (loi) {
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      } finally {
        nutLuu.disabled = false;
      }
    });

    nutXoa.addEventListener("click", async () => {
      nutXoa.disabled = true;
      nutSua.disabled = true;
      try {
        await xoaChiTieu(muc.ma);
      } catch (loi) {
        if (!String(loi.message || "").includes("404") && !String(loi.message || "").includes("Không tìm thấy")) {
          nutXoa.disabled = false;
          nutSua.disabled = false;
          if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
          return;
        }
      }
      the.className =
        "mt-2 flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-xs text-slate-400 line-through";
      the.textContent = `Đã xóa khoản chi: ${moTaHienTai} (${dinhDangTienVND(soTienHienTai)})`;
      if (typeof khiCoCapNhatDuLieu === "function") {
        await khiCoCapNhatDuLieu();
      }
    });

    the.append(formSua);
    return the;
  }

  function taoPhanTuTinNhan(tinNhan) {
    const laNguoiDung = tinNhan.vai_tro === "nguoi_dung";
    const ngayTinNhan = _layNgayVN(tinNhan.thoi_gian_tao) || _layNgayVN(new Date().toISOString());

    const khungNgoai = document.createElement("div");
    khungNgoai.className = `hieu-ung-tin-nhan flex ${laNguoiDung ? "justify-end" : "justify-start"}`;
    khungNgoai.dataset.ngay = ngayTinNhan;

    const bongChat = document.createElement("div");
    bongChat.className = laNguoiDung
      ? "max-w-[82%] rounded-2xl rounded-br-sm bg-chu_dao-600 px-3.5 py-2.5 text-sm text-white shadow-sm"
      : "max-w-[88%] rounded-2xl rounded-bl-sm border border-chu_dao-100 bg-white px-3.5 py-2.5 text-sm text-slate-800 shadow-sm";

    if (!laNguoiDung) {
      const nhanTen = document.createElement("div");
      nhanTen.className = "mb-1 text-[11px] font-bold text-chu_dao-600";
      nhanTen.textContent = "Vợ yêu";
      bongChat.appendChild(nhanTen);
    }

    const doanNoiDung = document.createElement("p");
    doanNoiDung.className = "whitespace-pre-wrap break-words leading-relaxed";
    doanNoiDung.textContent = tinNhan.noi_dung;
    bongChat.appendChild(doanNoiDung);

    const thoiGian = dinhDangGioVN(tinNhan.thoi_gian_tao);
    const thoiGianDayDu = _dinhDangNgayGioDayDuVN(tinNhan.thoi_gian_tao);
    const dsKem = !laNguoiDung && Array.isArray(tinNhan.du_lieu_kem) ? tinNhan.du_lieu_kem : [];
    const ketThucBangChiTieu = dsKem.length > 0 && dsKem[dsKem.length - 1]?.loai === "chi_tieu";

    dsKem.forEach((muc, idx) => {
      const laTheCuoi = idx === dsKem.length - 1;
      const card = taoTheActionCard(muc, laTheCuoi ? thoiGian : "");
      if (card) bongChat.appendChild(card);
    });

    if (thoiGian && !ketThucBangChiTieu) {
      const nhanGio = document.createElement("div");
      nhanGio.className = `mt-1 cursor-pointer select-none text-right text-[10px] tabular-nums ${
        laNguoiDung ? "text-chu_dao-100" : "text-slate-400"
      }`;
      nhanGio.textContent = thoiGian;
      if (thoiGianDayDu) {
        nhanGio.title = thoiGianDayDu;
        nhanGio.addEventListener("click", () => {
          nhanGio.textContent = nhanGio.textContent === thoiGian ? thoiGianDayDu : thoiGian;
        });
      }
      bongChat.appendChild(nhanGio);
    }

    khungNgoai.appendChild(bongChat);
    return khungNgoai;
  }

  function cuonXuongCuoi() {
    danhSachEl.scrollTop = danhSachEl.scrollHeight;
  }

  function themTinNhanVaoKhung(tinNhan) {
    const ngayMoi = _layNgayVN(tinNhan.thoi_gian_tao) || _layNgayVN(new Date().toISOString());
    const cacPhanTuCoNgay = danhSachEl.querySelectorAll("[data-ngay]");
    const ngayCuoi = cacPhanTuCoNgay.length
      ? cacPhanTuCoNgay[cacPhanTuCoNgay.length - 1].dataset.ngay
      : "";
    if (ngayMoi && ngayMoi !== ngayCuoi) {
      danhSachEl.appendChild(_taoVachChiaNgay(ngayMoi));
    }
    const phanTu = taoPhanTuTinNhan(tinNhan);
    danhSachEl.appendChild(phanTu);
    return phanTu;
  }

  function hienThiLoiChaoNeuTrong() {
    if (danhSachEl.children.length > 0) return;
    themTinNhanVaoKhung({
      vai_tro: "tro_ly",
      noi_dung:
        "Chào anh yêu! Em là Vợ yêu — trợ lý nhắc nhở & theo dõi thói quen hằng ngày của anh. Anh cứ nhắn, nói hoặc gửi ảnh thời khóa biểu cho em nhé!",
      thoi_gian_tao: new Date().toISOString(),
    });
  }

  let chuKyCu = "";

  async function taiLichSu() {
    const ds = await layLichSuTinNhan(100);
    const chuKyMoi = `${ds.length}:${ds.length ? ds[ds.length - 1].ma : 0}`;
    if (chuKyMoi === chuKyCu && danhSachEl.children.length > 0) {
      return ds;
    }
    const daCoLichSuTruoc = chuKyCu !== "";
    chuKyCu = chuKyMoi;

    danhSachEl.innerHTML = "";
    let ngayDangHienThi = "";
    ds.forEach((tn) => {
      const ngayTn = _layNgayVN(tn.thoi_gian_tao);
      if (ngayTn && ngayTn !== ngayDangHienThi) {
        danhSachEl.appendChild(_taoVachChiaNgay(ngayTn));
        ngayDangHienThi = ngayTn;
      }
      danhSachEl.appendChild(taoPhanTuTinNhan(tn));
    });
    hienThiLoiChaoNeuTrong();
    cuonXuongCuoi();
    if (daCoLichSuTruoc && ds.length > 0) {
      window.dispatchEvent(new CustomEvent("vo-yeu-tin-nhan-moi", { detail: ds[ds.length - 1] }));
    }
    return ds;
  }

  async function xuLyGui(noiDung) {
    const sach = noiDung.trim();
    const anhKem = anhDangCho;
    if (!sach && !anhKem) return;

    if (giongNoi) giongNoi.dungKhiGui();
    inputEl.value = "";
    inputEl.style.height = "auto";
    datAnhDangCho(null);
    nutGuiEl.disabled = true;

    const vanBanHienTam = anhKem
      ? (sach ? `[Đã gửi kèm 1 hình ảnh]\n${sach}` : "[Đã gửi 1 hình ảnh để phân tích]")
      : sach;

    const tinTam = themTinNhanVaoKhung({
      vai_tro: "nguoi_dung",
      noi_dung: vanBanHienTam,
      thoi_gian_tao: new Date().toISOString(),
    });
    cuonXuongCuoi();
    dangTraLoiEl.classList.remove("hidden");

    try {
      const ketQua = await guiTinNhanTroChuyen(sach, anhKem);
      await taiLichSu();
      if (ketQua.cap_nhat_du_lieu && typeof khiCoCapNhatDuLieu === "function") {
        await khiCoCapNhatDuLieu(ketQua.tin_nhan_tro_ly?.du_lieu_kem || []);
      }
    } catch (loi) {
      tinTam.remove();
      inputEl.value = sach;
      if (anhKem) datAnhDangCho(anhKem);
      if (typeof khiCoLoi === "function") {
        khiCoLoi(loi.message);
      }
    } finally {
      dangTraLoiEl.classList.add("hidden");
      nutGuiEl.disabled = false;
      inputEl.focus();
    }
  }

  formEl.addEventListener("submit", async (e) => {
    e.preventDefault();
    await xuLyGui(inputEl.value);
  });

  inputEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      formEl.requestSubmit();
    }
  });

  inputEl.addEventListener("input", () => {
    inputEl.style.height = "auto";
    inputEl.style.height = `${Math.min(inputEl.scrollHeight, 112)}px`;
  });

  cacNutGoiY.forEach((nut) => {
    nut.addEventListener("click", () => {
      inputEl.value = nut.dataset.goiY || "";
      inputEl.focus();
    });
  });

  return { taiLichSu, dienGoiY };
}
