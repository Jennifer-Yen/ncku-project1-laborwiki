"""Execute default code cells and record honest stdout; does not enable LLM flags."""
import contextlib
import io
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
for path in (root / 'notebooks').glob('*.ipynb'):
    nb = json.loads(path.read_text(encoding='utf-8'))
    env = {'__name__': '__notebook__'}
    count = 0
    for i, cell in enumerate(nb['cells']):
        if cell['cell_type'] != 'code':
            continue
        count += 1
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exec(compile(''.join(cell['source']), f'{path.name}:cell{i}', 'exec'), env)
        cell['execution_count'] = count
        cell['outputs'] = [{'output_type': 'stream', 'name': 'stdout', 'text': output.getvalue().splitlines(keepends=True)}] if output.getvalue() else []
        if path.name == 'Project1B_Evaluation.ipynb' and 'from laborwiki.benchmark import summarize' in ''.join(cell['source']):
            for name in ('accuracy.svg', 'latency.svg'):
                chart = root / 'docs/project1b/run-20261123-v2' / name
                if chart.exists():
                    cell['outputs'].append({'output_type':'display_data', 'data':{'image/svg+xml':chart.read_text(encoding='utf-8'), 'text/plain':f'Chart from archived real experiment: {name}'}, 'metadata':{}})
    nb['metadata']['laborwiki_verification'] = 'Default Python code cells executed by scripts/verify_notebooks.py; LLM/experiment flags remain False. Not a Jupyter-kernel run.'
    path.write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding='utf-8')
    print(path.name, 'default cells executed:', count)
