# Vợ yêu — Trợ lý AI Chat PWA

Ứng dụng trợ lý nhắc nhở & theo dõi thói quen cá nhân hoạt động dưới dạng Progressive Web App (PWA), triển khai hợp nhất trên **Vercel** (HTML/CSS/JS + Tailwind CSS, Python FastAPI Serverless) và lưu trữ dữ liệu trên **Supabase (PostgreSQL)**.

## Tính năng đã hoàn thiện (đủ 4 giai đoạn)

- **Giai đoạn 1 — Nền tảng & Giao diện PWA**: Thiết kế mobile-first 5 tab (**Trò chuyện**, **Nhắc nhở**, **Thói quen**, **Kế hoạch**, **Thống kê**) với màu chủ đạo `#1A1AFF`, đồng bộ 7 bảng Supabase tiếng Việt không dấu.
- **Giai đoạn 2 — Trí tuệ nhân tạo Gemini (Function Calling)**: Hiểu tiếng Việt tự nhiên theo múi giờ `Asia/Ho_Chi_Minh` (`UTC+7`), tự tạo/xem/hoàn thành nhắc nhở, kế hoạch cá nhân, check-in thói quen (`chuoi_hien_tai`, `chuoi_ky_luc`) và tra cứu thời tiết qua `xem_thoi_tiet`.
- **Giai đoạn 3 — Web Push VAPID độc lập**: Đăng ký thiết bị (`PushSubscription`), đẩy thông báo qua `pywebpush`, nút thao tác nhanh `[Đã xong]` / `[Hoãn 15 phút]` trên Service Worker và tự xóa thiết bị hết hạn (`404`/`410`).
- **Giai đoạn 4 — Lập lịch tự động & Bảo mật PIN**: Quét nhắc nhở đến hạn (hỗ trợ lặp hằng ngày/tuần/tháng), tổng kết cuối ngày 22:00 bằng AI lưu vào hội thoại & đẩy thông báo, và khóa PIN cá nhân bằng JWT HttpOnly Cookie (`MA_PIN_CA_NHAN`).
- **Tính năng mở rộng đã tích hợp**: Ra lệnh bằng giọng nói tiếng Việt (Web Speech API), gửi ảnh qua **Gemini Vision** tạo hàng loạt lịch nhắc, **Action Cards** & nút **`Sửa giờ`** trực tiếp ngay trong danh sách nhắc nhở, **Dark Mode** (`#0F172A`), bảng **Cài đặt (`⚙️`)** chọn âm thanh chuông & vị trí GPS, tab **Thống kê** vẽ biểu đồ tiến độ thói quen bằng Chart.js, **Kế hoạch cá nhân** (điều hướng `◀`/`▶` giữa Hôm qua/Hôm nay/Ngày mai, khung giờ dự kiến kèm nhắc mở màn trước 5–10 phút, hỏi thăm hết giờ với `[Đã xong]`/`[Dời khi khác]`, nhắc gom `08:00` & `15:00` cho mục không đặt giờ), **Smart Nudge 21:00 VN**, và **AI Thời tiết chủ động** (Open-Meteo).

## Cấu trúc thư mục

