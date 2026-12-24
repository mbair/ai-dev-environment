"""Link an independently verified receipt row to a confirmed product interval.
No OCR line or fuzzy match is sufficient to construct an approved price card.
"""
from decimal import Decimal
import re,unicodedata,difflib
import engine as e

def words(value):
    clean="".join(c for c in unicodedata.normalize("NFKD",value.lower()) if not unicodedata.combining(c))
    return {w for w in re.findall("[a-z0-9]+",clean) if len(w)>=3 and not w.isdigit()}

def candidates(text,rows,store=None):
    tokens=words(text);result=[]
    for r in rows:
        if not r.get("verified") or r["kind"]!="product" or (store and store!=r["store"]):continue
        targets=words(r["name"])
        if not targets or not tokens:continue
        similarities=[max(difflib.SequenceMatcher(None,a,b).ratio() for b in tokens) for a in targets]
        score=sum(x>=.78 for x in similarities)/len(targets)
        if score>=.5:result.append({"id":r["id"],"score":round(score,3),"requiresConfirmation":True})
    return sorted(result,key=lambda r:-r["score"])[:5]

def record(p,s,revision,row_id,start,end,confirmation):
    if confirmation!="confirmed":raise ValueError("A terméket és a bizonylatsort előbb ellenőrizd.")
    r=next((x for x in s["revisions"] if x["id"]==revision and s["activeRevision"]==revision),None)
    if not r:raise ValueError("A kiválasztott változat elavult.")
    if not (0<=start<end<=round(r["duration"]*1000) and end-start>=5000):raise ValueError("Legalább öt másodpercnyi, a videón belüli termékbemutatást jelölj ki.")
    row=next((x for x in s.get("receiptRows",[]) if x["id"]==row_id),None)
    if not row or row.get("verified") is not True or row["kind"]!="product" or not row.get("evidence"):raise ValueError("Kizárólag ellenőrzött termékár használható.")
    paid,qty=Decimal(row["paid"]),Decimal(row["quantity"])
    if not paid.is_finite() or not qty.is_finite() or paid<0 or qty<=0:raise ValueError("Hibás bizonylatösszeg.")
    all_events=s.setdefault("priceEvents",[])
    current=[x for x in all_events if x["revision"]==revision and x["rowID"]!=row_id]
    if any(start<x["endMs"] and x["startMs"]<end for x in current):raise ValueError("Egy másik árkártya már szerepel ezen a jeleneten.")
    event=dict(id=e.fingerprint({"revision":revision,"row":row_id,"start":start,"end":end}),revision=revision,rowID=row_id,rowHash=e.fingerprint(row),name=row["name"],store=row["store"],startMs=start,endMs=end,unitPrice=str(paid/qty),unit=row["unit"],verified=True)
    s["priceEvents"]=[x for x in all_events if not (x["revision"]==revision and x["rowID"]==row_id)]+[event]
    for proposal in s.get("priceSuggestions",[]):
        if proposal["revision"]==revision:proposal["stale"]=True
    for proposal in s.get("brandProposals",[]):
        if proposal["revision"]==revision:proposal["stale"]=True
    s["decisions"].append(dict(kind="priceLink",event=event,time=e.now()))
    e.save(p,s);return event

def current(s,revision):
    rows={r["id"]:r for r in s.get("receiptRows",[])}
    return [dict(x,verified=x.get("verified") is True and x["rowID"] in rows and x["rowHash"]==e.fingerprint(rows[x["rowID"]])) for x in s.get("priceEvents",[]) if x["revision"]==revision]
