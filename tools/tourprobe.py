"""관광공사 축제(searchFestival2) 지역 지정 방식 시험: areaCode(옛) vs lDongRegnCd(법정동 시도)"""
import json, os, urllib.parse, urllib.request
K = os.environ.get("TOUR_KEY") or os.environ["WEATHER_KEY"]
key = K if "%" in K else urllib.parse.quote(K, safe="")
base = "https://apis.data.go.kr/B551011/KorService2/searchFestival2"
def go(extra):
    u = f"{base}?serviceKey={key}&MobileOS=ETC&MobileApp=Airang&_type=json&arrange=A&eventStartDate=20260901&numOfRows=5&pageNo=1&{extra}"
    try:
        j = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=40).read())
        b = j["response"]["body"]; its = (b.get("items") or {}) or {}
        its = its.get("item") or [] if isinstance(its, dict) else []
        if isinstance(its, dict): its = [its]
        return f"{b.get('totalCount')}건 · " + " / ".join(f"{i.get('title','')[:14]}({(i.get('addr1') or '')[:12]})" for i in its[:3])
    except Exception as e:
        return "오류 " + str(e)[:120].replace(K, "***")
for label, extra in [("지역 없음", ""), ("areaCode=31 경기", "areaCode=31"), ("lDongRegnCd=41 경기", "lDongRegnCd=41"),
                     ("lDongRegnCd=11 서울", "lDongRegnCd=11"), ("lDongRegnCd=28 인천", "lDongRegnCd=28"),
                     ("lDongRegnCd=44 충남", "lDongRegnCd=44"), ("lDongRegnCd=43 충북", "lDongRegnCd=43"),
                     ("lDongRegnCd=41&lDongSignguCd=463 용인 처인", "lDongRegnCd=41&lDongSignguCd=461")]:
    print(label, "→", go(extra))
