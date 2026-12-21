# 안드로이드 크롬처럼 중간 결과가 누적·중복되는 가짜 음성 인식으로 nxMic 흐름을 시험
import asyncio,re,os,sys,json
from playwright.async_api import async_playwright
ROOT=sys.argv[1];C="yongin";HOST="airang.test";D="/home/claude/airang-cities/data"
FAKE="""
window.__sim=null;
class FakeSR{constructor(){this.lang='';window.__sim=this;}
 start(){const seq=window.__seq||[];let i=0;const R=[];const self=this;
  const step=()=>{if(i>=seq.length){setTimeout(()=>self.onend&&self.onend(),50);return;}
   const [txt,fin,alts]=seq[i++];const r=[{transcript:txt,confidence:.9}].concat((alts||[]).map(a=>({transcript:a,confidence:.5})));r.isFinal=!!fin;
   if(window.__mode==='android'){R.push(r);} else {if(R.length&&!R[R.length-1].isFinal)R[R.length-1]=r;else R.push(r);}
   self.onresult&&self.onresult({results:R.slice(),resultIndex:R.length-1});setTimeout(step,80);};
  setTimeout(step,50);}
 stop(){this.onend&&this.onend();}}
window.SpeechRecognition=FakeSR;window.webkitSpeechRecognition=FakeSR;
"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(viewport={"width":390,"height":844},is_mobile=True)
    await ctx.add_init_script(FAKE)
    async def site(r):
        path=r.request.url.split(HOST+"/")[1].split("?")[0].split("#")[0]
        f=os.path.join(ROOT,path if not path.endswith("/") else path+"index.html")
        await (r.fulfill(path=f) if os.path.isfile(f) else r.fulfill(status=404,body=""))
    async def data(r):
        f=os.path.join(D,C,r.request.url.split("/")[-1].split("?")[0])
        await (r.fulfill(path=f,content_type="application/json") if os.path.exists(f) else r.fulfill(status=404,body=""))
    await ctx.route(re.compile(r"https://airang\.test/.*"),site)
    await ctx.route(re.compile(r"raw\.githubusercontent\.com/.*"),data)
    await ctx.route(re.compile(r"^(?!https://airang\.test)(?!.*raw\.githubusercontent).*"),lambda r: r.abort())
    pg=await ctx.new_page()
    cases=[("android","지금 문 연 소아과",[["지금",0],["지금 문",0],["지금 문 연",0],["지금 문 연 소아과",1,["지금 문연 소아과"]]]),
           ("android","일요일 약국",[["일요일",0],["일요일 약국",1]]),
           ("android","이번 주말 행사",[["이번",0],["이번 주말",0],["이번 주말 행사",1,["이번 주말 행사요"]]]),
           ("desktop","애가 열이 나요",[["애가",0],["애가 열이",0],["애가 열이 나요",1]])]
    for mode,want,seq in cases:
      await pg.goto(f"https://{HOST}/{C}/#home");await pg.wait_for_timeout(1500)
      await pg.evaluate("([m,s])=>{window.__mode=m;window.__seq=s;try{localStorage.setItem('edu.micOk','1')}catch(e){}}",[mode,seq])
      await pg.evaluate("()=>{store&&store('edu.micOk','1')}")
      await pg.evaluate("()=>nxMic()");await pg.wait_for_timeout(1800)
      heard=await pg.evaluate("typeof nxHeard!=='undefined'?nxHeard:''")
      ans=await pg.evaluate("(document.getElementById('nxAns')||{}).innerText||''")
      print(f"[{mode}] 말한 것: {want}\n   알아들은 것: {heard}\n   이동: {await pg.evaluate('location.hash')}  대답: {ans.replace(chr(10),' ')[:90]}")
    await b.close()
asyncio.run(main())
