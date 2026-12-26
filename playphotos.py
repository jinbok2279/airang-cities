"""아이랑 놀 곳 사진 + 체험 (2026-12-26)
체험: 관광공사 장소 중 아이와 갈 만한 분류(체험마을·박물관·테마파크·동물원·천문대·수목원·휴양림·썰매장·승마 등)이고 사진이 있는 곳을
우리 도시 주소인 곳만 k="exp" 로 play.json 에 넣음 (매번 새로 만듦). 골프·낚시·사찰·향교·캠핑은 뺌.
아래는 사진 설명:: 한국관광공사 관광정보(KorService2)에 사진이 있는 장소 중 **이름이 확실히 같은 곳**만 play.json 에 사진 주소를 붙임.
- 사진은 저장하지 않고 관광공사 주소(tong.visitkorea.or.kr)로만 보여 줌. 화면에 '사진 · 한국관광공사' 출처 표시.
- 거리만 가까운 다른 장소 사진은 쓰지 않음 (예: 놀이터 옆 식당). 이름이 같고 1km 안일 때만.
- 도시마다 1번 묻기 (반경 20km, 1,000곳). 실패한 도시는 이전 사진 그대로."""
import json, math, os, re, sys, time, urllib.parse, urllib.request, city
K = os.environ.get("TOUR_KEY") or os.environ.get("WEATHER_KEY", ""); tk = K if "%" in K else urllib.parse.quote(K, safe="")
def get(u):
    for i in range(3):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=40).read().decode("utf-8", "replace"))
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    raise err
def km(a, b): r = math.pi / 180; dy = (a[0] - b[0]) * r; dx = (a[1] - b[1]) * r * math.cos(a[0] * r); return 6371 * math.hypot(dx, dy)
def norm(s):
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]|\d+호", "", s or "")
    s = re.sub(r"어린이놀이터|어린이놀이시설|실내놀이시설|놀이시설|놀이터|어린이|물놀이장|\s내\s", " ", s)
    return re.sub(r"[\s·.,\-]", "", s)
EXP = [  # (분류 코드 앞부분, 이름표, 실내?)
    ("EX01", "전통 체험", False), ("EX03", "농촌 체험마을", False), ("EX06", "체험 뮤지엄", True), ("EX07", "이색 체험", True),
    ("VE0201", "테마파크", False), ("VE0202", "관광농원·물놀이", False), ("VE0203", "동물원·아쿠아리움", True), ("VE0205", "천문대", True),
    ("VE0701", "박물관", True), ("VE0702", "기념관", True), ("VE0703", "전시·체험관", True), ("VE0705", "천문대", True),   # 미술관(VE0706)은 서울에서 작은 갤러리가 대부분이라 뺌
    ("VE1203", "어린이 문화공간", True), ("VE0303", "어린이 교통공원", False),
    ("NA0405", "생태공원", False), ("NA0406", "자연휴양림", False), ("NA0407", "수목원·정원", False),
    ("LS0110", "썰매장", False), ("LS0107", "승마장", False)]
def exp_of(t):
    code = t.get("lclsSystm3") or ""
    for pre, lab, ins in EXP:
        if code.startswith(pre): return lab, ins
    return None
def addr_parts(addr, c):
    a = c["area"]
    if not re.search(r"(?<![가-힣])" + re.escape(a), addr or ""): return None
    tail = (addr or "").split(a, 1)[-1]
    g = ""
    m = re.match(r"\s*(\S+구)\b", tail)
    if m and m.group(1) in (c.get("gus") or []): g = m.group(1)
    m = re.search(r"(\S+(?:동|읍|면))(?:\s|\d|$)", tail)
    return g, (m.group(1) if m else "")
