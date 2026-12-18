/* Service Worker cho PWA Vợ yêu: xử lý Push Notification, rung & nút thao tác nhanh */

self.addEventListener("install", (event) => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

async function thongBaoCacCuaSo(thongDiep) {
  const clients = await self.clients.matchAll({
    type: "window",
    includeUncontrolled: true,
  });
  for (const client of clients) {
    client.postMessage(thongDiep);
  }
}

self.addEventListener("push", (event) => {
  let duLieu = {
    tieu_de: "Vợ yêu nhắc anh",
    noi_dung: "Anh ơi có việc cần chú ý nè!",
    url: "/",
  };

  if (event.data) {
    try {
      duLieu = Object.assign(duLieu, event.data.json());
    } catch (_) {
      duLieu.noi_dung = event.data.text();
    }
  }

  const coMaNhac = Boolean(duLieu.ma_nhac_nho);
  const laHetGioKeHoach =
    duLieu.loai_thong_bao === "ke_hoach_het_gio" && Boolean(duLieu.ma_ke_hoach);
  let hanhDongThongBao = [];
  if (coMaNhac) {
    hanhDongThongBao = [
      { action: "da_xong", title: "Đã xong" },
      { action: "hoan", title: "Hoãn 15 phút" },
    ];
  } else if (laHetGioKeHoach) {
    hanhDongThongBao = [
      { action: "kh_da_xong", title: "Đã xong" },
      { action: "kh_doi_khi_khac", title: "Dời khi khác" },
    ];
  }

  const tuyChon = {
    body: duLieu.noi_dung,
    icon: "/bieu_tuong/icon-192.png",
    badge: "/bieu_tuong/badge-96.png",
    vibrate: [450, 150, 450, 150, 650],
    renotify: true,
    requireInteraction: coMaNhac || laHetGioKeHoach,
    tag: coMaNhac
      ? `vo-yeu-nhac-${duLieu.ma_nhac_nho}`
      : laHetGioKeHoach
        ? `vo-yeu-kh-${duLieu.ma_ke_hoach}`
        : "vo-yeu-thong-bao",
    data: {
      url: duLieu.url || "/",
      ma_nhac_nho: duLieu.ma_nhac_nho || null,
      ma_ke_hoach: duLieu.ma_ke_hoach || null,
    },
    actions: hanhDongThongBao,
  };

  const tacVuCuaSo = [thongBaoCacCuaSo({ loai: "cap_nhat_du_lieu" })];
  if (coMaNhac) {
    tacVuCuaSo.push(
      thongBaoCacCuaSo({
        loai: "co_nhac_nho_den_han",
        nhac_nho: {
          ma: duLieu.ma_nhac_nho,
          cong_viec: duLieu.noi_dung,
          tieu_de: duLieu.tieu_de,
        },
      })
    );
  }

  event.waitUntil(
    Promise.all([
      self.registration.showNotification(duLieu.tieu_de, tuyChon),
      ...tacVuCuaSo,
    ])
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const duLieu = event.notification.data || {};
  const maNhacNho = duLieu.ma_nhac_nho;
  const maKeHoach = duLieu.ma_ke_hoach;

  if (maNhacNho && (event.action === "da_xong" || event.action === "hoan")) {
    event.waitUntil(
      fetch(`/api/nhac-nho/${maNhacNho}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ hanh_dong: event.action, so_phut_hoan: 15 }),
      })
        .then(() => thongBaoCacCuaSo({ loai: "cap_nhat_nhac_nho" }))
        .catch(() => undefined)
    );
    return;
  }

  if (maKeHoach && event.action === "kh_da_xong") {
    event.waitUntil(
      fetch(`/api/ke-hoach/${maKeHoach}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ da_hoan_thanh: true }),
      })
        .then(() => thongBaoCacCuaSo({ loai: "cap_nhat_du_lieu" }))
        .catch(() => undefined)
    );
    return;
  }

  const duongDanDich =
    maKeHoach && event.action === "kh_doi_khi_khac"
      ? `/?tab=ke-hoach&doi_kh=${maKeHoach}`
      : duLieu.url || "/";
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((clients) => {
      for (const client of clients) {
        if ("focus" in client) {
          if (maKeHoach && event.action === "kh_doi_khi_khac") {
            client.postMessage({ loai: "mo_doi_ke_hoach", ma: maKeHoach, url: duongDanDich });
          } else {
            client.postMessage({ loai: "mo_tab_theo_url", url: duongDanDich });
          }
          return client.focus();
        }
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow(duongDanDich);
      }
      return undefined;
    })
  );
});
