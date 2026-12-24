/* Sub-tab Thống kê Chi tiêu & Ngân sách tháng (Chart.js + Light/Dark Mode) */

import {
  capNhatChiTieu,
  capNhatChiTieuDinhKy,
  capNhatNganSachChiTieu,
  ghiDinhKyThangNay,
  layDanhSachChiTieuDinhKy,
  layThongKeChiTieu,
  taoChiTieu,
  taoChiTieuDinhKy,
  xoaChiTieu,
  xoaChiTieuDinhKy,
} from "./giao_tiep_api.js";
import { taoTrangThaiTrongCoHanhDong } from "./trang_thai_trong.js";

export const NHAN_DANH_MUC = {
  an_uong: { ten: "Ăn uống", bieuTuong: "🍽️", mau: "#1A1AFF" },
  di_chuyen: { ten: "Di chuyển", bieuTuong: "🛵", mau: "#0EA5E9" },
  nha_cua: { ten: "Nhà cửa & Hóa đơn", bieuTuong: "🏠", mau: "#F59E0B" },
  mua_sam: { ten: "Mua sắm", bieuTuong: "🛍️", mau: "#EC4899" },
  hoc_tap: { ten: "Học tập", bieuTuong: "📚", mau: "#8B5CF6" },
  giai_tri: { ten: "Giải trí", bieuTuong: "🎬", mau: "#10B981" },
  khac: { ten: "Khác", bieuTuong: "🧾", mau: "#64748B" },
};

export function dinhDangTienVND(soTien) {
  const giaTri = Number(soTien || 0);
  return `${giaTri.toLocaleString("vi-VN")}đ`;
}

export function dinhDangNgayChiVN(ngayIso) {
  if (!ngayIso) return "";
  const homNay = new Date(Date.now() + 7 * 3600 * 1000).toISOString().slice(0, 10);
  const homQua = new Date(Date.now() - 17 * 3600 * 1000).toISOString().slice(0, 10);
  if (ngayIso === homNay) return "Hôm nay";
  if (ngayIso === homQua) return "Hôm qua";
  const [nam, thang, ngay] = String(ngayIso).split("-");
  if (!nam || !thang || !ngay) return ngayIso;
  return `${ngay}/${thang}`;
}

function layMauGiaoDien() {
  const laToi = document.documentElement.classList.contains("dark");
  return {
    chuNhan: laToi ? "#CBD5E1" : "#475569",
    vienLat: laToi ? "#1E293B" : "#FFFFFF",
  };
}

