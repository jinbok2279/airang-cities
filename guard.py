"""새로 받은 데이터 파일이 확 줄었으면 저장하지 않게 막는 검사 (2026-12-15 안정화)

공공 API가 잠깐 빈 결과나 일부만 돌려주면, 그대로 저장할 때 앱에서 학교·유치원·학원이 사라져 보인다.
쓰는 법: python3 guard.py 새파일 예전파일  → 저장해도 되면 0, 막아야 하면 1 (이유를 출력)
- JSON 이 깨졌으면 막음
- 목록 크기가 예전의 절반 아래로 줄었으면 막음 (예전이 20개 이상일 때만, 행사는 계절 따라 많이 바뀌어 30% 아래일 때만)
"""
import json, os, sys


def size(o, depth=0):
    if isinstance(o, list):
        return len(o) + (sum(size(x, depth + 1) for x in o if isinstance(x, dict)) if depth < 1 else 0)
    if isinstance(o, dict) and depth < 2:
        return sum(size(v, depth + 1) for k, v in o.items() if k not in ("src", "source", "updated_at", "updated"))
    return 0


def main(new, old):
    try:
        n = json.load(open(new, encoding="utf-8"))
    except Exception as e:
        print(f"{os.path.basename(new)}: 깨진 파일 ({str(e)[:60]})"); return 1
    if not os.path.exists(old):
        return 0
    try:
        o = json.load(open(old, encoding="utf-8"))
    except Exception:
        return 0
    a, b = size(o), size(n)
    limit = 0.3 if os.path.basename(new).startswith("events") else 0.5
    if a >= 20 and b < a * limit:
        print(f"{os.path.basename(new)}: {a} → {b} 로 확 줄어 저장 안 함 (예전 파일 유지)"); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
