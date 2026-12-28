// 아이랑 사이트 하나에 여러 도시 — 들어온 주소(호스트)를 보고 그 도시 폴더를 보여 준다.
//   yongin.songgollab.co.kr/…  →  /yongin/…
//   airang.songgollab.co.kr/…  →  /entry/…
// 모르는 주소(시험용 airang-all.pages.dev 등)는 경로 그대로: /yongin/ 처럼 폴더로 들어가 확인.
const HOSTS = /*HOSTS*/{};
const OLD_ROUTES = new Set(["home", "news", "about", "aca", "acas", "ad", "books", "care", "cares", "deals", "elite", "events", "jobs", "kid", "kinder", "kinders",
  "library", "my", "myev", "premium", "region", "school", "seats", "sports", "vacation", "weather", "meals", "hospitals", "pharmacy", "benefits"]);

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname === "/api/stt") return stt(req, env);
    if (url.pathname === "/api/gphoto") return gphoto(req, env, url);
    if (url.pathname === "/api/ginfo") return ginfo(req, env, url);
    const key = HOSTS[url.hostname];
    if (!key) {
      // 아직 안 연 도시 주소(…songgollab.co.kr)로 들어오면 입구로 보냄
      if (url.hostname.endsWith(".songgollab.co.kr")) return Response.redirect("https://airang.songgollab.co.kr/", 302);
      if (url.pathname === "/") return new Response(LIST, { headers: { "content-type": "text/html; charset=utf-8" } });
      return env.ASSETS.fetch(req);
    }
    // 2026-12-22: 예전 앱 화면 주소(/home, /kid/edit …, 지금은 #home)로 들어오면 첫 화면으로 영구 이동 — 구글 404 206개 정리
    const seg = url.pathname.split("/")[1];
    // 입구의 /about 은 진짜 페이지(아이랑 소개, seo.py가 만듦)라서 뺌
    if (OLD_ROUTES.has(seg) && !(key === "entry" && seg === "about")) return Response.redirect(url.origin + "/", 301);
    const inner = new URL(url);
    inner.pathname = "/" + key + url.pathname;
    let res = await env.ASSETS.fetch(new Request(inner, req));
    // 주소 정리(…/index.html → …/) 같은 넘겨주기에 붙은 도시 폴더 이름을 다시 뗀다
    const loc = res.headers.get("location");
    if (loc && res.status >= 300 && res.status < 400) {
      const l = new URL(loc, inner);
      if (l.pathname.startsWith("/" + key + "/") || l.pathname === "/" + key) {
        l.pathname = l.pathname.slice(key.length + 1) || "/";
        l.host = url.host; l.protocol = url.protocol;
        const h = new Headers(res.headers); h.set("location", l.pathname + l.search + l.hash);
        res = new Response(res.body, { status: res.status, headers: h });
      }
    }
    return res;
  },
};

const LIST = "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>아이랑 (시험)</title><h3>아이랑 사이트 하나 — 시험 주소</h3><ul>" +
  Object.entries(HOSTS).map(([h, k]) => `<li><a href="/${k}/">${k}</a> <small>${h}</small></li>`).join("") + "</ul>";