export function khoiTaoChiTieuUI({
  khiCoLoi,
  khiMoSheet,
  khiNhoVoYeu,
  khiCapNhatChiTieu,
} = {}) {
  const khungThang = document.getElementById("ct-thang-hien-tai");
  const nutThangTruoc = document.getElementById("ct-thang-truoc");
  const nutThangSau = document.getElementById("ct-thang-sau");
  const nutVeThangNay = document.getElementById("ct-ve-thang-nay");
  const badgeTyLe = document.getElementById("ct-ty-le-badge");
  const nhanTongThang = document.getElementById("ct-tong-thang");
  const nhanHanMuc = document.getElementById("ct-han-muc");
  const thanhTienDo = document.getElementById("ct-thanh-tien-do");
  const nhanHomNay = document.getElementById("ct-hom-nay");
  const nhanConLai = document.getElementById("ct-con-lai");
  const nhanAnToanNgay = document.getElementById("ct-an-toan-ngay");
  const nhanNgayConLai = document.getElementById("ct-ngay-con-lai");
  const nutXuatCsv = document.getElementById("ct-nut-xuat-csv");

  const nutThemDinhKy = document.getElementById("ct-nut-them-dinh-ky");
  const danhSachDinhKyEl = document.getElementById("ct-danh-sach-dinh-ky");
  const formDinhKy = document.getElementById("ct-form-dinh-ky");
  const inputDkMoTa = document.getElementById("ct-dk-mo-ta");
  const inputDkSoTien = document.getElementById("ct-dk-so-tien");
  const selectDkDanhMuc = document.getElementById("ct-dk-danh-muc");
  const inputDkNgay = document.getElementById("ct-dk-ngay");
  const checkDkTuDong = document.getElementById("ct-dk-tu-dong");

  const nutSuaHanMuc = document.getElementById("ct-nut-sua-han-muc");
  const formHanMuc = document.getElementById("ct-form-han-muc");
  const inputHanMuc = document.getElementById("ct-nhap-han-muc");
  const nutHuyHanMuc = document.getElementById("ct-huy-han-muc");

  const canvasBieuDo = document.getElementById("bieu-do-chi-tieu");
  const khungTrongDanhMuc = document.getElementById("ct-danh-muc-trong");
  const danhSachDanhMuc = document.getElementById("ct-danh-sach-danh-muc");

  const nutGhiNhanh = document.getElementById("ct-nut-ghi-nhanh");
  const formGhiNhanh = document.getElementById("ct-form-ghi-nhanh");
  const nutHuyGhiNhanh = document.getElementById("ct-huy-ghi-nhanh");
  const inputSoTien = document.getElementById("ct-nhap-so-tien");
  const selectDanhMuc = document.getElementById("ct-chon-danh-muc");
  const inputMoTa = document.getElementById("ct-nhap-mo-ta");
  const inputNgayChi = document.getElementById("ct-nhap-ngay");
  const danhSachGiaoDich = document.getElementById("ct-danh-sach-giao-dich");

  let bieuDoChiTieu = null;
  let duLieuGanNhat = null;

  function homNayVN() {
    return new Date(Date.now() + 7 * 3600 * 1000).toISOString().slice(0, 10);
  }

  function congThangStr(thangNam, buoc) {
    const [n, t] = thangNam.split("-").map(Number);
    const tong = n * 12 + (t - 1) + buoc;
    const namMoi = Math.floor(tong / 12);
    const thangMoi = (tong % 12) + 1;
    return `${namMoi}-${String(thangMoi).padStart(2, "0")}`;
  }

  let thangDangXem = homNayVN().slice(0, 7);

  if (inputNgayChi && !inputNgayChi.value) {
    inputNgayChi.value = homNayVN();
  }

  function veBieuDoDanhMuc(theoDanhMuc) {
    if (!canvasBieuDo || !window.Chart) return;
    if (bieuDoChiTieu) {
      bieuDoChiTieu.destroy();
      bieuDoChiTieu = null;
    }
    if (!theoDanhMuc || theoDanhMuc.length === 0) return;

    const mauUI = layMauGiaoDien();
    bieuDoChiTieu = new window.Chart(canvasBieuDo, {
      type: "doughnut",
      data: {
        labels: theoDanhMuc.map((m) => m.ten_hien_thi),
        datasets: [
          {
            data: theoDanhMuc.map((m) => m.tong_tien),
            backgroundColor: theoDanhMuc.map(
              (m) => (NHAN_DANH_MUC[m.danh_muc] || NHAN_DANH_MUC.khac).mau
            ),
            borderColor: mauUI.vienLat,
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "62%",
        plugins: {
          legend: {
            position: "bottom",
            labels: {
              boxWidth: 10,
              padding: 10,
              color: mauUI.chuNhan,
              font: { size: 11 },
            },
          },
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.label}: ${dinhDangTienVND(ctx.raw)}`,
            },
          },
        },
      },
    });
  }

  function veDanhSachDanhMuc(theoDanhMuc) {
    if (!danhSachDanhMuc || !khungTrongDanhMuc) return;
    danhSachDanhMuc.innerHTML = "";
    if (!theoDanhMuc || theoDanhMuc.length === 0) {
      khungTrongDanhMuc.classList.remove("hidden");
      if (canvasBieuDo && canvasBieuDo.parentElement) {
        canvasBieuDo.parentElement.classList.add("hidden");
      }
      return;
    }
    khungTrongDanhMuc.classList.add("hidden");
    if (canvasBieuDo && canvasBieuDo.parentElement) {
      canvasBieuDo.parentElement.classList.remove("hidden");
    }

    theoDanhMuc.forEach((muc) => {
      const info = NHAN_DANH_MUC[muc.danh_muc] || NHAN_DANH_MUC.khac;
      const dong = document.createElement("div");
      dong.className = "space-y-1";

      const hangTren = document.createElement("div");
      hangTren.className = "flex items-center justify-between text-xs";
      const ten = document.createElement("span");
      ten.className = "font-medium text-slate-700";
      ten.textContent = `${info.bieuTuong} ${muc.ten_hien_thi} (${muc.ty_le_phan_tram}%)`;
      const tien = document.createElement("span");
      tien.className = "font-semibold text-slate-800";
      tien.textContent = dinhDangTienVND(muc.tong_tien);
      hangTren.append(ten, tien);

      const thanhNgoai = document.createElement("div");
      thanhNgoai.className = "h-1.5 w-full overflow-hidden rounded-full bg-slate-100";
      const thanhTrong = document.createElement("div");
      thanhTrong.className = "h-full rounded-full transition-all";
      thanhTrong.style.width = `${Math.min(100, Math.max(4, muc.ty_le_phan_tram))}%`;
      thanhTrong.style.backgroundColor = info.mau;
      thanhNgoai.appendChild(thanhTrong);

      dong.append(hangTren, thanhNgoai);
      danhSachDanhMuc.appendChild(dong);
    });
  }

  function veDanhSachGiaoDich(giaoDich) {
    if (!danhSachGiaoDich) return;
    danhSachGiaoDich.innerHTML = "";

    if (!giaoDich || giaoDich.length === 0) {
      danhSachGiaoDich.appendChild(
        taoTrangThaiTrongCoHanhDong({
          bieuTuong: "💸",
          moTa: "Tháng này chưa có khoản chi nào. Ghi nhanh để Vợ yêu theo dõi giúp anh nhé!",
          nhanThem: "+ Thêm khoản chi đầu tiên",
          khiBamThem: () => {
            if (typeof khiMoSheet === "function") khiMoSheet("chi-tieu");
          },
          khiNhoVoYeu: () => {
            if (typeof khiNhoVoYeu === "function") {
              khiNhoVoYeu("Trưa ăn cơm 35k, gửi xe 5k");
            }
          },
        })
      );
      return;
    }

    giaoDich.forEach((item) => {
      const info = NHAN_DANH_MUC[item.danh_muc] || NHAN_DANH_MUC.khac;
      const the = document.createElement("div");
      the.className =
        "rounded-2xl border border-chu_dao-100 bg-white p-3 shadow-sm transition";

      const hangChinh = document.createElement("div");
      hangChinh.className = "flex items-start justify-between gap-2";

      const benTrai = document.createElement("div");
      benTrai.className = "min-w-0 flex-1";
      const tieuDe = document.createElement("p");
      tieuDe.className = "truncate text-xs font-semibold text-slate-800";
      tieuDe.textContent = `${info.bieuTuong} ${item.mo_ta}`;
      const phu = document.createElement("p");
      phu.className = "mt-0.5 text-[11px] text-slate-500";
      phu.textContent = `${info.ten} • ${dinhDangNgayChiVN(item.ngay_chi)}`;
      benTrai.append(tieuDe, phu);

      const benPhai = document.createElement("div");
      benPhai.className = "shrink-0 text-right";
      const soTien = document.createElement("p");
      soTien.className = "text-xs font-bold text-chu_dao-600 tabular-nums";
      soTien.textContent = dinhDangTienVND(item.so_tien);
      benPhai.appendChild(soTien);

      hangChinh.append(benTrai, benPhai);

      const hangNut = document.createElement("div");
      hangNut.className = "mt-2 flex items-center justify-end gap-1.5";
      const nutSua = document.createElement("button");
      nutSua.type = "button";
      nutSua.className =
        "rounded-lg border border-chu_dao-200 bg-white px-2 py-0.5 text-[11px] font-medium text-chu_dao-700 hover:bg-chu_dao-50";
      nutSua.textContent = "Sửa";

      const nutXoa = document.createElement("button");
      nutXoa.type = "button";
      nutXoa.className =
        "rounded-lg border border-rose-200 bg-rose-50 px-2 py-0.5 text-[11px] font-medium text-rose-600 hover:bg-rose-100";
      nutXoa.textContent = "Xóa";

      const formSua = document.createElement("form");
      formSua.className =
        "mt-2 hidden space-y-1.5 rounded-xl border border-slate-200 bg-slate-50/70 p-2";

      const suaMoTa = document.createElement("input");
      suaMoTa.type = "text";
      suaMoTa.required = true;
      suaMoTa.value = item.mo_ta;
      suaMoTa.className =
        "w-full rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-800 outline-none";

      const hangSoNgay = document.createElement("div");
      hangSoNgay.className = "grid grid-cols-2 gap-1.5";
      const suaTien = document.createElement("input");
      suaTien.type = "number";
      suaTien.min = "1000";
      suaTien.step = "1000";
      suaTien.required = true;
      suaTien.value = String(item.so_tien);
      suaTien.className =
        "w-full rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-800 outline-none";

      const suaDm = document.createElement("select");
      suaDm.className =
        "w-full rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-800 outline-none";
      Object.entries(NHAN_DANH_MUC).forEach(([maDm, thongTin]) => {
        const opt = document.createElement("option");
        opt.value = maDm;
        opt.textContent = thongTin.ten;
        if (maDm === item.danh_muc) opt.selected = true;
        suaDm.appendChild(opt);
      });
      hangSoNgay.append(suaTien, suaDm);

      const hangLuuSua = document.createElement("div");
      hangLuuSua.className = "flex items-center justify-end gap-1.5";
      const nutLuu = document.createElement("button");
      nutLuu.type = "submit";
      nutLuu.className =
        "rounded-lg bg-chu_dao-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-chu_dao-700";
      nutLuu.textContent = "Lưu";
      const nutDong = document.createElement("button");
      nutDong.type = "button";
      nutDong.className =
        "rounded-lg border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-600";
      nutDong.textContent = "Đóng";
      nutDong.addEventListener("click", () => formSua.classList.add("hidden"));
      hangLuuSua.append(nutLuu, nutDong);

      formSua.append(suaMoTa, hangSoNgay, hangLuuSua);

      nutSua.addEventListener("click", () => {
        formSua.classList.toggle("hidden");
      });

      formSua.addEventListener("submit", async (e) => {
        e.preventDefault();
        nutLuu.disabled = true;
        try {
          await capNhatChiTieu(item.ma, {
            mo_ta: suaMoTa.value.trim(),
            so_tien: Number(suaTien.value),
            danh_muc: suaDm.value,
          });
          await taiChiTieu();
        } catch (loi) {
          if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
        } finally {
          nutLuu.disabled = false;
        }
      });

      nutXoa.addEventListener("click", async () => {
        nutXoa.disabled = true;
        try {
          await xoaChiTieu(item.ma);
          await taiChiTieu();
        } catch (loi) {
          nutXoa.disabled = false;
          if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
        }
      });

      hangNut.append(nutSua, nutXoa);
      the.append(hangChinh, hangNut, formSua);
      danhSachGiaoDich.appendChild(the);
    });
  }

  function veTongQuan(duLieu) {
    duLieuGanNhat = duLieu;
    const tyLe = Number(duLieu.ty_le_phan_tram || 0);
    const thangHienTaiVN = homNayVN().slice(0, 7);
    const [namStr, thangStr] = String(duLieu.thang_nam || thangDangXem).split("-");

    if (khungThang) khungThang.textContent = `Tháng ${thangStr}/${namStr}`;
    if (nutVeThangNay) {
      nutVeThangNay.classList.toggle("hidden", duLieu.thang_nam === thangHienTaiVN);
    }
    if (nhanTongThang) nhanTongThang.textContent = dinhDangTienVND(duLieu.tong_thang_nay);
    if (nhanHanMuc) nhanHanMuc.textContent = `/ ${dinhDangTienVND(duLieu.han_muc_thang)}`;
    if (nhanHomNay) nhanHomNay.textContent = dinhDangTienVND(duLieu.tong_hom_nay);
    if (nhanConLai) {
      const conLai = Number(duLieu.con_lai || 0);
      nhanConLai.textContent =
        conLai >= 0
          ? dinhDangTienVND(conLai)
          : `Vượt ${dinhDangTienVND(Math.abs(conLai))}`;
      nhanConLai.className = `mt-0.5 text-sm font-bold tabular-nums ${
        conLai >= 0 ? "text-emerald-600" : "text-rose-600"
      }`;
    }

    if (nhanAnToanNgay && nhanNgayConLai) {
      if (duLieu.da_vuot_ngan_sach) {
        nhanAnToanNgay.textContent = "Đã vượt hạn mức tháng";
        nhanAnToanNgay.className = "font-bold text-rose-600";
        nhanNgayConLai.textContent = "";
      } else {
        nhanAnToanNgay.textContent = dinhDangTienVND(duLieu.muc_chi_an_toan_ngay || 0);
        nhanAnToanNgay.className = "font-bold text-slate-800";
        nhanNgayConLai.textContent = `(còn ${duLieu.so_ngay_con_lai ?? 0} ngày)`;
      }
    }

    let mauThanh = "bg-emerald-500";
    let mauBadge = "bg-emerald-50 text-emerald-700";
    if (tyLe >= 100) {
      mauThanh = "bg-rose-500";
      mauBadge = "bg-rose-50 text-rose-700";
    } else if (tyLe >= 80) {
      mauThanh = "bg-amber-500";
      mauBadge = "bg-amber-50 text-amber-700";
    }

    if (badgeTyLe) {
      badgeTyLe.textContent = `${tyLe}%`;
      badgeTyLe.className = `rounded-full px-2 py-0.5 text-[11px] font-bold ${mauBadge}`;
    }
    if (thanhTienDo) {
      thanhTienDo.style.width = `${Math.min(100, Math.max(0, tyLe))}%`;
      thanhTienDo.className = `h-full rounded-full transition-all duration-300 ${mauThanh}`;
    }
    if (inputHanMuc && !formHanMuc?.classList.contains("flex")) {
      inputHanMuc.value = String(duLieu.han_muc_thang);
    }

    veBieuDoDanhMuc(duLieu.theo_danh_muc || []);
    veDanhSachDanhMuc(duLieu.theo_danh_muc || []);
    veDanhSachGiaoDich(duLieu.giao_dich_gan_day || []);
  }

  function veDanhSachDinhKy(danhSach) {
    if (!danhSachDinhKyEl) return;
    danhSachDinhKyEl.innerHTML = "";
    if (!danhSach || danhSach.length === 0) {
      const trong = document.createElement("p");
      trong.className = "py-2 text-center text-xs text-slate-500";
      trong.textContent = "Chưa có khoản chi định kỳ nào (tiền trọ, internet, 4G...).";
      danhSachDinhKyEl.appendChild(trong);
      return;
    }

    const thangSo = duLieuGanNhat?.thang_nam ? duLieuGanNhat.thang_nam.slice(5) : "";
    danhSach.forEach((dk) => {
      const the = document.createElement("div");
      the.className = "rounded-xl border border-slate-200 bg-slate-50/70 p-2.5 text-xs";

      const dong1 = document.createElement("div");
      dong1.className = "flex items-center justify-between gap-2";
      const tieuDe = document.createElement("p");
      tieuDe.className = "min-w-0 flex-1 truncate font-semibold text-slate-800";
      tieuDe.textContent = `${dk.mo_ta} · Ngày ${dk.ngay_trong_thang}`;
      const tien = document.createElement("span");
      tien.className = "shrink-0 font-bold text-slate-900 tabular-nums";
      tien.textContent = dinhDangTienVND(dk.so_tien);
      dong1.append(tieuDe, tien);

      const dong2 = document.createElement("div");
      dong2.className = "mt-1.5 flex items-center justify-between gap-2";
      const cheDo = document.createElement("span");
      cheDo.className =
        "rounded-full border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-medium text-slate-600";
      cheDo.textContent = dk.tu_dong_ghi ? "Tự động" : "Nhắc ghi";

      const nhomPhai = document.createElement("div");
      nhomPhai.className = "relative flex items-center gap-1.5";

      if (dk.da_ghi_thang_nay) {
        const daGhi = document.createElement("span");
        daGhi.className =
          "rounded-lg bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700";
        daGhi.textContent = `✓ Đã ghi T${thangSo || ""}`;
        nhomPhai.appendChild(daGhi);
      } else {
        const nutGhi = document.createElement("button");
        nutGhi.type = "button";
        nutGhi.className =
          "rounded-lg bg-chu_dao-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-chu_dao-700";
        nutGhi.textContent = "Ghi tháng này";
        nutGhi.addEventListener("click", async () => {
          nutGhi.disabled = true;
          try {
            await ghiDinhKyThangNay(dk.ma, {});
            await taiChiTieu();
          } catch (loi) {
            nutGhi.disabled = false;
            if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
          }
        });
        nhomPhai.appendChild(nutGhi);
      }

      const nutMenu = document.createElement("button");
      nutMenu.type = "button";
      nutMenu.className =
        "inline-flex h-7 w-7 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-200";
      nutMenu.textContent = "⋮";

      const popover = document.createElement("div");
      popover.className =
        "popover-dinh-ky hidden absolute right-0 top-8 z-20 w-24 rounded-xl border border-slate-200 bg-white p-1 shadow-lg";
      const nutSua = document.createElement("button");
      nutSua.type = "button";
      nutSua.className =
        "block w-full rounded-lg px-2.5 py-1 text-left text-[11px] font-medium text-slate-700 hover:bg-slate-100";
      nutSua.textContent = "Sửa";
      const nutXoa = document.createElement("button");
      nutXoa.type = "button";
      nutXoa.className =
        "block w-full rounded-lg px-2.5 py-1 text-left text-[11px] font-medium text-rose-600 hover:bg-rose-50";
      nutXoa.textContent = "Xóa";
      popover.append(nutSua, nutXoa);

      const formSua = document.createElement("form");
      formSua.className = "mt-2 hidden space-y-1.5 rounded-lg border border-slate-200 bg-white p-2";
      const sMoTa = document.createElement("input");
      sMoTa.type = "text";
      sMoTa.required = true;
      sMoTa.value = dk.mo_ta;
      sMoTa.className = "w-full rounded-md border border-slate-200 px-2 py-1 text-xs outline-none";
      const hangSo = document.createElement("div");
      hangSo.className = "grid grid-cols-2 gap-1.5";
      const sTien = document.createElement("input");
      sTien.type = "number";
      sTien.min = "1000";
      sTien.step = "1000";
      sTien.required = true;
      sTien.value = String(dk.so_tien);
      sTien.className = "w-full rounded-md border border-slate-200 px-2 py-1 text-xs outline-none";
      const sNgay = document.createElement("input");
      sNgay.type = "number";
      sNgay.min = "1";
      sNgay.max = "31";
      sNgay.required = true;
      sNgay.value = String(dk.ngay_trong_thang);
      sNgay.className = "w-full rounded-md border border-slate-200 px-2 py-1 text-xs outline-none";
      hangSo.append(sTien, sNgay);
      const hangLuu = document.createElement("div");
      hangLuu.className = "flex justify-end gap-1.5";
      const btnLuu = document.createElement("button");
      btnLuu.type = "submit";
      btnLuu.className = "rounded-md bg-chu_dao-600 px-2.5 py-1 text-[11px] font-semibold text-white";
      btnLuu.textContent = "Lưu";
      const btnDong = document.createElement("button");
      btnDong.type = "button";
      btnDong.className = "rounded-md border border-slate-200 px-2 py-1 text-[11px] text-slate-600";
      btnDong.textContent = "Đóng";
      btnDong.addEventListener("click", () => formSua.classList.add("hidden"));
      hangLuu.append(btnLuu, btnDong);
      formSua.append(sMoTa, hangSo, hangLuu);

      nutMenu.addEventListener("click", (e) => {
        e.stopPropagation();
        const dangMo = !popover.classList.contains("hidden");
        document.querySelectorAll(".popover-dinh-ky").forEach((el) => el.classList.add("hidden"));
        if (!dangMo) popover.classList.remove("hidden");
      });

      nutSua.addEventListener("click", () => {
        popover.classList.add("hidden");
        formSua.classList.toggle("hidden");
      });

      formSua.addEventListener("submit", async (e) => {
        e.preventDefault();
        btnLuu.disabled = true;
        try {
          await capNhatChiTieuDinhKy(dk.ma, {
            mo_ta: sMoTa.value.trim(),
            so_tien: Number(sTien.value),
            ngay_trong_thang: Number(sNgay.value),
          });
          await taiChiTieu();
        } catch (loi) {
          if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
        } finally {
          btnLuu.disabled = false;
        }
      });

      nutXoa.addEventListener("click", async () => {
        popover.classList.add("hidden");
        if (!window.confirm(`Xóa khoản định kỳ "${dk.mo_ta}"?`)) return;
        try {
          await xoaChiTieuDinhKy(dk.ma);
          await taiChiTieu();
        } catch (loi) {
          if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
        }
      });

      nhomPhai.append(nutMenu, popover);
      dong2.append(cheDo, nhomPhai);
      the.append(dong1, dong2, formSua);
      danhSachDinhKyEl.appendChild(the);
    });
  }

  document.addEventListener("click", () => {
    document.querySelectorAll(".popover-dinh-ky").forEach((el) => el.classList.add("hidden"));
  });

  async function taiChiTieu() {
    try {
      const [duLieu, dsDinhKy] = await Promise.all([
        layThongKeChiTieu(thangDangXem),
        layDanhSachChiTieuDinhKy().catch(() => []),
      ]);
      veTongQuan(duLieu);
      veDanhSachDinhKy(dsDinhKy);
      if (typeof khiCapNhatChiTieu === "function") {
        khiCapNhatChiTieu(duLieu, false);
      }
    } catch (loi) {
      if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
    }
  }

  if (nutThangTruoc) {
    nutThangTruoc.addEventListener("click", async () => {
      thangDangXem = congThangStr(thangDangXem, -1);
      await taiChiTieu();
    });
  }
  if (nutThangSau) {
    nutThangSau.addEventListener("click", async () => {
      thangDangXem = congThangStr(thangDangXem, 1);
      await taiChiTieu();
    });
  }
  if (nutVeThangNay) {
    nutVeThangNay.addEventListener("click", async () => {
      thangDangXem = homNayVN().slice(0, 7);
      await taiChiTieu();
    });
  }

  if (nutXuatCsv) {
    nutXuatCsv.addEventListener("click", async () => {
      const thang = duLieuGanNhat?.thang_nam || homNayVN().slice(0, 7);
      nutXuatCsv.disabled = true;
      try {
        const res = await fetch(`/api/chi-tieu/xuat-csv?thang=${encodeURIComponent(thang)}`, {
          credentials: "include",
        });
        if (!res.ok) {
          throw new Error("Không xuất được file CSV.");
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `chi_tieu_${thang}.csv`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      } catch (loi) {
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      } finally {
        nutXuatCsv.disabled = false;
      }
    });
  }

  if (nutThemDinhKy) {
    nutThemDinhKy.addEventListener("click", () => {
      if (typeof khiMoSheet === "function") {
        khiMoSheet("chi-tieu-dinh-ky");
      }
    });
  }

  if (formDinhKy) {
    formDinhKy.addEventListener("submit", async (e) => {
      e.preventDefault();
      const moTa = (inputDkMoTa?.value || "").trim();
      const soTien = Number(inputDkSoTien?.value || 0);
      const danhMuc = selectDkDanhMuc?.value || "nha_cua";
      const ngayTrongThang = Number(inputDkNgay?.value || 1);
      const tuDongGhi = Boolean(checkDkTuDong?.checked);
      if (!moTa || soTien <= 0) return;
      const nutSubmit = formDinhKy.querySelector('button[type="submit"]');
      if (nutSubmit) nutSubmit.disabled = true;
      try {
        await taoChiTieuDinhKy({
          mo_ta: moTa,
          so_tien: soTien,
          danh_muc: danhMuc,
          ngay_trong_thang: ngayTrongThang,
          tu_dong_ghi: tuDongGhi,
        });
        if (inputDkMoTa) inputDkMoTa.value = "";
        if (inputDkSoTien) inputDkSoTien.value = "";
        if (checkDkTuDong) checkDkTuDong.checked = false;
        await taiChiTieu();
        if (typeof khiCapNhatChiTieu === "function") {
          khiCapNhatChiTieu(duLieuGanNhat, true);
        }
      } catch (loi) {
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      } finally {
        if (nutSubmit) nutSubmit.disabled = false;
      }
    });
  }

  if (nutSuaHanMuc && formHanMuc) {
    nutSuaHanMuc.addEventListener("click", () => {
      if (duLieuGanNhat && inputHanMuc) {
        inputHanMuc.value = String(duLieuGanNhat.han_muc_thang);
      }
      formHanMuc.classList.toggle("hidden");
      formHanMuc.classList.toggle("flex");
    });
  }

  if (nutHuyHanMuc && formHanMuc) {
    nutHuyHanMuc.addEventListener("click", () => {
      formHanMuc.classList.add("hidden");
      formHanMuc.classList.remove("flex");
    });
  }

  if (formHanMuc) {
    formHanMuc.addEventListener("submit", async (e) => {
      e.preventDefault();
      const hanMuc = Number(inputHanMuc?.value || 0);
      if (hanMuc <= 0) return;
      try {
        await capNhatNganSachChiTieu({
          thang_nam: duLieuGanNhat?.thang_nam || null,
          han_muc_thang: hanMuc,
        });
        formHanMuc.classList.add("hidden");
        formHanMuc.classList.remove("flex");
        await taiChiTieu();
      } catch (loi) {
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      }
    });
  }

  if (nutGhiNhanh) {
    nutGhiNhanh.addEventListener("click", () => {
      if (inputNgayChi && !inputNgayChi.value) {
        inputNgayChi.value = homNayVN();
      }
      if (typeof khiMoSheet === "function") {
        khiMoSheet("chi-tieu");
      } else if (formGhiNhanh) {
        formGhiNhanh.classList.toggle("hidden");
      }
    });
  }

  if (formGhiNhanh) {
    formGhiNhanh.addEventListener("submit", async (e) => {
      e.preventDefault();
      const soTien = Number(inputSoTien?.value || 0);
      const moTa = (inputMoTa?.value || "").trim();
      const danhMuc = selectDanhMuc?.value || "khac";
      const ngayChi = inputNgayChi?.value || homNayVN();
      if (soTien <= 0 || !moTa) return;
      const nutSubmit = formGhiNhanh.querySelector('button[type="submit"]');
      if (nutSubmit) nutSubmit.disabled = true;
      try {
        await taoChiTieu({
          so_tien: soTien,
          danh_muc: danhMuc,
          mo_ta: moTa,
          ngay_chi: ngayChi,
        });
        if (inputSoTien) inputSoTien.value = "";
        if (inputMoTa) inputMoTa.value = "";
        await taiChiTieu();
        if (typeof khiCapNhatChiTieu === "function") {
          khiCapNhatChiTieu(duLieuGanNhat, true);
        }
      } catch (loi) {
        if (typeof khiCoLoi === "function") khiCoLoi(loi.message);
      } finally {
        if (nutSubmit) nutSubmit.disabled = false;
      }
    });
  }

  window.addEventListener("vo-yeu-doi-giao-dien", () => {
    if (duLieuGanNhat) {
      veBieuDoDanhMuc(duLieuGanNhat.theo_danh_muc || []);
    }
  });

  return {
    taiChiTieu,
    veLaiBieuDo: () => {
      if (duLieuGanNhat) {
        veBieuDoDanhMuc(duLieuGanNhat.theo_danh_muc || []);
      }
    },
  };
}
