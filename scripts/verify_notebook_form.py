"""Verify widget callback routing against the real retriever without model calls."""
from pathlib import Path
import json,sys,types,contextlib,io
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from laborwiki.engine import KnowledgeBase
nb=json.loads((ROOT/'deliverables/submission/Project1A_Colab_簡單互動應用.ipynb').read_text(encoding='utf-8'))
class Widget:
    def __init__(self,value=None,options=None,**kw):
        self.value=value if options is None else options[0][1]
        self.disabled=False
    def on_click(self,callback):self.callback=callback
    def __enter__(self):return self
    def __exit__(self,*args):pass
widgets=types.ModuleType('ipywidgets')
for name in ['Textarea','Dropdown','Button','Output']:setattr(widgets,name,Widget)
widgets.Layout=lambda **kw:kw
display=types.ModuleType('IPython.display')
display.display=lambda *args:None
display.HTML=lambda x:x
display.clear_output=lambda **kw:None
sys.modules['ipywidgets']=widgets;sys.modules['IPython.display']=display
kb=KnowledgeBase();observed=[]
def inspect_analyze(text,variant,topic,**kw):
    evidence=kb.search(text,topic=topic)
    assert evidence,topic
    observed.append({'topic':topic,'source_ids':[s['id'] for s in evidence]})
    return {'claims':[],'evidence':evidence}
namespace={'TEST_TEXT':'適用勞基法的一般勞工加班換補休與部分工時試用期權益','model':object(),'kb':kb,'analyze':inspect_analyze}
exec(compile(''.join(nb['cells'][11]['source']),'Notebook_widget_callback','exec'),namespace)
assert namespace['topic'].value=='all'
with contextlib.redirect_stdout(io.StringIO()):
    for topic in ['all','part_time','probation','hours']:
        namespace['topic'].value=topic
        namespace['ask'](None)
        assert not namespace['button'].disabled
assert len(observed)==4
(ROOT/'reports/qa/notebook-form-routing.json').write_text(json.dumps({'method':'Local widget interface stub; real KnowledgeBase retrieval, no model calls or simulated model outputs','passed':True,'checks':observed},ensure_ascii=False,indent=2),encoding='utf-8')
print('Four topic selections route to real non-empty retrieval; default is all; no model outputs simulated.')