// 2026-12-21: 말로 묻기 — 앱이 녹음한 짧은 소리(16kHz WAV)를 Cloudflare Workers AI(Whisper)로 글자로 바꿔 돌려줌.
// 소리와 글자는 저장·기록하지 않음. AI 연결(env.AI)은 Cloudflare 관리 화면 Pages 설정에서 켬 — 없으면 앱이 휴대폰 음성 인식으로 돌아감.
const STT_PROMPT = "소아과, 약국, 이비인후과, 치과, 안과, 피부과, 응급실, 도서관, 열람실, 어린이집, 유치원, 급식, 학사일정, 행사, 키즈카페, 미세먼지, 일요일, 공휴일, 지금 문 연";
async function stt(req, env) {
  const j = (o, st = 200) => new Response(JSON.stringify(o), { status: st, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
  if (req.method === "GET") return j({ ok: !!env.AI });
  if (req.method !== "POST") return j({ error: "method" }, 405);
  if (!env.AI) return j({ error: "no-ai" }, 503);
  const buf = await req.arrayBuffer();
  if (buf.byteLength < 2000) return j({ text: "" });
  if (buf.byteLength > 700000) return j({ error: "too-long" }, 413);   // 16kHz 모노 약 20초까지
  const u8 = new Uint8Array(buf); let bin = "";
  for (let i = 0; i < u8.length; i += 0x8000) bin += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
  try {
    const r = await env.AI.run("@cf/openai/whisper-large-v3-turbo", { audio: btoa(bin), language: "ko", initial_prompt: STT_PROMPT, vad_filter: true });
    return j({ text: String((r && r.text) || "").trim() });
  } catch (e) { return j({ error: "ai" }, 502); }
}

// 2026-12-26: 아이랑 야호 키즈카페 사진 — 구글 지도 장소 사진(Places API New). 사진은 저장하지 않고 볼 때마다 구글에서 받음(구글 정책).
// 키는 Cloudflare 비밀값 GOOGLE_PLACES_KEY (사용자가 넣음, 웹사이트 제한이라 Referer 를 붙여 부름).
// 무료 사용량(한 달 사진 1,000장) 안에서만 쓰려고 하루 PHOTO_CAP 장까지만 — 넘으면 앱이 그림을 보여 줌. 해외 /api/ 는 Cloudflare 보안 규칙이 막음.
const PHOTO_CAP = 30;
async function gphoto(req, env, url) {
  const j = (o, st = 200) => new Response(JSON.stringify(o), { status: st, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
  const id = url.searchParams.get("id") || "";
  if (!env.GOOGLE_PLACES_KEY) return j({ error: "no-key" }, 503);
  if (!/^[A-Za-z0-9_-]{10,200}$/.test(id)) return j({ error: "id" }, 400);
  // 하루 몇 장 썼는지: Cloudflare 캐시에 날짜별 숫자 (데이터센터마다 따로라 대략 — 한국 사용자는 대부분 한두 곳)
  const day = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  const ck = new Request("https://gphoto.count/" + day), cache = caches.default;
  let n = 0; try { const c = await cache.match(ck); if (c) n = +(await c.text()) || 0; } catch (e) {}
  if (n >= PHOTO_CAP) return j({ error: "cap" }, 429);
  try { await cache.put(ck, new Response(String(n + 1), { headers: { "cache-control": "max-age=90000" } })); } catch (e) {}
  const H = { "X-Goog-Api-Key": env.GOOGLE_PLACES_KEY, "Referer": "https://airang.songgollab.co.kr/" };
  try {
    const d = await (await fetch(`https://places.googleapis.com/v1/places/${id}?languageCode=ko`, { headers: { ...H, "X-Goog-FieldMask": "photos" } })).json();
    const ph = (d.photos || [])[0];
    if (!ph) return j({ error: "none" }, 404);
    const m = await (await fetch(`https://places.googleapis.com/v1/${ph.name}/media?maxWidthPx=800&skipHttpRedirect=true`, { headers: H })).json();
    if (!m.photoUri) return j({ error: "media" }, 502);
    const by = (ph.authorAttributions || []).map(a => ({ n: a.displayName || "", u: a.uri || "" })).slice(0, 1);
    return j({ u: m.photoUri, by });
  } catch (e) { return j({ error: "fail" }, 502); }
}

// 2026-12-26: 키즈카페 등 정보 화면용 — 전화·홈페이지·영업시간을 누를 때마다 구글에서 바로 받아 보여 줌 (구글 정책상 저장 안 함).
// 이 칸들은 Place Details Enterprise 요금이라 한 달 무료 1,000번 안에서만: 하루 INFO_CAP 번 (데이터센터마다 대략).
const INFO_CAP = 30;
async function ginfo(req, env, url) {
  const j = (o, st = 200) => new Response(JSON.stringify(o), { status: st, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
  const id = url.searchParams.get("id") || "";
  if (!env.GOOGLE_PLACES_KEY) return j({ error: "no-key" }, 503);
  if (!/^[A-Za-z0-9_-]{10,200}$/.test(id)) return j({ error: "id" }, 400);
  const day = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  const ck = new Request("https://ginfo.count/" + day), cache = caches.default;
  let n = 0; try { const c = await cache.match(ck); if (c) n = +(await c.text()) || 0; } catch (e) {}
  if (n >= INFO_CAP) return j({ error: "cap" }, 429);
  try { await cache.put(ck, new Response(String(n + 1), { headers: { "cache-control": "max-age=90000" } })); } catch (e) {}
  try {
    const d = await (await fetch(`https://places.googleapis.com/v1/places/${id}?languageCode=ko`, { headers: { "X-Goog-Api-Key": env.GOOGLE_PLACES_KEY, "Referer": "https://airang.songgollab.co.kr/",
      "X-Goog-FieldMask": "nationalPhoneNumber,websiteUri,regularOpeningHours.weekdayDescriptions,currentOpeningHours.openNow,googleMapsUri" } })).json();
    if (d.error) return j({ error: "google" }, 502);
    return j({ tel: d.nationalPhoneNumber || "", web: d.websiteUri || "", hours: ((d.regularOpeningHours || {}).weekdayDescriptions || []).slice(0, 7), open: (d.currentOpeningHours || {}).openNow, gmap: d.googleMapsUri || "" });
  } catch (e) { return j({ error: "fail" }, 502); }
}
