# 관광공사 상세(소개) 응답에 어떤 칸이 오는지 보기 (키는 출력 안 함)
import json, os, urllib.parse, urllib.request
K = os.environ.get("TOUR_KEY", ""); tk = K if "%" in K else urllib.parse.quote(K, safe="")
for op, extra in (("detailCommon2", ""), ("detailIntro2", "&contentTypeId=14")):
    u = f"https://apis.data.go.kr/B551011/KorService2/{op}?serviceKey={tk}&MobileOS=ETC&MobileApp=Airang&_type=json&contentId=130136{extra}"
    try:
        it = json.loads(urllib.request.urlopen(u, timeout=40).read())["response"]["body"]["items"]["item"][0]
        print(op, {k: (str(v)[:80]) for k, v in it.items() if v})
    except Exception as e: print(op, "실패", str(e).replace(K, "***")[:200])
