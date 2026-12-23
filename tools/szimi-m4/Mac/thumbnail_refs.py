"""Read-only YouTube reference collection. Only previously public channel videos."""
import json,io,re,os
from pathlib import Path
from urllib.parse import urlparse
import requests
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.local'/'thumbnail-references'

def collect(api,channel):
    details=api.channels().list(part='contentDetails',id=channel).execute()['items']
    if len(details)!=1:raise RuntimeError('A csatorna nem található.')
    playlist=details[0]['contentDetails']['relatedPlaylists']['uploads']
    items=api.playlistItems().list(part='contentDetails',playlistId=playlist,maxResults=50).execute()['items']
    ids=[i['contentDetails']['videoId'] for i in items]
    if not ids:raise RuntimeError('Nincs korábbi videó.')
    videos=api.videos().list(part='snippet,status,contentDetails',id=','.join(ids)).execute()['items']
    by_id={v['id']:v for v in videos}
    DEST.mkdir(parents=True,exist_ok=True)
    selected=[]
    for id in ids:
        v=by_id.get(id,{})
        if v.get('status',{}).get('privacyStatus')!='public':continue
        sn=v.get('snippet',{})
        if sn.get('channelId')!=channel or not re.fullmatch(r'[A-Za-z0-9_-]{11}',id):continue
        duration=v.get('contentDetails',{}).get('duration','')
        if re.fullmatch(r'PT(?:[0-5]?\dS|[12]M(?:[0-5]?\dS)?|3M)',duration):continue
        thumb=sn.get('thumbnails',{})
        url=next((thumb[k]['url'] for k in ('maxres','standard','high','medium') if k in thumb),None)
        if not url:continue
        parsed=urlparse(url)
        if parsed.scheme!='https' or parsed.hostname not in ('i.ytimg.com','img.youtube.com'):continue
        try:
            with requests.get(url,timeout=15,stream=True,allow_redirects=False) as r:
                if r.status_code!=200:continue
                content=bytearray()
                for chunk in r.iter_content(65536):
                    content.extend(chunk)
                    if len(content)>5_000_000:break
                if len(content)>5_000_000:continue
            img=Image.open(io.BytesIO(content));img.load()
            if img.width<320 or img.height<180 or img.width/img.height<1.6:continue
            # Save the original downloaded file unchanged, no transformation.
            if img.format not in ('JPEG','PNG','WEBP'):continue
            name=id+{'JPEG':'.jpg','PNG':'.png','WEBP':'.webp'}[img.format]
            (DEST/name).write_bytes(content)
            selected.append({'videoId':id,'title':sn.get('title',''),'publishedAt':sn.get('publishedAt',''),'file':name})
            if len(selected)>=10:break
        except (OSError,ValueError,requests.RequestException):continue
    if not selected:raise RuntimeError('Nem sikerült korábbi nyilvános videó indexképét letölteni.')
    temp=DEST/'manifest.tmp';temp.write_text(json.dumps({'channel':channel,'references':selected},ensure_ascii=False,indent=2));temp.replace(DEST/'manifest.json')
    return len(selected)
