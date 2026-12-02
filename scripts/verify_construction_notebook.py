"""Run source construction cells locally without downloads, inference, or publishing."""
from pathlib import Path
import json,os,sys,types,io,contextlib,hashlib
ROOT=Path(__file__).resolve().parents[1]
nb=json.loads((ROOT/'deliverables/submission/Project1A_Colab.ipynb').read_text(encoding='utf-8'))
qa=ROOT/'reports/qa/construction-20261203';qa.mkdir(parents=True,exist_ok=True)
os.chdir(qa)
display=types.ModuleType('IPython.display')
display.display=lambda *args:None;display.HTML=lambda text:text
sys.modules['IPython.display']=display
namespace={'__name__':'__main__'};written=[];executed=[];log=io.StringIO()
with contextlib.redirect_stdout(log):
    for i,cell in enumerate(nb['cells']):
        if cell['cell_type']!='code':continue
        source=''.join(cell['source'])
        if source.startswith('%%writefile '):
            line,body=source.split('\n',1);path=Path(line[len('%%writefile '):])
            assert not path.is_absolute() and '..' not in path.parts
            path.write_text(body,encoding='utf-8',newline='')
            if path.suffix=='.py':compile(body,str(path),'exec')
            if path.suffix=='.json':json.loads(body)
            written.append(str(path))
        else:
            # Only test flags are overridden, not the delivered notebook defaults.
            if 'RUN_MODEL = True' in source:source=source.replace('RUN_MODEL = True','RUN_MODEL = False')
            exec(compile(source,f'construction-cell-{i}','exec'),namespace)
        executed.append(i)
assert len(namespace['kb'].sources)==13
assert namespace['EXPECTED_HASHES']
assert all(hashlib.sha256((namespace['PROJECT_ROOT']/p).read_text(encoding='utf-8').encode('utf-8')).hexdigest()==h for p,h in namespace['EXPECTED_HASHES'].items())
result={'checked_date_taipei':'2026-12-03','notebook':'Project1A_Colab.ipynb','status':'passed','method':'本機執行全部建置程式格；%%writefile依寫檔語意執行；本機測試關閉模型與網站，不下載、不推論、不發布。不是宣稱新建置版已再於Colab跑完所有模型呼叫。','executed_code_cells':len(executed),'written_files':written,'source_count':13,'core_source_and_rebuilt_wiki_hashes_match':True,'model_behavior_basis':'模型介面、查證流程與安裝功能沿用先前已於Colab實測的同一版本；本次重新驗證建置、匯入、索引、檢索與打包。','public_url_status':'GitHub提供程式與本機demo；未部署常駐AI網站'}
(qa/'execution.log').write_text(log.getvalue(),encoding='utf-8')
(ROOT/'deliverables/submission/support/construction-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
