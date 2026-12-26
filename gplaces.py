"""아이랑 야호 — 키즈카페·놀이방 식당·실내 공공 놀이 공간을 구글 지도 장소와 맞춤 (2026-12-26).
- 구글 정책상 오래 저장해도 되는 건 장소 번호(place id)뿐 → data/<도시>/gplace.json 에 번호와 확인한 날만 저장, 사진은 앱이 볼 때 받음.
- 이름이 비슷하고(한쪽이 다른 쪽을 품거나 겹치는 글자 60% 이상) 300m 안이고 사진이 있을 때만 맞춘 것으로 봄 (이마트·다른 가게가 잡히는 것 막기).
- 한 곳은 28일에 한 번만 다시 확인 (구글 Text Search Pro 무료 한 달 5,000번 안). 키는 GOOGLE_PLACES_KEY (사용자가 GitHub에 넣음)."""
import datetime, json, math, os, re, sys, time, urllib.request, city
K = os.environ.get("GOOGLE_PLACES_KEY", "")
TODAY = datetime.date.today().isoformat(); MAXCALL = int(os.environ.get("GPLACE_MAX", "1500"))
def norm(s):
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]|주식회사|㈜|\(주\)", "", s or "")
    s = re.sub(r"어린이놀이시설|실내놀이시설|놀이시설|실내놀이터|어린이놀이터|놀이터|키즈카페|키즈룸|키즈|점$|센터$", "", s)
    return re.sub(r"[\s·.,\-&]", "", s).lower()
def lcs(a, b):
    best = 0; prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]: cur[j] = prev[j - 1] + 1; best = max(best, cur[j])
        prev = cur
    return best
def same(a, b):
    x, y = norm(a), norm(b)
    if len(x) < 2 or len(y) < 2: return False
    pre = len(os.path.commonprefix([x, y]))
    return x in y or y in x or pre >= 4 or lcs(x, y) / min(len(x), len(y)) >= 0.6
def km(a, b): r = math.pi / 180; dy = (a[0] - b[0]) * r; dx = (a[1] - b[1]) * r * math.cos(a[0] * r); return 6371 * math.hypot(dx, dy)
def search(x, area):
    body = {"textQuery": f'{x["n"]} {area}', "languageCode": "ko", "regionCode": "KR", "pageSize": 3,
            "locationBias": {"circle": {"center": {"latitude": x["y"], "longitude": x["x"]}, "radius": 500.0}}}
    r = urllib.request.Request("https://places.googleapis.com/v1/places:searchText", data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json", "X-Goog-Api-Key": K, "Referer": "https://airang.songgollab.co.kr/",
                 "X-Goog-FieldMask": "places.id,places.displayName,places.location,places.photos.name"})
    return json.loads(urllib.request.urlopen(r, timeout=20).read()).get("places") or []
def main():
    if not K: print("GOOGLE_PLACES_KEY 없음 — 건너뜀"); return
    only = sys.argv[1:]; calls = 0; tot = 0
    for nm, c in city.CITIES.items():
        d = c["domain"]
        if only and d not in only: continue
        p = f"data/{d}/play.json"
        if not os.path.exists(p): continue
        P = json.load(open(p, encoding="utf-8")); cp = f"data/{d}/gplace.json"
        C = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
        hit = 0
        for x in P.get("items", []):
            if x.get("k") not in ("kc", "food", "pub") or not x.get("y") or x.get("img"): continue
            k = x["n"] + "|" + (x.get("d") or x.get("g") or "")
            e = C.get(k)
            fresh = e and (datetime.date.fromisoformat(TODAY) - datetime.date.fromisoformat(e["t"])).days < 28
            if not fresh and calls < MAXCALL:
                calls += 1
                try: L = search(x, c["area"])
                except urllib.error.HTTPError as er: print(nm, "구글 오류", er.code, er.read().decode()[:160]); L = None
                except Exception as er: print(nm, "구글 실패", str(er)[:100]); L = None
                if L is not None:
                    g = None
                    for pl in L:
                        loc = pl.get("location") or {}
                        if pl.get("photos") and same(x["n"], (pl.get("displayName") or {}).get("text", "")) and km((x["y"], x["x"]), (loc.get("latitude", 0), loc.get("longitude", 0))) < 0.3:
                            g = pl["id"]; break
                    C[k] = {"g": g, "t": TODAY}; e = C[k]
                time.sleep(0.15)
            x.pop("gid", None)
            if e and e.get("g"): x["gid"] = e["g"]; hit += 1
        with open(cp, "w", encoding="utf-8") as f: json.dump(C, f, ensure_ascii=False, separators=(",", ":"))
        with open(p, "w", encoding="utf-8") as f: json.dump(P, f, ensure_ascii=False, separators=(",", ":"))
        tot += hit; print(f"{nm}: 구글 사진 맞춤 {hit}곳")
    print(f"끝: 구글 검색 {calls}번, 맞춤 {tot}곳")
if __name__ == "__main__": main()
