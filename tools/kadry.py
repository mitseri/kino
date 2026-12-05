# Ручной отбор кадров. Запуск из пустой рабочей папки: python -I -X utf8 kadry.py queue | make N | build
# Выбор пишется в tools/kadry_picks.txt (ключ номера), build собирает kadry.json в корне сайта.
import json,re,sys,io,os,collections,urllib.request,urllib.parse,concurrent.futures as cf
from PIL import Image,ImageDraw,ImageFont
SITE="C:/Users/legio/OneDrive/Рабочий стол/приложения/Kinomatch/"
key=re.search(r'SB_KEY\s*=\s*["\']([^"\']+)',open(SITE+"app.js",encoding="utf-8").read()).group(1)
SB="https://ebswykhozbzobrypderu.supabase.co"
def jget(u,h): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={**h,"User-Agent":"Mozilla/5.0"}),timeout=40))
def tm(p,**kw): return jget(SB+"/functions/v1/kino-tmdb?"+urllib.parse.urlencode({"p":p,**kw}),{"apikey":key})
def queue():
    q=collections.OrderedDict()
    def add(kind,r):
        if r.get("id") and r.get("poster_path"): q.setdefault(f"{kind}-{r['id']}",{"t":r.get("title") or r.get("name"),"y":(r.get("release_date") or r.get("first_air_date") or "")[:4]})
    for p,kind,pages in [("/trending/all/week",None,5),("/movie/popular","movie",10),("/tv/popular","tv",5),("/movie/top_rated","movie",12),("/tv/top_rated","tv",8)]:
        for i in range(1,pages+1):
            for r in tm(p,language="ru-RU",page=i)["results"]:
                k=kind or r.get("media_type")
                if k in("movie","tv"): add(k,r)
    app=open(SITE+"app.js",encoding="utf-8").read()
    for line in app.splitlines()[955:975]:
        for m in re.finditer(r'p:"/discover/(movie|tv)",q:(\{[^}]*\})',line):
            kw=dict((x or y,z) for x,y,z in re.findall(r'(?:"([^"]+)"|(\w+)):"([^"]*)"',m[2]))
            for r in tm("/discover/"+m[1],language="ru-RU",**kw)["results"][:10]: add(m[1],r)
    json.dump(q,open("queue.json","w",encoding="utf-8"),ensure_ascii=False)
    print("queue",len(q))
def more(total):
    # дополняет очередь самыми оценёнными (3 фильма на 1 сериал), пока отобранное + очередь не дадут total
    q=json.load(open("queue.json",encoding="utf-8"))
    done=json.load(open(SITE+"kadry.json",encoding="utf-8"))
    seen=json.load(open("index.json")) if os.path.exists("index.json") else {}
    need=total-len(done)-sum(1 for k in q if k not in done and k not in seen)
    def feed(kind):
        for i in range(1,501):
            for r in tm("/discover/"+kind,language="ru-RU",sort_by="vote_count.desc",include_adult="false",page=i)["results"]:
                k=f"{kind}-{r['id']}"
                if r.get("poster_path") and k not in q and k not in done: yield k,{"t":r.get("title") or r.get("name"),"y":(r.get("release_date") or r.get("first_air_date") or "")[:4]}
    m,t=feed("movie"),feed("tv")
    for n in range(max(need,0)):
        k,v=next(t if n%4==3 else m); q[k]=v
    json.dump(q,open("queue.json","w",encoding="utf-8"),ensure_ascii=False)
    print("added",max(need,0),"queue",len(q))
def thumb(p):
    try: return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request("https://image.tmdb.org/t/p/w300"+p,headers={"User-Agent":"Mozilla/5.0"}),timeout=30).read())).convert("RGB")
    except Exception: return None
def sheet(k,m):
    kind,i=k.split("-")
    d=tm(f"/{kind}/{i}",language="ru-RU",append_to_response="images",include_image_language="null")
    b=sorted(d.get("images",{}).get("backdrops",[]),key=lambda x:(-x["vote_average"],-x["vote_count"]))
    paths=[x["file_path"] for x in b if not x.get("iso_639_1")][:15]
    if kind=="tv" and len(paths)<12:
        try:
            e=[x["still_path"] for x in tm(f"/tv/{i}/season/1")["episodes"] if x.get("still_path")]
            paths+=e[::max(1,len(e)//8)][:15-len(paths)]
        except Exception: pass
    with cf.ThreadPoolExecutor(8) as ex: ims=list(ex.map(thumb,paths))
    pairs=[(p,im) for p,im in zip(paths,ims) if im]
    rows=max(1,(len(pairs)+4)//5)
    S=Image.new("RGB",(1500,30+rows*169),(0,0,0)); D=ImageDraw.Draw(S); F=ImageFont.truetype("arial.ttf",22)
    D.text((8,3),f"{k}  {d.get('title') or d.get('name')}  | {', '.join(g['name'] for g in d.get('genres',[]))}",font=F,fill=(255,220,0))
    for n,(p,im) in enumerate(pairs):
        im.thumbnail((300,169)); x,y=(n%5)*300,30+(n//5)*169
        S.paste(im,(x+(300-im.width)//2,y+(169-im.height)//2)); D.rectangle([x,y,x+34,y+26],fill=(0,0,0)); D.text((x+5,y+2),str(n+1),font=F,fill=(0,255,120))
    S.resize((1200,S.height*4//5)).save(f"s_{k}.jpg",quality=85); return [p for p,_ in pairs]
def build():
    idx=json.load(open("index.json"))
    out=json.load(open(SITE+"kadry.json",encoding="utf-8")) if os.path.exists(SITE+"kadry.json") else {}
    for line in open(SITE+"tools/kadry_picks.txt",encoding="utf-8").read().split():
        if "-" in line: k=line
        elif k in idx: out[k]=[idx[k][int(n)-1] for n in line.split(",")]
    open(SITE+"kadry.json","w",encoding="utf-8",newline="").write(json.dumps(out,separators=(",",":")))
    print("kadry.json films",len(out))
if sys.argv[1]=="build": build()
elif sys.argv[1]=="queue": queue()
elif sys.argv[1]=="more": more(int(sys.argv[2]))
else:
    q=json.load(open("queue.json",encoding="utf-8"))
    have=json.load(open("index.json")) if os.path.exists("index.json") else {}
    done=json.load(open(SITE+"kadry.json",encoding="utf-8")) if os.path.exists(SITE+"kadry.json") else {}
    todo=[k for k in q if k not in have and k not in done][:int(sys.argv[2])]
    for k in todo:
        try: have[k]=sheet(k,q[k]); print(k,len(have[k]))
        except Exception as e: print(k,"ERR",e)
    json.dump(have,open("index.json","w"))
