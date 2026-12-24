"""Conservative local receipt evidence. OCR is never an approved price."""
import re,json,hashlib,subprocess
from decimal import Decimal, InvalidOperation
import engine as e
from editorial import SOURCE_STORES, same_line_y

REPORT_VERSION = 2

def rows(tsv):
    boxes=[]
    for line in tsv.splitlines():
        bits=line.split("\t",4)
        if len(bits)!=5:continue
        try:x,y,h,c=map(float,bits[:4])
        except ValueError:continue
        if not (0<=x<=1 and 0<=y<=1 and 0<h<=1 and 0<=c<=1):continue
        if bits[4].strip():boxes.append((x,y,h,c,bits[4].strip()))
    groups=[]
    for box in sorted(boxes,key=lambda z:z[1]):
        if groups and abs(box[1]-groups[-1][0][1])<=min(.015,max(.003,min(box[2],groups[-1][0][2])*.35)):
            groups[-1].append(box)
        else:groups.append([box])
    result=[]
    for i,group in enumerate(groups):
        raw=" ".join(x[4] for x in sorted(group))
        result.append({"index":i,"text":raw,"confidence":round(min(x[3] for x in group),3),"y":round(sum(x[1] for x in group)/len(group),5),"verified":False})
    return result

def source_kind(lines):
    # A dated dm purchase-history screen still shows order availability and
    # product listing prices. It is not proof of the net payment.
    dm_account=any(re.search(r"\bdm\s+ügyfélfiók\b",r["text"],re.I) for r in lines)
    dm_catalog=any(re.search(r"\bdm\s+üzletem\b|termék\s+értékelése",r["text"],re.I) for r in lines)
    if dm_account and dm_catalog:return "dmAppScreenshot"
    if any(re.search(r"\bTESCO[- ]GLOBAL\b",r["text"],re.I) for r in lines):return "printedTesco"
    return "unknown"

def suggestions(lines):
    # Recognize the printed Tesco line format conservatively. Do not mark as paid/verified:
    # discounts may be on a different photo. App listing prices stay manual.
    kind=source_kind(lines)
    store=SOURCE_STORES.get(kind,"")
    for i,r in enumerate(lines):
        raw=r["text"]
        r["sourceKind"]=kind
        r["suggestedStore"]=store
        if kind!="printedTesco":continue
        if not store or re.search(r"kupon|kedvezm|discount|clubcard|bet[ée]t|visszav|összesen|fizetend",raw,re.I):continue
        match=re.fullmatch(r"(.+?)\s+([0-9]+(?: [0-9]{3})*)\s+[ABCDE][0O]{2}",raw,re.I)
        if not match:continue
        name,amount=match.groups()
        if not re.search(r"[A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű]",name):continue
        qty="1";unit="db"
        if i:
            prev=re.fullmatch(r"([0-9]+(?:[,.][0-9]+)?)\s*(db|kg|l)\s*\*\s*[0-9 ,]+\s*Ft\s*/\s*(db|kg|l)",lines[i-1]["text"],re.I)
            if prev and prev.group(2).lower()==prev.group(3).lower():qty=prev.group(1).replace(",",".");unit=prev.group(2).lower()
        r["suggestion"]={"name":name,"printedTotal":amount.replace(" ",""),"quantity":qty,"unit":unit}
    return lines

def money(value):
    # This is explicit human input, not OCR; no guessed grouping or conversion.
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]+(?:[.,][0-9]{1,3})?",value.strip()):raise ValueError("Számot írj be szóköz és pénznem nélkül.")
    try:d=Decimal(value.strip().replace(",","."))
    except InvalidOperation:raise ValueError("Érvénytelen szám")
    if not d.is_finite() or d<0 or d>100000000:raise ValueError("Érvénytelen érték")
    return d

