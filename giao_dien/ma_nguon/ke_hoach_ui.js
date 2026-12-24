/* Giao diện quản lý kế hoạch cá nhân theo ngày, tuần và tháng (Optimistic UI) */

import {
  capNhatKeHoach,
  layDanhSachKeHoach,
  taoKeHoach,
  xoaKeHoach,
} from "./giao_tiep_api.js";
import { taoTrangThaiTrongCoHanhDong } from "./trang_thai_trong.js";

const NHAN_LOAI = {
  ngay: "Kế hoạch ngày",
  tuan: "Kế hoạch tuần",
  thang: "Mục tiêu tháng",
};

const PLACEHOLDER_THEO_LOAI = {
  ngay: "Ví dụ: Hoàn thành báo cáo, Đi khám răng...",
  tuan: "Ví dụ: Chạy bộ 3 buổi, Học xong 2 chương...",
  thang: "Ví dụ: Tiết kiệm 5 triệu, Đọc xong 2 cuốn sách...",
};

const NHAN_UU_TIEN = {
  cao: { chu: "Ưu tiên cao", lop: "bg-rose-50 text-rose-700 border-rose-200" },
  trung_binh: { chu: "Vừa", lop: "bg-amber-50 text-amber-700 border-amber-200" },
  thap: { chu: "Thấp", lop: "bg-slate-100 text-slate-600 border-slate-200" },
};

const THU_TU_UU_TIEN = { cao: 0, trung_binh: 1, thap: 2 };

function layNgayVNLech(soNgayLech = 0) {
  return new Date(Date.now() + (7 + soNgayLech * 24) * 3600 * 1000)
    .toISOString()
    .slice(0, 10);
}

function congNgayIso(isoNgay, soNgay) {
  const [nam, thang, ngay] = String(isoNgay || layNgayVNLech(0))
    .slice(0, 10)
    .split("-")
    .map(Number);
  const dt = new Date(Date.UTC(nam, thang - 1, ngay + soNgay));
  return dt.toISOString().slice(0, 10);
}

function congThangIso(isoNgay, soThang) {
  const [nam, thang] = String(isoNgay || layNgayVNLech(0))
    .slice(0, 10)
    .split("-")
    .map(Number);
  const dt = new Date(Date.UTC(nam, thang - 1 + soThang, 1));
  return dt.toISOString().slice(0, 10);
}

function layThuHaiTuanIso(isoNgay) {
  const [nam, thang, ngay] = String(isoNgay || layNgayVNLech(0))
    .slice(0, 10)
    .split("-")
    .map(Number);
  const dt = new Date(Date.UTC(nam, thang - 1, ngay));
  const thu = dt.getUTCDay(); // 0 CN .. 6 T7
  const lui = thu === 0 ? 6 : thu - 1;
  dt.setUTCDate(dt.getUTCDate() - lui);
  return dt.toISOString().slice(0, 10);
}

function layKyMacDinhTheoLoai(loai) {
  const homNay = layNgayVNLech(0);
  if (loai === "tuan") return layThuHaiTuanIso(homNay);
  if (loai === "thang") return `${homNay.slice(0, 7)}-01`;
  return homNay;
}

function dinhDangNgayVN(isoNgay) {
  if (!isoNgay || isoNgay.length < 10) return "";
  const [nam, thang, ngay] = isoNgay.slice(0, 10).split("-");
  return `${ngay}/${thang}/${nam}`;
}

