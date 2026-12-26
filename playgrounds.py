"""아이랑 놀 곳 — 행정안전부 어린이놀이시설 안전관리시스템(공공데이터포털 pfc3) 전국 자료를 받아
아이랑 도시별 data/<도시>/play.json 으로 나눔. 아파트·어린이집·유치원·학교처럼 아무나 못 들어가는 곳은 뺌.
키: WEATHER_KEY(공공데이터포털 인증키, '행정안전부_전국 어린이놀이시설정보서비스' 활용신청 2026-12-21). 매주 1번."""
import json, os, re, sys, time, urllib.parse, urllib.request, collections
from datetime import datetime, timezone, timedelta
os.environ.setdefault("CITY", "성남")
import city
K = os.environ.get("WEATHER_KEY", "").strip()
KST = timezone(timedelta(hours=9))
KIND = {"놀이제공영업소": "kc", "식품접객업소": "food",
        "육아종합지원센터": "pub", "공공도서관": "pub", "박물관": "pub", "과학관": "pub", "유아교육진흥원": "pub", "대규모점포": "pub",
        "도시공원": "park", "하천": "park", "유원지": "park", "수목원": "park", "정원": "park", "자연휴양림": "park", "야영장": "park"}
SIDO = {"서울특별시": "서울", "경기도": "경기", "인천광역시": "인천", "충청남도": "충남", "충청북도": "충북"}
REG = {"서울": "서울", "경기남부": "경기", "경기북부": "경기", "인천": "인천", "충남": "충남", "충북": "충북"}

def page(i, n=1000):
    key = K if "%" in K else urllib.parse.quote(K, safe="")
    u = f"https://apis.data.go.kr/1741000/pfc3/getPfctInfo3?serviceKey={key}&pageIndex={i}&recordCountPerPage={n}&type=json"
    for t in range(4):
        try:
            j = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=60).read())
            return j["response"]["body"]
        except Exception as e:
            print("  다시 시도", i, str(e)[:80].replace(K, "***")); time.sleep(5 * (t + 1))
    return None

def base(name, kind=""):   # "청성역사공원놀이터-2", "OO공원 놀이터(1)", "꽃구름 어린이공원 놀이시설1(꿈틀이미끄럼틀)" → 같은 곳으로 묶음
    raw = (name or "").strip()
    s = re.sub(r"\s*[-_]\s*\d+$|\s*\(\d+\)$|\s*\d+$|\s*[#No.]*\d+호기$", "", raw)
    if kind in ("park", "pub"):   # 공원·공공시설은 기구 이름을 떼고 장소 이름만 (키즈카페·식당은 가게 이름 그대로)
        s = re.sub(r"\([^)]*\)", " ", s)
        s = re.sub(r"\s*(어린이\s*|유아\s*|복합\s*|조합\s*)?(놀이\s*(시설|터|대|기구|공간)|놀이시설물)\s*[-_]?\s*\d*\s*$", "", s)
        s = re.sub(r"\s*[-_]?\s*\d+$", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) >= 2 else raw

def main():
    if not K: print("WEATHER_KEY 없음: 건너뜀"); return 0
    b = page(1)
    if not b: print("자료를 못 받았어요. 지난 파일을 그대로 둡니다."); return 1
    total, per = b["totalCnt"], len(b["items"]); rows = list(b["items"])
    for i in range(2, -(-total // per) + 1):
        bb = page(i)
        if not bb: print("중간에 못 받은 쪽이 있어 이번엔 저장하지 않습니다 (지난 파일 유지)"); return 1
        rows += bb["items"]
    print("전체", total, "받음", len(rows))
    if len(rows) < total * 0.98: print("받은 수가 모자라 저장하지 않습니다"); return 1
    now = datetime.now(KST).strftime("%Y-%m-%d")
    by = collections.defaultdict(list)
    for r in rows:
        k = KIND.get(r.get("instlPlaceCdNm"))
        if not k or r.get("operYnCdNm") != "운영" or r.get("clsgYmd"): continue
        a = (r.get("rgnCdNm") or "").split()
        if len(a) < 2: continue
        by[(SIDO.get(a[0], a[0][:2]), a[1])].append((k, r, a))
    made = 0
    for nm, c in city.CITIES.items():
        sd = REG.get(c.get("region") or "경기남부", "경기")
        mine = [x for (s, ar), L in by.items() if s == sd and (ar == c["area"] or ar.startswith(c["area"])) for x in L]
        groups = {}
        for k, r, a in mine:
            addr = (r.get("ronaAddr") or "").strip()
            key = (k, base(r.get("pfctNm"), k), addr or r.get("rgnCdNm"))
            g = groups.get(key)
            if g: g["c"] += 1; g["i"] = g["i"] or (r.get("idrodrCdNm") == "실내"); g["w"] = g["w"] or r.get("wowaStylRideCd") == "X001"; continue
            gu = next((t for t in a[2:] if t.endswith("구")), "")
            try: y, x = round(float(r["latCrtsVl"]), 5), round(float(r["lotCrtsVl"]), 5)
            except (TypeError, ValueError, KeyError): y = x = None
            groups[key] = {"n": base(r.get("pfctNm"), k), "k": k, "t": r.get("instlPlaceCdNm"), "a": addr, "g": gu, "d": a[-1] if len(a) > 2 else "",
                           "i": r.get("idrodrCdNm") == "실내", "w": r.get("wowaStylRideCd") == "X001", "y": y, "x": x, "c": 1}
        items = sorted(groups.values(), key=lambda g: ("kc food pub park".split().index(g["k"]), g["g"], g["d"], g["n"]))
        for g in items:
            for f in ("i", "w"):
                if not g[f]: del g[f]
            if g["c"] == 1: del g["c"]
        out = {"city": nm, "updated": now, "src": "행정안전부 어린이놀이시설 안전관리시스템 (공공데이터포털)", "items": items}
        os.makedirs(f"data/{c['domain']}", exist_ok=True)
        with open(f"data/{c['domain']}/play.json", "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        cnt = collections.Counter(g["k"] for g in items); made += 1
        print(f"{nm}: 키즈카페 {cnt['kc']} · 식당 {cnt['food']} · 실내 공공 {cnt['pub']} · 공원 {cnt['park']}")
    print("저장한 도시", made); return 0

if __name__ == "__main__":
    sys.exit(main())
