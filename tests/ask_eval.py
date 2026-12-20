# 검색 시험: python3 tests/ask_eval.py <빌드폴더> [도시]  → 맞힌 수/전체, 틀린 것 목록
import asyncio,re,os,sys,json
from playwright.async_api import async_playwright
ROOT=sys.argv[1]; C=sys.argv[2] if len(sys.argv)>2 else "yongin"; HOST="airang.test"; D=os.path.join(os.path.dirname(__file__),"..","data")
FN=os.environ.get("CASES","ask_cases.tsv")
cases=[l.rstrip("\n").split("\t") for l in open(os.path.join(os.path.dirname(__file__),FN),encoding="utf-8") if l.strip() and not l.startswith("#")]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(viewport={"width":390,"height":844},is_mobile=True)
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
    pg=await ctx.new_page(); await pg.goto(f"https://{HOST}/{C}/#home"); await pg.wait_for_timeout(2500)
    res=await pg.evaluate("""cs=>cs.map(([q,e])=>{let k=null;try{const h=(typeof askUnderstand==='function'?askUnderstand(q):askParse(q));k=h?h.kind:null}catch(x){k='오류:'+x.message}return [q,e,k||'없음']})""",cases)
    await b.close()
  ok=[r for r in res if r[1]==r[2]]; bad=[r for r in res if r[1]!=r[2]]
  print(f"점수 {len(ok)}/{len(res)} ({100*len(ok)//len(res)}%)")
  for q,e,k in bad: print(f"  ✗ {q}  → {k} (기대 {e})")
  json.dump(res,open("/tmp/ask_eval_last.json","w"),ensure_ascii=False)
asyncio.run(main())
