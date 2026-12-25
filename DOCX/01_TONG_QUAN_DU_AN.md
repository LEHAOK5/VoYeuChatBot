# 01_TONG_QUAN_DU_AN.md — Tài liệu Bàn giao Kiến trúc Dự án "Vợ yêu"

> Tài liệu này tổng hợp toàn bộ kiến trúc, cơ sở dữ liệu, API, cấu hình AI, Frontend/PWA và trạng thái vận hành thực tế của dự án **Vợ yêu** để bất kỳ lập trình viên hoặc AI nào tiếp nhận đều có thể nắm bắt ngay hệ thống mà không cần đọc toàn bộ mã nguồn.

---

## 1. Tổng quan & Tech Stack thực tế

- **Tên ứng dụng**: **Vợ yêu** — Trợ lý AI cá nhân dạng **Progressive Web App (PWA)**, giao tiếp tiếng Việt tự nhiên theo múi giờ Việt Nam (`Asia/Ho_Chi_Minh`, `UTC+7`), hỗ trợ trò chuyện đa phương thức (text, giọng nói, ảnh), quản lý nhắc nhở, theo dõi thói quen, lập kế hoạch cá nhân theo khung giờ, dự báo thời tiết chủ động và thông báo đẩy Web Push.
- **Kiến trúc triển khai**: Hợp nhất Frontend tĩnh (`giao_dien/`) + Backend Python Serverless (`api/index.py` -> `may_chu/ung_dung.py`) trên **Vercel** (`https://vo-yeu-chat-bot.vercel.app`), lưu trữ dữ liệu bền vững trên **Supabase (PostgreSQL)**, kết hợp **Google Apps Script** gọi quét mỗi 1 phút (24/7).

### Tech Stack & Thư viện (`requirements.txt`)

| Thành phần | Công nghệ / Thư viện | Phiên bản (`requirements.txt` / thực tế) |
| --- | --- | --- |
| Backend Web Framework | `fastapi` | `>=0.115.0` |
| ASGI Server (chạy cục bộ) | `uvicorn` | `>=0.30.0` |
| Validation & Schema | `pydantic` | `>=2.0.0` |
| Biến môi trường | `python-dotenv` | `>=1.0.1` |
| PostgreSQL Driver | `psycopg2-binary` | `>=2.9.9` |
| Supabase Client | `supabase` | `>=2.10.0` |
| AI SDK (Gemini) | `google-genai` | `>=1.0.0` |
| Web Push VAPID | `pywebpush` | `>=2.0.0` |
| JWT Session Cookie | `PyJWT` | `>=2.8.0` |
| HTTP Client (Open-Meteo/Nominatim) | `httpx` | *(đi kèm dependency của `supabase`/`google-genai`)* |
| Frontend PWA | HTML5 + ES6 Modules thuần + Tailwind CSS (CDN) + Chart.js `4.4.7` | Không dùng build step Node/React |
| Python Runtime | Python | `3.12` (`.python-version`) |

### Cấu hình Vercel (`vercel.json`)

- **Region**: `sin1` (Singapore — gần Việt Nam).
- **Static Output**: `outputDirectory: "giao_dien"`.
- **Serverless Function**: `api/index.py` với `maxDuration: 30` giây, loại trừ `{giao_dien/**,kiem_thu/**,.venv/**,cong_cu/**,*.docx}` để gói Serverless nhẹ.
- **Rewrites**: Mọi đường dẫn `/api/(.*)` được điều hướng vào `/api/index.py`.
- **Vercel Cron (giới hạn 1 lần/ngày ở gói Hobby, chạy theo UTC)**:
  - `0 23 * * *` (`06:00 VN`): `/api/lich-tu-dong/thoi-tiet-sang`
  - `0 1 * * *` (`08:00 VN`): `/api/lich-tu-dong/gom-ke-hoach?buoi=sang`
  - `0 8 * * *` (`15:00 VN`): `/api/lich-tu-dong/gom-ke-hoach?buoi=chieu`
  - `30 9 * * *` (`16:30 VN`): `/api/lich-tu-dong/kiem-tra-sap-mua`
  - `0 14 * * *` (`21:00 VN`): `/api/lich-tu-dong/nhac-thoi-quen`
  - `0 15 * * *` (`22:00 VN`): `/api/lich-tu-dong/tong-ket-ngay`

---

## 2. Cây thư mục & Vai trò từng file

