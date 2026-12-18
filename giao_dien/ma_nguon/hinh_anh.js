/* Tiện ích nén & thu nhỏ ảnh ngay trên trình duyệt trước khi gửi Gemini Vision */

export function nenHinhAnhChoChat(file, chieuDaiToiDa = 1280, chatLuong = 0.8) {
  return new Promise((resolve, reject) => {
    if (!file || !String(file.type || "").startsWith("image/")) {
      reject(new Error("Vui lòng chọn tệp hình ảnh hợp lệ (JPG, PNG, WebP)."));
      return;
    }

    const urlTam = URL.createObjectURL(file);
    const img = new Image();

    img.onload = () => {
      try {
        let rong = img.naturalWidth || img.width;
        let cao = img.naturalHeight || img.height;
        const canhLonNhat = Math.max(rong, cao);
        if (canhLonNhat > chieuDaiToiDa) {
          const tiLe = chieuDaiToiDa / canhLonNhat;
          rong = Math.max(1, Math.round(rong * tiLe));
          cao = Math.max(1, Math.round(cao * tiLe));
        }

        const canvas = document.createElement("canvas");
        canvas.width = rong;
        canvas.height = cao;
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          reject(new Error("Trình duyệt không hỗ trợ xử lý ảnh."));
          return;
        }
        // Nền trắng tránh viền đen khi chuyển ảnh PNG trong suốt sang JPEG
        ctx.fillStyle = "#FFFFFF";
        ctx.fillRect(0, 0, rong, cao);
        ctx.drawImage(img, 0, 0, rong, cao);

        const dataUrl = canvas.toDataURL("image/jpeg", chatLuong);
        const phanBase64 = dataUrl.split(",")[1] || "";
        const kichThuocKB = Math.max(1, Math.round((phanBase64.length * 3) / 4 / 1024));
        resolve({
          base64: phanBase64,
          mimeType: "image/jpeg",
          previewDataUrl: dataUrl,
          kichThuocKB,
          chieuRong: rong,
          chieuCao: cao,
        });
      } catch (err) {
        reject(err);
      } finally {
        URL.revokeObjectURL(urlTam);
      }
    };

    img.onerror = () => {
      URL.revokeObjectURL(urlTam);
      reject(new Error("Không đọc được hình ảnh này, anh thử chọn ảnh khác nhé."));
    };

    img.src = urlTam;
  });
}
