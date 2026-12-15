# 잡알리오(공공기관 채용정보) API 시험 호출 — 키는 출력하지 않음
import os, json, urllib.request, urllib.parse, collections, sys
K = os.environ.get("WEATHER_KEY", "").strip()
u = "https://apis.data.go.kr/1051000/recruitment/list?" + urllib.parse.urlencode({"serviceKey": K, "resultType": "json", "numOfRows": 1000, "pageNo": 1, "ongoingYn": "Y"})
try:
    raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang"}), timeout=60).read().decode("utf-8", "ignore")
except Exception as e:
    print("오류", str(e).replace(K, "***")[:300]); sys.exit(0)
try: d = json.loads(raw)
except Exception: print("JSON 아님:", raw[:400].replace(K, "***")); sys.exit(0)
it = d.get("result") or d.get("items") or []
print("resultCode", d.get("resultCode"), d.get("resultMsg"), "totalCount", d.get("totalCount"), "받음", len(it))
if it:
    print("필드:", sorted(it[0].keys()))
    print(json.dumps({k: (str(v)[:80]) for k, v in it[0].items()}, ensure_ascii=False))
    for f in ("workRgnNmLst", "hireTypeNmLst", "recrutSeNm", "acbgCondNmLst"):
        c = collections.Counter()
        for x in it:
            for v in str(x.get(f, "")).split(","): c[v.strip()] += 1
        print(f, c.most_common(25))
