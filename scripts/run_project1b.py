"""Run the frozen classroom benchmark, checkpointing every attempted answer."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from laborwiki.engine import KnowledgeBase
from laborwiki.model import LocalModel
from laborwiki.pipeline import analyze

PREFIX = '請只判斷以下唯一核心主張；若必要事實缺少就判資訊不足。\n'
LABELS = {'有依據', '與來源不符', '資訊不足'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_cases(cases):
    if len({c['id'] for c in cases}) != len(cases):
        raise ValueError('Duplicate case IDs')
    sources = {s['id']: s for s in json.loads((ROOT/'data/sources.json').read_text(encoding='utf-8'))}
    dev = {c['input'] for c in json.loads((ROOT/'data/evaluation_cases.json').read_text(encoding='utf-8'))}
    for c in cases:
        if c['expected'] not in LABELS or c['input'] in dev or not c['rationale']:
            raise ValueError(f'Invalid/newness check failed: {c["id"]}')
        if not c['sources'] or any(s not in sources or sources[s]['kind'] == 'news' for s in c['sources']):
            raise ValueError('Reference must use non-news corpus sources')


def run(out, max_seconds=10800):
    cases_path = ROOT/'data/project1b_test.json'
    cases = json.loads(cases_path.read_text(encoding='utf-8'))
    validate_cases(cases)
    model = LocalModel(model='qwen3:8b')
    if not model.status()['ready']:
        raise RuntimeError('8B local service not ready; no run started')
    tags = model.request('/api/tags')['models']
    tag = next(x for x in tags if x['name'] == model.model)
    files = [cases_path, ROOT/'data/sources.json', *sorted((ROOT/'wiki').glob('*.md')),
             ROOT/'laborwiki/pipeline.py', ROOT/'laborwiki/model.py', ROOT/'laborwiki/engine.py', Path(__file__)]
    hashes = {str(p.relative_to(ROOT)): sha(p) for p in files}
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out/'manifest.json'
    if manifest_path.exists():
        raise RuntimeError('Run directory already exists; never silently overwrite or retry a run')
    random.Random(20261123).shuffle(cases)
    schedule = [(c, v) for i, c in enumerate(cases) for v in ('ABC'[i%3:]+'ABC'[:i%3])]
    manifest = {'material_passport': {'type':'code_experiment', 'source':'local synthetic cases + frozen source summaries', 'status':'RUNNING', 'ai_assisted':True},
                'id':out.name, 'started':dt.datetime.now(dt.timezone.utc).isoformat(),
                'model':model.model, 'model_digest':tag['digest'], 'quantization':tag['details']['quantization_level'],
                'backend':'ollama', 'ollama_version':model.request('/api/version'),
                'hashes':hashes, 'temperature':0, 'seed':42, 'num_ctx':8192, 'num_predict':1200,
                'think':False, 'model_call_timeout_seconds':model.timeout, 'run_timeout_seconds':max_seconds,
                'schedule':[{'case_id':c['id'],'variant':v} for c,v in schedule], 'common_prefix':PREFIX,
                'primary_metric':'exact verdict correct / all scheduled cases per variant; errors remain denominator',
                'case_design':'30 new inputs, 10/topic and 10/label overall, intentionally overlapping frozen knowledge rules; not independent unseen rules or real cases',
                'annotation':'AI-assisted source-grounded references fixed before inference, no independent lawyer annotation',
                'secondary_metrics':['macro F1 including errors as false negatives','insufficient recall','confident answers on insufficient cases','completion','latency including failures','retrieved/cited reference-ID coverage (not semantic support)'],
                'primary_contrast':'C minus B; A descriptive context only; no selecting favorable pairwise test',
                'inference':'descriptive within-set comparison; no population p-value or IID confidence interval for curated overlapping-rule cases',
                'retry_policy':'production bounded within-stage retry only; no whole-answer rerun; first attempt retained',
                'scoring':'exactly one valid core claim required; returned claim wording and full results retained for inspection; verdict match alone does not establish explanation correctness',
                'variants':{'A':'same model without retrieved context','B':'same model with ordinary RAG, same frozen corpus','C':'claim decomposition + RAG + independent review, may retrieve a different subset from same corpus'},
                'controls':'same user input/prefix, model, settings, snapshot, no topic filter for all variants; cyclic ABC/BCA/CAB; one sequential worker; no tuning after run starts'}
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding='utf-8')
    kb = KnowledgeBase()
    started = time.monotonic()
    with (out/'answers.jsonl').open('x',encoding='utf-8') as stream:
        for i,(case, variant) in enumerate(schedule):
            if time.monotonic()-started > max_seconds:
                manifest['material_passport']['status']='TIMEOUT'
                break
            print(f'[{i+1}/{len(schedule)}] {case["id"]} {variant} START',flush=True)
            tick = time.monotonic()
            offset = len(model.metrics)
            row = {'case_id':case['id'],'topic':case['topic'],'variant':variant,'expected':case['expected'],
                   'input':case['input'],'reference_sources':case['sources'],'predicted':None,'error':None,'result':None}
            try:
                result = analyze(PREFIX+case['input'],variant,model=model,kb=kb)
                row['result'] = result
                if len(result['claims']) != 1 or result['claims'][0]['verdict'] not in LABELS:
                    raise ValueError('Expected exactly one valid core claim')
                row['predicted'] = result['claims'][0]['verdict']
            except Exception as exc:
                row['error'] = f'{type(exc).__name__}: {exc}'
            row['seconds'] = round(time.monotonic()-tick,3)
            row['correct'] = row['error'] is None and row['predicted'] == row['expected']
            row['usage'] = model.metrics[offset:]
            stream.write(json.dumps(row,ensure_ascii=False)+'\n')
            stream.flush()
            os.fsync(stream.fileno())
            print(f'[{i+1}/{len(schedule)}] {case["id"]} {variant} DONE {row["predicted"] or row["error"]} {row["seconds"]}s',flush=True)
        else:
            manifest['material_passport']['status']='COMPLETED'
    manifest['finished'] = dt.datetime.now(dt.timezone.utc).isoformat()
    manifest['wall_seconds'] = round(time.monotonic()-started,3)
    manifest['hashes_unchanged'] = all(sha(ROOT/p)==h for p,h in hashes.items())
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FINISHED',manifest['material_passport']['status'],flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',default='docs/project1b/run-20261123')
    args=parser.parse_args()
    run(ROOT/args.output)
