// 아이랑 {{name}} - 오프라인 지원
{{#if yongin}}
const CACHE = "edu-app-v90";
const SHELL = ["./", "./index.html", "./manifest.webmanifest"];
{{#elif suwon}}
const CACHE = "{{key}}-app-v52";
const SHELL = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png"];
{{#else}}
const CACHE = "{{key}}-app-v20";
const SHELL = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png"];
{{/if}}

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// 인터넷 먼저, 안 되면 마지막 저장본
// 2026-12-27 속도: 신호가 약해 3초 넘게 답이 없으면, 저장본이 있을 때 그걸 먼저 보여 줌 (새 답은 뒤에서 받아 다음에 씀). 저장본이 없으면 끝까지 기다림
function networkFirst(req) {
  const net = fetch(req).then((res) => {
    if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }
    return res;
  });
  return new Promise((resolve) => {
    let done = false;
    const finish = (r) => { if (!done && r) { done = true; resolve(r); } };
    const t = setTimeout(() => caches.match(req, { ignoreSearch: true }).then(finish), 3000);
    net.then((r) => { clearTimeout(t); finish(r); })
      .catch(() => caches.match(req, { ignoreSearch: true }).then((h) => { clearTimeout(t); if (!done) { done = true; resolve(h || Response.error()); } }));
  });
}

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET") return;
  if (url.origin === self.location.origin && url.pathname.startsWith("/api/")) return;   // 음성 인식 등 서버 답은 저장하지 않음 (2026-12-21)
  if (url.pathname.endsWith(".mp3")) return;   // 브리핑 음성은 저장하지 않고 바로 받음 (용인, 2026-12-20)
  // 수집 데이터 (이 사이트 data/ 폴더 또는 GitHub 원본)
{{#if yongin}}
  if (url.hostname === "raw.githubusercontent.com" || url.pathname.includes("/data/")) {
{{#else}}
  if (url.hostname === "raw.githubusercontent.com" || (url.origin === self.location.origin && url.pathname.includes("/data/"))) {
{{/if}}
    e.respondWith(networkFirst(e.request));
    return;
  }
  // 앱 첫 화면(index.html): 인터넷 먼저 → 새 버전이 바로 보이게
  if (url.origin === self.location.origin && (e.request.mode === "navigate" || url.pathname.endsWith("/") || url.pathname.endsWith("index.html"))) {
    e.respondWith(networkFirst(e.request));
    return;
  }
  // 그 밖의 앱 파일(아이콘 등): 저장본 먼저, 뒤에서 새로 받아 두기
  if (url.origin === self.location.origin) {
    e.respondWith(
      caches.match(e.request).then((hit) => {
        const net = fetch(e.request)
          .then((res) => {
            if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)); }
            return res;
          })
          .catch(() => hit);
        return hit || net;
      })
    );
  }
});

// 앱 알림 (웹 푸시) — 알림 서버는 '빈 신호'만 보냄. 신호가 오면 내용을 받아 띄우고, 점심이면 이 휴대폰에 저장된 아이 학교로 급식을 찾음 (2026-12-11)
const PUSH = "https://airang-push.jinbok2279-lee.workers.dev";
const DATA_RAW = "https://raw.githubusercontent.com/jinbok2279/airang-cities/main/data/{{key}}/";
function localKids() {
  return new Promise((ok) => { try { const r = indexedDB.open("airang", 1); r.onupgradeneeded = () => r.result.createObjectStore("kv");
    r.onsuccess = () => { try { const q = r.result.transaction("kv").objectStore("kv").get("kids"); q.onsuccess = () => ok(q.result || []); q.onerror = () => ok([]); } catch (e) { ok([]); } }; r.onerror = () => ok([]); } catch (e) { ok([]); } });
}
async function mealText(m) {
  const kids = await localKids(); if (!kids.length) return m;
  const today = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  const j = await (await fetch(DATA_RAW + "meals.json", { cache: "no-cache" })).json();
  const seen = new Set(), lines = [];
  for (const k of kids) {
    if (seen.has(k.code)) continue; seen.add(k.code);
    const row = ((j.schools || {})[k.code] || []).find((x) => x[0] === today && x[1] === "중식") || ((j.schools || {})[k.code] || []).find((x) => x[0] === today);
    if (!row) continue;
    const who = kids.filter((x) => x.code === k.code).map((x) => x.n).join("·");
    lines.push((kids.length > 1 ? who + ": " : "") + row[2].map((d) => d[0].replace(/\([^)]*\)/g, "")).slice(0, 6).join(", "));
  }
  if (!lines.length) return m;
  const one = kids.filter((k, i, a) => a.findIndex((x) => x.code === k.code) === i).length === 1;
  return { ...m, t: "🍚 " + (one ? kids[0].n + " 오늘 점심" : "오늘 점심 메뉴"), b: lines.join("\n") };
}
self.addEventListener("push", (e) => {
  e.waitUntil((async () => {
    let m = {};
    try { m = e.data ? e.data.json() : {}; } catch (x) {}
    if (!m.t) { try { m = await (await fetch(PUSH + "/now?c={{key}}", { cache: "no-store" })).json(); } catch (x) {} }
    if (m.k === "meal") { try { m = await mealText(m); } catch (x) {} }
    await self.registration.showNotification(m.t || "아이랑 {{name}}", { body: m.b || "새 소식이 있어요", icon: "icon-192.png", badge: "icon-192.png", tag: "airang-" + (m.k || "news"), data: { u: m.u || "" } });
  })());
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const u = new URL((e.notification.data || {}).u || "./", self.registration.scope);
  if (u.origin === self.location.origin) u.searchParams.set("from", "알림");
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((ws) => {
    const w = ws.find((x) => x.url.startsWith(self.registration.scope));
    if (w) return w.focus().then(() => w.navigate(u.href)).catch(() => self.clients.openWindow(u.href));
    return self.clients.openWindow(u.href);
  }));
});
