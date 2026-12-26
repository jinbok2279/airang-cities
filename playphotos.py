"""아이랑 놀 곳 사진 (2026-12-26): 한국관광공사 관광정보(KorService2)에 사진이 있는 장소 중 **이름이 확실히 같은 곳**만 play.json 에 사진 주소를 붙임.
- 사진은 저장하지 않고 관광공사 주소(tong.visitkorea.or.kr)로만 보여 줌. 화면에 '사진 · 한국관광공사' 출처 표시.
- 거리만 가까운 다른 장소 사진은 쓰지 않음 (예: 놀이터 옆 식당). 이름이 같고 1km 안일 때만.
- 도시마다 1번 묻기 (반경 20km, 1,000곳). 실패한 도시는 이전 사진 그대로."""
import json, math, os, re, sys, time, urllib.parse, urllib.request, city
K = os.environ.get("TOUR_KEY") or os.environ.get("WEATHER_KEY", ""); tk = K if "%" in K else urllib.parse.quote(K, safe="")
def get(u):
    for i in range(3):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=40).read().decode("utf-8", "replace"))
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    raise err
def km(a, b): r = math.pi / 180; dy = (a[0] - b[0]) * r; dx = (a[1] - b[1]) * r * math.cos(a[0] * r); return 6371 * math.hypot(dx, dy)
def norm(s):
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]|\d+호", "", s or "")
    s = re.sub(r"어린이놀이터|어린이놀이시설|실내놀이시설|놀이시설|놀이터|어린이|물놀이장|\s내\s", " ", s)
    return re.sub(r"[\s·.,\-]", "", s)
def main():
    only = sys.argv[1:]; done = 0; total = 0
    for nm, c in city.CITIES.items():
        d = c["domain"]
        if only and d not in only: continue
        p = f"data/{d}/play.json"
        if not os.path.exists(p): continue
        P = json.load(open(p, encoding="utf-8")); its = P.get("items") or []
        pts = [(x["y"], x["x"]) for x in its if x.get("y")]
        if not pts: continue
        cy, cx = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
        u = f"https://apis.data.go.kr/B551011/KorService2/locationBasedList2?serviceKey={tk}&MobileOS=ETC&MobileApp=Airang&_type=json&numOfRows=1000&pageNo=1&mapX={cx}&mapY={cy}&radius=20000&arrange=E"
        try:
            b = get(u)["response"]["body"]; T = [t for t in (((b.get("items") or {}) or {}).get("item") or []) if t.get("firstimage", "").startswith("http")]
        except Exception as e:
            print(nm, "관광공사 실패 (이전 사진 유지):", str(e).replace(K, "***")[:120]); continue
        T = [(norm(t["title"]), (float(t["mapy"]), float(t["mapx"])), t) for t in T if t.get("mapy")]
        n = 0
        for x in its:
            x.pop("img", None); x.pop("imgT", None)
            if not x.get("y"): continue
            nx = norm(x["n"])
            if len(nx) < 3: continue
            best = None
            for nt, pos, t in T:
                if len(nt) >= 3 and (nx == nt or (nx in nt and len(nx) >= 4) or (nt in nx and len(nt) >= 4)):
                    dd = km((x["y"], x["x"]), pos)
                    if dd < 1 and (not best or dd < best[0]): best = (dd, t)
            if best:
                x["img"] = best[1]["firstimage"].replace("http://", "https://"); x["imgT"] = best[1]["title"]; n += 1
        P["imgSrc"] = "한국관광공사 관광정보 (공공누리)"
        with open(p, "w", encoding="utf-8") as f: json.dump(P, f, ensure_ascii=False, separators=(",", ":"))
        done += 1; total += n
        print(f"{nm}: 사진 {n}곳 / {len(its)}곳", [f'{x["n"]}↔{x["imgT"]}' for x in its if x.get("img")][:3])
        time.sleep(0.5)
    print(f"끝: {done}개 도시, 사진 {total}곳")
if __name__ == "__main__": main()
