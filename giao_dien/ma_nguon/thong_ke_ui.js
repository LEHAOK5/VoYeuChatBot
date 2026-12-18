/* Quản lý tab Thống kê tiến độ thói quen với Chart.js */

import { layThongKeThoiQuen } from "./giao_tiep_api.js";

export function khoiTaoThongKeUI({ khiCoLoi }) {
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

    if (chartXuHuong) {
      chartXuHuong.data.labels = nhan;
      chartXuHuong.data.datasets[0].data = giaTri;
      chartXuHuong.update();
      chartXuHuong.resize();
      return;
    }

    chartXuHuong = new window.Chart(canvasXuHuong.getContext("2d"), {
      type: "line",
      data: {
        labels: nhan,
        datasets: [
          {
            label: "Tỷ lệ hoàn thành (%)",
            data: giaTri,
            borderColor: "#1A1AFF",
            backgroundColor: "rgba(26, 26, 255, 0.12)",
            borderWidth: 2.5,
            pointRadius: 3,
            pointHoverRadius: 5,
            pointBackgroundColor: "#1A1AFF",
            fill: true,
            tension: 0.32,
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
              stepSize: 25,
              callback: (val) => `${val}%`,
              font: { size: 11 },
            },
            grid: { color: "rgba(148, 163, 184, 0.18)" },
          },
          x: {
            ticks: {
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

    if (chartThoiQuen) {
      chartThoiQuen.data.labels = nhan;
      chartThoiQuen.data.datasets[0].data = giaTri;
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
            backgroundColor: "rgba(26, 26, 255, 0.85)",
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
              stepSize: 25,
              callback: (val) => `${val}%`,
              font: { size: 11 },
            },
            grid: { color: "rgba(148, 163, 184, 0.18)" },
          },
          y: {
            ticks: { font: { size: 11 } },
            grid: { display: false },
          },
        },
      },
    });
  }

  async function taiThongKe() {
    try {
      const duLieu = await layThongKeThoiQuen(phamViHienTai);
      const tq = duLieu.tong_quan || {};

      if (tyLeTbEl) tyLeTbEl.textContent = `${tq.ty_le_trung_binh ?? 0}%`;
      if (luotXongEl) luotXongEl.textContent = `${tq.tong_luot_hoan_thanh ?? 0}`;
      if (kyLucEl) kyLucEl.textContent = `${tq.ky_luc_cao_nhat ?? 0} ngày`;
      if (khoangNgayEl && duLieu.tu_ngay && duLieu.den_ngay) {
        khoangNgayEl.textContent = `${duLieu.tu_ngay} → ${duLieu.den_ngay}`;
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

  cacNutPhamVi.forEach((nut) => {
    nut.addEventListener("click", async () => {
      const phamViMoi = nut.dataset.phamVi || "tuan";
      if (phamViMoi === phamViHienTai) return;
      phamViHienTai = phamViMoi;
      capNhatNutPhamVi();
      await taiThongKe();
    });
  });

  capNhatNutPhamVi();

  return { taiThongKe };
}
