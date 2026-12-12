"""도시 유치원 정보 수집기 (유치원 알리미 공시정보 Open API)

일반현황 + 통학차량 + 방과후과정을 합쳐 output/kinder.json 으로 저장한다.
"""

import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
KEY = os.environ.get("KINDER_KEY", "")
BASE = "https://e-childschoolinfo.moe.go.kr/api/notice/"
from city import C, AREA, SIDO as _SIDO
SIDO = _SIDO["kinder"]   # 시도 코드 (경기 41, 서울 11)
SGG = C["gus"]   # 구 → 행정구역 코드


def call(api, sgg):
    params = {"key": KEY, "sidoCode": SIDO, "sggCode": sgg, "pageCnt": 1000, "currentPage": 1}
    url = BASE + api + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (seongnam-edu-collector)"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                data = json.loads(res.read().decode("utf-8"))
            if data.get("status") != "SUCCESS":
                raise RuntimeError(f"{data.get('status')} {data.get('message')}")
            return data.get("kinderInfo") or []
        except Exception as e:
            print(f"  {api} {sgg} 다시 시도 {i + 1}/3: {e}")
            time.sleep(4)
    return None


def ci(d):
    """필드 이름 대소문자 구분 없이 꺼내기"""
    low = {str(k).lower(): v for k, v in (d or {}).items()}
    return lambda name: low.get(name.lower())


def kid(g):
    """유치원 식별값: 유치원코드가 없으면 이름으로"""
    return clean(g("kinderCode")) or clean(g("kindercd")) or ("N:" + clean(g("kindername")) if clean(g("kindername")) else "")


def num(v):
    try:
        return int(float(str(v).replace(",", "").strip()))
    except Exception:
        return 0


def clean(v):
    s = " ".join(str(v or "").split())
    return "" if s in ("null", "None", "-") else s


def dong_of(addr):
    m = re.search(r"\(([^)]*?[동읍면리])[,)\s]", addr + ")") or re.search(r"\s(\S+[읍면])\s", addr + " ")
    return m.group(1).split(",")[0].strip() if m else ""


def road_of(addr):
    m = re.search(AREA + r"\s*(?:\S+구\s+)?(?:\S+[읍면]\s+)?(\S+?(?:로|길))(\S*)", addr)
    if not m:
        return None, None
    full = m.group(1) + m.group(2)
    base = re.sub(r"\d+번?길$", "", full) or full
    return full, base


def dong_finder():
    """주소에 동이 없을 때: 같은 도로명을 쓰는 학원·학교 주소에서 가장 많이 나온 동으로 채움"""
    votes = {}
    def add(gu, addr, dong):
        if not dong:
            return
        full, base = road_of(addr)
        for key in {(gu, full), (gu, base)} - {(gu, None)}:
            votes.setdefault(key, {}).setdefault(dong, 0)
            votes[key][dong] += 1
    try:
        for a in json.load(open("output/academies.json", encoding="utf-8"))["academies"]:
            add(a.get("gu"), a.get("a", ""), a.get("dong"))
    except Exception as e:
        print("  학원 주소 참고 못함:", e)
    try:
        for sc in json.load(open("output/latest.json", encoding="utf-8"))["schools"]:
            add(sc.get("gu"), sc.get("address", ""), sc.get("dong"))
    except Exception as e:
        print("  학교 주소 참고 못함:", e)
    def find(gu, addr):
        full, base = road_of(addr)
        for key in ((gu, full), (gu, base)):
            v = votes.get(key)
            if v:
                return max(v, key=v.get)
        return ""
    return find


# ---------- 원비 (유치원알리미 '비용·회계' 화면 — Open API에 없어서 공개 화면에서 읽음. robots.txt 전체 허용) ----------
# 유치원마다 1번, 1초 간격. 공시가 바뀔 때(1년 2번)만 다시 읽고, 그 사이에는 이전 값을 그대로 씀.
# 표의 숫자만 읽음 (작성자·확인자 이름 같은 개인 정보는 저장하지 않음)
COST_URL = "https://e-childschoolinfo.moe.go.kr/kinderMt/kinderEducateAndCost.do"
COST_MAX = int(os.environ.get("KINDER_COST_MAX", "300"))   # 한 번 실행에 새로 읽는 최대 수 (나머지는 다음 날)


def _n(t):
    t = re.sub(r"<[^>]+>", "", t).replace(",", "").strip()
    return int(t) if t.isdigit() else None


