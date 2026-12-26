"""놀 곳 사진 확인 (읽기 전용, 2026-12-26): 관광공사 관광정보(KorService2) 장소 사진이 아이랑 놀 곳(play.json)과 몇 곳이나 맞는지.
관광공사 자료는 공공누리 표시에 따라 출처를 밝히고 씀. 도시 중심에서 반경 20km 장소를 받아 이름·거리(300m)로 맞춤."""
import json, math, os, re, sys, urllib.parse, urllib.request
K = os.environ.get("TOUR_KEY") or os.environ.get("WEATHER_KEY", ""); tk = K if "%" in K else urllib.parse.quote(K, safe="")
def get(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=40).read().decode("utf-8", "replace"))
def km(a, b): r = math.pi / 180; dy = (a[0] - b[0]) * r; dx = (a[1] - b[1]) * r * math.cos(a[0] * r); return 6371 * math.hypot(dx, dy)
norm = lambda s: re.sub(r"[\s()\[\]·.,\-]|어린이|놀이터|공원$", "", s or "")
for city in (sys.argv[1:] or ["yongin", "suwon", "cheonan"]):
    P = json.load(open(f"data/{city}/play.json"))["items"]
    pts = [(x["y"], x["x"]) for x in P if x.get("y")]
    cy, cx = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    T = []
    for ct in ("12", "14", "28", "39"):
        pg = 1
        while pg <= 10:
            u = f"https://apis.data.go.kr/B551011/KorService2/locationBasedList2?serviceKey={tk}&MobileOS=ETC&MobileApp=Airang&_type=json&numOfRows=100&pageNo={pg}&mapX={cx}&mapY={cy}&radius=20000&contentTypeId={ct}&arrange=E"
            try: b = get(u)["response"]["body"]
            except Exception as e: print(city, ct, "오류", str(e).replace(K, "***")[:120]); break
            its = ((b.get("items") or {}) or {}).get("item") or []
            T += [i for i in its if i.get("firstimage")]
            if pg * 100 >= int(b.get("totalCount") or 0): break
            pg += 1
    print(f"== {city}: 관광공사 사진 있는 장소 {len(T)}곳")
    hit = {}
    for x in P:
        if not x.get("y"): continue
        best = None
        for t in T:
            d = km((x["y"], x["x"]), (float(t["mapy"]), float(t["mapx"])))
            nx, nt = norm(x["n"]), norm(t["title"])
            if d < 2 and len(nx) >= 2 and len(nt) >= 2 and (nx in nt or nt in nx):   # 이름이 맞는 곳만 (거리만 가까운 다른 장소 사진은 안 씀)
                if not best or d < best[0]: best = (d, t)
        if best:
            hit.setdefault(x["k"], []).append((x["n"], best[1]["title"], round(best[0] * 1000)))
    for k in ("kc", "food", "pub", "park"):
        n = sum(1 for x in P if x["k"] == k); h = hit.get(k, [])
        print(f"  {k}: {len(h)}/{n} 맞음", [f"{a} ↔ {b} ({m}m)" for a, b, m in h[:6]])
