import unittest

from laborwiki.engine import KnowledgeBase


class RetrievalTests(unittest.TestCase):
    def test_news_is_never_legal_evidence_and_probation_has_case_context(self):
        kb = KnowledgeBase()
        result = kb.search("試用期沒過，公司可以隨時解僱不用任何理由嗎？", limit=5)
        self.assertTrue(result)
        self.assertNotIn("news", {row["kind"] for row in result})
        self.assertIn("judgment", {row["kind"] for row in result})


if __name__ == "__main__":
    unittest.main()

class GroundingTests(unittest.TestCase):
    def test_excerpt_is_literal_and_cited_and_preserves_conditions(self):
        from laborwiki.engine import grounded_excerpts
        source={'id':'S','kind':'official','text':'一般規則另有說明。補休須經勞工意願並經雇主同意。期限屆滿未補休者應給工資。'}
        excerpts=grounded_excerpts('補休需要同意嗎？',[source,{'id':'N','kind':'news','text':'新聞說什麼'}],['S','N'])
        self.assertEqual(len(excerpts),1)
        self.assertEqual(excerpts[0]['source_id'],'S')
        self.assertIn(excerpts[0]['text'],source['text'])
        self.assertIn('雇主同意',excerpts[0]['text'])
        self.assertEqual(grounded_excerpts('補休',[source],[]),[])
