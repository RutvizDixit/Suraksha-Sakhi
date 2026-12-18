/* Suraksha Sakhi Service Worker — Handles Android/Desktop Web Share Target v2 (Files, Links & Text) */

const SHARE_DB_NAME = "sakhi-share-handoff";
const SHARE_STORE_NAME = "pending";

function openShareDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(SHARE_DB_NAME, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(SHARE_STORE_NAME)) {
        db.createObjectStore(SHARE_STORE_NAME);
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function saveSharedPayload(payload) {
  const db = await openShareDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(SHARE_STORE_NAME, "readwrite");
    tx.objectStore(SHARE_STORE_NAME).put(payload, "latest");
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);

  // Intercept OS Share Sheet POST handoffs (files, links, selected text)
  if (event.request.method === "POST" && url.pathname === "/share-target") {
    event.respondWith(
      (async () => {
        try {
          const formData = await event.request.formData();
          const title = (formData.get("title") || "").toString();
          const text = (formData.get("text") || "").toString();
          const sharedUrl = (formData.get("url") || "").toString();
          const files = formData.getAll("policy_files").filter((f) => f && f.size > 0);
          const firstFile = files.length > 0 ? files[0] : null;

          await saveSharedPayload({
            title,
            text,
            url: sharedUrl,
            file: firstFile,
            receivedAt: Date.now(),
          });
        } catch (err) {
          console.error("[Sakhi SW] Share target error:", err);
        }
        return Response.redirect("/?share_target=1", 303);
      })()
    );
    return;
  }

  // Fallback for GET /share-target
  if (event.request.method === "GET" && url.pathname === "/share-target") {
    const combined =
      url.searchParams.get("url") ||
      url.searchParams.get("text") ||
      url.searchParams.get("title") ||
      "";
    event.respondWith(
      Response.redirect(`/?share=${encodeURIComponent(combined)}`, 303)
    );
  }
});
