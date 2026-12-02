from pathlib import Path
import json,hashlib,zipfile,base64,ast,re
from docx import Document
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'deliverables/submission'
cases=json.loads((OUT/'support/run-20261123-v2/cases.json').read_text(encoding='utf-8'))
sources=json.loads((OUT/'support/sources.json').read_text(encoding='utf-8'))
audit=json.loads((OUT/'support/link-audit.json').read_text(encoding='utf-8'))
assert all(x['verified'] for x in audit['rows'])
documents={}
for part in 'AB':
    path=OUT/f'Project1{part}_Report.docx';doc=Document(path)
    text='\n'.join(p.text for p in doc.paragraphs)+'\n'+'\n'.join(c.text for t in doc.tables for row in t.rows for c in row.cells)
    assert "{'correct':" not in text
    assert '個人貢獻與 AI 協助揭露' in text and '參考文獻' in text
    assert all(not st.element.xpath('.//w:pBdr') for st in doc.styles)
    pdf=PdfReader(ROOT/f'reports/qa/final-1{part}/Project1{part}_Report.pdf')
    assert all(len(p.extract_text().strip())>60 for p in pdf.pages)
    assert '封存摘要與查閱日' in pdf.pages[-1].extract_text()
    urls=[rel.target_ref for rel in doc.part.rels.values() if rel.reltype.endswith('/hyperlink')]
    verified_urls={x['url'] for x in audit['rows']}
    assert set(urls)<=verified_urls,(part,set(urls)-verified_urls)
    if part=='A':
        assert all(s['id'] in text and s['text'] in text and s['caveat'] in text for s in sources)
    else:
        assert all(c['input'] in text and c['rationale'] in text for c in cases)
        assert len(doc.element.xpath('.//m:oMath'))==3
        topics=next(t for t in doc.tables if t.rows[0].cells[0].text=='主題' and t.rows[0].cells[-1].text=='C')
        assert [[c.text for c in r.cells][1:] for r in topics.rows[1:]]==[['8/10','9/10','9/10'],['7/10','8/10','9/10'],['6/10','10/10','10/10']]
    documents[part]={'pages':len(pdf.pages),'characters_including_tables':len(text),'hyperlinks':len(urls),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'all_pages_rendered_and_visually_reviewed':True}
    nb=json.loads((OUT/f'Project1{part}_Colab.ipynb').read_text(encoding='utf-8'))
    count=0
    for i,c in enumerate(nb['cells']):
        if c['cell_type']=='code':
            source=''.join(c['source'])
            if source.startswith('%%writefile '):
                line,body=source.split('\n',1)
                if line.endswith('.py'):compile(body,f'{part}:{i}','exec')
                if line.endswith('.json'):json.loads(body)
            else:compile(source,f'{part}:{i}','exec')
            count+=1
    documents[part]['notebook_code_cells']=count
verification={'checked_date_taipei':'2026-12-02','report_visual_review_date':'2026-11-24','reference_link_check_date':'2026-11-24','construction_notebook_validation':'See construction-validation.json; local build execution without model calls; not a new full Colab run','reports':documents,'reference_links_checked':len(audit['rows']),'frozen_answers_sha256':hashlib.sha256((OUT/'support/run-20261123-v2/answers.jsonl').read_bytes()).hexdigest(),'notebook_1b_local_default_analysis':'8 code cells executed; all archived statistics match','colab_verification':'See colab-validation.json for observed runtime results; local syntax checks are not called Colab execution.','not_independently_expert_validated':True}
(OUT/'support/verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(verification,ensure_ascii=False,indent=2))
