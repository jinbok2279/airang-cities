"""공공데이터포털 연결 진단 (읽기 전용, 키 없이)"""
import socket, time, urllib.request, ssl
for h in ["apis.data.go.kr", "www.data.go.kr", "open.neis.go.kr", "openapi.seoul.go.kr"]:
    try: print(h, "DNS", socket.gethostbyname_ex(h)[2])
    except Exception as e: print(h, "DNS 오류", e)
for u in ["https://apis.data.go.kr/", "http://apis.data.go.kr/", "https://www.data.go.kr/", "https://open.neis.go.kr/hub/schoolInfo?Type=json&pSize=1"]:
    t = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "airang/1.0"}), timeout=20); print(u, "응답", r.status, f"{time.time()-t:.1f}s")
    except urllib.error.HTTPError as e: print(u, "HTTP", e.code, f"{time.time()-t:.1f}s")
    except Exception as e: print(u, "실패", str(e)[:80], f"{time.time()-t:.1f}s")
for port in (443, 80):
    t = time.time()
    try: socket.create_connection(("apis.data.go.kr", port), timeout=10).close(); print("TCP", port, "연결됨", f"{time.time()-t:.1f}s")
    except Exception as e: print("TCP", port, "실패", e, f"{time.time()-t:.1f}s")
