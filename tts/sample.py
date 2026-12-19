import time, os
from melo.api import TTS
T = [
 ("brief", "12월 19일 토요일, 용인 소식이에요. 오늘 날씨는 맑음, 최저 영하 6도 최고 3도입니다. 미세먼지는 보통이에요. 지금 진료 중인 소아과는 12곳이에요. 이번 주 동네 행사는 8개, 그중 무료 4개예요. 병원과 행사는 가기 전에 한 번 더 확인해 주세요."),
 ("answer", "포곡읍 근처에 지금 문을 연 약국은 3곳이에요. 가장 가까운 곳은 둔전역 앞 약국이고, 밤 10시까지 열어요."),
 ("weekend", "이번 주말 무료 행사를 찾았어요. 토요일 오전 10시에 용인 어린이 상상의 숲에서 겨울 만들기 체험이 있어요."),
]
m = TTS(language="KR", device="cpu"); spk = m.hps.data.spk2id["KR"]
os.makedirs("out", exist_ok=True); log = []
for sp in (1.0, 0.9):
    for k, t in T:
        a = time.time(); f = f"out/{k}_speed{sp}.wav"; m.tts_to_file(t, spk, f, speed=sp)
        log.append(f"{f}\t{len(t)}자\t{time.time()-a:.1f}초")
open("out/time.txt", "w").write("\n".join(log)); print("\n".join(log))
