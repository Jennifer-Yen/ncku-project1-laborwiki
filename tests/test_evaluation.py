import csv,json,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from laborwiki.engine import ROOT
from laborwiki.evaluation import evaluate

class EvaluationTests(unittest.TestCase):
    def test_model_disagreement_is_reported_and_not_removed_from_denominator(self):
        class Model:
            model='external-boundary-stub'
            backend='test'
            metrics=[]
            calls=0
            def __init__(self,*a,**k):pass
            def status(self):return {'ready':True}
            def chat(self,system,user,schema=None):
                self.calls+=1
                if self.calls==1:return {'claims':['兼職沒有特休'],'facts':[],'missing':[]}
                if self.calls==2:return {'claims':[{'claim':'兼職沒有特休','verdict':'refuted','reason':'不能只因兼職身分否定特休。','source_ids':['LAW-38'],'missing':[],'question':''}]}
                return {'claims':[{'claim':'兼職沒有特休','verdict':True,'source_ids':['LAW-38']}]}
        temporary=tempfile.TemporaryDirectory(dir=ROOT/'outputs')
        self.assertTrue(Path(temporary.name).resolve().is_relative_to((ROOT/'outputs').resolve()))
        with temporary as output,patch('laborwiki.evaluation.LocalModel',Model):
            report=evaluate(limit=1,variants=('C',),output_dir=output)
            summary=report['summary'][0]
            self.assertEqual(summary['total'],1)
            self.assertEqual(summary['completed'],1)
            self.assertEqual(summary['correct'],0)
            self.assertEqual(summary['model_disagreements'],1)
            self.assertEqual(summary['success_over_all'],0)
            with next(Path(output).glob('*.csv')).open(encoding='utf-8-sig') as f:
                self.assertEqual(next(csv.DictReader(f))['model_disagreement'],'True')
            self.assertIn('pipeline_sha256',report)

if __name__=='__main__':unittest.main()
