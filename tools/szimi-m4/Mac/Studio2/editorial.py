"""Pure validation of reviewable editorial decisions; does not invent prices or schedule effects."""
from __future__ import annotations
from decimal import Decimal, localcontext
import re

def overlap(a,b): return a[0]<b[1] and b[0]<a[1]
def _text(value):
    return isinstance(value, str) and bool(value.strip()) and "\0" not in value

def _identifier(value):
    return _text(value) and value == value.strip()

SOURCE_STORES={"printedTesco":"Tesco","dmAppScreenshot":"dm"}

def same_line_y(a,b):
    # OCR groups are at least .003 apart. Compare five-place coordinates
    # without letting a changed spelling or a shifted line index split a row.
    return (type(a) in (int,float) and type(b) in (int,float) and 0<=a<=1 and 0<=b<=1
            and abs(round(a*100000)-round(b*100000))<10)

def _source(row):
    """The compact trial fixture uses a label. OCR records identify a photo and line."""
    evidence = row.get("evidence")
    if _identifier(evidence):
        return ("label", evidence)
    if not isinstance(evidence, dict):
        return None
    asset, index, y = evidence.get("asset"), evidence.get("index"), evidence.get("y")
    if not (_identifier(asset) and type(index) is int and index >= 0 and _text(evidence.get("raw"))
            and _identifier(evidence.get("scan")) and type(y) in (int,float) and 0 <= y <= 1):
        return None
    source = evidence.get("sourceKind")
    store = row.get("store")
    if not _text(store) or not _text(row.get("name")) or ("sourceKind" in evidence and not _identifier(source)):
        return None
    if source in SOURCE_STORES and store.strip().casefold()!=SOURCE_STORES[source].casefold():
        return None
    return ("line", asset, index)

def _amount(raw):
    # Stored receipt values are ungrouped decimals, with at most three places.
    if type(raw) not in (str,int) or not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,3})?", str(raw)):
        raise ValueError()
    n = Decimal(raw)
    if n > 100_000_000:
        raise ValueError()
    return n

def _price_matches(product, row):
    try:
        paid, qty, shown = _amount(row["paid"]), _amount(row["quantity"]), _amount(product["unitPrice"])
        # Exact multiplication avoids rounding a non-terminating division to an
        # apparently matching price. The renderer supports two decimal places.
        with localcontext() as ctx:
            ctx.prec = 30
            return qty > 0 and shown * qty == paid and shown == shown.quantize(Decimal("0.01"))
    except (ValueError, KeyError, ArithmeticError):
        return False

def _unresolved(value):
    return (value.get("ambiguous",False) is not False
            or value.get("requiresConfirmation",False) is not False
            or "matches" in value)

def _matches_row(product, row):
    if product.get("rowID",row["id"]) != row["id"]:
        return False
    if "rowHash" in product:
        from engine import fingerprint
        try:
            if product["rowHash"] != fingerprint(row):
                return False
        except (ValueError,TypeError,RecursionError):
            return False
    return True

