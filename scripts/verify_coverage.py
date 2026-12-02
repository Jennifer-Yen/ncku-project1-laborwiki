"""Dependency-free line coverage for the local runtime regression suite."""
import sys,trace,threading,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
tracer=trace.Trace(count=True,trace=False)
def run():
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    return unittest.TextTestRunner(verbosity=1).run(suite)
threading.settrace(tracer.globaltrace)
result=tracer.runfunc(run)
threading.settrace(None)
counts=tracer.results().counts
report={}
for path in [ROOT/'laborwiki'/'engine.py',ROOT/'laborwiki'/'model.py',ROOT/'laborwiki'/'pipeline.py',ROOT/'server.py']:
    executable={line for line in trace._find_executable_linenos(str(path)) if isinstance(line,int) and line>0}
    hits={line for (file,line),count in counts.items() if str(file).casefold()==str(path).casefold() and count}
    missing=sorted(set(executable)-hits)
    report[str(path.relative_to(ROOT))]={'covered':len(set(executable)&hits),'statements':len(executable),'percent':round(100*len(set(executable)&hits)/len(executable),1),'missing_lines':missing}
(ROOT/'outputs'/'coverage.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
if not result.wasSuccessful():sys.exit(1)

