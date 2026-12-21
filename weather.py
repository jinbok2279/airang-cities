"""오늘 아침 체크용 날씨·미세먼지 수집기

1) 기상청_단기예보 조회서비스 (최저·최고 기온, 하늘, 비 올 확률)
2) 한국환경공단_에어코리아_대기오염정보 (오늘 미세먼지·초미세먼지 예보, 안 되면 실시간 측정값)
공공데이터포털 인증키 하나로 둘 다 쓴다 (GitHub Secret: WEATHER_KEY).
결과는 output/weather.json 으로 저장한다. 실패하면 이전 파일을 그대로 둔다.
"""

import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
KEY = os.environ.get("WEATHER_KEY", "").strip()
CITY = os.environ.get("CITY", "용인").strip()

# 시청 위치 (위도, 경도), 에어코리아 측정소 이름 후보, 예보 권역
PLACES = {
    "용인": {"lat": 37.2411, "lon": 127.1776, "stations": ["김량장동", "삼가동", "기흥", "수지", "구성동", "신갈동", "모현읍", "백암면", "고림동", "상현동", "동천동"], "region": "경기남부"},
    "성남": {"lat": 37.4200, "lon": 127.1265, "stations": ["정자동", "수내동", "운중동", "대왕판교로(백현동)", "단대동", "복정동", "상대원동", "성남대로(모란역)"], "region": "경기남부"},
    "수원": {"lat": 37.2636, "lon": 127.0286, "stations": ["인계동", "광교동", "신풍동", "고색동", "천천동", "영통동", "호매실동", "우만동"], "region": "경기남부"},
}
FCST = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
AIR_FC = "http://apis.data.go.kr/B552584/ArpltnInforInqireSvc/getMinuDustFrcstDspth"
try:
    import city as _cc0
    AIR_SIDO = _cc0.SIDO["air"]
except (ImportError, SystemExit):
    AIR_SIDO = "경기"
AIR_NOW = "http://apis.data.go.kr/B552584/ArpltnInforInqireSvc/getCtprvnRltmMesureDnsty"


def key_param():
    # 공공데이터포털 '인코딩 키'(%가 들어 있음)도, '디코딩 키'도 받아 준다
    return KEY if "%" in KEY else urllib.parse.quote(KEY, safe="")


def get_json(url, params, tries=2):
    full = url + "?serviceKey=" + key_param() + "&" + urllib.parse.urlencode(params)
    last = ""
    for i in range(tries):
        try:
            req = urllib.request.Request(full, headers={"User-Agent": "Mozilla/5.0 (edu-collector weather)"})
            with urllib.request.urlopen(req, timeout=15) as res:   # 2026-12-14: 기상청이 느린 날 30초×3번 기다리다 28분 제한에 걸려 35개 도시가 못 받음
                raw = res.read().decode("utf-8", errors="replace")
            try:
                return json.loads(raw)
            except ValueError:
                last = raw[:200].replace(KEY, "***")
        except Exception as e:
            last = str(e).replace(KEY, "***")
            if "429" in last:   # 하루 호출 한도 초과 — 다시 해도 안 됨. 기다리지 말고 바로 넘어감 (2026-12-10: 도시마다 40초씩 기다리다 35분 제한에 걸려 날씨가 통째로 저장 안 됨)
                break
        time.sleep(3 * (i + 1))
    print("  응답 오류:", last)
    return None


CACHE = os.environ.get("AIR_CACHE", "/tmp/airang-air")


def cached(name, fetch):
    """에어코리아 응답을 실행 하나 동안 도시끼리 나눠 씀. 실패(한도 초과 등)도 기억해서 다음 도시는 바로 건너뜀"""
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name + ".json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except ValueError:
            return None
    js = fetch()
    with open(p, "w", encoding="utf-8") as f:
        json.dump(js, f, ensure_ascii=False)
    return js


def items(js):
    try:
        head = js["response"]["header"]
        if str(head.get("resultCode")) not in ("00", "0"):
            print("  결과 코드:", head.get("resultCode"), head.get("resultMsg"))
            return []
        it = js["response"]["body"]["items"]
        if isinstance(it, dict):
            it = it.get("item", [])
        return it or []
    except Exception:
        return []


