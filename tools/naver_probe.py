"""네이버 검색 API 확인 (읽기 전용, 2026-12-26): 키가 들어갔는지 + 키즈카페 몇 곳으로 지역 검색(홈페이지 주소)·이미지 검색 결과 맛보기. 키 값은 출력하지 않음."""
import json, os, urllib.parse, urllib.request
ID, SEC = os.environ.get("NAVER_CLIENT_ID", ""), os.environ.get("NAVER_CLIENT_SECRET", "")
print("키:", "있음" if ID and SEC else "없음", "(ID 길이", len(ID), "/ 시크릿 길이", len(SEC), ")")
def api(kind, q, n):
    u = f"https://openapi.naver.com/v1/search/{kind}?query={urllib.parse.quote(q)}&display={n}"
    r = urllib.request.Request(u, headers={"X-Naver-Client-Id": ID, "X-Naver-Client-Secret": SEC})
    try: return json.loads(urllib.request.urlopen(r, timeout=20).read())
    except urllib.error.HTTPError as e: return {"err": e.code, "msg": e.read().decode()[:150]}
P = json.load(open("data/yongin/play.json"))["items"]
for x in [i for i in P if i["k"] == "kc"][:5] + [i for i in P if i["k"] == "food"][:2]:
    q = f'용인 {x.get("d") or x.get("g","")} {x["n"]}'.replace("  ", " ")
    L = api("local.json", q, 3); I = api("image", q, 3)
    print("==", x["n"], "|", q)
    if "err" in L: print("  지역 오류", L); continue
    for it in L.get("items", []): print("  지역:", it["title"].replace("<b>","").replace("</b>",""), "|", it.get("category"), "|", it.get("link") or "(홈페이지 없음)", "|", it.get("roadAddress"))
    for it in I.get("items", []): print("  사진:", it["title"].replace("<b>","").replace("</b>","")[:40], "|", it["link"][:70], "|", it.get("sizewidth"), "x", it.get("sizeheight"))
