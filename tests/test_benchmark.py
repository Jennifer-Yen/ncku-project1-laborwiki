import copy
import unittest
from laborwiki.benchmark import summarize


class BenchmarkTests(unittest.TestCase):
    def fixture(self):
        cases=[{'id':'a','topic':'x','expected':'有依據','sources':['s']},
               {'id':'b','topic':'x','expected':'與來源不符','sources':['s']},
               {'id':'c','topic':'y','expected':'資訊不足','sources':['s']}]
        rows=[{'case_id':c['id'],'topic':c['topic'],'expected':c['expected'],'variant':v,
               'predicted':c['expected'],'error':None,'seconds':2,'usage':[],
               'result':{'evidence':[{'id':'s'}],'claims':[{'source_ids':['s']}]}}
              for c in cases for v in 'ABC']
        return cases,rows

    def test_errors_stay_in_denominator_and_macro_f1(self):
        cases,rows=self.fixture()
        rows[0]['error']='timeout';rows[0]['predicted']=None
        s=summarize(cases,rows)['variants'][0]
        self.assertEqual(s['accuracy_all'],2/3)
        self.assertEqual(s['accuracy_completed'],1)
        self.assertEqual(s['macro_f1'],2/3)
        self.assertEqual(s['confusion']['有依據']['技術失敗'],1)

    def test_incomplete_duplicate_or_changed_gold_rejected(self):
        cases,rows=self.fixture()
        for wrong in [rows[:-1],rows+[rows[0]]]:
            with self.assertRaises(ValueError):summarize(cases,wrong)
        changed=copy.deepcopy(rows);changed[0]['expected']='資訊不足'
        with self.assertRaises(ValueError):summarize(cases,changed)

    def test_paired_improvement_and_confident_wrong_on_unknown(self):
        cases,rows=self.fixture()
        rows[1]['predicted']='與來源不符'
        rows[8]['predicted']='有依據'
        s=summarize(cases,rows)
        self.assertEqual(s['paired_C_vs_B']['C_only'],1)
        self.assertEqual(s['paired_C_vs_B']['B_only'],1)
        self.assertEqual(s['delta_C_minus_B'],0)
        self.assertEqual(s['variants'][2]['confident_on_insufficient'],1)
        self.assertEqual(s['variants'][1]['reference_retrieval_coverage'],1)


if __name__=='__main__':unittest.main()
