"""Build the submission notebook around the archived real experiment."""
def build(root,md,code,setup,save):
    save('Project1B_Evaluation.ipynb',[
        md('''# Project NCKU 1B｜台灣勞動權益查證的受控實驗

本Notebook載入並重新計算已保存的真實本機實驗，不以開發集的六題模型比較代替A/B/C實驗。

研究問題：在同一模型、同一資料快照與同一批題目下，C的判定標籤是否比一般RAG的B更符合參考答案？

|版本|流程|
|---|---|
|A|同一模型直接回答，不提供檢索資料|
|B|同一模型＋一般RAG|
|C|同一模型＋主張拆解、RAG、獨立來源複查|

三主題各10題，共30題；有依據、與來源不符、資訊不足各10題。三版共90次完整作答。題目在執行前固定，推論後不改答案、不調提示。

先導輪完成11次作答後，因A共用提示存在「僅依來源」與「既有知識」衝突而停止，只修正A提示，沒有修改B、C或答案。正式v2重新封存並完整執行90次；先導資料不併入成績，但保留供檢查，因此不宣稱所有輸入從未被先導執行接觸。

**界線：**題目由AI助手依來源編寫及核對，未經法律專家獨立標註；新輸入未用於先前開發，但與既有規則和題型重疊。這是小型課堂受控實驗，不是獨立真實案件驗證。標籤符合不代表全部理由或引用正確。'''),
        code(setup),
        md('''## 1. 論文依據與操作化

1. Vu et al. (2024), **FreshLLMs**, Findings of ACL. https://aclanthology.org/2024.findings-acl.813/ ：以回答正確性比較檢索增強，也研究錯誤前提。這裡借用固定參考答案與對照思路，沒有重現FreshQA人工STRICT／RELAXED全回答評分。
2. Saeidi et al. (2018), **Interpretation of Natural Language Rules in Conversational Machine Reading**, EMNLP. https://aclanthology.org/D18-1233/ ：第5節以micro／macro accuracy評估規則判定，包含MORE（需要釐清）。這裡改編為三類判定，而非原四類任務。

主要指標為「單一核心主張標籤符合／全部30題」；錯誤不剔除。Macro-F1、資訊不足召回、錯下定論、來源ID覆蓋與耗時是補充分析，不冒稱均為上述論文原始指標。

詳細方案：`docs/project1b/protocol.md`。沒有真人理解度或勝訴率的測量。'''),
        code('''RUN_DIR = PROJECT_ROOT / 'docs/project1b/run-20261123-v2'
manifest = json.loads((RUN_DIR / 'manifest.json').read_text(encoding='utf-8'))
assert manifest['material_passport']['status'] == 'COMPLETED', '實驗尚未完成'
assert manifest['hashes_unchanged'], '執行中資料或程式改變'
cases = json.loads((RUN_DIR / 'cases.json').read_text(encoding='utf-8'))
rows = [json.loads(line) for line in (RUN_DIR / 'answers.jsonl').read_text(encoding='utf-8').splitlines()]
import hashlib
for name, digest in manifest['hashes'].items():
    assert hashlib.sha256((PROJECT_ROOT / name).read_bytes()).hexdigest() == digest, name
print('模型：', manifest['model'], manifest['quantization'])
print('權重digest：', manifest['model_digest'])
print('temperature / seed：', manifest['temperature'], manifest['seed'])
print('題目／作答：', len(cases), len(rows))
print('開始／完成UTC：', manifest['started'], manifest['finished'])
print('實際經過分鐘：', round(manifest['wall_seconds']/60, 1))
'''),
        md('''## 2. 從原始作答重新計算結果

每版分母固定30；非法格式、超過單一主張規格或連線失敗列技術失敗。資訊不足本身是有效標籤。各題不是獨立隨機抽樣，因此不推論真實使用者母體正確率，不報母體信賴區間或p值。

固定seed不保證後端完全確定性；每版執行一次。B、C取自同一資料快照，但因拆解而可能檢索不同段落，屬整體系統比較。'''),
        code('''from laborwiki.benchmark import summarize
summary = summarize(cases, rows)
archived = json.loads((RUN_DIR / 'summary.json').read_text(encoding='utf-8'))
for key in ('variants', 'paired_C_vs_B', 'delta_C_minus_B', 'topics'):
    assert summary[key] == archived[key], '保存統計與原始作答不一致'
for v in summary['variants']:
    print(v['variant'], f"正確{v['correct']}/{v['total']} = {v['accuracy_all']:.1%}",
          f"Macro-F1={v['macro_f1']:.3f}", f"完成{v['completed']}/{v['total']}",
          f"中位耗時{v['median_seconds_all']:.1f}秒")
try:
    from IPython.display import display, SVG
    display(SVG(filename=str(RUN_DIR / 'accuracy.svg')))
    display(SVG(filename=str(RUN_DIR / 'latency.svg')))
except ImportError:
    print('獨立圖檔：', RUN_DIR / 'accuracy.svg', RUN_DIR / 'latency.svg')
'''),
        md('''## 3. 配對比較、分主題與混淆

事先固定主要對照為C對B。全部列出改善與退步；A只是無檢索背景對照。耗時包含既有有限重試，受CPU、首次載入和快取影響。'''),
        code('''print('C減B：', f"{summary['delta_C_minus_B']*100:+.1f}個百分點")
print('逐題配對：', summary['paired_C_vs_B'])
for topic, group in summary['topics'].items():
    print(topic, group)
for v in summary['variants']:
    print('版本', v['variant'], '混淆矩陣（列為參考）：', v['confusion'])
    print('資訊不足召回', v['per_class']['資訊不足']['recall'],
          '資訊不足題錯下定論', v['confident_on_insufficient'], '/10',
          '可回答題棄答', v['abstained_on_answerable'], '/20')
    print('檢索參考ID覆蓋', v['reference_retrieval_coverage'],
          '引用參考ID覆蓋', v['reference_citation_coverage'],
          '（ID相符不代表語意支持）')
'''),
        md('''## 4. 保留失敗與不利案例

下格列出全部未符合參考標籤的作答，不刪除技術失敗。完整版原句、抽取主張、理由、引用與拆解見HTML報告的各題展開區。自動標籤分數仍可能掩蓋主張被反向改寫、理由錯誤或引用條件被忽略，必須一併閱讀。'''),
        code('''for row in rows:
    if not row['correct']:
        print(row['case_id'], row['variant'], '參考', row['expected'], '預測', row['predicted'], '錯誤', row['error'])
        for claim in (row['result'] or {}).get('claims', []):
            print('抽取主張：', claim['claim'], '理由：', claim['reason'])
audit = RUN_DIR / 'interpretation.md'
if audit.exists():
    print(audit.read_text(encoding='utf-8'))
'''),
        md('''## 5. 結論與限制

以下結論由實際資料計算；不預設C較好。文獻是測量先例，不是本系統有效的保證。C若退步，表示本版的額外步驟尚未在這份題集上證明值得採用，不能挑六題開發成績取代本次結果。

限制：少量人工編選（AI協助）情境、同規則重疊、單次模型執行、無法律專家獨立標準。單一核心主張格式沒有測試自然對話的多主張拆解或追問效益；也未測真人理解度。沒有重現實驗，不宣稱VERIFIED。'''),
        code('''a,b,c = summary['variants']
direction = '較高' if c['accuracy_all']>b['accuracy_all'] else '相同' if c['accuracy_all']==b['accuracy_all'] else '較低'
print(f"這30題中，C的標籤符合率{c['accuracy_all']:.1%}，B為{b['accuracy_all']:.1%}，C{direction}。")
print(f"C與B的中位耗時分別為{c['median_seconds_all']:.1f}與{b['median_seconds_all']:.1f}秒。")
print('只能描述固定題集的整體流程差異，不能分別歸因各模組或推廣為真實個案正確率。')
'''),
        md('''## 6. 可重跑程式與資料

原始資料：`docs/project1b/run-20261123-v2/answers.jsonl`，題目：`cases.json`，設定：`manifest.json`，完整報告：`report.html`，CSV：`results.csv`。

如需重跑，先啟動本機模型，再以**全新目錄**執行以下程式；預設不會重跑90次，以免開啟Notebook就占用CPU。重跑不得覆寫本次紀錄，固定seed亦不保證完全相同輸出。

AI協助揭露：AI助手編題、核對、程式與報告；受測模型在本機執行。沒有真人受試者或私人案件資料。'''),
        code('''RUN_EXPERIMENT = False
if RUN_EXPERIMENT:
    import subprocess, datetime
    run_name = 'run-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    target = 'docs/project1b/' + run_name
    subprocess.run([sys.executable, '-X', 'utf8', 'scripts/run_project1b.py', '--output', target], cwd=PROJECT_ROOT, check=True)
    subprocess.run([sys.executable, '-X', 'utf8', 'scripts/report_project1b.py', target], cwd=PROJECT_ROOT, check=True)
else:
    print('本次載入保存的真實結果；未重新啟動模型實驗。')
''')])