def fetch_cost(kid_id):
    body = urllib.parse.urlencode({"ittId": kid_id}).encode()
    req = urllib.request.Request(COST_URL, data=body, headers={"User-Agent": "Mozilla/5.0 (airang-kinder-cost; songgollab@gmail.com)",
                                                                 "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=40) as res:
        h = res.read().decode("utf-8", "replace")
    tables = re.findall(r"<table.*?</table>", h, re.S)
    if len(tables) < 3 or "교육과정" not in tables[0]:
        return None

    def total(tb):   # 합계(월) 줄: 만3·4·5세 (운영 안 하면 None)
        m = re.search(r"합계\(월\).*?</tr>", tb, re.S)
        if not m:
            return [None, None, None]
        tds = re.findall(r"<td[^>]*>(.*?)</td>", m.group(0), re.S)[:3]
        return [_n(x) for x in tds] + [None] * (3 - len(tds))

    sp, sn = [0, 0, 0], [0, 0, 0]   # 특성화 활동비 월 합계 · 프로그램 수 (연령별)
    for i, age in enumerate(("만 3세", "만 4세", "만 5세")):
        m = re.search(r"<th[^>]*>\s*" + age + r"\s*</th>(.*?)(?=<th[^>]*>\s*만 \d세|</tbody>)", tables[2], re.S)
        if not m or "해당사항" in m.group(1):
            continue
        tot = re.search(r'<td[^>]*background[^>]*>([\d,\s]+)</td>', m.group(1))
        cnt = re.search(r"<td rowspan=\"\d+\">\s*(\d+)\s*</td>|^\s*<td[^>]*>\s*(\d+)\s*</td>", m.group(1))
        sp[i] = _n(tot.group(1)) if tot else 0
        sn[i] = int(next(g for g in cnt.groups() if g)) if cnt else 0
    return {"e": total(tables[0]), "a": total(tables[1]), "s": sp, "sn": sn}


def add_costs(lst):
    prev = {}
    try:
        with open("output/kinder.json", encoding="utf-8") as f:
            prev = {k["id"]: k for k in json.load(f).get("kinders", []) if k.get("cost")}
    except Exception:
        pass
    new = kept = fail = 0
    for k in lst:
        p = prev.get(k["id"])
        if p and p.get("costTerm") == k["term"]:
            k["cost"], k["costTerm"] = p["cost"], p["costTerm"]; kept += 1; continue
        if new + fail >= COST_MAX:
            if p:
                k["cost"], k["costTerm"] = p["cost"], p.get("costTerm"); kept += 1
            continue
        try:
            c = fetch_cost(k["id"])
            if c:
                k["cost"], k["costTerm"] = c, k["term"]; new += 1
            else:
                fail += 1
        except Exception as e:
            fail += 1
            print("  원비 못 읽음:", k["n"], e)
            if p:
                k["cost"], k["costTerm"] = p["cost"], p.get("costTerm")
        time.sleep(1)
    print(f"원비: 새로 {new}곳 · 그대로 {kept}곳 · 실패 {fail}곳 (전체 {len(lst)}곳)")


def main():
    if not KEY:
        raise SystemExit("KINDER_KEY가 없습니다. 저장소 Secrets에 KINDER_KEY를 넣어 주세요.")
    out = {}
    guess = dong_finder()
    for gu, code in SGG.items():
        basic = call("basicInfo2.do", code)
        if basic is None:
            raise SystemExit(f"{gu} 일반현황을 가져오지 못했습니다")
        if basic:
            print("  필드:", ", ".join(sorted(basic[0].keys()))[:400])
        bus = {kid(ci(b)): ci(b) for b in (call("schoolBus.do", code) or [])}
        after = {kid(ci(a)): ci(a) for a in (call("afterSchoolPresent.do", code) or [])}
        print(f"{gu}({code}): 유치원 {len(basic)}곳, 통학차량 {len(bus)}, 방과후 {len(after)}")
        for raw in basic:
            g = ci(raw)
            kc = kid(g)
            if not kc:
                continue
            addr = clean(g("addr"))
            b, a = bus.get(kc), after.get(kc)
            cap = {"3": num(g("ag3fpcnt")), "4": num(g("ag4fpcnt")), "5": num(g("ag5fpcnt")),
                   "mix": num(g("mixfpcnt")), "sp": num(g("spcnfpcnt"))}
            kids = {"3": num(g("ppcnt3")), "4": num(g("ppcnt4")), "5": num(g("ppcnt5")),
                    "mix": num(g("mixppcnt")), "sp": num(g("shppcnt"))}
            cls = {"3": num(g("clcnt3")), "4": num(g("clcnt4")), "5": num(g("clcnt5")),
                   "mix": num(g("mixclcnt")), "sp": num(g("shclcnt"))}
            out[kc] = {
                "id": kc,
                "n": clean(g("kindername")),
                "type": clean(g("establish")),
                "gu": gu,
                "dong": dong_of(addr) or guess(gu, addr),
                "addr": addr,
                "tel": clean(g("telno")),
                "hp": clean(g("hpaddr")),
                "time": clean(g("opertime")),
                "head": clean(g("ldgrname")),
                "open": clean(g("odate")),
                "cap": num(g("prmstfcnt")) or sum(cap.values()),
                "capBy": cap,
                "kids": kids,
                "cls": cls,
                "lat": clean(g("lttdcdnt")),
                "lng": clean(g("lngtcdnt")),
                "bus": {"yn": clean(b("vhcl_oprn_yn")), "cnt": num(b("opra_vhcnt"))} if b else None,
                "after": {"cls": num(a("inor_clcnt")) + num(a("pm_rrgn_clcnt")),
                          "kids": num(a("inor_ptcn_kpcnt")) + num(a("pm_rrgn_ptcn_kpcnt")),
                          "time": clean(a("oper_time"))} if a else None,
                "term": clean(g("pbnttmng")),
            }
    if not out:
        raise SystemExit("유치원 정보를 하나도 가져오지 못했습니다 (시군구 코드를 확인하세요)")
    lst = sorted(out.values(), key=lambda x: (x["gu"], x["n"]))
    try:
        add_costs(lst)
    except Exception as e:   # 원비를 못 읽어도 나머지 유치원 정보는 저장
        print("원비 읽기 건너뜀:", e)
    os.makedirs("output", exist_ok=True)
    result = {"updated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S"),
              "source": "유치원 알리미 (교육부·한국교육학술정보원) 공시정보", "count": len(lst), "kinders": lst}
    with open("output/kinder.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
    types = {}
    for k in lst:
        types[k["type"]] = types.get(k["type"], 0) + 1
    print(f"유치원 {len(lst)}곳 저장 · 설립유형 {types}")
    for k in lst[:3]:
        print("  예:", k["n"], k["type"], k["gu"], k["dong"], "정원", k["cap"], "현원", sum(k["kids"].values()), "차량", k["bus"])


if __name__ == "__main__":
    main()
