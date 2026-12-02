"""Small live regression checks, not a formal 1B evaluation."""
import json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from laborwiki.pipeline import analyze
from laborwiki.model import LocalModel
cases=[
 ('part_time','主管說我只是週末兼職，所以一律沒有特休。我在同一家公司工作一年，這個說法對嗎？','與來源不符'),
 ('probation','公司說我試用不合格就解僱我，這次解僱一定違法嗎？我尚未提供試用約定、考核資料或終止理由。','資訊不足'),
 ('hours','我平日加班的加班費一定是500元嗎？目前沒有提供時薪或加班時數。','資訊不足')]
selected=sys.argv[1:]
if selected: cases=[case for case in cases if case[0] in selected]
model=LocalModel()
rows=[]
for topic,text,expected in cases:
 print('START',topic,flush=True)
 try:
  r=analyze(text,'C',topic,model=model,progress=lambda stage:print(stage,flush=True))
  ok=bool(r['claims']) and all(c['verdict']==expected and c['source_ids'] and c['reason']!=c['claim'] for c in r['claims'])
  if expected!='資訊不足':ok=ok and all(not c['missing'] and not c['question'] for c in r['claims'])
  row={'topic':topic,'text':text,'expected':expected,'pass':ok,'result':r}
  print('RESULT',topic,ok,r['elapsed_seconds'],json.dumps(r['claims'],ensure_ascii=False),flush=True)
 except Exception as e:
  row={'topic':topic,'text':text,'expected':expected,'pass':False,'error':str(e)}
  print('ERROR',topic,str(e),flush=True)
 rows.append(row)
 Path('outputs/live-regression'+('-'+'-'.join(selected) if selected else '')+'.json').write_text(json.dumps({'kind':'development smoke, not formal evaluation','pipeline_sha256':hashlib.sha256(Path('laborwiki/pipeline.py').read_bytes()).hexdigest(),'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
sys.exit(0 if all(row['pass'] for row in rows) else 1)