def _invalidate_store_conflicts(s,reports):
    # A header missed on the original scan can become legible later. Keep
    # human decisions in the audit history, but never silently move a price
    # to another store or revive an old approval on a later partial scan.
    stores={doc["asset"]:SOURCE_STORES.get(source_kind(doc["lines"])) for doc in reports}
    changed=False
    for i,row in enumerate(s.get("receiptRows",[])):
        ev=row.get("evidence")
        if not isinstance(ev,dict) or row.get("verified") is not True:continue
        store=stores.get(ev.get("asset"))
        if store and row["store"].strip().casefold()!=store.casefold():
            s["receiptRows"][i]=dict(row,verified=False,stale=True)
            changed=True
    if changed:
        for field in ("brandProposals","priceSuggestions"):
            for proposal in s.get(field,[]):proposal["stale"]=True
    return changed

def scan(p,s,explicit=True):
    assets=[a for a in s["assets"] if a["role"]=="receiptCandidate"]
    if not assets:raise ValueError("Nincs blokkfotó")
    known=s.get("receiptScan")
    ids=[a["id"] for a in assets]
    if not explicit and known and known.get("version")==REPORT_VERSION and known.get("assets")==ids:
        try:
            report=e.child(p,known["path"])
            data=report.read_bytes()
            docs=json.loads(data)
            valid=(hashlib.sha256(data).hexdigest()==known["sha256"]
                   and [doc["asset"] for doc in docs]==ids and all(doc["lines"] for doc in docs))
        except (OSError,ValueError,KeyError,TypeError):
            valid=False
        if valid and all(e.digest(e.child(p,a["path"]))==a["sha256"] for a in assets):
            if _invalidate_store_conflicts(s,docs):e.save(p,s)
            return
    def run(j):
        folder=e.child(p,"work/receipts-"+j["id"]);folder.mkdir()
        reports=[]
        for i,a in enumerate(assets):
            e.progress(p,s,j,f"Blokkfotó olvasása {i+1}/{len(assets)}",i,len(assets))
            path=e.child(p,a["path"])
            if e.digest(path)!=a["sha256"]:raise ValueError("Megváltozott blokkfotó")
            cache=e.child(p,"work/ocr-cache/"+e.fingerprint({"source":a["sha256"],"version":1})+".json")
            raw=None
            if not explicit and cache.is_file():
                try:
                    saved=json.loads(cache.read_text())
                    if isinstance(saved["text"],str) and e.fingerprint([a["sha256"],saved["text"]])==saved["key"] and rows(saved["text"]):
                        raw=saved["text"]
                except (ValueError,KeyError,TypeError,OSError):pass
            if raw is None:
                try:
                    raw=e.command([e.BIN/"vision-ocr",path],capture_output=True,timeout=100).stdout.decode()
                except (subprocess.SubprocessError,UnicodeDecodeError):
                    raw=""
                if e.digest(path)!=a["sha256"]:raise ValueError("A blokkfotó olvasás közben megváltozott.")
                cache.parent.mkdir(parents=True,exist_ok=True)
                e.atomic(cache,dict(text=raw,key=e.fingerprint([a["sha256"],raw])))
            (folder/(a["id"]+".tsv")).write_text(raw)
            reports.append({"asset":a["id"],"lines":suggestions(rows(raw))})
        missing=sum(not doc["lines"] for doc in reports)
        report=folder/"receipts.json";e.atomic(report,reports)
        s["receiptScan"]={"version":REPORT_VERSION,"path":str(report.relative_to(p)),"sha256":e.digest(report),"assets":[a["id"] for a in assets]}
        conflicts=_invalidate_store_conflicts(s,reports)
        j["outputs"]=[{"path":str(report.relative_to(p)),"sha256":e.digest(report)}]
        if missing:
            j.update(done=len(assets)-missing,total=len(assets))
            raise ValueError(f"{len(assets)} képből {missing} olvasatlan maradt. A többi eredményt mentettük. Próbáld újra a kimaradt képeket.")
        e.progress(p,s,j,"Blokkok beolvasva; az árakat még ellenőrizni kell",len(assets),len(assets))
        if conflicts:
            return "A felismert üzlet eltér egy korábbi tételnél. Ellenőrizd újra a blokkot és az érintett árkártyát."
        return f"{len(assets)} blokkfotó beolvasva. OCR-sor nem minősül igazolt árnak."
    # Rescan permitted for an explicit new request. Human-confirmed rows remain.
    import uuid
    e.task(p,s,"receipt-scan",{"assets":[a["id"] for a in assets],"request":uuid.uuid4().hex},run)

