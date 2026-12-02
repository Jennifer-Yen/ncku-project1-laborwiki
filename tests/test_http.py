import json
import threading
import unittest
import time
from unittest.mock import patch
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from server import Handler


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_preview_http_returns_evidence_without_llm_verdict(self):
        req = urllib.request.Request(self.base + "/api/analyze", data=json.dumps({"text": "兼職有特休嗎", "mode": "preview"}).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            result = json.load(r)["result"]
        self.assertFalse(result["generated"])
        self.assertTrue(result["evidence"])

    def test_cross_origin_post_rejected(self):
        req = urllib.request.Request(self.base + "/api/analyze", data=b'{}', headers={"Origin": "https://external.example"})
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        self.assertEqual(e.exception.code, 403)
        e.exception.close()

    def test_project_files_not_exposed_by_static_server(self):
        for path in ("/README.md", "/data/sources.json", "/../server.py", "/.runtime/models"):
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(self.base + path)
            self.assertEqual(e.exception.code, 404)
            e.exception.close()

    def test_user_pages_and_wiki_keep_research_out_of_the_interface(self):
        for path in ('/','/app.js','/style.css'):
            with urllib.request.urlopen(self.base+path) as r:
                body=r.read().decode()
                self.assertIn("default-src 'self'",r.headers['Content-Security-Policy'])
                if path=='/':self.assertNotIn('view-research',body)
        with urllib.request.urlopen(self.base+'/api/wiki?topic=probation') as r:
            self.assertIn('法院判決',json.load(r)['markdown'])
        for path in ('/api/wiki?topic=unknown','/api/jobs/missing'):
            with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(self.base+path)
            self.assertEqual(e.exception.code,404)
            e.exception.close()

    def test_async_complete_check_through_http_with_external_model_stub(self):
        class Model:
            metrics=[]
            model='test'
            backend='test'
            def __init__(self,*a,**k):pass
            def status(self):return {'ready':True}
            def chat(self,system,user,schema=None):
                if '不判斷法律對錯' in system:return {'claims':['兼職沒有特休'],'facts':['工作一年'],'missing':[]}
                return {'claims':[{'claim':'兼職沒有特休','verdict':'refuted','reason':'不能只因兼職身分否定特休。','source_ids':['LAW-38'],'missing':[],'question':''}]}
        with patch('server.LocalModel',Model):
            with urllib.request.urlopen(self.base+'/api/status') as r:self.assertTrue(json.load(r)['model']['ready'])
            req=urllib.request.Request(self.base+'/api/analyze',data=json.dumps({'text':'主管說兼職沒有特休，我工作一年。','mode':'C'}).encode(),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req) as r:job=json.load(r)['job_id']
            for _ in range(100):
                with urllib.request.urlopen(self.base+'/api/jobs/'+job) as r:result=json.load(r)
                if result['status']!='running':break
                time.sleep(.01)
            self.assertEqual(result['status'],'done')
            self.assertEqual(result['result']['claims'][0]['verdict'],'與來源不符')
            self.assertIn('stage',result)

    def test_invalid_requests_are_rejected(self):
        for body in ({'text':' '},{'text':'x','topic':'unknown'},{'text':'x','mode':'unknown'},{'text':'x','model':''}):
            req=urllib.request.Request(self.base+'/api/analyze',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
            with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(req)
            self.assertEqual(e.exception.code,400)
            e.exception.close()


if __name__ == "__main__":
    unittest.main()
