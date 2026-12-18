/* Giao diện quản lý kế hoạch cá nhân theo ngày, tuần và tháng (Optimistic UI) */

import {
  capNhatKeHoach,
  layDanhSachKeHoach,
  taoKeHoach,
  xoaKeHoach,
} from "./giao_tiep_api.js";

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

function dinhDangNgayVN(isoNgay) {
  if (!isoNgay || isoNgay.length < 10) return "";
  const [nam, thang, ngay] = isoNgay.slice(0, 10).split("-");
  return `${ngay}/${thang}/${nam}`;
}

function dinhDangNhanKy(loai, ngayMucTieuIso) {
  if (!ngayMucTieuIso || ngayMucTieuIso.length < 10) return NHAN_LOAI[loai] || "Kế hoạch";
  const [nam, thang, ngay] = ngayMucTieuIso.slice(0, 10).split("-");
  if (loai === "tuan") return `Tuần này (từ ${ngay}/${thang})`;
  if (loai === "thang") return `Tháng ${Number(thang)}/${nam}`;
  return `Hôm nay • ${ngay}/${thang}/${nam}`;
}

function sapXepVaTinhTienDo(danhSach) {
  danhSach.sort((a, b) => {
    if (Boolean(a.da_hoan_thanh) !== Boolean(b.da_hoan_thanh)) {
      return a.da_hoan_thanh ? 1 : -1;
    }
    const cmpNgay = String(a.ngay_muc_tieu || "").localeCompare(String(b.ngay_muc_tieu || ""));
    if (cmpNgay !== 0) return cmpNgay;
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

export function khoiTaoKeHoachUI({ khiCoLoi, khiCanThongBao } = {}) {
  const cacNutLoai = document.querySelectorAll(".nut-loai-kh");
  const cacNutLoc = document.querySelectorAll(".nut-loc-kh");
  const nhanKyEl = document.getElementById("kh-nhan-ky");
  const thongKeSoEl = document.getElementById("kh-thong-ke-so");
  const thanhTienDoEl = document.getElementById("kh-thanh-tien-do");
  const bieuMauEl = document.getElementById("bieu-mau-ke-hoach");
  const inputTieuDeEl = document.getElementById("nhap-tieu-de-ke-hoach");
  const selectUuTienEl = document.getElementById("chon-uu-tien-ke-hoach");
  const inputMoTaEl = document.getElementById("nhap-mo-ta-ke-hoach");
  const nutLuuEl = document.getElementById("nut-luu-ke-hoach");
  const dsKeHoachEl = document.getElementById("danh-sach-ke-hoach");

  if (!bieuMauEl || !dsKeHoachEl) {
    return {
      taiKeHoach: async () => {},
      coThaoTacDangChay: () => false,
    };
  }

  let loaiHienTai = "ngay";
  let boLocHienTai = "tat_ca";
  let dangLuu = false;
  let soThaoTacDangChay = 0;
  let duLieuHienTai = {
    loai_ke_hoach: "ngay",
    ngay_muc_tieu: layNgayVNLech(0),
    tien_do: { tong_so: 0, da_hoan_thanh: 0, ty_le_phan_tram: 0 },
    danh_sach: [],
  };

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
    if (inputTieuDeEl) {
      inputTieuDeEl.placeholder = PLACEHOLDER_THEO_LOAI[loaiHienTai] || "Nhập kế hoạch mới...";
    }
  }

  function veTienDo(duLieu) {
    const tienDo = duLieu?.tien_do || { tong_so: 0, da_hoan_thanh: 0, ty_le_phan_tram: 0 };
    if (nhanKyEl) {
      nhanKyEl.textContent = dinhDangNhanKy(loaiHienTai, duLieu?.ngay_muc_tieu);
    }
    if (thongKeSoEl) {
      thongKeSoEl.textContent = `${tienDo.da_hoan_thanh}/${tienDo.tong_so} (${tienDo.ty_le_phan_tram}%)`;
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
          if (hopBoLoc && ketQua.loai_ke_hoach === loaiHienTai) {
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
    veTienDo(duLieu);

    dsKeHoachEl.innerHTML = "";
    const danhSach = duLieu?.danh_sach || [];

    if (danhSach.length === 0) {
      const trong = document.createElement("div");
      trong.className =
        "rounded-2xl border border-dashed border-chu_dao-200 bg-white/80 p-6 text-center text-sm text-slate-500";
      trong.textContent =
        boLocHienTai === "da_xong"
          ? "Chưa có mục kế hoạch nào được đánh dấu xong."
          : "Chưa có kế hoạch nào trong mục này. Hãy thêm mục tiêu mới hoặc nhắn cho Vợ yêu nhé!";
      dsKeHoachEl.appendChild(trong);
      return;
    }

    danhSach.forEach((kh) => {
      const the = document.createElement("div");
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

      if (kh.loai_ke_hoach === "ngay" && kh.ngay_muc_tieu && kh.ngay_muc_tieu !== homNayIso) {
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
      const canDoiNgayMai =
        !kh.da_hoan_thanh &&
        kh.loai_ke_hoach === "ngay" &&
        kh.ngay_muc_tieu === homNayIso;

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
                  if (loaiHienTai !== "ngay") {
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

      if (canDoiNgayMai) {
        hangNut.appendChild(
          taoNutHanhDongNho(
            "Dời ngày mai",
            "rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-600 transition hover:bg-slate-100",
            () =>
              chayThaoTacLacQuan(
                (dl) => {
                  const idx = dl.danh_sach.findIndex((item) => item.ma === kh.ma);
                  if (idx !== -1) {
                    dl.danh_sach[idx].ngay_muc_tieu = ngayMaiIso;
                  }
                },
                () => capNhatKeHoach(kh.ma, { hanh_dong_chuyen: "doi_ngay_mai" }),
                "Đã dời kế hoạch sang ngày mai."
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

      the.append(hangTren, hangNut);
      dsKeHoachEl.appendChild(the);
    });
  }

  async function taiKeHoach() {
    capNhatNutDieuKhien();
    const loaiLucGoi = loaiHienTai;
    const locLucGoi = boLocHienTai;
    try {
      const duLieu = await layDanhSachKeHoach(loaiLucGoi, locLucGoi);
      if (loaiLucGoi !== loaiHienTai || locLucGoi !== boLocHienTai || soThaoTacDangChay > 0) {
        return;
      }
      duLieuHienTai = duLieu;
      veDanhSach(duLieuHienTai);
    } catch (loi) {
      if (khiCoLoi) khiCoLoi(loi.message);
    }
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
        muc_do_uu_tien: selectUuTienEl ? selectUuTienEl.value : "trung_binh",
        mo_ta: inputMoTaEl && inputMoTaEl.value.trim() ? inputMoTaEl.value.trim() : null,
      });
      if (inputTieuDeEl) inputTieuDeEl.value = "";
      if (inputMoTaEl) inputMoTaEl.value = "";
      if (loaiTao === loaiHienTai && boLocHienTai !== "da_xong") {
        duLieuHienTai.danh_sach.push(keHoachMoi);
        duLieuHienTai.tien_do = sapXepVaTinhTienDo(duLieuHienTai.danh_sach);
        veDanhSach(duLieuHienTai);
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
    coThaoTacDangChay: () => soThaoTacDangChay > 0,
  };
}
