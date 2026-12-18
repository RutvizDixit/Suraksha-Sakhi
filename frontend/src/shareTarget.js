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

export async function consumePendingSharePayload() {
  const db = await openShareDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(SHARE_STORE_NAME, "readwrite");
    const store = tx.objectStore(SHARE_STORE_NAME);
    const getReq = store.get("latest");
    getReq.onsuccess = () => {
      const data = getReq.result || null;
      if (data) {
        store.delete("latest");
      }
      resolve(data);
    };
    getReq.onerror = () => reject(getReq.error);
  });
}
