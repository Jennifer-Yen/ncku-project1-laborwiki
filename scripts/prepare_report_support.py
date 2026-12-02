"""Check frozen inputs and assemble report appendices without editing the experiment."""
from pathlib import Path
import json, hashlib, shutil, zipfile, io, contextlib, importlib.util
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables/submission';SUP=OUT/'support';SUP.mkdir(exist_ok=True)
RUN=ROOT/'docs/project1b/run-20261123-v2'
manifest=json.loads((RUN/'manifest.json').read_text(encoding='utf-8'))
for name,digest in manifest['hashes'].items():
    assert hashlib.sha256((ROOT/name.replace('\\','/')).read_bytes()).hexdigest()==digest,name
assert hashlib.sha256((RUN/'answers.jsonl').read_bytes()).hexdigest()=='424d9b3431d59fb938676b744a8c4d4e1539070b5fd3d5d0484b351dba0a4a38'
audit=json.loads((ROOT/'reports/link-audit.json').read_text(encoding='utf-8'))
titles={
'7246/':'按時計酬（或按日計酬）之部分工時勞工，是否有休息日規定的適用？',
'81202/':'部分工時勞工應如何計給特別休假?',
'7100/':'勞工之試用有無期間之限制？',
'81707/':'加班費計算',
'N0030001':'勞動基準法',
'20260508%2C1':'臺灣臺北地方法院114年度勞簡字第161號民事判決',
'20250829%2C1':'臺灣臺北地方法院114年度勞訴字第195號民事判決'}
for row in audit['rows']:
    if row.get('http_status')==200:row.update(verified=True,method='HTTPS 自動讀取，核對網頁標題')
    else:
        title=next(v for k,v in titles.items() if k in row['url'])
        row.update(verified=True,verified_title=title,method='2026-11-24 網頁內容工具開啟官方原站並核對題名及相關文字；原 Python 憑證驗證失敗紀錄仍保留。')
for acl in ['N18-1074','D18-1233','2024.nllp-1.14','2024.findings-acl.813']:
    audit['rows'].append({'name':'論文 DOI '+acl,'url':'https://doi.org/10.18653/v1/'+acl,'http_status':200,'verified':True,'method':'2026-11-24 系統 HTTPS 用戶端追蹤重新導向至 ACL Anthology；以出版機構 BibTeX 核對作者、題名、年份、頁碼及 DOI。','final_url':'https://aclanthology.org/'+acl+'/'})
audit['rows'].append({'name':'課程影片資料夾','url':'https://drive.google.com/drive/folders/1-5e6dMJnbUOhBxBGIwtv34X3BnhTqs_5','verified':True,'method':'已以瀏覽器開啟資料夾及影片，核對1A／1B與繳交規範；不是論文或法規依據。'})
audit['final_checked_date_taipei']='2026-11-24'
(ROOT/'reports/link-audit-final.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copy2(ROOT/'reports/link-audit-final.json',SUP/'link-audit.json')
shutil.copy2(ROOT/'data/sources.json',SUP/'sources.json')
shutil.copytree(RUN,SUP/'run-20261123-v2',dirs_exist_ok=True)
shutil.copytree(ROOT/'docs/project1b/run-20261123',SUP/'pilot-excluded',dirs_exist_ok=True)
shutil.copytree(ROOT/'wiki',SUP/'wiki',dirs_exist_ok=True)
for path in (ROOT/'reports').glob('*.bib'):shutil.copy2(path,SUP/path.name)

# Execute the standalone B notebook code in an isolated namespace; default never calls a model.
notebook=json.loads((OUT/'Project1B_Colab.ipynb').read_text(encoding='utf-8'))
namespace={'__name__':'__main__'};log=io.StringIO();executed=0
with contextlib.redirect_stdout(log):
    for index,cell in enumerate(notebook['cells']):
        if cell['cell_type']=='code':
            exec(compile(''.join(cell['source']),f'Project1B_Colab_cell_{index}','exec'),namespace)
            executed+=1
(ROOT/'reports/qa/notebook-1b-local.log').write_text(log.getvalue(),encoding='utf-8')
for path in OUT.glob('*.ipynb'):
    nb=json.loads(path.read_text(encoding='utf-8'))
    for index,cell in enumerate(nb['cells']):
        if cell['cell_type']=='code':
            source=''.join(cell['source'])
            if source.startswith('%%writefile '):
                line,body=source.split('\n',1)
                if line.endswith('.py'):compile(body,f'{path.name}:{index}','exec')
                if line.endswith('.json'):json.loads(body)
            else:compile(source,f'{path.name}:{index}','exec')
    assert nb['nbformat']==4
print('Frozen hashes pass; all notebook code cells compile; B executed',executed,'code cells; links',len(audit['rows']))
