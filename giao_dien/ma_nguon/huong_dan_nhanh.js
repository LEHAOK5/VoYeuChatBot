/* Thẻ hướng dẫn nhanh 30 giây (hiển thị 1 lần đầu & mở lại từ Cài đặt) */

const KHOA_DA_XEM_HUONG_DAN = "vo_yeu_da_xem_huong_dan";

export function khoiTaoHuongDanNhanh({ khiChonMau } = {}) {
  const modal = document.getElementById("modal-huong-dan-nhanh");
  const nutDong = document.getElementById("nut-dong-huong-dan");
  const nutBatDau = document.getElementById("nut-bat-dau-huong-dan");
  const nutMoLaiTuCaiDat = document.getElementById("cd-mo-huong-dan-nhanh");
  const cacNutMau = document.querySelectorAll(".nut-mau-huong-dan");

  function moHuongDan() {
    if (!modal) return;
    modal.classList.remove("hidden");
    modal.classList.add("flex");
  }

  function dongHuongDan(danhDauDaXem = true) {
    if (!modal) return;
    modal.classList.add("hidden");
    modal.classList.remove("flex");
    if (danhDauDaXem) {
      try {
        localStorage.setItem(KHOA_DA_XEM_HUONG_DAN, "1");
      } catch (_) {
        // Bỏ qua nếu trình duyệt chặn storage
      }
    }
  }

  if (nutDong) nutDong.addEventListener("click", () => dongHuongDan(true));
  if (nutBatDau) nutBatDau.addEventListener("click", () => dongHuongDan(true));
  if (modal) {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) dongHuongDan(true);
    });
  }
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modal && !modal.classList.contains("hidden")) {
      dongHuongDan(true);
    }
  });

  if (nutMoLaiTuCaiDat) {
    nutMoLaiTuCaiDat.addEventListener("click", () => {
      const hopCaiDat = document.getElementById("hop-thoai-cai-dat");
      if (hopCaiDat) {
        hopCaiDat.classList.add("hidden");
        hopCaiDat.classList.remove("flex");
      }
      moHuongDan();
    });
  }

  cacNutMau.forEach((nut) => {
    nut.addEventListener("click", () => {
      const cauMau = nut.dataset.cauMau || "";
      dongHuongDan(true);
      if (cauMau && typeof khiChonMau === "function") {
        khiChonMau(cauMau);
      }
    });
  });

  let daXem = false;
  try {
    daXem = localStorage.getItem(KHOA_DA_XEM_HUONG_DAN) === "1";
  } catch (_) {
    daXem = true;
  }
  if (!daXem) {
    setTimeout(moHuongDan, 350);
  }

  return { moHuongDan, dongHuongDan };
}
