import json,csv,io,re,urllib.request,urllib.parse
from pathlib import Path
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/"data"/"live.json";UA={"User-Agent":"Mozilla/5.0 MacroPulse/3.1"}
def get(url,timeout=30):
 r=urllib.request.Request(url,headers=UA);return urllib.request.urlopen(r,timeout=timeout).read().decode("utf-8","ignore")
def post(url,obj):
 r=urllib.request.Request(url,data=json.dumps(obj).encode(),headers={**UA,"Content-Type":"application/json"});return json.loads(urllib.request.urlopen(r,timeout=30).read())
def fred(id):
 t=get("https://fred.stlouisfed.org/graph/fredgraph.csv?id="+urllib.parse.quote(id));rows=list(csv.DictReader(io.StringIO(t)));o=[]
 for r in rows:
  v=r.get(id)
  if v not in ("",".",None):
   try:o.append((r["DATE"],float(v)))
   except:pass
 return o
def yoy(arr):
 if len(arr)<13:return None,None,[]
 d,v=arr[-1];y,m=d[:4],d[5:7];p=next((x for dd,x in reversed(arr) if dd[:4]==str(int(y)-1) and dd[5:7]==m),None)
 if p is None:return None,None,[]
 hist=[]
 for dd,x in arr[-18:]:
  yy,mm=dd[:4],dd[5:7];pp=next((z for ddd,z in arr if ddd[:4]==str(int(yy)-1) and ddd[5:7]==mm),None)
  if pp:hist.append({"date":dd,"value":round((x/pp-1)*100,2)})
 return round((v/p-1)*100,2),d,hist
def M(label,value,period,source,url,mode,cat,history=[],previous=None):
 return {"label":label,"value":value,"previous":previous,"period":period,"category":cat,"source":source,"source_url":url,"source_mode":mode,"updated_at":str(datetime.now().date()),"history":history}
def us():
 out=[];rate="—"
 try:
  p=post("https://api.bls.gov/publicAPI/v1/timeseries/data/",{"seriesid":["CUUR0000SA0","LNS14000000","CES0000000001"]});s={x["seriesID"]:x["data"] for x in p["Results"]["series"]}
  rr=[x for x in s["CUUR0000SA0"] if x["period"]!="M13"];a=rr[0];pr=next((x for x in rr if x["period"]==a["period"] and int(x["year"])==int(a["year"])-1),None)
  if pr:out.append(M("CPI YoY",round((float(a["value"])/float(pr["value"])-1)*100,2),a["year"]+"-"+a["period"][1:],"U.S. BLS","https://www.bls.gov/cpi/","官方 API","物價"))
  u=[x for x in s["LNS14000000"] if x["period"]!="M13"][0];out.append(M("失業率",float(u["value"]),u["year"]+"-"+u["period"][1:],"U.S. BLS","https://www.bls.gov/cps/","官方 API","就業"))
  n=[x for x in s["CES0000000001"] if x["period"]!="M13"];out.append(M("NFP",round(float(n[0]["value"])-float(n[1]["value"]),1),n[0]["year"]+"-"+n[0]["period"][1:],"U.S. BLS","https://www.bls.gov/ces/","官方 API","就業"))
 except Exception as e:print("BLS",e)
 for sid,label in [("PCEPI","PCE YoY"),("PCEPILFE","Core PCE YoY")]:
  try:v,d,h=yoy(fred(sid));out.append(M(label,v,d,"FRED / BEA","https://fred.stlouisfed.org/series/"+sid,"可信官方鏡像","物價",h))
  except:pass
 try:a=fred("A191RL1Q225SBEA");d,v=a[-1];out.append(M("GDP QoQ SAAR",v,d,"FRED / BEA","https://fred.stlouisfed.org/series/A191RL1Q225SBEA","可信官方鏡像","景氣",[{"date":x[0],"value":x[1]} for x in a[-12:]]))
 except:pass
 try:lo=fred("DFEDTARL")[-1][1];hi=fred("DFEDTARU")[-1][1];rate=f"{lo:.2f}–{hi:.2f}%"
 except:pass
 return {"code":"US","name":"美國","flag":"🇺🇸","policy":rate,"policy_source_url":"https://www.federalreserve.gov/monetarypolicy/openmarket.htm","source_mode":"官方 API / 官方鏡像","summary":"通膨、就業與成長由 BLS/BEA/Fed 免費資料更新。","metrics":out}
