# 넣은 키가 있는지(길이만)와 경기데이터드림 잡아바 응답 확인 — 키 값은 출력하지 않음
import os, re, json, urllib.request, urllib.parse
def get(u, t=40):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 airang"}), timeout=t).read().decode("utf-8", "ignore")
ks = {n: os.environ.get(n, "").strip() for n in ("GG_KEY", "WORK24_GOV_KEY", "WORK24_CODE_KEY")}
for n, v in ks.items(): print(n, "있음" if v else "없음", len(v))
hide = lambda s: s.replace(ks["GG_KEY"], "***") if ks["GG_KEY"] else s
try:
    h = get("https://data.gg.go.kr/portal/data/service/selectServicePage.do?infId=BF99Q5LCFU0G5XMU9B8L31468278&infSeq=2")
    eps = sorted(set(re.findall(r"openapi\.gg\.go\.kr/([A-Za-z0-9_]+)", h)))
    print("페이지 제목:", (re.findall(r"<title>(.*?)</title>", h, re.S) or [""])[0].strip()[:80], "| 주소 후보:", eps[:10])
except Exception as e:
    eps = []; print("데이터드림 페이지 오류", str(e)[:120])
if ks["GG_KEY"]:
    for ep in eps[:3]:
        try:
            r = get("https://openapi.gg.go.kr/%s?%s" % (ep, urllib.parse.urlencode({"KEY": ks["GG_KEY"], "Type": "json", "pIndex": 1, "pSize": 5})))
            d = json.loads(r); body = d.get(ep) or []
            head = body[0]["head"] if body else d
            rows = body[1]["row"] if len(body) > 1 else []
            print(ep, hide(json.dumps(head, ensure_ascii=False))[:300])
            if rows: print("필드:", sorted(rows[0].keys())); print(hide(json.dumps(rows[0], ensure_ascii=False))[:700])
        except Exception as e:
            print(ep, "오류", hide(str(e))[:200])
