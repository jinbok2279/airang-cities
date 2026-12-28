"""도시별 앱 폴더(build.py 결과)를 사이트 하나로 묶는다: <out>/<도시>/… + _worker.js + 404.html
  python3 make_all.py <build.py 결과 폴더> <cities.json> <worker.js>
"""
import json, os, sys
out, cfg, wjs = sys.argv[1:4]
c = json.load(open(cfg, encoding="utf-8"))
hosts = {v["domain"]: k for k, v in c["cities"].items()}
hosts[c["entry"]["domain"]] = "entry"
TEST = {"alltest.songgollab.co.kr": "gangnam"}   # 시험용 주소 (실제 주소 옮기기 전 확인)
hosts.update(TEST)
missing = [k for k in hosts.values() if not os.path.isdir(os.path.join(out, k))]
assert not missing, f"앱 폴더 없음: {missing}"
nf = '<!doctype html><meta charset="utf-8"><title>없는 페이지</title><p>없는 페이지예요. <a href="/">처음으로</a></p>'
for k in hosts.values():   # 도시마다 404 (없는 파일에 첫 화면 대신 404)
    p = os.path.join(out, k, "404.html")
    if not os.path.exists(p): open(p, "w", encoding="utf-8").write(nf)
open(os.path.join(out, "404.html"), "w", encoding="utf-8").write(nf)   # 맨 위 404: 없으면 Pages가 모든 길을 첫 화면으로 돌림
# 2026-12-22: Cloudflare 무료 한도(하루 10만 번) — 모든 요청이 _worker.js를 거치면 그림 하나하나가 한 번씩 셈.
# 화면이 그림을 '/<도시>/assets/…'로 바로 부르게 바꾸고, 그 길은 _routes.json에서 빼서 정적 파일로 바로 나가게 함 (Functions 호출 안 셈).
import re
ASSET = re.compile(r"""(?<=["'`(])assets/|(?<=, )assets/|(?<=\s)assets/(?=[\w-]+\.(?:webp|png|jpg|svg)\s+\d+w)""")
n_rep = 0
for k in set(hosts.values()):
    for fn in ("index.html",):
        p = os.path.join(out, k, fn)
        if not os.path.exists(p): continue
        t = open(p, encoding="utf-8").read(); t2, n = ASSET.subn(f"/{k}/assets/", t); n_rep += n
        if n: open(p, "w", encoding="utf-8").write(t2)
# 2026-12-22: 하루 요청의 약 70%가 해외 취약점 스캐너(/.env, /.git/config, /docker-compose.yml …)였음 (10분 표본 496건 중 404 342건).
# 아이랑에 없는 이런 주소는 _worker.js를 거치지 않고 정적 404로 바로 끝나게 해서 무료 한도에서 뺌. (실제 앱 주소는 '/', '/sw.js', '/manifest.webmanifest', '/guide/…', '/api/stt')
SCAN = ["/.*", "/*.yml", "/*.yaml", "/*.php", "/*.env", "/*.map", "/*.sql", "/*.bak", "/*.ini", "/*.xml.bak", "/wp-*", "/wordpress*", "/phpmyadmin*",
        "/config.*", "/env.js", "/appsettings.json", "/openapi.json", "/swagger*", "/docker-compose*", "/package.json", "/composer.json",
        "/server-status", "/actuator*", "/vendor/*", "/cgi-bin/*", "/admin*", "/data/*", "/backup*", "/debug*", "/telescope*", "/_profiler*", "/api/v*"]
routes = {"version": 1, "include": ["/*"], "exclude": ["/*/assets/*"] + SCAN}
assert len(routes["include"]) + len(routes["exclude"]) <= 100
json.dump(routes, open(os.path.join(out, "_routes.json"), "w"))
print(f"그림 주소 바꿈 {n_rep}곳, _routes.json: /*/assets/* 는 Functions 안 거침")
src = open(wjs, encoding="utf-8").read()
assert "/*HOSTS*/{}" in src
open(os.path.join(out, "_worker.js"), "w", encoding="utf-8").write(src.replace("/*HOSTS*/{}", json.dumps(hosts, ensure_ascii=False)))
print(f"묶음: 주소 {len(hosts)}개 →", out)
