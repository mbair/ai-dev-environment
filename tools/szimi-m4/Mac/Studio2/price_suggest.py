"""Local speech-to-receipt suggestions; never creates a verified price event."""
import re
import unicodedata
import uuid
from difflib import SequenceMatcher
import engine as e
import price_timeline as prices
from review_brand import cues

COMMON={"db","darab","csomag","gramm","liter","akcios","termek","friss","extra","eredeti","mini","nagy","kicsi","kesz","finom","feher","natúr","natur"}

def tokens(text):
    text="".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))
    return set(re.findall(r"[a-z0-9]+",text))

def lexical_score(name,text):
    targets={x for x in tokens(name) if len(x)>=3 and not x.isdigit() and x not in COMMON}
    found=tokens(text)
    if not targets or not found:return 0.
    weights=[]
    for target in sorted(targets):
        score=max((1. if x==target else .88 if len(target)>=4 and x.startswith(target) and len(x)-len(target)<=5 else
                   SequenceMatcher(None,target,x).ratio()*.9 if min(len(x),len(target))>=5 else 0.) for x in found)
        weights.append(score)
    # A single short generic token is not distinctive enough by itself.
    if len(targets)==1 and len(next(iter(targets)))<4:return 0.
    return round(sum(weights)/len(weights),3) if max(weights)>=.88 else 0.

def detect_stores(text,stores):
    result=[]
    spoken=tokens(text)
    for store in stores:
        ts=tokens(store)
        if ts and all(any(x==t or (len(t)>=2 and x.startswith(t) and x[len(t):] in {"ban","ben","bol","bel","nal","nel","ba","be","hoz","hez","on","os"}) for x in spoken) for t in ts):result.append(store)
    return result

def propose(s,r,text):
    rows=[x for x in s.get("receiptRows",[]) if x.get("verified") is True and x.get("kind")=="product" and x.get("evidence")]
    confirmed=[x for x in prices.current(s,r["id"]) if x["verified"]]
    linked={x["rowID"] for x in confirmed}
    stores=sorted({x["store"] for x in rows})
    duration=round(r["duration"]*1000)
    eligible=[];current_store=None;previous_store_at=-1_000_000
    for a,b,caption in cues(text):
        if b>duration:continue
        mentions=detect_stores(caption,stores)
        if len(mentions)==1:current_store=mentions[0];previous_store_at=a
        elif len(mentions)>1:current_store=None
        context=current_store if a-previous_store_at<=180000 else None
        # The current sentence can mention an earlier store; this is only evidence, never authority.
        matches=[dict(rowID=x["id"],rowHash=e.fingerprint(x),name=x["name"],store=x["store"],paid=x["paid"],quantity=x["quantity"],unit=x["unit"],score=lexical_score(x["name"],caption)) for x in rows if x["id"] not in linked]
        matches=sorted([x for x in matches if x["score"]>=.78],key=lambda x:(-x["score"],x["store"],x["rowID"]))[:5]
        if not matches:continue
        start=max(0,min(a,duration-5000));end=min(duration,max(start+5000,min(b,start+10000)))
        if end-start<5000 or any(start<x["endMs"] and x["startMs"]<end for x in confirmed):continue
        # Keep alternatives across stores even when the last utterance named a store.
        preferred=matches[0]["rowID"] if len(matches)==1 and matches[0]["score"]>=.87 and (context is None or context==matches[0]["store"]) else None
        key=e.fingerprint({"revision":r["id"],"caption":[a,b,caption],"matches":matches})
        eligible.append(dict(id=key,revision=r["id"],startMs=start,endMs=end,caption=caption,storeHint=context,matches=matches,preferred=preferred))
    # Repeated mentions of the same candidate set only need one review suggestion; strongest first.
    eligible.sort(key=lambda x:(-x["matches"][0]["score"],x["startMs"]))
    result=[];seen=set()
    for x in eligible:
        ids=tuple(sorted(m["rowID"] for m in x["matches"]))
        if ids in seen:continue
        seen.add(ids);result.append(x)
    return sorted(result[:100],key=lambda x:x["startMs"])

def prepare(p,s,revision):
    r=next((x for x in s["revisions"] if x["id"]==revision and s["activeRevision"]==revision),None)
    if not r:raise ValueError("A kiválasztott változat nem aktív.")
    artifact=next(x for x in r["artifacts"] if x["kind"]=="draftSubtitle" and x.get("verified"))
    path=e.child(p,artifact["path"])
    if e.digest(path)!=artifact["sha256"]:raise ValueError("A felirat megváltozott.")
    rows=s.get("receiptRows",[])
    key=e.fingerprint({"revision":revision,"subtitle":artifact["sha256"],"rows":rows,"events":prices.current(s,revision),"algorithm":1})
    # A previous successful job can outlive its active proposal (A → B → A).
    # Only deduplicate while this exact proposal is still available for review.
    active=next((x for x in s.get("priceSuggestions",[]) if x.get("revision")==revision
                 and x.get("key")==key and x.get("stale") is False),None)
    request=active.get("request") if active else uuid.uuid4().hex
    def run(j):
        items=propose(s,r,path.read_text())
        folder=e.child(p,f"work/price-suggestions-{j['id']}");folder.mkdir()
        report=folder/"suggestions.json";e.atomic(report,{"revision":revision,"key":key,"items":items})
        s["priceSuggestions"]=[x for x in s.get("priceSuggestions",[]) if x["revision"]!=revision]+[dict(revision=revision,key=key,request=request,items=items,stale=False)]
        j["outputs"]=[dict(path=str(report.relative_to(p)),sha256=e.digest(report))]
        e.progress(p,s,j,"Termékjavaslatok elkészültek",1,1)
        return f"{len(items)} egyeztetendő jelenet. Semmilyen ár nem lett automatikusan jóváhagyva."
    e.task(p,s,"price-suggest",{"key":key,"request":request},run)
