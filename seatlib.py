"""도서관 열람실 좌석 읽기 — 좌석 업체 프로그램별 공통 해석기 (2026-12-01)

도서관 홈페이지의 '좌석현황'은 대부분 좌석 업체 서버 화면을 그대로 보여 준다. 업체 화면 모양별로 읽는다.
  ezlib     : "○○도서관 열람실 좌석 현황" 표 (열람실명·전체·사용·잔여·이용률·대기자)  예) 성남 중앙, 인천 연수
  seatmate  : SeatMate.php 상단 막대 (열람실·전체·사용중·사용가능)                    예) 인천 주안
  gblib     : 강북구립 reading_room_info.do 표 (총수·사용·잔여, 일반석/장애인석)
결과 모양은 용인(yongin_seats.py)과 같다: rooms = [{name, total, used, left, wait}]

  python3 seatlib.py --probe        접속 시험: PROBE 목록을 한 번씩 읽어 결과만 출력 (저장 안 함)

공개 페이지만, 한 곳에 한 번씩만 읽는다. 사이트가 robots.txt로 막으면 읽지 않는다.
"""
import html, re, sys, time, urllib.request, urllib.robotparser
from urllib.parse import urlparse

UA = "Mozilla/5.0 (airang-seat-collector; +https://airang.songgollab.co.kr)"


def allowed(url):
    """robots.txt가 막으면 False. robots.txt가 없거나(404) 못 읽으면 막지 않은 것으로 본다."""
    p = urlparse(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        req = urllib.request.Request(f"{p.scheme}://{p.netloc}/robots.txt", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            if r.status != 200:
                return True
            rp.parse(r.read().decode("utf-8", "replace").splitlines())
    except Exception:
        return True
    return rp.can_fetch(UA, url)


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        cs = r.headers.get_content_charset()
    m = re.search(rb'charset=["\']?([\w-]+)', raw[:3000], re.I)
    for enc in [cs, m and m.group(1).decode(), "utf-8", "euc-kr", "cp949"]:
        if not enc:
            continue
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "replace")


def _txt(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _int(s):
    m = re.search(r"\d+", s.replace(",", ""))
    return int(m.group()) if m else 0


def parse_ezlib(t):
    title = re.search(r'class="container_title"[^>]*>\s*<td[^>]*>(.*?)</td>', t, re.S)
    rooms = []
    for row in re.findall(r'<tr class="table_row selectable"[^>]*>(.*?)</tr>', t, re.S):
        c = [_txt(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(c) >= 4 and c[0]:
            rooms.append({"name": c[0], "total": _int(c[1]), "used": _int(c[2]), "left": _int(c[3]), "wait": _int(c[5]) if len(c) > 5 else 0})
    return (_txt(title.group(1)).replace("열람실 좌석 현황", "").strip() if title else ""), rooms


def parse_seatmate(t):
    rooms = []
    pat = (r'top_sbg\.gif"[^>]*>\s*([^<]+?)\s*</td>.*?Itotal\.gif.*?<b>\s*(\d+)\s*</b>'
           r'.*?Iusing\.gif.*?<b>\s*(\d+)\s*</b>.*?Iusecan\.gif.*?<b>\s*(\d+)\s*</b>')
    for name, tot, used, left in re.findall(pat, t, re.S):
        rooms.append({"name": name.strip(), "total": int(tot), "used": int(used), "left": int(left), "wait": 0})
    w = re.search(r"현재 예약자는\s*<font[^>]*>(\d+)</font>", t)
    if w and rooms:
        rooms[0]["wait"] = int(w.group(1))
    title = re.search(r"<title>(.*?)</title>", t, re.S)
    return (_txt(title.group(1)) if title else ""), rooms


def parse_gblib(t):
    title = re.search(r"<h\d[^>]*>([^<]*좌석현황[^<]*)</h\d>", t)
    rooms = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [_txt(x) for x in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
        if len(c) == 7 and "열람실" in c[0] and all(re.fullmatch(r"\d+", x) for x in c[1:]):
            n = [int(x) for x in c[1:]]
            rooms.append({"name": c[0], "total": n[0] + n[1], "used": n[2] + n[3], "left": n[4] + n[5], "wait": 0})
    return (_txt(title.group(1)) if title else ""), rooms


PARSERS = {"ezlib": parse_ezlib, "seatmate": parse_seatmate, "gblib": parse_gblib}

# 접속 시험 목록 (도시, 도서관, 종류, 주소) — 2026-12-01 내장 브라우저로 숫자가 보이는 것을 확인한 곳 + 검색으로 찾은 곳
PROBE = [
    ("seongnam", "성남 중앙도서관", "ezlib", "http://211.253.111.152:8061/"),
    ("yeonsu", "인천교육청 연수도서관", "ezlib", "http://seat15.ice.go.kr:8081/RoomStatus.aspx"),
    ("bupyeong", "인천교육청 신트리도서관", "ezlib", "http://seat8.ice.go.kr/EZ5500/SEAT/RoomStatus.aspx"),
    ("michuhol", "인천교육청 주안도서관", "seatmate", "http://seat11.ice.go.kr/seatmate/SeatMate.php?classInfo=1"),
    ("bupyeong", "인천교육청 부평도서관", "seatmate", "http://seat10.ice.go.kr:8080/seatmate/SeatMate.php"),
    ("hwaseong", "화성 동탄복합문화센터도서관", "ezlib", "http://175.195.39.217:8088/EZ5500/SEAT/RoomStatus.aspx"),
    ("gangbuk", "강북 송중문화정보도서관", "gblib", "https://www.gblib.or.kr/songjung/reading_room_info.do"),
    ("gangbuk", "강북 청소년문화정보도서관", "gblib", "https://www.gblib.or.kr/youth/reading_room_info.do"),
]


def probe():
    ok = 0
    for city, lib, kind, url in PROBE:
        t0 = time.time()
        try:
            if not allowed(url):
                print(f"[막힘] {city} {lib} — robots.txt가 막음 ({url})")
                continue
            page = fetch(url)
            title, rooms = PARSERS[kind](page)
            if not rooms:
                print("   (받은 내용 앞부분)", re.sub(r"\s+", " ", page)[:300])
            s = " / ".join(f"{r['name']} 전체{r['total']} 잔여{r['left']}" for r in rooms)
            print(f"[{'성공' if rooms else '빈값'}] {city} {lib} ({kind}, {time.time() - t0:.1f}초) 제목='{title}' | {s or '숫자 못 찾음'}")
            ok += bool(rooms)
        except Exception as e:
            print(f"[실패] {city} {lib} ({kind}, {time.time() - t0:.1f}초) {type(e).__name__}: {str(e)[:120]}")
        time.sleep(1)
    print(f"\n성공 {ok} / {len(PROBE)}")


if __name__ == "__main__":
    if "--probe" in sys.argv:
        probe()
