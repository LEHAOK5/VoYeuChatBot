/**
 * Google Apps Script đánh thức máy chủ Vợ yêu mỗi 1 phút (24/7 miễn phí qua Gmail).
 *
 * Cách cài đặt:
 * 1. Truy cập https://script.google.com và tạo Dự án mới (New project).
 * 2. Dán toàn bộ đoạn mã này vào thay cho nội dung mặc định và điền CRON_SECRET của bạn.
 * 3. Nhấn Lưu (Ctrl+S), chạy thử hàm quetNhacHenVoYeu 1 lần để cấp quyền mạng.
 * 4. Vào mục Kích hoạt (Triggers - biểu tượng đồng hồ) -> Thêm trình kích hoạt:
 *    - Hàm: quetNhacHenVoYeu
 *    - Nguồn sự kiện: Theo thời gian (Time-driven)
 *    - Loại bộ định thời: Đồng hồ theo phút (Minutes timer) -> Mỗi phút (Every minute)
 */
function quetNhacHenVoYeu() {
  var URL_API = "https://vo-yeu-chat-bot.vercel.app/api/lich-tu-dong/quet-nhac-nho";
  var CRON_SECRET = "DIEN_CRON_SECRET_CUA_BAN";

  var response = UrlFetchApp.fetch(URL_API, {
    method: "get",
    headers: {
      Authorization: "Bearer " + CRON_SECRET,
    },
    muteHttpExceptions: true,
  });

  Logger.log(response.getResponseCode() + ": " + response.getContentText());
}
