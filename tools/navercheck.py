# 네이버 로봇(Yeti) 이름으로 우리 도시 사이트가 제대로 읽히는지 (읽기만). 로봇별 차단·깨진 사이트맵·확인 태그·noindex 점검
import json, re, urllib.request, concurrent.futures as F
UA = "Mozilla/5.0 (compatible; Yeti/1.1; +https://naver.me/spd)"
C = json.load(open("app/cities.json", encoding="utf-8")); N = json.load(open("app/naver.json", encoding="utf-8"))
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=40); return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e: return e.code, "", {}
    except Exception as e: return str(e)[:60], "", {}
def one(x):
    k, dom = x; b = "https://" + dom; bad = []
    s, h, H = get(b + "/")
    if s != 200: bad.append(f"홈 {s}")
    if re.search(r'name="robots"[^>]*noindex', h) or "noindex" in H.get("X-Robots-Tag", "") + H.get("x-robots-tag", ""): bad.append("홈 noindex")
    text = len(re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>|\s+", " ", h).strip())
    if text < 300: bad.append(f"홈 글자 {text}자")
    if k in N and N[k] not in h: bad.append("확인 태그 없음")
    s, r, _ = get(b + "/robots.txt")
    if s != 200 or "Sitemap:" not in r or re.search(r"(?m)^Disallow:\s*/\s*$", r): bad.append(f"robots {s}")
    s, m, _ = get(b + "/sitemap.xml"); L = re.findall(r"<loc>([^<]+)", m)
    if s != 200 or not L: bad.append(f"sitemap {s}")
    for u in L[1:4]:
        import urllib.parse as P
        s, p, _ = get(P.quote(u, safe=":/%"))
        if s != 200 or "noindex" in p[:4000]: bad.append(f"안내 {s} {u}")
    return k, len(L), bad
X = [(k, v["domain"]) for k, v in C["cities"].items()] + [("entry", C["entry"]["domain"])]
with F.ThreadPoolExecutor(4) as ex: R = list(ex.map(one, X))
for k, n, b in R:
    if b: print("문제", k, n, b)
print(f"네이버 점검 끝: {len(R)}곳 중 문제 {sum(1 for r in R if r[2])}곳, 사이트맵 주소 {sum(r[1] for r in R)}개, 등록 코드 {len(N)}곳")
