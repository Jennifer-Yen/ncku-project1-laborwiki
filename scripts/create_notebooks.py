"""Create portable notebooks. Runtime code uses the Python standard library."""
import json
from pathlib import Path
import uuid

ROOT = Path(__file__).resolve().parent.parent


def md(text):
    return {"cell_type": "markdown", "id": uuid.uuid4().hex[:8], "metadata": {}, "source": text.splitlines(keepends=True)}


def code(text):
    return {"cell_type": "code", "id": uuid.uuid4().hex[:8], "metadata": {}, "source": text.splitlines(keepends=True), "execution_count": None, "outputs": []}


SETUP = '''from pathlib import Path
import sys, json, os
MODEL_NAME = 'qwen3:8b'  # A/B/C使用同一模型；需較快回應可改為qwen3:4b。

# 本機：在專案根目錄或 notebooks 內開啟。
# Colab：先上傳 laborwiki-prototype.zip 到 /content，再執行本格。
def find_project():
    for path in [Path.cwd(), *Path.cwd().parents]:
        if (path / 'laborwiki/engine.py').exists():
            return path
    archives = list(Path.cwd().glob('laborwiki-prototype.zip'))
    if archives:
        import zipfile
        target = Path.cwd() / 'laborwiki_project'
        target.mkdir(exist_ok=True)
        with zipfile.ZipFile(archives[0]) as z:
            for member in z.infolist():
                if not (target / member.filename).resolve().is_relative_to(target.resolve()):
                    raise ValueError('不安全的壓縮檔路徑')
            z.extractall(target)
        return target
    raise FileNotFoundError('請在專案目錄開啟，或先上傳 laborwiki-prototype.zip 到目前目錄。')

PROJECT_ROOT = find_project()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from laborwiki.engine import KnowledgeBase
from laborwiki.model import LocalModel
from laborwiki.pipeline import analyze
kb = KnowledgeBase()
print('專案：', PROJECT_ROOT)
print('來源數：', len(kb.sources))
'''


def save(name, cells):
    dest = ROOT / "notebooks"
    dest.mkdir(exist_ok=True)
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python", "version": "3.10"}}, "nbformat": 4, "nbformat_minor": 5}
    (dest / name).write_text(json.dumps(notebook, ensure_ascii=False, indent=2), encoding="utf-8")


save("Project1A_LaborWiki.ipynb", [
    md('''# Project NCKU 1A｜台灣勞動權益 LLM Wiki

**研究雛型：從職場對話拆解主張，查證法規與案例。**

- 工讀／部分工時、試用期、工時／加班。
- 法規與官方資料用於規則查核；法院判決保留案情與見解差異；新聞僅供討論。
- 本機 Qwen3（依 MODEL_NAME 選4B或8B）/ Ollama；亦支援本機 LM Studio。沒有雲端備援。
- 初版來源是 AI 助手依原文整理的摘要，非完整法律與判決庫；資料快照 2026-11-20。
- 主張、引用與簡短理由是可檢查工作紀錄，不展示內部思考鏈。

## 1. 開啟專案
本機直接使用隨附專案。Colab 必須先上傳專案 zip；Colab 的 localhost 是雲端機器，不是你的 Windows 電腦。免費雲端 Colab 可跑離線檢索；要使用本機 Ollama 請用本機 Jupyter，或自行連接 Colab local runtime。這份 notebook 不會偷偷開外網隧道或下載模型。
'''),
    code(SETUP),
    md('''## 2. 資料來源與層級
所有條目保留 URL、資料日期、收錄方式、適用限制。下列來源目錄與網頁使用相同檔案。'''),
    code('''from collections import Counter
print(Counter(s['kind'] for s in kb.sources))
for s in kb.sources:
    print(s['id'], s['title'], s['date'])
    print('  ', s['url'])
    print('  收錄：', s['coverage'])
'''),
    md('''## 3. 瀏覽可追溯 Wiki
初版頁面由 AI 助手依公開資料整理。可用 `python scripts/build_wiki.py --local-model` 呼叫本機模型新增摘要；該摘要仍須核對。'''),
    code('''topic = 'probation'  # part_time / probation / hours
print((PROJECT_ROOT / 'wiki' / f'{topic}.md').read_text(encoding='utf-8'))
'''),
    md('''## 4. 離線 RAG 的檢索步驟
目前採中文字元 n-gram TF-IDF 向量與餘弦相似度，沒有下載神經 Embedding 模型。這是可在本機直接執行的檢索基線。相似度只代表相關性，不能證明法律結論正確。'''),
    code('''question = '公司說試用期不合格就可以任意開除，也不需要提出考核事實。'
preview = analyze(question, variant='preview', kb=kb)
print(preview['message'])
for source in preview['evidence']:
    print(source['id'], source['kind'], source['score'], source['text'])
    print('限制：', source['caveat'])
'''),
    md('''## 5. 本機模型狀態
先在 Windows 執行 `scripts/start_model.ps1`。模型安裝是獨立步驟，不包含在提交 zip。'''),
    code('''local_model = LocalModel(model=MODEL_NAME)
model_status = local_model.status()
print(json.dumps(model_status, ensure_ascii=False, indent=2))
'''),
    md('''## 6. 執行完整查證
改成 `RUN_LOCAL_LLM = True` 才呼叫模型。CPU 可能需數分鐘。來源摘要也是待核對資料；模型複查不是法律專家認證。'''),
    code('''RUN_LOCAL_LLM = False
if RUN_LOCAL_LLM:
    if not model_status['ready']:
        raise RuntimeError(f'請先啟動本機模型並下載 {MODEL_NAME}')
    result = analyze(question, variant='C', model=local_model, kb=kb)
    print(json.dumps(result, ensure_ascii=False, indent=2))
else:
    print('未執行模型；上方檢索預覽不是 LLM 查證結果。')
'''),
    md('''## 7. 啟動同一套展示網頁
在本機執行下格後，開啟 http://127.0.0.1:8765 。Colab 雲端不會自動公開你的本機服務。'''),
    code('''START_WEB = False
if START_WEB:
    import subprocess
    web_process = subprocess.Popen([sys.executable, str(PROJECT_ROOT / 'server.py')], cwd=PROJECT_ROOT, env={**os.environ, 'LABORWIKI_MODEL': MODEL_NAME})
    print('http://127.0.0.1:8765')
else:
    print('也可在終端機執行：python server.py')
'''),
    md('''## 8. 引用與 AI 使用揭露
課程概念：LLM Wiki、RAG、metadata、Reflection。AI 助手協助需求規劃、程式、來源摘要與開發案例；公開法規、官方問答、判決與新聞連結保留於 data/sources.json。新聞未轉載全文。法院判決未確認是否確定，不能推廣成通則。這是可展示雛型；PDF 報告與影片依使用者指示暫未製作。''')
])
from project1b_notebook import build
build(ROOT, md, code, SETUP, save)
print('Notebooks created')