def tw():
 out=[]
 try:
  h=get("https://www.stat.gov.tw/");t=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",h))
  x=re.search(r'消費者物價指數\(CPI\)年增率漲([0-9.]+)',t)
  if x:out.append(M("CPI YoY",float(x.group(1)),"latest","行政院主計總處","https://www.stat.gov.tw/","官方發布","物價"))
  x=re.search(r'失業率為([0-9.]+)%',t)
  if x:out.append(M("失業率",float(x.group(1)),"latest","行政院主計總處","https://www.stat.gov.tw/","官方發布","就業"))
 except Exception as e:print("TW",e)
 return {"code":"TW","name":"台灣","flag":"🇹🇼","policy":"—","policy_source_url":"https://www.cbc.gov.tw/","source_mode":"官方發布","summary":"主計總處與中央銀行官方資料優先。","metrics":out}
def eu():
 out=[]
 def estat(ds,params):
  u="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"+ds+"?"+urllib.parse.urlencode({"lang":"en",**params});p=json.loads(get(u));vals=p.get("value",{});times=p["dimension"]["time"]["category"]["index"];tl=[x[0] for x in sorted(times.items(),key=lambda z:z[1])];a=[(int(k),v) for k,v in vals.items()] if isinstance(vals,dict) else list(enumerate(vals));a=[x for x in a if x[1] is not None];i,v=a[-1];return float(v),tl[i],[{"date":tl[j],"value":float(x)} for j,x in a[-12:] if j<len(tl)]
 try:v,d,h=estat("prc_hicp_manr",{"geo":"EA20","coicop":"CP00","unit":"RCH_A"});out.append(M("HICP YoY",v,d,"Eurostat","https://ec.europa.eu/eurostat/","官方 API","物價",h))
 except:pass
 try:v,d,h=estat("une_rt_m",{"geo":"EA20","sex":"T","age":"TOTAL","unit":"PC_ACT"});out.append(M("失業率",v,d,"Eurostat","https://ec.europa.eu/eurostat/","官方 API","就業",h))
 except:pass
 return {"code":"EU","name":"歐洲","flag":"🇪🇺","policy":"—","policy_source_url":"https://data.ecb.europa.eu/","source_mode":"官方 API","summary":"核心資料由 Eurostat 免費官方 API 更新。","metrics":out}
def mirror(code,name,flag,cpi,unemp,policy_url):
 out=[]
 try:v,d,h=yoy(fred(cpi));out.append(M("CPI YoY",v,d,"FRED 公開時間序列","https://fred.stlouisfed.org/series/"+cpi,"免費可信鏡像","物價",h))
 except:pass
 try:a=fred(unemp);d,v=a[-1];out.append(M("失業率",v,d,"FRED 公開時間序列","https://fred.stlouisfed.org/series/"+unemp,"免費可信鏡像","就業",[{"date":x[0],"value":x[1]} for x in a[-12:]]))
 except:pass
 return {"code":code,"name":name,"flag":flag,"policy":"—","policy_source_url":policy_url,"source_mode":"免費可信鏡像","summary":"使用免費公開時間序列，來源頁可直接驗證。","metrics":out}
def cn():
 return {"code":"CN","name":"中國","flag":"🇨🇳","policy":"—","policy_source_url":"https://www.pbc.gov.cn/en/","source_mode":"免費可信鏡像","summary":"保留官方來源；免費時間序列作備援。","metrics":[]}
def news(data):
 try:
  q='inflation OR "central bank" OR GDP OR unemployment';u="https://api.gdeltproject.org/api/v2/doc/doc?"+urllib.parse.urlencode({"query":q,"mode":"ArtList","maxrecords":20,"format":"json","sort":"HybridRel"});p=json.loads(get(u,40));data["news"]=[{"date":x.get("seendate"),"title":x.get("title"),"url":x.get("url"),"domain":x.get("domain")} for x in p.get("articles",[])[:15]]
 except Exception as e:print("news",e)
def main():
 old=json.loads(OUT.read_text(encoding="utf-8"))
 cs={}
 for c in [tw(),us(),eu(),cn(),mirror("JP","日本","🇯🇵","JPNCPIALLMINMEI","LRUNTTTTJPM156S","https://www.boj.or.jp/en/"),mirror("KR","韓國","🇰🇷","KORCPIALLMINMEI","LRUNTTTTKRM156S","https://www.bok.or.kr/eng/")]:
  cs[c["code"]]=c
 old["countries"]=cs;news(old);old["generated_at"]=datetime.now(timezone(timedelta(hours=8))).isoformat();old["status"]="ok";OUT.write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