```text
BotChatAi/
├── .env                                # Biến môi trường cục bộ (không commit lên Git)
├── .env.example                        # Mẫu khai báo các biến môi trường cần thiết
├── .gitignore                          # Loại trừ .env, .venv/, __pycache__/, .pytest_cache/
├── .python-version                     # Cố định Python 3.12 trên Vercel
├── .vercelignore                       # Loại trừ file thừa khi đóng gói triển khai Vercel
├── README.md                           # Hướng dẫn cài đặt, chạy cục bộ & triển khai Vercel
├── requirements.txt                    # Danh sách thư viện Python của Backend
├── vercel.json                         # Cấu hình rewrite /api/*, region sin1 và 6 Cron theo ngày
├── Lo_Trinh_Xay_Dung_AI_Chat_PWA-v2.docx # Tài liệu đặc tả lộ trình ban đầu
├── .github/
│   └── workflows/
│       └── quet_nhac_hen.yml           # GitHub Actions dự phòng mỗi 5 phút gọi /api/lich-tu-dong/quet-nhac-nho
├── api/
│   └── index.py                        # Entrypoint Serverless duy nhất export biến `app` cho Vercel
├── cong_cu/
│   ├── google_apps_script_cron.gs      # Mã Google Apps Script chạy mỗi 1 phút bằng Gmail để đánh thức quét nhắc hẹn
│   ├── tao_icon_badge.py               # Script tạo ảnh badge-96.png nền trong suốt cho thông báo Android
│   ├── tao_khoa_vapid.py               # Tiện ích sinh cặp khóa VAPID và chuỗi CRON_SECRET
│   └── tao_tai_khoan_sql.py            # Tiện ích CLI sinh câu lệnh SQL nạp tài khoản băm scrypt
├── csdl/
│   └── khoi_tao_supabase.sql           # Script SQL (idempotent) tạo 11 bảng, index và bật RLS trên Supabase
├── may_chu/
│   ├── __init__.py                     # Đánh dấu package Python may_chu
│   ├── bao_mat.py                      # Xác thực tài khoản scrypt + JWT HS256 (365 ngày) lưu trong HttpOnly Cookie
│   ├── cau_hinh.py                     # Đọc biến môi trường, PHIEN_BAN_GIAO_DIEN ("2026.12.25.1") & múi giờ UTC+7
│   ├── ket_noi_csdl.py                 # Lớp trừu tượng KhoDuLieu + 3 cài đặt: KhoPostgres, KhoSupabase, KhoTamCucBo
│   ├── luoc_do.py                      # Các Pydantic BaseModel validate dữ liệu vào/ra cho toàn bộ API
│   ├── ung_dung.py                     # Khởi tạo FastAPI app, gắn 9 router, /api/suc-khoe & static cục bộ
│   ├── dich_vu/
│   │   ├── __init__.py                 # Đánh dấu package dịch vụ
│   │   ├── gui_thong_bao.py            # Gửi Web Push (pywebpush), tự xóa subscription lỗi 404/410
│   │   ├── ke_hoach_helper.py          # Chuẩn hóa kỳ kế hoạch (ngày/tuần/tháng), sắp xếp & tính tiến độ
│   │   ├── lap_lich.py                 # Nghiệp vụ quét nhắc nhở lặp, kế hoạch theo giờ/buổi, Smart Nudge, tổng kết (gồm chi tiêu), thời tiết
│   │   ├── lich_chinh_thong.py         # Tiện ích lịch chính thống động cho mọi năm (Thứ Hai–CN, monthrange, cộng tháng qua biên năm)
│   │   ├── thoi_tiet.py                # Tích hợp Open-Meteo Forecast/Geocoding, bảng tọa độ VN & Nominatim Reverse
│   │   ├── thong_ke_thoi_quen.py       # Tổng hợp dữ liệu biểu đồ hoàn thành thói quen theo 7 ngày / 30 ngày
│   │   ├── tinh_chuoi_thoi_quen.py     # Thuật toán tính chuỗi ngày liên tiếp (chuoi_hien_tai) & kỷ lục (chuoi_ky_luc)
│   │   └── xu_ly_ai.py                 # Tích hợp Google Gemini (Text + Vision) & 18 hàm Function Calling
│   └── tuyen_duong/
│       ├── __init__.py                 # Đánh dấu package tuyến đường
│       ├── chi_tieu.py                 # API CRUD /api/chi-tieu, thống kê & hạn mức ngân sách tháng
│       ├── ke_hoach.py                 # API CRUD /api/ke-hoach, dời lịch & quét thông minh
│       ├── lich_tu_dong.py             # API Cron /api/lich-tu-dong/* bảo vệ bởi CRON_SECRET
│       ├── nhac_nho.py                 # API CRUD /api/nhac-nho & hoãn/sửa giờ/kiểm tra đến hạn
│       ├── thoi_quen.py                # API CRUD /api/thoi-quen, check-in & thống kê Chart.js
│       ├── thoi_tiet.py                # API /api/thoi-tiet/* quản lý tọa độ GPS & tra cứu dự báo
│       ├── thong_bao.py                # API /api/thong-bao/* đăng ký Push, gửi thử & xem nhịp tim Cron
│       ├── tro_chuyen.py               # API /api/tin-nhan & POST /api/tro-chuyen (hỗ trợ ảnh Base64)
│       └── xac_thuc.py                 # API /api/xac-thuc/* đăng nhập tài khoản, JWT 365 ngày & đăng xuất tất cả thiết bị
├── giao_dien/
│   ├── index.html                      # Giao diện đơn trang 5 tab, hộp thoại Cài đặt, chuông nhắc & màn hình khóa PIN
│   ├── manifest.json                   # Khai báo PWA ("Vợ yêu", standalone, theme #1A1AFF)
│   ├── dich-vu-nen.js                  # Service Worker xử lý Push Notification & nút bấm trên thông báo
│   ├── bieu_tuong/                     # Icon PWA 192x192, 512x512 và badge-96.png cho thanh trạng thái Android
│   ├── kieu_dang/
│   │   └── tuy_chinh.css               # CSS tùy biến bổ sung cho Tailwind: Dark Mode (#0F172A), cuộn mượt, ẩn thanh cuộn
│   └── ma_nguon/
│       ├── bong_bong_chat.js           # Bong bóng chat nổi kéo thả trên Mobile & cửa sổ Mini-Chat nhanh
│       ├── bottom_sheet.js             # Quản lý Bottom Sheet (Mobile) / Modal gọn (Desktop) cho các form thêm mới
│       ├── chi_tieu_ui.js              # UI Sub-tab Chi tiêu (ngân sách, Chart.js doughnut, danh mục, + Ghi nhanh, Sửa/Xóa)
│       ├── chuong_bao.js               # Tổng hợp 3 kiểu chuông bằng Web Audio API & điều khiển rung điện thoại
│       ├── dang_ky_thong_bao.js        # Đăng ký Service Worker/VAPID, quét định kỳ 20s, setTimeout đúng giây & trạng thái Cron
│       ├── giao_dien_toi.js            # Bật/tắt Dark Mode, lưu localStorage & đồng bộ meta theme-color
│       ├── giao_tiep_api.js            # Tầng gọi fetch API tập trung (credentials: include, xử lý lỗi 401/JSON)
│       ├── giong_noi.js                # Tích hợp Web Speech API (vi-VN) cho nút Micro nhập giọng nói
│       ├── hinh_anh.js                 # Đọc và nén ảnh <=1280px JPEG ngay trên trình duyệt trước khi gửi Vision
│       ├── huong_dan_nhanh.js          # Modal hướng dẫn nhanh 30 giây hiển thị 1 lần đầu & mở lại từ Cài đặt
│       ├── ke_hoach_ui.js              # UI tab Kế hoạch (điều hướng ◀/▶, khung giờ, dời khi khác, Optimistic UI)
│       ├── khung_chat.js               # UI khung chat, Menu + 6 ô nhanh, Action Cards viền màu & preview ảnh
│       ├── thoi_tiet_ui.js             # UI Vị trí & Thời tiết trong Cài đặt (GPS, tìm tỉnh/huyện, đồng bộ tự động)
│       ├── thong_ke_ui.js              # UI tab Thống kê vẽ biểu đồ Chart.js theo tuần/tháng & tự đổi màu Dark Mode
│       ├── trang_thai_trong.js         # Thành phần trạng thái trống bấm được (+ Thêm mục đầu tiên & Nhờ Vợ yêu)
│       └── ung_dung.js                 # Điểm điều phối chính: Today Strip, Badges, Bottom Sheet, đồng bộ 15s & CRUD
└── kiem_thu/
    └── test_api_nen_tang.py            # Bộ kiểm thử tự động pytest (37 test cases) chạy trên KhoTamCucBo
```

---

## 3. Cấu trúc Cơ sở dữ liệu (Supabase)

Tất cả 11 bảng trong schema `public` đều đã bật **Row Level Security (`RLS`)** để chặn truy cập từ `anon` key phía trình duyệt; Backend truy vấn qua `DATABASE_URL` (ưu tiên `KhoPostgres` với `SimpleConnectionPool`) hoặc `SUPABASE_URL` + `SUPABASE_KEY` (`KhoSupabase`).

