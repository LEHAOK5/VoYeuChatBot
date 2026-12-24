/* Ra lệnh bằng giọng nói tiếng Việt qua Web Speech API */

export function khoiTaoGiongNoi({ inputEl, nutMicroEl, trangThaiEl, khiCoLoi }) {
  if (!nutMicroEl || !inputEl) return;

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  let dangNghe = false;
  let daHuyDoGui = false;
  let boNhanDien = null;
  let vanBanNen = "";

  function capNhatGiaoDienNghe(dangChay) {
    dangNghe = dangChay;
    if (trangThaiEl) {
      trangThaiEl.classList.toggle("hidden", !dangChay);
    }
    nutMicroEl.setAttribute("aria-pressed", dangChay ? "true" : "false");
    nutMicroEl.className = dangChay
      ? "inline-flex h-11 w-10 shrink-0 animate-pulse items-center justify-center rounded-2xl border border-rose-300 bg-rose-50 text-rose-600 shadow-sm transition sm:h-10 sm:w-10"
      : "inline-flex h-11 w-10 shrink-0 items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 text-slate-600 transition hover:border-chu_dao-300 hover:bg-chu_dao-50 hover:text-chu_dao-600 sm:h-10 sm:w-10";
  }

  function dungNghe() {
    if (boNhanDien && dangNghe) {
      try {
        boNhanDien.stop();
      } catch (_) {
        // Bỏ qua nếu phiên đã dừng
      }
    }
    capNhatGiaoDienNghe(false);
  }

  function dungKhiGui() {
    daHuyDoGui = true;
    vanBanNen = "";
    if (boNhanDien && dangNghe) {
      try {
        boNhanDien.abort();
      } catch (_) {
        // Bỏ qua nếu phiên đã dừng
      }
    }
    capNhatGiaoDienNghe(false);
  }

  nutMicroEl.addEventListener("click", () => {
    if (!SpeechRecognition) {
      if (typeof khiCoLoi === "function") {
        khiCoLoi(
          "Trình duyệt này chưa hỗ trợ Web Speech API. Anh hãy dùng Chrome/Edge hoặc bấm micro trên bàn phím điện thoại nhé."
        );
      }
      return;
    }

    if (dangNghe) {
      dungNghe();
      return;
    }

    boNhanDien = new SpeechRecognition();
    boNhanDien.lang = "vi-VN";
    boNhanDien.interimResults = true;
    boNhanDien.continuous = false;
    boNhanDien.maxAlternatives = 1;

    daHuyDoGui = false;
    vanBanNen = inputEl.value.trim();

    boNhanDien.onstart = () => {
      capNhatGiaoDienNghe(true);
    };

    boNhanDien.onresult = (event) => {
      if (daHuyDoGui || !dangNghe) return;
      let ketQuaChot = "";
      let ketQuaTam = "";

      for (let i = 0; i < event.results.length; i += 1) {
        const transcript = event.results[i][0].transcript || "";
        if (event.results[i].isFinal) {
          ketQuaChot += transcript;
        } else {
          ketQuaTam += transcript;
        }
      }

      const noiDungMoi = `${ketQuaChot}${ketQuaTam}`.trim();
      inputEl.value = vanBanNen && noiDungMoi ? `${vanBanNen} ${noiDungMoi}` : noiDungMoi || vanBanNen;
      inputEl.dispatchEvent(new Event("input"));
    };

    boNhanDien.onerror = (event) => {
      capNhatGiaoDienNghe(false);
      if (typeof khiCoLoi !== "function") return;
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        khiCoLoi("Anh chưa cấp quyền micro cho trình duyệt.");
      } else if (event.error === "no-speech") {
        khiCoLoi("Em chưa nghe thấy tiếng, anh bấm micro nói lại nhé.");
      } else if (event.error !== "aborted") {
        khiCoLoi(`Không nhận diện được giọng nói (${event.error}).`);
      }
    };

    boNhanDien.onend = () => {
      capNhatGiaoDienNghe(false);
      inputEl.focus();
    };

    try {
      boNhanDien.start();
    } catch (loi) {
      capNhatGiaoDienNghe(false);
      if (typeof khiCoLoi === "function") {
        khiCoLoi(`Không thể bật micro: ${loi.message}`);
      }
    }
  });

  return { dungNghe, dungKhiGui };
}