def to_grid(lat, lon):
    """기상청 격자(nx, ny) 변환 (기상청 공식 람베르트 투영 공식)"""
    RE, GRID, SLAT1, SLAT2, OLON, OLAT, XO, YO = 6371.00877, 5.0, 30.0, 60.0, 126.0, 38.0, 43, 136
    D = math.pi / 180.0
    re = RE / GRID
    s1, s2, olon, olat = SLAT1 * D, SLAT2 * D, OLON * D, OLAT * D
    sn = math.log(math.cos(s1) / math.cos(s2)) / math.log(math.tan(math.pi * 0.25 + s2 * 0.5) / math.tan(math.pi * 0.25 + s1 * 0.5))
    sf = math.tan(math.pi * 0.25 + s1 * 0.5) ** sn * math.cos(s1) / sn
    ro = re * sf / math.tan(math.pi * 0.25 + olat * 0.5) ** sn
    ra = re * sf / math.tan(math.pi * 0.25 + lat * D * 0.5) ** sn
    th = lon * D - olon
    th = (th + 2 * math.pi) % (2 * math.pi)
    if th > math.pi:
        th -= 2 * math.pi
    th *= sn
    return int(ra * math.sin(th) + XO + 0.5), int(ro - ra * math.cos(th) + YO + 0.5)


def latest_base(now):
    """발표 시각(02,05,08,...,23시) 중 지금 받을 수 있는 가장 최근 것 (발표 후 15분 여유)"""
    t = now - timedelta(minutes=15)
    for h in (23, 20, 17, 14, 11, 8, 5, 2):
        if t.hour >= h:
            return t.strftime("%Y%m%d"), f"{h:02d}00"
    y = t - timedelta(days=1)
    return y.strftime("%Y%m%d"), "2300"


def forecast(nx, ny, base_date, base_time):
    js = get_json(FCST, {"pageNo": 1, "numOfRows": 1000, "dataType": "JSON", "base_date": base_date, "base_time": base_time, "nx": nx, "ny": ny})
    return items(js) if js else []


SKY = {"1": ("맑음", "☀️"), "3": ("구름 많음", "⛅"), "4": ("흐림", "☁️")}
PTY = {"1": ("비", "🌧️"), "2": ("비 또는 눈", "🌨️"), "3": ("눈", "❄️"), "4": ("소나기", "🌦️")}


def summarize(today, rows_latest, rows_early):
    """오늘 낮(7~19시) 기준 하늘·비 확률, 최저·최고 기온"""
    by = {}
    for r in rows_latest + rows_early:
        if r.get("fcstDate") != today:
            continue
        by.setdefault(r["category"], {})
        by[r["category"]].setdefault(r["fcstTime"], r["fcstValue"])  # 최신 발표를 먼저 넣었으므로 최신 값이 우선
    day = lambda cat: [(t, v) for t, v in sorted(by.get(cat, {}).items()) if "0700" <= t <= "1900"]
    num = lambda v: float(str(v).replace("℃", "").strip())

    tmp = [num(v) for _, v in sorted(by.get("TMP", {}).items())]
    first = lambda cat: num(next(iter(by[cat].values()))) if by.get(cat) else None
    lo, hi = first("TMN"), first("TMX")
    if lo is None and tmp:
        lo = min(tmp)
    if hi is None and tmp:
        hi = max(tmp)
    if lo is None or hi is None:
        return None

    pops = [int(num(v)) for _, v in day("POP")]
    pty = [v for _, v in day("PTY") if str(v) != "0"]
    sky = [v for _, v in day("SKY")]
    if pty:
        code = max(set(pty), key=pty.count)
        label, icon = PTY.get(str(code), ("비", "🌧️"))
    else:
        code = max(set(sky), key=sky.count) if sky else "1"
        label, icon = SKY.get(str(code), ("맑음", "☀️"))
    return {"sky": label, "icon": icon, "lo": round(lo), "hi": round(hi), "pop": max(pops) if pops else 0}


def grade_pm10(v):
    return "좋음" if v <= 30 else "보통" if v <= 80 else "나쁨" if v <= 150 else "매우 나쁨"


def grade_pm25(v):
    return "좋음" if v <= 15 else "보통" if v <= 35 else "나쁨" if v <= 75 else "매우 나쁨"