def validate(data):
    errors=[]
    if not isinstance(data,dict): return ["Hiányzó szerkesztési terv."]
    total=data.get("durationMs")
    if type(total) is not int or total<1000: return ["Hibás időtartam."]
    kind=data.get("format")
    if kind not in ("longHaul","long","short"):
        return ["Hiányzó vagy ismeretlen videótípus."]
    def interval(x):
        return isinstance(x,list) and len(x)==2 and all(type(y) is int for y in x) and 0<=x[0]<x[1]<=total
    for field in ("products","receiptRows","distinctSpokenAppealsMs","overhead"):
        if not isinstance(data.get(field,[]),list):
            return ["A szerkesztési terv egyik listája hibás."]
    products=data.get("products",[])
    no_products=data.get("noProductsConfirmed",False)
    if type(no_products) is not bool or (no_products and data.get("products") != []):
        errors.append("Az áruk nélküli videóhoz üres terméklista és egyértelmű jóváhagyás szükséges.")
    if kind=="longHaul" and not products and no_products is not True:
        errors.append("Hiányzik az ellenőrzött bemutatási lista.")

    rows, sources, purchases, positions = {}, set(), {}, {}
    for row in data.get("receiptRows",[]):
        if not isinstance(row,dict) or not _identifier(row.get("id")) or row["id"] in rows:
            errors.append("Hiányzó vagy ismételt bizonylatsor-azonosító.")
            continue
        rows[row["id"]] = row
        if row.get("kind") == "product" and row.get("verified") is True:
            source = _source(row)
            if source is None or source in sources:
                errors.append("Hiányzó vagy kétszer felhasznált bizonylatforrás.")
                continue
            sources.add(source)
            if source[0] == "line":
                # A rescan may change the line index without changing the source.
                ev=row["evidence"]
                prior=positions.setdefault(ev["asset"],[])
                if any(same_line_y(ev["y"],y) for y in prior):
                    errors.append("Az újraolvasott bizonylatsor már szerepel a listában.")
                prior.append(ev["y"])
                # Same entry photographed twice needs a distinct-purchase decision.
                # Two separate lines on the same photo stay distinct.
                try:
                    if not _text(row.get("unit")):
                        raise ValueError()
                    terms=tuple(" ".join(row[k].casefold().split()) for k in ("name","store","unit"))
                    key=terms+(_amount(row["quantity"]),_amount(row["paid"]))
                except (KeyError,ValueError):
                    errors.append("Hibás bizonylatsor.")
                    continue
                if row.get("separatePurchaseConfirmed") is not True:
                    if purchases.setdefault(key,ev["asset"]) != ev["asset"]:
                        errors.append("A tétel több fotón szerepel. Erősítsd meg, hogy külön vásárlás.")


    price_intervals=[]
    for p in products:
        if not isinstance(p,dict) or not _text(p.get("name")) or not interval(p.get("show")):
            errors.append("Hiányos termékbemutatás.")
            continue
        name, show, card = p["name"].strip(), p["show"], p.get("card")
        if p.get("exception") is not None or p.get("exceptionConfirmed",False) is not False:
            if (not _text(p.get("exception")) or p.get("exceptionConfirmed") is not True
                    or any(p.get(key) is not None for key in ("card","unitPrice","price","receiptID","rowID","rowHash"))):
                errors.append(f"{name}: az ár kihagyásához indok és megerősítés kell, ár és kártya nélkül.")
            continue
        receipt_id=p.get("receiptID")
        row=rows.get(receipt_id) if _identifier(receipt_id) else None
        if (not row or row.get("verified") is not True or row.get("kind")!="product"
                or not _identifier(p.get("store")) or row.get("store")!=p["store"]
                or not _identifier(row.get("unit")) or p.get("unit",row["unit"])!=row["unit"]
                or ("name" in row and (not _text(row["name"]) or row["name"].strip().casefold()!=name.casefold()))
                or _unresolved(p) or _unresolved(row) or not _matches_row(p,row)):
            errors.append(f"{name}: ellenőrzött, azonos üzletből származó termékár szükséges.")
            continue
        if not _price_matches(p,row):
            errors.append(f"{name}: hibás mennyiség vagy ár.")
            continue
        if not interval(card) or card[1]-card[0]<5000 or card[0]<show[0] or card[1]>show[1]:
            errors.append(f"{name}: nincs megfelelő, legalább öt másodperces árkártya.");continue
        if any(overlap(card,x) for x in price_intervals): errors.append(f"{name}: ütköző árkártya.")
        price_intervals.append(card)
    ctas=data.get("ctaMs",[])
    if not isinstance(ctas,list) or not all(type(t) is int for t in ctas): return errors+["Hibás CTA-lista."]
    if ctas!=sorted(set(ctas)): errors.append("Rendezetlen vagy dupla CTA.")
    for t in ctas:
        if not interval([t,t+6000]):errors.append("Csonka feliratkozási animáció.")
        if any(overlap([t,t+6000],x) for x in price_intervals):errors.append("A feliratkozás nem takarhat árkártyát.")
    if any(b-a<12000 for a,b in zip(ctas,ctas[1:])):errors.append("Egymást követő, ismételt feliratkozás.")
    if kind=="longHaul":
        for third in range(3):
            if not any(total*third<=3*t<total*(third+1) for t in ctas): errors.append("Hiányzó eleji, középső vagy záró feliratkozási animáció.")
    elif kind=="long" and len(ctas)<(3 if total>=1800000 else 2):errors.append("Kevés feliratkozási animáció.")
    for t in data.get("distinctSpokenAppealsMs",[]):
        if type(t) is not int or not any(450<=t-s<=5500 for s in ctas):errors.append("Fedetlen szóbeli feliratkozási felhívás.")
    for shot in data.get("overhead",[]):
        if not isinstance(shot,dict) or shot.get("confirmed") is not True or shot.get("angle")!="overhead" or not interval(shot.get("interval")):errors.append("Nem igazolt felülnézet.")
    if data.get("speechReviewed") is not True:errors.append("A magyar beszéd és a kivágások még nincsenek ellenőrizve.")
    if data.get("musicReviewed") is not True:errors.append("A beszéd és háttérzene aránya még nincs ellenőrizve.")
    return errors

def publication_gate(artifacts, declarations, rights, target, approval):
    """Approval is bound to the exact fully validated package and destination."""
    from engine import fingerprint
    required={"video","subtitle","thumbnail","metadata"}
    types={a.get("kind") for a in artifacts if a.get("verified") is True and re.fullmatch(r"[a-f0-9]{64}",str(a.get("sha256","")))}
    errors=[]
    if types!=required or len(artifacts)!=4:errors.append("A végleges, azonos verziójú csomag hiányos.")
    if set(declarations)!={"kids","paid","synthetic"} or any(type(v) is not bool for v in declarations.values()):errors.append("Mindhárom nyilatkozathoz válasz szükséges.")
    if rights is not True:errors.append("A jogok ellenőrzése szükséges.")
    if not isinstance(target,str) or not target:errors.append("Hiányzó célcsatorna.")
    payload=dict(artifacts=artifacts,declarations=declarations,rights=rights,target=target)
    if approval!=fingerprint(payload):errors.append("A pontos csomag és csatorna jóváhagyása szükséges.")
    return errors
