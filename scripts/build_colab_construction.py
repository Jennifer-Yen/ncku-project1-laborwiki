"""Author a transparent, self-contained source construction notebook."""
from pathlib import Path
import json,hashlib,uuid
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables/submission'
simple=json.loads((OUT/'Project1A_Colab_簡單互動應用.ipynb').read_text(encoding='utf-8'))
cells=[]
def md(text):cells.append({'cell_type':'markdown','id':uuid.uuid4().hex[:8],'metadata':{},'source':text.splitlines(keepends=True)})
def code(text):cells.append({'cell_type':'code','id':uuid.uuid4().hex[:8],'metadata':{},'source':text.splitlines(keepends=True),'execution_count':None,'outputs':[]})
def writefile(path):
    text=(ROOT/path).read_text(encoding='utf-8')
    # IPython %%writefile ensures a final newline. Make it explicit so the
    # visible cell, written file, and expected digest agree on Colab too.
    if not text.endswith('\n'):text+='\n'
    code('%%writefile '+path+'\n'+text)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

md('''# Project 1A 勞動有據完整建置過程

本檔為主要繳交 Notebook（互動式程式筆記本）。由空白目錄開始，逐步建立來源資料、知識頁、檢索器、模型介面、多階段查證流程與完整網頁程式；不是解開一包看不見的程式後直接呼叫。

原本的操作體驗版另存為 `Project1A_Colab_簡單互動應用.ipynb`。1B 的正式效能實驗及統計仍放在 `Project1B_Colab.ipynb`，不混進產品網頁。

**資料為 2026 年 11 月 20 日的選編快照，不是執行當天自動更新的法律資料庫。**13 筆資料是來源摘要，不是完整法規或全部判決。新聞只供背景討論；裁判保留個案限制。

閱讀順序：環境 → 來源 → 檢索程式 → 建立 Wiki → 實際檢索 → 本機模型 → 一般 RAG → 完整流程 → 網頁程式與啟動 → 打包與揭露。

「一般 RAG」與「完整流程」不是互斥功能：完整流程包含 RAG，再加主張拆解及獨立來源複查。本檔保留兩者以說明建置與差異；最終網站只提供完整查詢入口。
''')
md('''## 1 環境與執行選項

RAG（Retrieval-Augmented Generation，檢索增強生成）指先檢索資料，再交由 LLM（Large Language Model，大型語言模型）回答。TF-IDF（Term Frequency–Inverse Document Frequency，詞頻與逆文件頻率）用文字片段的出現頻率計算相關程度，本案不是神經語意嵌入。

第一次啟動模型需安裝官方 Ollama、解壓縮工具及下載約 5.2 GB 的 Qwen3 8B。免費 CPU（Central Processing Unit，中央處理器）很慢，先前一題完整查證曾耗時約 14 分 19 秒；本檔會各做一次 B、C，可能更久。不會自動購買資源或使用付費模型 API（Application Programming Interface，應用程式介面）。只查看建置及檢索時，可將 RUN_MODEL 改為 False；此時不會冒稱已生成模型回答。

`%%writefile` 是 Jupyter／Colab 寫入檔案的指令；下方每個檔案的完整內容均直接顯示。Colab 是 Google 雲端，不是作者原本的 Windows 電腦，請使用虛構情境。
''')
code('''from pathlib import Path
import os, sys, json, hashlib, subprocess, textwrap, time, platform, shutil

IN_COLAB = 'google.colab' in sys.modules or Path('/content').exists()
PROJECT_ROOT = (Path('/content') if IN_COLAB else Path.cwd()) / 'laborwiki_project1a_build'
BUILD_STARTED_AT=time.monotonic()
INITIAL_ENVIRONMENT={'runtime':'Colab' if IN_COLAB else 'local','python':platform.python_version(),'platform':platform.system(),'cpu_count':os.cpu_count(),'project_directory_preexisting':PROJECT_ROOT.exists(),'ollama_preinstalled':shutil.which('ollama') is not None}
PROJECT_ROOT.mkdir(parents=True,exist_ok=True)
for directory in ['data','wiki','laborwiki','scripts','web','outputs']:
    (PROJECT_ROOT/directory).mkdir(exist_ok=True)
os.chdir(PROJECT_ROOT)
sys.path.insert(0,str(PROJECT_ROOT))
MODEL_NAME = 'qwen3:8b'
RUN_MODEL = True  # 改為 False 可先檢查不需模型的建置部分。
START_LOCAL_WEB_SERVER = False  # 僅供本機 Python／自有執行階段使用。
PUBLIC_WEB_URL = ''  # 確認並完成正式部署後再填真實網址，不預填不存在的網址。
DOWNLOAD_SOURCE_ZIP = False
print('本次建置位置：',PROJECT_ROOT)
print('本次執行環境：','Colab 雲端' if IN_COLAB else '本機 Python')
print('初始環境紀錄：',json.dumps(INITIAL_ENVIRONMENT,ensure_ascii=False))
''')
md('''## 2 建立可追溯的來源登錄

每筆資料保存識別碼、原始網址、資料日期、核對日、摘要與限制。來源分法規、官方說明、法院裁判、新聞。原文連結供核對，這個步驟沒有自動爬取最新網頁，也沒有讓模型重新編造法律資料。

JSON（JavaScript Object Notation，JavaScript 物件表示法）是下方使用的結構化文字格式。
''')
hashes={}
hashes['data/sources.json']=writefile('data/sources.json')
code('''sources=json.loads((PROJECT_ROOT/'data/sources.json').read_text(encoding='utf-8'))
assert len(sources)==13
assert len({s['id'] for s in sources})==len(sources)
assert all(all(k in s for k in ['id','kind','title','url','text','caveat','verified_on']) for s in sources)
kind_names={'law':'法規','official':'官方說明','judgment':'法院裁判','news':'新聞參考'}
for s in sources:
    print(s['id'],'｜',kind_names[s['kind']],'｜',s['title'])
    print('原站：',s['url'])
print('附短原文節錄的來源：',sum(bool(s.get('original_excerpt')) for s in sources),'筆')
''')
md('''## 3 實作檢索器

下方是實際專案的完整檢索程式。`tokens` 將中文字串切成一至三字片段；`KnowledgeBase` 建立詞頻與逆文件頻率；`search` 用餘弦相似度排序。法規判斷預設只檢索法規、官方說明及裁判；新聞由另一個方法取得，避免以新聞替代法律依據。

先建立核心模組，下一節再建立 Wiki；建立 Wiki 前，檢索器可從來源摘要初始化，不需先下載模型。
''')
hashes['laborwiki/__init__.py']=writefile('laborwiki/__init__.py')
hashes['laborwiki/engine.py']=writefile('laborwiki/engine.py')
md('''## 4 建立模型介面與 Wiki 知識頁

下方 `LocalModel` 對接 Ollama 本機服務。模型端點只允許執行階段自己的回送位址，不把請求偷偷改送付費雲端服務。生成溫度為 0、亂數種子為 42，仍不保證跨硬體逐字相同。

Wiki 建置程式將同一批來源分成工讀／部分工時、試用期、工時／加班三頁，保留每筆來源與限制。此處採可重現的資料整理，不需要模型重寫摘要。
''')
hashes['laborwiki/model.py']=writefile('laborwiki/model.py')
hashes['scripts/build_wiki.py']=writefile('scripts/build_wiki.py')
code('''subprocess.run([sys.executable,'scripts/build_wiki.py'],cwd=PROJECT_ROOT,check=True)
for name in ['index','part_time','probation','hours']:
    path=PROJECT_ROOT/'wiki'/f'{name}.md'
    assert path.exists()
    print(path.name,'：',len(path.read_text(encoding='utf-8')),'字元')
print('\\n知識頁片段：\\n'+(PROJECT_ROOT/'wiki/part_time.md').read_text(encoding='utf-8')[:1100])
''')
md('''## 5 建立索引並實際檢索

重建知識頁後才重新建立檢索索引。這個步驟是真實的詞彙檢索，不呼叫大型語言模型，不把檢索分數當成法律正確率。
''')
code('''from laborwiki.engine import KnowledgeBase
from laborwiki.model import LocalModel
kb=KnowledgeBase()
TEST_TEXT='核心主張：在適用勞基法的一般平日加班情況，雇主可以不經勞工同意，強迫只能換補休。只核對這個一般規則。'
evidence=kb.search(TEST_TEXT,limit=6,topic='all')
assert evidence
for rank,s in enumerate(evidence,1):
    print(f"第{rank}筆｜{s['id']}｜相關分數{s['score']:.4f}｜{s['title']}")
    print(textwrap.fill(s['text'],width=44))
    print('適用限制：',s['caveat'])
    print('原始來源：',s['url'],'\\n')
''')
md('''## 6 實作一般 RAG 與完整查證流程

以下完整程式包含兩種流程：B 是「檢索 → 依來源回答」；C 是「主張拆解 → 檢索 → 初稿 → 獨立來源複查」。C 已包含 B 的檢索核心。複查仍是同一模型的另次呼叫，不是法律專家審查；若初稿與複查不一致，依既定規則保留為資訊不足。

這是可檢查的處理步驟，不擷取或揭露模型內部思考鏈（Chain-of-Thought，逐步推理表達）。主張、已知背景及缺漏資訊是對外可核對的中間資料。

程式保留原專案 A 基準版本，以配合 1B 重現；本節展示 B 與 C，不在網站加入研究比較選單。
''')
hashes['laborwiki/pipeline.py']=writefile('laborwiki/pipeline.py')
code('''from laborwiki.pipeline import analyze

def show_result(result):
    for claim in result['claims']:
        print('待查說法：',claim['claim'])
        print('判斷：',claim['verdict'])
        print('來源說明：\\n'+textwrap.fill(claim['reason'],width=44))
        if claim['missing']:print('尚需確認：','；'.join(claim['missing']))
        for source in result['evidence']:
            if source['id'] in claim['source_ids']:
                print('出處：',source['title'],source['url'])
        print()
    print('完整流程耗時：',result['elapsed_seconds'],'秒')
''')
md('''## 7 安裝並啟動本次執行階段的模型

使用 [Ollama 官方安裝方式](https://docs.ollama.com/linux) 與 [Qwen3 8B 模型](https://ollama.com/library/qwen3:8b)。Colab 展示的單次呼叫等待上限為 900 秒；1B 封存本機實驗仍是原本的 240 秒。下方不會覆寫正式實驗或使用雲端 API 金鑰。
''')
code(''.join(simple['cells'][6]['source']))
code('''model=ensure_model() if RUN_MODEL else None
if model is None:print('已略過模型下載與生成，只完成程式、來源及檢索建置。')
''')
md('''## 8 執行一般 RAG

來源已由檢索器找到，B 版本會將相關資料與原主張交給模型，一次產生有來源的回答。此示範為新的執行紀錄，不是 1B 正式成績。
''')
code('''if model is not None:
    result_b=analyze(TEST_TEXT,'B',topic='all',model=model,kb=kb,progress=lambda s:print(s,flush=True))
    show_result(result_b)
    (PROJECT_ROOT/'outputs/build-demo-B.json').write_text(json.dumps(result_b,ensure_ascii=False,indent=2),encoding='utf-8')
else:print('模型尚未啟用，沒有產生B版回答。')
''')
md('''## 9 執行完整流程並查看中間資料

同一輸入交給 C，觀察主張拆解、初稿與最終結果。這些是程式的中間產物，不能當成模型內部推理的真實逐字紀錄。兩版不一定看到完全相同的來源子集，也不能以一次展示就證明 C 優於 B；正式分析見 1B。
''')
code('''if model is not None:
    demo_result=analyze(TEST_TEXT,'C',topic='all',model=model,kb=kb,progress=lambda s:print(s,flush=True))
    print('\\n主張與背景拆解：')
    print(json.dumps(demo_result['decomposition'],ensure_ascii=False,indent=2))
    print('\\n初稿的結構化資料：')
    print(json.dumps(demo_result['draft_claims'],ensure_ascii=False,indent=2))
    print('\\n來源複查後的最終結果：')
    show_result(demo_result)
    (PROJECT_ROOT/'outputs/build-demo-C.json').write_text(json.dumps(demo_result,ensure_ascii=False,indent=2),encoding='utf-8')
else:print('模型尚未啟用，沒有產生C版回答。')
''')
md('''## 10 建立網頁與後端服務

以下逐檔建立最終網站的 HTML（Hypertext Markup Language，超文字標記語言，描述頁面結構）、CSS（Cascading Style Sheets，階層式樣式表，設定外觀）、JavaScript（網頁互動程式）與 Python 服務。查詢請求進入 `/api/analyze`，由後端呼叫同一套查證程式；不是純靜態頁面就能自行執行 8B 模型。

網頁只呈現查詢、資料與待補充資訊，1B 比較及評估留在 Notebook。
''')
for path in ['web/index.html','web/styles.css','web/app.js','server.py']:
    if not (ROOT/path).exists() and path=='web/styles.css':path='web/style.css'
    md('### '+path)
    hashes[path]=writefile(path)