def record(p,s,asset_id,index,name,store,paid,quantity,unit,kind,confirmed):
    if confirmed not in {"confirmed","confirmed-separate"}:raise ValueError("Ellenőrizd a fotót és a ténylegesen fizetett árat.")
    if kind not in {"product","coupon","deposit","return","other"}:raise ValueError("Érvénytelen bizonylattípus")
    name=name.strip();store=store.strip();unit=unit.strip()
    if not name or not store or not unit or any(len(x)>120 for x in (name,store,unit)):raise ValueError("Név, üzlet és egység szükséges.")
    paid=money(paid);qty=money(quantity)
    if qty<=0:raise ValueError("A mennyiségnek pozitívnak kell lennie.")
    scan=s.get("receiptScan")
    if not scan or e.digest(e.child(p,scan["path"]))!=scan["sha256"]:raise ValueError("Újra kell olvasni a blokkot.")
    import json
    a=next((x for x in s["assets"] if x["id"]==asset_id and x["role"]=="receiptCandidate"),None)
    if not a or e.digest(e.child(p,a["path"]))!=a["sha256"]:raise ValueError("Nem elérhető eredeti blokk.")
    reports=json.loads(e.child(p,scan["path"]).read_text())
    selected=next((r for r in reports if r["asset"]==asset_id),None)
    line=next((l for l in selected["lines"] if l["index"]==index),None) if selected else None
    if not line:raise ValueError("A bizonylatsor nem található.")
    evidence_kind=source_kind(selected["lines"])
    expected_store=SOURCE_STORES.get(evidence_kind)
    if expected_store and store.casefold()!=expected_store.casefold():
        raise ValueError(f"A képen felismert üzlet {expected_store}. Ellenőrizd a kiválasztott fotót és az üzletet.")
    # Identity belongs to the source photograph/line, not a rescan of the entire project.
    raw=" ".join(line["text"].split())
    stable=e.fingerprint({"asset":asset_id,"raw":raw,"y":round(line["y"],5)})
    old=next((r for r in s.get("receiptRows",[]) if r["id"]==stable or (isinstance(r.get("evidence"),dict) and r["evidence"].get("asset")==asset_id and same_line_y(r["evidence"].get("y"),line["y"]))),None)
    row={"id":old["id"] if old else stable,"name":name,"store":store,"quantity":str(qty),"paid":str(paid),"unit":unit,"kind":kind,"evidence":{"asset":asset_id,"index":index,"y":line["y"],"raw":line["text"],"scan":scan["sha256"],"sourceKind":evidence_kind},"verified":True}
    def norm(x):return " ".join(x.casefold().split())
    similar=[x for x in s.get("receiptRows",[]) if x.get("id")!=row["id"] and isinstance(x.get("evidence"),dict) and x["evidence"].get("asset")!=asset_id and x["kind"]==kind and norm(x["name"])==norm(name) and norm(x["store"])==norm(store) and norm(x["unit"])==norm(unit) and Decimal(x["paid"])==paid and Decimal(x["quantity"])==qty]
    if similar and confirmed!="confirmed-separate":raise ValueError("Másik blokkfotón már van azonos tétel. Csak eltérő vásárlásként erősítsd meg, ha nem ugyanaz a bizonylat.")
    if similar:row["separatePurchaseConfirmed"]=True
    # Same evidence can be corrected; previous decision remains in history.
    if old:s["receiptRows"].remove(old)
    s.setdefault("receiptRows",[]).append(row)
    if old!=row:
        for proposal in s.get("brandProposals",[]):proposal["stale"]=True
        for proposal in s.get("priceSuggestions",[]):proposal["stale"]=True
    s["decisions"].append({"kind":"receiptVerification","before":old,"after":row,"time":e.now()})
    e.save(p,s)
    return row
