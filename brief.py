"""오늘의 우리 동네 아이 브리핑 (2026-12-17)

이미 모아 둔 데이터(날씨·병원·행사)로 도시마다 짧은 브리핑 글을 만든다. 외부 AI는 쓰지 않는다.
- 데이터에 있는 숫자·이름만 쓴다 (지어내지 않음)
- 네트워크를 쓰지 않아서 93개 도시가 몇 초에 끝난다
결과: data/<도시>/brief.json  { date, updated, items:[{k, icon, text, go}], text }
앱 홈 맨 위 카드와 도시 홈의 검색용 요약 글(seo.py)에서 쓴다.
"""

import json
import os
import sys
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
ROOT = os.path.dirname(os.path.abspath(__file__))
DOW = "월화수목금토일"


def load(d, name):
    try:
        return json.load(open(os.path.join(d, name), encoding="utf-8"))
    except Exception:
        return None


def md(d):
    try:
        t = datetime.strptime(d, "%Y-%m-%d")
        return f"{t.month}/{t.day}({DOW[t.weekday()]})"
    except Exception:
        return ""


def short(t, n=20):
    for ch in "[]<>〈〉《》":
        t = str(t or "").replace(ch, " ")
    t = " ".join(t.split())
    if len(t) <= n:
        return t
    cut = t[:n].rsplit(" ", 1)[0] if " " in t[:n] else t[:n]
    return cut.rstrip(" ,·-") + "…"


def brief(key, c, now):
    d = os.path.join(ROOT, "data", key)
    today = now.strftime("%Y-%m-%d")
    wd = now.weekday()
    items = []
    nums = {}   # 홈 브리핑 4칸(새 홈)용 숫자 — 데이터에 있는 값만

    # 날씨 (기상청 단기예보 · 에어코리아)
    w = load(d, "weather.json") or {}
    n = w.get("now") or {}
    if n and str(w.get("date") or "") == today:
        sky = n.get("sky") or ""
        t = f"오늘은 {sky + ' 소식이 있고, ' if sky in ('비', '눈', '비/눈', '소나기') else (sky + ', ' if sky else '')}최저 {n.get('lo')}도·최고 {n.get('hi')}도예요."
        if isinstance(n.get("pop"), (int, float)) and n["pop"] >= 50:
            t += f" 비·눈 올 확률이 {n['pop']}%라 우산을 챙겨 주세요."
        air = w.get("air") or {}
        lv = [x for x in (air.get("pm10"), air.get("pm25")) if x]
        if lv:
            bad = [x for x in lv if x in ("나쁨", "매우나쁨")]
            t += " 미세먼지가 나빠요. 마스크를 챙겨 주세요." if bad else f" 미세먼지는 {lv[0]}이에요."
        nums.update(sky=sky, icon=n.get("icon") or "", lo=n.get("lo"), hi=n.get("hi"), pop=n.get("pop"))
        if lv:
            order = ["좋음", "보통", "나쁨", "매우나쁨"]
            nums["air"] = max(lv, key=lambda x: order.index(x) if x in order else 0)
        items.append({"k": "weather", "icon": n.get("icon") or "🌤️", "text": t, "go": "#home"})

    # 소아과 (건강보험심사평가원) — 오늘 요일 기준
    h = load(d, "hospitals.json") or {}
    peds = [x for x in h.get("clinics") or [] if "소아청소년과" in (x.get("d") or [])]
    if peds:
        def open_on(x, i):
            hh = x.get("h") or []
            return len(hh) > i and bool(hh[i])
        late = [x for x in peds if any(s and len(s) == 8 and s[4:6] >= "20" for s in (x.get("h") or [])[:5])]
        if wd <= 4:
            sun = [x for x in peds if open_on(x, 6)]
            t = f"오늘 저녁 8시 넘어서까지 여는 소아과는 {len(late)}곳" + (f", 이번 일요일에 여는 곳은 {len(sun)}곳" if wd >= 3 else "") + "이에요"
        elif wd == 5:
            sat = [x for x in peds if open_on(x, 5)]
            sun = [x for x in peds if open_on(x, 6)]
            t = f"오늘 토요일 진료하는 소아과는 {len(sat)}곳, 내일 일요일에 여는 곳은 {len(sun)}곳이에요"
        else:
            sun = [x for x in peds if open_on(x, 6)]
            t = f"오늘 일요일에 문 여는 소아과는 {len(sun)}곳이에요"
        if not late and not [x for x in peds if open_on(x, 6)]:
            t = f"소아과 {len(peds)}곳 가운데 밤·일요일 진료가 등록된 곳은 없어요. 급하면 가까운 응급실을 확인해 주세요"
        if wd <= 4:
            nums.update(pedsLabel="야간진료", peds=len(late), pedsNote="저녁 8시 이후")
        elif wd == 5:
            nums.update(pedsLabel="토요일 진료", peds=len([x for x in peds if open_on(x, 5)]), pedsNote="오늘 여는 곳")
        else:
            nums.update(pedsLabel="일요일 진료", peds=len([x for x in peds if open_on(x, 6)]), pedsNote="오늘 여는 곳")
        items.append({"k": "peds", "icon": "🩺", "text": t + ". 지금 진료 중인 곳은 앱에서 바로 볼 수 있어요.", "go": "#hospnow"})

    # 행사 (시청 문화행사 · 도서관 프로그램) — 이번 주 일요일까지
    ev = load(d, "events.json") or {}
    evs = [e for e in (ev.get("city") or []) + (ev.get("lib") or []) if (e.get("end") or e.get("start") or "9") >= today]
    sun_d = (now + timedelta(days=6 - wd)).strftime("%Y-%m-%d")
    wk = sorted([e for e in evs if (e.get("start") or today) <= sun_d], key=lambda e: (not e.get("free"), e.get("start") or ""))
    if wk:
        free = sum(1 for e in wk if e.get("free"))
        ex = ", ".join(short(e.get("title")) for e in wk[:2])
        when = "이번 주말까지" if wd <= 4 else "이번 주말"
        t = f"{when} 아이와 갈 만한 행사는 {len(wk)}개" + (f", 그중 무료가 {free}개" if free else "") + f"예요. {ex} 등이 있어요"
        nums.update(ev=len(wk), free=free)
        items.append({"k": "events", "icon": "🎪", "text": t + ".", "go": "#events"})

    if not items:
        return None
    head = f"{md(today)} {c['name']} 아이 브리핑"
    return {"date": today, "updated": now.strftime("%Y-%m-%d %H:%M"), "title": head, "items": items, "nums": nums,
            "text": head + " — " + " ".join(i["text"] for i in items),
            "source": "기상청·에어코리아·건강보험심사평가원·시청 문화행사·도서관 공지 (아이랑이 모은 공공데이터로 자동 작성)"}


def main():
    cfg = json.load(open(os.path.join(ROOT, "app", "cities.json"), encoding="utf-8"))["cities"]
    now = datetime.now(KST)
    only = sys.argv[1:]
    ok = 0
    for key, c in cfg.items():
        if only and key not in only:
            continue
        b = brief(key, c, now)
        if not b:
            print(key, "자료 없음 — 그대로 둠"); continue
        out = os.path.join(ROOT, "data", key, "brief.json")
        json.dump(b, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        ok += 1
        if key in ("yongin", "gangnam") or only:
            print(key, b["text"])
    print("브리핑", ok, "도시")


if __name__ == "__main__":
    main()
