-- Khởi tạo 5 bảng tiếng Việt chuẩn hóa cho dự án AI Chat PWA "Vợ yêu"
-- Chạy trực tiếp trên Supabase PostgreSQL (idempotent - an toàn khi chạy lại)

create table if not exists public.tin_nhan (
    ma bigserial primary key,
    vai_tro text not null check (vai_tro in ('nguoi_dung', 'tro_ly')),
    noi_dung text not null,
    du_lieu_kem jsonb,
    thoi_gian_tao timestamptz not null default now()
);

alter table public.tin_nhan
    add column if not exists du_lieu_kem jsonb;

create index if not exists idx_tin_nhan_thoi_gian_tao
    on public.tin_nhan (thoi_gian_tao asc, ma asc);

create table if not exists public.nhac_nho (
    ma bigserial primary key,
    cong_viec text not null,
    thoi_gian_nhac timestamptz not null,
    quy_tac_lap text not null default 'khong'
        check (quy_tac_lap in ('khong', 'hang_ngay', 'hang_tuan', 'hang_thang')),
    trang_thai text not null default 'cho_nhac'
        check (trang_thai in ('cho_nhac', 'da_gui', 'da_xong', 'hoan')),
    thoi_gian_tao timestamptz not null default now()
);

create index if not exists idx_nhac_nho_trang_thai_thoi_gian
    on public.nhac_nho (trang_thai, thoi_gian_nhac);

create table if not exists public.thoi_quen (
    ma bigserial primary key,
    ten_thoi_quen text not null,
    muc_tieu_ngay integer not null default 1 check (muc_tieu_ngay >= 1),
    chuoi_hien_tai integer not null default 0 check (chuoi_hien_tai >= 0),
    chuoi_ky_luc integer not null default 0 check (chuoi_ky_luc >= 0),
    dang_hoat_dong boolean not null default true,
    thoi_gian_tao timestamptz not null default now()
);

create table if not exists public.nhat_ky_thoi_quen (
    ma bigserial primary key,
    ma_thoi_quen bigint not null references public.thoi_quen (ma) on delete cascade,
    ngay_ghi_nhan date not null,
    da_hoan_thanh boolean not null default true,
    ghi_chu text,
    constraint uq_nhat_ky_thoi_quen_ngay unique (ma_thoi_quen, ngay_ghi_nhan)
);

create index if not exists idx_nhat_ky_thoi_quen_ngay
    on public.nhat_ky_thoi_quen (ma_thoi_quen, ngay_ghi_nhan desc);

create table if not exists public.thiet_bi_thong_bao (
    ma bigserial primary key,
    dia_chi_push text not null unique,
    khoa_p256dh text not null,
    khoa_auth text not null,
    ten_thiet_bi text,
    thoi_gian_tao timestamptz not null default now()
);

create table if not exists public.ke_hoach (
    ma bigserial primary key,
    tieu_de text not null,
    mo_ta text,
    loai_ke_hoach text not null default 'ngay'
        check (loai_ke_hoach in ('ngay', 'tuan', 'thang')),
    ngay_muc_tieu date not null,
    gio_bat_dau time,
    gio_ket_thuc time,
    da_nhac_truoc boolean not null default false,
    da_nhac_ket_thuc boolean not null default false,
    muc_do_uu_tien text not null default 'trung_binh'
        check (muc_do_uu_tien in ('cao', 'trung_binh', 'thap')),
    da_hoan_thanh boolean not null default false,
    thoi_gian_hoan_thanh timestamptz,
    thoi_gian_tao timestamptz not null default now()
);

alter table public.ke_hoach
    add column if not exists gio_bat_dau time,
    add column if not exists gio_ket_thuc time,
    add column if not exists da_nhac_truoc boolean not null default false,
    add column if not exists da_nhac_ket_thuc boolean not null default false;

create index if not exists idx_ke_hoach_loai_ngay
    on public.ke_hoach (loai_ke_hoach, ngay_muc_tieu, da_hoan_thanh);

