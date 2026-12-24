/* Quản lý Bottom Sheet (Mobile) / Modal gọn (Desktop) dùng chung cho các form thêm mới */

const TIEU_DE_MAC_DINH = {
  "nhac-nho": "Thêm nhắc nhở mới",
  "thoi-quen": "Thêm thói quen theo dõi",
  "ke-hoach": "Thêm mục tiêu kế hoạch",
  "chi-tieu": "Ghi nhanh khoản chi tiêu",
  "chi-tieu-dinh-ky": "Thêm chi tiêu định kỳ hằng tháng",
};

export function khoiTaoBottomSheet() {
  const khung = document.getElementById("khung-bottom-sheet");
  const hop = document.getElementById("hop-bottom-sheet");
  const tieuDeEl = document.getElementById("tieu-de-bottom-sheet");
  const nutDong = document.getElementById("nut-dong-bottom-sheet");

  const cacForm = {
    "nhac-nho": document.getElementById("bieu-mau-nhac-nho"),
    "thoi-quen": document.getElementById("bieu-mau-thoi-quen"),
    "ke-hoach": document.getElementById("bieu-mau-ke-hoach"),
    "chi-tieu": document.getElementById("ct-form-ghi-nhanh"),
    "chi-tieu-dinh-ky": document.getElementById("ct-form-dinh-ky"),
  };

  let loaiDangMo = null;

  function anTatCaForm() {
    Object.values(cacForm).forEach((form) => {
      if (form) form.classList.add("hidden");
    });
  }

  function moBottomSheet(loai, tieuDeTuyChon = null) {
    if (!khung || !cacForm[loai]) return;
    loaiDangMo = loai;
    anTatCaForm();
    cacForm[loai].classList.remove("hidden");
    if (tieuDeEl) {
      tieuDeEl.textContent = tieuDeTuyChon || TIEU_DE_MAC_DINH[loai] || "Thêm mới";
    }
    khung.classList.remove("hidden");
    khung.classList.add("flex");
    const inputDau = cacForm[loai].querySelector("input:not([type='hidden']):not([type='date']), textarea");
    if (inputDau) {
      setTimeout(() => inputDau.focus(), 80);
    }
  }

  function dongBottomSheet() {
    if (!khung) return;
    loaiDangMo = null;
    khung.classList.add("hidden");
    khung.classList.remove("flex");
    anTatCaForm();
  }

  if (nutDong) {
    nutDong.addEventListener("click", dongBottomSheet);
  }
  if (khung) {
    khung.addEventListener("click", (e) => {
      if (e.target === khung) dongBottomSheet();
    });
  }
  if (hop) {
    hop.addEventListener("click", (e) => e.stopPropagation());
  }
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && loaiDangMo) {
      dongBottomSheet();
    }
  });

  return {
    moBottomSheet,
    dongBottomSheet,
    dangMo: () => loaiDangMo,
  };
}
