"""행사 포스터 사진 확인 (읽기 전용, 2026-12-26): 용인시청 문화예술 행사 상세 화면과 도서관 프로그램 화면에 포스터 그림이 있는지, robots.txt·공공누리 표시."""
import json, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (airang; +https://airang.songgollab.co.kr)"}
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read().decode("utf-8", "replace")
    except Exception as e: return "ERR " + str(e)[:100]
for host in ["https://www.yongin.go.kr", "https://lib.yongin.go.kr"]:
    print("==", host, "robots.txt:\n", get(host + "/robots.txt")[:500])
d = json.load(open("data/yongin/events.json"))
for x in (d.get("city") or [])[:3] + (d.get("lib") or [])[:2]:
    h = get(x["link"]); print("\n##", x["title"][:40], "|", x["link"][:90], "| 길이", len(h))
    print("  og:image:", re.findall(r'property="og:image"\s+content="([^"]+)"', h)[:2])
    imgs = [i for i in re.findall(r'<img[^>]+src="([^"]+)"', h) if not re.search(r"logo|icon|btn|bul|common|layout|banner|footer|header|kogl|blank", i, re.I)]
    print("  그림:", imgs[:6])
    print("  공공누리:", re.findall(r"공공누리[^<]{0,40}|제[1-4]유형", h)[:3])
