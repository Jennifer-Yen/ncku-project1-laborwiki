import unittest

from laborwiki.engine import KnowledgeBase
from laborwiki.model import LocalModel
from laborwiki.pipeline import analyze, checked_claims


class BoundaryTests(unittest.TestCase):
    def test_knowledge_baseline_has_no_source_only_system_constraint(self):
        class Model:
            metrics=[]
            model='boundary-test'
            backend='test'
            captured=''
            def chat(self,system,user,schema=None):
                self.captured=system
                return {'claims':[{'claim':'正常工時每週40小時','verdict':'supported','reason':'一般正常工時的法定標準為每週40小時。','source_ids':[],'missing':[],'question':''}]}
        model=Model()
        result=analyze('核心主張：一般正常工時每週40小時。','A',model=model)
        self.assertEqual(result['evidence'],[])
        self.assertEqual(result['claims'][0]['verdict'],'有依據')
        self.assertNotIn('只依參考資料',model.captured)
        self.assertIn('既有的知識',model.captured)

    def test_cloud_model_endpoint_is_rejected(self):
        with self.assertRaises(ValueError):
            LocalModel(base_url="https://example.com/v1")

    def test_fabricated_or_news_citation_cannot_support_verdict(self):
        kb = KnowledgeBase()
        output = {"claims": [{"claim": "測試", "verdict": "有依據", "reason": "新聞這樣說", "source_ids": ["FAKE", "NEWS-PT-20260731"]}]}
        result = checked_claims(output, kb.sources)
        self.assertEqual(result[0]["verdict"], "資訊不足")
        self.assertEqual(result[0]["source_ids"], [])

    def test_preview_never_claims_model_generated_verdict(self):
        result = analyze("主管說試用期可以隨時解僱", "preview")
        self.assertFalse(result["generated"])
        self.assertEqual(result["claims"][0]["verdict"], "未判定")

    def test_empty_or_oversized_input_rejected(self):
        for text in ("", "文" * 5001):
            with self.assertRaises(ValueError):
                analyze(text, "preview")

    def test_c_pipeline_preserves_distinct_judicial_sources(self):
        # External model boundary stub; no internal implementation is mocked.
        class Model:
            metrics = []
            model = "boundary-test"
            backend = "test"
            def chat(self, system, user, schema=None):
                if "最多3項" in system and "不判斷法律對錯" in system:
                    return {"claims": ["試用期可任意解僱"], "missing": ["考核事實"]}
                return {"claims": [{"claim": "試用期可任意解僱", "verdict": "資訊不足", "reason": "須確認約定、考核與權利濫用", "source_ids": ["JUD-PROB-161"], "missing": ["考核事實"]}]}
        result = analyze("試用期沒過可以隨時開除嗎？", "C", model=Model())
        self.assertTrue(result["generated"])
        self.assertEqual(result["claims"][0]["source_ids"], ["JUD-PROB-161"])
        self.assertNotIn("news", {s["kind"] for s in result["evidence"]})

    def test_invalid_classification_is_not_disguised_as_abstention(self):
        with self.assertRaises(ValueError):
            checked_claims({"claims": [{"verdict": "有依據或與來源不符或資訊不足"}]}, [])

    def test_inverted_label_and_explicit_rejection_is_reported_as_error(self):
        output = {"claims": [{"claim": "兼職沒有特休", "verdict": "有依據", "reason": "主管說法不成立", "source_ids": ["LAW-38"]}]}
        with self.assertRaises(ValueError):
            checked_claims(output, KnowledgeBase().sources)


if __name__ == "__main__":
    unittest.main()