INFO = {"yongin"}   # 사진 수집 때 같이 소개를 받는 도시 (나머지 도시는 playinfo-all 이 매일 조금씩)
BUDGET = [int(os.environ.get("INFO_MAX", "10000"))]   # 한 번 실행에 관광공사에 묻는 최대 횟수 (하루 한도 1,000건을 행사 수집과 나눠 씀)
def clean(h): return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (h or "").replace("<br>", " "))).replace("&nbsp;", " ").replace("&amp;", "&").strip()
def info(d, items):
    p = f"data/{d}/playinfo.json"
    try: C = json.load(open(p, encoding="utf-8"))
    except Exception: C = {}
    now = time.strftime("%Y-%m-%d"); old = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 60 * 86400)); asked = 0
    for x in items:
        cid = x.get("cid")
        if not cid or (cid in C and C[cid].get("at", "") > old and C[cid].get("v") == 2): continue
        if asked >= 300 or BUDGET[0] <= 0: break
        u = f"https://apis.data.go.kr/B551011/KorService2/detailCommon2?serviceKey={tk}&MobileOS=ETC&MobileApp=Airang&_type=json&contentId={cid}"
        asked += 1; BUDGET[0] -= 2
        try:
            it = ((get(u)["response"]["body"].get("items") or {}).get("item") or [{}])[0]
        except Exception as e:
            print("  소개 실패", cid, str(e).replace(K, "***")[:80]); continue
        hp = re.search(r'(https?://[^"\'<> ]+)', it.get("homepage") or "")
        ov = clean(it.get("overview"))
        R = {"o": ov[:700] + ("…" if len(ov) > 700 else ""), **({"h": hp.group(1)} if hp else {}), **({"t": clean(it["tel"])[:40]} if (it.get("tel") or "").strip() else {}), "at": now}
        ct = x.get("ct") or it.get("contenttypeid") or ""
        if ct:   # 이용시간·쉬는 날·요금·문의 (분류마다 칸 이름이 달라 앞부분으로 찾음)
            try:
                J = ((get(f"https://apis.data.go.kr/B551011/KorService2/detailIntro2?serviceKey={tk}&MobileOS=ETC&MobileApp=Airang&_type=json&contentId={cid}&contentTypeId={ct}")["response"]["body"].get("items") or {}).get("item") or [{}])[0]
                pick = lambda pre, bad="": next((clean(v) for k, v in J.items() if k.startswith(pre) and (not bad or bad not in k) and clean(v)), "")
                for key, pre, bad in (("u", "usetime", ""), ("r", "restdate", ""), ("f", "usefee", ""), ("p", "parking", "fee"), ("t", "infocenter", "")):
                    v = pick(pre, bad)
                    if v and not (key == "t" and R.get("t")): R[key] = v[:160]
            except Exception as e:
                print("  이용정보 실패", cid, str(e).replace(K, "***")[:80])
        R["v"] = 2; C[cid] = R
        time.sleep(0.2)
    with open(p, "w", encoding="utf-8") as f: json.dump(C, f, ensure_ascii=False, separators=(",", ":"))
    print(f"  {d} 소개 {len(C)}곳 (이번에 {asked}곳 물음 · 이용시간 {sum(1 for v in C.values() if v.get("u"))}곳)")
def info_all():   # 2026-12-26: 93곳 체험 장소 소개를 매일 조금씩 (play.json 은 안 건드림)
    for nm, c in city.CITIES.items():
        p = f"data/{c['domain']}/play.json"
        if BUDGET[0] <= 0: break
        if not os.path.exists(p): continue
        info(c["domain"], [x for x in json.load(open(p, encoding="utf-8")).get("items") or [] if x.get("cid")])