md('''## 11 網頁連結與執行範圍

本機啟動後的網站是 `http://127.0.0.1:8765/`，只有同一臺電腦能直接開啟；不是老師可從另一臺電腦使用的公開網址。

GitHub 提供程式倉庫；[GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) 是靜態網站託管，不會自動代跑本案 Python／Ollama 後端。公開的真實 AI 網頁仍需另外部署推論服務。

[Colab 官方規範](https://research.google.com/colaboratory/faq.html) 對免費執行階段以外部網頁介面為主要操作方式設有限制，且執行階段會中止；因此本檔不把免費 Colab 當成持續公開的網站主機，也不自動開公開通道。Colab 內的即時應用請使用下一節筆記本表單或簡單互動版。

目前採 [GitHub公開專案](https://github.com/Jennifer-Yen/ncku-project1-laborwiki) 提供下載；[本機demo啟動說明](https://github.com/Jennifer-Yen/ncku-project1-laborwiki/blob/main/docs/LOCAL_DEMO.md) 保留原網頁，直接提問則使用本筆記本表單或 [簡單互動應用Colab](https://colab.research.google.com/github/Jennifer-Yen/ncku-project1-laborwiki/blob/main/deliverables/submission/Project1A_Colab_%E7%B0%A1%E5%96%AE%E4%BA%92%E5%8B%95%E6%87%89%E7%94%A8.ipynb)。未另部署常駐AI網站，`PUBLIC_WEB_URL`保持空白，不預填不存在的網址。
''')
code('''from IPython.display import display,HTML
import html,urllib.request,time

if PUBLIC_WEB_URL:
    if not PUBLIC_WEB_URL.startswith('https://'):raise ValueError('正式網址應使用https://，請先確認已部署。')
    display(HTML('<a target="_blank" rel="noopener" href="'+html.escape(PUBLIC_WEB_URL,quote=True)+'">開啟已設定的公開展示網頁</a>'))
else:
    print('尚未設定公開部署網址。程式倉庫連結與公開AI網站連結是兩件事。')

if START_LOCAL_WEB_SERVER and IN_COLAB:
    print('目前是Colab：不啟動對外網站，請使用筆記本內表單，或下載專案至本機執行。')
elif START_LOCAL_WEB_SERVER:
    env=os.environ.copy();env['LABORWIKI_MODEL']=MODEL_NAME
    log=open(PROJECT_ROOT/'outputs/web-server.log','ab')
    flags={'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}
    web_process=subprocess.Popen([sys.executable,'server.py','--port','8765'],cwd=PROJECT_ROOT,env=env,stdout=log,stderr=log,**flags)
    for attempt in range(30):
        if web_process.poll() is not None:raise RuntimeError('網站啟動失敗，請查看outputs/web-server.log，或確認8765埠是否已被使用。')
        try:
            with urllib.request.urlopen('http://127.0.0.1:8765/api/sources',timeout=1) as response:
                assert len(json.load(response))==13
            break
        except OSError:time.sleep(.5)
    else:raise RuntimeError('網站未就緒，請查看web-server.log。')
    display(HTML('<a target="_blank" href="http://127.0.0.1:8765/">開啟這臺電腦的勞動有據網頁</a>'))
else:print('已建置完整網頁檔案；尚未啟動網站服務。')
''')
md('''## 12 在 Notebook 內互動查詢

以下表單使用同一份資料與完整流程，直接在筆記本內執行。這不是對外持續上線的網站。若前面略過模型，本表單按下查證時才安裝及下載模型。
''')
code(''.join(simple['cells'][11]['source']))
md('''## 13 核對來源程式版本並打包

SHA-256（Secure Hash Algorithm 256-bit，256位元安全雜湊演算法）用於檢查重建檔案是否與原專案一致；它不表示內容獲法律專家認證。本建置版先將跨作業系統的換行統一為 LF；以 `%%writefile` 寫入的檔案明確保留結尾換行，與 IPython／Colab 的寫檔語意一致，再核對文字內容雜湊。Wiki 依實際建置內容核對。1B 的原始封存位元組雜湊仍保留於 1B，不改寫正式實驗。以下驗證核心程式、來源與重建的 Wiki，再輸出可下載的網站原始碼壓縮檔，不包含模型權重。
''')
expected={**hashes,**{str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_text(encoding='utf-8').encode('utf-8')).hexdigest() for p in (ROOT/'wiki').glob('*.md')}}
code('''EXPECTED_HASHES = '''+repr(expected)+'''
for name,expected in EXPECTED_HASHES.items():
    actual=hashlib.sha256((PROJECT_ROOT/name).read_text(encoding='utf-8').encode('utf-8')).hexdigest()
    assert actual==expected,'重建結果不一致：'+name
print('來源、Wiki、檢索、模型介面、完整流程與網頁程式均校驗通過。')

validation={'runtime':INITIAL_ENVIRONMENT,'model_enabled':RUN_MODEL,'source_count':len(kb.sources),'text_hashes_checked':len(EXPECTED_HASHES),'rebuilt_files_match':True,'fresh_directory':not INITIAL_ENVIRONMENT['project_directory_preexisting'],'expected_demo_verdict':'與來源不符','formal_1b_rerun':False}
if model is not None:
    for result in [result_b,demo_result]:
        assert result['claims'] and result['evidence'],'模型結果缺少主張或來源'
        assert all(c['verdict'] in ['有依據','與來源不符','資訊不足'] for c in result['claims'])
    assert demo_result['decomposition'] and demo_result['draft_claims'],'完整流程缺少拆解或初稿'
    tag=next(t for t in model.request('/api/tags')['models'] if t['name']==MODEL_NAME)
    validation['model_digest']=tag['digest']
    validation['model_name']=MODEL_NAME
    validation['B']={'verdicts':[c['verdict'] for c in result_b['claims']],'elapsed_seconds':result_b['elapsed_seconds']}
    validation['C']={'verdicts':[c['verdict'] for c in demo_result['claims']],'elapsed_seconds':demo_result['elapsed_seconds'],'decomposition_present':True,'draft_present':True}
    validation['expected_verdict_observed']=all(v=='與來源不符' for result in [result_b,demo_result] for v in [c['verdict'] for c in result['claims']])
    validation['status']='completed_with_real_B_and_C_inference'
else:
    validation['status']='construction_only_models_skipped'
validation['total_build_seconds']=round(time.monotonic()-BUILD_STARTED_AT,2)
(PROJECT_ROOT/'outputs/build-validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
print('完整建置驗收紀錄：')
print(json.dumps(validation,ensure_ascii=False,indent=2))

import zipfile
archive_path=PROJECT_ROOT.parent/'LaborWiki_SourceBuild.zip'
with zipfile.ZipFile(archive_path,'w',zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(PROJECT_ROOT.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts and path.suffix!='.log':
            archive.write(path,path.relative_to(PROJECT_ROOT).as_posix())
print('可下載專案：',archive_path)
print('本機啟動：先將LABORWIKI_MODEL設為qwen3:8b，再執行python server.py。')
if DOWNLOAD_SOURCE_ZIP and IN_COLAB:
    from google.colab import files
    files.download(str(archive_path))
''')
md('''## 14 個人貢獻與 AI 協助揭露草稿

繳交者提出臺灣勞動權益的方向、確認三主題、官方資料優先及裁判例外的需求，決定採本機模型並要求改善介面與可重現的建置流程。ChatGPT／Codex 協助來源整理、程式、Wiki、測試情境、數據分析及文件草稿。Qwen3 是實際回答的模型，與開發助手角色不同。

來源摘要及參考標準含 AI 協助，未經法律專家獨立標註；繳交者須核閱實際分工、來源及最終報告。完整 APA 參考文獻見 `Project1A_Report.docx`；本檔各筆原始資料均有原站網址。

本建置版由專案實作整理為可重跑的步驟，不將已完成的 1B 原始作答改寫成這次 Notebook 新產生的結果。
''')
nb={'cells':cells,'metadata':{'colab':{'name':'Project1A_Colab.ipynb'},'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'language_info':{'name':'python'},'construction_notebook':True,'source_snapshot':'2026-11-20','generated_on':'2026-12-03'},'nbformat':4,'nbformat_minor':5}
for c in cells:
    if c['cell_type']=='code':compile(''.join(c['source']).split('\n',1)[1] if ''.join(c['source']).startswith('%%writefile') and ''.join(c['source']).splitlines()[0].endswith('.py') else ('' if ''.join(c['source']).startswith('%%writefile') else ''.join(c['source'])),'notebook','exec')
(OUT/'Project1A_Colab.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding='utf-8')
print('Created full construction notebook:',len(cells),'cells; visible source files:',len(hashes))
