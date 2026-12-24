import json,unittest
import audio_qc as q
class AudioQC(unittest.TestCase):
 def blob(self,i,tp,lra="7.8"):
  return "ffmpeg diagnostic\n"+json.dumps(dict(input_i=i,input_tp=tp,input_lra=lra))+"\n"
 def test_good_actual_measure(self):
  m=q.parse(self.blob("-16.38","-1.34"));q.gate(m);self.assertEqual(m["lufs"],-16.38)
 def test_too_loud_too_quiet_or_peak(self):
  for i,tp in [("-16","-0.8"),("-20","-3"),("-13","-2")]:
   with self.assertRaises(ValueError):q.gate(q.parse(self.blob(i,tp)))
 def test_missing_nonfinite(self):
  for raw in ("",self.blob("-inf","-inf"),self.blob("NaN","-2"),self.blob("-16","-2","-1")):
   with self.assertRaises(ValueError):q.parse(raw)
if __name__=="__main__":unittest.main()
