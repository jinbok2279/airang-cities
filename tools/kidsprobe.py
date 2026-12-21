"""아이랑 갈 곳 자료 확인 (읽기 전용): 행안부 어린이놀이시설(설치장소별 건수), 서울형 키즈카페, 관광공사 장소 건수"""
import json, os, re, urllib.parse, urllib.request
def get(u, t=20):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=t).read().decode("utf-8", "replace")
K = os.environ.get("WEATHER_KEY", ""); key = K if "%" in K else urllib.parse.quote(K, safe="")
hide = lambda s: s.replace(K, "***").replace(key, "***")
print("== 1. 행안부 전국 어린이놀이시설 (pfc3)")
base = f"https://apis.data.go.kr/1741000/pfc3/getPfctInfo3?serviceKey={key}&pageIndex=1&recordCountPerPage=2&type=json"
try:
    r = get(base); print("필터 없음:", hide(r[:900]))
except Exception as e: print("오류", hide(str(e))[:200])
for i in range(1, 16):
    c = f"A{i:03d}"
    try:
        r = get(base + "&instlPlaceCd=" + c); tc = re.search(r'"totalCount"\s*:\s*"?(\d+)', r) or re.search(r"<totalCount>(\d+)", r)
        nm = re.findall(r'"pfctNm"\s*:\s*"([^"]{0,30})', r)[:2]; ad = re.findall(r'"ronaAddr"\s*:\s*"([^"]{0,30})', r)[:1]
        print(c, tc.group(1) if tc else "?", nm, ad, "" if tc else hide(r[:200]))
    except Exception as e: print(c, "오류", hide(str(e))[:120])
print("== 2. 서울형 키즈카페 (열린데이터광장 서비스 이름 찾기)")
try:
    h = get("https://data.seoul.go.kr/dataList/OA-21716/A/1/datasetView.do")
    names = sorted(set(re.findall(r"openapi\.seoul\.go\.kr:8088/[^/]+/(?:xml|json)/([A-Za-z0-9_]+)", h)))
    print("서비스 이름 후보:", names)
    SK = os.environ.get("SEOUL_KEY", "")
    for n in names[:3]:
        try: print(n, get(f"http://openapi.seoul.go.kr:8088/{SK}/json/{n}/1/2/")[:700].replace(SK, "***"))
        except Exception as e: print(n, "오류", str(e)[:120])
except Exception as e: print("오류", str(e)[:200])
print("== 3. 관광공사 (용인) 장소 건수")
T = os.environ.get("TOUR_KEY") or K; tk = T if "%" in T else urllib.parse.quote(T, safe="")
for ct, nm in [("12", "관광지"), ("14", "문화시설"), ("28", "레포츠")]:
    u = f"https://apis.data.go.kr/B551011/KorService2/areaBasedList2?serviceKey={tk}&MobileOS=ETC&MobileApp=Airang&_type=json&numOfRows=3&pageNo=1&contentTypeId={ct}&lDongRegnCd=41&lDongSignguCd=463"
    try:
        j = json.loads(get(u)); b = j["response"]["body"]; its = ((b.get("items") or {}) or {}).get("item") or []
        print(nm, b.get("totalCount"), [i.get("title") for i in its][:3])
    except Exception as e: print(nm, "오류", str(e)[:150].replace(T, "***"))
