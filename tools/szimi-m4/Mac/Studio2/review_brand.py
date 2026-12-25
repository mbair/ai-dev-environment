"""Build revision-bound, non-publishable branded review proposals from real evidence.
Nothing inferred is an approved product or spoken appeal. No fabricated price cards.
"""
import re
from decimal import Decimal
import engine as e
import price_timeline as prices

FPS=60
def frame(ms):return round(ms*FPS/1000)
def millis(f):return round(f*1000/FPS)
def intersects(a,b):return a[0]<b[1] and b[0]<a[1]

def cues(text):
    result=[]
    def ms(t):
        m=re.fullmatch(r"(\d{2,}):(\d{2}):(\d{2}),(\d{3})",t)
        if not m:raise ValueError("Érvénytelen feliratidő.")
        h,mi,s,f=map(int,m.groups())
        if mi>=60 or s>=60:raise ValueError("Érvénytelen feliratidő.")
        return ((h*60+mi)*60+s)*1000+f
    for block in re.split(r"\n\s*\n",text.strip()):
        lines=block.splitlines()
        if len(lines)<3 or " --> " not in lines[1]:raise ValueError("Érvénytelen feliratblokk.")
        a,b=map(ms,lines[1].split(" --> "))
        if a>=b or (result and a<result[-1][1]):raise ValueError("Átfedő vagy hibás felirat.")
        result.append((a,b," ".join(lines[2:])))
    return result

def preroll_candidate(rows):
    """Conservative *review suggestion*, never an automatic deletion.
    Require a reasonably early greeting and independent setup cues; a product,
    price or substantive shopping discussion before it defeats the suggestion.
    """
    for i,(start,end,text) in enumerate(rows):
        if start>45000:break
        if start<5000 or not re.search(r"^\s*(?:sziasztok|szervusztok|helló mindenkinek)\b",text,re.I):continue
        earlier=rows[:i]
        technical=[(a,b,t) for a,b,t in earlier if re.search(r"\bkamera|villog|\bplay\b|szemből|mikrofon|felvétel|\bmegy\?|beállít|\brec\b",t,re.I)]
        if len(technical)<2 or any(re.search(r"\b(?:forint|ft|tesco|dm)\b|bevásárol|termék|vásárolt|akció|spórol",t,re.I) for _,_,t in earlier):return None
        cut=max(0,start-350)
        if cut<4000:return None
        return dict(endMs=cut,greeting=text,evidence=[t for _,_,t in technical[:4]])
    return None

def formatted_price(raw):
    n=Decimal(raw)
    if not n.is_finite() or n<0:raise ValueError("Hibás ár.")
    # Do not silently round a nonterminating unit price.
    if n!=n.quantize(Decimal(".01")):raise ValueError("A pontos egységár külön ellenőrzést igényel.")
    return f"{n:,.2f}".replace(","," ").replace(".",",").removesuffix(",00")+" Ft"

