"""자동 복구 (2026-12-22) — 1시간마다.
1) 수집 작업이 실패로 끝났으면 실패한 도시(job)만 한 번 다시 실행 (같은 실행은 한 번만).
2) 오늘의 브리핑·날씨가 오늘 것이 아니면 그 작업을 다시 실행 (GitHub 예약 실행이 건너뛰어지는 일이 있음).
한 일은 logs/autofix.md 에 쌓음. 키·비밀값 없음 (GITHUB_TOKEN, 같은 저장소 안에서만)."""
import glob, json, os, urllib.request
from datetime import datetime, timezone, timedelta
REPO = os.environ.get("GITHUB_REPOSITORY", "jinbok2279/airang-cities"); TOK = os.environ["GH_TOKEN"]
KST = timezone(timedelta(hours=9)); now = datetime.now(KST); today = now.strftime("%Y-%m-%d")
WATCH = ["daily.yml", "weather.yml", "events.yml", "childcare.yml", "hospitals.yml", "brief.yml", "brief-voice.yml", "deals.yml", "extra.yml", "playgrounds.yml", "alio.yml"]
def api(path, method="GET", body=None):
    req = urllib.request.Request("https://api.github.com/" + path, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + TOK, "Accept": "application/vnd.github+json", "User-Agent": "airang-autofix"})
    with urllib.request.urlopen(req, timeout=30) as r:
        t = r.read(); return json.loads(t) if t else {}
did = []
def note(s): did.append(f"| {now:%m-%d %H:%M} | {s} |"); print(s)
recent = {}
for wf in WATCH:
    try: runs = api(f"repos/{REPO}/actions/workflows/{wf}/runs?per_page=5").get("workflow_runs", [])
    except Exception as e: print(wf, "못 읽음", e); continue
    recent[wf] = runs
    if not runs: continue
    r = runs[0]
    if r["status"] != "completed" or r["conclusion"] != "failure": continue
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00"))).total_seconds() / 3600
    if r.get("run_attempt", 1) >= 2 or age > 30: continue   # 이미 한 번 다시 돌렸거나 오래된 실패는 사람이 볼 일 (아침 점검이 알림)
    try: api(f"repos/{REPO}/actions/runs/{r['id']}/rerun-failed-jobs", "POST", {}); note(f"{wf} 실패 → 실패한 부분만 다시 실행 ({r['html_url']})")
    except Exception as e: note(f"{wf} 다시 실행 실패: {e}")
def busy(wf, hours=2):
    for r in recent.get(wf, []):
        if r["status"] != "completed": return True
        t = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        if (datetime.now(timezone.utc) - t).total_seconds() < hours * 3600: return True
    return False
def not_today(name, field="date"):
    bad = 0; tot = 0
    for f in glob.glob(f"data/*/{name}"):
        tot += 1
        try: d = json.load(open(f, encoding="utf-8")); v = str(d.get(field) or d.get("updated") or "")[:10]
        except Exception: v = ""
        bad += v != today
    return bad, tot
if now.hour * 60 + now.minute >= 6 * 60 + 30:
    b, t = not_today("brief.json")
    if b > t // 2 and not busy("brief.yml"):
        try: api(f"repos/{REPO}/actions/workflows/brief.yml/dispatches", "POST", {"ref": "main"}); note(f"오늘의 브리핑 {b}/{t}곳이 오늘 것이 아님 → 브리핑 다시 실행")
        except Exception as e: note(f"브리핑 실행 실패: {e}")
if now.hour >= 7:
    b, t = not_today("weather.json")
    if b > 5 and not busy("weather.yml"):
        try: api(f"repos/{REPO}/actions/workflows/weather.yml/dispatches", "POST", {"ref": "main"}); note(f"날씨 {b}/{t}곳이 오늘 것이 아님 → 날씨 다시 실행")
        except Exception as e: note(f"날씨 실행 실패: {e}")
if did:
    f = "logs/autofix.md"; old = open(f, encoding="utf-8").read().splitlines() if os.path.exists(f) else ["# 자동 복구 기록 (1시간마다, 최근 300줄)", "", "| 때(한국) | 한 일 |", "|---|---|"]
    lines = old[:4] + (old[4:] + did)[-300:]
    os.makedirs("logs", exist_ok=True)   # 처음이라 폴더가 없을 때
    open(f, "w", encoding="utf-8").write("\n".join(lines) + "\n")
else: print("할 일 없음 ✅")
