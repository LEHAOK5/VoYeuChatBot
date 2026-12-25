/* Các hàm gọi REST API Backend Python bằng đường dẫn tương đối (/api/...) */

async function goiApi(duongDan, tuyChon = {}) {
  const phanHoi = await fetch(duongDan, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(tuyChon.headers || {}),
    },
    ...tuyChon,
  });

  if (!phanHoi.ok) {
    if (phanHoi.status === 401 && !duongDan.startsWith("/api/xac-thuc/")) {
      window.dispatchEvent(new CustomEvent("vo-yeu-yeu-cau-dang-nhap"));
    }

    let chiTiet = `Lỗi máy chủ (${phanHoi.status})`;
    try {
      const duLieuLoi = await phanHoi.json();
      if (duLieuLoi && duLieuLoi.detail) {
        chiTiet = typeof duLieuLoi.detail === "string"
          ? duLieuLoi.detail
          : JSON.stringify(duLieuLoi.detail);
      }
    } catch (_) {
      // Giữ nguyên thông báo lỗi mặc định
    }
    throw new Error(chiTiet);
  }

  return phanHoi.json();
}

export function kiemTraSucKhoe() {
  return goiApi("/api/suc-khoe");
}

export function layTrangThaiXacThuc() {
  return goiApi("/api/xac-thuc/trang-thai");
}

export function dangNhapTaiKhoan(tenDangNhap, matKhau, ghiNhoThietBi = true) {
  return goiApi("/api/xac-thuc/dang-nhap", {
    method: "POST",
    body: JSON.stringify({
      ten_dang_nhap: tenDangNhap,
      mat_khau: matKhau,
      ghi_nho_thiet_bi: ghiNhoThietBi,
    }),
  });
}

export function dangXuat() {
  return goiApi("/api/xac-thuc/dang-xuat", {
    method: "POST",
  });
}

export function dangXuatTatCa() {
  return goiApi("/api/xac-thuc/dang-xuat-tat-ca", {
    method: "POST",
  });
}

export function dangXuatPin() {
  return dangXuat();
}

export function layLichSuTinNhan(gioiHan = 100) {
  return goiApi(`/api/tin-nhan?gioi_han=${encodeURIComponent(gioiHan)}`);
}

export function guiTinNhanTroChuyen(noiDung, hinhAnh = null) {
  const duLieu = { noi_dung: noiDung || "" };
  if (hinhAnh && hinhAnh.base64) {
    duLieu.hinh_anh_base64 = hinhAnh.base64;
    duLieu.loai_mime_anh = hinhAnh.mimeType || "image/jpeg";
  }
  return goiApi("/api/tro-chuyen", {
    method: "POST",
    body: JSON.stringify(duLieu),
  });
}

export function layDanhSachNhacNho(trangThai = "") {
  const thamSo = trangThai ? `?trang_thai=${encodeURIComponent(trangThai)}` : "";
  return goiApi(`/api/nhac-nho${thamSo}`);
}

export function taoNhacNho(duLieu) {
  return goiApi("/api/nhac-nho", {
    method: "POST",
    body: JSON.stringify(duLieu),
  });
}

export function capNhatNhacNho(ma, hanhDong, soPhutHoan = 15, tuyChonThem = {}) {
  return goiApi(`/api/nhac-nho/${ma}`, {
    method: "PATCH",
    body: JSON.stringify({
      hanh_dong: hanhDong,
      so_phut_hoan: soPhutHoan,
      ...tuyChonThem,
    }),
  });
}

export function xoaNhacNho(ma) {
  return goiApi(`/api/nhac-nho/${ma}`, {
    method: "DELETE",
  });
}

export function layDanhSachThoiQuen() {
  return goiApi("/api/thoi-quen");
}

export function taoThoiQuen(tenThoiQuen, mucTieuNgay = 1) {
  return goiApi("/api/thoi-quen", {
    method: "POST",
    body: JSON.stringify({ ten_thoi_quen: tenThoiQuen, muc_tieu_ngay: mucTieuNgay }),
  });
}

export function ghiNhanThoiQuen(ma, daHoanThanh = true) {
  return goiApi(`/api/thoi-quen/${ma}/ghi-nhan`, {
    method: "POST",
    body: JSON.stringify({ da_hoan_thanh: daHoanThanh }),
  });
}

export function xoaThoiQuen(ma) {
  return goiApi(`/api/thoi-quen/${ma}`, {
    method: "DELETE",
  });
}

export function layDanhSachKeHoach(
  loaiKeHoach = "ngay",
  trangThai = "tat_ca",
  ngayMucTieu = null
) {
  const params = new URLSearchParams({
    loai_ke_hoach: loaiKeHoach,
    trang_thai: trangThai,
  });
  if (ngayMucTieu) {
    params.set("ngay_muc_tieu", ngayMucTieu);
  }
  return goiApi(`/api/ke-hoach?${params.toString()}`);
}

export function kiemTraKeHoachThongMinh() {
  return goiApi("/api/ke-hoach/kiem-tra-thong-minh", {
    method: "POST",
  });
}

