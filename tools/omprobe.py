"""Open-Meteo 예보 확인 (읽기 전용) — 기상청이 받은 오늘 값과 비교"""
import json, weather as W, city as C
for nm in ["용인", "수원", "태안", "강남", "제천"]:
    c = C.CITIES.get(nm) or W.PLACES.get(nm)
    if not c: print(nm, "좌표 없음"); continue
    key = next((k for k, v in C.CITIES.items() if v is c), nm)
    print(nm, "Open-Meteo:", W.open_meteo(c["lat"], c["lon"]))
