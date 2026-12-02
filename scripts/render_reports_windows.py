"""Packaged DOCX rasterizer with installed Word PDF conversion fallback.
The stock renderer failed because LibreOffice is absent. No TLS or security changes.
"""
from pathlib import Path
import sys
import importlib.util, subprocess, os
ROOT=Path(__file__).resolve().parents[1]
RUNTIME=Path('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt/dependencies')
SPEC=importlib.util.spec_from_file_location('docx_renderer','C:/Users/jenni/.codex/plugins/cache/openai-primary-runtime/documents/26.1119.11507/skills/documents/render_docx.py')
renderer=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(renderer)
os.environ['PATH']=str(RUNTIME/'native/poppler/Library/bin')+os.pathsep+os.environ['PATH']
def word_convert(doc_path,user_profile,convert_tmp_dir,stem,verbose=False):
    pdf=Path(convert_tmp_dir)/(stem+'.pdf')
    script=ROOT/'reports/qa/export-current.ps1'
    def quote(v):return "'"+str(v).replace("'","''")+"'"
    script.write_text("$ErrorActionPreference = 'Stop'\n$word = New-Object -ComObject Word.Application\n$word.Visible = $false\n$word.DisplayAlerts = 0\ntry {\n  $doc=$word.Documents.Open("+quote(doc_path)+",$false,$true)\n  $doc.Repaginate()\n  $doc.Fields.Update() | Out-Null\n  $doc.ExportAsFixedFormat("+quote(pdf)+",17)\n  $doc.Close(0)\n} finally {$word.Quit(); [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null}\n",encoding='utf-8-sig')
    result=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(script)],capture_output=True,text=True,timeout=120)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    return str(pdf),'Converted with installed Microsoft Word; stock soffice.exe absent.'
renderer.convert_to_pdf=word_convert
for part in (sys.argv[1:] or ['A','B']):
    out=ROOT/f'reports/qa/final-1{part}'
    paths=renderer.rasterize(str(ROOT/f'deliverables/submission/Project1{part}_Report.docx'),str(out),130,False,True)
    print(part,len(paths),'pages')
