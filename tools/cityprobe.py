"""새 도시 코드 확인 (인천 개편 구·충남): 도서관 정보나루 세부지역, 유치원 알리미·어린이집 시군구 코드에서 몇 곳이 나오는지"""
import json, os, re, sys, urllib.parse, urllib.request
os.environ.setdefault("CITY", "연수")
import lib4

def get(url, t=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "airang/1.0"}), timeout=t) as r:
        return r.read().decode("utf-8", "replace")

if "lib" in sys.argv:
    print("== 도서관 정보나루 세부지역")
    for region, codes in ((23, list(range(23010, 23110, 10)) + [23015, 23025, 23085, 23090, 23095, 23310, 23320, 23330]),
                          (34, [34011, 34012] + list(range(34010, 34110, 10)) + list(range(34310, 34400, 10)))):
        for c in codes:
            try:
                r = lib4.call("libSrch", region=region, dtl_region=c, pageNo=1, pageSize=3)
                libs = r.get("libs") or []
                n = r.get("numFound")
                first = (libs[0].get("lib") or {}) if libs else {}
                if n:
                    print(region, c, n, first.get("libName"), "|", (first.get("address") or "")[:30])
            except Exception as e:
                print(region, c, "오류", str(e)[:80])

KK = os.environ.get("KINDER_KEY", ""); CK = os.environ.get("CHILDCARE_KEY", "")
CODES = {"제물포": [28125, 28110, 28140], "영종": [28155], "서해": [28275, 28260], "검단": [28290], "강화": [28710], "옹진": [28720],
         "공주": [44150], "보령": [44180], "서산": [44210], "논산": [44230], "계룡": [44250], "당진": [44270], "금산": [44710],
         "부여": [44760], "서천": [44770], "청양": [44790], "홍성": [44800], "예산": [44810], "태안": [44825]}
print("== 유치원 알리미 / 어린이집")
for name, cs in CODES.items():
    for c in cs:
        sido = str(c)[:2]
        try:
            j = json.loads(get("https://e-childschoolinfo.moe.go.kr/api/notice/basicInfo2.do?" + urllib.parse.urlencode(
                {"key": KK, "sidoCode": sido, "sggCode": c, "pageCnt": 1000, "currentPage": 1})))
            ks = j.get("kinderInfo") or []
            k = f"유치원 {len(ks)} {(ks[0].get('addr') or '')[:22] if ks else ''}"
        except Exception as e:
            k = "유치원 오류 " + str(e)[:40]
        try:
            t = get("https://api.childcare.go.kr/mediate/rest/cpmsapi030/cpmsapi030/request?" + urllib.parse.urlencode({"key": CK, "arcode": c}), 90)
            a = re.findall(r"<craddr>(.*?)</craddr>", t)
            cc = f"어린이집 {len(a)} {a[0][:22] if a else ''}"
        except Exception as e:
            cc = "어린이집 오류 " + str(e)[:40]
        print(name, c, "|", k, "|", cc)
