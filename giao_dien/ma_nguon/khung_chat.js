/* Quản lý hiển thị khung chat & gửi tin nhắn tới trợ lý Vợ yêu */

import { guiTinNhanTroChuyen, layLichSuTinNhan } from "./giao_tiep_api.js";
import { khoiTaoGiongNoi } from "./giong_noi.js";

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

function taoPhanTuTinNhan(tinNhan) {
  const laNguoiDung = tinNhan.vai_tro === "nguoi_dung";

  const khungNgoai = document.createElement("div");
  khungNgoai.className = `hieu-ung-tin-nhan flex ${laNguoiDung ? "justify-end" : "justify-start"}`;

  const bongChat = document.createElement("div");
  bongChat.className = laNguoiDung
    ? "max-w-[82%] rounded-2xl rounded-br-sm bg-chu_dao-600 px-3.5 py-2.5 text-sm text-white shadow-sm"
    : "max-w-[85%] rounded-2xl rounded-bl-sm border border-chu_dao-100 bg-white px-3.5 py-2.5 text-sm text-slate-800 shadow-sm";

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
  if (thoiGian) {
    const nhanGio = document.createElement("div");
    nhanGio.className = `mt-1 text-right text-[10px] ${
      laNguoiDung ? "text-chu_dao-100" : "text-slate-400"
    }`;
    nhanGio.textContent = thoiGian;
    bongChat.appendChild(nhanGio);
  }

  khungNgoai.appendChild(bongChat);
  return khungNgoai;
}

export function khoiTaoKhungChat({ khiCoCapNhatDuLieu, khiCoLoi }) {
  const danhSachEl = document.getElementById("danh-sach-tin-nhan");
  const dangTraLoiEl = document.getElementById("trang-thai-dang-tra-loi");
  const formEl = document.getElementById("bieu-mau-chat");
  const inputEl = document.getElementById("o-nhap-tin-nhan");
  const nutGuiEl = document.getElementById("nut-gui-tin-nhan");
  const nutMicroEl = document.getElementById("nut-micro");
  const trangThaiGhiAmEl = document.getElementById("trang-thai-ghi-am");
  const cacNutGoiY = document.querySelectorAll(".nut-goi-y");

  khoiTaoGiongNoi({
    inputEl,
    nutMicroEl,
    trangThaiEl: trangThaiGhiAmEl,
    khiCoLoi,
  });

  function cuonXuongCuoi() {
    danhSachEl.scrollTop = danhSachEl.scrollHeight;
  }

  function hienThiLoiChaoNeuTrong() {
    if (danhSachEl.children.length > 0) return;
    danhSachEl.appendChild(
      taoPhanTuTinNhan({
        vai_tro: "tro_ly",
        noi_dung:
          "Chào anh yêu! Em là Vợ yêu — trợ lý nhắc nhở & theo dõi thói quen hằng ngày của anh. Anh cứ nhắn cho em bất cứ lúc nào nhé!",
        thoi_gian_tao: new Date().toISOString(),
      })
    );
  }

  let chuKyCu = "";

  async function taiLichSu() {
    const ds = await layLichSuTinNhan(100);
    const chuKyMoi = `${ds.length}:${ds.length ? ds[ds.length - 1].ma : 0}`;
    if (chuKyMoi === chuKyCu && danhSachEl.children.length > 0) {
      return;
    }
    chuKyCu = chuKyMoi;

    danhSachEl.innerHTML = "";
    ds.forEach((tn) => {
      danhSachEl.appendChild(taoPhanTuTinNhan(tn));
    });
    hienThiLoiChaoNeuTrong();
    cuonXuongCuoi();
  }

  async function xuLyGui(noiDung) {
    const sach = noiDung.trim();
    if (!sach) return;

    inputEl.value = "";
    inputEl.style.height = "auto";
    nutGuiEl.disabled = true;

    // Xóa lời chào mặc định tạm nếu là tin nhắn đầu tiên
    if (danhSachEl.children.length === 1 && !danhSachEl.dataset.coDuLieuThat) {
      // Giữ nguyên lịch sử thật khi đã đồng bộ lại bên dưới
    }

    const tinTam = taoPhanTuTinNhan({
      vai_tro: "nguoi_dung",
      noi_dung: sach,
      thoi_gian_tao: new Date().toISOString(),
    });
    danhSachEl.appendChild(tinTam);
    cuonXuongCuoi();
    dangTraLoiEl.classList.remove("hidden");

    try {
      const ketQua = await guiTinNhanTroChuyen(sach);
      await taiLichSu();
      if (ketQua.cap_nhat_du_lieu && typeof khiCoCapNhatDuLieu === "function") {
        await khiCoCapNhatDuLieu();
      }
    } catch (loi) {
      tinTam.remove();
      inputEl.value = sach;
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

  return { taiLichSu };
}
