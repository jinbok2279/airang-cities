import os,json,urllib.request,urllib.parse
K=os.environ["NEIS_KEY"]
for z in ["청주시","청주시 상당구","청주시상당구","상당구","흥덕구","청주시 흥덕구","청원구","서원구"]:
    u="https://open.neis.go.kr/hub/acaInsTiInfo?"+urllib.parse.urlencode({"KEY":K,"Type":"json","pIndex":1,"pSize":3,"ATPT_OFCDC_SC_CODE":"M10","ADMST_ZONE_NM":z})
    j=json.load(urllib.request.urlopen(u,timeout=60))
    t=j.get("acaInsTiInfo",[{"head":[{"list_total_count":0}]}])[0]["head"][0]["list_total_count"]
    print(z,t)
u="https://open.neis.go.kr/hub/acaInsTiInfo?"+urllib.parse.urlencode({"KEY":K,"Type":"json","pIndex":1,"pSize":1000,"ATPT_OFCDC_SC_CODE":"M10"})
j=json.load(urllib.request.urlopen(u,timeout=60)); import collections
print(collections.Counter(r["ADMST_ZONE_NM"] for r in j["acaInsTiInfo"][1]["row"]).most_common(20))