```text
BotChatAi/
├── vercel.json                      # Điều hướng /api/* -> api/index.py, region sin1, Cron 06:00, 08:00, 15:00, 16:30, 21:00, 22:00 VN
├── requirements.txt                 # Thư viện Python cho Vercel & máy cục bộ
├── .python-version                  # Cố định Python 3.12
├── .env.example                     # Mẫu biến môi trường
├── cong_cu/
│   ├── tao_icon_badge.py            # Sinh badge thông báo Android nền trong suốt từ icon gốc
│   ├── tao_khoa_vapid.py            # Tiện ích sinh VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY, CRON_SECRET
│   └── google_apps_script_cron.gs   # Mã Google Apps Script quét mỗi 1 phút miễn phí bằng Gmail
├── csdl/
│   └── khoi_tao_supabase.sql        # Lệnh SQL tạo 7 bảng tiếng Việt trên Supabase
├── api/
│   └── index.py                     # Entrypoint Serverless duy nhất cho Vercel
├── may_chu/                         # Toàn bộ mã nguồn Backend FastAPI
│   ├── bao_mat.py                   # Xác thực PIN cá nhân (JWT HS256 trong HttpOnly Cookie)
│   ├── cau_hinh.py                  # Cấu hình môi trường & múi giờ Việt Nam (UTC+7)
│   ├── ket_noi_csdl.py              # Kết nối Supabase (PostgreSQL / supabase-py)
│   ├── luoc_do.py                   # Lược đồ dữ liệu Pydantic
│   ├── ung_dung.py                  # Khởi tạo FastAPI, gắn router & static cục bộ
│   ├── dich_vu/                     # xu_ly_ai.py, thoi_tiet.py, ke_hoach_helper.py, gui_thong_bao.py, lap_lich.py
│   └── tuyen_duong/                 # tro_chuyen, nhac_nho, thoi_quen, ke_hoach, thoi_tiet, thong_bao, lich_tu_dong, xac_thuc
├── giao_dien/                       # Toàn bộ Frontend PWA (phục vụ tại /)
│   ├── index.html                   # Khung chat, 5 tab & màn hình khóa PIN
│   ├── manifest.json                # Khai báo PWA tên "Vợ yêu"
│   ├── dich-vu-nen.js               # Service Worker cho PWA & Web Push
│   ├── bieu_tuong/                  # Biểu tượng PWA (192x192, 512x512 & badge-96.png cho Android)
│   ├── kieu_dang/tuy_chinh.css      # CSS tùy chỉnh bổ sung cho Tailwind
│   └── ma_nguon/                    # JavaScript thuần ES6+ (bao gồm thoi_tiet_ui.js)
└── kiem_thu/                        # Bộ kiểm thử tự động FastAPI
```

## Chạy thử trên máy cục bộ

1. Tạo và kích hoạt môi trường ảo Python:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Sao chép `.env.example` thành `.env` và điền `DATABASE_URL` (hoặc `SUPABASE_URL` + `SUPABASE_KEY`) cùng `GEMINI_API_KEY`.
3. Sinh khóa VAPID & `CRON_SECRET` (nếu chưa có):
   ```powershell
   python cong_cu/tao_khoa_vapid.py
   ```
4. Khởi tạo bảng trên Supabase bằng `csdl/khoi_tao_supabase.sql` (chỉ cần chạy 1 lần).
5. Khởi động máy chủ:
   ```powershell
   uvicorn api.index:app --reload --host 127.0.0.1 --port 8000
   ```
6. Mở trình duyệt tại `http://127.0.0.1:8000/`, bấm **Thông báo** để bật Web Push và thử nút **Thử gửi**.

## Triển khai 24/7 lên Vercel

1. Đẩy mã nguồn lên GitHub (lưu ý `.gitignore` đã loại trừ `.env` và `.venv/`).
2. Import repo vào **Vercel** và khai báo đầy đủ Environment Variables:
   - `DATABASE_URL` (hoặc `SUPABASE_URL` + `SUPABASE_KEY`)
   - `GEMINI_API_KEY` và `GEMINI_MODEL=gemini-3.5-flash-lite`
   - `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_EMAIL`
   - `CRON_SECRET` (dùng chung cho Vercel Cron và Google Apps Script)
   - `MA_PIN_CA_NHAN` (nên đặt mật khẩu/PIN riêng trước khi public)
3. Trên **Google Apps Script** (`https://script.google.com`), tạo dự án bằng Gmail cá nhân với mã mẫu trong `cong_cu/google_apps_script_cron.gs` và đặt Trigger **Time-driven -> Minutes timer -> Every minute** gọi mỗi **1 phút** tới `https://<ten-mien-vercel>/api/lich-tu-dong/quet-nhac-nho`.
4. **Vercel Cron** trong `vercel.json` tự động gọi:
   - `/api/lich-tu-dong/thoi-tiet-sang` lúc `0 23 * * *` (06:00 VN hằng ngày)
   - `/api/lich-tu-dong/gom-ke-hoach?buoi=sang` lúc `0 1 * * *` (08:00 VN hằng ngày)
   - `/api/lich-tu-dong/gom-ke-hoach?buoi=chieu` lúc `0 8 * * *` (15:00 VN hằng ngày)
   - `/api/lich-tu-dong/kiem-tra-sap-mua` lúc `30 9 * * *` (16:30 VN giờ tan tầm)
   - `/api/lich-tu-dong/nhac-thoi-quen` lúc `0 14 * * *` (21:00 VN hằng ngày)
   - `/api/lich-tu-dong/tong-ket-ngay` lúc `0 15 * * *` (22:00 VN hằng ngày)

## Kiểm thử tự động

```powershell
pytest kiem_thu/test_api_nen_tang.py -v
```
