"""Build the development-check report from saved, real model runs."""
import html
import json
import shutil
import statistics
from pathlib import Path

root = Path(__file__).resolve().parent.parent
docs = root / 'docs'
runs = []
for tag in ('4b', '8b'):
    source = root / 'outputs' / f'comparison-qwen3-{tag}.json'
    run = json.loads(source.read_text(encoding='utf-8'))
    shutil.copyfile(source, docs / f'model-comparison-qwen3-{tag}.json')
    runs.append(run)
assert all(runs[0][key] == runs[1][key] for key in
           ('pipeline_sha256', 'adapter_sha256', 'sources_sha256'))
summary = ''.join(
    f'<tr><td>{html.escape(r["model"])}</td><td>{r["completed"]}/6</td>'
    f'<td>{r["correct"]}/6</td><td>{statistics.median(x["seconds"] for x in r["rows"]):.2f}秒</td></tr>'
    for r in runs)
tables = ''
for run in runs:
    rows = ''
    for row in run['rows']:
        labels = '、'.join(c['verdict'] for c in row.get('result', {}).get('claims', []))
        cells = (row['id'], row['expected'], labels or '未完成',
                 '符合' if row['correct'] else '未符合', str(row['seconds']))
        rows += '<tr>' + ''.join(f'<td>{html.escape(x)}</td>' for x in cells) + '</tr>'
    tag = run['model'].replace(':', '-')
    tables += f'<h2>{html.escape(run["model"])} 逐題紀錄</h2><table><tr><th>情境</th><th>參考</th><th>實際</th><th>結果</th><th>秒</th></tr>{rows}</table><p><a href="model-comparison-{tag}.json">完整開發紀錄</a>：輸入皆為虛構測試情境。</p>'
screens = ''.join(f'<figure><img src="ux-fixes/{p.name}" alt="{html.escape(p.stem)}"><figcaption>{html.escape(p.stem)}</figcaption></figure>'
                  for p in sorted((docs / 'ux-fixes').glob('*.jpg')))
report = f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<title>勞動有據：修正與實測紀錄</title><style>body{{max-width:1000px;margin:36px auto;padding:0 22px;font:17px/1.9 system-ui;color:#172b37}}h2{{margin-top:38px;font-size:24px}}table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{border-bottom:1px solid #dce3e9;text-align:left;padding:11px}}img{{max-width:100%;max-height:850px;border:1px solid #ddd}}aside{{background:#fff5df;padding:16px;border-left:4px solid #ba8731}}figure{{margin:24px 0}}</style>
<h1>勞動有據：修正與實測紀錄</h1><p>更新：2026-11-23。本頁是幕後開發紀錄，沒有放入產品導覽。<a href="ux-review.html">初次使用檢查</a>保留供比較。後續已完成30題×A/B/C的1B課堂實驗，請見<a href="project1b/run-20261123-v2/report.html">正式執行結果與限制</a>。</p>
<h2>修正內容</h2><ul>
<li>主張拆解、檢索與獨立來源複查整合為單一查證入口；網頁沒有1B實驗、模型設定或A/B/C模式。</li>
<li>加入輸出長度、截斷與格式檢查、有限重試；初稿與複查不一致時明說暫不下結論。</li>
<li>一般規則與個案背景分開；「沒有同意」等已知否定事實不當作未知資訊。</li>
<li>資訊不足時提供白話補問與補充欄，保留原問題再查，以最新補充背景為準。</li>
<li>實測補充後，模型曾將「有沒有特休？」改寫成否定說法。直接提問的畫面現保留使用者原問題，列出相關規則，不把模型改寫當作使用者原話；引用他人說法仍保留查證標籤。此修正是前端呈現防護，沒有改變後端六題比較的程式；混合提問與引述仍可能辨識不準。</li>
<li>結果使用引用來源的完整短摘要，保留條件與例外；不發布模型自由擴寫的法律解釋。</li>
<li>用語解釋、按需展開來源、等待進度，以及閱讀懶人包時的查證完成通知。</li>
<li>32項Python回歸測試及前端邊界檢查通過；兩份Notebook的13個預設程式格通過。Notebook使用Python執行格驗證，非Jupyter kernel；模型實驗旗標仍關閉。</li></ul>
<h2>模型選擇</h2><aside>六題是開發用情境，包含用來修正的案例，未經法律專家獨立審閱。不是保留測試集或正式1B結果，不能由此推論整體正確率。兩模型使用相同程式、來源與輸入；失敗與棄答均保留。</aside>
<table><tr><th>模型</th><th>完成</th><th>符合參考判定</th><th>時間中位數</th></tr>{summary}</table>
<p>雛型啟動腳本與Notebook預設採8B，4B可透過啟動腳本的Model參數切換。8B在此六題符合較多參考判定，但較慢。時間受CPU、載入、快取及其他程式影響，不把差異推廣為所有情境的改善。4B推理模式另測一題耗時約262秒，未採用。</p>
{tables}<h2>介面實測截圖</h2>{screens}
<h2>交付界線</h2><p>兩份Notebook、雛型網站、來源摘要、開發紀錄與30題1B課堂受控實驗已提供；獨立法律專家複核與外部案件驗證尚未完成，PDF與影片依目前範圍不製作。來源為13筆初版摘要，並非完整法律資料庫。模型複查仍可能出錯。</p></html>'''
(docs / 'fix-verification.html').write_text(report, encoding='utf-8')
print('Updated report and both real model comparison files.')