| Tên bảng | Cột & Kiểu dữ liệu | Ràng buộc / Enum / Trạng thái trong code |
| --- | --- | --- |
| **`public.tin_nhan`** | `ma` `bigserial PK`<br>`vai_tro` `text NOT NULL`<br>`noi_dung` `text NOT NULL`<br>`du_lieu_kem` `jsonb NULL`<br>`thoi_gian_tao` `timestamptz NOT NULL DEFAULT now()` | - `vai_tro`: `'nguoi_dung'`, `'tro_ly'`<br>- `du_lieu_kem`: mảng JSON Action Card hoặc metadata chống trùng cron (`loai`: `'nhac_nho'`, `'ke_hoach'`, `'thoi_quen'`, `'ke_hoach_mo_man'`, `'ke_hoach_hoi_tham'`, `'gom_ke_hoach_buoi'`, `'thoi_tiet_sang'`, `'canh_bao_sap_mua'`, `'nhac_thoi_quen'`)<br>- Index: `(thoi_gian_tao ASC, ma ASC)` |
| **`public.nhac_nho`** | `ma` `bigserial PK`<br>`cong_viec` `text NOT NULL`<br>`thoi_gian_nhac` `timestamptz NOT NULL`<br>`quy_tac_lap` `text NOT NULL DEFAULT 'khong'`<br>`trang_thai` `text NOT NULL DEFAULT 'cho_nhac'`<br>`thoi_gian_tao` `timestamptz NOT NULL DEFAULT now()` | - `quy_tac_lap`: `'khong'`, `'hang_ngay'`, `'hang_tuan'`, `'hang_thang'`<br>- `trang_thai`: `'cho_nhac'`, `'da_gui'`, `'da_xong'`, `'hoan'`<br>- Index: `(trang_thai, thoi_gian_nhac)` |
| **`public.thoi_quen`** | `ma` `bigserial PK`<br>`ten_thoi_quen` `text NOT NULL`<br>`muc_tieu_ngay` `integer NOT NULL DEFAULT 1`<br>`chuoi_hien_tai` `integer NOT NULL DEFAULT 0`<br>`chuoi_ky_luc` `integer NOT NULL DEFAULT 0`<br>`dang_hoat_dong` `boolean NOT NULL DEFAULT true`<br>`thoi_gian_tao` `timestamptz NOT NULL DEFAULT now()` | - `muc_tieu_ngay >= 1`<br>- `chuoi_hien_tai >= 0`, `chuoi_ky_luc >= 0`<br>- Dùng làm bảng cha cho `nhat_ky_thoi_quen` |
| **`public.nhat_ky_thoi_quen`** | `ma` `bigserial PK`<br>`ma_thoi_quen` `bigint NOT NULL`<br>`ngay_ghi_nhan` `date NOT NULL`<br>`da_hoan_thanh` `boolean NOT NULL DEFAULT true`<br>`ghi_chu` `text NULL` | - **FK**: `ma_thoi_quen` → `public.thoi_quen(ma) ON DELETE CASCADE`<br>- **Unique**: `(ma_thoi_quen, ngay_ghi_nhan)`<br>- Index: `(ma_thoi_quen, ngay_ghi_nhan DESC)` |
| **`public.thiet_bi_thong_bao`** | `ma` `bigserial PK`<br>`dia_chi_push` `text NOT NULL UNIQUE`<br>`khoa_p256dh` `text NOT NULL`<br>`khoa_auth` `text NOT NULL`<br>`ten_thiet_bi` `text NULL`<br>`thoi_gian_tao` `timestamptz NOT NULL DEFAULT now()` | - `dia_chi_push`: endpoint FCM/PushManager duy nhất; tự xóa khi FCM trả `404` hoặc `410` |
| **`public.ke_hoach`** | `ma` `bigserial PK`<br>`tieu_de` `text NOT NULL`<br>`mo_ta` `text NULL`<br>`loai_ke_hoach` `text NOT NULL DEFAULT 'ngay'`<br>`ngay_muc_tieu` `date NOT NULL`<br>`gio_bat_dau` `time NULL`<br>`gio_ket_thuc` `time NULL`<br>`da_nhac_truoc` `boolean NOT NULL DEFAULT false`<br>`da_nhac_ket_thuc` `boolean NOT NULL DEFAULT false`<br>`muc_do_uu_tien` `text NOT NULL DEFAULT 'trung_binh'`<br>`da_hoan_thanh` `boolean NOT NULL DEFAULT false`<br>`thoi_gian_hoan_thanh` `timestamptz NULL`<br>`thoi_gian_tao` `timestamptz NOT NULL DEFAULT now()` | - `loai_ke_hoach`: `'ngay'`, `'tuan'`, `'thang'` (quy chiếu Thứ Hai cho `'tuan'`, ngày mùng 1 cho `'thang'`)<br>- `muc_do_uu_tien`: `'cao'`, `'trung_binh'`, `'thap'`<br>- Index: `(loai_ke_hoach, ngay_muc_tieu, da_hoan_thanh)` |
| **`public.cai_dat_nguoi_dung`** | `ma` `text PK DEFAULT 'mac_dinh'`<br>`vi_do` `double precision NOT NULL DEFAULT 10.8231`<br>`kinh_do` `double precision NOT NULL DEFAULT 106.6297`<br>`ten_vi_tri` `text NOT NULL DEFAULT 'TP. Hồ Chí Minh'`<br>`bat_nhac_thoi_tiet` `boolean NOT NULL DEFAULT true`<br>`lan_quet_cron_gan_nhat` `timestamptz NULL`<br>`thoi_gian_cap_nhat` `timestamptz NOT NULL DEFAULT now()` | - Bảng 1 dòng (`ma = 'mac_dinh'`) lưu tọa độ thời tiết + mốc nhịp tim Cron ngoài gần nhất |
| **`public.chi_tieu`** | `ma` `bigserial PK`<br>`so_tien` `bigint NOT NULL`<br>`danh_muc` `text NOT NULL`<br>`mo_ta` `text NOT NULL`<br>`ngay_chi` `date NOT NULL DEFAULT current_date`<br>`thoi_gian_tao` `timestamptz NOT NULL DEFAULT now()` | - `so_tien > 0`<br>- `danh_muc`: `'an_uong'`, `'di_chuyen'`, `'nha_cua'`, `'mua_sam'`, `'hoc_tap'`, `'giai_tri'`, `'khac'`<br>- Index: `(ngay_chi DESC, ma DESC)` và `(danh_muc, ngay_chi)` |
| **`public.ngan_sach_chi_tieu`** | `ma` `bigserial PK`<br>`thang_nam` `text NOT NULL UNIQUE`<br>`han_muc_thang` `bigint NOT NULL DEFAULT 3000000`<br>`thoi_gian_cap_nhat` `timestamptz NOT NULL DEFAULT now()` | - `thang_nam`: định dạng `YYYY-MM`<br>- `han_muc_thang > 0` |
| **`public.chi_tieu_dinh_ky`** | `ma` `bigserial PK`<br>`mo_ta` `text NOT NULL`<br>`so_tien` `bigint NOT NULL`<br>`danh_muc` `text NOT NULL`<br>`ngay_trong_thang` `integer NOT NULL`<br>`tu_dong_ghi` `boolean NOT NULL DEFAULT false`<br>`thang_da_xu_ly` `text NULL`<br>`dang_hoat_dong` `boolean NOT NULL DEFAULT true`<br>`thoi_gian_tao` `timestamptz NOT NULL DEFAULT now()` | - `ngay_trong_thang` `1–31`<br>- `tu_dong_ghi`: tự ghi hoặc nhắc xác nhận<br>- `thang_da_xu_ly`: `YYYY-MM` chống đúp<br>- Index: `(dang_hoat_dong, ngay_trong_thang)` |
| **`public.nguoi_dung`** | `ma` `bigserial PK`<br>`ten_dang_nhap` `text NOT NULL UNIQUE`<br>`mat_khau_bam` `text NOT NULL`<br>`ten_hien_thi` `text NOT NULL DEFAULT 'Chủ nhân'`<br>`vai_tro` `text NOT NULL DEFAULT 'quan_tri'`<br>`dang_hoat_dong` `boolean NOT NULL DEFAULT true`<br>`phien_ban_token` `integer NOT NULL DEFAULT 1`<br>`so_lan_nhap_sai` `integer NOT NULL DEFAULT 0`<br>`khoa_dang_nhap_den` `timestamptz NULL`<br>`lan_dang_nhap_gan_nhat` `timestamptz NULL`<br>`thoi_gian_tao` `timestamptz NOT NULL DEFAULT now()` | - `mat_khau_bam`: định dạng `scrypt$salt_hex$hash_hex`<br>- Sai 5 lần khóa 15 phút (`429`)<br>- `phien_ban_token`: tăng +1 khi đăng xuất tất cả thiết bị<br>- Index: `ten_dang_nhap` |

