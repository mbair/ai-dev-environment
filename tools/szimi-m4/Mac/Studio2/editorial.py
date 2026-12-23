"""Pure validation of reviewable editorial decisions; does not invent prices or schedule effects."""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
import re

def overlap(a,b): return a[0]<b[1] and b[0]<a[1]
def validate(data):
    errors=[]
    if not isinstance(data,dict): return ["Hiányzó szerkesztési terv."]
    total=data.get("durationMs")
    if type(total) is not int or total<1000: return ["Hibás időtartam."]
    def interval(x):
        return isinstance(x,list) and len(x)==2 and all(type(y) is int for y in x) and 0<=x[0]<x[1]<=total
    products=data.get("products",[])
    receipts=data.get("receiptRows",[])
    rows={r.get("id"):r for r in receipts if isinstance(r,dict)}
    if len(rows)!=len(receipts): errors.append("Nem egyedi bizonylatsor-azonosító.")
    if data.get("format")=="longHaul" and not products and not data.get("noProductsConfirmed"):
        errors.append("Hiányzik az ellenőrzött bemutatási lista.")
    price_intervals=[]
    for p in products:
        name=p.get("name","").strip()
        id=p.get("receiptID"); row=rows.get(id)
        show=p.get("show")
        card=p.get("card")
        if not name or not interval(show):
            errors.append("Hiányos termékbemutatás.");continue
        exception=p.get("exception")
        if exception and p.get("exceptionConfirmed") is True: continue
        if not row or row.get("verified") is not True or row.get("store")!=p.get("store") or row.get("kind")!="product" or not row.get("evidence") or not row.get("unit"):
            errors.append(f"{name}: ellenőrzött, azonos üzletből származó termékár szükséges.");continue
        try:
            paid=Decimal(str(row["paid"])); quantity=Decimal(str(row["quantity"])); display=Decimal(str(p["unitPrice"]))
            if not all(x.is_finite() for x in (paid,quantity,display)) or quantity<=0 or paid<0 or display<0 or display!=paid/quantity: raise ValueError()
        except (InvalidOperation,KeyError,ValueError,ArithmeticError):
            errors.append(f"{name}: hibás mennyiség vagy ár.");continue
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
    kind=data.get("format")
    if kind=="longHaul":
        for lo,hi in [(0,1/3),(1/3,2/3),(2/3,1)]:
            if not any(total*lo<=t<total*hi for t in ctas): errors.append("Hiányzó eleji, középső vagy záró feliratkozási animáció.")
    elif kind=="long" and len(ctas)<(3 if total>=1800000 else 2):errors.append("Kevés feliratkozási animáció.")
    for t in data.get("distinctSpokenAppealsMs",[]):
        if type(t) is not int or not any(450<=t-s<=5500 for s in ctas):errors.append("Fedetlen szóbeli feliratkozási felhívás.")
    for shot in data.get("overhead",[]):
        if shot.get("confirmed") is not True or shot.get("angle")!="overhead" or not interval(shot.get("interval")):errors.append("Nem igazolt felülnézet.")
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
