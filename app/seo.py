"""검색용 페이지 만들기 — 수집 자료(data/<도시>/*.json)로 네이버·구글이 읽을 수 있는 정적 HTML을 만든다.

  python3 app/seo.py --out out --data data              # 모든 도시
  python3 app/seo.py --out out --data data --city gangnam

만드는 것 (도시 폴더 안, 주소는 <도시>.songgollab.co.kr/guide/...)
  guide/index.html                 도시 안내 (주제별 링크)
  guide/academy/index.html         학원 전체 (과목·동별 개수)
  guide/academy/<과목>.html         과목별 학원 + 교습비(교육청 신고)
  guide/academy/<과목>/<동>.html    동네별 과목 학원 (예: 대치동 수학학원)
  guide/kinder.html                유치원
  guide/library.html               도서관 운영시간·휴관일
  guide/pediatrics.html            소아청소년과 진료 시간
  guide/events.html                아이와 갈 만한 행사
  guide/winter.html                학교별 겨울방학 날짜 (나이스 학사일정)
  guide/school-start.html          초등학교 입학 준비 + 초등학교 목록
  sitemap.xml, robots.txt, favicon.ico (app/cities/<도시>/favicon.ico 복사)

검색에 넣는 페이지 (2026-12-01, 구글이 비슷한 자동 페이지 수천 장을 '색인 안 함'으로 미뤄서 줄임)
  · 도시 대표 안내(guide 첫 화면·도서관·소아과·유치원·겨울방학·입학 준비)는 모두
  · 과목별·동네별 학원은 학원 MIN_ACADEMIES곳 이상이거나 seo_keep.json(구글에 노출된 적 있는 페이지)에 있을 때만
  · 나머지(행사 포함)는 페이지는 그대로 두고 noindex + 사이트맵에서 뺌 → 이용자 화면은 같음
  · 사이트맵 lastmod는 --state 파일로 내용이 바뀐 날만 바꿈
개인정보는 쓰지 않는다 (공공데이터의 기관 이름·주소·전화만).
"""
import argparse, hashlib, html, json, os, re, shutil, statistics
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "cities.json"), encoding="utf-8"))
KST = timezone(timedelta(hours=9))
STATE = {}   # 사이트맵 lastmod 기록 {주소: [내용 지문, 바뀐 날]}
E = lambda s: html.escape(str(s or ""), quote=True)

SUBJECTS = [  # 주소용 이름, 화면 이름, 학원 이름·강좌 이름에서 찾을 말
    ("math", "수학", r"수학|매스|math|산수|연산"),
    ("english", "영어", r"영어|잉글|english|어학원|리딩|파닉스"),
    ("korean", "국어·논술", r"국어|논술|독서|글쓰기"),
    ("science", "과학", r"과학|사이언스|science|물리|화학|생명"),
    ("art", "미술", r"미술|아트|art|드로잉|그림"),
    ("music", "음악·피아노", r"피아노|음악|바이올린|첼로|플룻|기타|보컬|뮤직"),
    ("coding", "코딩", r"코딩|소프트웨어|로봇|컴퓨터|프로그래밍"),
]
DAYS = ["월", "화", "수", "목", "금", "토", "일", "공휴일"]
MIN_ACADEMIES = 100   # 학원 페이지를 검색에 넣는 최소 학원 수 (낮추면 검색에 넣는 페이지가 늘어남: 80→약 913장, 60→약 1,003장)
try:
    KEEP = json.load(open(os.path.join(HERE, "seo_keep.json"), encoding="utf-8")).get("pages") or {}
except Exception:
    KEEP = {}


def indexable(key, pretty, title):
    """검색에 넣을 페이지인가 (False면 noindex + 사이트맵 제외, 페이지는 그대로)"""
    path = "/" + pretty
    if path in (KEEP.get(key) or []):
        return True
    if path.startswith("/guide/events"):
        return False                          # 행사가 없는 날은 비는 페이지
    if path.startswith("/guide/academy/"):
        m = re.search(r"([0-9][0-9,]*)곳", title)   # 제목의 학원 수 (예: '반포동 수학학원 67곳 교습비')
        return bool(m) and int(m.group(1).replace(",", "")) >= MIN_ACADEMIES
    return True


def load(data, key, name):
    p = os.path.join(data, key, name + ".json")
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def tel(t):
    t = str(t or "").strip()
    return "" if not t or re.fullmatch(r"[0-9]{2,3}-?0{3,4}-?0{4}", t) else t   # 02-0000-0000 같은 빈 번호는 숨김