---

## 4. Danh sách API Endpoints (Backend)

Nhóm xác thực/sức khỏe không yêu cầu cookie đăng nhập; toàn bộ 9 router nghiệp vụ (`/api/tin-nhan`, `/api/tro-chuyen`, `/api/nhac-nho`, `/api/thoi-quen`, `/api/ke-hoach`, `/api/chi-tieu`, `/api/thoi-tiet`, `/api/thong-bao`) đều được bảo vệ bởi `yeu_cau_xac_thuc` (kiểm tra JWT `phien_vo_yeu` và đối chiếu `phien_ban_token` trên CSDL); nhóm `/api/lich-tu-dong/*` bảo vệ bởi `xac_thuc_cron` (`?key=`, header `X-Cron-Secret`, hoặc `Authorization: Bearer`).

| Method | Đường dẫn | Tham số (Query / Body) | Mô tả ngắn & dữ liệu trả về |
| --- | --- | --- | --- |
| `GET` | `/api/suc-khoe` | Không | Kiểm tra server, `phien_ban` (`2026.12.25.1`), `che_do_csdl`, `gio_viet_nam`, cờ Gemini/VAPID/đăng nhập |
| `GET` | `/api/xac-thuc/trang-thai` | Không | Trả về `{ yeu_cau_dang_nhap, da_dang_nhap, nguoi_dung }` kèm Sliding Refresh cookie nếu còn < 180 ngày |
| `POST` | `/api/xac-thuc/dang-nhap` | Body: `{ ten_dang_nhap, mat_khau, ghi_nho_thiet_bi? }` | Kiểm tra `scrypt`, khóa 15p nếu sai 5 lần (`429`), cấp JWT `phien_vo_yeu` (`365` ngày hoặc `1` ngày) |
| `POST` | `/api/xac-thuc/dang-xuat` | Không | Xóa cookie phiên `phien_vo_yeu` trên thiết bị hiện tại |
| `POST` | `/api/xac-thuc/dang-xuat-tat-ca` | Cookie/Bearer JWT | Tăng `phien_ban_token + 1` thu hồi mọi thiết bị và xóa cookie hiện tại |
| `GET` | `/api/tin-nhan` | Query: `gioi_han` (`1–500`, mặc định `100`) | Lấy lịch sử `tin_nhan` theo thời gian tăng dần |
| `POST` | `/api/tro-chuyen` | Body: `{ noi_dung, hinh_anh_base64?, loai_mime_anh? }` | Lưu tin nhắn, chạy Gemini Function Calling/Vision, trả `{ tin_nhan_nguoi_dung, tin_nhan_tro_ly, cap_nhat_du_lieu }` |
| `GET` | `/api/nhac-nho` | Query: `trang_thai?` | Liệt kê nhắc nhở (lọc tùy chọn theo trạng thái) |
| `POST` | `/api/nhac-nho` | Body: `{ cong_viec, thoi_gian_nhac, quy_tac_lap? }` | Tạo lịch nhắc mới (`201 Created`) |
| `POST` | `/api/nhac-nho/kiem-tra-den-han` | Không | Quét nhắc nhở đến hạn khi mở app (không ghi nhận nhịp tim Cron) |
| `PATCH` | `/api/nhac-nho/{ma}` | Body: `{ hanh_dong, so_phut_hoan?, thoi_gian_nhac_moi?, cong_viec_moi? }` | Cập nhật `da_xong`, `hoan` (+phút), `cho_nhac`, hoặc `sua_gio` |
| `DELETE` | `/api/nhac-nho/{ma}` | Path: `ma` | Xóa nhắc nhở (`{ da_xoa, ma }`) |
| `GET` | `/api/thoi-quen` | Không | Lấy danh sách thói quen đang hoạt động kèm `da_hoan_thanh_hom_nay` |
| `GET` | `/api/thoi-quen/thong-ke` | Query: `pham_vi` (`tuan` \| `thang`), `thang?`, `ngay_tham_chieu?` | Trả về thống kê theo tuần Thứ 2–CN hoặc tháng 01–cuối tháng (3 trạng thái kỳ) |
| `POST` | `/api/thoi-quen` | Body: `{ ten_thoi_quen, muc_tieu_ngay? }` | Tạo thói quen mới (`409` nếu trùng tên) |
| `POST` | `/api/thoi-quen/{ma}/ghi-nhan` | Body: `{ da_hoan_thanh?, ngay_ghi_nhan?, ghi_chu? }` | Check-in hoặc hủy check-in, tự tính lại chuỗi hiện tại & kỷ lục |
| `DELETE` | `/api/thoi-quen/{ma}` | Path: `ma` | Xóa thói quen & toàn bộ nhật ký liên quan |
| `GET` | `/api/ke-hoach` | Query: `loai_ke_hoach`, `ngay_muc_tieu?`, `trang_thai`, `chi_ky_hien_tai?` | Lấy danh sách kế hoạch theo ngày/tuần/tháng kèm `tien_do` (`tong_so`, `da_hoan_thanh`, `ty_le_phan_tram`) |
| `POST` | `/api/ke-hoach` | Body: `{ tieu_de, mo_ta?, loai_ke_hoach?, ngay_muc_tieu?, gio_bat_dau?, gio_ket_thuc?, muc_do_uu_tien? }` | Tạo kế hoạch mới (`422` nếu `gio_ket_thuc <= gio_bat_dau`) |
| `POST` | `/api/ke-hoach/kiem-tra-thong-minh` | Không | Quét nhắc mở màn, hỏi thăm hết giờ & nhắc gom buổi khi app đang mở |
| `PATCH` | `/api/ke-hoach/{ma}` | Body: `{ tieu_de?, mo_ta?, da_hoan_thanh?, muc_do_uu_tien?, loai_ke_hoach?, ngay_muc_tieu?, gio_bat_dau?, gio_ket_thuc?, xoa_khung_gio?, hanh_dong_chuyen? }` | Cập nhật, dời khi khác (tự reset `da_nhac_truoc`/`da_nhac_ket_thuc`), hoặc `lam_hom_nay`/`doi_ngay_mai` |
| `DELETE` | `/api/ke-hoach/{ma}` | Path: `ma` | Xóa mục kế hoạch |
| `GET` | `/api/chi-tieu` | Query: `ngay?`, `thang?`, `danh_muc?`, `gioi_han?` | Liệt kê các khoản chi theo ngày, tháng (`YYYY-MM`) hoặc danh mục |
| `POST` | `/api/chi-tieu` | Body: `{ so_tien, danh_muc?, mo_ta, ngay_chi? }` | Tạo khoản chi tiêu mới (`201 Created`) |
| `PATCH` | `/api/chi-tieu/{ma}` | Body: `{ so_tien?, danh_muc?, mo_ta?, ngay_chi? }` | Chỉnh sửa thông tin một khoản chi tiêu |
| `DELETE` | `/api/chi-tieu/{ma}` | Path: `ma` | Xóa khoản chi tiêu (`{ da_xoa, ma }`) |
| `GET` | `/api/chi-tieu/thong-ke` | Query: `thang?` (`YYYY-MM`) | Trả về `tong_hom_nay`, `tong_thang_nay`, `han_muc_thang`, `con_lai`, `ty_le_phan_tram`, `so_ngay_con_lai`, `muc_chi_an_toan_ngay`, `da_vuot_ngan_sach`, `theo_danh_muc`, `giao_dich_gan_day` |
| `PUT` | `/api/chi-tieu/ngan-sach` | Body: `{ thang_nam?, han_muc_thang }` | Cập nhật hạn mức chi tiêu tháng |
| `GET` | `/api/chi-tieu/xuat-csv` | Query: `thang?` (`YYYY-MM`) | Xuất CSV chuẩn UTF-8 BOM (`\ufeff`) cho Excel |
| `GET` | `/api/chi-tieu/dinh-ky` | Không | Liệt kê khoản chi định kỳ kèm cờ `da_ghi_thang_nay` |
| `POST` | `/api/chi-tieu/dinh-ky` | Body: `{ mo_ta, so_tien, danh_muc?, ngay_trong_thang?, tu_dong_ghi? }` | Tạo khoản chi định kỳ (`201 Created`) |
| `PATCH` | `/api/chi-tieu/dinh-ky/{ma}` | Body: `{ mo_ta?, so_tien?, danh_muc?, ngay_trong_thang?, tu_dong_ghi?, dang_hoat_dong? }` | Sửa thông tin khoản định kỳ |
| `DELETE` | `/api/chi-tieu/dinh-ky/{ma}` | Path: `ma` | Xóa khoản chi định kỳ |
| `POST` | `/api/chi-tieu/dinh-ky/{ma}/ghi-thang-nay` | Body: `{ so_tien_thuc_te?, ghi_de? }` | Ghi nhanh 1 chạm vào `chi_tieu` (`409` nếu đã ghi tháng này) |
| `GET` | `/api/thoi-tiet/hien-tai` | Không | Trả về `vi_tri`, dự báo `ca_ngay`, cảnh báo `sap_mua` 3 giờ tới từ Open-Meteo |
| `POST` | `/api/thoi-tiet/vi-tri` | Body: `{ vi_do, kinh_do, ten_vi_tri?, bat_nhac_thoi_tiet? }` | Lưu tọa độ GPS (nếu `ten_vi_tri` trống sẽ tự reverse-geocode) & bật/tắt nhắc |
| `GET` | `/api/thoi-tiet/tim-dia-diem` | Query: `ten` (`1–120` ký tự) | Tra tọa độ (ưu tiên bảng 63 tỉnh/địa danh VN, fallback Open-Meteo VN) |
| `POST` | `/api/thoi-tiet/kiem-tra-chu-dong` | Không | Quét mưa 1–3 giờ tới khi mở app (chống lặp trong 4 giờ) |
| `GET` | `/api/thong-bao/khoa-cong-khai` | Không | Trả về `{ vapid_public_key, da_cau_hinh }` |
| `POST` | `/api/thong-bao/dang-ky` | Body: `{ dia_chi_push, khoa_p256dh, khoa_auth, ten_thiet_bi? }` | Lưu/cập nhật `PushSubscription` của thiết bị |
| `POST` | `/api/thong-bao/thu-nghiem` | Không | Gửi Web Push thử nghiệm tới tất cả thiết bị |
| `POST` | `/api/thong-bao/quet-cuc-bo` | Không | Chỉ chạy cục bộ (`403` trên Vercel) để quét nhắc nhở |
| `GET` | `/api/thong-bao/trang-thai-cron` | Không | Trả `{ dang_hoat_dong, lan_quet_gan_nhat, co_cron_secret, duong_dan_quet }` |
| `GET` | `/api/lich-tu-dong/quet-nhac-nho` | Auth Cron | Ghi nhận nhịp tim Cron, quét nhắc nhở đến hạn, tạo lịch lặp & quét kế hoạch thông minh |
| `GET` | `/api/lich-tu-dong/tong-ket-ngay` | Auth Cron | Tổng kết cuối ngày bằng Gemini AI (`22:00 VN`), lưu chat & đẩy Web Push |
| `GET` | `/api/lich-tu-dong/nhac-thoi-quen` | Auth Cron | Smart Nudge `21:00 VN` nhắc thói quen chưa check-in hôm nay |
| `GET` | `/api/lich-tu-dong/thoi-tiet-sang` | Auth Cron | Gửi bản tin dự báo cả ngày (`06:00 VN`) vào chat & đẩy Web Push |
| `GET` | `/api/lich-tu-dong/kiem-tra-sap-mua` | Auth Cron | Kiểm tra mưa 1–3 giờ tới (`16:30 VN`), chống lặp 4 giờ |
| `GET` | `/api/lich-tu-dong/quet-ke-hoach` | Auth Cron | Quét riêng kế hoạch có khung giờ (nhắc mở màn & hỏi thăm hết giờ) |
| `GET` | `/api/lich-tu-dong/gom-ke-hoach` | Query: `buoi?` (`sang`\|`chieu`) + Auth Cron | Nhắc gom các kế hoạch chưa xong không đặt giờ vào `08:00` hoặc `15:00` |

