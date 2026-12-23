import json,time,unittest
from unittest.mock import patch,Mock
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
import ai_direct as d
class DirectTests(unittest.TestCase):
 def test_scope_required(self):
  with self.assertRaises(RuntimeError):d.token_data({'scope':'openid','token_type':'Bearer','access_token':'x','expires_in':3600})
  self.assertIn(d.DIRECT_SCOPE,d.token_data({'scope':d.SCOPE,'token_type':'Bearer','access_token':'x','expires_in':3600})['scopes'])
 def test_usage(self):
  self.assertEqual(d.response_usage({'input_tokens':10,'output_tokens':3,'input_tokens_details':{'cached_tokens':2},'output_tokens_details':{'reasoning_tokens':1}}),{'input_tokens':10,'output_tokens':3,'cached_input_tokens':2,'reasoning_output_tokens':1})
  self.assertIsNone(d.response_usage(None))
 def test_signed_identity(self):
  key=rsa.generate_private_key(public_exponent=65537,key_size=2048); nums=key.public_key().public_numbers()
  encode=lambda x:d.b64(x.to_bytes((x.bit_length()+7)//8,'big'))
  head=d.b64(json.dumps({'alg':'RS256','kid':'test'}).encode());body=d.b64(json.dumps({'iss':d.AUTH,'aud':'oaiapp_test','exp':time.time()+60,'nonce':'abc','sub':'test'}).encode());signed=head+'.'+body
  token=signed+'.'+d.b64(key.sign(signed.encode(),padding.PKCS1v15(),hashes.SHA256()))
  response=Mock(status_code=200);response.json.return_value={'keys':[{'kty':'RSA','kid':'test','n':encode(nums.n),'e':encode(nums.e)}]}
  with patch.object(d,'session') as s:
   s.return_value.__enter__.return_value.get.return_value=response
   self.assertEqual(d.verify_id(token,'oaiapp_test','abc')['sub'],'test')
   with self.assertRaises(RuntimeError):d.verify_id(token,'oaiapp_test','different')
 def test_stream(self):
  r=Mock(status_code=200);r.__enter__=Mock(return_value=r);r.__exit__=Mock(return_value=False)
  r.iter_lines.return_value=[b'data: {"type":"response.output_text.delta","delta":"Hello"}',b'data: {"type":"response.completed","response":{"model":"gpt-6-luna","usage":{"input_tokens":20,"output_tokens":2}}}']
  with patch.object(d,'session') as s,patch.object(d,'access',return_value='mock-oauth'):
   post=s.return_value.__enter__.return_value.post;post.return_value=r
   self.assertEqual(d.infer('gpt-6-luna','low','hello','test')[1]['input_tokens'],20)
   self.assertEqual(post.call_args.kwargs['headers']['Authorization'],'Bearer mock-oauth')
   self.assertFalse(post.call_args.kwargs['json']['store']);self.assertTrue(post.call_args.kwargs['json']['stream'])
if __name__=='__main__':unittest.main()
