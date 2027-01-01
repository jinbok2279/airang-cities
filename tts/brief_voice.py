"""아침 브리핑 음성 만들기 (2026-12-20)
data/<도시>/brief.json 의 글(이미 모은 공공 자료로 만든 것)을 무료 공개 음성 MeloTTS(MIT)로 mp3로 만든다.
- 글이 바뀌었을 때만 새로 만든다 (같은 글이면 건너뜀)
- 결과는 'voice' 가지에 한 커밋만 남겨 덮어쓴다 (저장소가 커지지 않게)
결과: <도시>/brief.mp3, <도시>/brief_voice.json {date, updated, text, hash, sec}
"""
import json, os, re, sys, hashlib, subprocess, time
from datetime import datetime, timedelta, timezone
KST = timezone(timedelta(hours=9)); WD = "월화수목금토일"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]; CITIES = sys.argv[2].split(",")
_C = json.load(open(os.path.join(ROOT, "app", "cities.json"), encoding="utf-8"))["cities"]
NAMES = {k: (v.get("short") or v.get("name") or k) for k, v in (_C.items() if isinstance(_C, dict) else [(x["key"], x) for x in _C])}

def speak(t):
    t = re.sub(r"(\d),(?=\d{3}\b)", r"\1", t)
    t = re.sub(r"(^|[^\d])-(\d+(?:\.\d)?)\s*도", r"\1영하 \2도", t)
    t = re.sub(r"(\d)\s*%", r"\1퍼센트", t)
    t = t.replace("·", ", ").replace("~", "에서 ")
    t = re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F★☆▶→]", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def text_for(key, b):
    d = datetime.strptime(b["date"], "%Y-%m-%d")
    L = [f"{d.month}월 {d.day}일 {WD[d.weekday()]}요일, {NAMES.get(key, key)} 아이랑 소식이에요."]
    for it in b.get("items", []):
        # 잘린 행사 이름(…)이 들어간 문장은 귀로 듣기 어색해서 뺌
        sents = [s for s in re.split(r"(?<=[.요])\s+", it.get("text", "")) if "…" not in s and s.strip()]
        L += sents
    L.append("병원과 행사는 가기 전에 한 번 더 확인해 주세요.")
    return speak(" ".join(L))

def main():
    from melo.api import TTS
    model = None
    for key in CITIES:
        p = os.path.join(ROOT, "data", key, "brief.json")
        if not os.path.exists(p): print(key, "브리핑 없음"); continue
        b = json.load(open(p, encoding="utf-8"))
        if b.get("date") != datetime.now(KST).strftime("%Y-%m-%d"): print(key, "오늘 브리핑 아님"); continue
        t = text_for(key, b); h = hashlib.sha1(t.encode()).hexdigest()[:12]
        od = os.path.join(OUT, key); os.makedirs(od, exist_ok=True); meta_p = os.path.join(od, "brief_voice.json")
        old = json.load(open(meta_p, encoding="utf-8")) if os.path.exists(meta_p) else {}
        if old.get("hash") == h and os.path.exists(os.path.join(od, "brief.mp3")):
            old.update(date=b["date"], updated=b.get("updated")); json.dump(old, open(meta_p, "w", encoding="utf-8"), ensure_ascii=False)   # 글은 같아도 시각은 맞춰야 앱이 틀어 줌
            print(key, "같은 글 · 건너뜀"); continue
        if model is None: model = TTS(language="KR", device="cpu"); spk = model.hps.data.spk2id["KR"]
        a = time.time(); wav = os.path.join(od, "brief.wav"); model.tts_to_file(t, spk, wav, speed=0.95)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-ac", "1", "-b:a", "48k", os.path.join(od, "brief.mp3")], check=True); os.remove(wav)
        sec = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(od, "brief.mp3")], capture_output=True, text=True).stdout or 0)
        json.dump({"date": b["date"], "updated": b.get("updated"), "text": t, "hash": h, "sec": round(sec, 1), "voice": "MeloTTS-KR (MIT)"}, open(meta_p, "w", encoding="utf-8"), ensure_ascii=False)
        print(key, f"만듦 {len(t)}자 {sec:.0f}초 ({time.time()-a:.0f}초 걸림)")
main()
