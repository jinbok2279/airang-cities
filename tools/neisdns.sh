#!/bin/bash
# 나이스(open.neis.go.kr) 주소를 작업 시작 때 한 번 찾아 그 실행 동안 계속 쓴다.
# 2027-01-01~02: 나이스의 주소 안내 서버가 해외 질문에 거의 답하지 않아 학교·급식·학원이 안 받아짐. 서버 자체는 정상 응답.
# 평소 방법으로 먼저 찾고, 안 되면 KT 공개 DNS에 물음. https 인증서 확인은 그대로라 엉뚱한 서버면 연결이 안 됨.
H=open.neis.go.kr
IP=$(timeout 12 getent ahostsv4 $H | awk 'NR==1{print $1}')
for s in 168.126.63.1 168.126.63.2; do
  [ -n "$IP" ] && break
  IP=$(dig +time=5 +tries=2 +short A $H @$s 2>/dev/null | grep -E '^[0-9.]+$' | head -1); [ -n "$IP" ] && echo "KT 공개 DNS로 찾음"
done
if [ -n "$IP" ]; then echo "$IP $H" | sudo tee -a /etc/hosts; else echo "::warning::나이스 주소를 찾지 못함 — 이전 자료 유지"; fi
exit 0
