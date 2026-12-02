"""Create self-contained notebooks; frozen experiment assets are never edited."""
import base64
import hashlib
import io
import json
from pathlib import Path
import uuid
import zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables/submission'
OUT.mkdir(parents=True,exist_ok=True)
buffer=io.BytesIO()
paths=[]
for folder in ('laborwiki','data','wiki','web'):
    paths += [p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc']
paths += [ROOT/'server.py',ROOT/'scripts/run_project1b.py',ROOT/'scripts/report_project1b.py']
paths += [p for p in (ROOT/'docs/project1b/run-20261123-v2').iterdir() if p.suffix in ('.json','.jsonl','.csv','.svg','.md')]
with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(set(paths)):
        z.writestr(p.relative_to(ROOT).as_posix(),p.read_bytes())
payload=buffer.getvalue()
b64=base64.b64encode(payload).decode()
digest=hashlib.sha256(payload).hexdigest()

def md(s):return {'cell_type':'markdown','id':uuid.uuid4().hex[:8],'metadata':{},'source':s.splitlines(keepends=True)}
def code(s):return {'cell_type':'code','id':uuid.uuid4().hex[:8],'metadata':{},'source':s.splitlines(keepends=True),'execution_count':None,'outputs':[]}

BOOTSTRAP=f'''#@title 載入程式與封存資料
from pathlib import Path
import base64, hashlib, io, json, os, sys, zipfile
# 內嵌壓縮資料僅含本專案程式、公開資料摘要與虛構測試紀錄，不含模型權重或個人對話。
EMBEDDED_BUNDLE = {b64!r}
raw = base64.b64decode(EMBEDDED_BUNDLE)
assert hashlib.sha256(raw).hexdigest() == {digest!r}, '內嵌資料校驗失敗'
IN_COLAB = 'google.colab' in sys.modules or Path('/content').exists()
PROJECT_ROOT = (Path('/content') if IN_COLAB else Path.cwd()) / 'laborwiki_submission_runtime'
PROJECT_ROOT.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    for item in archive.infolist():
        target = (PROJECT_ROOT / item.filename).resolve()
        if not target.is_relative_to(PROJECT_ROOT.resolve()):
            raise ValueError('壓縮資料路徑不安全')
    archive.extractall(PROJECT_ROOT)
sys.path.insert(0, str(PROJECT_ROOT))
from laborwiki.engine import KnowledgeBase
from laborwiki.model import LocalModel
from laborwiki.pipeline import analyze
kb = KnowledgeBase()
MODEL_NAME = 'qwen3:8b'
print('已解開獨立執行資料，來源筆數：', len(kb.sources))
print('本次執行環境：', 'Colab 雲端執行階段' if IN_COLAB else '本機 Python')
print('模型在本次執行階段運算；Colab 模式不是連線到原作者的 Windows 電腦。')
'''

RUNTIME='''import platform, shutil, subprocess, time, urllib.request
def ensure_model():
    model = LocalModel(model=MODEL_NAME, timeout=900 if IN_COLAB else 240)
    if model.status()['ready']:
        print('本次執行環境已有指定模型。')
        return model
    if not IN_COLAB or platform.system() != 'Linux':
        raise RuntimeError('請先啟動本機 Ollama 並下載 qwen3:8b；或在 Colab 雲端執行此 Notebook。')
    env = os.environ.copy()
    env.update(OLLAMA_HOST='127.0.0.1:11434', OLLAMA_MODELS='/content/laborwiki_models',
               OLLAMA_NO_CLOUD='1', OLLAMA_CONTEXT_LENGTH='8192')
    if shutil.which('ollama') is None:
        # 官方安裝腳本的新壓縮格式需要 zstd；Colab 的乾淨 CPU 執行階段未必內建。
        if shutil.which('zstd') is None:
            print('正在安裝 Ubuntu 官方套件來源的 zstd 解壓縮工具。')
            for command in (['apt-get','update','-qq'], ['apt-get','install','-y','-qq','zstd']):
                dependency = subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
                if dependency.returncode:
                    print(dependency.stdout[-2500:])
                    raise RuntimeError('zstd 安裝未完成，請檢查此執行階段的套件網路。')
        installer = PROJECT_ROOT / 'ollama-install.sh'
        urllib.request.urlretrieve('https://ollama.com/install.sh', installer)
        env['OLLAMA_VERSION'] = '0.40.16'
        print('正在從官方來源安裝 Ollama，這只影響暫存的 Colab 執行階段。')
        installed = subprocess.run(['sh', str(installer)], env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        (PROJECT_ROOT/'ollama-install.log').write_text(installed.stdout,encoding='utf-8')
        if installed.returncode:
            print(installed.stdout[-3500:])
            raise RuntimeError('官方 Ollama 安裝未完成，詳細記錄在 ollama-install.log。')
    if not model.status()['connected']:
        log = open(PROJECT_ROOT / 'ollama-colab.log', 'ab')
        process = subprocess.Popen(['ollama','serve'], env=env, stdout=log, stderr=log)
        for attempt in range(60):
            if model.status()['connected']:break
            if process.poll() is not None:raise RuntimeError('模型服務啟動失敗，請查看 ollama-colab.log。')
            time.sleep(1)
        else:raise RuntimeError('模型服務啟動逾時。')
    print('首次執行需下載約5.2 GB模型；免費CPU可能較慢，請等待此格完成。')
    pulled = subprocess.run(['ollama','pull',MODEL_NAME],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if pulled.returncode:
        print(pulled.stdout[-1600:])
        raise RuntimeError('模型下載失敗；請確認網路、可用空間與Colab執行階段狀態。')
    assert model.status()['ready'], '指定模型未就緒'
    tag = next(t for t in model.request('/api/tags')['models'] if t['name']==MODEL_NAME)
    print('本次權重識別碼：',tag['digest'])
    if tag['digest'] != '500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41':
        print('注意：目前標籤指向的權重與原實驗不同，請勿稱為完全相同模型的重跑。')
    return model
'''

GLOSSARY='''## 名詞與資料範圍

- 大型語言模型（Large Language Model, LLM）：依輸入文字產生回答的模型。
- 檢索增強生成（Retrieval-Augmented Generation, RAG）：先找相關來源，再將來源交給模型回答。
- LLM Wiki（大型語言模型輔助的知識維基）：本案整理三個勞動主題、來源與適用限制的知識頁。
- 詞頻與逆文件頻率（Term Frequency–Inverse Document Frequency, TF-IDF）：本案用中文字元片段衡量查詢與來源相關程度，並非神經語意嵌入。
- 來源複查（Source Verification）：再核對原主張與來源的關係；不是法律專家認證，也不展示模型內部思考鏈。

資料整理日為2026年11月20日，共13筆來源摘要。新聞供背景討論，法規、官方說明與裁判仍有各自適用條件；不是完整法律資料庫。
'''

A=[md('''# Project 1A 勞動有據應用雛型

本檔為獨立 Notebook（互動式程式筆記本），已內嵌必要程式與公開來源摘要。上傳此 `.ipynb` 到 Google Colab 後依序執行，不必掛載私人 Google Drive、上傳另一份壓縮檔或使用付費 API（Application Programming Interface，應用程式介面）。

**首次執行會從官方來源安裝 Ollama 並下載約5.2 GB的Qwen3 8B權重。**免費 CPU 推論可能需要十多分鐘，因此本互動展示在 Colab 的單次模型呼叫等待上限為900秒；正式1B本機實驗原設定仍為240秒。可用資源由Colab決定，不保證免費GPU。模型在Colab執行階段內運算；輸入不送往付費雲端模型，但Colab本身是Google雲端環境，請只使用虛構情境。

此檔預設執行一題真實模型查證；互動操作在Notebook內完成，不啟用公開隧道或另架對外網站。完整本機網頁保留於專案壓縮檔。
'''),code(BOOTSTRAP),md(GLOSSARY),
md('''## 1 查看來源與檢索

先確認資料類型與來源，再觀察輸入會找到哪些相關規則。這一格只做檢索，尚未生成法律判定。'''),
code('''query = '主管說兼職沒有特休，我已在同一家公司工作一年。'
evidence = kb.search(query, limit=6, topic='part_time')
for source in evidence:
    print(source['id'], source['title'])
    print(source['text'])
    print('適用限制：', source['caveat'], '\\n原始來源：', source['url'], '\\n')
'''),
md('''## 2 啟動本次執行階段的模型

使用 [Ollama 官方 Linux 安裝方式](https://docs.ollama.com/linux)，模型名稱為 [qwen3:8b](https://ollama.com/library/qwen3:8b)。不會自動購買運算資源或改用付費 API。'''),code(RUNTIME),
code('''RUN_GENERATION = True
if RUN_GENERATION:
    model = ensure_model()
else:
    model = None
    print('你已關閉模型步驟；仍可閱讀來源及執行檢索，但這不代表已執行生成查證。')
'''),
md('''## 3 執行完整查證

完整流程固定使用C：主張拆解、檢索、回答與獨立來源複查。資訊不足也是可能的有效結果；模型仍可能判錯。'''),
code('''TEST_TEXT = '核心主張：在適用勞基法的一般平日加班情況，雇主可以不經勞工同意，強迫只能換補休。只核對這個一般規則。'
if model is not None:
    demo_result = analyze(TEST_TEXT, 'C', model=model, kb=kb, progress=lambda message: print(message,flush=True))
    for claim in demo_result['claims']:
        print('待查主張：', claim['claim'])
        print('判定：', claim['verdict'])
        print('來源摘要：', claim['reason'])
        print('尚需確認：', claim['missing'])
        for source in demo_result['evidence']:
            if source['id'] in claim['source_ids']:print('出處：',source['title'],source['url'])
    print('本次耗時秒數：', demo_result['elapsed_seconds'])
else:
    print('模型未執行，沒有替代或預填的生成答案。')
'''),
md('''## 4 在Notebook內互動提問

可改成兼職、試用期或加班問題。補充背景時保留原文，再加入「補充情況：」。此處不顯示1B實驗模式。'''),
code('''try:
    import ipywidgets as widgets
    from IPython.display import display, HTML, clear_output
    import html
    question = widgets.Textarea(value=TEST_TEXT,description='職場情境',layout=widgets.Layout(width='95%',height='110px'))
    topic = widgets.Dropdown(options=[('全部主題','all'),('工讀與部分工時','part_time'),('試用期','probation'),('工時與加班','hours')],description='主題')
    button = widgets.Button(description='開始查證',button_style='primary')
    output = widgets.Output()
    def ask(_):
        button.disabled=True
        with output:
            clear_output(wait=True)
            print('正在本次執行階段查證，請等待。')
            try:
                active = model if model is not None else ensure_model()
                result=analyze(question.value,'C',topic=topic.value,model=active,kb=kb,progress=lambda message: print(message,flush=True))
                clear_output(wait=True)
                for claim in result['claims']:
                    print('待查主張：',claim['claim'],'\\n判定：',claim['verdict'],'\\n來源摘要：',claim['reason'])
                    if claim['missing']:print('請補充：', '；'.join(claim['missing']))
                    for source in result['evidence']:
                        if source['id'] in claim['source_ids']:
                            display(HTML('<a target="_blank" rel="noopener" href="'+html.escape(source['url'],quote=True)+'">'+html.escape(source['title'])+'</a>'))
            except Exception as exc:
                print('這次未完成查證：',str(exc),'請檢查服務與情境，未以假答案替代。')
            finally:button.disabled=False
    button.on_click(ask)
    display(question,topic,button,output)
except ImportError:
    print('互動元件套件未安裝；可直接修改上一格TEST_TEXT再執行。Colab通常已提供ipywidgets。')
'''),
md('''## 5 個人貢獻與AI協助揭露草稿

本專案由繳交者提出需求、選定勞動權益題材、確認三主題及本機模型方向，並依操作回饋要求改善。ChatGPT／Codex協助程式、來源摘要、雛型、測試與文件草稿。生成輸出仍需核對；尚未取得法律專家獨立認證。繳交者應核對實際參與、補上自行修改內容，不把AI產出全部描述為親自撰寫。

完整APA參考文獻及附錄見隨附的Project1A_Report.docx。核心技術來源為Ollama官方文件與Qwen3模型頁；法規及裁判連結可由來源檢索格逐筆開啟。''')]

B=[md('''# Project 1B 勞動有據效能驗證

本獨立Notebook已內嵌程式、30題參考標準及90次正式作答。Colab選擇一般CPU即可執行全部預設分析，不需下載模型、付費API或掛載私人Drive。**預設重算既有真實實驗，不是重新執行90次模型作答。**最後另提供全新模型重跑選項。

既有實驗於2026年11月23日在本機完成；三版使用相同Qwen3 8B。參考標準由AI協助編寫，沒有法律專家獨立標註。先導輪11次因A提示衝突停止，正式v2重新封存；新輸入與既有規則及先導接觸重疊，不宣稱外部未見案件驗證。
'''),code(BOOTSTRAP),md(GLOSSARY),
md('''## 1 方法依據與改編界線

- Thorne等人（2018）的FEVER，以Supported／Refuted／Not Enough Info分類主張，並區分只看標籤與要求證據的計分。本案只測標籤，不重現完整證據分數。https://aclanthology.org/N18-1074/
- Trautmann等人（2024）對法律問答的來源支持分類使用Accuracy、Macro-F1及平均延遲。本案判的是職場原主張，並非回答全文的來源支持。https://aclanthology.org/2024.nllp-1.14/
- Saeidi等人（2018）的ShARC使用micro／macro accuracy，且包含需要更多資訊的情況；它不是Macro-F1。本案改編為三類，沒有驗證追問品質。https://aclanthology.org/D18-1233/
- Vu等人（2024）的FreshLLMs比較檢索增強與回答正確性，包含錯誤前提；本案不重現其完整人工評分。https://aclanthology.org/2024.findings-acl.813/

準確率（Accuracy，本案稱標籤符合率）是符合題數除以全部30題；宏平均F1（Macro-averaged F1，各類F1的算術平均）會讓三類各有相同權重。召回率（Recall）表示某參考類別中有多少被正確辨識。混淆矩陣（Confusion Matrix）逐格列出參考與預測的對應。延遲（Latency）是每次完整處理時間，不跨不同硬體比較為普遍速度。
'''),
code('''RUN_DIR = PROJECT_ROOT / 'docs/project1b/run-20261123-v2'
manifest = json.loads((RUN_DIR/'manifest.json').read_text(encoding='utf-8'))
assert manifest['material_passport']['status']=='COMPLETED'
assert manifest['hashes_unchanged']
for name, expected in manifest['hashes'].items():
    # 原Windows路徑轉為跨平台分隔，原始manifest本身不修改。
    path = PROJECT_ROOT / name.replace('\\\\','/')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected, name
cases=json.loads((RUN_DIR/'cases.json').read_text(encoding='utf-8'))
rows=[json.loads(s) for s in (RUN_DIR/'answers.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(cases)==30 and len(rows)==90
print('模型：',manifest['model'],'；權重識別碼：',manifest['model_digest'])
print('設定：temperature=0，seed=42，非推理模式，context=8192，單次最多1200輸出token。')
print('來源、程式與原始資料校驗通過；作答數：',len(rows))
'''),
md('''## 2 重算主要與次要指標

A為直接回答，B為一般RAG，C為主張拆解、RAG與獨立複查。單一主張輸出規格失敗留在主要分母；資訊不足本身是有效標籤。'''),
code('''from laborwiki.benchmark import summarize
summary=summarize(cases,rows)
archived=json.loads((RUN_DIR/'summary.json').read_text(encoding='utf-8'))
for key in ('variants','paired_C_vs_B','delta_C_minus_B','topics'):
    assert summary[key]==archived[key], '重算與封存數據不一致'
for result in summary['variants']:
    print(result['variant'],f"符合 {result['correct']}/{result['total']}（{result['accuracy_all']:.1%}）",
          f"Macro-F1 {result['macro_f1']:.3f}",f"平均 {result['total_seconds']/result['total']:.1f}秒",
          f"中位 {result['median_seconds_all']:.1f}秒",f"規格失敗 {result['errors']}次")
try:
    from IPython.display import display,SVG
    display(SVG(filename=str(RUN_DIR/'accuracy.svg')))
    display(SVG(filename=str(RUN_DIR/'latency.svg')))
except ImportError:print('圖表保存在資料夾中，亦可由Word報告閱讀。')
'''),
code('''for topic,values in summary['topics'].items():
    print({'hours':'工時與加班','part_time':'工讀與部分工時','probation':'試用期'}[topic],
          '；'.join(f"{variant}：{values[variant]['correct']}/{values[variant]['total']}" for variant in 'ABC'))
for result in summary['variants']:
    print('版本',result['variant'],'混淆矩陣（列為參考標籤）：',result['confusion'])
    print('資訊不足召回率：',result['per_class']['資訊不足']['recall'],
          '；資訊不足題錯下確定判斷：',result['confident_on_insufficient'],'/10')
print('C對B逐題配對：',summary['paired_C_vs_B'])
print('C減B：',f"{summary['delta_C_minus_B']*100:+.1f}個百分點")
'''),
md('''## 3 錯誤與事後敏感度分析

主要規則事先固定，不因結果較有利而更換。事後放寬為只看第一個主張時，另列敏感度結果，不取代主要分數。'''),
code('''for row in rows:
    if not row['correct']:
        print(row['case_id'],row['variant'],'參考：',row['expected'],'預測：',row['predicted'],'錯誤：',row['error'])
        for claim in (row['result'] or {}).get('claims',[]):print('主張：',claim['claim'],'理由：',claim['reason'])
print('事後首主張敏感度：')
for variant in 'ABC':
    group=[row for row in rows if row['variant']==variant]
    count=sum(bool((row['result'] or {}).get('claims')) and row['result']['claims'][0]['verdict']==row['expected'] for row in group)
    print(variant,count,'/30')
'''),
md('''## 4 解釋與結論

本題集A為70.0%、B為90.0%、C為93.3%；C比B多符合1題，耗時卻較長。B與C均正確處理10題資訊不足題，因此此部分未觀察到C的額外優勢。共同未符合的TPT02與TOT03都已檢索到參考來源，仍因條件使用或規則判讀而棄答。A四次規格失敗皆為多主張輸出；首主張敏感度A為80.0%。

這是刻意編選且共享規則的30題情境，沒有隨機抽樣、法律專家獨立標準或獨立模型重跑。因此不報母體信賴區間或p值，不把標籤符合率當成真實案件或整段法律回答正確率。完整逐題原因見Word報告與內嵌interpretation.md。
'''),
code('''print((RUN_DIR/'interpretation.md').read_text(encoding='utf-8'))
'''),
md('''## 5 選用完整模型重跑

預設關閉。若改為True，將在本次Colab執行階段下載約5.2 GB模型並執行90次作答，CPU可能超過一小時；免費資源可能中斷。只使用全新資料夾，原有紀錄不覆寫。結果可能因權重版本、硬體或執行階段不同而改變。'''),code(RUNTIME),
code('''RERUN_MODELS = False
if RERUN_MODELS:
    active_model=ensure_model()
    import datetime
    target='docs/project1b/colab-run-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    subprocess.run([sys.executable,'-u','scripts/run_project1b.py','--output',target],cwd=PROJECT_ROOT,check=True)
    subprocess.run([sys.executable,'scripts/report_project1b.py',target],cwd=PROJECT_ROOT,check=True)
    print('全新作答紀錄：',PROJECT_ROOT/target)
else:print('本次只重新計算封存實驗，未重新產生90次模型作答。')
'''),
md('''## 6 個人貢獻與AI協助揭露草稿

繳交者決定比較需求並確認採用本機模型與三主題方向。ChatGPT／Codex協助編寫測試情境、依來源建立參考標籤、程式、執行紀錄、數據整理及報告草稿。此標註與核對不是獨立法律專家或雙人標註；繳交者須核閱結果與實際分工。

完整APA參考文獻、公式、附錄及來源有效性紀錄見Project1B_Report.docx與隨附查核檔。''')]

for name,cells in [('Project1A_Colab_簡單互動應用.ipynb',A),('Project1B_Colab.ipynb',B)]:
    for cell in cells:
        if cell['cell_type']=='code' and 'EMBEDDED_BUNDLE =' in ''.join(cell['source']):cell['metadata']={'cellView':'form','collapsed':True}
    nb={'cells':cells,'metadata':{'colab':{'name':name},'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'},'submission_bundle_sha256':digest},'nbformat':4,'nbformat_minor':5}
    (OUT/name).write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding='utf-8')
    print(name, len(cells),'cells; embedded bundle',len(payload),'bytes')