---

## 5. Cấu hình AI & Function Calling

- **Model đang dùng (`may_chu/cau_hinh.py` & `may_chu/dich_vu/xu_ly_ai.py`)**:
  - Model chính cấu hình qua biến `GEMINI_MODEL` (mặc định **`gemini-3.5-flash-lite`**).
  - Danh sách dự phòng tự động (`MODEL_DU_PHONG_MAC_DINH`): `("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")` — thử lần lượt nếu model chính lỗi/timeout (`timeout=12_000` ms, `retry_options=2`).
  - Hỗ trợ đọc ảnh **Gemini Vision** (`image/jpeg`, `image/png`, `image/webp`) trong cùng luồng `xu_ly_tro_chuyen_ai` (tối đa 6 vòng gọi hàm/lượt chat, `automatic_function_calling` tắt để tự kiểm soát vòng lặp & thu thập `hanh_dong_da_ghi` làm Action Card).
  - Khi thiếu `GEMINI_API_KEY` hoặc mất kết nối Gemini hoàn toàn, trả về câu phản hồi dự phòng nhẹ nhàng kèm giờ VN hiện tại.
- **Tóm tắt System Prompt (`SYSTEM_PROMPT_VO_YEU` + `_xay_dung_huong_dan_he_thong`)**:
  - Xưng hô thân mật `"em"` – `"anh"`, trả lời ngắn gọn, ấm áp, luôn suy luận thời gian theo `Asia/Ho_Chi_Minh (UTC+7)`.
  - Tiêm trực tiếp dữ liệu thật từ Supabase vào System Prompt ở mỗi lượt: thời gian hiện tại VN, vị trí đã lưu, danh sách nhắc nhở đang chờ/hoãn (gắn nhãn `Sắp tới` hoặc `Đã quá giờ`), thói quen đang theo dõi (kèm chuỗi), kế hoạch chưa xong của **hôm nay**, **ngày mai** (kèm khung giờ), và **tuần này**.
  - **Quy tắc chống bịa lịch**: Tuyệt đối chỉ tin danh sách *"Nhắc nhở hiện tại trong CSDL"* hoặc kết quả từ `xem_nhac_nho`; cấm nhắc lại lịch cũ từ lịch sử trò chuyện nếu không còn trong CSDL và không nói giờ đã qua là sắp tới.
  - Khi người dùng báo đang ở địa điểm mới → bắt buộc gọi `cap_nhat_vi_tri` trước khi trả lời thời tiết; khi gửi ảnh thời khóa biểu/hóa đơn → gọi hàng loạt `tao_nhac_nho` / `tao_ke_hoach`.

