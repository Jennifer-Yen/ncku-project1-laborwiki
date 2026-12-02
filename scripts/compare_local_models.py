"""Fixed development checks for model choice; not a formal 1B benchmark."""
import argparse,json,sys,hashlib,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from laborwiki.pipeline import analyze
from laborwiki.model import LocalModel
cases=[
 ('OT-negative','hours','主管說：「你這次平日加班，公司規定只能補休，不會給加班費。」我是適用勞基法的一般工時勞工，還沒有同意換補休。','與來源不符'),
 ('PT-negative','part_time','主管說我只是週末兼職，所以一律沒有特休。我在同一家公司工作一年，這個說法對嗎？','與來源不符'),
 ('OT-positive','hours','適用勞基法的平日加班，換補休需要依我的意願並經雇主同意。這個說法正確嗎？','有依據'),
 ('PT-positive','part_time','適用勞基法的部分工時勞工，如果每週工作日數與全時勞工相同、只有每日工時較短，仍依年資給予特休日數。這個說法正確嗎？','有依據'),
 ('PR-unknown','probation','公司說我試用不合格就解僱我，這次解僱一定違法嗎？我尚未提供試用約定、考核資料或終止理由。','資訊不足'),
 ('OT-unknown','hours','我平日加班的加班費一定是500元嗎？目前沒有提供時薪或加班時數。','資訊不足')]
a=argparse.ArgumentParser();a.add_argument('--model',required=True);args=a.parse_args()
hashes={'pipeline_sha256':hashlib.sha256((ROOT/'laborwiki/pipeline.py').read_bytes()).hexdigest(),'adapter_sha256':hashlib.sha256((ROOT/'laborwiki/model.py').read_bytes()).hexdigest(),'sources_sha256':hashlib.sha256((ROOT/'data/sources.json').read_bytes()).hexdigest()}
if args.model!='qwen3:4b' and (ROOT/'outputs/comparison-qwen3-4b.json').exists():
 baseline=json.loads((ROOT/'outputs/comparison-qwen3-4b.json').read_text(encoding='utf-8'))
 if any(baseline[key]!=value for key,value in hashes.items()):raise RuntimeError('程式或資料版本不同，請先重跑4B基準，不能混用比較。')
 if [(x['id'],x['topic'],x['text'],x['expected']) for x in baseline['rows']]!=cases:raise RuntimeError('開發案例不同，請先重跑4B基準。')
model=LocalModel(model=args.model)
rows=[]
path=ROOT/'outputs'/('comparison-'+args.model.replace(':','-')+'.json')
for case_id,topic,text,expected in cases:
 print('START',args.model,case_id,flush=True)
 start=time.monotonic()
 try:
  r=analyze(text,'C',topic,model=model)
  labels=[c['verdict'] for c in r['claims']]
  row={'id':case_id,'topic':topic,'text':text,'expected':expected,'correct':bool(labels) and all(label==expected for label in labels),'completed':True,'seconds':r['elapsed_seconds'],'result':r}
  print('RESULT',case_id,row['correct'],row['seconds'],labels,flush=True)
 except Exception as e:
  row={'id':case_id,'expected':expected,'correct':False,'completed':False,'seconds':round(time.monotonic()-start,2),'error':str(e)}
  print('ERROR',case_id,str(e),flush=True)
 rows.append(row)
 report={'kind':'fixed six-case development comparison, not held-out evaluation','model':args.model,**hashes,'completed':sum(x['completed'] for x in rows),'correct':sum(x['correct'] for x in rows),'rows':rows}
 path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('SAVED',path,flush=True)
