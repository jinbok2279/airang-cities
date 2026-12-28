// 도시 앱 93곳을 진짜 브라우저로 한 번씩 열어 봄 (읽기만): 스크립트 오류·빈 화면·알림 서버 연결.
// 알림은 등록하지 않음 — 열쇠 받기와, 빈 내용을 보내 "잘못된 요청(400)" 답이 오는지만 봄.
import { chromium } from "playwright";
import fs from "fs";
const live = process.env.WHERE === "main", C = JSON.parse(fs.readFileSync("app/cities.json", "utf8")).cities;
const b = await chromium.launch(); let bad = 0, n = 0;
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, locale: "ko-KR", timezoneId: "Asia/Seoul", isMobile: true, hasTouch: true });
const one = async ([k, v]) => {
  const u = live ? `https://${v.domain}/?nocount=1` : `https://next.airang-all.pages.dev/${k}/`, pg = await ctx.newPage(), errs = [];
  pg.on("pageerror", e => errs.push(e.message.slice(0, 100)));
  try {
    const res = await pg.goto(u, { waitUntil: "domcontentloaded", timeout: 40000 }); await pg.waitForTimeout(4000);
    const r = await pg.evaluate(async () => { const o = { len: document.querySelector("#view").innerText.length };
      try { o.key = ((await (await fetch(PUSH + "/key")).json()).key || "").length > 60; } catch (e) { o.key = false; }
      try { o.sub = (await fetch(PUSH + "/sub", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).status; } catch (e) { o.sub = 0; }
      o.miss = typeof evMiss === "function"; return o; });
    const ok = res.status() === 200 && r.len > 200 && r.key && r.sub === 400 && r.miss && !errs.length; n++; if (!ok) { bad++; console.log("문제", k, res.status(), JSON.stringify(r), errs.join(" / ")); }
  } catch (e) { bad++; console.log("문제", k, "열기 실패", e.message.slice(0, 100)); }
  await pg.close();
};
const L = Object.entries(C); for (let i = 0; i < L.length; i += 4) await Promise.all(L.slice(i, i + 4).map(one));
console.log(`점검 끝: ${live ? "운영" : "미리보기"} ${L.length}곳 중 문제 ${bad}곳`);
await b.close(); process.exit(bad ? 1 : 0);
