from pathlib import Path
import shutil,json,hashlib,zipfile
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'deliverables/submission';SUP=OUT/'support'
PRO=SUP/'prototype';PRO.mkdir(exist_ok=True)
for folder in ['laborwiki','web','wiki']:
    for source in (ROOT/folder).rglob('*'):
        if source.is_file() and '__pycache__' not in source.parts and source.suffix!='.pyc':
            target=PRO/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
(PRO/'data').mkdir(exist_ok=True);shutil.copy2(ROOT/'data/sources.json',PRO/'data/sources.json');shutil.copy2(ROOT/'server.py',PRO/'server.py')
(PRO/'啟動說明.txt').write_text('本機網站核心程式\n\n先從Ollama官方網站安裝服務，再執行 ollama pull qwen3:8b。\n於此資料夾使用 Python 3.10以上，在PowerShell先設定 $env:LABORWIKI_MODEL="qwen3:8b"，再執行 python server.py。\n也可執行附帶的啟動8B.ps1。開啟 http://127.0.0.1:8765/。\n不含模型權重，不需要付費API。完整Colab獨立程式請用上層Project1A_Colab.ipynb。\n1B實驗檔案與網站分開，網站不呈現研究比較模式。\n',encoding='utf-8')
(PRO/'啟動8B.ps1').write_text('$env:LABORWIKI_MODEL = "qwen3:8b"\nSet-Location -LiteralPath $PSScriptRoot\npython server.py\n',encoding='utf-8-sig')
for name in ['colab-1b-final.jpg','colab-1a-final.jpg']:
    source=ROOT/'reports/qa'/name
    if source.exists():shutil.copy2(source,SUP/name)
shutil.copy2(ROOT/'reports/qa/notebook-form-routing.json',SUP/'notebook-form-routing.json')
assert (SUP/'colab-validation.json').exists()
required=['Project1A_Report.docx','Project1B_Report.docx','Project1A_Colab.ipynb','Project1A_Colab_簡單互動應用.ipynb','Project1B_Colab.ipynb','README_繳交與執行說明.txt','support/verification.json','support/link-audit.json','support/run-20261123-v2/answers.jsonl']
assert all((OUT/path).exists() for path in required)
passport={'created_date_taipei':'2026-12-02','files':{p.relative_to(OUT).as_posix():{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in OUT.rglob('*') if p.is_file() and p.name!='delivery-manifest.json'}}
(OUT/'delivery-manifest.json').write_text(json.dumps(passport,ensure_ascii=False,indent=2),encoding='utf-8')
target=ROOT/'deliverables/Project1_Reports_Notebooks.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for path in sorted(OUT.rglob('*')):
        if path.is_file():z.write(path,path.relative_to(OUT).as_posix())
with zipfile.ZipFile(target) as z:assert z.testzip() is None
state=json.loads((ROOT/'outputs/work-state.json').read_text(encoding='utf-8'))
verified=json.loads((SUP/'verification.json').read_text(encoding='utf-8'))
state['public_website']={'status':'pending_user_cloud_selection','requires_pc_off_access':True,'deployment_authorized':False}
state['report_delivery']={'updated':'2026-12-02','status':'local_files_complete_public_website_pending','folder':str(OUT),'archive':str(target),'reports':{part:str(v['pages'])+' pages with appendices' for part,v in verified['reports'].items()},'validation':'support/verification.json and colab-validation.json','student_actions':['Fill cover information','Review actual contribution disclosure','Edit and export PDF','Prepare MP4 separately']}
(ROOT/'outputs/work-state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
print(target,target.stat().st_size,'bytes; files',len(passport['files'])+1)
