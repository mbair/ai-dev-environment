"""Offline publication state machine, no Google client, no credentials, no network.
The caller supplies an explicit mock adapter; production integration is deliberately absent.
"""
import engine as e
from editorial import publication_gate

class Uncertain(Exception):
    """Remote side may have committed; never create another video automatically."""

def approved_payload(package,declarations,rights,target):
    if package.get("technicalOnly") is not False:raise ValueError("Technikai piszkozat nem publikálható.")
    return dict(artifacts=package["artifacts"],declarations=declarations,rights=rights,target=target)

def upload(state,package,declarations,rights,target,approval,client,save):
    # Signature is based on the exact approved content, not the current selected UI project.
    payload=approved_payload(package,declarations,rights,target)
    errors=publication_gate(payload["artifacts"],declarations,rights,target,approval)
    if errors:raise ValueError("; ".join(errors))
    if client.channel()!=target:raise ValueError("A bejelentkezett csatorna eltér.")
    key=e.fingerprint(payload)
    if state.get("key") not in (None,key):raise ValueError("Megváltozott feltöltési csomag; a régi munka nem folytatható.")
    state["key"]=key;state["target"]=target
    if state.get("phase")=="creating":
        raise Uncertain("A videó létrehozását előbb egyeztesd. Nem indítok második feltöltést.")
    if state.get("video") is None:
        state["phase"]="creating";save(state)
        # No retry around the irreversible create call, even on timeout.
        vid=client.create_private(package,key)
        if not vid:raise Uncertain("Nem érkezett videóazonosító.")
        state.update(video=vid,phase="video");save(state)
    vid=state["video"]
    remote=client.status(vid)
    if remote["channel"]!=target or remote["privacy"]!="private":raise ValueError("A távoli videó nem a várt privát videó.")
    if not state.get("thumbnailDone"):
        client.thumbnail(vid,package,key);state["thumbnailDone"]=True;save(state)
    if not state.get("captionDone"):
        if state.get("phase")=="caption-creating":
            raise Uncertain("A felirat távoli állapota bizonytalan. Előbb egyeztesd.")
        state["phase"]="caption-creating";save(state)
        cid=client.caption(vid,package,key)
        if not cid:raise Uncertain("Nem érkezett feliratazonosító.")
        state.update(captionDone=True,captionID=cid,phase="private");save(state)
    state["phase"]="private";save(state)
    return vid

def publish(state,target,confirmation,manual_checks,client,save):
    if state.get("phase")!="private" or not state.get("captionDone") or not state.get("thumbnailDone"):raise ValueError("A privát csomag hiányos.")
    if state.get("target")!=target or client.channel()!=target:raise ValueError("Eltérő célcsatorna.")
    required={"quality4K","rights","monetization","adSuitability"}
    if set(manual_checks)!=required or not all(v is True for v in manual_checks.values()):raise ValueError("A kézi ellenőrzőlista hiányos.")
    payload=dict(key=state["key"],video=state["video"],target=target,manual=manual_checks)
    if confirmation!=e.fingerprint(payload):raise ValueError("Külön nyilvános jóváhagyás szükséges.")
    remote=client.status(state["video"])
    if remote["channel"]!=target or remote["privacy"]!="private" or remote.get("scheduled") or not remote.get("processed") or not remote.get("captionReady"):
        raise ValueError("A szerver még nem igazolta a közzététel előfeltételeit.")
    state["phase"]="publishing";save(state)
    client.make_public(state["video"])
    if client.status(state["video"])["privacy"]!="public":raise Uncertain("A nyilvános állapot még nem igazolható.")
    state["phase"]="public";save(state)

def reconcile(state,client,save):
    # Only an exact, separately verified mock result can resolve uncertain creation.
    if state.get("phase")=="creating":
        result=client.find_by_key(state["key"])
        if not result:raise Uncertain("Nincs egyértelmű távoli videó. Emberi egyeztetés szükséges.")
        if result["channel"]!=state["target"] or result["privacy"]!="private":raise ValueError("Nem megfelelő egyezés.")
        state.update(video=result["id"],phase="video");save(state)
    elif state.get("phase")=="caption-creating":
        result=client.find_caption(state["video"],state["key"])
        if not result:raise Uncertain("Nincs igazolt felirat. Emberi egyeztetés szükséges.")
        state.update(captionDone=True,captionID=result,phase="private");save(state)
    elif state.get("phase")=="publishing":
        if client.status(state["video"])["privacy"]!="public":raise Uncertain("Nyilvános állapot még nem igazolt.")
        state["phase"]="public";save(state)
