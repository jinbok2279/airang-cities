"""도서관 목록(libs.json)에 열람실 빈자리 채우기 — 용인 말고 다른 도시 (2026-12-01)

  python3 libseats.py <도시키>     output/libs.json 을 읽어, seat_sources.json 에 등록된 도서관의 rooms·status 를 채워 다시 저장

- 좌석 서버를 못 읽으면 그 도서관은 '좌석 정보 없음'(status none)으로 두고 나머지는 계속한다 (앱은 운영 정보만 보여 줌)
- 한 번 실패하면 3초 뒤 한 번 더 (좌석 서버가 가끔 늦게 답함)
- robots.txt가 막으면 읽지 않는다
"""
import json, os, sys, time
from datetime import datetime, timedelta, timezone

import seatlib

KST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))


def main(key):
    src = json.load(open(os.path.join(HERE, "seat_sources.json"), encoding="utf-8")).get(key) or []
    path = os.path.join("output", "libs.json")
    if not src or not os.path.exists(path):
        print(f"{key}: 좌석 연결 없음 (건너뜀)")
        return
    d = json.load(open(path, encoding="utf-8"))
    libs = {l["name"]: l for l in d.get("libraries") or []}
    ok = 0
    for s in src:
        l = libs.get(s["lib"])
        if not l:
            print(f"  ! 도서관 목록에 '{s['lib']}' 없음 (이름 확인 필요)")
            continue
        rooms = []
        for attempt in (1, 2):
            try:
                if not seatlib.allowed(s["url"]):
                    print(f"  ! {s['lib']}: robots.txt가 막음 — 건너뜀")
                    break
                _, rooms = seatlib.PARSERS[s["kind"]](seatlib.fetch(s["url"]))
                if rooms:
                    break
            except Exception as e:
                print(f"  - {s['lib']} {attempt}번째 실패: {type(e).__name__} {str(e)[:80]}")
            time.sleep(3)
        if rooms:
            l.update({"status": "open", "message": "", "rooms": rooms, "seat_link": s["url"]})
            ok += 1
            print(f"  ✓ {s['lib']}: " + " / ".join(f"{r['name']} {r['left']}/{r['total']}" for r in rooms))
        else:
            l.update({"status": "none", "rooms": []})
            print(f"  ✗ {s['lib']}: 좌석 못 읽음 (운영 정보만 표시)")
        time.sleep(1)
    d["seats_at"] = datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{key}: 좌석 {ok}/{len(src)}곳")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CITYKEY", ""))
