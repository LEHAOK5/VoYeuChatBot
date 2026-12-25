/* Bộ điều phối chính của PWA Vợ yêu: chuyển tab, tải dữ liệu & thao tác nhắc nhở/thói quen */

import {
  batDauReoChuong,
  dangBatAmThanh,
  datBatAmThanh,
  datKieuChuong,
  dungReoChuong,
  khoiTaoMoKhoaAmThanh,
  layKieuChuong,
  phatThuKieuChuong,
  phatTiengTing,
  rungDienThoai,
} from "./chuong_bao.js";
import { khoiTaoBongBongChat } from "./bong_bong_chat.js";
import { khoiTaoBottomSheet } from "./bottom_sheet.js";
import { khoiTaoDangKyThongBao } from "./dang_ky_thong_bao.js";
import { khoiTaoDarkMode } from "./giao_dien_toi.js";
import { khoiTaoHuongDanNhanh } from "./huong_dan_nhanh.js";
import {
  capNhatNhacNho,
  dangNhapTaiKhoan,
  dangXuat,
  dangXuatTatCa,
  ghiNhanThoiQuen,
  kiemTraSucKhoe,
  layDanhSachNhacNho,
  layDanhSachThoiQuen,
  layTrangThaiXacThuc,
  taoNhacNho,
  taoThoiQuen,
  xoaNhacNho,
  xoaThoiQuen,
} from "./giao_tiep_api.js";
import { khoiTaoKeHoachUI } from "./ke_hoach_ui.js";
import { khoiTaoKhungChat } from "./khung_chat.js";
import { khoiTaoThoiTietUI } from "./thoi_tiet_ui.js";
import { khoiTaoThongKeUI } from "./thong_ke_ui.js";
import { taoTrangThaiTrongCoHanhDong } from "./trang_thai_trong.js";

const NHAN_LAP = {
  khong: "Một lần",
  hang_ngay: "Hằng ngày",
  hang_tuan: "Hằng tuần",
  hang_thang: "Hằng tháng",
};

const NHAN_TRANG_THAI = {
  cho_nhac: "Chờ nhắc",
  da_gui: "Đã gửi",
  da_xong: "Đã xong",
  hoan: "Đang hoãn",
};

function layGioMacDinhDatetimeLocal() {
  const thoiGian = new Date(Date.now() + 30 * 60 * 1000);
  const nam = thoiGian.getFullYear();
  const thang = String(thoiGian.getMonth() + 1).padStart(2, "0");
  const ngay = String(thoiGian.getDate()).padStart(2, "0");
  const gio = String(thoiGian.getHours()).padStart(2, "0");
  const phut = String(thoiGian.getMinutes()).padStart(2, "0");
  return `${nam}-${thang}-${ngay}T${gio}:${phut}`;
}

function dinhDangNgayGioVN(isoString) {
  try {
    return new Date(isoString).toLocaleString("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      timeZone: "Asia/Ho_Chi_Minh",
    });
  } catch (_) {
    return isoString;
  }
}

