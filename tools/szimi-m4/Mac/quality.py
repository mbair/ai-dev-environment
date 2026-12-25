"""Ellenőrzés az epizód véglegesítése előtt. Nem indít renderelést."""
import json,csv,sys
from sources import ep
from cta import validate
def audit():
 d=json.loads((ep/'Remotion/src/haul.json').read_text())
 fps=d['fps']
 errors=validate(d['duration']/fps,[f/fps for f in d.get('ctaFrames',[])],d.get('spokenSeconds',[]))
 if 'spokenSeconds' not in d:errors.append('Hiányzik az átnézett szóbeli CTA-lista a vágott idővonalon.')
 if not d['days']:errors.append('Hiányzik a jóváhagyott vágási lista.')
 media=ep/'Remotion/public/episode-final'
 for name in ['intro.mp4','music-bed.wav']:
  if not (media/name).is_file():errors.append(name)
 products=ep/'Munka/termekek.txt'
 expected=set(x.strip() for x in products.read_text().splitlines() if x.strip()) if products.exists() else set()
 if not expected:errors.append('Nincs ellenőrzött terméklista.')
 with (ep/'Munka/arak.tsv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f,delimiter='\t'))
 prices={r['termek']:r for r in rows if r['ellenorzott'].strip().lower()=='igen'}
 events=set()
 for day in d['days']:
  if not (media/(day['day']+'-front.mp4')).exists():errors.append('Hiányzó frontkamera')
  if day.get('hasOverhead'):
   if not d.get('overheadVerified') or not (media/(day['day']+'-top.mp4')).is_file() or not (0<=day['pipFrom']<day['pipTo']<=day['duration']):errors.append('Ellenőrizetlen felülnézet')
  for e in day['events']:
   name=e['productName'];events.add(name);r=prices.get(name)
   if not (r and e.get('verified') is True and r['forrasfoto'] and (ep/'03-Blokkok'/r['forrasfoto']).is_file() and r['blokksor'] and str(e['price']).replace(' ','')==r['egysegar_Ft'].replace(' ','') and r['egyseg'] and r['egyseg'] in e['detail'] and 0<=e['fromFrame'] and e['duration']>=28 and e['fromFrame']+e['duration']<=day['duration']):errors.append('Ár vagy időzítés: '+name)
 if events!=expected:errors.append('Eltérés a bemutatott termékek és a kártyák között: '+str(events^expected))
 return errors
if __name__=='__main__':
 result=audit()
 print('\n'.join(result) if result else 'Előzetes adategyezés rendben. A kézi ellenőrzés és a jóváhagyás még szükséges.')
 sys.exit(bool(result))
