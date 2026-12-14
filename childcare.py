"""도시 어린이집 정보 수집기 (어린이집정보공개포털 · 보육정보공개 API '어린이집 기본정보 조회' cpmsapi030)

시군구 코드(city.py 의 gus, 유치원과 같은 5자리)마다 불러서 output/childcare.json 으로 저장한다.
- 원장 이름(CRREPNAME)·팩스는 저장하지 않는다 (개인정보는 모으지 않음)
- 휴지·폐지된 어린이집은 뺀다 (운영 상태 '정상'만)
- 구가 있는 시는 시 코드(앞 4자리+0)로도 한 번 더 묻고(국공립이 시 코드에만 있는 곳이 있음) 새로 나온 곳은 주소로 구를 나눈다
"""

import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from city import C, GUS, gu_of
from kinder import dong_finder

KST = timezone(timedelta(hours=9))
KEY = os.environ.get("CHILDCARE_KEY", "").strip()
OLD = {"41670": "41730", "44270": "44830"}   # 여주시(2013 시 승격 전 여주군 41730), 당진시(2012 시 승격 전 당진군 44830)
URL = "https://api.childcare.go.kr/mediate/rest/cpmsapi030/cpmsapi030/request"
FIELDS = ["stcode", "crname", "crtypename", "crstatusname", "sigunname", "craddr", "crtelno", "crhome", "nrtrroomcnt",
          "plgrdco", "cctvinstlcnt", "chcrtescnt", "crcapat", "crchcnt", "la", "lo", "crcargbname", "crcnfmdt", "crspec", "datastdrdt"]