def won(n):
    return f"{n:,}원" if n else ""


def page(c, key, path, title, desc, body, crumbs, index=True):
    """공통 틀: 제목·설명·주소 표준·앱으로 가기 (index=False면 검색 제외 표시)"""
    site = f"https://{key}.songgollab.co.kr"
    col = c["colors"]
    nav = " › ".join(f'<a href="{u}">{E(t)}</a>' if u else E(t) for t, u in crumbs)
    now = datetime.now(KST).strftime("%Y-%m-%d")
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<link rel="canonical" href="{site}/{path}">{'' if index else chr(10) + '<meta name="robots" content="noindex,follow">'}
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{site}/{path}"><meta property="og:image" content="{site}/icon-512.png"><meta property="og:locale" content="ko_KR">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/icon-192.png" type="image/png">
<style>
:root{{--c:{col['city']};--ink:{col['ink']};--soft:{col['soft']}}}
*{{box-sizing:border-box}}body{{margin:0;background:#F7F5F0;color:#1B2033;font:15px/1.65 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",sans-serif}}
.w{{max-width:760px;margin:0 auto;padding:18px 16px 40px}}a{{color:var(--ink)}}
.top{{display:flex;align-items:center;gap:10px;margin-bottom:6px}}.top img{{width:36px;height:36px;border-radius:10px}}.top b{{font-size:16px}}.top b span{{color:var(--c)}}
.crumb{{font-size:12.5px;color:#6B7280;margin:6px 0 4px}}.crumb a{{color:#6B7280}}
h1{{font-size:24px;line-height:1.35;margin:6px 0 6px;letter-spacing:-.4px}}h2{{font-size:18px;margin:26px 0 10px}}
.lead{{color:#4B5163;margin:0 0 14px}}.card{{background:#fff;border-radius:16px;padding:14px 16px;margin:10px 0;box-shadow:0 6px 18px -12px rgba(40,30,10,.25)}}
.app{{display:block;text-align:center;background:var(--c);color:#fff;text-decoration:none;font-weight:800;border-radius:14px;padding:13px;margin:16px 0}}
.chips{{display:flex;flex-wrap:wrap;gap:6px}}.chips a{{background:#fff;border-radius:10px;padding:6px 10px;text-decoration:none;font-size:13.5px;box-shadow:0 2px 6px rgba(0,0,0,.06)}}
table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{padding:8px 6px;border-bottom:1px solid #EEF0F4;text-align:left;vertical-align:top}}th{{color:#6B7280;font-weight:700;font-size:12.5px}}
.num{{text-align:right;white-space:nowrap}}.sub{{color:#6B7280;font-size:12.5px}}.kpi{{display:flex;gap:10px;flex-wrap:wrap}}.kpi div{{flex:1;min-width:120px;background:var(--soft);border-radius:12px;padding:10px 12px}}.kpi b{{display:block;font-size:20px;color:var(--ink)}}
footer{{margin-top:28px;font-size:12px;color:#6B7280;line-height:1.7}}
</style></head><body><div class="w">
<div class="top"><img src="/icon-192.png" alt=""><b>아이랑 <span>{E(c['name'])}</span></b></div>
<div class="crumb">{nav}</div>
{body}
<a class="app" href="/">아이랑 {E(c['name'])} 앱으로 보기 — 우리 아이 학교·급식·학원 한곳에</a>
<footer>아이랑은 공공기관이 아닌 송골랩이 만든 무료 서비스예요. 공공데이터(나이스 교육정보 개방포털, 유치원 알리미, 도서관 정보나루, 국립중앙의료원 등)를 모아 보여 드려요.
정보는 바뀔 수 있으니 방문 전 꼭 전화로 확인해 주세요. 마지막 갱신 {now}.</footer>
</div>
<script data-goatcounter="https://{key}-edu-app.goatcounter.com/count" data-goatcounter-settings='{{"no_onload":true}}' async src="https://gc.zgo.at/count.js"></script>
<script>/* 방문 집계: 검색 안내 페이지는 앱 방문과 따로 셈 (검색-페이지 = 볼 때마다, 검색-하루 = 한 기기 하루 한 번). 관리자 기기는 안 셈 */
(function(){{var L={{g:function(k){{try{{return localStorage.getItem(k)}}catch(e){{return null}}}},s:function(k,v){{try{{localStorage.setItem(k,v)}}catch(e){{}}}}}};
if(L.g("edu.admin")||/[?&]nocount=1/.test(location.search))return;
var d=new Date(Date.now()+324e5).toISOString().slice(0,10),n=0;
(function f(){{var g=window.goatcounter;if(!g||!g.count){{if(n++<20)setTimeout(f,500);return}}
g.count({{path:"검색-페이지",title:"검색-페이지",event:true}});
if(L.g("edu.gDay")!==d){{g.count({{path:"검색-하루",title:"검색-하루",event:true}});L.s("edu.gDay",d)}}}})()}})();</script>
</body></html>"""


def subject_of(a, rx):
    text = a.get("n", "") + " " + " ".join(x[0] for x in a.get("f") or [])
    return re.search(rx, text, re.I) is not None


def fees_of(a, rx):
    return [v for n, v in (a.get("f") or []) if v and 10000 <= v <= 3000000 and (re.search(rx, n, re.I) or re.search(rx, a.get("n", ""), re.I))]


def build_city(key, out, data):
    c = CFG["cities"][key]
    nm, sgg = c["name"], c.get("sgg") or (c["name"] + ("시" if c.get("sido", "경기") == "경기" else "구"))
    root = os.path.join(out, key)
    gd = os.path.join(root, "guide")
    os.makedirs(os.path.join(gd, "academy"), exist_ok=True)
    pages = []

    def write(path, title, desc, body, crumbs):
        p = os.path.join(root, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        pretty = re.sub(r"(index)?\.html$", "", path)   # Cloudflare Pages는 .html 없는 주소로 보여 줌
        idx = indexable(key, pretty, title)
        doc = page(c, key, pretty, title, desc, body, crumbs, idx)
        doc = re.sub(r'(href="/guide/[^"]*?)\.html"', r'\1"', doc)
        open(p, "w", encoding="utf-8").write(doc)
        pages.append((pretty, idx, hashlib.sha1((title + desc + body).encode("utf-8")).hexdigest()[:16]))   # 지문: 날짜 같은 매일 바뀌는 글자는 빼고 내용만

    home = ("아이랑 " + nm, "/guide/")
    aca = (load(data, key, "academies") or {}).get("academies") or []
    kin = (load(data, key, "kinder") or {}).get("kinders") or []
    libs = (load(data, key, "libs") or {}).get("libraries") or []
    hos = load(data, key, "hospitals") or {}
    ev = load(data, key, "events") or {}

    # ── 학원: 과목별 · 동별
    subj_links, sub_pages = [], []
    for slug, label, rx in SUBJECTS:
        lst = [a for a in aca if subject_of(a, rx)]
        if len(lst) < 3:
            continue
        fees = [v for a in lst for v in fees_of(a, rx)]
        med = int(statistics.median(fees)) if fees else 0
        by_dong = {}
        for a in lst:
            by_dong.setdefault(a.get("dong") or "기타", []).append(a)
        dongs = sorted(by_dong.items(), key=lambda kv: -len(kv[1]))
        subj_links.append((slug, label, len(lst)))
        rows = "".join(f"<tr><td><b>{E(a['n'])}</b><div class='sub'>{E(a.get('dong'))}{' · ' + E(tel(a.get('tel'))) if tel(a.get('tel')) else ''}</div></td>"
                       f"<td class='num'>{won(min(fees_of(a, rx)) if fees_of(a, rx) else 0)}</td></tr>"
                       for a in sorted(lst, key=lambda a: (-len(fees_of(a, rx)), a.get("dong", ""), a["n"]))[:80])
        dong_chips = "".join(f'<a href="/guide/academy/{slug}/{E(d)}.html">{E(d)} {len(v)}</a>' for d, v in dongs if d != "기타" and len(v) >= 3)
        body = f"""<h1>{E(sgg)} {E(label)}학원 {len(lst)}곳 · 교습비 비교</h1>
<p class="lead">{E(sgg)}에 등록된 {E(label)} 학원·교습소 {len(lst)}곳을 동네별로 모았어요. 교습비는 교육청에 신고된 금액이에요.</p>
<div class="kpi"><div>학원·교습소<b>{len(lst)}곳</b></div><div>교습비 신고 학원<b>{len({a['id'] for a in lst if fees_of(a, rx)})}곳</b></div>{f'<div>신고 교습비 가운데값<b>{won(med)}</b></div>' if med else ''}</div>
<h2>동네별로 보기</h2><div class="chips">{dong_chips or '<span class="sub">동네별로 나눌 만큼 많지 않아요</span>'}</div>
<h2>학원 목록</h2><div class="card"><table><tr><th>학원</th><th class="num">신고 교습비(최저)</th></tr>{rows}</table>
{'<p class="sub">목록은 80곳까지 보여 드려요. 전체는 앱에서 볼 수 있어요.</p>' if len(lst) > 80 else ''}</div>"""
        write(f"guide/academy/{slug}.html", f"{sgg} {label}학원 {len(lst)}곳 교습비 비교 | 아이랑 {nm}",
              f"{sgg} {label}학원·교습소 {len(lst)}곳의 동네별 목록과 교육청 신고 교습비" + (f"(가운데값 {won(med)})" if med else "") + "를 한눈에 비교해 보세요.",
              body, [home, ("학원", "/guide/academy/"), (label, None)])
        for d, v in dongs:
            if d == "기타" or len(v) < 3:
                continue
            f2 = [x for a in v for x in fees_of(a, rx)]
            m2 = int(statistics.median(f2)) if f2 else 0
            rows2 = "".join(f"<tr><td><b>{E(a['n'])}</b><div class='sub'>{E(a.get('a'))}<br>{E(tel(a.get('tel')))}</div></td><td class='num'>{'<br>'.join(E(n) + ' ' + won(x) for n, x in (a.get('f') or [])[:4])}</td></tr>" for a in sorted(v, key=lambda a: (not a.get('f'), a['n']))[:60])
            body2 = f"""<h1>{E(d)} {E(label)}학원 {len(v)}곳</h1>
<p class="lead">{E(sgg)} {E(d)}의 {E(label)} 학원·교습소 {len(v)}곳이에요.{f' 교육청에 신고된 교습비 가운데값은 {won(m2)}이에요.' if m2 else ''}</p>
<div class="card"><table><tr><th>학원</th><th class="num">신고 교습비</th></tr>{rows2}</table></div>
<p class="sub"><a href="/guide/academy/{slug}.html">← {E(sgg)} {E(label)}학원 전체 보기</a></p>"""
            write(f"guide/academy/{slug}/{d}.html", f"{d} {label}학원 {len(v)}곳 교습비 | 아이랑 {nm}",
                  f"{sgg} {d} {label}학원·교습소 {len(v)}곳 목록과 교육청 신고 교습비" + (f"(가운데값 {won(m2)})" if m2 else "") + ".",
                  body2, [home, ("학원", "/guide/academy/"), (label, f"/guide/academy/{slug}.html"), (d, None)])
    if aca:
        dc = {}
        for a in aca:
            dc[a.get("dong") or "기타"] = dc.get(a.get("dong") or "기타", 0) + 1
        body = f"""<h1>{E(sgg)} 학원·교습소 {len(aca):,}곳</h1>
<p class="lead">{E(sgg)}에 등록된 학원·교습소를 과목과 동네로 나눠 봤어요. 과목을 누르면 교습비도 비교할 수 있어요.</p>
<h2>과목별</h2><div class="chips">{''.join(f'<a href="/guide/academy/{s}.html">{E(l)} {n}</a>' for s, l, n in subj_links)}</div>
<h2>동네별 학원 수</h2><div class="card"><table>{''.join(f'<tr><td>{E(d)}</td><td class="num">{n:,}곳</td></tr>' for d, n in sorted(dc.items(), key=lambda kv: -kv[1])[:30])}</table></div>"""
        write("guide/academy/index.html", f"{sgg} 학원 {len(aca):,}곳 · 과목별 교습비 | 아이랑 {nm}",
              f"{sgg} 학원·교습소 {len(aca):,}곳을 수학·영어·국어 등 과목별, 동네별로 정리하고 교육청 신고 교습비를 비교해요.", body, [home, ("학원", None)])

    # ── 유치원
    if kin:
        rows = "".join(f"<tr><td><b>{E(k['n'])}</b><div class='sub'>{E(k.get('type'))} · {E(k.get('dong'))} · {E(k.get('tel'))}</div></td><td class='num'>{k.get('cap') or ''}</td><td>{E(k.get('time'))}</td></tr>" for k in sorted(kin, key=lambda k: (k.get('type', '')[:2] != '공립', k.get('dong', ''), k['n'])))
        pub = sum(1 for k in kin if (k.get("type") or "").startswith("공립"))
        write("guide/kinder.html", f"{sgg} 유치원 {len(kin)}곳 (공립 {pub}곳) 정원·운영시간 | 아이랑 {nm}",
              f"{sgg} 유치원 {len(kin)}곳(공립 {pub}곳)의 정원, 운영시간, 연락처를 동네별로 정리했어요.",
              f"""<h1>{E(sgg)} 유치원 {len(kin)}곳</h1><p class="lead">공립 {pub}곳, 사립 {len(kin) - pub}곳이에요. 유치원 알리미 자료로 정원과 운영시간을 모았어요.</p>
<div class="card"><table><tr><th>유치원</th><th class="num">정원</th><th>운영시간</th></tr>{rows}</table></div>""", [home, ("유치원", None)])

    # ── 도서관
    if libs:
        rows = "".join(f"<tr><td><b>{E(l['name'])}</b><div class='sub'>{E(l.get('addr'))}<br>{E(l.get('tel'))}</div></td><td>{E(l.get('hours'))}<div class='sub'>휴관 {E(l.get('closed'))}</div></td></tr>" for l in libs)
        write("guide/library.html", f"{sgg} 도서관 {len(libs)}곳 운영시간·휴관일 | 아이랑 {nm}",
              f"{sgg} 공공도서관·어린이도서관 {len(libs)}곳의 운영시간, 휴관일, 연락처를 한눈에 보세요.",
              f"""<h1>{E(sgg)} 도서관 {len(libs)}곳 운영시간·휴관일</h1><p class="lead">공공도서관과 어린이도서관의 운영시간과 휴관일이에요.</p>
<div class="card"><table><tr><th>도서관</th><th>운영시간</th></tr>{rows}</table></div>""", [home, ("도서관", None)])

    # ── 소아청소년과
    peds = [x for x in hos.get("clinics") or [] if "소아청소년과" in (x.get("d") or []) or "소아" in x.get("n", "")]
    if peds:
        def hrs(h):
            h = h or []
            def one(s): return f"{s[:2]}:{s[2:4]}~{s[4:6]}:{s[6:8]}" if s and len(s) == 8 else "휴진"
            return f"평일 {one(h[0] if h else '')} · 토 {one(h[5] if len(h) > 5 else '')} · 일 {one(h[6] if len(h) > 6 else '')}"
        late = [x for x in peds if any(s and len(s) == 8 and s[4:6] >= "20" for s in (x.get("h") or [])[:5])]
        sun = [x for x in peds if len(x.get("h") or []) > 6 and x["h"][6]]
        rows = "".join(f"<tr><td><b>{E(x['n'])}</b><div class='sub'>{E(x.get('a'))}</div></td><td>{hrs(x.get('h'))}</td></tr>" for x in sorted(peds, key=lambda x: (x not in late, x not in sun, x['n'])))
        write("guide/pediatrics.html", f"{sgg} 소아과 {len(peds)}곳 · 야간·일요일 진료 | 아이랑 {nm}",
              f"{sgg} 소아청소년과 {len(peds)}곳의 진료 시간. 저녁 8시 넘어 여는 곳 {len(late)}곳, 일요일에 여는 곳 {len(sun)}곳을 먼저 보여 드려요.",
              f"""<h1>{E(sgg)} 소아청소년과 {len(peds)}곳 진료 시간</h1>
<p class="lead">저녁 8시 넘어 여는 곳 {len(late)}곳, 일요일에 여는 곳 {len(sun)}곳을 위에 보여 드려요. 위급하면 바로 <b>119</b>에 전화하세요.</p>
<div class="kpi"><div>소아청소년과<b>{len(peds)}곳</b></div><div>야간(20시 이후)<b>{len(late)}곳</b></div><div>일요일 진료<b>{len(sun)}곳</b></div></div>
<div class="card"><table><tr><th>병원</th><th>진료 시간</th></tr>{rows}</table></div>""", [home, ("소아과", None)])

    # ── 행사
    today = datetime.now(KST).strftime("%Y-%m-%d")
    evs = [e for e in (ev.get("city") or []) + (ev.get("lib") or []) if (e.get("end") or e.get("start") or "9") >= today]
    if True:   # 행사가 없어도 주소는 남김 (예전엔 사라져서 404) — 검색에는 안 넣음
        rows = "".join(f"<tr><td><b>{E(e['title'])}</b><div class='sub'>{E(e.get('place') or e.get('lib'))}</div></td><td class='num'>{E(e.get('start', '')[5:].replace('-', '/'))}{' ~ ' + E(e.get('end', '')[5:].replace('-', '/')) if e.get('end') and e.get('end') != e.get('start') else ''}</td></tr>" for e in evs[:60])
        write("guide/events.html", f"{sgg} 아이와 갈 만한 곳 · 행사 {len(evs)}개 | 아이랑 {nm}",
              f"{sgg}에서 아이와 함께 갈 만한 공연·축제·체험 프로그램 {len(evs)}개를 날짜순으로 모았어요.",
              f"""<h1>{E(sgg)} 아이와 갈 만한 곳 · 행사</h1><p class="lead">{f"앞으로 열리는 아이·가족 공연, 축제, 체험 프로그램 {len(evs)}개예요." if evs else "지금은 예정된 행사가 없어요. 새 행사가 올라오면 여기에 보여 드려요."}</p>
{f'<div class="card"><table><tr><th>행사</th><th class="num">날짜</th></tr>{rows}</table></div>' if evs else ''}""", [home, ("행사", None)])

    # ── 겨울방학: 학교별 방학 시작일·졸업식 (나이스 학사일정)
    lat = load(data, key, "latest") or {}
    schs = lat.get("schools") or []
    LV = [("초등학교", "초등학교"), ("중학교", "중학교"), ("고등학교", "고등학교")]
    def first(sc, rx):
        ds = sorted(e["date"] for e in sc.get("events") or [] if re.search(rx, e.get("name", "")))
        return ds[0] if ds else ""
    def mdw(d):
        try:
            t = datetime.strptime(d, "%Y-%m-%d"); return f"{t.month}/{t.day}({'월화수목금토일'[t.weekday()]})"
        except Exception:
            return ""
    win = []
    for sc in schs:
        st = first(sc, r"^겨울방학$|^겨울 방학$")
        if not st:
            b = first(sc, r"방학식")
            st = (datetime.strptime(b, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d") if b else ""
        if st:
            win.append((sc, st, first(sc, r"졸업식"), first(sc, r"종업식")))
    if len(win) >= 3:
        win = [w for w in win if w[1][5:] >= "12-01" or w[1][5:] <= "02-28"]   # 11월 '겨울방학'은 잘못 넣은 일정이 많아 뺌
        ds = sorted(w[1] for w in win)
        from collections import Counter
        top = Counter(ds).most_common(1)[0] if ds else ("", 0)
        secs = ""
        for lv, lab in LV:
            ws = sorted([w for w in win if w[0].get("level") == lv], key=lambda w: (w[1], w[0].get("gu", ""), w[0]["name"]))
            if ws:
                secs += f"<h2>{lab} {len(ws)}곳</h2><div class='card'><table><tr><th>학교</th><th class='num'>방학 시작</th><th class='num'>졸업·종업식</th></tr>" + "".join(
                    f"<tr><td><b>{E(sc['name'])}</b><div class='sub'>{E(' '.join(x for x in (sc.get('gu'), sc.get('dong')) if x))}</div></td><td class='num'>{mdw(st)}</td><td class='num'>{mdw(gr or jo)}</td></tr>" for sc, st, gr, jo in ws) + "</table></div>"
        wev = [e for e in evs if "12-10" <= (e.get("start") or "")[5:] or (e.get("start") or "")[5:] <= "02-28"] if evs else []
        evh = ("<h2>방학에 아이와 갈 만한 곳</h2><div class='card'><table>" + "".join(f"<tr><td><b>{E(e['title'])}</b><div class='sub'>{E(e.get('place') or e.get('lib'))}</div></td><td class='num'>{E(e.get('start', '')[5:].replace('-', '/'))}</td></tr>" for e in wev[:20]) + "</table></div><p class='sub'><a href='/guide/events.html'>행사 전체 보기 →</a></p>") if wev else ""
        sp = (load(data, key, "sports") or {}).get("centers") or []
        sph = ("<h2>방학 운동 교실 (공공 체육센터)</h2><div class='card'><table>" + "".join(f"<tr><td><b>{E(x.get('name'))}</b><div class='sub'>{E(x.get('area'))} · {E(tel(x.get('tel')))}</div></td><td>{E(' · '.join((x.get('tags') or [])[:4]))}</td></tr>" for x in sp[:20]) + "</table></div>") if sp else ""
        write("guide/winter.html", f"{sgg} 겨울방학 언제? 학교별 방학 날짜·졸업식 | 아이랑 {nm}",
              f"{sgg} 초·중·고 {len(win)}곳의 겨울방학 시작일과 졸업식·종업식 날짜를 학교별로 정리했어요. 방학에 아이와 갈 만한 곳도 함께 보세요.",
              f"""<h1>{E(sgg)} 겨울방학 언제? 학교별 방학 날짜</h1>
<p class="lead">학교가 나이스(NEIS)에 올린 학사일정으로 {len(win)}개 학교의 겨울방학 시작일을 모았어요. 학교 사정으로 바뀔 수 있으니 가정통신문도 꼭 확인해 주세요.</p>
<div class="kpi"><div>일정이 나온 학교<b>{len(win)}곳</b></div><div>가장 빠른 방학<b>{mdw(ds[0])}</b></div><div>가장 많은 날<b>{mdw(top[0])} · {top[1]}곳</b></div></div><p class="sub">1월에 방학하는 학교는 일정이 올라오는 대로 매일 더해져요.</p>
{secs}{evh}{sph}<p class="sub">도서관 겨울 독서교실·방학 특강은 <a href="/guide/library.html">도서관 안내</a>에서 가까운 곳을 찾아 문의해 보세요.</p>""", [home, ("겨울방학", None)])

    # ── 초등학교 입학 준비 (해마다 같은 흐름 + 우리 동네 초등학교 목록)
    els = sorted([sc for sc in schs if sc.get("level") == "초등학교"], key=lambda sc: (sc.get("gu", ""), sc.get("dong", ""), sc["name"]))
    if els:
        yr = datetime.now(KST).year + (1 if datetime.now(KST).month >= 6 else 0)
        rows = "".join(f"<tr><td><b>{E(sc['name'])}</b><div class='sub'>{E(sc.get('address'))}</div></td><td>{E(sc.get('dong'))}</td></tr>" for sc in els)
        write("guide/school-start.html", f"{yr} {sgg} 초등학교 입학 준비 · 취학통지서·예비소집 | 아이랑 {nm}",
              f"{yr}년 3월 초등학교 입학 준비: 취학통지서, 예비소집, 예방접종 확인, 돌봄 신청 순서와 {sgg} 초등학교 {len(els)}곳 목록.",
              f"""<h1>{yr}년 {E(sgg)} 초등학교 입학 준비</h1>
<p class="lead">처음 학교 가는 아이를 위해, 부모가 챙길 일을 순서대로 정리했어요. 정확한 날짜는 해마다 조금씩 달라요. 주민센터·학교 안내를 꼭 함께 확인해 주세요.</p>
<div class="card"><table>
<tr><td><b>① 취학통지서 받기</b> <span class="sub">보통 12월</span><div class="sub">주소지 주민센터에서 받아요. 기간 안에는 정부24에서 온라인으로도 받고 낼 수 있어요. 배정된 학교가 여기에 적혀 있어요.</div></td></tr>
<tr><td><b>② 예비소집 가기</b> <span class="sub">보통 1월</span><div class="sub">배정된 학교에 아이와 함께 가요. 못 가게 되면 꼭 미리 학교에 연락하세요.</div></td></tr>
<tr><td><b>③ 예방접종 확인</b><div class="sub">입학 전에 DTaP 5차, 폴리오 4차, MMR 2차, 일본뇌염 접종을 마쳤는지 질병관리청 예방접종도우미에서 확인해요. 빠진 게 있으면 <a href="/guide/pediatrics.html">가까운 소아과</a>에서 맞혀요.</div></td></tr>
<tr><td><b>④ 돌봄·방과후 신청</b><div class="sub">초등 돌봄교실·방과후 프로그램은 입학 전후로 학교에서 신청을 받아요. 학교 안내문을 놓치지 마세요.</div></td></tr>
<tr><td><b>⑤ 받을 수 있는 혜택 확인</b><div class="sub">입학 축하금, 교복·체험비 지원 같은 혜택은 시·구마다 달라요. 아이랑 앱의 <a href="/#bene">혜택</a> 메뉴에서 우리 동네 것을 찾아보세요.</div></td></tr>
</table></div>
<h2>{E(sgg)} 초등학교 {len(els)}곳</h2><div class="card"><table><tr><th>학교</th><th>동</th></tr>{rows}</table></div>""", [home, ("초등 입학 준비", None)])

    # ── 도시 안내 (허브)
    links = [("학원·교습비", "/guide/academy/", f"{len(aca):,}곳"), ("유치원", "/guide/kinder.html", f"{len(kin)}곳"),
             ("도서관", "/guide/library.html", f"{len(libs)}곳"), ("소아과 진료 시간", "/guide/pediatrics.html", f"{len(peds)}곳"),
             ("아이와 갈 만한 곳", "/guide/events.html", f"{len(evs)}개")]
    if len(win) >= 3: links.append(("겨울방학 날짜 (학교별)", "/guide/winter.html", f"{len(win)}곳"))
    if els: links.append(("초등학교 입학 준비", "/guide/school-start.html", f"{len(els)}곳"))
    body = f"""<h1>{E(sgg)} 아이 키우는 집을 위한 동네 정보</h1>
<p class="lead">학원·교습비, 유치원, 도서관, 소아과, 아이와 갈 만한 곳을 공공데이터로 모아 매일 새로 고쳐요.</p>
<div class="card"><table>{''.join(f'<tr><td><a href="{u}"><b>{E(t)}</b></a></td><td class="num">{E(n)}</td></tr>' for t, u, n in links)}</table></div>
<h2>과목별 학원</h2><div class="chips">{''.join(f'<a href="/guide/academy/{s}.html">{E(l)}학원 {n}</a>' for s, l, n in subj_links)}</div>"""
    write("guide/index.html", f"{sgg} 학원·유치원·도서관·소아과 정보 | 아이랑 {nm}",
          f"{sgg} 학원 교습비 비교, 유치원, 도서관 운영시간, 소아과 진료 시간, 아이와 갈 만한 곳을 한곳에서 보세요.", body, [home])

    # ── 사이트맵·robots
    site = f"https://{key}.songgollab.co.kr"
    from urllib.parse import quote
    def lastmod(u, h):
        old = STATE.get(u)
        if not old or old[0] != h:
            STATE[u] = [h, today]
        return STATE[u][1]
    urls = [(site + "/", None)] + [(site + "/" + quote(p), h) for p, idx, h in pages if idx]
    open(os.path.join(root, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{E(u)}</loc>" + (f"<lastmod>{lastmod(u, h)}</lastmod>" if h else "") + "</url>\n" for u, h in urls) + "</urlset>\n")
    open(os.path.join(root, "robots.txt"), "w", encoding="utf-8").write(f"User-agent: *\nAllow: /\nSitemap: {site}/sitemap.xml\n")
    ico = os.path.join(HERE, "cities", key, "favicon.ico")   # 도시 아이콘으로 만든 것 (icon-192.png → 16·32·48)
    if os.path.exists(ico):
        shutil.copyfile(ico, os.path.join(root, "favicon.ico"))
    return len(pages), sum(1 for _, idx, _ in pages if idx)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--data", default=os.path.join(os.path.dirname(HERE), "data"))
    ap.add_argument("--city", action="append")
    ap.add_argument("--state", help="사이트맵 lastmod 기록 파일 (내용이 바뀐 날만 날짜를 바꿈). 없으면 오늘 날짜")
    a = ap.parse_args()
    if a.state and os.path.exists(a.state):
        STATE.update(json.load(open(a.state, encoding="utf-8")))
    tot = ntot = 0
    for k in a.city or list(CFG["cities"]):
        if not os.path.isdir(os.path.join(a.out, k)):
            continue
        n, ni = build_city(k, a.out, a.data); tot += n; ntot += ni
    ent = os.path.join(a.out, "entry")
    if os.path.isdir(ent):   # 입구(airang.songgollab.co.kr): 사이트맵·robots
        today = datetime.now(KST).strftime("%Y-%m-%d")
        # 사이트맵 묶음: 입구 + 모든 도시 사이트맵 (구글 '도메인' 등록이면 다른 하위 주소 사이트맵도 한 번에 받음)
        open(os.path.join(ent, "sitemap.xml"), "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            "<url><loc>https://airang.songgollab.co.kr/</loc></url>\n</urlset>\n")
        open(os.path.join(ent, "sitemap-all.xml"), "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<sitemap><loc>https://{k}.songgollab.co.kr/sitemap.xml</loc></sitemap>\n" for k in CFG["cities"])
            + "<sitemap><loc>https://airang.songgollab.co.kr/sitemap.xml</loc></sitemap>\n</sitemapindex>\n")
        open(os.path.join(ent, "robots.txt"), "w", encoding="utf-8").write("User-agent: *\nAllow: /\nSitemap: https://airang.songgollab.co.kr/sitemap.xml\n")
        if os.path.exists(os.path.join(HERE, "entry", "favicon.ico")):
            shutil.copyfile(os.path.join(HERE, "entry", "favicon.ico"), os.path.join(ent, "favicon.ico"))
    if a.state:
        json.dump(STATE, open(a.state, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"검색용 페이지 {tot}개 (검색에 넣는 페이지 {ntot}개)")
