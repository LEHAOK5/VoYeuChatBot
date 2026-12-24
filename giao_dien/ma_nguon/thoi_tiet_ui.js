/* Quản lý vị trí GPS & dự báo thời tiết chủ động trong hộp thoại Cài đặt */

import {
  capNhatViTriThoiTiet,
  kiemTraSapMuaChuDong,
  layThoiTietHienTai,
  timDiaDiemThoiTiet,
} from "./giao_tiep_api.js";

export function khoiTaoThoiTietUI({ khiCoLoi, khiCanThongBao, khiCoTinMoi, khiCapNhatThoiTiet }) {
  const nutBatEl = document.getElementById("cd-bat-thoi-tiet");
  const nutMoRongEl = document.getElementById("cd-mo-rong-vi-tri");
  const khungChinhEl = document.getElementById("cd-khung-chinh-vi-tri");
  const chonKhuVucEl = document.getElementById("cd-chon-khu-vuc");
  const nutLayGpsEl = document.getElementById("cd-lay-gps");
  const nhapDiaDiemEl = document.getElementById("cd-nhap-dia-diem");
  const nutTimDiaDiemEl = document.getElementById("cd-tim-dia-diem");
  const tomTatEl = document.getElementById("cd-tom-tat-thoi-tiet");

  if (nutMoRongEl && khungChinhEl) {
    nutMoRongEl.addEventListener("click", () => {
      const dangAn = khungChinhEl.classList.toggle("hidden");
      nutMoRongEl.textContent = dangAn ? "Đổi nơi" : "Thu gọn";
    });
  }

  let viTriHienTai = {
    vi_do: 10.8231,
    kinh_do: 106.6297,
    ten_vi_tri: "TP. Hồ Chí Minh",
    bat_nhac_thoi_tiet: true,
  };
  let daKiemTraKhoiDau = false;

  function capNhatNutBat() {
    if (!nutBatEl) return;
    const dangBat = Boolean(viTriHienTai.bat_nhac_thoi_tiet);
    nutBatEl.textContent = dangBat ? "Đang bật" : "Đang tắt";
    nutBatEl.className = dangBat
      ? "rounded-xl border border-chu_dao-200 bg-white px-3 py-1.5 text-xs font-semibold text-chu_dao-600 transition hover:bg-chu_dao-50"
      : "rounded-xl border border-slate-200 bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-200";
  }

  function dongBoDropdownKhuVuc() {
    if (!chonKhuVucEl) return;
    const tuyChonCu = chonKhuVucEl.querySelector('option[data-custom="true"]');
    if (tuyChonCu) tuyChonCu.remove();

    const tenHienTai = (viTriHienTai.ten_vi_tri || "").trim().toLowerCase();
    for (const opt of chonKhuVucEl.options) {
      const [, , tenOpt] = opt.value.split(",");
      if (tenOpt && tenOpt.trim().toLowerCase() === tenHienTai) {
        chonKhuVucEl.value = opt.value;
        return;
      }
    }

    const tuyChonMoi = document.createElement("option");
    tuyChonMoi.value = "__vi_tri_rieng__";
    tuyChonMoi.dataset.custom = "true";
    const viDo = Number(viTriHienTai.vi_do || 0).toFixed(2);
    const kinhDo = Number(viTriHienTai.kinh_do || 0).toFixed(2);
    tuyChonMoi.textContent = `${viTriHienTai.ten_vi_tri || "Vị trí hiện tại"} (${viDo}, ${kinhDo})`;
    chonKhuVucEl.prepend(tuyChonMoi);
    chonKhuVucEl.value = "__vi_tri_rieng__";
  }

  function hienTomTatThoiTiet(duLieu) {
    if (typeof khiCapNhatThoiTiet === "function") {
      khiCapNhatThoiTiet(duLieu);
    }
    if (!tomTatEl) return;
    const ten = duLieu?.vi_tri?.ten_vi_tri || viTriHienTai.ten_vi_tri || "Khu vực hiện tại";
    const caNgay = duLieu?.ca_ngay;
    const sapMua = duLieu?.sap_mua;

    if (!caNgay || duLieu?.loi_ket_noi) {
      tomTatEl.textContent = `${ten}: Chưa tải được dự báo thời tiết lúc này.`;
      return;
    }

    const nhiet =
      caNgay.nhiet_do_thap !== null && caNgay.nhiet_do_cao !== null
        ? ` (${caNgay.nhiet_do_thap}–${caNgay.nhiet_do_cao}°C)`
        : "";
    let chuoi = `${ten}${nhiet}: Sáng ${caNgay.buoi_sang?.mo_ta || "--"}; Chiều ${caNgay.buoi_chieu?.mo_ta || "--"}.`;

    if (sapMua?.sap_mua && sapMua.gio_bat_dau) {
      chuoi += ` Sắp mưa lúc ${sapMua.gio_bat_dau} (~${sapMua.xac_suat_cao_nhat}%).`;
    } else if (caNgay.chieu_nay_co_mua && caNgay.gio_mua_chieu) {
      chuoi += ` Chiều khoảng ${caNgay.gio_mua_chieu} có mưa (~${caNgay.xac_suat_mua_chieu}%).`;
    }
    tomTatEl.textContent = chuoi;
  }

  async function taiThoiTiet() {
    if (tomTatEl) {
      tomTatEl.textContent = "Đang tải dự báo thời tiết...";
    }
    try {
      const duLieu = await layThoiTietHienTai();
      if (duLieu?.vi_tri) {
        viTriHienTai = { ...viTriHienTai, ...duLieu.vi_tri };
      }
      capNhatNutBat();
      dongBoDropdownKhuVuc();
      hienTomTatThoiTiet(duLieu);
    } catch (loi) {
      if (tomTatEl) {
        tomTatEl.textContent = `Không thể tải thời tiết: ${loi.message}`;
      }
    }
  }

  async function luuViTri(viDo, kinhDo, tenViTri, batNhac) {
    const ketQua = await capNhatViTriThoiTiet({
      vi_do: viDo,
      kinh_do: kinhDo,
      ten_vi_tri: tenViTri,
      bat_nhac_thoi_tiet: batNhac,
    });
    viTriHienTai = { ...viTriHienTai, ...ketQua };
    capNhatNutBat();
    dongBoDropdownKhuVuc();
    await taiThoiTiet();
  }

  async function timVaLuuDiaDiemTuOInput() {
    if (!nhapDiaDiemEl) return;
    const tuKhoa = nhapDiaDiemEl.value.trim();
    if (!tuKhoa) return;
    const nhanCu = nutTimDiaDiemEl ? nutTimDiaDiemEl.textContent : "Tìm & lưu";
    if (nutTimDiaDiemEl) {
      nutTimDiaDiemEl.disabled = true;
      nutTimDiaDiemEl.textContent = "Đang tìm...";
    }
    try {
      const ketQua = await timDiaDiemThoiTiet(tuKhoa);
      await luuViTri(
        ketQua.vi_do,
        ketQua.kinh_do,
        ketQua.ten_vi_tri,
        viTriHienTai.bat_nhac_thoi_tiet
      );
      nhapDiaDiemEl.value = "";
      if (khiCanThongBao) {
        khiCanThongBao(`Đã cập nhật khu vực thời tiết: ${ketQua.ten_vi_tri}.`);
      }
    } catch (loi) {
      if (khiCoLoi) khiCoLoi(loi.message || `Không tìm thấy địa điểm "${tuKhoa}".`);
    } finally {
      if (nutTimDiaDiemEl) {
        nutTimDiaDiemEl.disabled = false;
        nutTimDiaDiemEl.textContent = nhanCu;
      }
    }
  }

  if (nutTimDiaDiemEl) {
    nutTimDiaDiemEl.addEventListener("click", timVaLuuDiaDiemTuOInput);
  }
  if (nhapDiaDiemEl) {
    nhapDiaDiemEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        void timVaLuuDiaDiemTuOInput();
      }
    });
  }

  if (nutBatEl) {
    nutBatEl.addEventListener("click", async () => {
      try {
        const trangThaiMoi = !viTriHienTai.bat_nhac_thoi_tiet;
        await luuViTri(
          viTriHienTai.vi_do,
          viTriHienTai.kinh_do,
          viTriHienTai.ten_vi_tri,
          trangThaiMoi
        );
        if (khiCanThongBao) {
          khiCanThongBao(
            trangThaiMoi
              ? "Đã bật thông báo thời tiết chủ động."
              : "Đã tắt thông báo thời tiết chủ động."
          );
        }
      } catch (loi) {
        if (khiCoLoi) khiCoLoi(`Không lưu được cài đặt thời tiết: ${loi.message}`);
      }
    });
  }

  if (chonKhuVucEl) {
    chonKhuVucEl.addEventListener("change", async () => {
      const giaTri = chonKhuVucEl.value;
      if (!giaTri || giaTri === "__vi_tri_rieng__") return;
      const parts = giaTri.split(",");
      if (parts.length < 3) return;
      const viDo = Number(parts[0]);
      const kinhDo = Number(parts[1]);
      const ten = parts.slice(2).join(",").trim();
      try {
        await luuViTri(viDo, kinhDo, ten, viTriHienTai.bat_nhac_thoi_tiet);
        if (khiCanThongBao) {
          khiCanThongBao(`Đã cập nhật khu vực thời tiết: ${ten}.`);
        }
      } catch (loi) {
        if (khiCoLoi) khiCoLoi(`Không cập nhật được khu vực: ${loi.message}`);
      }
    });
  }

  if (nutLayGpsEl) {
    nutLayGpsEl.addEventListener("click", () => {
      if (!("geolocation" in navigator)) {
        if (khiCoLoi) khiCoLoi("Trình duyệt chưa hỗ trợ định vị GPS, anh chọn khu vực giúp em nhé.");
        return;
      }

      const nhanCu = nutLayGpsEl.textContent;
      nutLayGpsEl.disabled = true;
      nutLayGpsEl.textContent = "Đang định vị...";

      navigator.geolocation.getCurrentPosition(
        async (pos) => {
          try {
            const viDo = Number(pos.coords.latitude.toFixed(4));
            const kinhDo = Number(pos.coords.longitude.toFixed(4));
            await luuViTri(viDo, kinhDo, "", viTriHienTai.bat_nhac_thoi_tiet);
            if (khiCanThongBao) {
              khiCanThongBao(`Đã lưu vị trí GPS: ${viTriHienTai.ten_vi_tri}.`);
            }
          } catch (loi) {
            if (khiCoLoi) khiCoLoi(`Không lưu được vị trí GPS: ${loi.message}`);
          } finally {
            nutLayGpsEl.disabled = false;
            nutLayGpsEl.textContent = nhanCu;
          }
        },
        (err) => {
          nutLayGpsEl.disabled = false;
          nutLayGpsEl.textContent = nhanCu;
          let lyDo = "Không lấy được GPS lúc này.";
          if (err && err.code === 1) {
            lyDo = "Anh đang tắt quyền vị trí, hãy chọn hoặc nhập tên tỉnh/thành phố bên cạnh nhé.";
          } else if (err && err.code === 3) {
            lyDo = "Quá thời gian lấy GPS, anh thử lại hoặc nhập tên tỉnh/thành phố nhé.";
          }
          if (khiCoLoi) khiCoLoi(lyDo);
        },
        { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 }
      );
    });
  }

  async function dongBoGpsNeuDaCapQuyen() {
    if (!("permissions" in navigator) || !("geolocation" in navigator)) return;
    try {
      const quyen = await navigator.permissions.query({ name: "geolocation" });
      if (quyen.state !== "granted") return;

      const hienTai = await layThoiTietHienTai();
      const viTriCu = hienTai?.vi_tri || viTriHienTai;
      await new Promise((resolve) => {
        navigator.geolocation.getCurrentPosition(
          async (pos) => {
            try {
              const viDo = Number(pos.coords.latitude.toFixed(4));
              const kinhDo = Number(pos.coords.longitude.toFixed(4));
              const chenh = Math.hypot((viTriCu.vi_do || 0) - viDo, (viTriCu.kinh_do || 0) - kinhDo);
              if (chenh > 0.03) {
                await capNhatViTriThoiTiet({
                  vi_do: viDo,
                  kinh_do: kinhDo,
                  ten_vi_tri: "",
                  bat_nhac_thoi_tiet: Boolean(viTriCu.bat_nhac_thoi_tiet ?? true),
                });
              }
            } catch (_) {
              // Bỏ qua nếu cập nhật ngầm chưa thành công
            } finally {
              resolve();
            }
          },
          () => resolve(),
          { enableHighAccuracy: false, timeout: 5000, maximumAge: 1800000 }
        );
      });
    } catch (_) {
      // Bỏ qua nếu trình duyệt không hỗ trợ Permissions API
    }
  }

  async function kiemTraChuDongKhiMoApp() {
    if (daKiemTraKhoiDau) return;
    daKiemTraKhoiDau = true;
    try {
      await dongBoGpsNeuDaCapQuyen();
      const ketQua = await kiemTraSapMuaChuDong();
      if (ketQua && (ketQua.trang_thai === "da_nhac" || ketQua.trang_thai === "da_gui") && khiCoTinMoi) {
        await khiCoTinMoi(ketQua);
      }
    } catch (_) {
      // Bỏ qua lỗi mạng tạm thời khi tự động kiểm tra lúc mở app
    }
  }

  return {
    taiThoiTiet,
    kiemTraChuDongKhiMoApp,
  };
}