def main():
    if sys.argv[1:] == ["--info-all"]: return info_all()
    only = sys.argv[1:]; done = 0; total = 0
    for nm, c in city.CITIES.items():
        d = c["domain"]
        if only and d not in only: continue
        p = f"data/{d}/play.json"
        if not os.path.exists(p): continue
        P = json.load(open(p, encoding="utf-8")); its = P.get("items") or []
        pts = [(x["y"], x["x"]) for x in its if x.get("y")]
        if not pts and c.get("lat"): pts = [(c["lat"], c["lon"])]   # 놀이시설 자료가 없는 도시(강화 등)는 도시 중심으로 체험만
        if not pts: continue
        cy, cx = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
        u = f"https://apis.data.go.kr/B551011/KorService2/locationBasedList2?serviceKey={tk}&MobileOS=ETC&MobileApp=Airang&_type=json&numOfRows=1000&pageNo=1&mapX={cx}&mapY={cy}&radius=20000&arrange=E"
        try:
            b = get(u)["response"]["body"]; T = [t for t in (((b.get("items") or {}) or {}).get("item") or []) if t.get("firstimage", "").startswith("http")]
        except Exception as e:
            print(nm, "관광공사 실패 (이전 사진 유지):", str(e).replace(K, "***")[:120]); continue
        its = [x for x in its if x.get("k") != "exp"]   # 체험은 매번 새로
        E = []
        for t in T:
            e = exp_of(t); ap = addr_parts(t.get("addr1", ""), c) if e else None
            if not e or ap is None or not t.get("mapy"): continue
            if re.search(r"갤러리|페어|박람회|엑스포|20\d\d|팝업|카페|웨딩", t["title"]): continue   # 기간 행사·상업 전시는 뺌
            if re.search(r"술|양조|와인|와이너리|막걸리|맥주|브루어리|증류|여객선|터미널|문화재단|YTN|방송국|마음센터|광흥당|요리연구소|체육문화센터", t["title"]): continue   # 2026-12-26: 아이와 상관없는 곳(술·방송국·사당 등)
            E.append({"n": t["title"], "k": "exp", "s": e[0], "i": e[1], "g": ap[0], "d": ap[1], "a": t.get("addr1", ""), "x": round(float(t["mapx"]), 6), "y": round(float(t["mapy"]), 6),
                      "img": t["firstimage"].replace("http://", "https://"), "imgT": t["title"], "c": 1,
                      **({"cid": str(t["contentid"]), "ct": str(t.get("contenttypeid") or "")} if t.get("contentid") else {}), **({"tel": t["tel"][:40]} if (t.get("tel") or "").strip() else {})})
        T = [(norm(t["title"]), (float(t["mapy"]), float(t["mapx"])), t) for t in T if t.get("mapy")]
        n = 0
        for x in its:
            x.pop("img", None); x.pop("imgT", None); x.pop("cid", None)
            if not x.get("y"): continue
            nx = norm(x["n"])
            if len(nx) < 3: continue
            best = None
            for nt, pos, t in T:
                if len(nt) >= 3 and (nx == nt or (nx in nt and len(nx) >= 4) or (nt in nx and len(nt) >= 4)):
                    dd = km((x["y"], x["x"]), pos)
                    if dd < 1 and (not best or dd < best[0]): best = (dd, t)
            if best:
                x["img"] = best[1]["firstimage"].replace("http://", "https://"); x["imgT"] = best[1]["title"]; n += 1
                if best[1].get("contentid"): x["cid"] = str(best[1]["contentid"])
        E.sort(key=lambda x: (x["g"], x["n"]))
        P["items"] = E + its
        P["imgSrc"] = "한국관광공사 관광정보 (공공누리)"
        with open(p, "w", encoding="utf-8") as f: json.dump(P, f, ensure_ascii=False, separators=(",", ":"))
        if d in INFO: info(d, E + its)
        done += 1; total += n
        print(f"{nm}: 체험 {len(E)}곳 · 놀 곳 사진 {n}곳 / {len(its)}곳", [x["n"] for x in E][:4], [f'{x["n"]}↔{x["imgT"]}' for x in its if x.get("img")][:3])
        time.sleep(0.5)
    print(f"끝: {done}개 도시, 사진 {total}곳")
if __name__ == "__main__": main()
