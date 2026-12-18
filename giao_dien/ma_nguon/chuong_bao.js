/* Phát chuông reo kiểu Messenger bằng Web Audio API & rung trên thiết bị di động */

const KHOA_BAT_CHUONG = "vo_yeu_bat_chuong";
let audioCtx = null;
let boDemChuong = null;
let henGioTuTat = null;

function layAudioContext() {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return null;
  if (!audioCtx) {
    audioCtx = new Ctx();
  }
  if (audioCtx.state === "suspended") {
    audioCtx.resume().catch(() => undefined);
  }
  return audioCtx;
}

export function dangBatAmThanh() {
  try {
    return localStorage.getItem(KHOA_BAT_CHUONG) !== "0";
  } catch (_) {
    return true;
  }
}

export function datBatAmThanh(bat) {
  try {
    localStorage.setItem(KHOA_BAT_CHUONG, bat ? "1" : "0");
  } catch (_) {
    // Bỏ qua nếu trình duyệt chặn localStorage
  }
}

export function khoiTaoMoKhoaAmThanh() {
  const moKhoa = () => {
    const ctx = layAudioContext();
    if (ctx && ctx.state === "running") {
      window.removeEventListener("pointerdown", moKhoa);
      window.removeEventListener("keydown", moKhoa);
    }
  };
  window.addEventListener("pointerdown", moKhoa, { passive: true });
  window.addEventListener("keydown", moKhoa, { passive: true });
}

function phatNotNhac(ctx, tanSo, batDau, thoiLuong, amLuong = 0.22) {
  const oscChinh = ctx.createOscillator();
  const oscHoaAm = ctx.createOscillator();
  const gain = ctx.createGain();

  oscChinh.type = "sine";
  oscChinh.frequency.setValueAtTime(tanSo, batDau);

  oscHoaAm.type = "triangle";
  oscHoaAm.frequency.setValueAtTime(tanSo * 2, batDau);

  const gainHoaAm = ctx.createGain();
  gainHoaAm.gain.setValueAtTime(0.18, batDau);

  gain.gain.setValueAtTime(0.0001, batDau);
  gain.gain.exponentialRampToValueAtTime(amLuong, batDau + 0.02);
  gain.gain.exponentialRampToValueAtTime(0.0001, batDau + thoiLuong);

  oscChinh.connect(gain);
  oscHoaAm.connect(gainHoaAm);
  gainHoaAm.connect(gain);
  gain.connect(ctx.destination);

  oscChinh.start(batDau);
  oscHoaAm.start(batDau);
  oscChinh.stop(batDau + thoiLuong + 0.02);
  oscHoaAm.stop(batDau + thoiLuong + 0.02);
}

export function phatTiengTing() {
  if (!dangBatAmThanh()) return;
  const ctx = layAudioContext();
  if (!ctx) return;
  const t = ctx.currentTime + 0.01;
  // Âm "Ting-ting!" kiểu tin nhắn Messenger
  phatNotNhac(ctx, 987.77, t, 0.14, 0.22); // B5
  phatNotNhac(ctx, 1318.51, t + 0.11, 0.26, 0.25); // E6
}

function phatMotNhipChuongCuocGoi() {
  if (!dangBatAmThanh()) return;
  const ctx = layAudioContext();
  if (!ctx) return;
  const t = ctx.currentTime + 0.02;
  // Chuỗi âm chuông gọi nhẹ nhàng, rõ ràng kiểu Messenger
  phatNotNhac(ctx, 587.33, t, 0.16, 0.24);        // D5
  phatNotNhac(ctx, 739.99, t + 0.14, 0.16, 0.24); // F#5
  phatNotNhac(ctx, 880.0, t + 0.28, 0.18, 0.26);  // A5
  phatNotNhac(ctx, 1174.66, t + 0.42, 0.34, 0.28); // D6
  phatNotNhac(ctx, 880.0, t + 0.85, 0.16, 0.22);  // A5
  phatNotNhac(ctx, 1174.66, t + 1.0, 0.36, 0.28); // D6
}

export function rungDienThoai() {
  if ("vibrate" in navigator) {
    try {
      navigator.vibrate([450, 150, 450, 150, 650]);
    } catch (_) {
      // Trình duyệt chưa cho phép rung
    }
  }
}

export function dungReoChuong() {
  if (boDemChuong !== null) {
    window.clearInterval(boDemChuong);
    boDemChuong = null;
  }
  if (henGioTuTat !== null) {
    window.clearTimeout(henGioTuTat);
    henGioTuTat = null;
  }
  if ("vibrate" in navigator) {
    try {
      navigator.vibrate(0);
    } catch (_) {
      // Bỏ qua
    }
  }
}

export function batDauReoChuong(toiDaGiay = 45) {
  dungReoChuong();
  phatMotNhipChuongCuocGoi();
  rungDienThoai();

  boDemChuong = window.setInterval(() => {
    phatMotNhipChuongCuocGoi();
    rungDienThoai();
  }, 2300);

  henGioTuTat = window.setTimeout(() => {
    dungReoChuong();
  }, toiDaGiay * 1000);
}
