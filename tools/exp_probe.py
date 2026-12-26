"""체험 장소 분류 확인 (읽기 전용, 2026-12-26): 관광공사 KorService2 장소의 분류 코드별 개수·예시 (사진 있는 곳)."""
import json, os, sys, urllib.parse, urllib.request, collections
K = os.environ.get("TOUR_KEY") or os.environ.get("WEATHER_KEY", ""); tk = K if "%" in K else urllib.parse.quote(K, safe="")
def get(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=40).read().decode("utf-8", "replace"))
for cx, cy, nm in [(127.18, 37.25, "용인"), (127.15, 36.81, "천안")]:
    u = f"https://apis.data.go.kr/B551011/KorService2/locationBasedList2?serviceKey={tk}&MobileOS=ETC&MobileApp=Airang&_type=json&numOfRows=1000&pageNo=1&mapX={cx}&mapY={cy}&radius=20000&arrange=E"
    its = get(u)["response"]["body"]["items"]["item"]
    print("==", nm, len(its), "필드:", sorted(its[0].keys()))
    c = collections.defaultdict(list)
    for i in its:
        if i.get("contentTypeId") in ("12", "14", "28"): c[(i.get("contentTypeId"), i.get("lclsSystm1"), i.get("lclsSystm2"), i.get("lclsSystm3"), i.get("cat3"))].append(i["title"] + ("📷" if i.get("firstimage") else ""))
    for k, v in sorted(c.items(), key=lambda kv: -len(kv[1]))[:40]: print(" ", k, len(v), v[:5])