function dinhDangNhanKy(loai, ngayMucTieuIso) {
  if (!ngayMucTieuIso || ngayMucTieuIso.length < 10) return NHAN_LOAI[loai] || "Kế hoạch";
  const ngayChuan = ngayMucTieuIso.slice(0, 10);
  const [nam, thang, ngay] = ngayChuan.split("-");
  if (loai === "tuan") {
    const tuanNay = layKyMacDinhTheoLoai("tuan");
    if (ngayChuan === tuanNay) return `Tuần này (từ ${ngay}/${thang})`;
    if (ngayChuan === congNgayIso(tuanNay, 7)) return `Tuần sau (từ ${ngay}/${thang})`;
    if (ngayChuan === congNgayIso(tuanNay, -7)) return `Tuần trước (từ ${ngay}/${thang})`;
    return `Tuần từ ${ngay}/${thang}/${nam}`;
  }
  if (loai === "thang") {
    return `Tháng ${Number(thang)}/${nam}`;
  }
  const homNay = layNgayVNLech(0);
  if (ngayChuan === homNay) return `Hôm nay • ${ngay}/${thang}/${nam}`;
  if (ngayChuan === congNgayIso(homNay, 1)) return `Ngày mai • ${ngay}/${thang}/${nam}`;
  if (ngayChuan === congNgayIso(homNay, -1)) return `Hôm qua • ${ngay}/${thang}/${nam}`;
  const dt = new Date(Date.UTC(Number(nam), Number(thang) - 1, Number(ngay)));
  const thuNames = ["CN", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7"];
  return `${thuNames[dt.getUTCDay()]} • ${ngay}/${thang}/${nam}`;
}

function dinhDangKhungGio(batDau, ketThuc) {
  if (batDau && ketThuc) return `${batDau} – ${ketThuc}`;
  if (batDau) return `Từ ${batDau}`;
  if (ketThuc) return `Đến ${ketThuc}`;
  return "";
}

function sapXepVaTinhTienDo(danhSach) {
  danhSach.sort((a, b) => {
    if (Boolean(a.da_hoan_thanh) !== Boolean(b.da_hoan_thanh)) {
      return a.da_hoan_thanh ? 1 : -1;
    }
    const cmpNgay = String(a.ngay_muc_tieu || "").localeCompare(String(b.ngay_muc_tieu || ""));
    if (cmpNgay !== 0) return cmpNgay;
    const coGioA = a.gio_bat_dau ? 0 : 1;
    const coGioB = b.gio_bat_dau ? 0 : 1;
    if (coGioA !== coGioB) return coGioA - coGioB;
    if (a.gio_bat_dau && b.gio_bat_dau) {
      const cmpGio = String(a.gio_bat_dau).localeCompare(String(b.gio_bat_dau));
      if (cmpGio !== 0) return cmpGio;
    }
    const rankA = THU_TU_UU_TIEN[a.muc_do_uu_tien] ?? 1;
    const rankB = THU_TU_UU_TIEN[b.muc_do_uu_tien] ?? 1;
    if (rankA !== rankB) return rankA - rankB;
    return Number(a.ma || 0) - Number(b.ma || 0);
  });

  const tongSo = danhSach.length;
  const daXong = danhSach.filter((item) => item.da_hoan_thanh).length;
  const tyLe = tongSo > 0 ? Math.round((daXong / tongSo) * 1000) / 10 : 0;
  return { tong_so: tongSo, da_hoan_thanh: daXong, ty_le_phan_tram: tyLe };
}

function saoChepDuLieu(duLieu) {
  return {
    loai_ke_hoach: duLieu.loai_ke_hoach,
    ngay_muc_tieu: duLieu.ngay_muc_tieu,
    tien_do: { ...duLieu.tien_do },
    danh_sach: (duLieu.danh_sach || []).map((x) => ({ ...x })),
  };
}

export function khoiTaoKeHoachUI({
  khiCoLoi,
  khiCanThongBao,
  khiMoSheet,
  khiNhoVoYeu,
  khiCapNhatKeHoach,
} = {}) {
  const cacNutLoai = document.querySelectorAll(".nut-loai-kh");
  const cacNutLoc = document.querySelectorAll(".nut-loc-kh");
  const nhanKyEl = document.getElementById("kh-nhan-ky");
  const nutNgayTruocEl = document.getElementById("kh-ngay-truoc");
  const nutNgaySauEl = document.getElementById("kh-ngay-sau");
  const nutVeHomNayEl = document.getElementById("kh-ve-hom-nay");
  const thongKeSoEl = document.getElementById("kh-thong-ke-so");
  const thanhTienDoEl = document.getElementById("kh-thanh-tien-do");
  const bieuMauEl = document.getElementById("bieu-mau-ke-hoach");
  const inputTieuDeEl = document.getElementById("nhap-tieu-de-ke-hoach");
  const hangKhungGioEl = document.getElementById("kh-khung-gio-hang");
  const inputGioBatDauEl = document.getElementById("nhap-gio-bat-dau-kh");
  const inputGioKetThucEl = document.getElementById("nhap-gio-ket-thuc-kh");
  const nutXoaGioFormEl = document.getElementById("kh-xoa-gio-form");
  const selectUuTienEl = document.getElementById("chon-uu-tien-ke-hoach");
  const inputMoTaEl = document.getElementById("nhap-mo-ta-ke-hoach");
  const nutLuuEl = document.getElementById("nut-luu-ke-hoach");
  const dsKeHoachEl = document.getElementById("danh-sach-ke-hoach");

  if (!bieuMauEl || !dsKeHoachEl) {
    return {
      taiKeHoach: async () => {},
      moHopDoiKeHoach: async () => {},
      coThaoTacDangChay: () => false,
    };
  }

  let loaiHienTai = "ngay";
  let boLocHienTai = "tat_ca";
  const ngayMucTieuTheoLoai = {
    ngay: layKyMacDinhTheoLoai("ngay"),
    tuan: layKyMacDinhTheoLoai("tuan"),
    thang: layKyMacDinhTheoLoai("thang"),
  };
  let maKeHoachDangMoDoi = null;
  let dangLuu = false;
  let soThaoTacDangChay = 0;
  let duLieuHienTai = {
    loai_ke_hoach: "ngay",
    ngay_muc_tieu: ngayMucTieuTheoLoai.ngay,
    tien_do: { tong_so: 0, da_hoan_thanh: 0, ty_le_phan_tram: 0 },
    danh_sach: [],
  };

  function capNhatNutXoaGioForm() {
    if (!nutXoaGioFormEl) return;
    const coGiaTri = Boolean(
      (inputGioBatDauEl && inputGioBatDauEl.value) ||
        (inputGioKetThucEl && inputGioKetThucEl.value)
    );
    nutXoaGioFormEl.classList.toggle("hidden", !coGiaTri);
  }

  if (inputGioBatDauEl) {
    inputGioBatDauEl.addEventListener("input", capNhatNutXoaGioForm);
  }
  if (inputGioKetThucEl) {
    inputGioKetThucEl.addEventListener("input", capNhatNutXoaGioForm);
  }
  if (nutXoaGioFormEl) {
    nutXoaGioFormEl.addEventListener("click", () => {
      if (inputGioBatDauEl) inputGioBatDauEl.value = "";
      if (inputGioKetThucEl) inputGioKetThucEl.value = "";
      capNhatNutXoaGioForm();
    });
  }

  function capNhatNutDieuKhien() {
    cacNutLoai.forEach((nut) => {
      const dangChon = nut.dataset.loaiKh === loaiHienTai;
      nut.className = dangChon
        ? "nut-loai-kh flex-1 rounded-xl bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition"
        : "nut-loai-kh flex-1 rounded-xl bg-transparent px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-white/80";
    });
    cacNutLoc.forEach((nut) => {
      const dangChon = nut.dataset.locKh === boLocHienTai;
      nut.className = dangChon
        ? "nut-loc-kh rounded-lg bg-chu_dao-600 px-2.5 py-1 text-xs font-semibold text-white"
        : "nut-loc-kh rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600";
    });
    if (hangKhungGioEl) {
      hangKhungGioEl.classList.toggle("hidden", loaiHienTai !== "ngay");
    }
    if (nutVeHomNayEl) {
      const kyHienTai = ngayMucTieuTheoLoai[loaiHienTai];
      const kyMacDinh = layKyMacDinhTheoLoai(loaiHienTai);
      nutVeHomNayEl.textContent =
        loaiHienTai === "tuan"
          ? "Tuần này"
          : loaiHienTai === "thang"
            ? "Tháng này"
            : "Hôm nay";
      nutVeHomNayEl.classList.toggle("hidden", kyHienTai === kyMacDinh);
    }
    if (inputTieuDeEl) {
      inputTieuDeEl.placeholder = PLACEHOLDER_THEO_LOAI[loaiHienTai] || "Nhập kế hoạch mới...";
    }
  }

  function veTienDo(duLieu) {
    const tienDo = duLieu?.tien_do || { tong_so: 0, da_hoan_thanh: 0, ty_le_phan_tram: 0 };
    const thanhBocEl = document.getElementById("kh-thanh-tien-do-boc");
    if (nhanKyEl) {
      nhanKyEl.textContent = dinhDangNhanKy(loaiHienTai, duLieu?.ngay_muc_tieu);
    }
    if (thongKeSoEl) {
      thongKeSoEl.textContent = `${tienDo.da_hoan_thanh}/${tienDo.tong_so} (${tienDo.ty_le_phan_tram}%)`;
    }
    if (thanhBocEl) {
      thanhBocEl.classList.toggle("hidden", Number(tienDo.tong_so || 0) === 0);
    }
    if (thanhTienDoEl) {
      const tyLe = Math.max(0, Math.min(100, Number(tienDo.ty_le_phan_tram) || 0));
      thanhTienDoEl.style.width = `${tyLe}%`;
      thanhTienDoEl.className =
        tyLe === 100 && tienDo.tong_so > 0
          ? "h-full rounded-full bg-emerald-500 transition-all duration-300"
          : "h-full rounded-full bg-chu_dao-600 transition-all duration-300";
    }
  }

  function taoNutHanhDongNho(nhan, lopCss, xuLyClick, thongBaoXacNhan = null) {
    const nut = document.createElement("button");
    nut.type = "button";
    nut.className = lopCss;
    nut.textContent = nhan;
    nut.addEventListener("click", async () => {
      if (thongBaoXacNhan && !window.confirm(thongBaoXacNhan)) {
        return;
      }
      await xuLyClick();
    });
    return nut;
  }

  async function chayThaoTacLacQuan(capNhatCucBo, goiMayChu, thongBaoThanhCong = null) {
    const banLuu = saoChepDuLieu(duLieuHienTai);
    capNhatCucBo(duLieuHienTai);
    duLieuHienTai.tien_do = sapXepVaTinhTienDo(duLieuHienTai.danh_sach);
    veDanhSach(duLieuHienTai);

    if (thongBaoThanhCong && khiCanThongBao) {
      khiCanThongBao(thongBaoThanhCong);
    }

    soThaoTacDangChay += 1;
    try {
      const ketQua = await goiMayChu();
      if (ketQua && typeof ketQua === "object" && "ma" in ketQua) {
        const idx = duLieuHienTai.danh_sach.findIndex((item) => item.ma === ketQua.ma);
        if (idx !== -1) {
          const hopBoLoc =
            boLocHienTai === "tat_ca" ||
            (boLocHienTai === "chua_xong" && !ketQua.da_hoan_thanh) ||
            (boLocHienTai === "da_xong" && ketQua.da_hoan_thanh);
          const kyDangXem = ngayMucTieuTheoLoai[loaiHienTai];
          const hopKy =
            !kyDangXem || !ketQua.ngay_muc_tieu || ketQua.ngay_muc_tieu === kyDangXem;
          if (hopBoLoc && hopKy && ketQua.loai_ke_hoach === loaiHienTai) {
            duLieuHienTai.danh_sach[idx] = ketQua;
          } else {
            duLieuHienTai.danh_sach.splice(idx, 1);
          }
          duLieuHienTai.tien_do = sapXepVaTinhTienDo(duLieuHienTai.danh_sach);
          veDanhSach(duLieuHienTai);
        }
      }
    } catch (loi) {
      duLieuHienTai = banLuu;
      veDanhSach(duLieuHienTai);
      if (khiCoLoi) khiCoLoi(loi.message);
    } finally {
      soThaoTacDangChay = Math.max(0, soThaoTacDangChay - 1);
    }
  }

  function veDanhSach(duLieu) {
    const homNayIso = layNgayVNLech(0);
    const ngayMaiIso = layNgayVNLech(1);
    const kyDangXem = ngayMucTieuTheoLoai[loaiHienTai];
    veTienDo({
      ...duLieu,
      ngay_muc_tieu: duLieu?.ngay_muc_tieu || kyDangXem,
    });

    dsKeHoachEl.innerHTML = "";
    const danhSach = duLieu?.danh_sach || [];

    if (danhSach.length === 0) {
      dsKeHoachEl.appendChild(
        taoTrangThaiTrongCoHanhDong({
          bieuTuong: "📋",
          moTa:
            boLocHienTai === "da_xong"
              ? "Chưa có mục kế hoạch nào được đánh dấu xong."
              : "Chưa có mục tiêu nào trong mục này. Thêm kế hoạch để Vợ yêu nhắc khéo đúng giờ nhé!",
          nhanThem: "+ Thêm mục đầu tiên",
          khiBamThem: () => {
            if (typeof khiMoSheet === "function") khiMoSheet("ke-hoach");
          },
          khiNhoVoYeu: () => {
            if (typeof khiNhoVoYeu === "function") {
              khiNhoVoYeu("Thêm kế hoạch tối nay 20h ôn tiếng Anh");
            }
          },
        })
      );
      if (typeof khiCapNhatKeHoach === "function") {
        khiCapNhatKeHoach(duLieu, false);
      }
      return;
    }
    if (typeof khiCapNhatKeHoach === "function") {
      khiCapNhatKeHoach(duLieu, false);
    }

    danhSach.forEach((kh) => {
      const the = document.createElement("div");
      the.dataset.maKeHoach = String(kh.ma);
      the.className =
        "rounded-2xl border border-chu_dao-100 bg-white p-3.5 shadow-sm transition hover:border-chu_dao-200";

      const hangTren = document.createElement("div");
      hangTren.className = "flex items-start gap-2.5";

      const nutTick = document.createElement("button");
      nutTick.type = "button";
      nutTick.setAttribute(
        "aria-label",
        kh.da_hoan_thanh ? "Đánh dấu chưa xong" : "Đánh dấu đã hoàn thành"
      );
      nutTick.className = kh.da_hoan_thanh
        ? "mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-emerald-600 text-xs font-bold text-white transition hover:bg-emerald-700"
        : "mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border-2 border-chu_dao-300 bg-white text-xs font-bold text-transparent transition hover:border-chu_dao-600";
      nutTick.textContent = "✓";
      nutTick.addEventListener("click", () => {
        const trangThaiMoi = !kh.da_hoan_thanh;
        chayThaoTacLacQuan(
          (dl) => {
            const idx = dl.danh_sach.findIndex((item) => item.ma === kh.ma);
            if (idx === -1) return;
            if (
              (boLocHienTai === "chua_xong" && trangThaiMoi) ||
              (boLocHienTai === "da_xong" && !trangThaiMoi)
            ) {
              dl.danh_sach.splice(idx, 1);
            } else {
              dl.danh_sach[idx].da_hoan_thanh = trangThaiMoi;
            }
          },
          () => capNhatKeHoach(kh.ma, { da_hoan_thanh: trangThaiMoi })
        );
      });

      const noiDungWrap = document.createElement("div");
      noiDungWrap.className = "min-w-0 flex-1";

      const tieuDeEl = document.createElement("p");
      tieuDeEl.className = kh.da_hoan_thanh
        ? "break-words text-sm font-medium text-slate-400 line-through"
        : "break-words text-sm font-semibold text-slate-800";
      tieuDeEl.textContent = kh.tieu_de;
      noiDungWrap.appendChild(tieuDeEl);

      if (kh.mo_ta) {
        const moTaEl = document.createElement("p");
        moTaEl.className = "mt-0.5 break-words text-xs text-slate-500";
        moTaEl.textContent = kh.mo_ta;
        noiDungWrap.appendChild(moTaEl);
      }

      const hangNhan = document.createElement("div");
      hangNhan.className = "mt-1.5 flex flex-wrap items-center gap-1.5";

      const thongTinUuTien = NHAN_UU_TIEN[kh.muc_do_uu_tien] || NHAN_UU_TIEN.trung_binh;
      const nhanUuTien = document.createElement("span");
      nhanUuTien.className = `rounded-full border px-2 py-0.5 text-[11px] font-medium ${thongTinUuTien.lop}`;
      nhanUuTien.textContent = thongTinUuTien.chu;
      hangNhan.appendChild(nhanUuTien);

      const chuoiKhungGio = dinhDangKhungGio(kh.gio_bat_dau, kh.gio_ket_thuc);
      if (chuoiKhungGio) {
        const nhanGio = document.createElement("span");
        nhanGio.className =
          "rounded-full border border-chu_dao-200 bg-chu_dao-50 px-2 py-0.5 text-[11px] font-semibold text-chu_dao-700";
        nhanGio.textContent = `🕒 ${chuoiKhungGio}`;
        hangNhan.appendChild(nhanGio);
      }

      if (kh.loai_ke_hoach === "ngay" && kh.ngay_muc_tieu && kh.ngay_muc_tieu !== kyDangXem) {
        const nhanNgay = document.createElement("span");
        const laNgayMai = kh.ngay_muc_tieu === ngayMaiIso;
        const laQuaHan = kh.ngay_muc_tieu < homNayIso && !kh.da_hoan_thanh;
        nhanNgay.className = laNgayMai
          ? "rounded-full bg-chu_dao-50 px-2 py-0.5 text-[11px] font-medium text-chu_dao-700"
          : laQuaHan
            ? "rounded-full bg-rose-50 px-2 py-0.5 text-[11px] font-medium text-rose-700"
            : "rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600";
        nhanNgay.textContent = laNgayMai
          ? "Ngày mai"
          : laQuaHan
            ? `Từ ${dinhDangNgayVN(kh.ngay_muc_tieu).slice(0, 5)}`
            : dinhDangNgayVN(kh.ngay_muc_tieu);
        hangNhan.appendChild(nhanNgay);
      }

      noiDungWrap.appendChild(hangNhan);
      hangTren.append(nutTick, noiDungWrap);

      const hangNut = document.createElement("div");
      hangNut.className = "mt-2.5 flex flex-wrap items-center justify-end gap-1.5";

      const canLamHomNay =
        !kh.da_hoan_thanh &&
        (kh.loai_ke_hoach !== "ngay" || kh.ngay_muc_tieu !== homNayIso);

      let formDoiLich = null;
      if (kh.loai_ke_hoach === "ngay" && !kh.da_hoan_thanh) {
        formDoiLich = document.createElement("form");
        const dangMoSan = Number(maKeHoachDangMoDoi) === Number(kh.ma);
        formDoiLich.className = dangMoSan
          ? "mt-2.5 space-y-2 rounded-xl border border-chu_dao-200 bg-slate-50 p-2.5"
          : "mt-2.5 hidden space-y-2 rounded-xl border border-chu_dao-200 bg-slate-50 p-2.5";

        const hangNgay = document.createElement("div");
        hangNgay.className = "flex flex-wrap items-center gap-1.5";

        const nhapNgay = document.createElement("input");
        nhapNgay.type = "date";
        nhapNgay.required = true;
        nhapNgay.value = kh.ngay_muc_tieu || kyDangXem || homNayIso;
        nhapNgay.className =
          "min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700 outline-none focus:border-chu_dao-500";

        const nutChonMai = document.createElement("button");
        nutChonMai.type = "button";
        nutChonMai.className =
          "shrink-0 rounded-lg border border-chu_dao-200 bg-white px-2 py-1 text-[11px] font-medium text-chu_dao-700 hover:bg-chu_dao-50";
        nutChonMai.textContent = "Ngày mai";
        nutChonMai.addEventListener("click", () => {
          nhapNgay.value = ngayMaiIso;
        });

        hangNgay.append(nhapNgay, nutChonMai);

        const hangGio = document.createElement("div");
        hangGio.className = "flex flex-wrap items-center gap-1.5";

        const nhapBd = document.createElement("input");
        nhapBd.type = "time";
        nhapBd.value = kh.gio_bat_dau || "";
        nhapBd.ariaLabel = "Giờ bắt đầu mới";
        nhapBd.className =
          "min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700 outline-none focus:border-chu_dao-500";

        const dauGach = document.createElement("span");
        dauGach.className = "text-xs text-slate-400";
        dauGach.textContent = "–";

        const nhapKt = document.createElement("input");
        nhapKt.type = "time";
        nhapKt.value = kh.gio_ket_thuc || "";
        nhapKt.ariaLabel = "Giờ kết thúc mới";
        nhapKt.className =
          "min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700 outline-none focus:border-chu_dao-500";

        hangGio.append(nhapBd, dauGach, nhapKt);

        const hangNutLuu = document.createElement("div");
        hangNutLuu.className = "flex flex-wrap items-center gap-1.5";

        const nutLuu = document.createElement("button");
        nutLuu.type = "submit";
        nutLuu.className =
          "rounded-lg bg-chu_dao-600 px-3 py-1 text-xs font-semibold text-white hover:bg-chu_dao-700";
        nutLuu.textContent = "Lưu lịch mới";

        const nutBoGio = document.createElement("button");
        nutBoGio.type = "button";
        nutBoGio.className =
          "rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-600 hover:bg-slate-100";
        nutBoGio.textContent = "Bỏ khung giờ";
        nutBoGio.addEventListener("click", () => {
          nhapBd.value = "";
          nhapKt.value = "";
        });

        const nutDong = document.createElement("button");
        nutDong.type = "button";
        nutDong.className =
          "rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] text-slate-600 hover:bg-slate-100";
        nutDong.textContent = "Đóng";
        nutDong.addEventListener("click", () => {
          if (Number(maKeHoachDangMoDoi) === Number(kh.ma)) {
            maKeHoachDangMoDoi = null;
          }
          formDoiLich.classList.add("hidden");
        });

        hangNutLuu.append(nutLuu, nutBoGio, nutDong);
        formDoiLich.append(hangNgay, hangGio, hangNutLuu);

        formDoiLich.addEventListener("submit", (e) => {
          e.preventDefault();
          const ngayMoi = nhapNgay.value;
          const bdMoi = nhapBd.value || null;
          const ktMoi = nhapKt.value || null;
          if (!ngayMoi) {
            if (khiCoLoi) khiCoLoi("Vui lòng chọn ngày mục tiêu.");
            return;
          }
          if (bdMoi && ktMoi && ktMoi <= bdMoi) {
            if (khiCoLoi) khiCoLoi("Giờ kết thúc phải sau giờ bắt đầu.");
            return;
          }

          maKeHoachDangMoDoi = null;
          formDoiLich.classList.add("hidden");
          const xoaGio = !bdMoi && !ktMoi;
          const payload = {
            ngay_muc_tieu: ngayMoi,
            da_hoan_thanh: false,
            ...(xoaGio
              ? { xoa_khung_gio: true }
              : { gio_bat_dau: bdMoi, gio_ket_thuc: ktMoi }),
          };

          chayThaoTacLacQuan(
            (dl) => {
              const idx = dl.danh_sach.findIndex((item) => item.ma === kh.ma);
              if (idx === -1) return;
              if (kyDangXem && ngayMoi !== kyDangXem) {
                dl.danh_sach.splice(idx, 1);
              } else {
                dl.danh_sach[idx].ngay_muc_tieu = ngayMoi;
                dl.danh_sach[idx].gio_bat_dau = bdMoi;
                dl.danh_sach[idx].gio_ket_thuc = ktMoi;
              }
            },
            () => capNhatKeHoach(kh.ma, payload),
            "Đã cập nhật lịch nhắc khéo mới."
          );
        });

        hangNut.appendChild(
          taoNutHanhDongNho(
            "Dời khi khác",
            "rounded-lg border border-chu_dao-200 bg-white px-2.5 py-1 text-[11px] font-medium text-chu_dao-600 transition hover:bg-chu_dao-50",
            async () => {
              const seMo = formDoiLich.classList.contains("hidden");
              formDoiLich.classList.toggle("hidden", !seMo);
              maKeHoachDangMoDoi = seMo ? kh.ma : null;
              if (seMo) {
                nhapNgay.value = kh.ngay_muc_tieu || kyDangXem || homNayIso;
                nhapBd.value = kh.gio_bat_dau || "";
                nhapKt.value = kh.gio_ket_thuc || "";
              }
            }
          )
        );
      }

      if (canLamHomNay) {
        hangNut.appendChild(
          taoNutHanhDongNho(
            "Làm hôm nay",
            "rounded-lg border border-chu_dao-200 bg-chu_dao-50 px-2.5 py-1 text-[11px] font-semibold text-chu_dao-700 transition hover:bg-chu_dao-100",
            () =>
              chayThaoTacLacQuan(
                (dl) => {
                  const idx = dl.danh_sach.findIndex((item) => item.ma === kh.ma);
                  if (idx === -1) return;
                  if (loaiHienTai !== "ngay" || kyDangXem !== homNayIso) {
                    dl.danh_sach.splice(idx, 1);
                  } else {
                    dl.danh_sach[idx].ngay_muc_tieu = homNayIso;
                  }
                },
                () => capNhatKeHoach(kh.ma, { hanh_dong_chuyen: "lam_hom_nay" }),
                "Đã đưa vào kế hoạch Hôm nay."
              )
          )
        );
      }

      hangNut.appendChild(
        taoNutHanhDongNho(
          "Xóa",
          "rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-[11px] font-medium text-rose-600 transition hover:bg-rose-100",
          () =>
            chayThaoTacLacQuan(
              (dl) => {
                dl.danh_sach = dl.danh_sach.filter((item) => item.ma !== kh.ma);
              },
              () => xoaKeHoach(kh.ma)
            ),
          `Bạn có chắc muốn xóa kế hoạch "${kh.tieu_de}" không?`
        )
      );

      if (formDoiLich) {
        the.append(hangTren, hangNut, formDoiLich);
      } else {
        the.append(hangTren, hangNut);
      }
      dsKeHoachEl.appendChild(the);
    });
  }

  async function taiKeHoach() {
    capNhatNutDieuKhien();
    const loaiLucGoi = loaiHienTai;
    const locLucGoi = boLocHienTai;
    const kyLucGoi = ngayMucTieuTheoLoai[loaiLucGoi];
    try {
      const duLieu = await layDanhSachKeHoach(loaiLucGoi, locLucGoi, kyLucGoi);
      if (
        loaiLucGoi !== loaiHienTai ||
        locLucGoi !== boLocHienTai ||
        kyLucGoi !== ngayMucTieuTheoLoai[loaiHienTai] ||
        soThaoTacDangChay > 0
      ) {
        return;
      }
      duLieuHienTai = duLieu;
      veDanhSach(duLieuHienTai);
    } catch (loi) {
      if (khiCoLoi) khiCoLoi(loi.message);
    }
  }

  async function moHopDoiKeHoach(maKeHoach) {
    if (!maKeHoach) return;
    loaiHienTai = "ngay";
    boLocHienTai = "tat_ca";
    maKeHoachDangMoDoi = Number(maKeHoach);

    try {
      const tatCaNgay = await layDanhSachKeHoach("ngay", "tat_ca");
      const mucTim = (tatCaNgay?.danh_sach || []).find(
        (item) => Number(item.ma) === Number(maKeHoach)
      );
      if (mucTim && mucTim.ngay_muc_tieu) {
        ngayMucTieuTheoLoai.ngay = String(mucTim.ngay_muc_tieu).slice(0, 10);
      }
    } catch (_) {
      // Giữ ngày đang xem nếu lỗi tạm thời
    }

    await taiKeHoach();
    const theCanMo = dsKeHoachEl.querySelector(`[data-ma-ke-hoach="${Number(maKeHoach)}"]`);
    if (theCanMo) {
      theCanMo.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function dichChuyenKy(buoc) {
    const kyHien = ngayMucTieuTheoLoai[loaiHienTai] || layKyMacDinhTheoLoai(loaiHienTai);
    if (loaiHienTai === "tuan") {
      ngayMucTieuTheoLoai.tuan = congNgayIso(kyHien, buoc * 7);
    } else if (loaiHienTai === "thang") {
      ngayMucTieuTheoLoai.thang = congThangIso(kyHien, buoc);
    } else {
      ngayMucTieuTheoLoai.ngay = congNgayIso(kyHien, buoc);
    }
    void taiKeHoach();
  }

  if (nutNgayTruocEl) {
    nutNgayTruocEl.addEventListener("click", () => dichChuyenKy(-1));
  }
  if (nutNgaySauEl) {
    nutNgaySauEl.addEventListener("click", () => dichChuyenKy(1));
  }
  if (nutVeHomNayEl) {
    nutVeHomNayEl.addEventListener("click", () => {
      ngayMucTieuTheoLoai[loaiHienTai] = layKyMacDinhTheoLoai(loaiHienTai);
      void taiKeHoach();
    });
  }

  cacNutLoai.forEach((nut) => {
    nut.addEventListener("click", () => {
      loaiHienTai = nut.dataset.loaiKh || "ngay";
      taiKeHoach();
    });
  });

  cacNutLoc.forEach((nut) => {
    nut.addEventListener("click", () => {
      boLocHienTai = nut.dataset.locKh || "tat_ca";
      taiKeHoach();
    });
  });

  bieuMauEl.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (dangLuu) return;
    const tieuDe = inputTieuDeEl ? inputTieuDeEl.value.trim() : "";
    if (!tieuDe) return;

    const loaiTao = loaiHienTai;
    const ngayTao = ngayMucTieuTheoLoai[loaiTao];
    const gioBatDau =
      loaiTao === "ngay" && inputGioBatDauEl && inputGioBatDauEl.value
        ? inputGioBatDauEl.value
        : null;
    const gioKetThuc =
      loaiTao === "ngay" && inputGioKetThucEl && inputGioKetThucEl.value
        ? inputGioKetThucEl.value
        : null;
    if (gioBatDau && gioKetThuc && gioKetThuc <= gioBatDau) {
      if (khiCoLoi) khiCoLoi("Giờ kết thúc phải sau giờ bắt đầu.");
      return;
    }

    dangLuu = true;
    soThaoTacDangChay += 1;
    const nhanCu = nutLuuEl ? nutLuuEl.textContent : "Thêm kế hoạch";
    if (nutLuuEl) {
      nutLuuEl.disabled = true;
      nutLuuEl.textContent = "Đang lưu...";
    }
    try {
      const keHoachMoi = await taoKeHoach({
        tieu_de: tieuDe,
        loai_ke_hoach: loaiTao,
        ngay_muc_tieu: ngayTao,
        gio_bat_dau: gioBatDau,
        gio_ket_thuc: gioKetThuc,
        muc_do_uu_tien: selectUuTienEl ? selectUuTienEl.value : "trung_binh",
        mo_ta: inputMoTaEl && inputMoTaEl.value.trim() ? inputMoTaEl.value.trim() : null,
      });
      if (inputTieuDeEl) inputTieuDeEl.value = "";
      if (inputMoTaEl) inputMoTaEl.value = "";
      if (inputGioBatDauEl) inputGioBatDauEl.value = "";
      if (inputGioKetThucEl) inputGioKetThucEl.value = "";
      capNhatNutXoaGioForm();
      if (
        loaiTao === loaiHienTai &&
        ngayTao === ngayMucTieuTheoLoai[loaiHienTai] &&
        boLocHienTai !== "da_xong"
      ) {
        duLieuHienTai.danh_sach.push(keHoachMoi);
        duLieuHienTai.tien_do = sapXepVaTinhTienDo(duLieuHienTai.danh_sach);
        veDanhSach(duLieuHienTai);
      }
      if (typeof khiCapNhatKeHoach === "function") {
        khiCapNhatKeHoach(duLieuHienTai, true);
      }
    } catch (loi) {
      if (khiCoLoi) khiCoLoi(loi.message);
    } finally {
      soThaoTacDangChay = Math.max(0, soThaoTacDangChay - 1);
      dangLuu = false;
      if (nutLuuEl) {
        nutLuuEl.disabled = false;
        nutLuuEl.textContent = nhanCu;
      }
    }
  });

  capNhatNutDieuKhien();
  return {
    taiKeHoach,
    moHopDoiKeHoach,
    coThaoTacDangChay: () => soThaoTacDangChay > 0,
  };
}