### Danh sách 18 Tools (Function Calling) của Gemini

1. `tao_nhac_nho(cong_viec: str, thoi_gian_nhac: str, quy_tac_lap: str = "khong")` — Tạo nhắc nhở (ISO-8601 `+07:00`, `quy_tac_lap` ∈ `khong | hang_ngay | hang_tuan | hang_thang`).
2. `xem_nhac_nho(trang_thai: str = "cho_nhac")` — Xem nhắc nhở kèm `gio_hien_tai` và cờ `da_qua_gio`.
3. `hoan_thanh_nhac_nho(ma_nhac_nho: Optional[int] = None, tu_khoa: Optional[str] = None)` — Đánh dấu nhắc nhở `'da_xong'`.
4. `ghi_nhan_thoi_quen(ten_thoi_quen: str, da_hoan_thanh: bool = True, ghi_chu: Optional[str] = None)` — Check-in hoặc hủy check-in thói quen hôm nay (tự tạo thói quen mới nếu chưa có và `da_hoan_thanh=True`).
5. `tao_ke_hoach(tieu_de: str, loai_ke_hoach: str = "ngay", muc_do_uu_tien: str = "trung_binh", ngay_muc_tieu: Optional[str] = None, mo_ta: Optional[str] = None, gio_bat_dau: Optional[str] = None, gio_ket_thuc: Optional[str] = None)` — Tạo kế hoạch ngày/tuần/tháng (hỗ trợ khung giờ `HH:MM` cho kế hoạch ngày).
6. `xem_ke_hoach(loai_ke_hoach: str = "ngay", trang_thai: str = "tat_ca")` — Xem kế hoạch và tiến độ hoàn thành.
7. `hoan_thanh_ke_hoach(ma_ke_hoach: Optional[int] = None, tu_khoa: Optional[str] = None, loai_ke_hoach: Optional[str] = None, da_hoan_thanh: bool = True)` — Đánh dấu xong hoặc mở lại kế hoạch.
8. `cap_nhat_vi_tri(ten_dia_diem: str)` — Lưu vị trí mới vào `cai_dat_nguoi_dung` và trả về luôn dự báo thời tiết tại nơi đó.
9. `xem_thoi_tiet(ten_dia_diem: Optional[str] = None)` — Xem dự báo Sáng/Trưa-Chiều/Tối và khả năng mưa 3 giờ tới (mặc định theo vị trí đã lưu).
10. `ghi_nhan_chi_tieu(danh_sach_khoan_chi: list[dict])` — Ghi 1 hoặc nhiều khoản chi cùng lúc (tự quy đổi `35k`/`2tr5` ra VNĐ, phân loại 7 danh mục, hỗ trợ ảnh Vision hóa đơn/bill).
11. `xem_thong_ke_chi_tieu(pham_vi: str = "hom_nay", thang_nam: Optional[str] = None, danh_muc: Optional[str] = None)` — Trả số liệu chi tiêu thực tế theo ngày/tháng/danh mục.
12. `xoa_chi_tieu(ma_chi_tieu: Optional[int] = None, tu_khoa: Optional[str] = None)` — Xóa khoản chi vừa ghi hoặc theo mã/từ khóa.
13. `sua_chi_tieu(ma_chi_tieu, tu_khoa, so_tien_moi, danh_muc_moi, mo_ta_moi, ngay_chi_moi)` — Sửa khoản chi tiêu (trả `can_lam_ro: true` nếu trùng nhiều bản ghi).
14. `sua_nhac_nho(ma_nhac_nho, tu_khoa, cong_viec_moi, thoi_gian_nhac_moi, quy_tac_lap_moi)` — Sửa giờ, nội dung hoặc quy tắc lặp nhắc nhở.
15. `xoa_nhac_nho(ma_nhac_nho, tu_khoa)` — Xóa nhắc nhở theo mã hoặc từ khóa.
16. `sua_ke_hoach(ma_ke_hoach, tu_khoa, tieu_de_moi, ngay_muc_tieu_moi, gio_bat_dau_moi, gio_ket_thuc_moi, muc_do_uu_tien_moi, xoa_khung_gio)` — Sửa kế hoạch & reset cờ nhắc khi đổi lịch.
17. `xoa_ke_hoach(ma_ke_hoach, tu_khoa)` — Xóa kế hoạch theo mã hoặc từ khóa.
18. `tao_chi_tieu_dinh_ky(mo_ta, so_tien, danh_muc="nha_cua", ngay_trong_thang=1, tu_dong_ghi=False)` — Tạo khoản chi định kỳ hằng tháng qua chat.

