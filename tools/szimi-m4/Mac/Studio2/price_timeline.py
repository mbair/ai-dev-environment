"""Link an independently verified receipt row to a confirmed product interval.
No OCR line or fuzzy match is sufficient to construct an approved price card.
"""
from collections import Counter, defaultdict
import editorial as checks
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

def _items(state,key):
    items=state.get(key,[])
    if not isinstance(items,list) or not all(isinstance(item,dict) for item in items):
        raise ValueError("Sérült a projekt árlistája. Ellenőrizd a blokkot és az árkapcsolatokat.")
    return items

def _duration(s,revision):
    if type(revision) is not int or revision<1 or type(s.get("activeRevision")) is not int or s["activeRevision"]!=revision:
        return None
    versions=[r for r in _items(s,"revisions") if r.get("id")==revision]
    if len(versions)!=1 or type(versions[0]["id"]) is not int:return None
    seconds=versions[0].get("duration")
    if type(seconds) not in (int,float) or not 0<seconds<1e10:return None
    return round(seconds*1000)

def _interval(start,end,duration):
    return (duration is not None and type(start) is int and type(end) is int
            and 0<=start<end<=duration and end-start>=5000)

def _reserves_interval(event):
    # Explicitly invalidated links remain in the project for review. A missing
    # or malformed flag must not silently release a conflicting interval.
    return event.get("verified") is not False

def _index(s):
    """Reject all colliding sources, not just whichever entry came last."""
    rows={};issues={};lines=defaultdict(list);purchases=defaultdict(list);positions=defaultdict(list)
    for row in _items(s,"receiptRows"):
        rid=row.get("id")
        if not checks._identifier(rid):continue
        if rid in rows:issues[rid]="Ismétlődő sorazonosító. Ellenőrizd a blokkot."
        rows[rid]=row
        source=checks._source(row)
        if source is None or source[0]!="line":
            issues[rid]="Hiányzik vagy hibás a blokk forrása. Ellenőrizd újra a fotót és az üzletet."
            continue
        ev=row["evidence"]
        lines[source].append(rid)
        positions[ev["asset"]].append((ev["y"],rid))
        if (row.get("verified") is not True or row.get("kind")!="product" or checks._unresolved(row)
                or ev.get("sourceKind","unknown") not in ("unknown","printedTesco","dmAppScreenshot")
                or row.get("stale",False) is not False
                or not all(checks._identifier(row.get(k)) for k in ("name","store","unit"))):
            issues[rid]="Válassz egy ellenőrzött, egyértelmű terméksort."
            continue
        try:
            paid,qty=checks._amount(row["paid"]),checks._amount(row["quantity"])
            if qty<=0:raise ValueError()
        except (ValueError,KeyError):
            issues[rid]="Ellenőrizd a fizetett összeget és a mennyiséget."
            continue
        # A separate purchase may repeat across photos, never on the same line.
        if row.get("separatePurchaseConfirmed") is not True:
            key=tuple(" ".join(row[k].casefold().split()) for k in ("name","store","unit"))
            purchases[key+(paid,qty)].append((ev["asset"],rid))
    for ids in lines.values():
        if len(ids)>1:
            for rid in ids:issues[rid]="Ugyanaz a blokksor többször szerepel. Ellenőrizd a forrásfotót."
    for group in positions.values():
        # Match receipts.record's position tolerance when OCR renumbers the lines.
        group.sort()
        for (y,rid),(other_y,other) in zip(group,group[1:]):
            if checks.same_line_y(other_y,y):issues[rid]=issues[other]="Újraolvasott blokksor. Ellenőrizd a forrásfotót."
    for group in purchases.values():
        if len({asset for asset,_ in group})>1:
            for _,rid in group:issues[rid]="Azonos tétel több fotón. Erősítsd meg, ha külön vásárlás."
    return rows,issues

def _price(row):
    # Decimal division can produce e.g. 1.20E+3 for weighed items. Preserve
    # existing events, but never silently round repeating unit prices.
    price=checks._amount(row["paid"])/checks._amount(row["quantity"])
    if not checks._price_matches({"unitPrice":format(price,"f")},row):
        raise ValueError("Az egységár két tizedessel sem pontos. Ellenőrizd az összeget és a mennyiséget.")
    return price

def _key(revision,row_id,start,end):
    return e.fingerprint({"revision":revision,"row":row_id,"start":start,"end":end})