export function taoKeHoach(duLieu) {
  return goiApi("/api/ke-hoach", {
    method: "POST",
    body: JSON.stringify(duLieu),
  });
}

export function capNhatKeHoach(ma, duLieu) {
  return goiApi(`/api/ke-hoach/${ma}`, {
    method: "PATCH",
    body: JSON.stringify(duLieu),
  });
}

export function xoaKeHoach(ma) {
  return goiApi(`/api/ke-hoach/${ma}`, {
    method: "DELETE",
  });
}

export function layThongKeThoiQuen(phamVi = "tuan", { thang = null, ngayThamChieu = null } = {}) {
  const thamSo = new URLSearchParams({ pham_vi: phamVi });
  if (thang) thamSo.set("thang", thang);
  if (ngayThamChieu) thamSo.set("ngay_tham_chieu", ngayThamChieu);
  return goiApi(`/api/thoi-quen/thong-ke?${thamSo.toString()}`);
}

export function layKhoaCongKhaiThongBao() {
  return goiApi("/api/thong-bao/khoa-cong-khai");
}

export function dangKyThietBiThongBao(duLieu) {
  return goiApi("/api/thong-bao/dang-ky", {
    method: "POST",
    body: JSON.stringify(duLieu),
  });
}

export function guiThongBaoThuNghiem() {
  return goiApi("/api/thong-bao/thu-nghiem", {
    method: "POST",
  });
}

export function layTrangThaiCron() {
  return goiApi("/api/thong-bao/trang-thai-cron");
}

export function quetNhacNhoCucBo() {
  return goiApi("/api/thong-bao/quet-cuc-bo", {
    method: "POST",
  });
}

export function kiemTraNhacNhoDenHan() {
  return goiApi("/api/nhac-nho/kiem-tra-den-han", {
    method: "POST",
  });
}

export function layThoiTietHienTai() {
  return goiApi("/api/thoi-tiet/hien-tai");
}

export function capNhatViTriThoiTiet(duLieu) {
  return goiApi("/api/thoi-tiet/vi-tri", {
    method: "POST",
    body: JSON.stringify(duLieu),
  });
}

export function timDiaDiemThoiTiet(ten) {
  return goiApi(`/api/thoi-tiet/tim-dia-diem?ten=${encodeURIComponent(ten)}`);
}

export function kiemTraSapMuaChuDong() {
  return goiApi("/api/thoi-tiet/kiem-tra-chu-dong", {
    method: "POST",
  });
}

export function layDanhSachChiTieu({ ngay, thang, danhMuc, gioiHan = 50 } = {}) {
  const thamSo = new URLSearchParams();
  if (ngay) thamSo.set("ngay", ngay);
  if (thang) thamSo.set("thang", thang);
  if (danhMuc) thamSo.set("danh_muc", danhMuc);
  if (gioiHan) thamSo.set("gioi_han", String(gioiHan));
  const chuoi = thamSo.toString();
  return goiApi(`/api/chi-tieu${chuoi ? `?${chuoi}` : ""}`);
}

export function taoChiTieu(duLieu) {
  return goiApi("/api/chi-tieu", {
    method: "POST",
    body: JSON.stringify(duLieu),
  });
}

export function capNhatChiTieu(ma, duLieu) {
  return goiApi(`/api/chi-tieu/${ma}`, {
    method: "PATCH",
    body: JSON.stringify(duLieu),
  });
}

export function xoaChiTieu(ma) {
  return goiApi(`/api/chi-tieu/${ma}`, {
    method: "DELETE",
  });
}

export function layThongKeChiTieu(thang = null) {
  const query = thang ? `?thang=${encodeURIComponent(thang)}` : "";
  return goiApi(`/api/chi-tieu/thong-ke${query}`);
}

export function capNhatNganSachChiTieu(duLieu) {
  return goiApi("/api/chi-tieu/ngan-sach", {
    method: "PUT",
    body: JSON.stringify(duLieu),
  });
}

export function layDanhSachChiTieuDinhKy() {
  return goiApi("/api/chi-tieu/dinh-ky");
}

export function taoChiTieuDinhKy(duLieu) {
  return goiApi("/api/chi-tieu/dinh-ky", {
    method: "POST",
    body: JSON.stringify(duLieu),
  });
}

export function capNhatChiTieuDinhKy(ma, duLieu) {
  return goiApi(`/api/chi-tieu/dinh-ky/${ma}`, {
    method: "PATCH",
    body: JSON.stringify(duLieu),
  });
}

export function xoaChiTieuDinhKy(ma) {
  return goiApi(`/api/chi-tieu/dinh-ky/${ma}`, {
    method: "DELETE",
  });
}

export function ghiDinhKyThangNay(ma, duLieu = {}) {
  return goiApi(`/api/chi-tieu/dinh-ky/${ma}/ghi-thang-nay`, {
    method: "POST",
    body: JSON.stringify(duLieu),
  });
}