---

## 6. Kiến trúc Frontend, PWA & Cron Job

- **Bố cục 5 Tab responsive & Nâng cấp UX (`giao_dien/index.html`, `ung_dung.js`, `bottom_sheet.js`)**:
  - Trên mobile hiển thị 5 tab dưới đáy màn hình (`Trò chuyện`, `Nhắc nhở`, `Thói quen`, `Kế hoạch`, `Thống kê`) kèm **badge đếm số** việc chờ; trên desktop (`>= 1024px`) cố định cột trái `Trò chuyện` và cột phải chuyển giữa `Nhắc & Thói quen`, `Kế hoạch`, `Thống kê`.
  - **Today Strip (`#today-strip`)**: Dải tóm tắt 4 pill siêu gọn (`{nhiệt độ}°`, `{số nhắc}`, `{x}/{y}`, `{chi tiêu}`) dùng icon SVG mảnh & `tabular-nums`, kèm popover chi tiết thời tiết khi bấm vào pill đầu và nút thu gọn `▲` ở rìa phải.
  - **Cơ chế "Xem trước – Thêm sau" (`bottom_sheet.js`)**: Ẩn form tạo mới dài khỏi luồng cuộn chính, mở bằng nút nổi **`+` (FAB)** (tự ẩn khi danh sách trống) hoặc **`+ Thêm mới`** trên desktop; mỗi tab có 1 dòng phụ đề ngắn và **Actionable Empty State** (`+ Thêm mục đầu tiên` & `💬 Nhờ Vợ yêu giúp`).
  - **Trò chuyện (`khung_chat.js`)**: Hàng chip gợi ý trượt ngang có fade mờ mép phải (`.cuon-ngang-fade`), ô nhập gọn 3 khối (đưa Micro `giong_noi.js` vào trong mép phải `<textarea>`, nút gửi SVG, bỏ nút Camera rời vì đã có trong menu `+` 6 ô), bong bóng typing `"Vợ yêu đang xem và ghi chú..."`, **Toast điều hướng `Xem ngay`**.
  - **Nhắc nhở (`ung_dung.js`)**: Lọc `Đang chờ` / `Tất cả` / `Đã xong`, hỗ trợ Optimistic UI, nút **`Sửa giờ`** mở form chỉnh nội dung + ngày giờ ngay trong thẻ.
  - **Thói quen (`ung_dung.js`)**: Thanh tiến độ ngày ở đầu tab, thẻ check-list 2 dòng với vòng tròn check-in lớn (`✓`) + 1 dòng chuỗi/kỷ lục + nút menu **`⋮`** chứa thao tác `Xóa`.
  - **Kế hoạch (`ke_hoach_ui.js`)**: 3 mục `Hôm nay` / `Tuần này` / `Tháng này`, thanh chọn ngày gọn (ẩn thanh tiến độ khi `0/0`), điều hướng **`◀` / `▶`** + `Hôm nay`, nút **`Dời khi khác`**.
  - **Thống kê (`thong_ke_ui.js` & `chi_tieu_ui.js`)**: Gồm 2 mục con **`Thói quen` | `Chi tiêu`**; khoảng ngày tiếng Việt `18/12 – 24/12/2026`, biểu đồ **Rounded Bar Chart** tô sáng ngày hôm nay và khoảng đệm đáy `pb-24` tránh thanh điều hướng.
  - **Cài đặt 2 tầng (`⚙️`) & Hướng dẫn nhanh 30 giây (`huong_dan_nhanh.js`)**: Thẻ tài khoản đang đăng nhập (`Đăng xuất`), Nhóm 1 (Dark Mode, Bong bóng chat nhanh, 3 kiểu chuông, Vị trí & Thời tiết rút gọn 1 dòng + nút `Đổi nơi`, `Cách dùng nhanh`, `Cài ứng dụng PWA`); Nhóm 2 thu gọn trong `<details>` (`Thông báo đẩy`, `Báo giờ khi tắt app 24/7`, `Làm mới dữ liệu`, `Đăng xuất tất cả thiết bị`). Modal hướng dẫn 30 giây hiện 1 lần đầu với 4 câu chat mẫu bấm thử trực tiếp.
  - **Vạch chia ngày chat & Bong bóng chat nổi (`khung_chat.js` & `bong_bong_chat.js`)**: Nhóm tin nhắn theo ngày chuẩn `Asia/Ho_Chi_Minh` (`Hôm nay`, `Hôm qua`, `Thứ X, dd/mm`), tự chèn vạch chia khi qua nửa đêm; bong bóng chat nổi 52×52px kéo thả dính mép trên Mobile khi ở tab khác để mở Mini-Chat Pop-up nhanh (kèm tài liệu mở rộng Android Native tại `02_KE_HOACH_BONG_BONG_CHAT_MOBILE.md`).
- **Action Cards & Dark Mode**:
  - **Action Cards (`khung_chat.js`)**: Phân biệt bằng **viền trái 4px theo màu** (`nhac_nho` xanh dương, `ke_hoach` tím, `thoi_quen` xanh lá, `chi_tieu` cam), bấm vào tiêu đề để nhảy tới tab tương ứng và giữ nguyên các nút thao tác (`[Sửa giờ]`, `[Hủy]`, `[Đã xong]`, `[Dời khi khác]`, `[Sửa]`, `[Xóa]`).
  - **Dark Mode (`giao_dien_toi.js` + `tuy_chinh.css`)**: Thêm class `dark` trên `<html>`, lưu `localStorage("vo_yeu_dark_mode")`, đổi `meta[name="theme-color"]` giữa `#1A1AFF` (sáng) và `#0F172A` (tối), phát sự kiện `vo-yeu-doi-giao-dien` để Chart.js đổi màu trục/lưới.
