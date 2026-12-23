"""Audit the edited timeline in seconds. Clips shorter than six seconds require editorial review."""
import re,json,sys
from pathlib import Path
def validate(seconds,starts,mentions=(),long_form=True):
 errors=[]
 minimum=(3 if seconds>=1800 else 2) if long_form else 0
 if len(starts)<minimum:errors.append(f'Legalább {minimum} feliratkozási animáció szükséges.')
 for i,t in enumerate(starts):
  if not 0<=t<=seconds-6:errors.append(f'Csonka vagy hibás CTA {t:.3f}')
  if i and t-starts[i-1]<5.999:errors.append('Átfedő vagy rendezetlen CTA-k')
 for t in mentions:
  if not any(.45<=t-s<=5.5 for s in starts):errors.append(f'Fedetlen felhívás {t:.3f} s')
 return errors
def candidates(srt):
 for block in re.split(r'\n\s*\n',Path(srt).read_text(encoding='utf-8-sig').strip()):
  lines=block.splitlines()
  if len(lines)>2 and re.search(r'iratkoz|cseng[őö]|értesítés|subscribe|kövess',block,re.I):yield lines[1]
if __name__=='__main__':
 d=json.loads(Path(sys.argv[1]).read_text())
 if len(sys.argv)>2:print('Szöveges ellenőrzési pontok',list(candidates(sys.argv[2])))
 errors=validate(d['duration']/d['fps'],[f/d['fps'] for f in d['ctaFrames']],d['spokenSeconds'],d.get('longForm',True))
 if errors:sys.exit('\n'.join(errors))
 print('CTA időzítés rendben. Ellenőrizd a hangot és a képet a renderen is.')
