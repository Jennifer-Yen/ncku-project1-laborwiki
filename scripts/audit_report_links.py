"""Audit reference URLs, preserving HTTP results rather than claiming all sites work."""
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
from pathlib import Path
import re
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
extra=[
('FEVER','https://aclanthology.org/N18-1074/'),
('法律問答來源支持','https://aclanthology.org/2024.nllp-1.14/'),
('ShARC','https://aclanthology.org/D18-1233/'),
('FreshLLMs','https://aclanthology.org/2024.findings-acl.813/'),
('新北工讀新聞','https://www.cna.com.tw/news/ahel/202505260250.aspx'),
('試用期新聞','https://udn.com/news/story/7321/9667261'),
('補班日新聞','https://www.cna.com.tw/news/ahel/202502070165.aspx'),
('Ollama Linux','https://docs.ollama.com/linux'),
('Qwen3 8B','https://ollama.com/library/qwen3:8b'),
('Colab說明','https://research.google.com/colaboratory/faq.html')]
sources=json.loads((ROOT/'data/sources.json').read_text(encoding='utf-8'))
urls={s['url']:s['title'] for s in sources}
urls.update({url:name for name,url in extra})

def check(item):
    url,title=item
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=35) as response:
            data=response.read(2000000)
            encoding=response.headers.get_content_charset() or 'utf-8'
            text=data.decode(encoding,errors='replace')
            m=re.search(r'<title[^>]*>(.*?)</title>',text,re.I|re.S)
            return {'name':title,'url':url,'http_status':response.status,'final_url':response.geturl(),
                    'page_title':re.sub(r'\s+',' ',m.group(1)).strip() if m else '',
                    'bytes_checked':len(data),'access':'HTTP可讀；標題另與人工／網頁內容核對'}
    except Exception as exc:
        return {'name':title,'url':url,'http_status':getattr(exc,'code',None),'error':str(exc),
                'access':'自動存取失敗，需另以瀏覽器或網頁工具查驗，不直接認定連結失效'}

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=6) as pool:rows=list(pool.map(check,urls.items()))
    result={'checked_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'scope':'來源附錄與報告引用URL，HTTP狀態不是法律內容背書','rows':rows}
    (ROOT/'reports/link-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    for row in rows:print(row['http_status'],row['name'],row.get('page_title',row.get('error','')))
    for paper in ['N18-1074','2024.nllp-1.14','D18-1233','2024.findings-acl.813']:
        with urllib.request.urlopen('https://aclanthology.org/'+paper+'.bib',timeout=30) as r:
            (ROOT/'reports'/f'{paper}.bib').write_bytes(r.read())