- **Web Push (VAPID) & Service Worker (`dang_ky_thong_bao.js` & `dich-vu-nen.js`)**:
  - Đăng ký `/dich-vu-nen.js` (`updateViaCache: "none"`), lấy VAPID Public Key từ `/api/thong-bao/khoa-cong-khai`, gọi `pushManager.subscribe` (tự phục hồi unsubscribe & đăng ký lại nếu lỗi kẹt) và gửi lên `/api/thong-bao/dang-ky`.
  - Khi nhận sự kiện `push`: hiện thông báo dùng `icon-192.png` + `badge-96.png`, rung `[450, 150, 450, 150, 650]`:
    - Nếu là nhắc nhở (`ma_nhac_nho`): hiện 2 nút `[Đã xong]` và `[Hoãn 15 phút]`.
    - Nếu là hỏi thăm hết giờ kế hoạch (`loai_thong_bao === "ke_hoach_het_gio"`): hiện 2 nút `[Đã xong]` và `[Dời khi khác]`.
  - Khi bấm `notificationclick`: gọi `PATCH /api/nhac-nho/{ma}` hoặc `PATCH /api/ke-hoach/{ma}` trực tiếp từ Service Worker (`credentials: "include"`), hoặc mở `/?tab=ke-hoach&doi_kh={ma}` với nút `Dời khi khác`.
  - Đồng bộ tự động phía client: kiểm tra `phien_ban` ở `/api/suc-khoe` để tự `reload()` 1 lần khi deploy bản mới; poll dữ liệu mỗi `15s`, quét đến hạn mỗi `20s`, và đặt `setTimeout` chính xác tới giây cho lịch hẹn gần nhất trong 1 giờ tới (`capNhatLichHenTiepTheo`).
- **Cơ chế Cron Job đang chạy**:
  - **Google Apps Script** ([google_apps_script_cron.gs](file:///d:/UNIVERSITY%20PROGRAM ARCHIVES VHU LE HAO/DU-AN-CA-NHAN/BotChatAi/cong_cu/google_apps_script_cron.gs)): chạy **1 phút/lần** gọi `GET /api/lich-tu-dong/quet-nhac-nho` (kèm `Authorization: Bearer`) → vừa quét nhắc nhở đến hạn, tạo lịch lặp, quét kế hoạch mở màn/hết giờ, gom buổi nếu đúng khung 08:00/15:00, vừa cập nhật `lan_quet_cron_gan_nhat` trên Supabase.
  - **Vercel Cron** (`vercel.json`): chạy 6 lịch hằng ngày (`06:00` thời tiết sáng, `08:00` gom kế hoạch sáng, `15:00` gom kế hoạch chiều, `16:30` kiểm tra sắp mưa, `21:00` nhắc thói quen, `22:00` tổng kết ngày).
  - **GitHub Actions** ([quet_nhac_hen.yml](file:///d:/UNIVERSITY%20PROGRAM ARCHIVES VHU%20LE%20HAO/DU-AN-CA-NHAN/BotChatAi/.github/workflows/quet_nhac_hen.yml)): workflow dự phòng mỗi 5 phút (chỉ chạy khi gắn `CRON_SECRET` trong GitHub Repository Secrets, tự bỏ qua nếu chưa gắn).

---

## 7. Trạng thái hiện tại & Lưu ý

### Danh sách biến môi trường cần cấu hình (chỉ tên biến)

- Kết nối CSDL: `DATABASE_URL` *(ưu tiên)*, hoặc cặp `SUPABASE_URL`, `SUPABASE_KEY`
- AI Gemini: `GEMINI_API_KEY`, `GEMINI_MODEL`
- Web Push VAPID: `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_EMAIL`
- Bảo mật & Tự động hóa: `CRON_SECRET`, `JWT_SECRET`, *(tùy chọn cục bộ: `TAI_KHOAN_MAC_DINH`, `MAT_KHAU_MAC_DINH`)*

### Tính năng đã hoàn thiện vs. Lưu ý vận hành

- **Đã hoàn thiện & kiểm chứng**:
  - Toàn bộ 4 giai đoạn cốt lõi (PWA 5 tab, 7 bảng Supabase có RLS, Gemini Function Calling + Vision + giọng nói, Web Push VAPID kèm icon/badge Android & chuông Messenger, lập lịch tự động & cơ chế khóa PIN JWT).
  - Các nâng cấp mở rộng: Sửa giờ inline ở danh sách Nhắc nhở, Action Cards viền màu tương tác trong chat, Dark Mode, biểu đồ Chart.js, Kế hoạch điều hướng `◀`/`▶` + khung giờ + nhắc mở màn / hỏi thăm `[Đã xong]` & `[Dời khi khác]` / nhắc gom 08:00 & 15:00, AI thời tiết Open-Meteo (bảng tọa độ 63 tỉnh VN + GPS + `06:00` sáng + nhắc sắp mưa), Ghi chép chi tiêu & sub-tab Thống kê Chi tiêu, và đợt nâng cấp UX 5 hạng mục (Today Strip, Nav Badges, Bottom Sheet `+`, Menu `+` chat + Toast, Cài đặt 2 tầng, Actionable Empty State & Hướng dẫn nhanh 30s).
  - Bộ kiểm thử tự động `pytest kiem_thu/test_api_nen_tang.py` có **37 test cases** chạy qua hoàn toàn trên `KhoTamCucBo`.
- **Lưu ý / Phần đang chủ động giữ cấu hình hoặc phụ thuộc dịch vụ ngoài**:
  - **Xác thực tài khoản & `JWT_SECRET`**: Tất cả 9 router nghiệp vụ hiện đã bắt buộc đăng nhập qua `public.nguoi_dung` + JWT `phien_vo_yeu` (lưu 365 ngày + Sliding Refresh). Trên Vercel nên cấu hình `JWT_SECRET` cố định để token không bị mất hiệu lực khi đổi secret.
  - **Nhắc hẹn chính xác từng phút khi tắt app phụ thuộc Trigger bên ngoài**: vì Vercel Hobby chỉ chạy Cron 1 lần/ngày, độ chính xác từng phút lúc khóa màn hình phụ thuộc vào Trigger **`1 phút một lần`** đang cấu hình trên **Google Apps Script** (có thể theo dõi trạng thái xanh/vàng ngay trong `⚙️ Cài đặt -> Báo giờ khi tắt app (24/7)`).
  - **Tách biệt kho dữ liệu khi test vs production**: `pytest` dùng `KhoTamCucBo` (RAM) và mock Open-Meteo/Web Push/Gemini; trên production dùng `KhoPostgres` kết nối Supabase Pooler.
