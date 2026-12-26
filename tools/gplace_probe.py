"""구글 장소 맞추기 확인 (읽기 전용, 2026-12-26): 용인 키즈카페·식당 몇 곳을 구글 Text Search로 찾아 이름·주소·사진 수가 맞는지. 키 값은 출력하지 않음.
키는 웹사이트 제한(*.songgollab.co.kr)이라 Referer 를 붙여 부름. 한 번에 12건(무료 사용량 안)."""
import json, os, urllib.request
K = os.environ.get("GOOGLE_PLACES_KEY", ""); print("키:", "있음" if K else "없음")
P = json.load(open("data/yongin/play.json"))["items"]
for x in [i for i in P if i["k"] == "kc"][:8] + [i for i in P if i["k"] == "food"][:4]:
    body = {"textQuery": f'{x["n"]} 용인', "languageCode": "ko", "regionCode": "KR", "pageSize": 1,
            "locationBias": {"circle": {"center": {"latitude": x["y"], "longitude": x["x"]}, "radius": 500.0}}}
    r = urllib.request.Request("https://places.googleapis.com/v1/places:searchText", data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json", "X-Goog-Api-Key": K, "Referer": "https://yongin.songgollab.co.kr/",
                 "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress,places.location,places.photos.name"})
    try: d = json.loads(urllib.request.urlopen(r, timeout=20).read())
    except urllib.error.HTTPError as e: print("오류", e.code, e.read().decode()[:200]); break
    pl = (d.get("places") or [None])[0]
    if not pl: print("없음 |", x["n"]); continue
    import math; dy = (pl["location"]["latitude"] - x["y"]) * 111000; dx = (pl["location"]["longitude"] - x["x"]) * 88000
    print(f'{x["n"]}  →  {pl["displayName"]["text"]} | {pl.get("formattedAddress","")[:40]} | {int(math.hypot(dx, dy))}m | 사진 {len(pl.get("photos") or [])}장')
