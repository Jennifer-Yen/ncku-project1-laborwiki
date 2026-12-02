"""Create final tables, standalone charts and an inspectable report from raw data."""
import csv
import hashlib
import html
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from laborwiki.benchmark import LABELS,summarize


def table(headers,rows):
    esc=lambda x:html.escape(str(x))
    return '<table><thead><tr>'+''.join(f'<th>{esc(h)}</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{esc(c)}</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table>'


def chart(summary,key,title,unit,maximum):
    colors=['#73818b','#477dbd','#126a5d']
    content=[]
    for i,v in enumerate(summary['variants']):
        value=v[key]*(100 if key=='accuracy_all' else 1)
        width=440*value/maximum
        content.append(f'<text x="32" y="{100+i*70}" font-size="18">{v["variant"]}</text><rect x="72" y="{78+i*70}" width="{width}" height="30" fill="{colors[i]}"/><text x="{85+width}" y="{100+i*70}" font-size="17">{value:.1f}{unit}</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 310" role="img" aria-label="{title}"><rect width="680" height="310" fill="white"/><g font-family="sans-serif" fill="#172b37"><text x="25" y="35" font-size="22">{title}</text>{"".join(content)}<text x="25" y="295" font-size="14">同一30題；包括技術失敗；描述固定題集結果</text></g></svg>'


def main(run):
    manifest=json.loads((run/'manifest.json').read_text(encoding='utf-8'))
    if manifest['material_passport']['status']!='COMPLETED' or not manifest['hashes_unchanged']:
        raise RuntimeError('Only complete frozen runs can produce a final report')
    for name,digest in manifest['hashes'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    cases=json.loads((run/'cases.json').read_text(encoding='utf-8'))
    rows=[json.loads(line) for line in (run/'answers.jsonl').read_text(encoding='utf-8').splitlines()]
    summary=summarize(cases,rows)
    summary['run_id']=manifest['id']
    summary['raw_sha256']=hashlib.sha256((run/'answers.jsonl').read_bytes()).hexdigest()
    summary['metric_code_sha256']=hashlib.sha256((ROOT/'laborwiki/benchmark.py').read_bytes()).hexdigest()
    summary['report_code_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (run/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    cols=['case_id','topic','variant','expected','predicted','correct','error','seconds','claim','retries','calls']
    flat=[]
    for row in rows:
        result=row['result'] or {}
        flat.append({**row,'claim':' | '.join(c['claim'] for c in result.get('claims',[])),
                     'retries':result.get('retries'), 'calls':len(row['usage'])})
    sensitivity={v:sum(bool((r['result'] or {}).get('claims')) and r['result']['claims'][0]['verdict']==r['expected'] for r in rows if r['variant']==v) for v in 'ABC'}
    (run/'sensitivity.json').write_text(json.dumps({'kind':'post-hoc first-claim label sensitivity; not primary metric','denominator':len(cases),'correct':sensitivity},ensure_ascii=False,indent=2),encoding='utf-8')
    with (run/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(flat)
    (run/'accuracy.svg').write_text(chart(summary,'accuracy_all','判定標籤符合參考答案的比例','%',100),encoding='utf-8')
    max_time=max(v['median_seconds_all'] for v in summary['variants'])*1.3
    (run/'latency.svg').write_text(chart(summary,'median_seconds_all','每題處理時間中位數','秒',max_time),encoding='utf-8')
    main_table=table(['版本','正確／全部','技術完成','Macro-F1','不足題錯下定論','耗時中位數','模型呼叫'],
        [(v['variant'],f'{v["correct"]}/{v["total"]} ({v["accuracy_all"]:.1%})',f'{v["completed"]}/{v["total"]}',f'{v["macro_f1"]:.3f}',f'{v["confident_on_insufficient"]}/10',f'{v["median_seconds_all"]:.1f}秒',v['model_calls']) for v in summary['variants']])
    topics=table(['主題','A','B','C'],[(t,*[f'{d[v]["correct"]}/{d[v]["total"]}' for v in 'ABC']) for t,d in summary['topics'].items()])
    matrices=''
    for v in summary['variants']:
        matrices+=f'<h3>{v["variant"]}：列為參考、欄為模型判定</h3>'+table(['參考／預測',*LABELS,'技術失敗'],[(k,*[v['confusion'][k].get(p,0) for p in (*LABELS,'技術失敗')]) for k in LABELS])
    indexes={(r['case_id'],r['variant']):r for r in rows}
    paired_rows=[]
    details=''
    for case in sorted(cases,key=lambda c:c['id']):
        abc=[indexes[case['id'],v] for v in 'ABC']
        b,c=abc[1:]
        bok=not b['error'] and b['predicted']==b['expected'];cok=not c['error'] and c['predicted']==c['expected']
        relation='皆正確' if bok and cok else 'C改善' if cok else 'C退步' if bok else '皆未符合'
        paired_rows.append([case['id'],case['expected'],*[r['predicted'] or '技術失敗' for r in abc],relation])
        details+=f'<details><summary>{html.escape(case["id"])}｜{relation}</summary><p>{html.escape(case["input"])}</p><p>參考：{html.escape(case["expected"])}。{html.escape(case["rationale"])}</p>'
        for r in abc:
            result=r['result'] or {}
            details+=f'<h4>{r["variant"]}：{html.escape(r["predicted"] or "技術失敗")}／{r["seconds"]}秒</h4>'
            if r['error']:details+=f'<p>{html.escape(r["error"])}</p>'
            for claim in result.get('claims',[]):
                details+=f'<p>抽取的主張：{html.escape(claim["claim"])}</p><p>理由：{html.escape(claim.get("reason",""))}</p><p>來源：{html.escape(", ".join(claim["source_ids"]))}</p>'
            if result.get('decomposition'):details+=f'<pre>{html.escape(json.dumps(result["decomposition"],ensure_ascii=False,indent=2))}</pre>'
        details+='</details>'
    pair=summary['paired_C_vs_B']
    delta=summary['delta_C_minus_B']*100
    result_sentence=f'C相對B在這份題集的標籤正確率差為{delta:+.1f}個百分點；B錯C對{pair.get("C_only",0)}題，B對C錯{pair.get("B_only",0)}題，皆正確{pair.get("both_correct",0)}題、皆未符合{pair.get("both_wrong",0)}題。'
    interpretation=''
    if (run/'interpretation.md').exists():
        for block in (run/'interpretation.md').read_text(encoding='utf-8').split('\n\n'):
            interpretation+=('<h3>'+html.escape(block.lstrip('# '))+'</h3>') if block.startswith('#') else '<p>'+html.escape(block)+'</p>'
    css='body{max-width:1120px;margin:40px auto;padding:0 24px;color:#172b37;font:16px/1.85 system-ui}h1{font-size:30px}h2{margin-top:40px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;border-bottom:1px solid #dce4e8;text-align:left}aside{background:#fff5df;border-left:4px solid #ad8130;padding:18px}details{padding:14px;border:1px solid #dce4e8;margin:12px 0}summary{cursor:pointer;font-weight:bold}pre{white-space:pre-wrap;font-size:13px}img{max-width:100%}.charts{display:grid;grid-template-columns:1fr 1fr}@media(max-width:750px){.charts{display:block}table{display:block;overflow:auto}}'
    report=f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Project1B正式執行紀錄</title><style>{css}</style>
<h1>Project 1B：本機勞動權益查證受控實驗</h1>
<p>實驗ID：{manifest['id']}。30題×3版本＝90次完整作答，Qwen3 8B Q4_K_M。執行狀態：完成。總經過時間{manifest['wall_seconds']/60:.1f}分鐘。</p>
<aside>這是課堂用的小型受控實驗，情境由AI助手依既有來源編寫與核對，沒有法律專家獨立標註。新輸入與開發題分開，但規則與題型重疊。此處的「正確」只表示判定標籤符合固定參考標籤，不等於整段回答、引用或真實個案結論都正確。</aside>
<p><a href="../protocol.md">完整實驗方案與論文依據</a>｜<a href="manifest.json">凍結設定與雜湊</a>｜<a href="cases.json">題目與參考答案</a>｜<a href="answers.jsonl">全部原始結果</a>｜<a href="results.csv">逐題CSV</a>｜<a href="summary.json">統計JSON</a></p>
<h2>結果</h2>{main_table}<p>{result_sentence}</p><div class="charts"><img src="accuracy.svg" alt="三版本標籤正確率"><img src="latency.svg" alt="三版本每題耗時中位數"></div>
<p>A＝模型直接回答；B＝一般RAG；C＝主張拆解、RAG、來源複查。B與C使用同一資料快照，但實際檢索子集可能不同。本次為整體流程比較，不分別歸因拆解或複查的個別效果。資訊不足是有效標籤，技術失敗仍納入30題分母。</p>
<h2>結論與錯誤分析</h2>{interpretation}<p>事後敏感度分析（只取第一主張標籤，非主要指標）：A {sensitivity['A']}/30、B {sensitivity['B']}/30、C {sensitivity['C']}/30。<a href="sensitivity.json">資料檔</a>。<a href="../validation.md">分析有效性檢查</a>。</p>
<h2>分主題結果</h2>{topics}<h2>混淆矩陣</h2>{matrices}
<h2>逐題配對與錯誤檢查</h2>{table(['題號','參考','A','B','C','C對B'],paired_rows)}
<p>以下保留全部案例，包含退步與失敗；來源ID存在不代表語意支持。抽取的主張也可能改變原意，需與原始輸入一併閱讀。</p>{details}
<h2>分析界線</h2><p>每版只執行一次，不宣稱完全可重現的生成結果。題目是刻意編選且共享規則，因此不報假定獨立隨機抽樣的母體信賴區間或p值。沒有真人理解度、法律專家評分、長對話或未見法規測試。較多正確標籤不代表所有解釋或引用正確；較慢也受載入與快取影響。</p>
<h2>測量方法的論文先例</h2><p><a href="https://aclanthology.org/2024.findings-acl.813/">FreshLLMs（Vu et al., 2024）</a>比較檢索增強的回答正確性並納入錯誤前提；<a href="https://aclanthology.org/D18-1233/">ShARC（Saeidi et al., 2018）</a>以規則判定分類正確率評估並包含需要補問的情況。我們借用這些思路，改編成三類標籤；未重現原資料集或其完整評分。Macro-F1與耗時等為本專案補充指標。</p>
<h2>重跑</h2><p>在模型服務就緒後，執行 <code>python scripts/run_project1b.py --output docs/project1b/run-new-id</code>，輸出目錄必須全新，再執行 <code>python scripts/report_project1b.py docs/project1b/run-new-id</code>。每題立即保存，程式不會整題自動重跑。Notebook預設載入本次已保存結果，不自動重跑90次。</p></html>'''
    (run/'report.html').write_text(report,encoding='utf-8')
    markdown='## Material Passport\n\n- Origin Skill: academic-research-suite / experiment-agent\n- Origin Mode: run + descriptive validation\n- Origin Date: 2026-11-23\n- Verification Status: ANALYZED (not a reproducibility rerun)\n- Version Label: project1b_v1\n\n'
    markdown+=f'# Project1B執行結果\n\n{result_sentence}\n\n'
    markdown+='|版本|正確／全部|Macro-F1|耗時中位數|\n|---|---|---|---|\n'+''.join(f'|{v["variant"]}|{v["correct"]}/{v["total"]}|{v["macro_f1"]:.3f}|{v["median_seconds_all"]:.1f}秒|\n' for v in summary['variants'])
    markdown+='\n全部輸出與失敗紀錄見 report.html、answers.jsonl 與 results.csv。此為固定小型題集的標籤測試，不是法律專家認證或真實問題的母體正確率。\n'
    (run/'result.md').write_text(markdown,encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__':main(ROOT/(sys.argv[1] if len(sys.argv)>1 else 'docs/project1b/run-20261123-v2'))
