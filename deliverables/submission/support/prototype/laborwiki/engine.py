"""Dependency-free Chinese TF-IDF retrieval, with explicit evidence boundaries."""
from __future__ import annotations

import collections
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS = {"part_time": "工讀／部分工時", "probation": "試用期", "hours": "工時／加班"}
KINDS = {"law": "法規", "official": "官方說明", "judgment": "法院判決", "news": "新聞參考"}


def tokens(text):
    text = re.sub(r"\s+", "", text.lower())
    return collections.Counter(text[i:i + n] for n in (1, 2, 3) for i in range(max(0, len(text) - n + 1)))


def grounded_excerpts(claim, evidence, source_ids):
    """Return exact sentences from cited summaries, never generated legal rules."""
    # The curated summaries are short. Keep each complete so an exception or
    # consent condition cannot disappear through sentence selection.
    return [{'source_id': source['id'], 'text': source['text']}
            for source in evidence
            if source['id'] in source_ids and source['kind'] != 'news']


class KnowledgeBase:
    def __init__(self, path=None):
        self.sources = json.loads(Path(path or ROOT / "data/sources.json").read_text(encoding="utf-8"))
        self.by_id = {s["id"]: s for s in self.sources}
        # The browsable wiki is also the retrieval layer; source text remains the
        # independent reference used by the answer and verification stages.
        wiki_text = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "wiki").glob("*.md"))
        self.wiki_sections = {}
        for s in self.sources:
            match = re.search(r"### \[" + re.escape(s["id"]) + r"\][^\n]*\n(.*?)(?=\n### |\n## |\Z)", wiki_text, re.S)
            self.wiki_sections[s["id"]] = match.group(1).strip() if match else s["text"]
        self.counts = {s["id"]: tokens(s["title"] + self.wiki_sections[s["id"]]) for s in self.sources}
        df = collections.Counter(t for c in self.counts.values() for t in c)
        self.idf = {t: math.log((1 + len(self.sources)) / (1 + count)) + 1 for t, count in df.items()}

    def search(self, query, limit=6, topic="all", kinds=None):
        if not query.strip():
            return []
        q = tokens(query)
        def vector(c):
            return {t: (1 + math.log(v)) * self.idf.get(t, 1) for t, v in c.items()}
        qv = vector(q)
        qnorm = math.sqrt(sum(v * v for v in qv.values())) or 1
        allowed = set(kinds or ("law", "official", "judgment"))
        result = []
        for s in self.sources:
            if s["kind"] not in allowed or (topic != "all" and topic not in s["topics"]):
                continue
            v = vector(self.counts[s["id"]])
            norm = math.sqrt(sum(x * x for x in v.values())) or 1
            score = sum(x * v.get(t, 0) for t, x in qv.items()) / (qnorm * norm)
            result.append({**s, "wiki_excerpt": self.wiki_sections[s["id"]], "score": round(score, 4)})
        result.sort(key=lambda s: s["score"], reverse=True)
        selected = [s for s in result if s["score"] > 0.015][:limit]
        # A probation termination question must surface judicial nuance when cases are enabled.
        if "judgment" in allowed and "試用" in query and any(t in query for t in ("解僱", "解雇", "開除", "終止", "沒過", "理由")):
            case = next((s for s in result if s["kind"] == "judgment"), None)
            if case and case not in selected:
                selected = (selected[:max(0, limit - 1)] + [case])
        return selected

    def news(self, query="", topic="all"):
        return self.search(query or "勞工工讀加班減班", limit=10, topic=topic, kinds=["news"])

    def wiki(self):
        return [{"id": k, "title": v, "path": f"wiki/{k}.md", "sources": [s for s in self.sources if k in s["topics"]]} for k, v in TOPICS.items()]

    def preview(self, text, topic="all"):
        evidence = self.search(text, topic=topic)
        return {"mode": "retrieval_preview", "generated": False, "message": "這是本機資料檢索預覽；尚未呼叫模型，不提供自動法律判定。", "claims": [{"claim": text, "verdict": "未判定", "reason": "請閱讀相關來源，或連接本機模型執行完整查證。", "source_ids": [s["id"] for s in evidence], "missing": []}], "evidence": evidence, "news": self.news(text, topic), "steps": ["接收情境", "本機 TF-IDF 字元向量檢索", "列出原始來源摘要與判決限制"], "retriever": "Chinese character n-gram TF-IDF cosine (local; not neural embeddings)"}