def record(p,s,revision,row_id,start,end,confirmation):
    if confirmation!="confirmed":raise ValueError("A terméket és a bizonylatsort előbb ellenőrizd.")
    duration=_duration(s,revision)
    if duration is None:raise ValueError("A kiválasztott változat elavult.")
    if not _interval(start,end,duration):raise ValueError("Legalább öt másodpercnyi, a videón belüli termékbemutatást jelölj ki.")
    rows,issues=_index(s)
    if not checks._identifier(row_id) or row_id not in rows:raise ValueError("Válassz ki egy ellenőrzött bizonylatsort.")
    if row_id in issues:raise ValueError(issues[row_id])
    row=rows[row_id];price=_price(row)
    events=_items(s,"priceEvents")
    existing=[x for x in events if x.get("revision")==revision]
    if sum(x.get("rowID")==row_id for x in existing)>1:raise ValueError("Többszörös árkapcsolat. Ellenőrizd a termék jeleneteit.")
    for x in existing:
        if x.get("rowID")==row_id or not _reserves_interval(x):continue
        if not _interval(x.get("startMs"),x.get("endMs"),duration):raise ValueError("Ellenőrizd a korábbi árkártyák idejét.")
        if start<x["endMs"] and x["startMs"]<end:raise ValueError("Egy másik árkártya már szerepel ezen a jeleneten.")
    event=dict(id=_key(revision,row_id,start,end),revision=revision,rowID=row_id,
               rowHash=e.fingerprint(row),name=row["name"],store=row["store"],
               startMs=start,endMs=end,unitPrice=format(price,"f"),unit=row["unit"],verified=True)
    proposals=_items(s,"priceSuggestions")+_items(s,"brandProposals")
    decisions=_items(s,"decisions")
    s["priceEvents"]=[x for x in events if not (x.get("revision")==revision and x.get("rowID")==row_id)]+[event]
    for proposal in proposals:
        if proposal.get("revision")==revision:proposal["stale"]=True
    s["decisions"]=[*decisions,dict(kind="priceLink",event=event.copy(),time=e.now())]
    e.save(p,s);return event

def current(s,revision):
    """Retain stale links for review, never use them as price evidence."""
    events=[x for x in _items(s,"priceEvents") if x.get("revision")==revision]
    if not events:return []
    duration=_duration(s,revision)
    rows,issues=_index(s)
    latest={}
    for decision in _items(s,"decisions"):
        if decision.get("kind")=="receiptVerification":
            # A correction followed by a reversal restores the old row hash,
            # but it must not revive an earlier scene approval.
            after=decision.get("after")
            if isinstance(after,dict) and checks._identifier(after.get("id")) and after!=decision.get("before"):
                latest.pop(after["id"],None)
        elif decision.get("kind")=="priceLink":
            ev=decision.get("event")
            if isinstance(ev,dict) and ev.get("revision")==revision and checks._identifier(ev.get("rowID")):
                latest[ev["rowID"]]=ev
    counts=Counter(x["rowID"] for x in events if checks._identifier(x.get("rowID")))
    ids=Counter(x["id"] for x in events if checks._identifier(x.get("id")))
    spans=[(x.get("startMs"),x.get("endMs")) for x in events]
    reserved=[(i,a,b) for i,(a,b) in enumerate(spans) if _reserves_interval(events[i]) and _interval(a,b,duration)]
    def verified(i,x):
        rid=x.get("rowID");start,end=spans[i]
        if (not checks._identifier(rid) or rid not in rows or rid in issues or counts[rid]!=1
                or type(x.get("revision")) is not int or x.get("verified") is not True
                or x.get("stale",False) is not False or checks._unresolved(x)
                or not _interval(start,end,duration) or latest.get(rid)!=x):return False
        row=rows[rid]
        if (x.get("id")!=_key(revision,rid,start,end) or ids[x["id"]]!=1 or not checks._identifier(x.get("rowHash"))
                or not checks._matches_row(x,row) or any(x.get(k)!=row[k] for k in ("name","store","unit"))
                or not isinstance(x.get("unitPrice"),str)):return False
        try:
            if x["unitPrice"]!=str(_price(row)) and not checks._price_matches(x,row):return False
        except ValueError:return False
        return not any(i!=j and start<b and a<end for j,a,b in reserved)
    return [dict(x,verified=verified(i,x)) for i,x in enumerate(events)]
