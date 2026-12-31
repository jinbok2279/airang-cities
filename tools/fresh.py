"""도시 자료가 며칠 안에 받은 것인지 확인 (fresh=yes면 다시 안 받음).
병원 수집은 93곳 중 한 곳만 실패해도 전체가 '실패'라 처음부터 다시 돌던 것을 막는다 (2027-01-01, 12-24부터 쉬지 않고 돌았음).
사용: python3 tools/fresh.py <도시> <일수> <파일이름...>"""
import datetime as dt, json, sys


def fresh(key, days, names, root="data"):
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=9)
    for n in names:
        try:
            t = dt.datetime.strptime(json.load(open(f"{root}/{key}/{n}.json", encoding="utf-8"))["updated"][:16], "%Y-%m-%d %H:%M")
        except Exception:
            return False
        if now - t > dt.timedelta(days=days):
            return False
    return True


if __name__ == "__main__":
    print("fresh=" + ("yes" if fresh(sys.argv[1], float(sys.argv[2]), sys.argv[3:]) else "no"))