def call(code):
    url = URL + "?" + urllib.parse.urlencode({"key": KEY, "arcode": code})
    req = urllib.request.Request(url, headers={"User-Agent": "airang/1.0 (childcare-collector)"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:   # 2026-12-15: 90초×3번이면 느린 날 한 시간 안에 몇 도시밖에 못 받음
                t = r.read().decode("utf-8", "replace")
            items = re.findall(r"<item>(.*?)</item>", t, re.S)
            if not items and "<item" not in t:
                head = re.sub(r"\s+", " ", t)[:200].replace(KEY, "***")
                if re.search(r"누락|오류|error|인증", head, re.I):
                    raise RuntimeError(head)
            rows = []
            for it in items:
                d = {}
                for f in FIELDS:
                    m = re.search(rf"<{f}>(.*?)</{f}>", it, re.S | re.I)
                    d[f] = clean(unescape(m.group(1))) if m else ""
                rows.append(d)
            if rows and rows[0]["crname"] in ("01", "02"):   # 승인 전 키는 견본("01"…)만 돌려줌
                raise SystemExit("어린이집 API 키가 아직 승인되지 않았습니다 (견본 데이터만 옴)")
            return rows
        except SystemExit:
            raise
        except Exception as e:
            print(f"  {code} 다시 시도 {i + 1}/3: {str(e).replace(KEY, '***')[:160]}")
            time.sleep(5)
    return None


def unescape(s):
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")


def clean(v):
    s = " ".join(str(v or "").split())
    return "" if s in ("null", "None", "-") else s


def num(v):
    try:
        return int(float(str(v).replace(",", "").strip()))
    except Exception:
        return 0


def dong_of(addr):
    """읍·면이 주소에 있으면 그것, 아니면 괄호 안의 동 (예: '(풍덕천동, 아파트)')"""
    m = re.search(r"\s(\S+[읍면])\s", addr + " ")
    if m:
        return m.group(1)
    m = re.search(r"\(([^)]*?\d*[동가])[,)\s]", addr + ")")
    return m.group(1).split(",")[0].strip() if m else ""


def homepage(h):
    h = h.strip()
    if re.match(r"^(https?://)?([\w-]+\.)+[a-z]{2,}(/\S*)?$", h, re.I):
        return h if h.lower().startswith("http") else "http://" + h
    return ""


def main():
    if not KEY:
        raise SystemExit("CHILDCARE_KEY가 없습니다. 저장소 Secrets에 CHILDCARE_KEY를 넣어 주세요.")
    guess = dong_finder()
    out = {}

    def add(rows, gu, whole):
        for d in rows:
            if d["crstatusname"] and d["crstatusname"] != "정상":
                continue
            if not d["stcode"] or not d["crname"] or (whole and d["stcode"] in out):
                continue
            addr = d["craddr"]
            g = gu
            if GUS == [""]:
                g = ""
            elif whole:
                g0 = gu_of(addr)
                g = g0 if g0 in C["gus"] else next((x for x in GUS if x and x in d["sigunname"]), "")
            else:
                # 주소에 적힌 구가 있으면 그게 맞음 — 용인 기흥구 코드로 수지구 어린이집 167곳이 같이 내려옴 (2026-12-08 확인)
                g0 = gu_of(addr)
                if g0 in C["gus"]:
                    g = g0
            dong = dong_of(addr) or guess(g, addr)
            out[d["stcode"]] = {
                "id": d["stcode"], "n": d["crname"], "type": d["crtypename"], "gu": g, "dong": dong,
                "addr": re.sub(r"\s*\([^)]*\)\s*$", "", addr) if len(addr) > 60 else addr,
                "tel": d["crtelno"], "hp": homepage(d["crhome"]),
                "cap": num(d["crcapat"]), "kids": num(d["crchcnt"]), "rooms": num(d["nrtrroomcnt"]),
                "staff": num(d["chcrtescnt"]), "cctv": num(d["cctvinstlcnt"]), "play": num(d["plgrdco"]),
                "bus": d["crcargbname"] == "운영", "spec": d["crspec"], "open": d["crcnfmdt"],
                "lat": d["la"][:9], "lng": d["lo"][:10], "std": d["datastdrdt"],
            }

    for gu, code in C["gus"].items():
        rows = call(code)
        if rows is None:
            raise SystemExit(f"{gu or C['area']}({code}) 어린이집을 가져오지 못했습니다")
        print(f"{gu or C['area']}({code}): 어린이집 {len(rows)}곳")
        add(rows, gu, False)
    # 구가 있는 시: 시 코드(앞 4자리+0)로도 한 번 더 — 수원·안양·부천은 국공립이 시 코드에만 올라 있음 (2026-12-01 확인)
    # 코드가 바뀐 시(여주 41670 → 예전 41730)는 옛 코드로 한 번 더
    extra = {str(c)[:4] + "0" for c in C["gus"].values() if str(c)[-1] != "0"} | {OLD[str(c)] for c in C["gus"].values() if str(c) in OLD}
    for code in sorted(extra):
        rows = call(code) or []
        before = len(out)
        add(rows, "", True)
        print(f"  시·옛 코드 {code}: {len(rows)}곳 중 새로 {len(out) - before}곳")
    if not out:
        raise SystemExit("어린이집 정보를 하나도 가져오지 못했습니다 (시군구 코드를 확인하세요)")
    lst = sorted(out.values(), key=lambda x: (x["gu"], x["n"]))
    os.makedirs("output", exist_ok=True)
    std = max((x["std"] for x in lst), default="")
    for x in lst:
        x.pop("std", None)
    result = {"updated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S"), "std": std,
              "source": "어린이집정보공개포털 (한국보육진흥원)", "count": len(lst), "cares": lst}
    with open("output/childcare.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
    types = {}
    for k in lst:
        types[k["type"]] = types.get(k["type"], 0) + 1
    nodong = sum(1 for k in lst if not k["dong"])
    print(f"어린이집 {len(lst)}곳 저장 · 유형 {types} · 동 못 찾음 {nodong}")
    for k in lst[:3]:
        print("  예:", k["n"], k["type"], k["gu"], k["dong"], "정원", k["cap"], "현원", k["kids"], "차량", k["bus"], k["spec"])


if __name__ == "__main__":
    main()
