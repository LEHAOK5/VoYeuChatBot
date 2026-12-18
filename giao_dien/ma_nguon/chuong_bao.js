/* Phát chuông reo nhắc hẹn bằng Web Audio API (nhiều kiểu âm thanh) & rung trên thiết bị */

const KHOA_BAT_CHUONG = "vo_yeu_bat_chuong";
const KHOA_KIEU_CHUONG = "vo_yeu_kieu_chuong";
const KIEU_CHUONG_HOP_LE = new Set(["messenger", "diu_nhe", "bao_thuc"]);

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

export function layKieuChuong() {
  try {
    const val = localStorage.getItem(KHOA_KIEU_CHUONG) || "messenger";
    return KIEU_CHUONG_HOP_LE.has(val) ? val : "messenger";
  } catch (_) {
    return "messenger";
  }
}

export function datKieuChuong(kieu) {
  const kieuChuan = KIEU_CHUONG_HOP_LE.has(kieu) ? kieu : "messenger";
  try {
    localStorage.setItem(KHOA_KIEU_CHUONG, kieuChuan);
  } catch (_) {
    // Bỏ qua nếu trình duyệt chặn localStorage
  }
  return kieuChuan;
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

function phatNotNhac(ctx, tanSo, batDau, thoiLuong, amLuong = 0.22, kieuSong = "sine") {
  const oscChinh = ctx.createOscillator();
  const oscHoaAm = ctx.createOscillator();
  const gain = ctx.createGain();

  oscChinh.type = kieuSong;
  oscChinh.frequency.setValueAtTime(tanSo, batDau);

  oscHoaAm.type = "triangle";
  oscHoaAm.frequency.setValueAtTime(tanSo * 2, batDau);

  const gainHoaAm = ctx.createGain();
  gainHoaAm.gain.setValueAtTime(0.16, batDau);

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
  const kieu = layKieuChuong();
  if (kieu === "diu_nhe") {
    phatNotNhac(ctx, 523.25, t, 0.24, 0.16);
    phatNotNhac(ctx, 783.99, t + 0.14, 0.34, 0.18);
  } else if (kieu === "bao_thuc") {
    phatNotNhac(ctx, 1046.5, t, 0.14, 0.25);
    phatNotNhac(ctx, 1567.98, t + 0.11, 0.25, 0.27);
  } else {
    phatNotNhac(ctx, 987.77, t, 0.14, 0.22);
    phatNotNhac(ctx, 1318.51, t + 0.11, 0.26, 0.25);
  }
}

export function phatThuKieuChuong(kieu = layKieuChuong()) {
  const ctx = layAudioContext();
  if (!ctx) return;
  const t = ctx.currentTime + 0.02;

  if (kieu === "diu_nhe") {
    // Âm điệu chuông gió / piano dịu nhẹ lúc tối muộn
    phatNotNhac(ctx, 523.25, t, 0.28, 0.18);        // C5
    phatNotNhac(ctx, 659.25, t + 0.18, 0.28, 0.18); // E5
    phatNotNhac(ctx, 783.99, t + 0.36, 0.32, 0.2);  // G5
    phatNotNhac(ctx, 1046.5, t + 0.56, 0.5, 0.2);   // C6
    return;
  }

  if (kieu === "bao_thuc") {
    // Nhịp báo thức cao rõ ràng dễ đánh thức
    phatNotNhac(ctx, 880.0, t, 0.12, 0.26, "triangle");
    phatNotNhac(ctx, 1174.66, t + 0.12, 0.12, 0.28, "triangle");
    phatNotNhac(ctx, 1318.51, t + 0.24, 0.2, 0.3, "triangle");
    phatNotNhac(ctx, 880.0, t + 0.55, 0.12, 0.26, "triangle");
    phatNotNhac(ctx, 1318.51, t + 0.67, 0.28, 0.3, "triangle");
    return;
  }

  // Mặc định: chuông gọi nhẹ nhàng kiểu Messenger
  phatNotNhac(ctx, 587.33, t, 0.16, 0.24);
  phatNotNhac(ctx, 739.99, t + 0.14, 0.16, 0.24);
  phatNotNhac(ctx, 880.0, t + 0.28, 0.18, 0.26);
  phatNotNhac(ctx, 1174.66, t + 0.42, 0.34, 0.28);
  phatNotNhac(ctx, 880.0, t + 0.85, 0.16, 0.22);
  phatNotNhac(ctx, 1174.66, t + 1.0, 0.36, 0.28);
}

function phatMotNhipChuongCuocGoi() {
  if (!dangBatAmThanh()) return;
  phatThuKieuChuong(layKieuChuong());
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
