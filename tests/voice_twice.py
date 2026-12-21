# 두 번 연속 음성 질문 시험: 첫 번째 인식 뒤 '끝' 신호(onend)가 안 오는 안드로이드 상황, 대답 소리가 나오는 중 다시 누르는 상황
import asyncio,re,os,sys
from playwright.async_api import async_playwright
ROOT=sys.argv[1];C="yongin";HOST="airang.test";D=os.path.join(os.path.dirname(__file__),"..","data")
FAKE="""
window.__n=0;window.__log=[];
class FakeSR{constructor(){this.id=++window.__n;}
 start(){const id=this.id,self=this;window.__log.push('start'+id);
  if(window.__busy){window.__log.push('busy'+id);setTimeout(()=>{self.onerror&&self.onerror({error:'aborted'});if(!window.__noend)self.onend&&self.onend();},30);return;}
  window.__busy=true;setTimeout(()=>self.onstart&&self.onstart(),10);if(window.__deaf&&id===2){window.__log.push('deaf'+id);return;}setTimeout(()=>self.onaudiostart&&self.onaudiostart(),20);const seq=(window.__seqs||[])[id-1]||[];let i=0;const R=[];
  const step=()=>{if(i>=seq.length){window.__busy=false;if(!(window.__noend&&id===1))setTimeout(()=>self.onend&&self.onend(),30);else window.__log.push('noend'+id);return;}
   const [t,f]=seq[i++];const r=[{transcript:t}];r.isFinal=!!f;R.push(r);self.onresult&&self.onresult({results:R.slice()});setTimeout(step,60);};
  setTimeout(step,40);}
 stop(){window.__log.push('stop'+this.id);} abort(){window.__log.push('abort'+this.id);window.__busy=false;}}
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
    ok=0
    for noend,deaf in [(False,False),(True,False),(False,True)]:
      pg=await ctx.new_page()
      await pg.goto(f"https://{HOST}/{C}/#home");await pg.wait_for_timeout(1500)
      await pg.evaluate("n=>{store('edu.micOk','1');window.__noend=n[0];window.__deaf=n[1];window.__seqs=[[['일요일',0],['일요일 약국',1]],[['이번',0],['이번 주말 행사',1]],[['이번',0],['이번 주말 행사',1]]]}",[noend,deaf])
      await pg.click("#nxMicBtn");await pg.wait_for_timeout(1500)
      h1=await pg.evaluate("nxHeard")
      await pg.goto(f"https://{HOST}/{C}/#home");await pg.wait_for_timeout(200)
      await pg.click("#nxMicBtn");await pg.wait_for_timeout(4200)
      h2=await pg.evaluate("nxHeard")
      log=await pg.evaluate("window.__log.join(' ')")
      good=h1=="일요일 약국" and h2=="이번 주말 행사"; ok+=good
      print(f"{'두번째 소리 못받음' if deaf else '끝신호 안 옴' if noend else '정상'}: 1번째='{h1}' 2번째='{h2}' {'OK' if good else 'FAIL'}  [{log}]")
      await pg.close()
    await b.close()
  print(f"결과 {ok}/3")
asyncio.run(main())
