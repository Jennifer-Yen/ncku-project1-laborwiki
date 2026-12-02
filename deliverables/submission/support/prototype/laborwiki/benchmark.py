"""Descriptive metrics for a frozen, paired classroom benchmark."""
from collections import Counter
import statistics

LABELS = ('有依據', '與來源不符', '資訊不足')


def summarize(cases, rows):
    references = {c['id']:c for c in cases}
    indexed = {}
    for row in rows:
        key = row['case_id'],row['variant']
        if key in indexed or key[0] not in references or key[1] not in 'ABC':
            raise ValueError('Duplicate or unknown answer')
        if row['expected'] != references[key[0]]['expected']:
            raise ValueError('Reference label changed')
        indexed[key]=row
    if len(indexed) != 3*len(cases):
        raise ValueError('Experiment incomplete; do not report partial results as final')
    variants=[]
    for v in 'ABC':
        group=[indexed[c['id'],v] for c in cases]
        def prediction(row):
            return row['predicted'] if not row['error'] and row['predicted'] in LABELS else '技術失敗'
        matrix={label:dict(Counter(prediction(r) for r in group if r['expected']==label)) for label in LABELS}
        correct=sum(prediction(r)==r['expected'] for r in group)
        completed=sum(prediction(r)!='技術失敗' for r in group)
        per_class={}
        for label in LABELS:
            tp=sum(r['expected']==label and prediction(r)==label for r in group)
            fp=sum(r['expected']!=label and prediction(r)==label for r in group)
            fn=sum(r['expected']==label and prediction(r)!=label for r in group)
            per_class[label]={'support':tp+fn,'precision':tp/(tp+fp) if tp+fp else 0,
                              'recall':tp/(tp+fn) if tp+fn else 0,
                              'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0}
        coverage=[]
        cited=[]
        for r in group:
            target=set(references[r['case_id']]['sources'])
            result=r['result'] or {}
            coverage.append(len(target & {s['id'] for s in result.get('evidence',[])})/len(target))
            ids={s for c in result.get('claims',[]) for s in c.get('source_ids',[])}
            cited.append(len(target & ids)/len(target))
        variants.append({'variant':v,'total':len(group),'completed':completed,'errors':len(group)-completed,
                         'correct':correct,'accuracy_all':correct/len(group),
                         'accuracy_completed':correct/completed if completed else None,
                         'macro_f1':statistics.mean(x['f1'] for x in per_class.values()),
                         'per_class':per_class,'confusion':matrix,
                         'confident_on_insufficient':sum(r['expected']=='資訊不足' and prediction(r) in LABELS[:2] for r in group),
                         'abstained_on_answerable':sum(r['expected']!='資訊不足' and prediction(r)=='資訊不足' for r in group),
                         'median_seconds_all':statistics.median(r['seconds'] for r in group),
                         'max_seconds':max(r['seconds'] for r in group),'total_seconds':sum(r['seconds'] for r in group),
                         'model_calls':sum(len(r['usage']) for r in group),
                         'output_tokens':sum(m.get('eval_count') or 0 for r in group for m in r['usage']),
                         'retries_completed':sum((r['result'] or {}).get('retries',0) for r in group),
                         'reference_retrieval_coverage':None if v=='A' else statistics.mean(coverage),
                         'reference_citation_coverage':None if v=='A' else statistics.mean(cited),
                         'model_disagreements':sum(any(c.get('uncertainty_reason')=='model_disagreement' for c in (r['result'] or {}).get('claims',[])) for r in group)})
    paired=Counter()
    for case in cases:
        b=indexed[case['id'],'B'];c=indexed[case['id'],'C']
        b_ok=not b['error'] and b['predicted']==b['expected']
        c_ok=not c['error'] and c['predicted']==c['expected']
        paired['both_correct' if b_ok and c_ok else 'C_only' if c_ok else 'B_only' if b_ok else 'both_wrong']+=1
    topics={}
    for topic in sorted({c['topic'] for c in cases}):
        topics[topic]={v:{'correct':sum(not r['error'] and r['predicted']==r['expected'] for r in rows if r['topic']==topic and r['variant']==v),
                           'total':sum(r['topic']==topic and r['variant']==v for r in rows)} for v in 'ABC'}
    return {'variants':variants,'paired_C_vs_B':dict(paired),
            'delta_C_minus_B':(paired['C_only']-paired['B_only'])/len(cases),'topics':topics,
            'inference':'descriptive only; curated cases share rules, no population p-values/CI',
            'primary':'correct single-core verdict / all scheduled cases including technical failures'}
