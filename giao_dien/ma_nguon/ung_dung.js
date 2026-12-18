/* Bộ điều phối chính của PWA Vợ yêu: chuyển tab, tải dữ liệu & thao tác nhắc nhở/thói quen */

import {
  batDauReoChuong,
  dangBatAmThanh,
  datBatAmThanh,
  dungReoChuong,
  khoiTaoMoKhoaAmThanh,
  phatTiengTing,
  rungDienThoai,
} from "./chuong_bao.js";
import { khoiTaoDangKyThongBao } from "./dang_ky_thong_bao.js";
import {
  capNhatNhacNho,
  dangNhapPin,
  dangXuatPin,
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
import { khoiTaoThongKeUI } from "./thong_ke_ui.js";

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

document.addEventListener("DOMContentLoaded", async () => {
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

  function hienThongBao(noiDung) {
    thanhTrangThai.textContent = noiDung;
    thanhTrangThai.classList.remove("hidden");
    if (henGioAnTrangThai) clearTimeout(henGioAnTrangThai);
    henGioAnTrangThai = setTimeout(() => {
      thanhTrangThai.classList.add("hidden");
    }, 5000);
  }

  function chuyenCotPhaiDesktop(cheDo) {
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
        ? "nut-cot-phai rounded-xl bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white transition"
        : "nut-cot-phai rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-200";
    });
    if (dangXemKeHoach && keHoachUI) {
      keHoachUI.taiKeHoach();
    }
    if (dangXemThongKe && thongKeUI) {
      thongKeUI.taiThongKe();
    }
  }

  function chuyenTab(tenTab) {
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
    if (tenTab === "thong-ke" && thongKeUI) {
      thongKeUI.taiThongKe();
    }
  }

  cacNutTab.forEach((nut) => {
    nut.addEventListener("click", () => chuyenTab(nut.dataset.tab));
  });

  cacNutCotPhai.forEach((nut) => {
    nut.addEventListener("click", () => chuyenCotPhaiDesktop(nut.dataset.cotPhai));
  });

  const keHoachUI = khoiTaoKeHoachUI({
    khiCoLoi: hienThongBao,
    khiCanThongBao: hienThongBao,
  });
  const thongKeUI = khoiTaoThongKeUI({ khiCoLoi: hienThongBao });

  // Render danh sách nhắc nhở (dùng textContent tránh XSS)
  const dsNhacNhoEl = document.getElementById("danh-sach-nhac-nho");
  const inputThoiGianNhac = document.getElementById("nhap-thoi-gian-nhac");
  inputThoiGianNhac.value = layGioMacDinhDatetimeLocal();

  async function taiNhacNho() {
    const danhSach = await layDanhSachNhacNho(boLocNhacNhoHienTai);
    dsNhacNhoEl.innerHTML = "";

    if (danhSach.length === 0) {
      const trong = document.createElement("div");
      trong.className =
        "rounded-2xl border border-dashed border-chu_dao-200 bg-white/80 p-6 text-center text-sm text-slate-500";
      trong.textContent = "Chưa có nhắc nhở nào trong mục này.";
      dsNhacNhoEl.appendChild(trong);
      return;
    }

    danhSach.forEach((nn) => {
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

      if (nn.trang_thai !== "da_xong") {
        const nutXong = document.createElement("button");
        nutXong.type = "button";
        nutXong.className =
          "rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-700";
        nutXong.textContent = "Đã xong";
        nutXong.addEventListener("click", async () => {
          try {
            await capNhatNhacNho(nn.ma, "da_xong");
            await taiNhacNho();
          } catch (e) {
            hienThongBao(e.message);
          }
        });

        const nutHoan = document.createElement("button");
        nutHoan.type = "button";
        nutHoan.className =
          "rounded-xl border border-chu_dao-200 bg-chu_dao-50 px-3 py-1.5 text-xs font-semibold text-chu_dao-700 transition hover:bg-chu_dao-100";
        nutHoan.textContent = "Hoãn 15 phút";
        nutHoan.addEventListener("click", async () => {
          try {
            await capNhatNhacNho(nn.ma, "hoan", 15);
            danhSachDaBao.delete(nn.ma);
            await taiNhacNho();
          } catch (e) {
            hienThongBao(e.message);
          }
        });

        hangNut.append(nutXong, nutHoan);
      }

      const nutXoa = document.createElement("button");
      nutXoa.type = "button";
      nutXoa.className =
        "rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100";
      nutXoa.textContent = "Xóa";
      nutXoa.addEventListener("click", async () => {
        try {
          await xoaNhacNho(nn.ma);
          await taiNhacNho();
        } catch (e) {
          hienThongBao(e.message);
        }
      });

      hangNut.appendChild(nutXoa);
      the.append(hangTren, thongTin, hangNut);
      dsNhacNhoEl.appendChild(the);
    });
  }

  document.getElementById("bieu-mau-nhac-nho").addEventListener("submit", async (e) => {
    e.preventDefault();
    const congViec = document.getElementById("nhap-cong-viec").value.trim();
    const thoiGianRaw = inputThoiGianNhac.value;
    const quyTacLap = document.getElementById("chon-quy-tac-lap").value;
    if (!congViec || !thoiGianRaw) return;

    try {
      await taoNhacNho({
        cong_viec: congViec,
        thoi_gian_nhac: `${thoiGianRaw}:00+07:00`,
        quy_tac_lap: quyTacLap,
      });
      document.getElementById("nhap-cong-viec").value = "";
      inputThoiGianNhac.value = layGioMacDinhDatetimeLocal();
      await taiNhacNho();
    } catch (loi) {
      hienThongBao(loi.message);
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

  // Render danh sách thói quen
  const dsThoiQuenEl = document.getElementById("danh-sach-thoi-quen");

  async function taiThoiQuen() {
    const danhSach = await layDanhSachThoiQuen();
    dsThoiQuenEl.innerHTML = "";

    if (danhSach.length === 0) {
      const trong = document.createElement("div");
      trong.className =
        "rounded-2xl border border-dashed border-chu_dao-200 bg-white/80 p-6 text-center text-sm text-slate-500";
      trong.textContent = "Chưa có thói quen nào. Hãy thêm một thói quen tốt cho hôm nay!";
      dsThoiQuenEl.appendChild(trong);
      return;
    }

    danhSach.forEach((tq) => {
      const the = document.createElement("div");
      the.className =
        "flex items-center justify-between gap-3 rounded-2xl border border-chu_dao-100 bg-white p-3.5 shadow-sm";

      const benTrai = document.createElement("div");
      const ten = document.createElement("p");
      ten.className = "text-sm font-semibold text-slate-800";
      ten.textContent = tq.ten_thoi_quen;

      const chiSo = document.createElement("div");
      chiSo.className = "mt-1 flex flex-wrap gap-2 text-xs";

      const chuoiHienTai = document.createElement("span");
      chuoiHienTai.className =
        "rounded-full bg-chu_dao-50 px-2 py-0.5 font-medium text-chu_dao-700";
      chuoiHienTai.textContent = `Chuỗi: ${tq.chuoi_hien_tai} ngày`;

      const kyLuc = document.createElement("span");
      kyLuc.className = "rounded-full bg-slate-100 px-2 py-0.5 text-slate-600";
      kyLuc.textContent = `Kỷ lục: ${tq.chuoi_ky_luc} ngày`;

      chiSo.append(chuoiHienTai, kyLuc);
      benTrai.append(ten, chiSo);

      const hanhDong = document.createElement("div");
      hanhDong.className = "flex shrink-0 items-center gap-1.5";

      const nutCheckIn = document.createElement("button");
      nutCheckIn.type = "button";
      nutCheckIn.className = tq.da_hoan_thanh_hom_nay
        ? "rounded-xl bg-emerald-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-emerald-700"
        : "rounded-xl border border-chu_dao-300 bg-chu_dao-50 px-3 py-2 text-xs font-semibold text-chu_dao-700 transition hover:bg-chu_dao-100";
      nutCheckIn.textContent = tq.da_hoan_thanh_hom_nay ? "Đã xong hôm nay" : "Check-in";

      nutCheckIn.addEventListener("click", async () => {
        nutCheckIn.disabled = true;
        try {
          await ghiNhanThoiQuen(tq.ma, !tq.da_hoan_thanh_hom_nay);
          await Promise.all([taiThoiQuen(), thongKeUI.taiThongKe()]);
        } catch (loi) {
          hienThongBao(loi.message);
          nutCheckIn.disabled = false;
        }
      });

      const nutXoa = document.createElement("button");
      nutXoa.type = "button";
      nutXoa.className =
        "rounded-xl border border-rose-200 bg-rose-50 px-2.5 py-2 text-xs font-medium text-rose-600 transition hover:bg-rose-100";
      nutXoa.textContent = "Xóa";

      nutXoa.addEventListener("click", async () => {
        const dongY = window.confirm(
          `Bạn có chắc muốn xóa thói quen "${tq.ten_thoi_quen}" không? Toàn bộ lịch sử check-in của thói quen này cũng sẽ bị xóa.`
        );
        if (!dongY) return;
        nutXoa.disabled = true;
        try {
          await xoaThoiQuen(tq.ma);
          await Promise.all([taiThoiQuen(), thongKeUI.taiThongKe()]);
          hienThongBao(`Đã xóa thói quen "${tq.ten_thoi_quen}".`);
        } catch (loi) {
          hienThongBao(loi.message);
          nutXoa.disabled = false;
        }
      });

      hanhDong.append(nutCheckIn, nutXoa);
      the.append(benTrai, hanhDong);
      dsThoiQuenEl.appendChild(the);
    });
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
    const nhanCu = nutThemThoiQuen ? nutThemThoiQuen.textContent : "Thêm thói quen";
    if (nutThemThoiQuen) {
      nutThemThoiQuen.disabled = true;
      nutThemThoiQuen.textContent = "Đang lưu...";
    }
    try {
      await taoThoiQuen(ten);
      inputTen.value = "";
      await Promise.all([taiThoiQuen(), thongKeUI.taiThongKe()]);
    } catch (loi) {
      hienThongBao(loi.message);
    } finally {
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

  let maNhacDangReo = null;
  const danhSachDaBao = new Set();

  function capNhatNutChuong() {
    if (!nutChuongBao) return;
    const bat = dangBatAmThanh();
    const nhan = nutChuongBao.querySelector("span");
    if (nhan) nhan.textContent = bat ? "Chuông" : "Tắt tiếng";
    nutChuongBao.className = bat
      ? "inline-flex items-center gap-1 rounded-xl border border-chu_dao-200 bg-chu_dao-50 px-2.5 py-1.5 text-xs font-semibold text-chu_dao-700 transition hover:bg-chu_dao-100 active:scale-[0.98]"
      : "inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-100 px-2.5 py-1.5 text-xs font-medium text-slate-500 transition hover:bg-slate-200 active:scale-[0.98]";
  }

  capNhatNutChuong();

  if (nutChuongBao) {
    nutChuongBao.addEventListener("click", () => {
      const trangThaiMoi = !dangBatAmThanh();
      datBatAmThanh(trangThaiMoi);
      capNhatNutChuong();
      if (trangThaiMoi) {
        phatTiengTing();
        rungDienThoai();
        hienThongBao("Đã bật chuông reo nhắc hẹn kiểu Messenger.");
      } else {
        dungReoChuong();
        hienThongBao("Đã tắt âm thanh chuông nhắc hẹn.");
      }
    });
  }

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
        badge: "/bieu_tuong/icon-192.png",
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
    khiCoCapNhatDuLieu: async () => {
      await Promise.all([
        taiNhacNho(),
        taiThoiQuen(),
        keHoachUI.taiKeHoach(),
        thongKeUI.taiThongKe(),
      ]);
    },
    khiCoLoi: hienThongBao,
  });

  const quanLyThongBao = khoiTaoDangKyThongBao({
    hienThongBao,
    khiCoCapNhatNhacNho: taiNhacNho,
    khiCoCapNhatDuLieu: async () => {
      await Promise.all([
        khungChat.taiLichSu(),
        taiNhacNho(),
        taiThoiQuen(),
        keHoachUI.taiKeHoach(),
        thongKeUI.taiThongKe(),
      ]);
    },
    khiCoNhacNhoDenHan: xuLyNhacNhoDenHan,
    khiThuChuong: () => {
      phatTiengTing();
      rungDienThoai();
    },
  });

  const manHinhKhoa = document.getElementById("man-hinh-khoa-pin");
  const formKhoaPin = document.getElementById("bieu-mau-khoa-pin");
  const inputMaPin = document.getElementById("nhap-ma-pin");
  const loiMaPin = document.getElementById("loi-ma-pin");
  const nutKhoaPin = document.getElementById("nut-khoa-pin");
  const nutDongBo = document.getElementById("nut-dong-bo");
  const nutCaiApp = document.getElementById("nut-cai-app");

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
    if (dangDongBo || !manHinhKhoa.classList.contains("hidden")) return;
    dangDongBo = true;
    if (nutDongBo) nutDongBo.disabled = true;
    try {
      await Promise.all([
        khungChat.taiLichSu(),
        taiNhacNho(),
        taiThoiQuen(),
        keHoachUI.taiKeHoach(),
        thongKeUI.taiThongKe(),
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

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && manHinhKhoa.classList.contains("hidden")) {
      dongBoDuLieu(false);
      quanLyThongBao.kiemTraDenHanNgay();
    }
  });

  window.addEventListener("focus", () => {
    if (manHinhKhoa.classList.contains("hidden")) {
      dongBoDuLieu(false);
      quanLyThongBao.kiemTraDenHanNgay();
    }
  });

  if (nutDongBo) {
    nutDongBo.addEventListener("click", () => dongBoDuLieu(true));
  }

  function hienManHinhKhoa() {
    quanLyThongBao.dungQuetNhacHen();
    dungDongBoTuDong();
    dongHopThoaiNhacHen();
    manHinhKhoa.classList.remove("hidden");
    manHinhKhoa.classList.add("flex");
    inputMaPin.value = "";
    loiMaPin.classList.add("hidden");
    inputMaPin.focus();
  }

  function anManHinhKhoa() {
    manHinhKhoa.classList.add("hidden");
    manHinhKhoa.classList.remove("flex");
    loiMaPin.classList.add("hidden");
  }

  async function taiDuLieuKhoiDau() {
    await kiemTraSucKhoe();
    await dongBoDuLieu(false);
    await quanLyThongBao.kiemTraSubscriptionHienCo();
    batDauDongBoTuDong();
    quanLyThongBao.batDauQuetNhacHen();
  }

  window.addEventListener("vo-yeu-yeu-cau-dang-nhap", hienManHinhKhoa);

  if (formKhoaPin) {
    formKhoaPin.addEventListener("submit", async (e) => {
      e.preventDefault();
      loiMaPin.classList.add("hidden");
      try {
        await dangNhapPin(inputMaPin.value);
        anManHinhKhoa();
        await taiDuLieuKhoiDau();
      } catch (loi) {
        loiMaPin.textContent = loi.message;
        loiMaPin.classList.remove("hidden");
      }
    });
  }

  if (nutKhoaPin) {
    nutKhoaPin.addEventListener("click", async () => {
      await dangXuatPin();
      hienManHinhKhoa();
    });
  }

  // Nạp trạng thái xác thực và dữ liệu ban đầu
  try {
    const xacThuc = await layTrangThaiXacThuc();
    if (xacThuc.yeu_cau_pin && nutKhoaPin) {
      nutKhoaPin.classList.remove("hidden");
      nutKhoaPin.classList.add("inline-flex");
    }
    if (xacThuc.yeu_cau_pin && !xacThuc.da_dang_nhap) {
      hienManHinhKhoa();
    } else {
      await taiDuLieuKhoiDau();
    }
  } catch (loi) {
    hienThongBao(`Không thể tải dữ liệu ban đầu: ${loi.message}`);
  }
});