def plan(s,r,text):
    body=round(r["duration"]*FPS)
    if "plan" in r:
        from picture_timeline import frame_chunks
        body=sum(x[2] for x in frame_chunks(r["plan"],60))
    if not 49*FPS<=body<=79*FPS:raise ValueError("Az összetett fejlesztői előzeteshez 49–79 mp technikai változat kell.")
    rows=cues(text); current=prices.current(s,r["id"])
    live=[x for x in current if x["verified"]]
    warnings=["Ez szerkesztési javaslat, nem tartalmi jóváhagyás."]
    preroll=preroll_candidate(rows)
    if preroll:warnings.append("A köszöntés előtt kamerabeállításra utaló beszédet találtam. Nézd meg a javasolt kivágást; automatikusan nem alkalmazom.")
    if len(live)!=len(current):warnings.append("A hibás, többszörös vagy elavult árkártyákat kihagytam. Ellenőrizd a blokkot és jelöld ki újra a termékek jeleneteit.")
    if not live:warnings.append("Nincs ellenőrzött termék-jelenet kapcsolat; nem jelenik meg kitalált ár.")
    spans=[(frame(x["startMs"]),frame(x["endMs"])) for x in live]
    # Strong, complete sentence with a shopping-specific question/amount is preferred.
    # Teaser is a preview of the actual source, never invented speech or a removed part.
    teaser=[]
    for a,b,t in rows:
        n=frame(b)-frame(a)
        if not 120<=n<=480 or body+n+660>5400 or frame(b)>body:continue
        if not re.search(r"[.!?]$",t.strip()) or re.search(r"feliratkoz|iratkozz|kamera|villog|szemből|play",t,re.I):continue
        score=0
        if re.search(r"\d[\d. ]*\s*(?:ft|forint)",t,re.I):score+=4
        if re.search(r"mennyi|meglep|sikerült|spórol|akció|bevásárol",t,re.I):score+=2
        if t.strip().endswith("?"):score+=1
        if score>=4:teaser.append((score,a,b,t))
    chosen=max(teaser,key=lambda x:(x[0],-x[1]),default=None)
    intro=300
    if chosen:
        _,a,b,quote=chosen
        hook_start=frame(a);hook=frame(b)-hook_start;closing=body+intro+hook;total=closing+360
        warnings.append("Javasolt figyelemfelkeltő nyitány az eredeti beszédből: "+quote+" A teljes mondat a fő videóban is megmarad.")
        def map_frame(f):return f+intro+hook
    else:
        candidates=sorted({frame(b)+1 for a,b,t in rows if 2000<=b<=12000},key=lambda x:abs(x-240))
        safe=[f for f in candidates if f<body and not any(a<=f<=b for a,b in spans) and not any(frame(a)<f<frame(b) for a,b,t in rows)]
        if not safe:raise ValueError("Nem találtam biztonságos nyitányhatárt. Jelölj ki külön bevezetőt vagy igazítsd a feliratot.")
        hook=safe[0];hook_start=0;closing=body+intro;total=closing+360
        warnings.append("Nem találtam egyértelmű, figyelemfelkeltő bevásárlási mondatot; ellenőrizd a nyitányt.")
        def map_frame(f):return f+(intro if f>=hook else 0)
    cards=[]
    for ev,(a,b) in zip(live,spans):
        if not 0<=a<b<=body or b-a<300:raise ValueError("Érvénytelen ellenőrzött árjelenet.")
        cards.append(dict(from_=map_frame(a),duration=b-a,name=ev["name"],price=formatted_price(ev["unitPrice"]),detail=f'{ev["store"]} · / {ev["unit"]}'))
    for c in cards:c["from"]=c.pop("from_")
    blocked=[(0 if chosen else hook,hook+intro),*( (c["from"],c["from"]+c["duration"]) for c in cards )]
    # Opening card at first clear 5 seconds after intro, if available.
    opening=None
    for f in range(hook+intro, min(closing-300,hook+intro+600)+1,30):
        if not any(intersects((f,f+300),b) for b in blocked):
            stores=sorted({x["store"] for x in live})
            opening=dict(from_=f,title=["Beauty by Szimi","Bevásárlás"],slips=[["HAUL",stores[0] if stores else "Előzetes"],["STUDIO",stores[1] if len(stores)>1 else ""]])
            opening["from"]=opening.pop("from_");blocked.append((f,f+300));break
    if opening is None:warnings.append("A nyitókártyához nincs szabad öt másodperc.")
    mentions=[]
    for a,b,t in rows:
        if re.search(r"feliratkoz|iratkozz|cseng[őö]|értesítés|subscribe|kövess",t,re.I):
            f=map_frame(frame(a))
            if not mentions or f-mentions[-1]>720:mentions.append(f)
    ctas=[]
    def free(f):return f>=0 and f+360<=closing and not any(intersects((f,f+360),b) for b in blocked) and all(abs(f-c)>=720 for c in ctas)
    for m in mentions:
        options=[f for f in range(max(0,m-330),max(0,m-26)) if free(f)]
        if options:ctas.append(min(options,key=lambda f:abs(f-(m-60))))
        else:warnings.append(f"Szóbeli feliratkozási jelölt {millis(m)/1000:.1f} mp: nincs szabad hely, ellenőrizd.")
    for lo,hi in ((0,total//3),(total//3,2*total//3),(2*total//3,total)):
        if any(lo<=f<hi for f in ctas):continue
        options=[f for f in range(lo,min(hi,closing-359),15) if free(f)]
        if options:ctas.append(min(options,key=lambda f:abs(f-(lo+hi)//2)))
        else:warnings.append("A három feliratkozási hely egyikéhez kézi időzítés szükséges.")
    ctas.sort()
    if not mentions:warnings.append("Nincs kimondott feliratkozási jelölt a magyar szövegben; a helyek szerkesztési javaslatok.")
    props=dict(duration=total,bodyFrames=body,hookFrames=hook,introFrames=intro,opening=opening,prices=cards,ctas=ctas,overhead=[],closing=closing)
    if chosen:props.update(teaser=True,hookStartFrame=hook_start)
    return dict(revision=r["id"],props=props,warnings=warnings,priceCount=len(cards),ctaCount=len(ctas),hookSeconds=hook/FPS,technicalOnly=True,preroll=preroll)

def prepare(p,s,revision):
    from package_trial import active,artifacts
    r=active(s,revision);a=artifacts(p,r)
    proposal=plan(s,r,e.child(p,a["draftSubtitle"]["path"]).read_text())
    v=next(x for x in e.probe(e.child(p,a["technicalPreview"]["path"]))["streams"] if x["codec_type"]=="video")
    if v.get("avg_frame_rate")!="60/1" or int(v.get("nb_frames",0))!=proposal["props"]["bodyFrames"]:
        raise ValueError("Régi technikai előzetes: az arculathoz előbb építsd újra a pontos 60 fps idővonalat. A korábbi változat megmarad.")
    proposal["sourceHashes"]={k:a[k]["sha256"] for k in ("technicalPreview","draftSubtitle")}
    proposal["evidenceHash"]=e.fingerprint(prices.current(s,revision))
    proposal["key"]=e.fingerprint(proposal)
    existing=s.setdefault("brandProposals",[])
    active_proposal=next((x for x in reversed(existing) if x["revision"]==revision and not x.get("stale")),None)
    if not active_proposal or active_proposal["key"]!=proposal["key"]:
        for old in existing:
            if old["revision"]==revision:old["stale"]=True
        existing.append(proposal);e.save(p,s)
    return proposal
