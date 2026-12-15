"""공공기관 일자리 수집기 (전국 한 번에 받고 도시별로 나눔)

출처: 공공데이터포털 「재정경제부_공공기관 채용정보 조회서비스」(잡알리오, data.go.kr 15125273)
      https://apis.data.go.kr/1051000/recruitment/list — 접수 중(ongoingYn=Y) 공고만
근무지는 시·도 단위까지만 나와서, 도시 화면에는 그 시·도 공고를 보여주고
제목·기관명에 도시 이름이 들어간 공고는 local=True 로 표시해 맨 위에 올린다.
결과: data/<도시>/alio.json  (담당자 연락처·자격 본문은 저장하지 않음 — 원문 링크로 연결)
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
KEY = os.environ.get("WEATHER_KEY", "").strip()   # 공공데이터포털 계정 키 (병원·날씨와 같은 키)
API = "https://apis.data.go.kr/1051000/recruitment/list"
OUT = os.environ.get("OUT", "output_alio")
ROOT = os.path.dirname(os.path.abspath(__file__))
SIDO_NAMES = {"경기": ("경기",), "서울": ("서울",), "인천": ("인천",), "충남": ("충남",), "충북": ("충북",)}


def fetch(page):
    q = {"serviceKey": KEY, "resultType": "json", "numOfRows": 500, "pageNo": page, "ongoingYn": "Y"}
    last = None
    for i in range(3):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "airang (songgollab.co.kr)"}), timeout=60).read()
            d = json.loads(raw.decode("utf-8", "ignore"))
            if str(d.get("resultCode")) != "200":
                raise RuntimeError("resultCode %s %s" % (d.get("resultCode"), d.get("resultMsg")))
            return d
        except Exception as e:
            last = str(e).replace(KEY, "***") if KEY else str(e)
            time.sleep(5 * (i + 1))
    raise RuntimeError("잡알리오 받기 실패: " + last[:200])


def ymd(s):
    s = str(s or "").strip()
    return "%s-%s-%s" % (s[:4], s[4:6], s[6:8]) if len(s) == 8 and s.isdigit() else ""


def slim(x):
    sn = str(x.get("recrutPblntSn") or "").strip()
    src = str(x.get("srcUrl") or "").strip()
    return {
        "id": sn,
        "title": str(x.get("recrutPbancTtl") or "").strip(),
        "org": str(x.get("instNm") or "").strip(),
        "types": [t.strip() for t in str(x.get("hireTypeNmLst") or "").split(",") if t.strip()],
        "kind": str(x.get("recrutSeNm") or "").strip(),
        "edu": [t.strip() for t in str(x.get("acbgCondNmLst") or "").split(",") if t.strip()],
        "n": str(x.get("recrutNope") or "").strip(),
        "start": ymd(x.get("pbancBgngYmd")),
        "end": ymd(x.get("pbancEndYmd")),
        "regions": [t.strip() for t in str(x.get("workRgnNmLst") or "").split(",") if t.strip()],
        "replace": str(x.get("replmprYn") or "") == "Y",
        "link": ("https://job.alio.go.kr/recruitview.do?idx=" + sn) if sn.isdigit() else (src if src.startswith("http") else "https://job.alio.go.kr"),
    }


def main():
    if not KEY:
        print("WEATHER_KEY 없음"); return 1
    first = fetch(1)
    total = int(first.get("totalCount") or 0)
    rows = list(first.get("result") or [])
    page = 2
    while len(rows) < total and page <= 10:
        rows += list(fetch(page).get("result") or []); page += 1; time.sleep(1)
    if not rows:
        print("받은 공고 0건 — 저장 안 함"); return 1
    items = [slim(x) for x in rows]
    seen, uniq = set(), []
    for it in items:
        if it["id"] in seen: continue
        seen.add(it["id"]); uniq.append(it)
    print("전국 접수 중 %d건 (totalCount %d)" % (len(uniq), total))
    cfg = json.load(open(os.path.join(ROOT, "app", "cities.json"), encoding="utf-8"))["cities"]
    now = datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")
    for key, c in cfg.items():
        sido = c.get("sido", "경기"); name = c["name"]
        mine = []
        for it in uniq:
            if not any(r in SIDO_NAMES.get(sido, (sido,)) for r in it["regions"]): continue
            o = dict(it); o["local"] = (name in it["title"]) or (name in it["org"])
            mine.append(o)
        mine.sort(key=lambda o: (not o["local"], o["end"] or "9999"))
        os.makedirs(os.path.join(OUT, key), exist_ok=True)
        json.dump({"updated_at": now, "source": "공공데이터포털 재정경제부_공공기관 채용정보 조회서비스 (잡알리오)", "sido": sido, "items": mine},
                  open(os.path.join(OUT, key, "alio.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(key, sido, len(mine), "건", "· 도시 이름 들어간 공고", sum(o["local"] for o in mine))
    return 0


if __name__ == "__main__":
    sys.exit(main())
