# Kế hoạch Kỹ thuật: Bong bóng chat nổi cấp Hệ điều hành Android (`02_KE_HOACH_BONG_BONG_CHAT_MOBILE.md`)

> Tài liệu này mô tả kiến trúc mở rộng cho giai đoạn tiếp theo khi muốn đưa **bong bóng chat nổi của "Vợ yêu" đè lên các ứng dụng khác** (giống Facebook Messenger Chat Heads) trên điện thoại Android.  
> *(Hiện tại ở bản PWA `2026.12.25.1`, ứng dụng đã triển khai sẵn **Bong bóng chat nổi trong ứng dụng** qua `giao_dien/ma_nguon/bong_bong_chat.js`.)*

---

## 1. Giới hạn kỹ thuật của PWA / Trình duyệt Web
- Ứng dụng PWA chạy trong sandbox của trình duyệt (Chrome/Safari/Edge), **không có quyền hệ điều hành** để vẽ giao diện đè lên ứng dụng khác (`SYSTEM_ALERT_WINDOW`).
- Khi người dùng bấm nút Home hoặc chuyển sang ứng dụng khác (Facebook, TikTok, YouTube...), trình duyệt tạm ngưng trang web và chỉ có thể giao tiếp với người dùng thông qua **Web Push Notification** (Service Worker `dich-vu-nen.js`).
- Để hiển thị bong bóng nổi ngoài màn hình chính hoặc đè lên app khác trên Android, bắt buộc phải có **lớp vỏ Android Native** (đóng gói bằng Capacitor hoặc Android Studio Kotlin/Java).

---

## 2. So sánh 2 kiến trúc khả thi trên Android

| Tiêu chí | Phương án A: Capacitor + Android Notification Bubbles API *(Khuyên dùng)* | Phương án B: Native Foreground Service + `SYSTEM_ALERT_WINDOW` |
| :--- | :--- | :--- |
| **Phiên bản Android hỗ trợ** | Android 11+ (API 30+) — chuẩn chính thống của Google | Android 8+ (API 26+) |
| **Quyền hệ thống & Google Play** | Không cần xin quyền `Draw over other apps`, dễ duyệt nếu phát hành Store | Phải xin quyền `SYSTEM_ALERT_WINDOW` (người dùng phải bật tay trong Cài đặt, dễ bị Play Store từ chối nếu không thuộc nhóm gọi/nhắn tin chính) |
| **Hiệu năng & Pin** | Nhẹ, hệ điều hành tự quản lý vòng đời bong bóng & ẩn/hiện khi bàn phím bật | Phải chạy `ForegroundService` liên tục với thông báo ghim trên thanh trạng thái, tốn RAM/pin hơn |
| **Trải nghiệm UI** | Bong bóng thu gọn + mở trực tiếp `BubbleActivity` nhúng WebView trỏ vào mini-chat Vợ yêu | Tự vẽ bong bóng bằng `WindowManager` + mở WebView overlay tùy biến 100% |
| **Độ phức tạp bảo trì** | Thấp — tái sử dụng 95% mã nguồn PWA hiện tại | Trung bình–Cao — phải xử lý bàn phím, xoay màn hình, vùng an toàn Android thủ công |

### Khuyến nghị chọn
- **Chọn Phương án A** cho nhu cầu cá nhân trên Android 11+ vì sạch, ít tốn pin, tích hợp thẳng với thông báo đẩy và tái sử dụng toàn bộ giao diện Web hiện có trên Vercel.

---

## 3. Lộ trình triển khai từng bước (Phương án A)

### Bước 1: Tạo vỏ ứng dụng Android bằng Capacitor
- Khởi tạo dự án Capacitor trỏ URL về `https://vo-yeu-chat-bot.vercel.app` (hoặc đóng gói tĩnh `giao_dien/` kèm cấu hình `server.url` trỏ API về Vercel).
- Thêm chế độ URL `?che_do=mini-chat` trên Frontend để khi mở trong `BubbleActivity`, giao diện chỉ render khung chat gọn (ẩn thanh điều hướng 5 tab đáy và cột phải).

### Bước 2: Chia sẻ phiên Cookie/JWT với Backend Vercel
- Sử dụng `POST /api/xac-thuc/dang-nhap` hiện tại (`HttpOnly Cookie` `phien_vo_yeu`, hạn 365 ngày) hoặc trả thêm JWT cho Android `CookieManager` / `EncryptedSharedPreferences`.
- Khi `BubbleActivity` mở WebView, đồng bộ cookie `phien_vo_yeu` vào `android.webkit.CookieManager` để người dùng không phải đăng nhập lại trong bong bóng.

### Bước 3: Triển khai Notification Bubbles & Push (Firebase FCM)
- Trên Android, tạo `NotificationChannel` có `setAllowBubbles(true)`.
- Tích hợp **Firebase Cloud Messaging (FCM)** (song song với Web Push VAPID hiện tại hoặc bổ sung cột `fcm_token` vào `thiet_bi_thong_bao`) để khi `may_chu/dich_vu/lap_lich.py` bắn nhắc hẹn / hỏi thăm kế hoạch / tin nhắn mới:
  - Android nhận FCM data payload → tạo `Person` ("Vợ yêu") + `ShortcutInfoCompat` + `NotificationCompat.BubbleMetadata` trỏ vào `BubbleActivity` (`?che_do=mini-chat`).
  - Hệ điều hành tự động hiển thị bong bóng nổi tròn ở cạnh màn hình; chạm vào là bung ngay cửa sổ chat với "Vợ yêu" đè lên ứng dụng đang dùng.
