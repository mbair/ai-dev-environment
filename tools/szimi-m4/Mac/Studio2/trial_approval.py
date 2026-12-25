"""Approval for bounded, explicitly non-publishable 4K evaluation.
Approval binds immutable revision, original sources, exact review artefacts and profile.
A diagnostic export remains separate and can never be presented as a master.
"""
import engine as e
from audio_sync import validate_aligned

def payload(p,s,revision,profile):
    r=next((x for x in s["revisions"] if x["id"]==revision and s["activeRevision"]==revision),None)
    if not r:raise ValueError("A kiválasztott változat nem aktív.")
    plan=r["plan"]
    duration=sum(b-a for a,b in plan["spans"])
    if not 1000<=duration<=90000:raise ValueError("A próba csak 1–90 másodperc lehet.")
    source=next((x for x in s["assets"] if x["id"]==plan["asset"] and x.get("verified")),None)
    if not source or e.digest(e.child(p,source["path"]))!=source["sha256"]:raise ValueError("Megváltozott forrás.")
    validate_aligned(p,s,plan)
    from picture_timeline import validate
    validate(p,s,plan)
    hashes={}
    for kind in ("technicalPreview","draftSubtitle"):
        a=next((x for x in r["artifacts"] if x["kind"]==kind and x.get("verified")),None)
        if not a or e.digest(e.child(p,a["path"]))!=a["sha256"]:raise ValueError("A próba kép- vagy feliratfájlja megváltozott.")
        hashes[kind]=a["sha256"]
    return dict(project=s["id"],revision=revision,plan=plan,source=source["sha256"],artifacts=hashes,profile=profile,technicalOnly=True)

def approve(p,s,revision,profile,confirmation):
    if confirmation!="confirmed":raise ValueError("Külön ellenőrző jóváhagyás szükséges.")
    key=e.fingerprint(payload(p,s,revision,profile))
    if not any(a.get("kind")=="trial4K" and a.get("key")==key for a in s["approvals"]):
        s["approvals"].append(dict(kind="trial4K",revision=revision,key=key,time=e.now()))
        e.save(p,s)
    return key

def require(p,s,revision,profile):
    key=e.fingerprint(payload(p,s,revision,profile))
    if not any(a.get("kind")=="trial4K" and a.get("key")==key for a in s["approvals"]):
        raise ValueError("A 4K-próba jóváhagyása hiányzik vagy már nem érvényes.")
    return key
