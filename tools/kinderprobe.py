"""유치원 알리미 응답 시간 시험 (안양·여주가 시간 초과로 2일째 못 받음)"""
import os, json, time, urllib.parse, urllib.request
KEY = os.environ["KINDER_KEY"]
BASE = "https://e-childschoolinfo.moe.go.kr/api/notice/basicInfo2.do"
for sgg, cnt in [("41461", 1000), ("41171", 1000), ("41171", 100), ("41173", 1000), ("41670", 1000), ("41670", 100), ("41730", 1000)]:
    url = BASE + "?" + urllib.parse.urlencode({"key": KEY, "sidoCode": 41, "sggCode": sgg, "pageCnt": cnt, "currentPage": 1})
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=170) as r:
            d = json.loads(r.read().decode("utf-8"))
        print(sgg, cnt, f"{time.time()-t:.1f}s", d.get("status"), len(d.get("kinderInfo") or []))
    except Exception as e:
        print(sgg, cnt, f"{time.time()-t:.1f}s", "오류", str(e)[:120])
