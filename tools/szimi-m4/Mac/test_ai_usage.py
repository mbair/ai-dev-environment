import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import ai_usage as u
class Usage(unittest.TestCase):
 def test_counts(self):
  event={'type':'turn.completed','usage':{'input_tokens':100,'cached_input_tokens':80,'output_tokens':20,'reasoning_output_tokens':10}}
  self.assertEqual(u.parse_usage('bad\n'+json.dumps(event))['output_tokens'],20)
  self.assertIsNone(u.parse_usage('{"type":"turn.failed"}'))
  with tempfile.TemporaryDirectory() as d,patch.object(u,'LEDGER',Path(d)/'usage.jsonl'):
   u.record('luna','low',event['usage'],[],[],True)
   u.record('luna','low',None,[],[],False)
   self.assertIn('Összesen: 120',u.ledger_summary(['luna']))
   self.assertIn('1/2',u.ledger_summary(['luna']))
 def test_limits(self):
  data={'rateLimits':{'limitId':'codex','primary':{'usedPercent':12,'windowDurationMins':300,'resetsAt':1234567890}}}
  a=u.normalize_limits(data); b=[dict(a[0],used=13)]; self.assertEqual(u.deltas(a,b)[0]['delta'],1)
  self.assertEqual(u.deltas(a,[dict(b[0],reset=1234567900)]),[])
  self.assertIn('88% maradt',u.quota_summary(a))
if __name__=='__main__':unittest.main()
