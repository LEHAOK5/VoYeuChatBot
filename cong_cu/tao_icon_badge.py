"""Tiện ích tạo icon badge nền trong suốt chuẩn Android từ icon-192.png của ứng dụng Vợ yêu."""

from pathlib import Path
import struct
import zlib

THU_MUC_GOC = Path(__file__).resolve().parent.parent
DUONG_DAN_ICON_GOC = THU_MUC_GOC / "giao_dien" / "bieu_tuong" / "icon-192.png"
DUONG_DAN_BADGE = THU_MUC_GOC / "giao_dien" / "bieu_tuong" / "badge-96.png"


def _doc_png_rgba(duong_dan: Path) -> tuple[int, int, list[bytearray]]:
    """Giải mã file PNG RGBA 8-bit thành kích thước và danh sách hàng pixel."""
    data = duong_dan.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Không phải file PNG hợp lệ: {duong_dan}")

    w, h, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    if bit_depth != 8 or color_type != 6:
        raise ValueError(f"Chỉ hỗ trợ PNG RGBA 8-bit, nhận được ({bit_depth}, {color_type}).")

    idat = bytearray()
    pos = 8
    while pos < len(data):
        length, ctype = struct.unpack(">I4s", data[pos : pos + 8])
        if ctype == b"IDAT":
            idat.extend(data[pos + 8 : pos + 8 + length])
        pos += 12 + length

    raw = zlib.decompress(bytes(idat))
    stride = w * 4
    prev = bytearray(stride)
    rows: list[bytearray] = []
    idx = 0

    for _ in range(h):
        filt = raw[idx]
        idx += 1
        row = bytearray(raw[idx : idx + stride])
        idx += stride
        if filt == 1:
            for i in range(4, stride):
                row[i] = (row[i] + row[i - 4]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = row[i - 4] if i >= 4 else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = row[i - 4] if i >= 4 else 0
                b = prev[i]
                c = prev[i - 4] if i >= 4 else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 0xFF
        elif filt != 0:
            raise ValueError(f"Bộ lọc PNG không hỗ trợ: {filt}")
        rows.append(row)
        prev = row

    return w, h, rows


def _dong_goi_chunk(loai: bytes, du_lieu: bytes) -> bytes:
    crc = zlib.crc32(loai + du_lieu) & 0xFFFFFFFF
    return struct.pack(">I", len(du_lieu)) + loai + du_lieu + struct.pack(">I", crc)


def _ghi_png_rgba(duong_dan: Path, chieu_rong: int, chieu_cao: int, rows: list[bytes]) -> None:
    """Ghi dữ liệu pixel RGBA thành file PNG hoàn chỉnh."""
    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", chieu_rong, chieu_cao, 8, 6, 0, 0, 0)
    compressed = zlib.compress(raw, level=9)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _dong_goi_chunk(b"IHDR", ihdr)
        + _dong_goi_chunk(b"IDAT", compressed)
        + _dong_goi_chunk(b"IEND", b"")
    )
    duong_dan.write_bytes(png_bytes)


def tao_badge_thong_bao(
    duong_dan_nguon: Path = DUONG_DAN_ICON_GOC,
    duong_dan_dich: Path = DUONG_DAN_BADGE,
    kich_thuoc_dich: int = 96,
    le_phan_tram: float = 0.14,
) -> Path:
    """Trích hình bong bóng chat khoét trái tim từ icon gốc thành PNG đơn sắc nền trong suốt."""
    w, h, src_rows = _doc_png_rgba(duong_dan_nguon)

    # Tính mặt nạ alpha mượt cho vùng bong bóng trắng (nền xanh #1A1AFF có R,G < 65; bong bóng trắng > 220)
    mask: list[list[float]] = []
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        row = src_rows[y]
        hang_mask: list[float] = []
        for x in range(w):
            r, g, _b, a = row[x * 4 : x * 4 + 4]
            if a < 64:
                val = 0.0
            else:
                lum = (r + g) * 0.5
                val = max(0.0, min(1.0, (lum - 85.0) / 130.0))
            if val > 0.08:
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
            hang_mask.append(val)
        mask.append(hang_mask)

    if max_x < min_x or max_y < min_y:
        raise ValueError("Không trích xuất được hình khối bong bóng từ icon gốc.")

    box_w = float(max_x - min_x + 1)
    box_h = float(max_y - min_y + 1)
    vung_ve = kich_thuoc_dich * (1.0 - 2.0 * le_phan_tram)
    ti_le = min(vung_ve / box_w, vung_ve / box_h)
    dst_w = box_w * ti_le
    dst_h = box_h * ti_le
    offset_x = (kich_thuoc_dich - dst_w) * 0.5
    offset_y = (kich_thuoc_dich - dst_h) * 0.5

    def _lay_bilinear(sx: float, sy: float) -> float:
        if sx < 0 or sy < 0 or sx >= w - 1 or sy >= h - 1:
            return 0.0
        x0 = int(sx)
        y0 = int(sy)
        fx = sx - x0
        fy = sy - y0
        v00 = mask[y0][x0]
        v10 = mask[y0][x0 + 1]
        v01 = mask[y0 + 1][x0]
        v11 = mask[y0 + 1][x0 + 1]
        return (
            v00 * (1 - fx) * (1 - fy)
            + v10 * fx * (1 - fy)
            + v01 * (1 - fx) * fy
            + v11 * fx * fy
        )

    dst_rows: list[bytes] = []
    for dy in range(kich_thuoc_dich):
        hang = bytearray(kich_thuoc_dich * 4)
        for dx in range(kich_thuoc_dich):
            sx = min_x + (dx + 0.5 - offset_x) / ti_le - 0.5
            sy = min_y + (dy + 0.5 - offset_y) / ti_le - 0.5
            a_val = int(round(max(0.0, min(1.0, _lay_bilinear(sx, sy))) * 255))
            if a_val > 0:
                p = dx * 4
                hang[p] = 255
                hang[p + 1] = 255
                hang[p + 2] = 255
                hang[p + 3] = a_val
        dst_rows.append(bytes(hang))

    _ghi_png_rgba(duong_dan_dich, kich_thuoc_dich, kich_thuoc_dich, dst_rows)
    return duong_dan_dich


if __name__ == "__main__":
    ket_qua = tao_badge_thong_bao()
    print(f"Da tao badge thong bao Android tai: {ket_qua}")
