# Created and owned by Shoukhin.
import json,re
def ident(x):
    if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",x):raise ValueError("invalid identifier")
    return x
def num(x,lo=0,hi=10**12):
    if type(x) is not int or not lo<=x<=hi:raise ValueError("invalid integer")
    return x
def rows(x,limit=1000):
    if not isinstance(x,list) or len(x)>limit:raise ValueError("invalid list")
    return x
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
import ipaddress,http.client,ssl,time,os
MAX=8*1024*1024
def endpoint(url):
    if not isinstance(url,str) or not 1<=len(url)<=1000 or any(ord(c)<=32 or ord(c)==127 for c in url) or "\\" in url:raise ValueError("invalid origin")
    p=urlsplit(url)
    if p.scheme not in ("https","http") or not p.hostname or p.username is not None or p.password is not None or p.path not in ("","/") or p.query or p.fragment:raise ValueError("root origin required")
    if p.scheme=="http" and p.hostname not in ("127.0.0.1","::1"):raise ValueError("HTTPS required off loopback")
    port=p.port if p.port is not None else 443 if p.scheme=="https" else 80
    return p.scheme,p.hostname,num(port,1,65535)
def plan(d):
    direction=d["direction"];n=num(d["bytes_per_lane"],1,MAX)
    if direction not in ("download","upload"):raise ValueError("invalid direction")
    seen=set();lanes=[]
    for x in rows(d["lanes"],4):
        i=x["id"]
        if not isinstance(i,str) or not re.fullmatch(r"[a-z][a-z0-9]{0,31}",i) or i in seen:raise ValueError("invalid lane ID")
        seen.add(i);scheme,host,port=endpoint(x["origin"]);source=x.get("source_ip")
        if source is not None:
            source=str(ipaddress.ip_address(source))
            if scheme=="http" and not ipaddress.ip_address(source).is_loopback:raise ValueError("HTTP lane must be loopback")
        lanes.append({"id":i,"scheme":scheme,"host":host,"port":port,"source":source})
    if not lanes:raise ValueError("lanes required")
    return direction,n,lanes
def run(d):
    direction,n,lanes=plan(d)
    return {"direction":direction,"lane_count":len(lanes),"bytes_per_lane":n,"maximum_payload_bytes":n*len(lanes),"lane_ids":[x["id"] for x in lanes],"executed":False}
def read_bounded(r,limit,deadline):
    chunks=[];size=0
    while size<=limit:
        if time.monotonic()>deadline:raise TimeoutError("deadline")
        b=r.read1(min(65536,limit+1-size))
        if not b:break
        size+=len(b);chunks.append(b)
    if size>limit:raise ValueError("body limit")
    return b"".join(chunks)
def one(lane,direction,n,token):
    start=time.perf_counter_ns();deadline=time.monotonic()+20
    source=(lane["source"],0) if lane["source"] else None
    conn=None
    try:
        kw={"timeout":5,"source_address":source}
        if lane["scheme"]=="https":conn=http.client.HTTPSConnection(lane["host"],lane["port"],context=ssl.create_default_context(),**kw)
        else:conn=http.client.HTTPConnection(lane["host"],lane["port"],**kw)
        headers={"X-Speedtest-Token":token,"Accept-Encoding":"identity","Connection":"close"}
        if direction=="download":conn.request("GET","/api/download?bytes="+str(n),headers=headers)
        else:conn.request("POST","/api/upload",body=os.urandom(n),headers=dict(headers,**{"Content-Type":"application/octet-stream","Content-Length":str(n)}))
        r=conn.getresponse()
        if r.status!=200 or r.getheader("Content-Encoding","identity").lower()!="identity":raise ValueError("rejected response")
        if direction=="download":
            if r.getheader("Content-Length")!=str(n) or len(read_bounded(r,n,deadline))!=n:raise ValueError("bad payload size")
        else:
            ack=json.loads(read_bounded(r,4096,deadline).decode("utf-8"))
            if not isinstance(ack,dict) or type(ack.get("received")) is not int or ack["received"]!=n:raise ValueError("bad acknowledgement")
        elapsed=max(1,time.perf_counter_ns()-start)
        return {"id":lane["id"],"ok":True,"bytes":n,"elapsed_ns":elapsed,"mbps":n*8000/elapsed}
    except (OSError,ValueError,http.client.HTTPException,UnicodeError):
        return {"id":lane["id"],"ok":False,"bytes":0,"error":"measurement_failed"}
    finally:
        if conn:conn.close()
def execute(d,env=None):
    direction,n,lanes=plan(d);env=os.environ if env is None else env;tokens={}
    for lane in lanes:
        token=env.get("SPEEDTEST_TOKEN_"+lane["id"].upper())
        if not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}",token):raise ValueError("valid lane token required")
        tokens[lane["id"]]=token
    start=time.perf_counter_ns()
    with ThreadPoolExecutor(max_workers=len(lanes)) as pool:
        tasks=[pool.submit(one,l,direction,n,tokens[l["id"]]) for l in lanes]
        results=[f.result() for f in tasks]
    elapsed=max(1,time.perf_counter_ns()-start);total=sum(r["bytes"] for r in results);success=sum(r["ok"] for r in results)
    return {"direction":direction,"executed":True,"all_success":success==len(lanes),"successful_lanes":success,"elapsed_ns":elapsed,"payload_bytes":total,"aggregate_mbps":total*8000/elapsed,"lanes":results}