function sangDatetimeLocalVN(isoString) {
  try {
    const d = isoString ? new Date(isoString) : new Date(Date.now() + 30 * 60 * 1000);
    if (Number.isNaN(d.getTime())) return layGioMacDinhDatetimeLocal();
    const parts = new Intl.DateTimeFormat("en-CA", {
      timeZone: "Asia/Ho_Chi_Minh",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    }).formatToParts(d);
    const lay = (loai) => parts.find((p) => p.type === loai)?.value || "";
    return `${lay("year")}-${lay("month")}-${lay("day")}T${lay("hour")}:${lay("minute")}`;
  } catch (_) {
    return layGioMacDinhDatetimeLocal();
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  khoiTaoDarkMode();

  const thanhTrangThai = document.getElementById("thanh-thong-bao-trang-thai");
  const cacNutTab = document.querySelectorAll(".nut-tab");
  const cacSectionTab = {
    "tro-chuyen": document.getElementById("tab-tro-chuyen"),
    "nhac-nho": document.getElementById("tab-nhac-nho"),
    "thoi-quen": document.getElementById("tab-thoi-quen"),
    "ke-hoach": document.getElementById("tab-ke-hoach"),
    "thong-ke": document.getElementById("tab-thong-ke"),
  };
  const cacNutCotPhai = document.querySelectorAll(".nut-cot-phai");
  const khungNhacVaThoiQuen = document.getElementById("khung-nhac-va-thoi-quen");
  const tabKeHoachEl = document.getElementById("tab-ke-hoach");
  const tabThongKeEl = document.getElementById("tab-thong-ke");

  let boLocNhacNhoHienTai = "cho_nhac";
  let henGioAnTrangThai = null;
  let tabMobileHienTai = "tro-chuyen";
  let cotPhaiHienTai = "nhac-thoi-quen";
  let thongKeCanLamMoi = true;
  let soThaoTacDangGui = 0;

  let danhSachNhacNhoCache = [];
  let danhSachThoiQuenCache = [];
  let quanLyThongBao = null;
  let bongBongChat = null;

  const bottomSheet = khoiTaoBottomSheet();
  const nutFabThem = document.getElementById("nut-fab-them");
  const toastDieuHuongEl = document.getElementById("toast-dieu-huong");
  const toastTextEl = document.getElementById("toast-dieu-huong-text");
  const toastNutEl = document.getElementById("toast-dieu-huong-nut");
  let henGioAnToast = null;

  const todayStripNoiDungEl = document.getElementById("today-strip-noi-dung");
  const nutThuGonStripEl = document.getElementById("nut-thu-gon-today-strip");
  const pillThoiTietEl = document.getElementById("pill-thoi-tiet");
  const pillThoiTietTextEl = document.getElementById("pill-thoi-tiet-text");
  const pillNhacNhoEl = document.getElementById("pill-nhac-nho");
  const pillNhacNhoTextEl = document.getElementById("pill-nhac-nho-text");
  const pillKeHoachEl = document.getElementById("pill-ke-hoach");
  const pillKeHoachTextEl = document.getElementById("pill-ke-hoach-text");
  const pillChiTieuEl = document.getElementById("pill-chi-tieu");
  const pillChiTieuTextEl = document.getElementById("pill-chi-tieu-text");

  const popoverThoiTietEl = document.getElementById("popover-thoi-tiet");
  const popoverThoiTietTextEl = document.getElementById("popover-thoi-tiet-text");
  const popoverDoiViTriEl = document.getElementById("popover-doi-vi-tri");
  const popoverHoiThoiTietEl = document.getElementById("popover-hoi-thoi-tiet");

  const tqTienDoSoEl = document.getElementById("tq-tien-do-so");
  const tqThanhTienDoEl = document.getElementById("tq-thanh-tien-do");

  const badgeNavNhacNhoEl = document.getElementById("badge-nav-nhac-nho");
  const badgeNavThoiQuenEl = document.getElementById("badge-nav-thoi-quen");
  const badgeNavKeHoachEl = document.getElementById("badge-nav-ke-hoach");
  const badgeDeskNhacThoiQuenEl = document.getElementById("badge-desk-nhac-thoi-quen");
  const badgeDeskKeHoachEl = document.getElementById("badge-desk-ke-hoach");

  let thongKeKeHoachHomNay = { xong: 0, tong: 0 };
  let keHoachDangXemCoDuLieu = true;
  let chiTieuHomNayCache = 0;
  let chiTieuCoGiaoDich = true;

  function dinhDangTienGon(soTien) {
    const so = Number(soTien || 0);
    if (so >= 1_000_000) {
      const tr = so / 1_000_000;
      return `${Number.isInteger(tr) ? tr : tr.toFixed(1).replace(".", "tr").replace(/\.0$/, "")}tr`.replace("trtr", "tr");
    }
    if (so >= 1_000) {
      return `${Math.round(so / 1_000)}k`;
    }
    return `${so}đ`;
  }

  function datBadgeSo(el, so) {
    if (!el) return;
    const giaTri = Number(so || 0);
    el.textContent = giaTri > 99 ? "99+" : String(giaTri);
    el.classList.toggle("hidden", giaTri <= 0);
  }

  function capNhatTodayStripVaBadge() {
    const soNhacCho = danhSachNhacNhoCache.filter(
      (n) => n.trang_thai === "cho_nhac" || n.trang_thai === "hoan"
    ).length;
    const soThoiQuenChuaXong = danhSachThoiQuenCache.filter(
      (t) => !t.da_hoan_thanh_hom_nay
    ).length;
    const soKeHoachChuaXong = Math.max(
      0,
      Number(thongKeKeHoachHomNay.tong || 0) - Number(thongKeKeHoachHomNay.xong || 0)
    );

    if (pillNhacNhoTextEl) pillNhacNhoTextEl.textContent = `${soNhacCho}`;
    if (pillKeHoachTextEl) {
      pillKeHoachTextEl.textContent = `${thongKeKeHoachHomNay.xong}/${thongKeKeHoachHomNay.tong}`;
    }
    if (pillChiTieuTextEl) {
      pillChiTieuTextEl.textContent = `${dinhDangTienGon(chiTieuHomNayCache)}`;
    }

    datBadgeSo(badgeNavNhacNhoEl, soNhacCho);
    datBadgeSo(badgeNavThoiQuenEl, soThoiQuenChuaXong);
    datBadgeSo(badgeNavKeHoachEl, soKeHoachChuaXong);
    datBadgeSo(badgeDeskNhacThoiQuenEl, soNhacCho + soThoiQuenChuaXong);
    datBadgeSo(badgeDeskKeHoachEl, soKeHoachChuaXong);
  }

  function hienToastDieuHuong(thongDiep, tabDich = null, mucCon = null) {
    if (!toastDieuHuongEl || !toastTextEl) return;
    toastTextEl.textContent = thongDiep;
    if (toastNutEl) {
      if (tabDich) {
        toastNutEl.classList.remove("hidden");
        toastNutEl.onclick = () => {
          toastDieuHuongEl.classList.add("hidden");
          toastDieuHuongEl.classList.remove("flex");
          moTabTheoTen(tabDich, { mucCon });
        };
      } else {
        toastNutEl.classList.add("hidden");
        toastNutEl.onclick = null;
      }
    }
    toastDieuHuongEl.classList.remove("hidden");
    toastDieuHuongEl.classList.add("flex");
    if (henGioAnToast) clearTimeout(henGioAnToast);
    henGioAnToast = setTimeout(() => {
      toastDieuHuongEl.classList.add("hidden");
      toastDieuHuongEl.classList.remove("flex");
    }, 3500);
  }

  function capNhatFabThem() {
    if (!nutFabThem) return;
    let loaiSheet = null;
    if (tabMobileHienTai === "nhac-nho" && danhSachNhacNhoCache.length > 0) {
      loaiSheet = "nhac-nho";
    } else if (tabMobileHienTai === "thoi-quen" && danhSachThoiQuenCache.length > 0) {
      loaiSheet = "thoi-quen";
    } else if (tabMobileHienTai === "ke-hoach" && keHoachDangXemCoDuLieu) {
      loaiSheet = "ke-hoach";
    } else if (
      tabMobileHienTai === "thong-ke" &&
      thongKeUI &&
      thongKeUI.layMucDangChon() === "chi-tieu" &&
      chiTieuCoGiaoDich
    ) {
      loaiSheet = "chi-tieu";
    }
    nutFabThem.classList.toggle("hidden", !loaiSheet);
    nutFabThem.classList.toggle("inline-flex", Boolean(loaiSheet));
    nutFabThem.dataset.sheet = loaiSheet || "";
  }

  if (nutFabThem) {
    nutFabThem.addEventListener("click", () => {
      const loai = nutFabThem.dataset.sheet;
      if (loai) bottomSheet.moBottomSheet(loai);
    });
  }

  document.querySelectorAll("[data-mo-sheet]").forEach((nut) => {
    nut.addEventListener("click", () => {
      const loai = nut.dataset.moSheet;
      if (loai) bottomSheet.moBottomSheet(loai);
    });
  });

  if (nutThuGonStripEl && todayStripNoiDungEl) {
    const capNhatThuGonStrip = (thuGon) => {
      todayStripNoiDungEl.classList.toggle("hidden", thuGon);
      nutThuGonStripEl.textContent = thuGon ? "▼ Tóm tắt" : "▲";
    };
    let dangThuGon = false;
    try {
      dangThuGon = localStorage.getItem("vo_yeu_thu_gon_today_strip") === "1";
    } catch (_) {
      dangThuGon = false;
    }
    capNhatThuGonStrip(dangThuGon);
    nutThuGonStripEl.addEventListener("click", () => {
      dangThuGon = !dangThuGon;
      capNhatThuGonStrip(dangThuGon);
      try {
        localStorage.setItem("vo_yeu_thu_gon_today_strip", dangThuGon ? "1" : "0");
      } catch (_) {
        // Bỏ qua
      }
    });
  }

  if (pillThoiTietEl) {
    pillThoiTietEl.addEventListener("click", (e) => {
      e.stopPropagation();
      if (popoverThoiTietEl) {
        popoverThoiTietEl.classList.toggle("hidden");
      }
    });
  }
  if (popoverDoiViTriEl) {
    popoverDoiViTriEl.addEventListener("click", () => {
      if (popoverThoiTietEl) popoverThoiTietEl.classList.add("hidden");
      moHopThoaiCaiDat();
      const khungViTri = document.getElementById("cd-khung-chinh-vi-tri");
      const nutMoRong = document.getElementById("cd-mo-rong-vi-tri");
      if (khungViTri) khungViTri.classList.remove("hidden");
      if (nutMoRong) nutMoRong.textContent = "Thu gọn";
    });
  }
  if (popoverHoiThoiTietEl) {
    popoverHoiThoiTietEl.addEventListener("click", () => {
      if (popoverThoiTietEl) popoverThoiTietEl.classList.add("hidden");
      moTabTheoTen("tro-chuyen");
      if (khungChat) khungChat.dienGoiY("Thời tiết hôm nay thế nào em?", true);
    });
  }
  document.addEventListener("click", (e) => {
    if (
      popoverThoiTietEl &&
      !popoverThoiTietEl.classList.contains("hidden") &&
      !popoverThoiTietEl.contains(e.target) &&
      pillThoiTietEl &&
      !pillThoiTietEl.contains(e.target)
    ) {
      popoverThoiTietEl.classList.add("hidden");
    }
  });
  if (pillNhacNhoEl) pillNhacNhoEl.addEventListener("click", () => moTabTheoTen("nhac-nho"));
  if (pillKeHoachEl) pillKeHoachEl.addEventListener("click", () => moTabTheoTen("ke-hoach"));
  if (pillChiTieuEl) {
    pillChiTieuEl.addEventListener("click", () =>
      moTabTheoTen("thong-ke", { mucCon: "chi-tieu" })
    );
  }

  function dangHienTabThongKe() {
    return window.innerWidth >= 1024
      ? cotPhaiHienTai === "thong-ke"
      : tabMobileHienTai === "thong-ke";
  }

  async function lamMoiThongKeNeuCan(batBuoc = false) {
    if (!thongKeUI) return;
    if (batBuoc || dangHienTabThongKe()) {
      thongKeCanLamMoi = false;
      await thongKeUI.taiThongKe();
    } else {
      thongKeCanLamMoi = true;
    }
  }

  function hienThongBao(noiDung) {
    thanhTrangThai.textContent = noiDung;
    thanhTrangThai.classList.remove("hidden");
    if (henGioAnTrangThai) clearTimeout(henGioAnTrangThai);
    henGioAnTrangThai = setTimeout(() => {
      thanhTrangThai.classList.add("hidden");
    }, 5000);
  }

  function chuyenCotPhaiDesktop(cheDo, tuyChon = {}) {
    cotPhaiHienTai = cheDo;
    const dangXemKeHoach = cheDo === "ke-hoach";
    const dangXemThongKe = cheDo === "thong-ke";
    if (khungNhacVaThoiQuen) {
      khungNhacVaThoiQuen.classList.toggle("lg-an-khung", dangXemKeHoach || dangXemThongKe);
    }
    if (tabKeHoachEl) {
      tabKeHoachEl.classList.toggle("lg-an-khung", !dangXemKeHoach);
    }
    if (tabThongKeEl) {
      tabThongKeEl.classList.toggle("lg-an-khung", !dangXemThongKe);
    }
    cacNutCotPhai.forEach((nut) => {
      const chon = nut.dataset.cotPhai === cheDo;
      nut.className = chon
        ? "nut-cot-phai inline-flex items-center gap-1.5 rounded-xl bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white transition"
        : "nut-cot-phai inline-flex items-center gap-1.5 rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-200";
    });
    if (dangXemKeHoach && keHoachUI) {
      keHoachUI.taiKeHoach();
    }
    if (dangXemThongKe) {
      if (tuyChon.mucCon && thongKeUI) {
        void thongKeUI.chuyenMucCon(tuyChon.mucCon);
      } else {
        lamMoiThongKeNeuCan(true);
      }
    }
  }

  function chuyenTab(tenTab, tuyChon = {}) {
    tabMobileHienTai = tenTab;
    Object.entries(cacSectionTab).forEach(([ten, el]) => {
      if (el) el.classList.toggle("tab-an-mobile", ten !== tenTab);
    });
    cacNutTab.forEach((nut) => {
      const dangChon = nut.dataset.tab === tenTab;
      nut.classList.toggle("text-chu_dao-600", dangChon);
      nut.classList.toggle("font-semibold", dangChon);
      nut.classList.toggle("text-slate-500", !dangChon);
      nut.classList.toggle("font-medium", !dangChon);
    });
    if (tenTab === "ke-hoach" && keHoachUI) {
      keHoachUI.taiKeHoach();
    }
    if (tenTab === "thong-ke") {
      if (tuyChon.mucCon && thongKeUI) {
        void thongKeUI.chuyenMucCon(tuyChon.mucCon);
      } else {
        lamMoiThongKeNeuCan(true);
      }
    }
    capNhatFabThem();
    if (bongBongChat) {
      bongBongChat.capNhatTrangThai({ tabHienTai: tenTab });
    }
  }

  cacNutTab.forEach((nut) => {
    nut.addEventListener("click", () => chuyenTab(nut.dataset.tab));
  });

  cacNutCotPhai.forEach((nut) => {
    nut.addEventListener("click", () => chuyenCotPhaiDesktop(nut.dataset.cotPhai));
  });

  const nhoVoYeuTrongChat = (cauMau) => {
    moTabTheoTen("tro-chuyen");
    if (khungChat) khungChat.dienGoiY(cauMau, false);
  };

  const keHoachUI = khoiTaoKeHoachUI({
    khiCoLoi: hienThongBao,
    khiCanThongBao: hienThongBao,
    khiMoSheet: (loai) => bottomSheet.moBottomSheet(loai),
    khiNhoVoYeu: nhoVoYeuTrongChat,
    khiCapNhatKeHoach: (duLieu, tuTaoMoi) => {
      keHoachDangXemCoDuLieu = Boolean(duLieu?.danh_sach?.length);
      if (duLieu && duLieu.loai_ke_hoach === "ngay" && duLieu.tien_do) {
        thongKeKeHoachHomNay = {
          xong: Number(duLieu.tien_do.da_hoan_thanh || 0),
          tong: Number(duLieu.tien_do.tong_so || 0),
        };
        capNhatTodayStripVaBadge();
      }
      capNhatFabThem();
      if (tuTaoMoi) {
        bottomSheet.dongBottomSheet();
        hienToastDieuHuong("Đã thêm mục tiêu kế hoạch", "ke-hoach");
      }
    },
  });
  const thongKeUI = khoiTaoThongKeUI({
    khiCoLoi: hienThongBao,
    khiMoSheet: (loai) => bottomSheet.moBottomSheet(loai),
    khiNhoVoYeu: nhoVoYeuTrongChat,
    khiCapNhatChiTieu: (duLieu, tuTaoMoi) => {
      chiTieuCoGiaoDich = Boolean(duLieu?.giao_dich_gan_day?.length);
      if (duLieu && typeof duLieu.tong_hom_nay === "number") {
        chiTieuHomNayCache = duLieu.tong_hom_nay;
        capNhatTodayStripVaBadge();
      }
      capNhatFabThem();
      if (tuTaoMoi) {
        bottomSheet.dongBottomSheet();
        hienToastDieuHuong("Đã lưu khoản chi tiêu", "thong-ke", "chi-tieu");
      }
    },
    khiChuyenMucCon: () => capNhatFabThem(),
  });

  // Render danh sách nhắc nhở (Optimistic UI, dùng textContent tránh XSS)
  const dsNhacNhoEl = document.getElementById("danh-sach-nhac-nho");
  const inputThoiGianNhac = document.getElementById("nhap-thoi-gian-nhac");
  inputThoiGianNhac.value = layGioMacDinhDatetimeLocal();

  function sapXepNhacNhoCache() {
    danhSachNhacNhoCache.sort((a, b) => {
      const xA = a.trang_thai === "da_xong" ? 1 : 0;
      const xB = b.trang_thai === "da_xong" ? 1 : 0;
      if (xA !== xB) return xA - xB;
      const tA = new Date(a.thoi_gian_nhac).getTime() || 0;
      const tB = new Date(b.thoi_gian_nhac).getTime() || 0;
      if (tA !== tB) return tA - tB;
      return Number(a.ma || 0) - Number(b.ma || 0);
    });
  }

  function veDanhSachNhacNho() {
    sapXepNhacNhoCache();
    dsNhacNhoEl.innerHTML = "";

    if (danhSachNhacNhoCache.length === 0) {
      dsNhacNhoEl.appendChild(
        taoTrangThaiTrongCoHanhDong({
          bieuTuong: "⏰",
          moTa: "Chưa có nhắc nhở nào trong mục này. Đặt báo giờ để Vợ yêu nhắc anh đúng lúc nhé!",
          nhanThem: "+ Thêm mục đầu tiên",
          khiBamThem: () => bottomSheet.moBottomSheet("nhac-nho"),
          khiNhoVoYeu: () => nhoVoYeuTrongChat("15 phút nữa nhắc anh uống nước"),
        })
      );
      capNhatTodayStripVaBadge();
      capNhatFabThem();
      return;
    }
    capNhatTodayStripVaBadge();
    capNhatFabThem();

    danhSachNhacNhoCache.forEach((nn) => {
      const the = document.createElement("div");
      the.className =
        "rounded-2xl border border-chu_dao-100 bg-white p-3.5 shadow-sm transition hover:border-chu_dao-200";

      const hangTren = document.createElement("div");
      hangTren.className = "flex items-start justify-between gap-2";

      const tieuDe = document.createElement("p");
      tieuDe.className = `text-sm font-semibold ${
        nn.trang_thai === "da_xong" ? "text-slate-400 line-through" : "text-slate-800"
      }`;
      tieuDe.textContent = nn.cong_viec;

      const nhanTrangThai = document.createElement("span");
      nhanTrangThai.className =
        nn.trang_thai === "da_xong"
          ? "shrink-0 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700"
          : "shrink-0 rounded-full bg-chu_dao-50 px-2 py-0.5 text-[11px] font-medium text-chu_dao-700";
      nhanTrangThai.textContent = NHAN_TRANG_THAI[nn.trang_thai] || nn.trang_thai;

      hangTren.append(tieuDe, nhanTrangThai);

      const thongTin = document.createElement("div");
      thongTin.className = "mt-1.5 flex flex-wrap items-center gap-2 text-xs text-slate-500";
      const gioText = document.createElement("span");
      gioText.textContent = `Lúc: ${dinhDangNgayGioVN(nn.thoi_gian_nhac)}`;
      const lapText = document.createElement("span");
      lapText.className = "rounded-md bg-slate-100 px-1.5 py-0.5 text-[11px]";
      lapText.textContent = NHAN_LAP[nn.quy_tac_lap] || nn.quy_tac_lap;
      thongTin.append(gioText, lapText);

      const hangNut = document.createElement("div");
      hangNut.className = "mt-3 flex flex-wrap gap-2";

      async function thaoTacNhacNhoLacQuan(capNhatCucBo, goiMayChu) {
        const banLuu = danhSachNhacNhoCache.map((x) => ({ ...x }));
        capNhatCucBo();
        veDanhSachNhacNho();
        soThaoTacDangGui += 1;
        try {
          const ketQua = await goiMayChu();
          if (ketQua && typeof ketQua === "object" && "ma" in ketQua) {
            const idx = danhSachNhacNhoCache.findIndex((x) => x.ma === ketQua.ma);
            if (idx !== -1) {
              if (!boLocNhacNhoHienTai || ketQua.trang_thai === boLocNhacNhoHienTai) {
                danhSachNhacNhoCache[idx] = ketQua;
              } else {
                danhSachNhacNhoCache.splice(idx, 1);
              }
              veDanhSachNhacNho();
            }
          }
        } catch (e) {
          danhSachNhacNhoCache = banLuu;
          veDanhSachNhacNho();
          hienThongBao(e.message);
        } finally {
          soThaoTacDangGui = Math.max(0, soThaoTacDangGui - 1);
        }
      }

      if (nn.trang_thai !== "da_xong") {
        const nutXong = document.createElement("button");
        nutXong.type = "button";
        nutXong.className =
          "rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-700";
        nutXong.textContent = "Đã xong";
        nutXong.addEventListener("click", () => {
          thaoTacNhacNhoLacQuan(
            () => {
              const idx = danhSachNhacNhoCache.findIndex((x) => x.ma === nn.ma);
              if (idx === -1) return;
              if (boLocNhacNhoHienTai && boLocNhacNhoHienTai !== "da_xong") {
                danhSachNhacNhoCache.splice(idx, 1);
              } else {
                danhSachNhacNhoCache[idx].trang_thai = "da_xong";
              }
            },
            () => capNhatNhacNho(nn.ma, "da_xong")
          );
        });

        const nutHoan = document.createElement("button");
        nutHoan.type = "button";
        nutHoan.className =
          "rounded-xl border border-chu_dao-200 bg-chu_dao-50 px-3 py-1.5 text-xs font-semibold text-chu_dao-700 transition hover:bg-chu_dao-100";
        nutHoan.textContent = "Hoãn 15 phút";
        nutHoan.addEventListener("click", () => {
          danhSachDaBao.delete(nn.ma);
          thaoTacNhacNhoLacQuan(
            () => {
              const idx = danhSachNhacNhoCache.findIndex((x) => x.ma === nn.ma);
              if (idx === -1) return;
              const mocGoc = Math.max(
                new Date(danhSachNhacNhoCache[idx].thoi_gian_nhac).getTime() || Date.now(),
                Date.now()
              );
              danhSachNhacNhoCache[idx].thoi_gian_nhac = new Date(
                mocGoc + 15 * 60 * 1000
              ).toISOString();
              danhSachNhacNhoCache[idx].trang_thai = "cho_nhac";
            },
            () => capNhatNhacNho(nn.ma, "hoan", 15)
          );
        });

        hangNut.append(nutXong, nutHoan);
      }

      const nutSuaGio = document.createElement("button");
      nutSuaGio.type = "button";
      nutSuaGio.className =
        "rounded-xl border border-chu_dao-200 bg-white px-3 py-1.5 text-xs font-medium text-chu_dao-600 transition hover:bg-chu_dao-50";
      nutSuaGio.textContent = "Sửa giờ";

      const khungSua = document.createElement("form");
      khungSua.className =
        "mt-2.5 hidden space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-2.5";

      const nhapTenSua = document.createElement("input");
      nhapTenSua.type = "text";
      nhapTenSua.required = true;
      nhapTenSua.maxLength = 240;
      nhapTenSua.value = nn.cong_viec || "";
      nhapTenSua.placeholder = "Nội dung nhắc nhở...";
      nhapTenSua.className =
        "w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-800 outline-none focus:border-chu_dao-500";

      const nhapGioSua = document.createElement("input");
      nhapGioSua.type = "datetime-local";
      nhapGioSua.required = true;
      nhapGioSua.value = sangDatetimeLocalVN(nn.thoi_gian_nhac);
      nhapGioSua.className =
        "w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 outline-none focus:border-chu_dao-500";

      const hangNutSua = document.createElement("div");
      hangNutSua.className = "flex items-center gap-2";

      const nutLuuSua = document.createElement("button");
      nutLuuSua.type = "submit";
      nutLuuSua.className =
        "rounded-lg bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-chu_dao-700";
      nutLuuSua.textContent = "Lưu";

      const nutHuySua = document.createElement("button");
      nutHuySua.type = "button";
      nutHuySua.className =
        "rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100";
      nutHuySua.textContent = "Hủy";

      hangNutSua.append(nutLuuSua, nutHuySua);
      khungSua.append(nhapTenSua, nhapGioSua, hangNutSua);

      nutSuaGio.addEventListener("click", () => {
        const seMo = khungSua.classList.contains("hidden");
        khungSua.classList.toggle("hidden", !seMo);
        if (seMo) {
          nhapTenSua.value = nn.cong_viec || "";
          nhapGioSua.value = sangDatetimeLocalVN(nn.thoi_gian_nhac);
          nhapGioSua.focus();
        }
      });

      nutHuySua.addEventListener("click", () => {
        khungSua.classList.add("hidden");
      });

      khungSua.addEventListener("submit", (e) => {
        e.preventDefault();
        const tenMoi = nhapTenSua.value.trim();
        const giaTriGio = nhapGioSua.value.trim();
        if (!tenMoi || !giaTriGio) {
          hienThongBao("Vui lòng nhập đầy đủ nội dung và thời gian nhắc nhở.");
          return;
        }
        const gioSach = giaTriGio.length === 16 ? `${giaTriGio}:00` : giaTriGio;
        const thoiGianIsoMoi = `${gioSach}+07:00`;
        if (Number.isNaN(new Date(thoiGianIsoMoi).getTime())) {
          hienThongBao("Thời gian nhắc nhở chưa hợp lệ.");
          return;
        }

        khungSua.classList.add("hidden");
        thaoTacNhacNhoLacQuan(
          () => {
            danhSachNhacNhoCache = danhSachNhacNhoCache.map((x) =>
              x.ma === nn.ma
                ? {
                    ...x,
                    cong_viec: tenMoi,
                    thoi_gian_nhac: thoiGianIsoMoi,
                    trang_thai: "cho_nhac",
                  }
                : x
            );
          },
          async () => {
            danhSachDaBao.delete(nn.ma);
            await capNhatNhacNho(nn.ma, "sua_gio", 15, {
              thoi_gian_nhac_moi: thoiGianIsoMoi,
              cong_viec_moi: tenMoi,
            });
            hienThongBao(`Đã cập nhật giờ nhắc "${tenMoi}".`);
          }
        );
      });

      const nutXoa = document.createElement("button");
      nutXoa.type = "button";
      nutXoa.className =
        "rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100";
      nutXoa.textContent = "Xóa";
      nutXoa.addEventListener("click", () => {
        thaoTacNhacNhoLacQuan(
          () => {
            danhSachNhacNhoCache = danhSachNhacNhoCache.filter((x) => x.ma !== nn.ma);
          },
          () => xoaNhacNho(nn.ma)
        );
      });

      hangNut.append(nutSuaGio, nutXoa);
      the.append(hangTren, thongTin, hangNut, khungSua);
      dsNhacNhoEl.appendChild(the);
    });
  }

  async function taiNhacNho() {
    const boLocLucGoi = boLocNhacNhoHienTai;
    const danhSach = await layDanhSachNhacNho(boLocLucGoi);
    if (boLocLucGoi !== boLocNhacNhoHienTai || soThaoTacDangGui > 0) return;
    danhSachNhacNhoCache = danhSach;
    veDanhSachNhacNho();
    if (quanLyThongBao && (!boLocLucGoi || boLocLucGoi === "cho_nhac")) {
      quanLyThongBao.capNhatLichHenTiepTheo(danhSach);
    }
  }

  const formNhacNho = document.getElementById("bieu-mau-nhac-nho");
  const nutLuuNhacNho = formNhacNho.querySelector('button[type="submit"]');
  let dangTaoNhacNho = false;

  formNhacNho.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (dangTaoNhacNho) return;
    const congViec = document.getElementById("nhap-cong-viec").value.trim();
    const thoiGianRaw = inputThoiGianNhac.value;
    const quyTacLap = document.getElementById("chon-quy-tac-lap").value;
    if (!congViec || !thoiGianRaw) return;

    dangTaoNhacNho = true;
    soThaoTacDangGui += 1;
    const nhanCu = nutLuuNhacNho ? nutLuuNhacNho.textContent : "Lưu lịch nhắc";
    if (nutLuuNhacNho) {
      nutLuuNhacNho.disabled = true;
      nutLuuNhacNho.textContent = "Đang lưu...";
    }
    try {
      const nhacMoi = await taoNhacNho({
        cong_viec: congViec,
        thoi_gian_nhac: `${thoiGianRaw}:00+07:00`,
        quy_tac_lap: quyTacLap,
      });
      document.getElementById("nhap-cong-viec").value = "";
      inputThoiGianNhac.value = layGioMacDinhDatetimeLocal();
      if (!boLocNhacNhoHienTai || nhacMoi.trang_thai === boLocNhacNhoHienTai) {
        danhSachNhacNhoCache.push(nhacMoi);
        veDanhSachNhacNho();
      } else {
        capNhatTodayStripVaBadge();
      }
      if (quanLyThongBao) {
        quanLyThongBao.capNhatLichHenTiepTheo(danhSachNhacNhoCache);
      }
      bottomSheet.dongBottomSheet();
      hienToastDieuHuong("Đã lưu nhắc nhở mới", "nhac-nho");
    } catch (loi) {
      hienThongBao(loi.message);
    } finally {
      soThaoTacDangGui = Math.max(0, soThaoTacDangGui - 1);
      dangTaoNhacNho = false;
      if (nutLuuNhacNho) {
        nutLuuNhacNho.disabled = false;
        nutLuuNhacNho.textContent = nhanCu;
      }
    }
  });

  const cacNutLoc = document.querySelectorAll(".nut-loc-nhac-nho");
  cacNutLoc.forEach((nut) => {
    nut.addEventListener("click", async () => {
      boLocNhacNhoHienTai = nut.dataset.locNhacNho || "";
      cacNutLoc.forEach((n) => {
        const chon = n === nut;
        n.className = chon
          ? "nut-loc-nhac-nho rounded-lg bg-chu_dao-600 px-2.5 py-1 font-medium text-white"
          : "nut-loc-nhac-nho rounded-lg bg-slate-100 px-2.5 py-1 font-medium text-slate-600";
      });
      await taiNhacNho();
    });
  });

  // Render danh sách thói quen (Optimistic UI)
  const dsThoiQuenEl = document.getElementById("danh-sach-thoi-quen");

  function veDanhSachThoiQuen() {
    dsThoiQuenEl.innerHTML = "";

    const tongTq = danhSachThoiQuenCache.length;
    const xongTq = danhSachThoiQuenCache.filter((t) => t.da_hoan_thanh_hom_nay).length;
    const tyLeTq = tongTq > 0 ? Math.round((xongTq / tongTq) * 100) : 0;
    if (tqTienDoSoEl) tqTienDoSoEl.textContent = `${xongTq}/${tongTq} (${tyLeTq}%)`;
    if (tqThanhTienDoEl) {
      tqThanhTienDoEl.style.width = `${tyLeTq}%`;
      tqThanhTienDoEl.className =
        tyLeTq === 100 && tongTq > 0
          ? "h-full rounded-full bg-emerald-500 transition-all duration-300"
          : "h-full rounded-full bg-chu_dao-600 transition-all duration-300";
    }

    if (tongTq === 0) {
      dsThoiQuenEl.appendChild(
        taoTrangThaiTrongCoHanhDong({
          bieuTuong: "🔥",
          moTa: "Chưa có thói quen nào. Tạo một thói quen nhỏ hằng ngày để giữ chuỗi streak nhé!",
          nhanThem: "+ Thêm mục đầu tiên",
          khiBamThem: () => bottomSheet.moBottomSheet("thoi-quen"),
          khiNhoVoYeu: () => nhoVoYeuTrongChat("Hôm nay anh tập thể dục xong rồi nhé"),
        })
      );
      capNhatTodayStripVaBadge();
      capNhatFabThem();
      return;
    }
    capNhatTodayStripVaBadge();
    capNhatFabThem();

    danhSachThoiQuenCache.forEach((tq) => {
      const daXong = Boolean(tq.da_hoan_thanh_hom_nay);
      const the = document.createElement("div");
      the.className =
        "relative flex items-center gap-3 rounded-2xl border border-chu_dao-100 bg-white p-3 shadow-sm";

      const nutCheckIn = document.createElement("button");
      nutCheckIn.type = "button";
      nutCheckIn.setAttribute(
        "aria-label",
        daXong ? `Bỏ đánh dấu ${tq.ten_thoi_quen}` : `Check-in ${tq.ten_thoi_quen}`
      );
      nutCheckIn.className = daXong
        ? "inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-emerald-500 text-white shadow-sm transition hover:bg-emerald-600 active:scale-95"
        : "inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-2 border-chu_dao-300 bg-transparent text-transparent transition hover:border-chu_dao-600 active:scale-95";
      nutCheckIn.innerHTML =
        '<svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.4"><path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" /></svg>';

      nutCheckIn.addEventListener("click", async () => {
        const banLuu = danhSachThoiQuenCache.map((x) => ({ ...x }));
        const trangThaiMoi = !tq.da_hoan_thanh_hom_nay;
        const idx = danhSachThoiQuenCache.findIndex((x) => x.ma === tq.ma);
        if (idx !== -1) {
          const cu = danhSachThoiQuenCache[idx];
          const chuoiDuKien = trangThaiMoi
            ? Number(cu.chuoi_hien_tai || 0) + 1
            : Math.max(0, Number(cu.chuoi_hien_tai || 0) - 1);
          danhSachThoiQuenCache[idx] = {
            ...cu,
            da_hoan_thanh_hom_nay: trangThaiMoi,
            chuoi_hien_tai: chuoiDuKien,
            chuoi_ky_luc: Math.max(Number(cu.chuoi_ky_luc || 0), chuoiDuKien),
          };
          veDanhSachThoiQuen();
        }

        soThaoTacDangGui += 1;
        try {
          const ketQua = await ghiNhanThoiQuen(tq.ma, trangThaiMoi);
          const idxSau = danhSachThoiQuenCache.findIndex((x) => x.ma === ketQua.ma);
          if (idxSau !== -1) {
            danhSachThoiQuenCache[idxSau] = ketQua;
            veDanhSachThoiQuen();
          }
          await lamMoiThongKeNeuCan(false);
        } catch (loi) {
          danhSachThoiQuenCache = banLuu;
          veDanhSachThoiQuen();
          hienThongBao(loi.message);
        } finally {
          soThaoTacDangGui = Math.max(0, soThaoTacDangGui - 1);
        }
      });

      const giua = document.createElement("div");
      giua.className = "min-w-0 flex-1";
      const ten = document.createElement("p");
      ten.className = daXong
        ? "truncate text-sm font-medium text-slate-400"
        : "truncate text-sm font-semibold text-slate-800";
      ten.textContent = tq.ten_thoi_quen;

      const dongPhu = document.createElement("p");
      dongPhu.className = "mt-0.5 text-xs text-slate-500 tabular-nums";
      dongPhu.textContent = `Chuỗi ${tq.chuoi_hien_tai} ngày • Kỷ lục: ${tq.chuoi_ky_luc} ngày`;
      giua.append(ten, dongPhu);

      const khungMenu = document.createElement("div");
      khungMenu.className = "relative shrink-0";
      const nutBaCham = document.createElement("button");
      nutBaCham.type = "button";
      nutBaCham.setAttribute("aria-label", `Tùy chọn cho ${tq.ten_thoi_quen}`);
      nutBaCham.className =
        "inline-flex h-8 w-8 items-center justify-center rounded-xl text-slate-400 transition hover:bg-slate-100 hover:text-slate-600";
      nutBaCham.textContent = "⋮";

      const menuPopover = document.createElement("div");
      menuPopover.className =
        "popover-menu-thoi-quen hidden absolute right-0 top-9 z-20 w-28 rounded-xl border border-slate-200 bg-white p-1 shadow-lg";

      const nutXoa = document.createElement("button");
      nutXoa.type = "button";
      nutXoa.className =
        "flex w-full items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-rose-600 transition hover:bg-rose-50";
      nutXoa.textContent = "Xóa";

      nutBaCham.addEventListener("click", (e) => {
        e.stopPropagation();
        const dangMo = !menuPopover.classList.contains("hidden");
        document.querySelectorAll(".popover-menu-thoi-quen").forEach((m) => m.classList.add("hidden"));
        if (!dangMo) menuPopover.classList.remove("hidden");
      });

      nutXoa.addEventListener("click", async () => {
        menuPopover.classList.add("hidden");
        const dongY = window.confirm(
          `Bạn có chắc muốn xóa thói quen "${tq.ten_thoi_quen}" không? Toàn bộ lịch sử check-in của thói quen này cũng sẽ bị xóa.`
        );
        if (!dongY) return;

        const banLuu = danhSachThoiQuenCache.map((x) => ({ ...x }));
        danhSachThoiQuenCache = danhSachThoiQuenCache.filter((x) => x.ma !== tq.ma);
        veDanhSachThoiQuen();
        hienThongBao(`Đã xóa thói quen "${tq.ten_thoi_quen}".`);

        soThaoTacDangGui += 1;
        try {
          await xoaThoiQuen(tq.ma);
          await lamMoiThongKeNeuCan(false);
        } catch (loi) {
          danhSachThoiQuenCache = banLuu;
          veDanhSachThoiQuen();
          hienThongBao(loi.message);
        } finally {
          soThaoTacDangGui = Math.max(0, soThaoTacDangGui - 1);
        }
      });

      menuPopover.appendChild(nutXoa);
      khungMenu.append(nutBaCham, menuPopover);
      the.append(nutCheckIn, giua, khungMenu);
      dsThoiQuenEl.appendChild(the);
    });
  }

  document.addEventListener("click", () => {
    document.querySelectorAll(".popover-menu-thoi-quen").forEach((m) => m.classList.add("hidden"));
  });

  async function taiThoiQuen() {
    const danhSach = await layDanhSachThoiQuen();
    if (soThaoTacDangGui > 0) return;
    danhSachThoiQuenCache = danhSach;
    veDanhSachThoiQuen();
  }

  const formThoiQuen = document.getElementById("bieu-mau-thoi-quen");
  const nutThemThoiQuen = formThoiQuen.querySelector('button[type="submit"]');
  let dangThemThoiQuen = false;

  formThoiQuen.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (dangThemThoiQuen) return;
    const inputTen = document.getElementById("nhap-ten-thoi-quen");
    const ten = inputTen.value.trim();
    if (!ten) return;

    dangThemThoiQuen = true;
    soThaoTacDangGui += 1;
    const nhanCu = nutThemThoiQuen ? nutThemThoiQuen.textContent : "Thêm thói quen";
    if (nutThemThoiQuen) {
      nutThemThoiQuen.disabled = true;
      nutThemThoiQuen.textContent = "Đang lưu...";
    }
    try {
      const thoiQuenMoi = await taoThoiQuen(ten);
      inputTen.value = "";
      danhSachThoiQuenCache.push(thoiQuenMoi);
      veDanhSachThoiQuen();
      await lamMoiThongKeNeuCan(false);
      bottomSheet.dongBottomSheet();
      hienToastDieuHuong("Đã thêm thói quen mới", "thoi-quen");
    } catch (loi) {
      hienThongBao(loi.message);
    } finally {
      soThaoTacDangGui = Math.max(0, soThaoTacDangGui - 1);
      dangThemThoiQuen = false;
      if (nutThemThoiQuen) {
        nutThemThoiQuen.disabled = false;
        nutThemThoiQuen.textContent = nhanCu;
      }
    }
  });

  // Khởi tạo âm thanh chuông nhắc, khung chat, Web Push & khóa PIN
  khoiTaoMoKhoaAmThanh();

  const hopThoaiNhacHen = document.getElementById("hop-thoai-nhac-hen");
  const noiDungChuongNhac = document.getElementById("noi-dung-chuong-nhac");
  const gioChuongNhac = document.getElementById("gio-chuong-nhac");
  const nutChuongDaXong = document.getElementById("nut-chuong-da-xong");
  const nutChuongHoan = document.getElementById("nut-chuong-hoan");
  const nutTatChuong = document.getElementById("nut-tat-chuong");
  const nutChuongBao = document.getElementById("nut-chuong-bao");

  const nutCaiDat = document.getElementById("nut-cai-dat");
  const hopThoaiCaiDat = document.getElementById("hop-thoai-cai-dat");
  const nutDongCaiDat = document.getElementById("nut-dong-cai-dat");
  const selectKieuChuong = document.getElementById("cd-kieu-chuong");
  const nutNgheThuChuong = document.getElementById("cd-nghe-thu-chuong");

  let maNhacDangReo = null;
  const danhSachDaBao = new Set();

  function capNhatNutChuong() {
    if (!nutChuongBao) return;
    const bat = dangBatAmThanh();
    const nhan = nutChuongBao.querySelector("span");
    if (nhan) nhan.textContent = bat ? "Đang bật" : "Đang tắt";
    nutChuongBao.className = bat
      ? "rounded-xl bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-chu_dao-700"
      : "rounded-xl border border-slate-200 bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-200";
  }

  capNhatNutChuong();

  if (selectKieuChuong) {
    selectKieuChuong.value = layKieuChuong();
    selectKieuChuong.addEventListener("change", () => {
      const kieuMoi = datKieuChuong(selectKieuChuong.value);
      phatThuKieuChuong(kieuMoi);
    });
  }

  if (nutNgheThuChuong) {
    nutNgheThuChuong.addEventListener("click", () => {
      const kieu = selectKieuChuong ? selectKieuChuong.value : layKieuChuong();
      phatThuKieuChuong(kieu);
      rungDienThoai();
    });
  }

  if (nutChuongBao) {
    nutChuongBao.addEventListener("click", () => {
      const trangThaiMoi = !dangBatAmThanh();
      datBatAmThanh(trangThaiMoi);
      capNhatNutChuong();
      if (trangThaiMoi) {
        phatTiengTing();
        rungDienThoai();
        hienThongBao("Đã bật chuông nhắc hẹn.");
      } else {
        dungReoChuong();
        hienThongBao("Đã tắt âm thanh chuông nhắc hẹn.");
      }
    });
  }

  function moHopThoaiCaiDat() {
    if (!hopThoaiCaiDat) return;
    hopThoaiCaiDat.classList.remove("hidden");
    hopThoaiCaiDat.classList.add("flex");
    if (thoiTietUI) {
      thoiTietUI.taiThoiTiet();
    }
    if (quanLyThongBao) {
      void quanLyThongBao.kiemTraTrangThaiCron();
    }
  }

  function dongHopThoaiCaiDat() {
    if (!hopThoaiCaiDat) return;
    hopThoaiCaiDat.classList.add("hidden");
    hopThoaiCaiDat.classList.remove("flex");
  }

  if (nutCaiDat) nutCaiDat.addEventListener("click", moHopThoaiCaiDat);
  if (nutDongCaiDat) nutDongCaiDat.addEventListener("click", dongHopThoaiCaiDat);
  if (hopThoaiCaiDat) {
    hopThoaiCaiDat.addEventListener("click", (e) => {
      if (e.target === hopThoaiCaiDat) dongHopThoaiCaiDat();
    });
  }
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") dongHopThoaiCaiDat();
  });

  function dongHopThoaiNhacHen() {
    dungReoChuong();
    maNhacDangReo = null;
    if (hopThoaiNhacHen) {
      hopThoaiNhacHen.classList.add("hidden");
      hopThoaiNhacHen.classList.remove("flex");
    }
  }

  async function hienThongBaoCucBoNeuCoQuyen(nn) {
    if (!("Notification" in window) || Notification.permission !== "granted") return;
    if (!("serviceWorker" in navigator)) return;
    try {
      const reg = await navigator.serviceWorker.ready;
      await reg.showNotification("Vợ yêu nhắc anh", {
        body: nn.cong_viec,
        icon: "/bieu_tuong/icon-192.png",
        badge: "/bieu_tuong/badge-96.png",
        vibrate: [450, 150, 450, 150, 650],
        renotify: true,
        requireInteraction: true,
        tag: `vo-yeu-nhac-${nn.ma}`,
        data: { url: "/", ma_nhac_nho: nn.ma },
        actions: [
          { action: "da_xong", title: "Đã xong" },
          { action: "hoan", title: "Hoãn 15 phút" },
        ],
      });
    } catch (_) {
      // Bỏ qua nếu trình duyệt chặn hiển thị
    }
  }

  function xuLyNhacNhoDenHan(danhSach, { tuWebPush = false } = {}) {
    if (!Array.isArray(danhSach) || danhSach.length === 0) return;
    const nn = danhSach[0];
    if (!nn || !nn.ma) return;
    if (maNhacDangReo === nn.ma || danhSachDaBao.has(nn.ma)) return;

    danhSachDaBao.add(nn.ma);
    maNhacDangReo = nn.ma;

    if (noiDungChuongNhac) noiDungChuongNhac.textContent = nn.cong_viec;
    if (gioChuongNhac) {
      gioChuongNhac.textContent = nn.thoi_gian_nhac
        ? `Lịch hẹn lúc ${dinhDangNgayGioVN(nn.thoi_gian_nhac)}`
        : "Đến giờ rồi anh yêu ơi!";
    }
    if (hopThoaiNhacHen) {
      hopThoaiNhacHen.classList.remove("hidden");
      hopThoaiNhacHen.classList.add("flex");
    }

    batDauReoChuong(45);
    if (!tuWebPush) {
      hienThongBaoCucBoNeuCoQuyen(nn);
    }
  }

  if (nutTatChuong) {
    nutTatChuong.addEventListener("click", dongHopThoaiNhacHen);
  }

  if (nutChuongDaXong) {
    nutChuongDaXong.addEventListener("click", async () => {
      const ma = maNhacDangReo;
      dongHopThoaiNhacHen();
      if (!ma) return;
      try {
        await capNhatNhacNho(ma, "da_xong");
        await taiNhacNho();
      } catch (loi) {
        hienThongBao(loi.message);
      }
    });
  }

  if (nutChuongHoan) {
    nutChuongHoan.addEventListener("click", async () => {
      const ma = maNhacDangReo;
      dongHopThoaiNhacHen();
      if (!ma) return;
      try {
        await capNhatNhacNho(ma, "hoan", 15);
        danhSachDaBao.delete(ma);
        await taiNhacNho();
        hienThongBao("Đã hoãn nhắc nhở thêm 15 phút.");
      } catch (loi) {
        hienThongBao(loi.message);
      }
    });
  }

  const khungChat = khoiTaoKhungChat({
    khiCoCapNhatDuLieu: async (duLieuKem = []) => {
      await Promise.all([
        taiNhacNho(),
        taiThoiQuen(),
        keHoachUI.taiKeHoach(),
        lamMoiThongKeNeuCan(true),
      ]);
      if (Array.isArray(duLieuKem) && duLieuKem.length > 0) {
        const loaiDau = duLieuKem[0]?.loai;
        if (loaiDau === "chi_tieu" || loaiDau === "chi_tieu_dinh_ky") {
          hienToastDieuHuong("Đã cập nhật Chi tiêu", "thong-ke", "chi-tieu");
        } else if (loaiDau === "nhac_nho") {
          hienToastDieuHuong("Đã đặt nhắc nhở mới", "nhac-nho");
        } else if (loaiDau === "ke_hoach") {
          hienToastDieuHuong("Đã thêm vào Kế hoạch", "ke-hoach");
        } else if (loaiDau === "thoi_quen") {
          hienToastDieuHuong("Đã check-in Thói quen", "thoi-quen");
        }
      }
    },
    khiCoLoi: hienThongBao,
    khiCanMoTab: moTabTheoTen,
  });

  bongBongChat = khoiTaoBongBongChat({
    khiMoTabTroChuyen: () => moTabTheoTen("tro-chuyen"),
    khiCoCapNhatDuLieu: async (duLieuKem = []) => {
      await Promise.all([
        khungChat.taiLichSu(),
        taiNhacNho(),
        taiThoiQuen(),
        keHoachUI.taiKeHoach(),
        lamMoiThongKeNeuCan(true),
      ]);
      if (Array.isArray(duLieuKem) && duLieuKem.length > 0) {
        const loaiDau = duLieuKem[0]?.loai;
        if (loaiDau === "chi_tieu" || loaiDau === "chi_tieu_dinh_ky") {
          hienToastDieuHuong("Đã cập nhật Chi tiêu", "thong-ke", "chi-tieu");
        } else if (loaiDau === "nhac_nho") {
          hienToastDieuHuong("Đã đặt nhắc nhở mới", "nhac-nho");
        } else if (loaiDau === "ke_hoach") {
          hienToastDieuHuong("Đã thêm vào Kế hoạch", "ke-hoach");
        } else if (loaiDau === "thoi_quen") {
          hienToastDieuHuong("Đã check-in Thói quen", "thoi-quen");
        }
      }
    },
    khiCoLoi: hienThongBao,
  });

  const nutBongBongCaiDat = document.getElementById("cd-bong-bong-chat");
  const nhanBongBongCaiDat = document.getElementById("cd-nhan-bong-bong-chat");
  function capNhatNutBongBongCaiDat() {
    if (!nutBongBongCaiDat || !nhanBongBongCaiDat || !bongBongChat) return;
    const bat = bongBongChat.dangBatBongBong();
    nhanBongBongCaiDat.textContent = bat ? "Đang bật" : "Đang tắt";
    nutBongBongCaiDat.className = bat
      ? "rounded-xl bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white transition"
      : "rounded-xl border border-slate-200 bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-700 transition";
  }
  capNhatNutBongBongCaiDat();
  if (nutBongBongCaiDat && bongBongChat) {
    nutBongBongCaiDat.addEventListener("click", () => {
      bongBongChat.datBatBongBong(!bongBongChat.dangBatBongBong());
      capNhatNutBongBongCaiDat();
    });
  }

  khoiTaoHuongDanNhanh({
    khiChonMau: (cauMau) => {
      moTabTheoTen("tro-chuyen");
      khungChat.dienGoiY(cauMau, true);
    },
  });

  function moTabTheoTen(tenTab, tuyChon = {}) {
    if (!tenTab || !(tenTab in cacSectionTab)) return;
    chuyenTab(tenTab, tuyChon);
    if (tenTab === "ke-hoach" || tenTab === "thong-ke") {
      chuyenCotPhaiDesktop(tenTab, tuyChon);
    } else if (tenTab === "nhac-nho" || tenTab === "thoi-quen") {
      chuyenCotPhaiDesktop("nhac-thoi-quen", tuyChon);
    }
  }

  quanLyThongBao = khoiTaoDangKyThongBao({
    hienThongBao,
    khiCoCapNhatNhacNho: taiNhacNho,
    khiCoCapNhatDuLieu: async () => {
      await Promise.all([
        khungChat.taiLichSu(),
        taiNhacNho(),
        taiThoiQuen(),
        keHoachUI.taiKeHoach(),
        lamMoiThongKeNeuCan(false),
      ]);
    },
    khiCoNhacNhoDenHan: xuLyNhacNhoDenHan,
    khiThuChuong: () => {
      phatTiengTing();
      rungDienThoai();
    },
    khiCanMoTab: moTabTheoTen,
    khiCoDoiKeHoach: (maKeHoach) => {
      moTabTheoTen("ke-hoach");
      void keHoachUI.moHopDoiKeHoach(maKeHoach);
    },
  });

  const thoiTietUI = khoiTaoThoiTietUI({
    khiCoLoi: hienThongBao,
    khiCanThongBao: hienThongBao,
    khiCoTinMoi: async () => {
      await khungChat.taiLichSu();
    },
    khiCapNhatThoiTiet: (duLieu) => {
      const viTri = duLieu?.vi_tri?.ten_vi_tri || "TP. Hồ Chí Minh";
      const nhietDo =
        duLieu?.sap_mua?.nhiet_do_hien_tai ??
        duLieu?.ca_ngay?.cac_buoi?.[0]?.nhiet_do ??
        duLieu?.ca_ngay?.nhiet_do_cao;
      const moTa =
        duLieu?.ca_ngay?.cac_buoi?.[0]?.mo_ta ||
        duLieu?.ca_ngay?.mo_ta_ngan ||
        "";
      if (pillThoiTietTextEl) {
        pillThoiTietTextEl.textContent =
          nhietDo !== undefined && nhietDo !== null
            ? `${Math.round(Number(nhietDo))}°`
            : "--°";
      }
      if (popoverThoiTietTextEl) {
        const phanNhietDo =
          nhietDo !== undefined && nhietDo !== null
            ? `${Math.round(Number(nhietDo))}°C`
            : "--°C";
        popoverThoiTietTextEl.textContent = moTa
          ? `${viTri} • ${moTa} • ${phanNhietDo}`
          : `${viTri} • ${phanNhietDo}`;
      }
    },
  });

  const manHinhChoPhien = document.getElementById("man-hinh-cho-phien");
  const manHinhKhoa = document.getElementById("man-hinh-dang-nhap");
  const formDangNhap = document.getElementById("bieu-mau-dang-nhap");
  const inputTenDangNhap = document.getElementById("nhap-ten-dang-nhap");
  const inputMatKhau = document.getElementById("nhap-mat-khau");
  const nutHienMatKhau = document.getElementById("nut-hien-mat-khau");
  const checkboxGhiNho = document.getElementById("ghi-nho-thiet-bi");
  const loiDangNhap = document.getElementById("loi-dang-nhap");
  const nutSubmitDangNhap = document.getElementById("nut-submit-dang-nhap");
  const cdTenHienThi = document.getElementById("cd-ten-hien-thi");
  const cdTenDangNhap = document.getElementById("cd-ten-dang-nhap");
  const nutDangXuat = document.getElementById("nut-dang-xuat");
  const nutDangXuatTatCa = document.getElementById("nut-dang-xuat-tat-ca");
  const nutDongBo = document.getElementById("nut-dong-bo");
  const nutCaiApp = document.getElementById("nut-cai-app");

  function capNhatThongTinTaiKhoan(nguoiDung) {
    if (!nguoiDung) return;
    if (cdTenHienThi) cdTenHienThi.textContent = nguoiDung.ten_hien_thi || "Chủ nhân";
    if (cdTenDangNhap) cdTenDangNhap.textContent = `@${nguoiDung.ten_dang_nhap || "haole2005tg"}`;
  }

  function anManHinhChoPhien() {
    if (manHinhChoPhien) manHinhChoPhien.classList.add("hidden");
  }

  let boDemDongBo = null;
  let dangDongBo = false;
  let suKienCaiApp = null;

  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    suKienCaiApp = e;
    if (nutCaiApp) {
      nutCaiApp.classList.remove("hidden");
      nutCaiApp.classList.add("inline-flex");
    }
  });

  if (nutCaiApp) {
    nutCaiApp.addEventListener("click", async () => {
      if (!suKienCaiApp) return;
      suKienCaiApp.prompt();
      const luaChon = await suKienCaiApp.userChoice;
      if (luaChon.outcome === "accepted") {
        nutCaiApp.classList.add("hidden");
        nutCaiApp.classList.remove("inline-flex");
      }
      suKienCaiApp = null;
    });
  }

  async function dongBoDuLieu(hienThongBaoXong = false) {
    if (
      dangDongBo ||
      !manHinhKhoa.classList.contains("hidden") ||
      (!hienThongBaoXong && (soThaoTacDangGui > 0 || keHoachUI.coThaoTacDangChay()))
    ) {
      return;
    }
    dangDongBo = true;
    if (nutDongBo) nutDongBo.disabled = true;
    try {
      await Promise.all([
        khungChat.taiLichSu(),
        taiNhacNho(),
        taiThoiQuen(),
        keHoachUI.taiKeHoach(),
        lamMoiThongKeNeuCan(hienThongBaoXong),
      ]);
      if (hienThongBaoXong) {
        hienThongBao("Đã cập nhật dữ liệu mới nhất.");
      }
    } catch (loi) {
      if (hienThongBaoXong) {
        hienThongBao(`Không thể làm mới: ${loi.message}`);
      }
    } finally {
      dangDongBo = false;
      if (nutDongBo) nutDongBo.disabled = false;
    }
  }

  function batDauDongBoTuDong() {
    if (boDemDongBo !== null) return;
    boDemDongBo = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        dongBoDuLieu(false);
      }
    }, 15_000);
  }

  function dungDongBoTuDong() {
    if (boDemDongBo !== null) {
      window.clearInterval(boDemDongBo);
      boDemDongBo = null;
    }
  }

  let lanDongBoGanNhatMs = 0;
  function dongBoKhiQuayLai() {
    if (!manHinhKhoa.classList.contains("hidden")) return;
    const bayGio = Date.now();
    if (bayGio - lanDongBoGanNhatMs < 1500) return;
    lanDongBoGanNhatMs = bayGio;
    void kiemTraPhienBanMoi();
    dongBoDuLieu(false);
    quanLyThongBao.kiemTraDenHanNgay();
  }

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") {
      dongBoKhiQuayLai();
    }
  });

  window.addEventListener("focus", dongBoKhiQuayLai);

  if (nutDongBo) {
    nutDongBo.addEventListener("click", async () => {
      dongHopThoaiCaiDat();
      await dongBoDuLieu(true);
    });
  }

  function hienManHinhKhoa() {
    anManHinhChoPhien();
    quanLyThongBao.dungQuetNhacHen();
    dungDongBoTuDong();
    dongHopThoaiNhacHen();
    dongHopThoaiCaiDat();
    if (bongBongChat) bongBongChat.capNhatTrangThai({ daDangNhap: false });
    manHinhKhoa.classList.remove("hidden");
    manHinhKhoa.classList.add("flex");
    if (inputMatKhau) inputMatKhau.value = "";
    if (loiDangNhap) loiDangNhap.classList.add("hidden");
    if (inputTenDangNhap && !inputTenDangNhap.value) {
      inputTenDangNhap.focus();
    } else if (inputMatKhau) {
      inputMatKhau.focus();
    }
  }

  function anManHinhKhoa() {
    anManHinhChoPhien();
    manHinhKhoa.classList.add("hidden");
    manHinhKhoa.classList.remove("flex");
    if (loiDangNhap) loiDangNhap.classList.add("hidden");
    if (bongBongChat) {
      bongBongChat.capNhatTrangThai({ daDangNhap: true, tabHienTai: tabMobileHienTai });
    }
  }

  async function kiemTraPhienBanMoi() {
    try {
      const sucKhoe = await kiemTraSucKhoe();
      const phienBanServer = sucKhoe?.phien_ban;
      const metaEl = document.querySelector('meta[name="app-version"]');
      const phienBanClient = metaEl ? metaEl.getAttribute("content") : null;
      if (
        phienBanServer &&
        phienBanClient &&
        phienBanServer !== phienBanClient &&
        window.sessionStorage.getItem("vo_yeu_da_tai_lai_phien_ban") !== phienBanServer
      ) {
        window.sessionStorage.setItem("vo_yeu_da_tai_lai_phien_ban", phienBanServer);
        window.location.reload();
        return true;
      }
    } catch (_) {
      // Bỏ qua nếu kiểm tra phiên bản thất bại tạm thời
    }
    return false;
  }

  async function taiDuLieuKhoiDau() {
    const dangTaiLai = await kiemTraPhienBanMoi();
    if (dangTaiLai) return;
    await dongBoDuLieu(false);
    void lamMoiThongKeNeuCan(true);
    void thoiTietUI.taiThoiTiet();
    await quanLyThongBao.kiemTraSubscriptionHienCo();
    batDauDongBoTuDong();
    quanLyThongBao.batDauQuetNhacHen();
    void thoiTietUI.kiemTraChuDongKhiMoApp();
  }

  window.addEventListener("vo-yeu-yeu-cau-dang-nhap", hienManHinhKhoa);

  if (nutHienMatKhau && inputMatKhau) {
    nutHienMatKhau.addEventListener("click", () => {
      const dangAn = inputMatKhau.type === "password";
      inputMatKhau.type = dangAn ? "text" : "password";
    });
  }

  if (formDangNhap) {
    formDangNhap.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (loiDangNhap) loiDangNhap.classList.add("hidden");
      if (nutSubmitDangNhap) {
        nutSubmitDangNhap.disabled = true;
        nutSubmitDangNhap.textContent = "Đang đăng nhập...";
      }
      try {
        const kq = await dangNhapTaiKhoan(
          inputTenDangNhap.value.trim(),
          inputMatKhau.value,
          checkboxGhiNho ? checkboxGhiNho.checked : true
        );
        capNhatThongTinTaiKhoan(kq.nguoi_dung);
        anManHinhKhoa();
        await taiDuLieuKhoiDau();
      } catch (loi) {
        if (loiDangNhap) {
          loiDangNhap.textContent = loi.message;
          loiDangNhap.classList.remove("hidden");
        }
      } finally {
        if (nutSubmitDangNhap) {
          nutSubmitDangNhap.disabled = false;
          nutSubmitDangNhap.textContent = "Đăng nhập";
        }
      }
    });
  }

  async function thucHienDangXuat(tatCa = false) {
    try {
      await quanLyThongBao.huyDangKyThongBao();
      if (tatCa) {
        await dangXuatTatCa();
      } else {
        await dangXuat();
      }
    } catch (_) {
      // Vẫn đưa về màn hình đăng nhập nếu session đã hết hạn
    } finally {
      hienManHinhKhoa();
    }
  }

  if (nutDangXuat) {
    nutDangXuat.addEventListener("click", () => thucHienDangXuat(false));
  }

  if (nutDangXuatTatCa) {
    nutDangXuatTatCa.addEventListener("click", () => thucHienDangXuat(true));
  }

  // Nạp trạng thái xác thực và dữ liệu ban đầu
  try {
    const xacThuc = await layTrangThaiXacThuc();
    if (!xacThuc.da_dang_nhap) {
      hienManHinhKhoa();
    } else {
      capNhatThongTinTaiKhoan(xacThuc.nguoi_dung);
      anManHinhKhoa();
      const paramsUrl = new URLSearchParams(window.location.search);
      const tabUrl = paramsUrl.get("tab");
      const doiKhUrl = paramsUrl.get("doi_kh");
      if (tabUrl) moTabTheoTen(tabUrl);
      await taiDuLieuKhoiDau();
      if (doiKhUrl) {
        moTabTheoTen("ke-hoach");
        await keHoachUI.moHopDoiKeHoach(Number(doiKhUrl));
      }
    }
  } catch (loi) {
    anManHinhChoPhien();
    hienManHinhKhoa();
    hienThongBao(`Không thể kiểm tra phiên đăng nhập: ${loi.message}`);
  }
});
