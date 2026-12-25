"""Tiện ích CLI sinh câu lệnh SQL nạp tài khoản người dùng với mật khẩu băm scrypt."""

import argparse
import hashlib
import secrets


def bam_mat_khau_scrypt(mat_khau: str) -> str:
    """Băm mật khẩu bằng scrypt (n=16384, r=8, p=1) trả về dạng scrypt$salt$hash."""
    muoi = secrets.token_bytes(16)
    khoa = hashlib.scrypt(
        mat_khau.encode("utf-8"),
        salt=muoi,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${muoi.hex()}${khoa.hex()}"


def tao_cau_lenh_sql(
    ten_dang_nhap: str,
    mat_khau: str,
    ten_hien_thi: str = "Chủ nhân",
    vai_tro: str = "quan_tri",
) -> str:
    """Sinh câu lệnh SQL INSERT idempotent cho bảng public.nguoi_dung."""
    ten_chuan = ten_dang_nhap.strip().lower()
    mat_khau_bam = bam_mat_khau_scrypt(mat_khau)
    ten_hien_thi_sql = ten_hien_thi.replace("'", "''")
    return (
        "INSERT INTO public.nguoi_dung (ten_dang_nhap, mat_khau_bam, ten_hien_thi, vai_tro)\n"
        f"VALUES ('{ten_chuan}', '{mat_khau_bam}', '{ten_hien_thi_sql}', '{vai_tro}')\n"
        "ON CONFLICT (ten_dang_nhap) DO NOTHING;"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Sinh SQL nạp tài khoản Vợ yêu (mật khẩu băm scrypt)."
    )
    parser.add_argument("--ten-dang-nhap", default="haole2005tg")
    parser.add_argument("--mat-khau", default="lenhuthao2005tg")
    parser.add_argument("--ten-hien-thi", default="Chủ nhân")
    parser.add_argument("--vai-tro", default="quan_tri")
    args = parser.parse_args()
    print(
        tao_cau_lenh_sql(
            ten_dang_nhap=args.ten_dang_nhap,
            mat_khau=args.mat_khau,
            ten_hien_thi=args.ten_hien_thi,
            vai_tro=args.vai_tro,
        )
    )


if __name__ == "__main__":
    main()
