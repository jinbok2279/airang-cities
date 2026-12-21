"""전국 어린이놀이시설(행안부) 전체를 받아 아이랑 93개 도시별·설치장소별로 셈 (읽기 전용, 저장 없음)"""
import json, os, time, urllib.parse, urllib.request, collections, city
K = os.environ["WEATHER_KEY"]; key = K if "%" in K else urllib.parse.quote(K, safe="")
SIDO = {"서울": "서울", "경기남부": "경기", "경기북부": "경기", "인천": "인천", "충남": "충남", "충북": "충북"}
def page(i, n=1000):
    u = f"https://apis.data.go.kr/1741000/pfc3/getPfctInfo3?serviceKey={key}&pageIndex={i}&recordCountPerPage={n}&type=json"
    for t in range(4):
        try:
            j = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=60).read())
            return j["response"]["body"]
        except Exception as e:
            print("  재시도", i, str(e)[:60].replace(K, "***")); time.sleep(5 * (t + 1))
    return None
b = page(1); total = b["totalCnt"]; per = len(b["items"]); pages = -(-total // per); print("전체", total, "한 번에", per, "쪽", pages)
rows = list(b["items"])
for i in range(2, pages + 1):
    bb = page(i)
    if bb: rows += bb["items"]
print("받은 건수", len(rows))
live = [r for r in rows if r.get("operYnCdNm") == "운영" and not r.get("clsgYmd")]
print("운영 중", len(live)); print("설치장소 전체:", collections.Counter(r["instlPlaceCdNm"] for r in live).most_common())
print("실내외:", collections.Counter(r.get("idrodrCdNm") for r in live).most_common())
def where(r):
    a = (r.get("rgnCdNm") or r.get("ronaAddr") or "").split()
    full = {"서울특별시": "서울", "경기도": "경기", "인천광역시": "인천", "충청남도": "충남", "충청북도": "충북"}
    sd = full.get(a[0], a[0][:2]) if a else ""
    return (sd, a[1] if len(a) > 1 else "")
KEEP = None
out = {}
for nm, c in city.CITIES.items():
    sd = SIDO.get(c.get("region") or "", "경기")
    mine = [r for r in live if where(r) == (sd, c["area"]) or (where(r)[0] == sd and where(r)[1].startswith(c["area"]))]
    cnt = collections.Counter(r["instlPlaceCdNm"] for r in mine)
    out[nm] = cnt
    print(nm, sum(cnt.values()), "| 키즈카페류:", cnt.get("놀이제공영업소", 0), "식당:", cnt.get("식품접객업소", 0), "도시공원:", cnt.get("도시공원", 0), "실내:", sum(1 for r in mine if r.get("idrodrCdNm") == "실내"))
print("충청 지역 이름 예:", collections.Counter(r.get("rgnCdNm", "").split()[0] for r in live if "충" in (r.get("rgnCdNm") or "")[:3]).most_common(4))
samp = [r for r in live if r["instlPlaceCdNm"] == "놀이제공영업소" and where(r)[1] == "용인시"][:8]
print("용인 놀이제공영업소 예:", [(r["pfctNm"], r["ronaAddr"]) for r in samp])
