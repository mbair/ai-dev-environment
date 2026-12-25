import os
import unittest
from unittest.mock import patch, Mock
import ai_router as ai

class RoutingTests(unittest.TestCase):
    def test_routing(self):
        self.assertEqual(ai.route('Helyesírás javítása'), ('gpt-6-luna','low'))
        self.assertEqual(ai.route('Készíts YouTube leírást'), ('gpt-6.2-sol','medium'))
        self.assertEqual(ai.route('Renderelőmotor optimalizálása'), ('gpt-6.3-astra','medium'))
        self.assertEqual(ai.route('Készíts YouTube leírást','eco'), ('gpt-6.2-sol','low'))
        self.assertEqual(ai.route('Renderelőmotor optimalizálása','quality'), ('gpt-6.3-astra','high'))
        self.assertEqual(ai.route('Helyesírás javítása',context='x'*12001), ('gpt-6.2-sol','medium'))
    def test_environment(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY':'fake','CODEX_API_KEY':'fake','OPENAI_BASE_URL':'fake','CODEX_HOME':'fake'}):
            env=ai.safe_env()
            self.assertTrue(all(k not in env for k in ('OPENAI_API_KEY','CODEX_API_KEY','OPENAI_BASE_URL','CODEX_HOME')))
    def test_api_login_refused(self):
        with patch.object(ai.subprocess,'run',return_value=Mock(returncode=0,stdout='Logged in using an API key',stderr='')) as run:
            with self.assertRaises(RuntimeError):ai.run_task({'task':'teszt'})
            self.assertEqual(run.call_count,1)
    def test_failed_inference_no_fallback(self):
        login=Mock(returncode=0,stdout='Logged in using ChatGPT',stderr='')
        failure=Mock(returncode=1,stdout='',stderr='quota')
        with patch.object(ai.ai_usage,'snapshot',return_value=[]), patch.object(ai.ai_usage,'record',return_value={'usage':None,'quota_delta':[]}), patch.object(ai.subprocess,'run',side_effect=[login,failure]) as run:
            with self.assertRaises(RuntimeError):ai.run_task({'task':'teszt'})
            self.assertEqual(run.call_count,2)
            cmd=run.call_args.args[0]
            self.assertIn('forced_login_method="chatgpt"',cmd)
            self.assertIn('model_provider="openai"',cmd)
            self.assertIn('--ignore-user-config',cmd)
            self.assertIn('--strict-config',cmd)
if __name__=='__main__':unittest.main()