def air_forecast(today, region):
    """오늘 미세먼지 예보 (권역별 등급). 'PM10' / 'PM25' 각각"""
    out = {}
    for code, k in (("PM10", "pm10"), ("PM25", "pm25")):
        js = cached(f"airfc-{today}-{code}", lambda: get_json(AIR_FC, {"returnType": "json", "numOfRows": 100, "pageNo": 1, "searchDate": today, "InformCode": code}))
        for it in items(js) if js else []:
            if it.get("informData") != today:
                continue
            for part in str(it.get("informGrade", "")).split(","):
                if ":" in part:
                    name, g = [x.strip() for x in part.split(":", 1)]
                    if name == region and g:
                        out[k] = g.replace("매우나쁨", "매우 나쁨")
            if k in out:
                break
    return out


def air_now(stations):
    """실시간 측정값 평균으로 등급 (예보가 없을 때)"""
    js = cached(f"airnow-{datetime.now(KST).strftime('%Y%m%d%H')}-{AIR_SIDO}", lambda: get_json(AIR_NOW, {"returnType": "json", "numOfRows": 200, "pageNo": 1, "sidoName": AIR_SIDO, "ver": "1.3"}))
    p10, p25 = [], []
    for it in items(js) if js else []:
        if it.get("stationName") not in stations:
            continue
        for arr, f in ((p10, "pm10Value"), (p25, "pm25Value")):
            try:
                arr.append(float(it.get(f)))
            except (TypeError, ValueError):
                pass
    if js and not p10 and not p25:   # 측정소 이름이 하나도 안 맞으면 경기 측정소 이름을 기록에 남겨 고칠 수 있게
        print("  측정소 이름 확인 필요. 경기 측정소:", ", ".join(sorted({it.get("stationName", "") for it in items(js)}))[:1500])
    out = {}
    if p10:
        out["pm10"] = grade_pm10(sum(p10) / len(p10))
    if p25:
        out["pm25"] = grade_pm25(sum(p25) / len(p25))
    return out


# 2026-12-21: 기상청 단기예보가 해외(GitHub) 서버에서 몇 시간씩 응답하지 않는 날이 있음 (12-20 저녁, 12-21 오후).
# 한 도시에서 기상청이 시간 초과로 실패하면 표시 파일을 남겨 이번 실행의 다음 도시들은 기상청을 기다리지 않고,
# 공개 예보 Open-Meteo(키 없음)로 오늘 최저·최고·하늘·강수확률을 만든다. 파일에 src를 남겨 어디서 왔는지 구분.
KMA_DOWN = os.path.join(os.environ.get("AIR_CACHE", "/tmp/airang-air"), "kma_down")
WMO = {0: ("맑음", "☀️"), 1: ("맑음", "☀️"), 2: ("구름 많음", "⛅"), 3: ("흐림", "☁️"), 45: ("흐림", "☁️"), 48: ("흐림", "☁️")}
def wmo_label(c):
    c = int(c)
    if c in WMO: return WMO[c]
    if 71 <= c <= 77 or c in (85, 86): return ("눈", "❄️")
    if c in (80, 81, 82): return ("소나기", "🌦️")
    if 51 <= c <= 67 or c >= 95: return ("비", "🌧️")
    return ("흐림", "☁️")
def open_meteo(lat, lon):
    u = ("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({"latitude": lat, "longitude": lon, "timezone": "Asia/Seoul", "forecast_days": 1,
         "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code", "hourly": "weather_code"}))
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang-weather/1.0"}), timeout=20) as r:
                j = json.loads(r.read().decode("utf-8"))
            d = j["daily"]; hi, lo = d["temperature_2m_max"][0], d["temperature_2m_min"][0]
            if hi is None or lo is None: return None
            hc = [c for t, c in zip(j["hourly"]["time"], j["hourly"]["weather_code"]) if c is not None and "T07" <= t[10:13] <= "T19"]
            code = max(set(hc), key=hc.count) if hc else d["weather_code"][0]   # 낮(7~19시)에 가장 많은 날씨
            if any(c >= 51 for c in hc): code = max(c for c in hc if c >= 51)   # 낮에 비·눈이 한 번이라도 있으면 그걸 보여 줌 (기상청 요약과 같은 기준)
            label, icon = wmo_label(code)
            return {"sky": label, "icon": icon, "lo": round(lo), "hi": round(hi), "pop": int(d["precipitation_probability_max"][0] or 0)}
        except Exception as e:
            print("  Open-Meteo 오류:", str(e)[:120]); time.sleep(3)
    return None