create table if not exists public.cai_dat_nguoi_dung (
    ma text primary key default 'mac_dinh',
    vi_do double precision not null default 10.8231,
    kinh_do double precision not null default 106.6297,
    ten_vi_tri text not null default 'TP. Hồ Chí Minh',
    bat_nhac_thoi_tiet boolean not null default true,
    lan_quet_cron_gan_nhat timestamptz,
    thoi_gian_cap_nhat timestamptz not null default now()
);

alter table public.cai_dat_nguoi_dung
    add column if not exists lan_quet_cron_gan_nhat timestamptz;

create table if not exists public.chi_tieu (
    ma bigserial primary key,
    so_tien bigint not null check (so_tien > 0),
    danh_muc text not null check (
        danh_muc in ('an_uong', 'di_chuyen', 'nha_cua', 'mua_sam', 'hoc_tap', 'giai_tri', 'khac')
    ),
    mo_ta text not null,
    ngay_chi date not null default current_date,
    thoi_gian_tao timestamptz not null default now()
);

create index if not exists idx_chi_tieu_ngay_ma
    on public.chi_tieu (ngay_chi desc, ma desc);

create index if not exists idx_chi_tieu_danh_muc_ngay
    on public.chi_tieu (danh_muc, ngay_chi);

create table if not exists public.ngan_sach_chi_tieu (
    ma bigserial primary key,
    thang_nam text not null unique,
    han_muc_thang bigint not null default 3000000 check (han_muc_thang > 0),
    thoi_gian_cap_nhat timestamptz not null default now()
);

create table if not exists public.chi_tieu_dinh_ky (
    ma bigserial primary key,
    mo_ta text not null,
    so_tien bigint not null check (so_tien > 0),
    danh_muc text not null check (
        danh_muc in ('an_uong', 'di_chuyen', 'nha_cua', 'mua_sam', 'hoc_tap', 'giai_tri', 'khac')
    ),
    ngay_trong_thang integer not null check (ngay_trong_thang between 1 and 31),
    tu_dong_ghi boolean not null default false,
    thang_da_xu_ly text,
    dang_hoat_dong boolean not null default true,
    thoi_gian_tao timestamptz not null default now()
);

create index if not exists idx_chi_tieu_dinh_ky_hoat_dong
    on public.chi_tieu_dinh_ky (dang_hoat_dong, ngay_trong_thang);

-- Bật RLS để khóa truy cập công khai từ anon key phía trình duyệt;
-- Kết nối Backend (Service Role / chủ bảng postgres) vẫn đọc ghi bình thường.
alter table public.tin_nhan enable row level security;
alter table public.nhac_nho enable row level security;
alter table public.thoi_quen enable row level security;
alter table public.nhat_ky_thoi_quen enable row level security;
alter table public.thiet_bi_thong_bao enable row level security;
alter table public.ke_hoach enable row level security;
alter table public.cai_dat_nguoi_dung enable row level security;
alter table public.chi_tieu enable row level security;
alter table public.ngan_sach_chi_tieu enable row level security;
alter table public.chi_tieu_dinh_ky enable row level security;

-- =========================================================================
-- 11. Bảng người dùng (xác thực tài khoản & lưu phiên đăng nhập lâu dài)
-- =========================================================================
create table if not exists public.nguoi_dung (
    ma bigserial primary key,
    ten_dang_nhap text not null unique,
    mat_khau_bam text not null,
    ten_hien_thi text not null default 'Chủ nhân',
    vai_tro text not null default 'quan_tri',
    dang_hoat_dong boolean not null default true,
    phien_ban_token integer not null default 1,
    so_lan_nhap_sai integer not null default 0,
    khoa_dang_nhap_den timestamptz null,
    lan_dang_nhap_gan_nhat timestamptz null,
    thoi_gian_tao timestamptz not null default now()
);

create index if not exists idx_nguoi_dung_ten_dang_nhap
    on public.nguoi_dung (ten_dang_nhap);

alter table public.nguoi_dung enable row level security;
