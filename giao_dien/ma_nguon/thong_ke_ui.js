/* Quản lý tab Thống kê tiến độ thói quen với Chart.js */

import { khoiTaoChiTieuUI } from "./chi_tieu_ui.js";
import { layThongKeThoiQuen } from "./giao_tiep_api.js";

export function khoiTaoThongKeUI({
  khiCoLoi,
  khiMoSheet,
  khiNhoVoYeu,
  khiCapNhatChiTieu,
  khiChuyenMucCon,
}) {
  const cacNutMucTk = document.querySelectorAll(".nut-muc-tk");
  const panelThoiQuen = document.getElementById("tk-panel-thoi-quen");
  const panelChiTieu = document.getElementById("tk-panel-chi-tieu");
  const chiTieuUI = khoiTaoChiTieuUI({
    khiCoLoi,
    khiMoSheet,
    khiNhoVoYeu,
    khiCapNhatChiTieu,
  });
  let mucDangChon = "thoi-quen";

  const cacNutPhamVi = document.querySelectorAll(".nut-pham-vi-tk");
  const tyLeTbEl = document.getElementById("tk-ty-le-tb");
  const luotXongEl = document.getElementById("tk-luot-xong");
  const kyLucEl = document.getElementById("tk-ky-luc");
  const khoangNgayEl = document.getElementById("tk-khoang-ngay");
  const trongEl = document.getElementById("tk-trang-thai-trong");
  const khungBieuDoEl = document.getElementById("tk-khung-bieu-do");
  const canvasXuHuong = document.getElementById("bieu-do-xu-huong");
  const canvasThoiQuen = document.getElementById("bieu-do-thoi-quen");

  let phamViHienTai = "tuan";
  let chartXuHuong = null;
  let chartThoiQuen = null;
  let duLieuGanNhat = null;

  function layMauGiaoDien() {
    const laToi = document.documentElement.classList.contains("dark");
    return {
      chu: laToi ? "#94A3B8" : "#64748B",
      luoi: laToi ? "rgba(148, 163, 184, 0.14)" : "rgba(148, 163, 184, 0.18)",
      duong: laToi ? "#818CF8" : "#1A1AFF",
      nenDuong: laToi ? "rgba(129, 140, 248, 0.18)" : "rgba(26, 26, 255, 0.12)",
      cot: laToi ? "rgba(129, 140, 248, 0.85)" : "rgba(26, 26, 255, 0.85)",
      cotHomNay: laToi ? "#3B5BFF" : "#1A1AFF",
      cotCu: laToi ? "rgba(129, 140, 248, 0.42)" : "rgba(26, 26, 255, 0.35)",
    };
  }

  function dinhDangKhoangNgayVN(tuIso, denIso) {
    if (!tuIso || !denIso) return "";
    const [n1, t1, ng1] = String(tuIso).slice(0, 10).split("-");
    const [n2, t2, ng2] = String(denIso).slice(0, 10).split("-");
    if (!n1 || !t1 || !ng1 || !n2 || !t2 || !ng2) return `${tuIso} – ${denIso}`;
    if (n1 === n2) return `${ng1}/${t1} – ${ng2}/${t2}/${n2}`;
    return `${ng1}/${t1}/${n1} – ${ng2}/${t2}/${n2}`;
  }

  function capNhatNutPhamVi() {
    cacNutPhamVi.forEach((nut) => {
      const dangChon = nut.dataset.phamVi === phamViHienTai;
      nut.className = dangChon
        ? "nut-pham-vi-tk rounded-lg bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white transition"
        : "nut-pham-vi-tk rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-200";
    });
  }

  function veBieuDoXuHuong(theoNgay) {
    if (!canvasXuHuong || typeof window.Chart !== "function") return;
    const nhan = theoNgay.map((d) => d.nhan_ngay);
    const giaTri = theoNgay.map((d) => d.ty_le_phan_tram);
    const mau = layMauGiaoDien();
    const mauCot = giaTri.map((_, idx) => (idx === giaTri.length - 1 ? mau.cotHomNay : mau.cotCu));

    if (chartXuHuong) {
      chartXuHuong.data.labels = nhan;
      chartXuHuong.data.datasets[0].data = giaTri;
      chartXuHuong.data.datasets[0].backgroundColor = mauCot;
      chartXuHuong.options.scales.y.ticks.color = mau.chu;
      chartXuHuong.options.scales.y.grid.color = mau.luoi;
      chartXuHuong.options.scales.x.ticks.color = mau.chu;
      chartXuHuong.update();
      chartXuHuong.resize();
      return;
    }

    chartXuHuong = new window.Chart(canvasXuHuong.getContext("2d"), {
      type: "bar",
      data: {
        labels: nhan,
        datasets: [
          {
            label: "Tỷ lệ hoàn thành (%)",
            data: giaTri,
            backgroundColor: mauCot,
            borderRadius: 6,
            borderSkipped: false,
            maxBarThickness: 28,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => ` ${ctx.parsed.y}% hoàn thành`,
            },
          },
        },
        scales: {
          y: {
            min: 0,
            max: 100,
            ticks: {
              color: mau.chu,
              stepSize: 25,
              callback: (val) => `${val}%`,
              font: { size: 11 },
            },
            grid: { color: mau.luoi },
          },
          x: {
            ticks: {
              color: mau.chu,
              maxRotation: 0,
              autoSkip: true,
              maxTicksLimit: 8,
              font: { size: 11 },
            },
            grid: { display: false },
          },
        },
      },
    });
  }

  function veBieuDoThoiQuen(theoThoiQuen) {
    if (!canvasThoiQuen || typeof window.Chart !== "function") return;
    const nhan = theoThoiQuen.map((t) =>
      t.ten_thoi_quen.length > 22 ? `${t.ten_thoi_quen.slice(0, 21)}…` : t.ten_thoi_quen
    );
    const giaTri = theoThoiQuen.map((t) => t.ty_le_phan_tram);
    const mau = layMauGiaoDien();

    if (chartThoiQuen) {
      chartThoiQuen.data.labels = nhan;
      chartThoiQuen.data.datasets[0].data = giaTri;
      chartThoiQuen.data.datasets[0].backgroundColor = mau.cot;
      chartThoiQuen.options.scales.x.ticks.color = mau.chu;
      chartThoiQuen.options.scales.x.grid.color = mau.luoi;
      chartThoiQuen.options.scales.y.ticks.color = mau.chu;
      chartThoiQuen.update();
      chartThoiQuen.resize();
      return;
    }

    chartThoiQuen = new window.Chart(canvasThoiQuen.getContext("2d"), {
      type: "bar",
      data: {
        labels: nhan,
        datasets: [
          {
            label: "Tỷ lệ duy trì (%)",
            data: giaTri,
            backgroundColor: mau.cot,
            borderRadius: 6,
            maxBarThickness: 24,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const muc = theoThoiQuen[ctx.dataIndex];
                if (!muc) return ` ${ctx.parsed.x}%`;
                return ` ${ctx.parsed.x}% (${muc.so_ngay_hoan_thanh}/${muc.tong_ngay} ngày)`;
              },
            },
          },
        },
        scales: {
          x: {
            min: 0,
            max: 100,
            ticks: {
              color: mau.chu,
              stepSize: 25,
              callback: (val) => `${val}%`,
              font: { size: 11 },
            },
            grid: { color: mau.luoi },
          },
          y: {
            ticks: { color: mau.chu, font: { size: 11 } },
            grid: { display: false },
          },
        },
      },
    });
  }

  async function taiThongKe() {
    try {
      const duLieu = await layThongKeThoiQuen(phamViHienTai);
      duLieuGanNhat = duLieu;
      const tq = duLieu.tong_quan || {};

      if (tyLeTbEl) tyLeTbEl.textContent = `${tq.ty_le_trung_binh ?? 0}%`;
      if (luotXongEl) luotXongEl.textContent = `${tq.tong_luot_hoan_thanh ?? 0}`;
      if (kyLucEl) kyLucEl.textContent = `${tq.ky_luc_cao_nhat ?? 0} ngày`;
      if (khoangNgayEl && duLieu.tu_ngay && duLieu.den_ngay) {
        khoangNgayEl.textContent = dinhDangKhoangNgayVN(duLieu.tu_ngay, duLieu.den_ngay);
      }

      const coDuLieu = (tq.tong_thoi_quen ?? 0) > 0;
      if (trongEl) trongEl.classList.toggle("hidden", coDuLieu);
      if (khungBieuDoEl) khungBieuDoEl.classList.toggle("hidden", !coDuLieu);

      if (coDuLieu) {
        veBieuDoXuHuong(duLieu.theo_ngay || []);
        veBieuDoThoiQuen(duLieu.theo_thoi_quen || []);
      }
    } catch (loi) {
      if (typeof khiCoLoi === "function") {
        khiCoLoi(`Không tải được thống kê: ${loi.message}`);
      }
    }
  }

  function capNhatNutMucTk() {
    cacNutMucTk.forEach((nut) => {
      const dangChon = nut.dataset.mucTk === mucDangChon;
      nut.className = dangChon
        ? "nut-muc-tk inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition"
        : "nut-muc-tk inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-transparent px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-white/80";
    });
    if (panelThoiQuen) panelThoiQuen.classList.toggle("hidden", mucDangChon !== "thoi-quen");
    if (panelChiTieu) panelChiTieu.classList.toggle("hidden", mucDangChon !== "chi-tieu");
    if (typeof khiChuyenMucCon === "function") {
      khiChuyenMucCon(mucDangChon);
    }
  }

  async function chuyenMucCon(mucMoi) {
    const mucHopLe = mucMoi === "chi-tieu" ? "chi-tieu" : "thoi-quen";
    mucDangChon = mucHopLe;
    capNhatNutMucTk();
    if (mucDangChon === "chi-tieu") {
      await chiTieuUI.taiChiTieu();
      chiTieuUI.veLaiBieuDo();
    } else {
      await taiThongKe();
    }
  }

  cacNutMucTk.forEach((nut) => {
    nut.addEventListener("click", async () => {
      const mucMoi = nut.dataset.mucTk || "thoi-quen";
      if (mucMoi === mucDangChon) return;
      await chuyenMucCon(mucMoi);
    });
  });

  window.addEventListener("vo-yeu-doi-giao-dien", () => {
    if (duLieuGanNhat && (duLieuGanNhat.tong_quan?.tong_thoi_quen ?? 0) > 0) {
      veBieuDoXuHuong(duLieuGanNhat.theo_ngay || []);
      veBieuDoThoiQuen(duLieuGanNhat.theo_thoi_quen || []);
    }
  });

  cacNutPhamVi.forEach((nut) => {
    nut.addEventListener("click", async () => {
      const phamViMoi = nut.dataset.phamVi || "tuan";
      if (phamViMoi === phamViHienTai) return;
      phamViHienTai = phamViMoi;
      capNhatNutPhamVi();
      await taiThongKe();
    });
  });

  capNhatNutMucTk();
  capNhatNutPhamVi();

  return {
    taiThongKe: async () => {
      await Promise.all([taiThongKe(), chiTieuUI.taiChiTieu()]);
    },
    chuyenMucCon,
    layMucDangChon: () => mucDangChon,
  };
}
