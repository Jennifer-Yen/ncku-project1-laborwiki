import io,json,unittest,urllib.error,os
from unittest.mock import patch
from laborwiki.model import LocalModel,ModelUnavailable

class ModelAdapterTests(unittest.TestCase):
    def test_local_request_and_ollama_status_and_metrics(self):
        responses=[{'models':[{'name':'qwen3:4b'}]}, {'done_reason':'stop','eval_count':20,'message':{'content':'```json\n{"claims": []}\n```'}}]
        with patch('urllib.request.urlopen',side_effect=lambda *a,**k:io.BytesIO(json.dumps(responses.pop(0)).encode())):
            model=LocalModel()
            self.assertTrue(model.status()['ready'])
            self.assertEqual(model.chat('system','fictional'),{'claims':[]})
            self.assertEqual(model.metrics[0]['done_reason'],'stop')

    def test_openai_loopback_adapter(self):
        class Model(LocalModel):
            def request(self,path,payload=None,timeout=None):
                if path=='/models':return {'data':[{'id':'test'}]}
                return {'choices':[{'message':{'content':'<think>private</think>{"claims":[]}'}}],'usage':{'completion_tokens':5}}
        model=Model(backend='openai',model='test')
        self.assertTrue(model.status()['ready'])
        self.assertEqual(model.chat('system','input'),{'claims':[]})
        self.assertEqual(model.metrics[-1]['completion_tokens'],5)

    def test_network_failure_is_reported_without_remote_fallback(self):
        with patch('urllib.request.urlopen',side_effect=urllib.error.URLError('offline')):
            self.assertFalse(LocalModel().status()['ready'])
            with self.assertRaises(ModelUnavailable):LocalModel().chat('system','input')

    def test_invalid_json_and_nonobject_are_invalid_output(self):
        for content in ('not json','[]'):
            class Model(LocalModel):
                def request(self,*args,**kwargs):return {'message':{'content':content}}
            with self.assertRaises(ModelUnavailable) as e:Model().chat('s','u')
            self.assertEqual(e.exception.reason,'invalid_output')

    def test_unsafe_endpoints_and_unsupported_backends_rejected(self):
        for url in ('https://localhost','http://example.org','http://u:p@localhost','http://localhost?q=x','http://localhost#x'):
            with self.assertRaises(ValueError):LocalModel(base_url=url)
        with self.assertRaises(ValueError):LocalModel(backend='cloud')

    def test_model_can_be_selected_for_the_server_without_ui_settings(self):
        with patch.dict(os.environ,{'LABORWIKI_MODEL':'qwen3:8b'}):
            self.assertEqual(LocalModel().model,'qwen3:8b')
            self.assertEqual(LocalModel(model='qwen3:4b').model,'qwen3:4b')

if __name__=='__main__':unittest.main()