def main():
    if not KEY:
        print("WEATHER_KEY 없음: 날씨 수집 건너뜀 (GitHub Secrets에 공공데이터포털 인증키를 WEATHER_KEY로 넣어 주세요)")
        return 0
    place = PLACES.get(CITY)
    if not place:
        try:
            import city as _c
            cc = _c.CITIES.get(CITY)
            if cc: place = {"lat": cc["lat"], "lon": cc["lon"], "stations": cc["stations"], "region": cc.get("region", "경기남부" if AIR_SIDO == "경기" else AIR_SIDO)}
        except SystemExit:
            pass
    if not place:
        print("모르는 도시:", CITY)
        return 1
    now = datetime.now(KST)
    today = now.strftime("%Y%m%d")
    nx, ny = to_grid(place["lat"], place["lon"])
    print(f"{CITY} 격자 nx={nx} ny={ny}")

    bd, bt = latest_base(now)
    src = "kma"
    if os.path.exists(KMA_DOWN) or os.environ.get("WEATHER_FALLBACK") == "1":
        print("  기상청 응답 없음(이번 실행 앞 도시) → Open-Meteo로 만듦")
        w = open_meteo(place["lat"], place["lon"]); src = "open-meteo"
        if not w:
            print("날씨를 만들지 못했어요. 이전 파일을 그대로 둡니다.")
            return 0
        return finish(now, place, w, src)
    latest = forecast(nx, ny, bd, bt)
    if not latest:   # 가끔 한 구만 NO_DATA가 옴 (2026-12-07 관악) → 잠깐 쉬었다 한 번 더, 그래도 없으면 바로 앞 발표
        time.sleep(3); latest = forecast(nx, ny, bd, bt)
    if not latest:
        bd, bt = latest_base(now - timedelta(hours=3)); latest = forecast(nx, ny, bd, bt)
    print(f"  단기예보 {bd} {bt}: {len(latest)}건")
    early = []
    if not (bd == today and bt == "0200") and now.hour >= 2:
        early = forecast(nx, ny, today, "0200")  # 오늘 최저·최고 기온이 들어 있는 새벽 발표
        print(f"  단기예보 {today} 0200: {len(early)}건")
    w = summarize(today, latest, early)
    if not w:
        if not latest:   # 기상청이 아예 응답하지 않음 → 다음 도시는 기다리지 않게 표시하고, 이 도시는 Open-Meteo로
            os.makedirs(os.path.dirname(KMA_DOWN), exist_ok=True); open(KMA_DOWN, "w").close()
            w = open_meteo(place["lat"], place["lon"]); src = "open-meteo"
        if not w:
            print("날씨를 만들지 못했어요. 이전 파일을 그대로 둡니다.")
            return 0
    return finish(now, place, w, src)


def finish(now, place, w, src):
    ymd = now.strftime("%Y-%m-%d")
    if src != "kma":   # 오늘 기상청 날씨를 이미 받아 뒀으면 그게 더 정확하니 그대로 둠 (Open-Meteo는 오늘 날씨가 없을 때만)
        try:
            prev = json.load(open(os.environ.get("PREV", ""), encoding="utf-8"))
            if prev.get("date") == ymd and not prev.get("src"):
                print("  오늘 기상청 날씨가 이미 있어 그대로 둡니다 (Open-Meteo 안 씀)")
                return 0
        except (OSError, ValueError):
            pass
    air = air_forecast(ymd, place["region"])
    if not air.get("pm10"):
        air = {**air_now(place["stations"]), **air}
    print("  날씨:", w, "미세먼지:", air)

    out = {"city": CITY, "date": ymd, "updated": now.strftime("%Y-%m-%d %H:%M"), "now": w}
    if src != "kma": out["src"] = src
    if air.get("pm10") or air.get("pm25"):
        out["air"] = {"pm10": air.get("pm10", air.get("pm25")), "pm25": air.get("pm25", "")}
    os.makedirs("output", exist_ok=True)
    with open("output/weather.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("저장: output/weather.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
