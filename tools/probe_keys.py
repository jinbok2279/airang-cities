# 넣은 키가 있는지(길이만)와 경기데이터드림 채용 API 응답 확인 — 키 값은 출력하지 않음
import os, json, urllib.request, urllib.parse, collections
def get(u, t=90):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 airang"}), timeout=t).read().decode("utf-8", "ignore")
ks = {n: os.environ.get(n, "").strip() for n in ("GG_KEY", "WORK24_GOV_KEY", "WORK24_CODE_KEY")}
for n, v in ks.items(): print(n, "있음" if v else "없음", len(v))
G = ks["GG_KEY"]; hide = lambda s: s.replace(G, "***") if G else s
WORDS = ("시간제", "파트", "단기", "알바", "아르바이트", "오전", "오후", "주부")
try:
    print("데이터드림 첫 화면:", len(get("https://data.gg.go.kr/portal/mainPage.do", 30)), "글자")
except Exception as e: print("데이터드림 첫 화면 오류", str(e)[:100])
for ep in ("GGJOBABARECRUSTM", "EmplmntInfoStus"):
    if not G: break
    try:
        d = json.loads(get("https://openapi.gg.go.kr/%s?%s" % (ep, urllib.parse.urlencode({"KEY": G, "Type": "json", "pIndex": 1, "pSize": 5}))))
        body = d.get(ep) or []
        print("==", ep, hide(json.dumps(body[0]["head"] if body else d, ensure_ascii=False))[:300])
        rows = body[1]["row"] if len(body) > 1 else []
        if not rows: continue
        print("필드:", sorted(rows[0].keys()))
        print(hide(json.dumps(rows[0], ensure_ascii=False))[:900])
        for f in rows[0]:
            vals = [str(x.get(f) or "") for x in rows]
            if 1 < len(set(vals)) <= 40 or "SIGUN" in f.upper() or "AREA" in f.upper():
                print("  ", f, collections.Counter(vals).most_common(12))
        hit = [x for x in rows if any(w in json.dumps(x, ensure_ascii=False) for w in WORDS)]
        print("   시간제·파트·단기 관련 단어가 들어간 공고:", len(hit), "/", len(rows))
        for x in hit[:5]: print("    -", hide(json.dumps(x, ensure_ascii=False))[:250])
    except Exception as e:
        print(ep, "오류", hide(str(e))[:200])
