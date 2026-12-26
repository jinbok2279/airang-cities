# 용인 키즈카페·식당·실내 중 구글 사진을 못 붙인 곳: 구글이 무엇을 돌려주는지 (이름·거리·사진 유무) 보기. 저장 안 함.
import json, sys, os; sys.path.insert(0, ".")
import gplaces as G, city
c = city.CITIES["용인"] if "용인" in city.CITIES else next(v for v in city.CITIES.values() if v["domain"] == "yongin")
P = json.load(open("data/yongin/play.json", encoding="utf-8"))
miss = [x for x in P["items"] if x.get("k") in ("kc", "food", "pub") and x.get("y") and not x.get("img") and not x.get("gid")]
print("못 붙인 곳", len(miss))
for x in miss[:40]:
    try: L = G.search(x, c["area"])
    except Exception as e: print(x["n"], "오류", str(e)[:80]); continue
    out = []
    for pl in L:
        loc = pl.get("location") or {}; nm = (pl.get("displayName") or {}).get("text", "")
        out.append(f'{nm} / {G.km((x["y"], x["x"]), (loc.get("latitude", 0), loc.get("longitude", 0))):.2f}km / 사진{"O" if pl.get("photos") else "X"} / 이름{"O" if G.same(x["n"], nm) else "X"}')
    print(f'· {x["n"]} ({x.get("d") or x.get("g")}) → ' + (" | ".join(out) or "결과 없음"))
