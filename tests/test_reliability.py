import unittest
from laborwiki.model import LocalModel, ModelUnavailable
from laborwiki.pipeline import analyze, checked_claims
from laborwiki.engine import KnowledgeBase

class ReliabilityTests(unittest.TestCase):
    def test_truncated_response_carries_reproducible_diagnostics(self):
        class Adapter(LocalModel):
            def request(self,*args,**kwargs):
                return {'done':True,'done_reason':'length','eval_count':1200,'message':{'content':'{"claims": ['}}
        model=Adapter()
        with self.assertRaises(ModelUnavailable) as error:
            model.chat('check','fictional input')
        self.assertEqual(model.metrics[-1].get('done_reason'),'length')
        self.assertEqual(getattr(error.exception,'reason',None),'output_limit')

    def test_progress_reports_real_completed_stages_and_preserves_court_context(self):
        class Model:
            metrics=[]
            model='test'
            backend='test'
            def chat(self,system,user,schema=None):
                if '不判斷法律對錯' in system:
                    return {'claims':['試用期可任意解僱'],'facts':[],'missing':[]}
                return {'claims':[{'claim':'試用期可任意解僱','verdict':'資訊不足','reason':'需要確認約定及考核','source_ids':['JUD-PROB-161'],'missing':['公司有提供哪些考核資料？'],'question':''}]}
        stages=[]
        result=analyze('試用期沒過可以隨時開除嗎？','C',model=Model(),progress=stages.append)
        self.assertGreaterEqual(len(stages),3)
        self.assertEqual(result['claims'][0]['verdict'],'資訊不足')
        self.assertIn('judgment',{s['kind'] for s in result['evidence']})

    def test_cut_off_sentence_is_not_published_as_complete_answer(self):
        claim={'claim':'測試','verdict':'資訊不足','reason':'甲'*120,'source_ids':['LAW-38'],'missing':[],'question':''}
        with self.assertRaises(ValueError):
            checked_claims({'claims':[claim]},KnowledgeBase().sources)

    def test_invalid_model_output_retries_once_without_dropping_review(self):
        class Model:
            metrics=[]
            model='test'
            backend='test'
            calls=0
            def chat(self,system,user,schema=None):
                self.calls+=1
                if self.calls==1:
                    return {'claims':['兼職沒有特休'],'facts':['工作一年'],'missing':[]}
                if self.calls==2:
                    raise ModelUnavailable('invalid',reason='invalid_output')
                return {'claims':[{'claim':'兼職沒有特休','verdict':'與來源不符','reason':'不能只因兼職身分就否定特休。','source_ids':['LAW-38'],'missing':[],'question':''}]}
        model=Model()
        result=analyze('主管說兼職沒有特休，我工作一年。','C',model=model)
        self.assertEqual(model.calls,4)  # decomposition, failed draft, retry, review
        self.assertEqual(result['claims'][0]['verdict'],'與來源不符')
        self.assertEqual(result['retries'],1)

    def test_decided_general_claim_does_not_demand_calculation_inputs(self):
        output={'claims':[{'claim':'兼職一律沒有特休','verdict':'與來源不符','reason':'不能只依兼職身分否定特休。','source_ids':['LAW-38'],'missing':['請問到職日期？'],'question':'年資具體天數'}]}
        claim=checked_claims(output,KnowledgeBase().sources)[0]
        self.assertEqual(claim['missing'],[])
        self.assertEqual(claim['question'],'')

    def test_real_overtime_inverted_label_is_rejected(self):
        output={'claims':[{'claim':'公司規定平日加班只能補休，不會給加班費','verdict':'有依據','reason':'補休須經勞工意願並經雇主同意；因此公司規定只能補休且不給加班費與勞基法不符。','source_ids':['LAW-32-1'],'missing':[],'question':''}]}
        with self.assertRaises(ValueError):checked_claims(output,KnowledgeBase().sources)

    def test_repeating_claim_is_not_an_explanation(self):
        output={'claims':[{'claim':'兼職沒有特休','verdict':'refuted','reason':'兼職沒有特休','source_ids':['LAW-38'],'missing':[],'question':''}]}
        with self.assertRaises(ValueError):checked_claims(output,KnowledgeBase().sources)

    def test_unknown_case_facts_gate_requires_verbatim_user_evidence(self):
        class Model:
            metrics=[]
            model='test'
            backend='test'
            def __init__(self,quote):self.quote=quote;self.enums=[]
            def chat(self,system,user,schema=None):
                if '不判斷法律對錯' in system:
                    return {'claims':['本次事件符合規則'],'facts':[],'missing':[], 'question_type':'individual_case','unknown_facts':[self.quote]}
                enum=schema['properties']['claims']['items']['properties']['verdict']['enum']
                self.enums.append(enum)
                return {'claims':[{'claim':'本次事件符合規則','verdict':'insufficient','reason':'還缺必要的個案背景，無法確認。','source_ids':['LAW-38'],'missing':['目前有哪些資料？'],'question':''}]}
        for quote,forced in [('我還不知道到職日期',True),('我還不知道到職日期.',True),('模型自己新增的未知條件',False)]:
            model=Model(quote)
            analyze('我還不知道到職日期，能確定我符合資格嗎？','C',model=model)
            self.assertEqual(model.enums[0]==['insufficient'],forced)
        model=Model('我還不知道到職日期')
        analyze('我還不知道到職日期，能確定我符合資格嗎？\n補充情況：到職日期是去年1月1日。','C',model=model)
        self.assertNotEqual(model.enums[0],['insufficient'])
        model=Model('我沒有同意換補休')
        analyze('我沒有同意換補休，這樣能強迫我換嗎？','C',model=model)
        self.assertNotEqual(model.enums[0],['insufficient'])

    def test_independent_check_corrects_draft_without_publishing_draft_reason(self):
        class Model:
            metrics=[]
            model='test'
            backend='test'
            calls=0
            def chat(self,system,user,schema=None):
                self.calls+=1
                if self.calls==1:return {'claims':['加班只能補休'],'facts':[],'missing':[]}
                if self.calls==2:return {'claims':[{'claim':'加班只能補休','verdict':'supported','reason':'公司規定與勞基法不符。','source_ids':['LAW-32-1'],'missing':[],'question':''}]}
                return {'claims':[{'claim':'加班只能補休','verdict':False,'source_ids':['LAW-32-1']}]}
        model=Model()
        result=analyze('主管說加班只能補休，我還沒有同意。','C','hours',model=model)
        self.assertEqual(model.calls,3)
        self.assertEqual(result['claims'][0]['verdict'],'與來源不符')
        self.assertNotIn('公司規定與勞基法不符',result['claims'][0]['reason'])
        self.assertTrue(result['claims'][0]['excerpts'])

    def test_disagreement_abstains_instead_of_publishing_a_confident_label(self):
        class Model:
            metrics=[]
            model='test'
            backend='test'
            calls=0
            def chat(self,system,user,schema=None):
                self.calls+=1
                if self.calls==1:return {'claims':['加班只能補休'],'facts':[],'missing':[]}
                if self.calls==2:return {'claims':[{'claim':'加班只能補休','verdict':'refuted','reason':'換補休需要勞工意願。','source_ids':['LAW-32-1'],'missing':[],'question':''}]}
                return {'claims':[{'claim':'加班只能補休','verdict':True,'source_ids':['LAW-32-1']}]}
        result=analyze('主管說加班只能補休，我未同意。','C','hours',model=Model())
        claim=result['claims'][0]
        self.assertEqual(claim['verdict'],'資訊不足')
        self.assertEqual(claim['uncertainty_reason'],'model_disagreement')
        self.assertEqual(claim['missing'],[])

if __name__=='__main__': unittest.main()

