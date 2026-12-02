"""Build inspectable wiki pages from the source registry, optionally rewrite locally."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from laborwiki.engine import KnowledgeBase, KINDS, ROOT, TOPICS
from laborwiki.model import LocalModel


def build(use_model=False):
    kb = KnowledgeBase()
    dest = ROOT / "wiki"
    dest.mkdir(exist_ok=True)
    for topic, title in TOPICS.items():
        sources = [s for s in kb.sources if topic in s["topics"]]
        text = f"# {title}\n\n資料快照：2026-11-20。初版由本次AI助手依公開資料整理，未經法律專家審閱。\n\n本頁是來源導覽，不取代原文。新聞僅供討論；個案判決須確認案情與審級。\n"
        if use_model:
            result = LocalModel().chat('依所附資料整理繁體中文勞動Wiki。不得創造來源。區分法規、行政說明、判決差異與新聞。只輸出JSON。', json.dumps(sources, ensure_ascii=False), schema={"type": "object", "properties": {"overview": {"type": "string"}}, "required": ["overview"], "additionalProperties": False})
            text += "\n## 本機模型整理\n\n" + str(result.get("overview", "")) + "\n\n此段為本機模型草稿，來源清單如下；請人工核對。\n"
        for kind, label in KINDS.items():
            if not any(s['kind'] == kind for s in sources):
                continue
            text += f"\n## {label}\n"
            for s in sources:
                if s["kind"] != kind:
                    continue
                text += f"\n### [{s['id']}] {s['title']}\n\n{s['text']}\n\n適用限制：{s['caveat']}\n\n資料日期：{s['date']}；核對日：{s['verified_on']}\n\n收錄方式：{s['coverage']}\n\n原始來源：{s['url']}\n"
        text += "\n## 相關主題\n\n" + "\n".join(f"- [{v}]({k}.md)" for k, v in TOPICS.items() if k != topic)
        (dest / f"{topic}.md").write_text(text, encoding="utf-8")
    (dest / "index.md").write_text("# 台灣勞動權益 LLM Wiki\n\n" + "\n".join(f"- [{v}]({k}.md)" for k, v in TOPICS.items()), encoding="utf-8")
    print("Wiki ready:", dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-model", action="store_true", help="明確選用本機模型重寫摘要；預設僅重建可追溯來源頁")
    build(parser.parse_args().local_model)
