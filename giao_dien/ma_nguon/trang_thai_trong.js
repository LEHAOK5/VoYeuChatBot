/* Thành phần trạng thái trống có nút hành động (+ Thêm mục đầu tiên & Nhờ Vợ yêu) */

export function taoTrangThaiTrongCoHanhDong({
  bieuTuong = "✨",
  moTa = "Chưa có dữ liệu.",
  nhanThem = "+ Thêm mục đầu tiên",
  khiBamThem = null,
  khiNhoVoYeu = null,
} = {}) {
  const khung = document.createElement("div");
  khung.className =
    "rounded-2xl border border-dashed border-chu_dao-200 bg-white/80 p-5 text-center shadow-sm";

  const icon = document.createElement("div");
  icon.className = "mx-auto mb-1.5 text-2xl";
  icon.textContent = bieuTuong;

  const chu = document.createElement("p");
  chu.className = "text-xs leading-relaxed text-slate-600";
  chu.textContent = moTa;

  const hangNut = document.createElement("div");
  hangNut.className = "mt-3 flex flex-wrap items-center justify-center gap-2";

  if (typeof khiBamThem === "function") {
    const nutThem = document.createElement("button");
    nutThem.type = "button";
    nutThem.className =
      "rounded-xl bg-chu_dao-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-chu_dao-700";
    nutThem.textContent = nhanThem;
    nutThem.addEventListener("click", khiBamThem);
    hangNut.appendChild(nutThem);
  }

  if (typeof khiNhoVoYeu === "function") {
    const nutChat = document.createElement("button");
    nutChat.type = "button";
    nutChat.className =
      "rounded-xl border border-chu_dao-200 bg-chu_dao-50 px-3 py-1.5 text-xs font-semibold text-chu_dao-700 transition hover:bg-chu_dao-100";
    nutChat.textContent = "💬 Nhờ Vợ yêu giúp";
    nutChat.addEventListener("click", khiNhoVoYeu);
    hangNut.appendChild(nutChat);
  }

  khung.append(icon, chu, hangNut);
  return khung;
}
