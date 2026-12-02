"""Build editable Traditional Chinese submission reports from frozen project artifacts."""
import json, math, hashlib, shutil, csv
from pathlib import Path
from collections import Counter
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables/submission'; AS=ROOT/'reports/assets'
OUT.mkdir(parents=True,exist_ok=True); AS.mkdir(parents=True,exist_ok=True)
RUN=ROOT/'docs/project1b/run-20261123-v2'
sources=json.loads((ROOT/'data/sources.json').read_text(encoding='utf-8'))
cases=json.loads((RUN/'cases.json').read_text(encoding='utf-8'))
rows=[json.loads(s) for s in (RUN/'answers.jsonl').read_text(encoding='utf-8').splitlines()]
summary=json.loads((RUN/'summary.json').read_text(encoding='utf-8'))
manifest=json.loads((RUN/'manifest.json').read_text(encoding='utf-8'))
caseby={c['id']:c for c in cases}
rowby={(r['case_id'],r['variant']):r for r in rows}
LABELS=['有依據','與來源不符','資訊不足']

REF={
'law':('法務部（2024）','法務部。（2024年7月31日）。勞動基準法。全國法規資料庫。','https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=N0030001'),
'rest':('勞動部（2021）','勞動部。（2021年10月20日）。按時計酬（或按日計酬）之部分工時勞工，是否有休息日規定的適用？','https://www.mol.gov.tw/1607/28690/2282/2284/2292/7246/'),
'leave':('勞動部（2025b）','勞動部。（2025b年9月1日）。部分工時勞工應如何計給特別休假？','https://www.mol.gov.tw/1607/28690/2282/2284/2292/81202/'),
'ot':('勞動部（2025a）','勞動部。（2025a年9月5日）。加班費計算。','https://www.mol.gov.tw/1607/28162/28166/28180/81521/81707/'),
'prob':('勞動部（2026）','勞動部。（2026年9月3日）。勞工之試用有無期間之限制？','https://www.mol.gov.tw/1607/28690/2282/2326/2288/7100/'),
'court195':('臺灣臺北地方法院（2025）','臺灣臺北地方法院。（2025年8月29日）。114年度勞訴字第195號民事判決。司法院裁判書系統。',next(s['url'] for s in sources if s['id']=='JUD-PROB-195')),
'court161':('臺灣臺北地方法院（2026）','臺灣臺北地方法院。（2026年5月8日）。114年度勞簡字第161號民事判決。司法院裁判書系統。',next(s['url'] for s in sources if s['id']=='JUD-PROB-161')),
'news1':('吳欣紜（2026）','吳欣紜。（2026年7月31日）。工讀生勞檢434家開罰1581萬　1/4連2年違法。中央通訊社。','https://www.cna.com.tw/news/ahel/202607310234.aspx'),
'news2':('王鴻國（2025）','王鴻國。（2025年5月26日）。工讀生加班費常被消失 新北6月啟動專案勞檢。中央通訊社。','https://www.cna.com.tw/news/ahel/202505260250.aspx'),
'news3':('黃羿馨（2026）','黃羿馨。（2026年8月3日）。試用期寫不出C語言程式被炒 竹科工程師15年後提告結果曝。聯合新聞網。','https://udn.com/news/story/7321/9667261'),
'news4':('吳欣紜（2025）','吳欣紜。（2025年2月7日）。8日補班日 勞動部：雇主不得強迫請特休。中央通訊社。','https://www.cna.com.tw/news/ahel/202502070165.aspx'),
'fever':('Thorne等人（2018）','Thorne, J., Vlachos, A., Christodoulopoulos, C., & Mittal, A. (2018). FEVER: A large-scale dataset for fact extraction and verification. In M. Walker, H. Ji, & A. Stent (Eds.), Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 1 (Long Papers) (pp. 809–819). Association for Computational Linguistics.','https://doi.org/10.18653/v1/N18-1074'),
'legalqa':('Trautmann等人（2024）','Trautmann, D., Ostapuk, N., Grail, Q., Pol, A., Bonifazi, G., Gao, S., & Gajek, M. (2024). Measuring the groundedness of legal question-answering systems. In N. Aletras, I. Chalkidis, L. Barrett, C. Goanță, D. Preoțiuc-Pietro, & G. Spanakis (Eds.), Proceedings of the Natural Legal Language Processing Workshop 2024 (pp. 176–186). Association for Computational Linguistics.','https://doi.org/10.18653/v1/2024.nllp-1.14'),
'sharc':('Saeidi等人（2018）','Saeidi, M., Bartolo, M., Lewis, P., Singh, S., Rocktäschel, T., Sheldon, M., Bouchard, G., & Riedel, S. (2018). Interpretation of natural language rules in conversational machine reading. In E. Riloff, D. Chiang, J. Hockenmaier, & J. Tsujii (Eds.), Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing (pp. 2087–2097). Association for Computational Linguistics.','https://doi.org/10.18653/v1/D18-1233'),
'fresh':('Vu等人（2024）','Vu, T., Iyyer, M., Wang, X., Constant, N., Wei, J., Wei, J., Tar, C., Sung, Y.-H., Zhou, D., Le, Q., & Luong, T. (2024). FreshLLMs: Refreshing large language models with search engine augmentation. In L.-W. Ku, A. Martins, & V. Srikumar (Eds.), Findings of the Association for Computational Linguistics: ACL 2024 (pp. 13697–13720). Association for Computational Linguistics.','https://doi.org/10.18653/v1/2024.findings-acl.813'),
'ollama':('Ollama（無日期 a）','Ollama. (n.d.-a). Linux. Retrieved November 24, 2026, from','https://docs.ollama.com/linux'),
'qwen':('Ollama（無日期 b）','Ollama. (n.d.-b). Qwen3:8b [Model]. Retrieved November 24, 2026, from','https://ollama.com/library/qwen3:8b'),
'colab':('Google（無日期）','Google. (n.d.). Google Colab frequently asked questions. Retrieved November 23, 2026, from','https://research.google.com/colaboratory/faq.html'),
}

def font(size=32,bold=False):return ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc' if bold else 'C:/Windows/Fonts/msjh.ttc',size)
def charts():
    im=Image.new('RGB',(1600,720),'white'); d=ImageDraw.Draw(im)
    d.text((50,25),'相同 30 題與模型的觀察結果',font=font(40,True),fill='#172b4d')
    for i,v in enumerate(summary['variants']):
        y=140+i*170; d.text((50,y),v['variant'],font=font(44,True),fill='#172b4d')
        d.rectangle((140,y,140+int(v['accuracy_all']*1100),y+65),fill=['#9aa8b7','#4f7bb5','#2c786f'][i])
        d.text((150,y+9),f"{v['correct']}/30  {v['accuracy_all']:.1%}",font=font(30,True),fill='white')
        d.text((140,y+80),f"中位耗時 {v['median_seconds_all']:.1f} 秒　Macro-F1 {v['macro_f1']:.3f}",font=font(28),fill='#26384b')
    d.text((50,660),'刻意編選情境的描述性結果；不是實際案件法律正確率。',font=font(26),fill='#536274')
    im.save(AS/'results.png')
    im=Image.new('RGB',(1600,650),'white');d=ImageDraw.Draw(im)
    d.text((40,20),'從一句職場說法到可核對的資料',font=font(40,True),fill='#172b4d')
    steps=[('輸入與背景','保留已知條件\n明示缺漏資訊'),('主張拆解','辨識待查說法\n不展露內部思考'),('檢索與初稿','找官方摘要\n保留裁判限制'),('獨立來源複查','與初稿交叉核對\n不一致則保留判斷')]
    for i,(a,b) in enumerate(steps):
        x=40+i*390;d.rounded_rectangle((x,130,x+350,380),radius=16,fill='#eef3f6',outline='#9aaebc',width=3)
        d.text((x+20,160),a,font=font(31,True),fill='#172b4d');d.multiline_text((x+20,225),b,font=font(27),fill='#26384b',spacing=14)
        if i<3:d.text((x+355,230),'→',font=font(30),fill='#172b4d')
    d.text((40,445),'對外呈現：判斷摘要、還缺什麼、來源連結與適用限制',font=font(32,True),fill='#2c786f')
    d.text((40,520),'C 已包含 B 的 RAG 核心；A／B／C 僅供幕後實驗比較。',font=font(29),fill='#536274')
    im.save(AS/'workflow.png')

def base(title,project):
    d=Document(); sec=d.sections[0]
    sec.page_width=Inches(8.5);sec.page_height=Inches(11)
    sec.top_margin=sec.bottom_margin=Inches(.8);sec.left_margin=sec.right_margin=Inches(.85)
    sec.header_distance=sec.footer_distance=Inches(.35)
    for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption']:
        st=d.styles[name];st.font.name='Times New Roman';st._element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft JhengHei')
        st.font.color.rgb=RGBColor.from_string('000000'); st.font.size=Pt(11)
    normal=d.styles['Normal'];normal.paragraph_format.line_spacing=1.35;normal.paragraph_format.space_after=Pt(7)
    for name,size in [('Title',22),('Heading 1',16),('Heading 2',13),('Heading 3',11.5)]:
        d.styles[name].font.size=Pt(size);d.styles[name].font.bold=True
        d.styles[name].paragraph_format.space_before=Pt(13);d.styles[name].paragraph_format.space_after=Pt(7)
    for st in d.styles:
        for border in list(st.element.xpath('.//w:pBdr')):border.getparent().remove(border)
    d.styles['Title'].font.underline=False
    d.styles['Subtitle'].font.italic=False
    d.styles['Caption'].font.size=Pt(10);d.styles['Caption'].font.italic=False
    f=sec.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.CENTER
    f.add_run(project+'　｜　')
    fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');f._p.append(fld)
    d.add_paragraph('國立成功大學生成式人工智慧課程專案',style='Subtitle')
    d.add_paragraph(project,style='Subtitle');d.add_paragraph(title,style='Title')
    d.add_paragraph('姓名　【請填寫姓名】\n學號　【請填寫學號】\n課程／授課教師　【請填寫】\n報告日期　2026年11月24日\n繳交日期　2026年11月25日（依學生提供）')
    d.add_paragraph('本檔為可編輯報告。繳交前請核閱個人貢獻與 AI 協助揭露草稿，填妥基本資料，再自行轉存 PDF。')
    d.add_page_break();return d
def p(d,text,style=None):return d.add_paragraph(text,style)
def h(d,text,level=1):return d.add_heading(text,level)
def equation(d,left,numerator,denominator):
    para=d.add_paragraph();para.alignment=WD_ALIGN_PARAGRAPH.CENTER
    math=OxmlElement('m:oMath')
    def mr(parent,text):
        r=OxmlElement('m:r');t=OxmlElement('m:t');t.text=text;r.append(t);parent.append(r)
    mr(math,left+' = ')
    frac=OxmlElement('m:f');num=OxmlElement('m:num');den=OxmlElement('m:den')
    mr(num,numerator);mr(den,denominator);frac.append(num);frac.append(den);math.append(frac);para._p.append(math)
def table(d,title,headers,items,widths=None):
    cap=p(d,title,'Caption');cap.paragraph_format.keep_with_next=True
    t=d.add_table(rows=1,cols=len(headers));t.autofit=False
    if widths:
        for c,w in zip(t.columns,widths):c.width=Inches(w)
    for c,v in zip(t.rows[0].cells,headers):c.text=str(v)
    for row in items:
        for c,v in zip(t.add_row().cells,row):c.text=str(v)
    for ix,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr()
        trpr.append(OxmlElement('w:cantSplit'))
        if ix==0:
            repeat=OxmlElement('w:tblHeader');trpr.append(repeat)
        for ci,c in enumerate(row.cells):
            if widths:c.width=Inches(widths[ci])
            c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr=c._tc.get_or_add_tcPr(); borders=OxmlElement('w:tcBorders')
            for side in ['top','left','bottom','right']:
                b=OxmlElement('w:'+side);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');b.set(qn('w:color'),'D9D9D9');borders.append(b)
            tcpr.append(borders);mar=OxmlElement('w:tcMar')
            for side in ['top','left','bottom','right']:
                e=OxmlElement('w:'+side);e.set(qn('w:w'),'80');e.set(qn('w:type'),'dxa');mar.append(e)
            tcpr.append(mar)
            if ix==0:
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'F0F2F4');tcpr.append(sh)
            for para in c.paragraphs:
                if ix==0:para.paragraph_format.keep_with_next=True
                para.paragraph_format.space_after=Pt(3);para.paragraph_format.line_spacing=1.15
                if len(c.text)<20:para.alignment=WD_ALIGN_PARAGRAPH.CENTER
                for r in para.runs:r.font.size=Pt(10);r.bold=ix==0
    p(d,'');return t
def fig(d,path,caption,width=6.6):
    im=Image.open(path)
    width=min(width,7.5*im.width/im.height)
    para=d.add_paragraph();para.paragraph_format.keep_with_next=True
    para.add_run().add_picture(str(path),width=Inches(width));p(d,caption,'Caption')
def hyperlink(para,text,url):
    link=OxmlElement('w:hyperlink');link.set(qn('r:id'),para.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True))
    r=OxmlElement('w:r');pr=OxmlElement('w:rPr');color=OxmlElement('w:color');color.set(qn('w:val'),'245B87');pr.append(color);r.append(pr);t=OxmlElement('w:t');t.text=text;r.append(t);link.append(r);para._p.append(link)
def refs(d,ids):
    h(d,'參考文獻').paragraph_format.page_break_before=True
    p(d,'採 APA 第七版作者—年代格式。政府網頁依查核時顯示的更新日期著錄；實驗使用的摘要快照另保留於附錄。英文文獻保留原題名，中文解釋見正文文獻對照。')
    # Chinese entries by stroke-count-oriented author order, English alphabetically.
    order=['news2','news4','news1','law','rest','ot','leave','prob','news3','court195','court161','colab','ollama','qwen','sharc','fever','legalqa','fresh']
    for key in order:
        if key not in ids:continue
        text=REF[key][1];para=p(d,'');para.paragraph_format.left_indent=Inches(.5);para.paragraph_format.first_line_indent=Inches(-.5)
        para.paragraph_format.line_spacing=2
        para.paragraph_format.space_after=Pt(0)
        para.paragraph_format.keep_together=True
        if key in ['fever','legalqa','sharc','fresh']:
            marker='Findings of the Association' if key=='fresh' else 'Proceedings of the '
            start=text.index(marker);end=text.index(' (pp.',start)
        elif key.startswith('news'):
            start=text.rfind('。')+1; end=len(text)
            # Newspaper title italicized, article title remains roman.
            start=text.rfind('。',0,len(text)-1)+1;end=len(text)-1
        else:
            if 'Retrieved' in text:start=text.index('). ')+3;end=text.index(' Retrieved')
            else:
                start=text.index('）。')+2
                found=text.find('。',start);end=found if found>=0 else len(text)
        para.add_run(text[:start]);para.add_run(text[start:end]).italic=True;para.add_run(text[end:]+' ')
        hyperlink(para,REF[key][2],REF[key][2])
        if key in ['fever','legalqa','sharc','fresh']:
            acl={'fever':'N18-1074','legalqa':'2024.nllp-1.14','sharc':'D18-1233','fresh':'2024.findings-acl.813'}[key]
            para.add_run('　');hyperlink(para,'出版機構全文頁','https://aclanthology.org/'+acl+'/')
    return ids
def terms(d):
    table(d,'表　主要名詞與本案用法',['名稱與英文全名','中文解釋與適用界線'],[
    ('LLM · Large Language Model','大型語言模型，依文字輸入產生回答；本案採 Qwen3 8B。8B 約表示八十億參數的模型規模。'),
    ('AI · Artificial Intelligence','人工智慧，本案區分開發助手與受測作答模型，兩者不視為獨立法律專家。'),
    ('RAG · Retrieval-Augmented Generation','檢索增強生成，先找相關來源，再把來源提供給模型回答。'),
    ('LLM Wiki','大型語言模型輔助的知識維基；本案是有來源、日期與限制的三主題知識頁，不是自動更新的完整法規系統。'),
    ('TF-IDF · Term Frequency–Inverse Document Frequency','詞頻與逆文件頻率，以字元出現及稀有程度計算檢索相關性。'),
    ('Source Verification','來源複查，另次模型呼叫核對原主張與來源；不是法律專家認證。'),
    ('Chain-of-Thought','思考鏈，通常指模型的逐步推理表達；本案實作為可檢查的多階段流程，不擷取或公開模型內部思考。'),
    ('API · Application Programming Interface','應用程式介面，程式呼叫模型服務的入口；本案不使用付費外部模型 API。'),
    ('JSON · JavaScript Object Notation','JavaScript 物件表示法，用於儲存有欄位的題目、來源與模型結果。'),
    ('CSV · Comma-Separated Values','逗號分隔值，方便試算表開啟的逐題結果格式。'),
    ('JSONL · JSON Lines','逐行 JSON，每行保存一筆完整作答紀錄；與僅列分數的 CSV 不同。'),
    ('CPU · Central Processing Unit','中央處理器，本次本機實驗及 Colab 預設皆不以付費圖形處理器為必要條件。'),
    ('SHA-256 · Secure Hash Algorithm 256-bit','256 位元安全雜湊演算法，用檔案識別碼核對資料是否被改動，不代表內容已被法律專家認證。'),
    ('Notebook／Colab','互動式程式筆記本／Google 的雲端筆記本環境；.ipynb 是筆記本副檔名。'),
    ('Q4_K_M','Ollama 模型的量化格式識別標籤，屬以約四位元為主的混合量化，用以降低記憶體與儲存需求。不是本研究另行訓練的模型。')],[2.2,4.5])
def contribution(d,part):
    heading=h(d,'個人貢獻與 AI 協助揭露')
    if part=='A':heading.paragraph_format.page_break_before=True
    p(d,'以下為依專案對話及檔案紀錄整理的第一人稱草稿，繳交者須依實際參與情形確認或修訂；姓名及學號尚待填寫。')
    p(d,'我提出以臺灣勞動權益為應用方向，確認涵蓋工讀／部分工時、試用期、工時／加班三個主題。我要求以官方資料為優先，並納入裁判可能的差異與例外；新聞則作為問題背景。我也決定先採用本機模型，授權下載並實測 4B 與 8B 模型，並針對首次使用體驗要求移除幕後效能比較、改用白話資訊，讓網頁成為可展示的查詢雛型。')
    if part=='B':p(d,'我要求完成正式 1B 實驗，並要求分析方法有已發表論文作為依據。報告保留 C 相對 B 僅多符合一題的結果及時間成本，不以原先期待取代數據。正式報告繳交前，我仍須核閱題目、參考標籤、結果解釋及文獻引用；目前沒有可證明我已逐題獨立完成法律審核的紀錄。')
    p(d,'本專案使用 ChatGPT／Codex AI 助手協助需求整理、程式與網頁實作、Notebook 製作、公開資料及論文查找、測試情境與參考標籤草擬、本機執行操作、數據彙整、錯誤分析及報告初稿。Qwen3 8B 則是雛型與正式實驗實際呼叫的作答模型。這兩種角色分開：AI 助手協助開發與報告，Qwen3 產生被測量的模型回答。')
    p(d,'30 題參考標準與結果核讀含有 AI 協助，未經法律專家獨立標註，也沒有雙人一致性檢驗。來源查核與連結開啟不能取代法律專業審查。繳交者負責確認最終文字、個人貢獻說明與使用來源，不宣稱程式、標註、分析或報告均由本人未使用 AI 獨立完成。')
def source_appendix(d):
    h(d,'附錄 A　凍結知識來源索引').paragraph_format.page_break_before=True
    p(d,'下列 13 筆是實際模型使用的選段摘要，整理／核對日為 2026 年 11 月 20 日。同一部法律分成多筆檢索條目；13 筆不等於 13 部法律。只有 7 筆附短原文節錄，其他為摘要。摘要中的日期欄位及本次查得的網頁更新日期可能不同，兩者均保留，不回寫正式實驗快照。')
    for s in sources:
        h(d,s['id']+'　'+s['title'],2)
        kind={'law':'法規','official':'官方說明','judgment':'法院裁判','news':'新聞參考'}[s['kind']]
        meta=p(d,'來源類型：'+kind+'；快照記錄日期：'+s.get('date','未記錄')+'；短原文節錄：'+('有' if s.get('original_excerpt') else '無'))
        meta.paragraph_format.keep_with_next=True
        p(d,s['text']);p(d,'適用限制：'+s['caveat']);hyperlink(p(d,''),s['url'],s['url'])
    p(d,'NEWS-REDUCED-20261120 屬減班休息新聞參考，保留於資料索引，但不是三主題法規判斷的主要證據，也未把其內容擴張為所有工時安排的一般規則。')
def file_appendix(d,part):
    h(d,'附錄　檔案與重現方式')
    table(d,'表　繳交與可核對檔案',['檔案或位置','用途'],[
    (f'Project1{part}_Colab.ipynb','獨立上傳 Colab 即可使用；已內嵌必要程式及資料，不必掛載私人雲端硬碟。'),
    (f'Project1{part}_Report.docx','本可編輯報告；個人資料及貢獻揭露待繳交者確認。'),
    ('support/run-20261123-v2/answers.jsonl','90 次完整模型回答，逐行 JSON 紀錄；報告標籤分數不能代表每句回答皆正確。'),
    ('support/run-20261123-v2/cases.json、results.csv、summary.json','30 題輸入及參考標準、90 次逐題結果、重算摘要。'),
    ('support/run-20261123-v2/manifest.json','正式執行時間、排程、模型設定及檔案雜湊。'),
    ('support/link-audit.json、verification.json','參考連結與實際執行／交付檢查紀錄。')],[2.8,3.9])
    if part=='A':
        p(d,'操作順序：上傳 Project1A_Colab.ipynb → 選一般 CPU 執行階段 → 由上而下執行。第一次會從官方來源安裝 Ollama 並下載約 5.2 GB 模型，需網路及足夠磁碟／記憶體；完成後顯示實際查詢結果與筆記本內互動表單。CPU 是中央處理器（Central Processing Unit），不需購買雲端額度；資源不足時應停止並換可用執行階段，不能假設免費資源永遠可用（Google, n.d.）。')
        p(d,'原始展示網站仍以本機 server.py 啟動，網址為 http://127.0.0.1:8765/。Colab 版本使用筆記本內表單，不另開公開通道。Colab 的模型運算發生在該雲端執行階段，並不是連到作者的 Windows 電腦，也不是把真實個案留在本機；展示應輸入虛構情境。')
    else:
        p(d,'操作順序：上傳 Project1B_Colab.ipynb → 一般 CPU → 全部執行。預設只驗證雜湊並重算已封存實驗的統計、圖表、逐題錯誤與敏感度結果，不下載模型。這項分析重現與重新呼叫模型作答有別；若要新一輪 90 次作答，須自行將末段 RERUN_MODELS 改為 True，下載模型並等待執行，輸出存到新資料夾，不覆蓋正式資料。')
    p(d,'封存原始作答檔 answers.jsonl 的 SHA-256：\n'+hashlib.sha256((RUN/'answers.jsonl').read_bytes()).hexdigest())
    p(d,'課程規範追溯：老師影片約 4:30–5:30 說明 1A 中央機關應用與 Colab；約 7:00 說明 Notebook、PDF 與小於 200 MB MP4；約 11:00 說明 1B 數據分析及文獻引用；約 14:00 舉核能安全相關 RAG 與回答相似度的例子。本案採與任務相符的標籤評估，非照搬相似度。本次交付依學生要求先完成可編輯報告與 Notebook，錄影另由學生準備。')
    hyperlink(p(d,'課程影片資料夾：'),'Google Drive 課程資料夾','https://drive.google.com/drive/folders/1-5e6dMJnbUOhBxBGIwtv34X3BnhTqs_5')
    p(d,'連結查核於 2026 年 11 月 23 日進行，11 月 24 日完成補查。一般網頁以 HTTPS（Hypertext Transfer Protocol Secure，安全超文字傳輸協定）請求確認並核對標題；部分政府網站因本機 Python 憑證鏈驗證限制，改以網頁內容工具核對原站標題及內容，未關閉憑證驗證。詳細逐連結方式保留於 link-audit.json。連結有效不代表網頁日後不變；讀者應同時參照封存摘要與查閱日。')

def report_a():
    d=base('勞動有據\n從職場對話查證臺灣勞動權益\nLLM Wiki 雛型','Project 1A')
    h(d,'摘要')
    p(d,'本專案提出「勞動有據」，讓使用者從實際聽到的職場說法出發，查找臺灣勞動權益的相關來源。系統聚焦工讀／部分工時、試用期、工時／加班，將 13 筆法規、官方問答、裁判及新聞選段摘要整理成可追溯的知識維基。應用使用 Qwen3 8B 大型語言模型，依序拆解主張、檢索相關資料、產生初稿並獨立複查來源。對外提供白話判斷、缺漏條件及來源連結，避免把行政說明或單一判決直接當成所有個案的結論。')
    p(d,'本案創意在於把「主管的一句話」轉成可核對的主張，並將資訊不足視為有意義的結果；RAG、主張查證與多階段流程均已有研究，故不宣稱全球首創。完成成果包括本機查詢網頁、可獨立在 Colab 執行的互動 Notebook，以及另列於 1B 的 30 題比較實驗。1B 中一般 RAG 與完整流程分別符合 27／30 與 28／30 題，但完整流程較慢；此結果僅支持小題集上的有限觀察，不代表實際法律案件的正確率。')
    p(d,'關鍵詞：臺灣勞動權益、檢索增強生成、職場主張查證、來源複查、資訊不足。')
    h(d,'閱讀導覽')
    p(d,'第一至三章說明問題與創意；第四至五章說明資料與實作；第六至七章展示真實封存輸出與介面修正；第八章討論貢獻及限制；文末揭露個人貢獻與 AI 協助，附錄提供來源、名詞與重現檔案。')
    h(d,'一　臺灣問題背景與應用動機')
    p(d,'本案將「不知道如何把一句職場說法轉成查證問題」視為設計假設，而不是已經以問卷證明的臺灣勞工普遍行為。新聞提供的是權益爭點確實反覆出現的背景，不能單憑報導推論民眾法律知識或本系統必然改善權益。目標使用者為需要初步整理疑問的工讀生、兼職者及一般勞工；對應中央機關為勞動部，雛型可作為官方資料導讀的課程提案，並非受官方委託或認證。')
    table(d,'表 1　臺灣新聞與設計回應',['背景報導','與本案關係及可處理的疑問'],[
    ('工讀生勞檢（吳欣紜，2026）','2026 年報導回顧 2025 年檢查：1,852 家中 465 家違規，約 25.11%；434 家遭裁罰約 1,581 萬元。這是受檢樣本，不能推算全臺所有雇主的違規率。對應「我是工讀，所以保障不適用？」的查證入口。'),
    ('工讀加班費（王鴻國，2025）','報導指出新北專案關注加班費與出勤紀錄等問題。對應「一週只做二十小時，休息日就不用加給？」應先確認日期性質的情境。'),
    ('工程師試用期爭議（黃羿馨，2026）','2026 年報導的是約十五年前的僱用與解僱爭議，不是 2026 年新發生的解僱。用來說明試用期爭議須看事實及裁判理由；不把媒體摘要當作本案的法院證據。'),
    ('補班與特休（吳欣紜，2025）','報導提醒補班、請假及調整工時須分別釐清。用於說明日別與同意程序的重要性；雛型尚未涵蓋所有國定假日、補班及變形工時細節。')],[2.15,4.55])
    p(d,'這些情境共有的要害，是一句話常把身分、日期、制度與結論混在一起。例如「兼職沒有特休」同時假設身分決定保障；「試用期隨時可以解僱」則略過終止事由、程序及法院見解。系統先找出說法要核對的部分，再呈現適用條件，讓使用者能帶著更具體的問題查閱原站或諮詢。')
    h(d,'二　需求與服務邊界')
    p(d,'核心任務是回答三件事：這句說法要查什麼、手上的資料能支持到哪裡、還缺什麼事實。系統不以任意判定雇主違法為目標，也不自動計算所有工資、撰寫申訴書或預測訴訟勝率。只要資料不足以判斷特定個案，就提供需要確認的背景；不因使用者要求肯定答案而補造事實。')
    table(d,'表 2　三個主題與輸出界線',['主題','主要資料與可展示功能','不逕行判定的部分'],[
    ('工讀／部分工時','適用身分、休息日出勤、特休年資與出勤型態。','沒有到職日、日別或全年工時時，不精算個案休假／工資。'),
    ('試用期','官方問答與兩件裁判的見解及限制。','沒有試用約定、不適任事證與終止程序，不判個案解僱一定合法或違法。'),
    ('工時／加班','一般工時、延長工時、合意補休及到期未休。','未確認制度、日別、工資與時數，不直接給出個案應領金額。')],[1.25,2.7,2.75])
    h(d,'三　創意與現有方法的關係')
    p(d,'本案不把「用 AI 回答勞動法」本身當作創新。FEVER 已研究主張查證，FreshLLMs 已研究搜尋增強與錯誤前提問答；因此此作品的特色是針對臺灣職場對話設計輸入及證據呈現方式，而非發明新的基礎模型或全新檢索演算法（Thorne et al., 2018; Vu et al., 2024）。')
    p(d,'第一個設計重點是主張入口：從「主管說的話」開始，而非要求使用者先知道法條名稱。第二是條件可見：把年資、出勤日別、試用約定等背景與待查結論分開，顯示還需要哪些資訊。第三是來源有層次：法規、官方說明、裁判與新聞各有不同角色，不以一篇新聞或一件判決覆蓋其他材料。第四是把複查分歧轉為保留判斷，並留下來源供使用者核對。其價值仍需測試，不能僅憑流程較長就宣稱答案更可靠。')
    p(d,'B 與 C 不是互斥產品：C 已包含 B 的 RAG 核心，再加入拆解與獨立複查。網頁只呈現完整查詢流程；A／B／C 選項、實驗指標與後台分析移至 1B Notebook，避免使用者先理解研究設計才能查問題。')
    h(d,'四　知識資料與來源治理')
    p(d,'知識庫由 data/sources.json 與三主題 wiki 檔構成，共 13 筆摘要。同一法律分段檢索，使小型模型容易找到條件；每筆保留來源網址、日期、主題及適用限制。這是人工選編並由 AI 協助整理的快照，既未爬取所有法條，也沒有涵蓋全部法院判決。13 筆中的新聞主要保留背景用途；正式判斷仍應回到能支持特定主張的法律、官方說明或具體裁判文字。')
    p(d,'部分工時特休需合併閱讀勞基法第 38 條及勞動部對出勤型態的說明；不能將「休假日數」與「休假時數」混為同一量。補休則須保留勞工意願、雇主同意及期限屆滿未休的工資規則（法務部，2024；勞動部，2025a，2025b）。')
    p(d,'試用期資料尤其不能壓成單一口號。勞動部行政問答指出終止仍應依法辦理；本案收錄的臺北地院 114 年度勞訴字第 195 號及勞簡字第 161 號則包含對試用期評估與終止彈性的個案討論，同時保留不得濫用及合理證明等限制。報告不主張行政問答與裁判具有相同法律位階，也不稱兩件裁判必然適用所有案件；未查明是否確定或後續上訴結果（勞動部，2026；臺灣臺北地方法院，2025，2026）。')
    h(d,'五　AI 技術與實作流程')
    p(d,'大型語言模型（Large Language Model, LLM）指依文字輸入產生回答的模型；檢索增強生成（Retrieval-Augmented Generation, RAG）則在生成前先取得相關資料。本案用 Ollama 執行 Qwen3 8B，不以付費模型介面為必要條件，也未另行訓練或微調模型（Ollama, n.d.-a, n.d.-b）。')
    fig(d,AS/'workflow.png','圖 1　完整流程與對外資訊。此圖為依實際程式繪製的架構示意。')
    p(d,'檢索層使用中文字元一至三字片段的詞頻與逆文件頻率（Term Frequency–Inverse Document Frequency, TF-IDF），配合餘弦相似度找相關摘要。這是詞彙檢索，並非神經語意向量；同義詞、隱晦表達或超出快照內容時可能找不到合適證據。資料規模小使其易於在 Colab 重現，但不代表適合直接擴張成全國法律搜尋引擎。')
    p(d,'完整流程依序呼叫模型進行主張拆解、依檢索來源產生初稿，以及另次獨立來源複查。複查重新核對原主張與來源；若初稿與複查的確定標籤不一致，系統保留為資訊不足。明示未知條件也會觸發個案防護。這裡的「獨立」僅指另次模型呼叫，不表示另一位專家或另一種模型。')
    p(d,'使用者最初以思考鏈（Chain-of-Thought）描述想法；本案實際呈現可查核的主張、資料與結論，不要求公開模型內部推理。模型產生的理由亦不等於思考歷程的真實記錄。網頁保留短來源摘要及原站連結，將草稿與工程細節留在幕後，讓對外資訊集中於查詢需要。')
    table(d,'表 3　實作模組',['模組','責任'],[
    ('laborwiki/engine.py','讀取來源，以字元 TF-IDF 與餘弦相似度檢索。'),('laborwiki/model.py','對接本機 Ollama、模型設定與回應解析。'),('laborwiki/pipeline.py','直接回答、一般 RAG、拆解與複查流程；正式版本已凍結。'),('server.py 與 web/','本機雛型網頁，展示查詢、進度、來源與待確認資訊。'),('Project1A_Colab.ipynb','內嵌必要程式及來源，提供筆記本內互動查詢。')],[2.35,4.35])
    h(d,'六　成果展示與使用情境')
    p(d,'以下以正式實驗封存的三個 C 版本回答展示行為，並非新招募使用者的成效研究。表中保留輸入及標籤，可到附錄檔案逐字核對完整理由。標籤「有依據」只代表該核心主張與參考標準相符，不替整段文字或法律適用背書。')
    for cid in ['TPT05','TPR08','TOT05']:
        c=caseby[cid];r=rowby[(cid,'C')];h(d,cid+'　'+{'part_time':'部分工時','probation':'試用期','hours':'加班與補休'}[c['topic']],2)
        p(d,'輸入：'+c['input']).paragraph_format.keep_with_next=True
        p(d,'C 的標籤：'+str(r['predicted'])+'。參考標準：'+c['expected']+'。').paragraph_format.keep_with_next=True
        p(d,'設計上要讓讀者理解：'+c['rationale']).paragraph_format.keep_with_next=True
        p(d,'對應來源識別碼：'+'、'.join(c['sources']))
    fig(d,ROOT/'docs/ux-fixes/04-question-result.jpg','圖 2　本機網站查詢結果截圖。來源為專案修正後的實際介面紀錄。',6.3)
    h(d,'七　首次使用檢查與修正')
    p(d,'首次使用檢查由 AI 助手代入查詢者操作，目的在找介面障礙；沒有真人受試者與可用性量表，不能宣稱已證明滿意度或理解度提高。依使用者回饋，介面將模式比較與效能分析移到幕後，將工程術語改為白話，清楚區分查詢完成、需要補充背景與沒有足夠證據的狀態，並在結果旁放置來源入口。')
    table(d,'表 4　已處理問題與剩餘風險',['問題','修正與仍需留意之處'],[
    ('B、C 選單使查詢者必須理解實驗','產品統一完整查證流程；比較只保留在 1B。'),('來源與判斷之間不易辨認','以白話說明待查說法、缺漏背景及來源，避免只列分數。'),('本機模型等待時間長','提供執行進度與完成提示；並未因此縮短模型本身的運算。'),('複查可能過度保守','保留資訊不足，但仍將可回答卻棄答列為 1B 錯誤，不能把所有棄答都視為成功。')],[2.25,4.45])
    h(d,'八　貢獻與限制')
    p(d,'可交付的貢獻是可操作的雛型、能追溯來源的三主題小型知識庫，以及與產品分離的正式驗證材料。對使用者，預期用途是把模糊疑問整理成可帶去詢問的條件與來源；對勞動部服務提案，則示範如何以官方材料回應日常口語。這些為設計目的與應用潛力，目前沒有測量是否增加申訴成功率、節省真人諮詢時間或改善權益結果。')
    p(d,'1B 的 30 題結果為 A 21／30、B 27／30、C 28／30。C 比 B 多符合一題，但中位時間由 45.3 秒增至 80.8 秒，因此產品價值必須同時看結果及等待成本，不能以流程更完整取代實證。其餘分析、論文依據與逐題限制見獨立 1B 報告。')
    p(d,'下一步優先擴充自然對話、歧義輸入與未收錄例外，邀請法律專業者獨立核對，並以新題集驗證；來源應有定期更新與版本差異檢查。以上均為未完成工作。本次模型、檢索與來源複查沒有保證不產生錯誤，雛型適合課程展示與初步資料導讀。')
    contribution(d,'A')
    refs(d,['law','rest','leave','ot','prob','court195','court161','news1','news2','news3','news4','fever','fresh','ollama','qwen','colab'])
    source_appendix(d);h(d,'附錄 B　名詞表');terms(d);file_appendix(d,'A')
    d.save(OUT/'Project1A_Report.docx')

def report_b():
    d=base('勞動有據的效能驗證\n直接回答 一般 RAG 與多階段查證的比較','Project 1B')
    h(d,'摘要')
    p(d,'本研究以 30 題臺灣勞動權益合成情境，比較相同 Qwen3 8B 模型的直接回答（A）、一般檢索增強生成（B）與主張拆解、檢索及獨立來源複查（C）。三主題及三種參考標籤各有十題，共保留 90 次實際作答。主要指標為單一核心主張標籤符合率，規格失敗保留於分母；另計宏平均 F1、混淆矩陣、逐題配對及耗時。方法參考 FEVER 的主張分類、法律問答研究的分類與延遲評估，以及 ShARC 與 FreshLLMs 的相關任務設計，並明列改編界線。')
    p(d,'A、B、C 分別符合 21／30（70.0%）、27／30（90.0%）、28／30（93.3%）題，宏平均 F1 為 .743、.902、.933；中位耗時為 19.8、45.3、80.8 秒。C 相對 B 僅增加一題，兩版在十題資訊不足情境均符合。A 的四次單一主張規格失敗計入主要分母；事後僅看第一主張時 A 為 24／30。結果顯示本題集使用來源有幫助，但對多階段流程超越一般 RAG 的額外價值僅有有限描述性證據。題目及標準含 AI 協助、未經法律專家獨立標註，也不是隨機抽樣或完整未見案件測試，故不報母體信賴區間、顯著性或實際案件正確率。')
    p(d,'關鍵詞：主張查證、標籤符合率、宏平均 F1、來源複查、法律問答。')
    h(d,'閱讀導覽');p(d,'第一至二章提出研究問題及文獻方法；第三至六章交代資料、控制、計分與執行；第七至九章呈現結果、逐題錯誤與敏感度分析；第十章討論限制。附錄提供 30 題全文及參考理由、90 次作答索引、設定與重現方式。')
    h(d,'一　研究問題與比較目標')
    p(d,'1A 提出用職場對話查證勞動權益的雛型；1B 問的是這些設計在固定題目上是否產生可觀察差異。主要研究問題為 C 對 B 是否增加標籤符合題數，以及增加多少時間。次要問題為引入來源的 B 相對直接回答 A 是否改善，以及三版本對資訊不足是否有不同表現。')
    p(d,'臺灣工讀與工時爭議在新聞中反覆出現（吳欣紜，2026；王鴻國，2025），但新聞無法證明本系統有效。本實驗把「有效」縮小成可重算的標籤任務；未測真人理解、勞資爭議結果或整篇回答的法律品質。B 與 C 共用 RAG 核心，C 是整套加強流程，不是與 B 無關的另一套系統。')
    h(d,'二　論文依據與測量方法對照')
    p(d,'本章直接回答「其他論文是否也用這些方式分析回答效果」。最貼近三類主張分類的是 FEVER；最直接支持 Accuracy、Macro-F1 與平均延遲共同呈現的是法律問答來源支持研究。引用表示這些方法有研究先例，不等於原論文已驗證本案的臺灣勞動情境。')
    table(d,'表 1　文獻與本案方法的逐項對照',['論文與原研究方法','本案採用','改編界線'],[
    ('Thorne et al. (2018), FEVER；第 6 節與表 4 分開報告不要求證據及要求證據的正確率。','採用支持、反駁、資訊不足的主張分類概念，計算標籤符合率。','本案只核對單一核心標籤，沒有重現完整 FEVER 證據評分；缺事實與缺證據的情況也經本案改編。'),
    ('Trautmann et al. (2024)；第 6 節、表 3 及圖 2，以 Accuracy、Macro-F1 與平均延遲評估法律問答來源支持分類。','同列標籤符合率、宏平均 F1、平均延遲，另補中位數與逐題分析。','原任務是生成回答是否有來源支持的二元分類；本案判職場原主張三類。數值不能直接與該論文比較。'),
    ('Saeidi et al. (2018), ShARC；第 5 節評估 yes/no/more/irrelevant，以 micro／macro accuracy 呈現。','參考「需要更多資訊」亦為有效答案的任務思路。','原文不是 Macro-F1；本案未測追問生成品質、四類決策或多輪對話。'),
    ('Vu et al. (2024), FreshLLMs；比較搜尋增強及回答正確性，涵蓋錯誤前提。','以同一模型比較無來源與有來源版本，包含錯誤說法。','沒有完整複製其人工嚴格／寬鬆評分或 FreshQA 題集。')],[2.5,1.85,2.35])
    p(d,'FEVER 全名為 Fact Extraction and VERification（事實擷取與驗證）；ShARC 為 SHaping Answers with Rules and Conversation（以規則與對話形成回答）的資料集名稱。FreshLLMs 的論文全名 FreshLLMs: Refreshing Large Language Models with Search Engine Augmentation，意為「以搜尋引擎增強更新大型語言模型」，FreshQA 是其問答評估資料。Trautmann 等人的 Measuring the Groundedness of Legal Question-Answering Systems，意為「測量法律問答系統的來源支持程度」。本案借用任務及指標，並未使用這些資料集訓練模型。')
    p(d,'為使文獻支持清楚，報告整理階段補充核對 FEVER 與 Trautmann 等人的正式論文；不能因此聲稱所有引用與指標皆經外部事先登錄。正式執行前已固定題目、標籤及主要計分，執行後沒有依結果更換題目或參考答案。下列逐題配對、錯誤閱讀及首主張敏感度屬描述性或事後分析。')
    h(d,'三　資料集與參考標準')
    p(d,'30 題由本專案依凍結的 13 筆摘要編選，三主題各十題；全體標籤「有依據」「與來源不符」「資訊不足」各十題。題目刻意提供單一核心主張，部分問題明確列出未知背景，便於測量；因此並不代表一般人第一次使用時的自然對話分布。附錄 A 列出每題完整輸入、參考標籤、理由及來源識別碼。')
    table(d,'表 2　標籤操作定義',['標籤','本案定義與例子'],[
    ('有依據','在題目已給定適用條件下，核心說法可由指定資料支持。例如同意選補休後，依工作時數計算補休。'),('與來源不符','資料與核心說法有衝突。例如一般正常工時每週四十八小時完全符合第 30 條。'),('資訊不足','缺少必要個案事實或材料，不能支持確定結論。例如未知道職日卻斷定已達特休年資。')],[1.4,5.3])
    p(d,'參考標準由 AI 助手協助根據已選來源編寫並核讀，未由法律專家獨立標註，也沒有兩位標註者的一致性統計。故本報告稱「參考標準」與「標籤符合率」，避免把它當成司法真實或完整法律正確性。試用期裁判題只核對指定裁判如何描述限制，不推論所有解僱是否合法（臺灣臺北地方法院，2025，2026）。')
    p(d,'題目雖採新措辭，仍圍繞開發時已知的規則；先導輪也接觸部分輸入。不得稱為完全未見或外部獨立測試。開發模型比較的六題 4B／8B 測試另外保留，不納入此 30 題正式分母。新聞是背景，不作為法規標籤的唯一依據。')
    h(d,'四　實驗版本與控制條件')
    table(d,'表 3　三版本的差異',['版本','實際輸入與流程','模型呼叫總數'],[
    ('A 直接回答','相同 Qwen3 8B，依模型既有知識回答，不提供檢索來源。','30'),('B 一般 RAG','提供同一資料快照的相關檢索結果，一次產生答案。','30'),('C 完整流程','主張拆解 → 依主張檢索及初稿 → 另次來源複查；不一致則保留為資訊不足。','90')],[1.35,4.4,0.95])
    p(d,'固定條件包括來源快照、題目、參考標籤、模型識別碼及生成設定。B 與 C 使用相同來源集合，但拆解可能改變查詢與檢索子集，不能宣稱兩版每次看到的片段完全相同。比較的是整體流程，未逐一移除拆解或複查，因此不能把改善因果分別歸給某一個模組。模型與服務的安裝方式參照官方文件（Ollama, n.d.-a, n.d.-b）。')
    table(d,'表 4　正式執行設定',['設定','值'],[
    ('模型與格式','qwen3:8b；Q4_K_M 量化；未微調'),('執行服務','Ollama 0.40.16，本機 CPU'),('temperature／seed','溫度 0；亂數種子 42'),('think／num_ctx／num_predict','非推理模式；上下文上限 8192；單次輸出上限 1200 token'),('單次呼叫逾時','240 秒'),('正式執行期間','2026-11-23 15:09:44–16:23:04（臺灣時間），總計約 73.3 分鐘'),('執行次數','每題每版一次；90 次完整流程作答；底層模型呼叫合計 150 次')],[2.0,4.7])
    p(d,'token 指文字切分單位（文字詞元），不一定等於一個中文字；temperature（生成溫度）控制抽樣隨機程度，seed（亂數種子）用於固定抽樣起點。設定相同仍不保證換硬體、版本或雲端環境後逐字一致。本次沒有跨裝置測速，耗時只描述當次本機。')
    h(d,'五　指標定義與計分規則')
    p(d,'主要指標為 Accuracy（準確率；本案操作為標籤符合率）：正確單一核心標籤題數 ÷ 全部 30 題。每題只接受一個有效核心主張；格式或規格失敗皆留在分母且不算符合。資訊不足是有效標籤，與技術／規格失敗不同。本次四次失敗實際都是多主張輸出，不能寫成服務斷線。')
    p(d,'對每一類 k 計算 Precision（精確率，預測為該類者有多少符合參考類）、Recall（召回率，參考為該類者有多少被找出），F1 為二者的調和平均：F1ₖ = 2 × Precisionₖ × Recallₖ ÷（Precisionₖ + Recallₖ）。Macro-averaged F1（宏平均 F1）為三類 F1 的算術平均，各類等權；分母為零時該指標定為零。失敗輸出形成所屬參考類的漏判，並在混淆矩陣另外顯示。')
    equation(d,'Accuracy','符合參考標籤的題數','30')
    equation(d,'F1','2 × Precision × Recall','Precision + Recall')
    equation(d,'Macro-F1','F1有依據 + F1與來源不符 + F1資訊不足','3')
    p(d,'Confusion Matrix（混淆矩陣）以列為參考、欄為預測，供辨認過度棄答等錯誤。Latency（延遲）採每題完整版本流程的實際耗時，列平均與中位數；不是只算模型第一個字出現時間。逐題配對列出 B、C 共同符合、共同不符與單邊符合題數。上述標籤及延遲方法有文獻先例，但本案標籤定義與任務經過改編（Thorne et al., 2018; Trautmann et al., 2024）。')
    p(d,'參考來源識別碼的檢索涵蓋只查指定 ID 是否出現，不能證明引文完整、引用與主張語意相符，亦不是 FEVER 完整證據分數。它只用於排除個別失敗是否因為完全沒找到指定來源。本次未做回答每個事實的獨立語意評分，也沒有計算整篇法律答案正確率。')
    h(d,'六　執行程序與資料完整性')
    p(d,'先導輪 run-20261123 保存 11 次作答後停止：A 原先沿用「僅依來源」共用提示，與不提供來源的知識基準設定衝突。修正 A 的提示後，重新執行正式 v2；題目、參考標籤、B、C 流程不因結果而改動。先導資料保留但不併入分數，此修正與部分輸入已被接觸的限制均揭露。')
    p(d,'正式 v2 按已記錄排程完成 90 次作答，執行前後的來源與主要程式雜湊一致。answers.jsonl 保存原始結果，results.csv 提供逐題表，summary.json 提供彙整；Notebook 會從原始作答重新計算並比對封存摘要。未刪除失敗紀錄，也未事後更換參考答案。')
    p(d,'資料校驗使用 SHA-256（Secure Hash Algorithm 256-bit，256 位元安全雜湊演算法），可發現檔案改動，卻不能證明標註或法規解讀正確。90 次真實模型作答在本機完成；Colab 預設重現統計，兩者必須區分，不可把重算說成又完成一輪 90 次推論。')
    h(d,'七　主要與次要結果')
    table(d,'表 5　主要結果',['版本','符合／全部','標籤符合率','Macro-F1','平均秒','中位秒','規格失敗'],[(v['variant'],f"{v['correct']}/30",f"{v['accuracy_all']:.1%}",f"{v['macro_f1']:.3f}",f"{v['total_seconds']/30:.1f}",f"{v['median_seconds_all']:.1f}",v['errors']) for v in summary['variants']],[.5,.85,1,.85,.85,.85,.8])
    fig(d,AS/'results.png','圖 1　標籤符合率與中位耗時。全部版本使用相同 30 題；非跨硬體效能比較。')
    p(d,'B 相對 A 增加 6 題，為 20.0 個百分點；C 相對 B 只增加 1 題，為 3.3 個百分點。C 的中位耗時比 B 多約 35.5 秒、約 1.78 倍。準確率差異應以百分點表達，不能把 3.3 個百分點誤寫成大幅提升或顯著改善。')
    table(d,'表 6　主題別符合題數',['主題','A','B','C'],[({'part_time':'工讀／部分工時','probation':'試用期','hours':'工時／加班'}[k],)+tuple(f"{v[x]['correct']}/{v[x]['total']}" for x in 'ABC') for k,v in summary['topics'].items()],[2.8,1.2,1.2,1.2])
    for v in summary['variants']:
        table(d,f"表 7{v['variant']}　{v['variant']} 的混淆矩陣（列為參考、欄為預測）",['參考＼預測']+LABELS+['規格失敗'],[(lab,)+tuple(v['confusion'].get(lab,{}).get(x,0) for x in LABELS+['技術失敗']) for lab in LABELS],[1.5,1.2,1.45,1.2,1.2])
    p(d,'十題資訊不足中，B、C 均為 10／10，且都沒有在這十題錯下確定結論；本次不能宣稱 C 在這部分優於 B。A 九題資訊不足標籤符合，另一題為規格失敗；因此 A 的此類召回率為 .900，而不是說它在一題缺資訊情境下必然自信答錯。')
    table(d,'表 8　B、C 逐題配對',['情況','題數'],[('B、C 都符合',27),('B、C 都未符合',2),('只有 C 符合',1),('只有 B 符合',0)],[4.8,1.8])
    h(d,'八　逐題錯誤與改善分析')
    h(d,'唯一增加的符合案例',2)
    p(d,'TPT05 的輸入已說明同一公司工作滿兩年未滿三年，每週工作日數與全時同事相同，僅每天工時較短；待查的是「法定特休只給五日就足夠」。B 仍判資訊不足，C 判與來源不符，符合參考標準。拆解把背景與待查說法分開，與改善同時出現，但一題觀察不足以分別證明拆解或複查的因果效果。')
    h(d,'共同未符合的兩題',2)
    p(d,'TPT02 已提供滿八個月而未滿一年等條件，B 卻聲稱未提供年資；C 亦未穩定使用已給條件。TOT03 的來源已說明依加班工作時數計算補休，但 B 與 C 初稿仍要求額外資訊。兩題都已找到參考來源，觀察到的問題在條件使用與規則判讀，不能只歸因於檢索漏失。C 在兩題初稿與複查不一致時依既定防護轉為資訊不足；防護避免發布不一致的確定結論，也帶來不必要的棄答。')
    h(d,'A 的失敗種類',2)
    p(d,'TPT04、TPT08、TPR03、TOT05 的 A 回答各輸出兩個主張，把背景或限制另列為主張，違反單一核心規格。它們並非無效 JSON 或連線中斷。A 另在 TOT06 把一般正常工時每週四十八小時判為有依據；TPT02 則產生錯誤的特休計算說法。指定裁判的 TPR02、TPR05、TPR07 中 A 因資料不足棄答，而 B、C 取得來源後符合，具體顯示檢索在本題集的用途。')
    table(d,'表 9　結果不符與規格失敗索引',['題目','版本','觀察'],[
    ('TPT05','B','可由資料判斷卻棄答；C 是唯一改善題。'),('TPT02、TOT03','B、C','皆已找到參考來源，仍棄答；C 有初稿／複查分歧。'),('TPT04、TPT08、TPR03、TOT05','A','多主張規格失敗，主要指標保留分母。'),('TOT06、TPT02','A','明確規則或計算誤述。'),('TPR02、TPR05、TPR07','A','未取得指定裁判內容而棄答。')],[2.4,1,3.3])
    p(d,'此錯誤分析由 AI 助手協助逐題閱讀，不是法律專家獨立審查。沒有根據錯誤閱讀回頭改題目、標籤或重跑挑選較好的答案，也沒有以標籤符合替整段理由背書。')
    h(d,'九　事後敏感度與成本分析')
    p(d,'為檢查單一主張要求是否放大 A 的劣勢，另做事後敏感度分析：不檢查主張數，只採第一主張標籤與參考標準比對。A 變為 24／30（80.0%），B、C 仍為 27／30 與 28／30。這顯示 A 與 B 的部分差距來自輸出規格，不能把原本六題差距全說成法律知識改善。敏感度結果不是主要計分，也不保證第一主張就是完整正確答案。')
    table(d,'表 10　主要與事後計分的差異',['計分','A','B','C'],[('主要 單一核心規格', '21/30','27/30','28/30'),('事後 僅第一主張標籤','24/30','27/30','28/30')],[3.3,1,1,1])
    p(d,'C 的模型呼叫次數是 B 的三倍，卻只多符合一題。若目標是快速導讀資料，一般 RAG 可能更符合時間成本；若保留拆解與複查，則需讓使用者理解等待及保守棄答的原因。這是根據當次觀察的產品取捨，不代表在所有題型或硬體上 B 一定較合適。')
    p(d,'本次不做 p 值、母體信賴區間或宣稱統計顯著，因題目刻意編選、共享規則、樣本小且不是獨立隨機抽樣。每題每版只有一次作答，不能估計執行間變異；固定溫度及種子不能取代重複實驗。')
    h(d,'十　討論與效度限制')
    p(d,'最穩健的結論是：在此固定 30 題與設定下，提供相關資料的 B、C 比直接回答 A 更常符合參考標準；C 相對 B 的額外差異小且有時間代價。由於 A 的單一主張失敗影響分數，應連同敏感度結果閱讀，不能只展示最有利百分比。')
    p(d,'內部效度限制包括 AI 協助建立標準、先導提示修正、單一模型與每題一次、拆解後檢索子集可能不同。外部效度限制包括小型摘要庫、同規則合成題、明示核心及未知條件、沒有自然口語長對話或新法規案件。建構效度限制則是以標籤代理效能：沒有評估所有敘述、引用語意、追問是否有幫助或使用者能否因此作出更好的決定。')
    p(d,'後續應先邀請法律專家獨立標註新題目，加入更多自然對話及未收錄例外，並將拆解、檢索、複查逐一消融比較；消融實驗（Ablation Study）指每次移除一個模組以辨認其效果。也應重複模型執行並量測使用者等待及理解情形。以上為未完成的改善方向，不能寫成此次已有成果。')
    contribution(d,'B')
    refs(d,['news1','news2','law','leave','ot','prob','court195','court161','fever','legalqa','sharc','fresh','ollama','qwen','colab'])
    h(d,'附錄 A　30 題完整輸入與參考標準').paragraph_format.page_break_before=True
    p(d,'依題號排列；每一項均直接取自正式 cases.json。來源識別碼可到 1A 的 13 筆來源索引，或本 Notebook 內 data/sources.json 查得完整連結。下方理由為 AI 協助整理的參考理由，不是獨立法律鑑定。')
    for c in sorted(cases,key=lambda c:c['id']):
        h(d,c['id']+'　'+{'hours':'工時／加班','part_time':'工讀／部分工時','probation':'試用期'}[c['topic']],2)
        p(d,c['input']).paragraph_format.keep_with_next=True
        p(d,'參考標籤：'+c['expected']+'。理由：'+c['rationale']).paragraph_format.keep_with_next=True
        p(d,'來源：'+'、'.join(c['sources']))
    h(d,'附錄 B　90 次作答索引')
    p(d,'每列同一題三版本，— 代表未取得符合單一核心規格的預測。完整回答及理由位於隨附 answers.jsonl；下表不截取較好的重跑答案。')
    table(d,'表 B1　逐題預測',['題號','參考','A','B','C'],[(c['id'],c['expected'])+tuple(rowby[(c['id'],v)]['predicted'] or '—' for v in 'ABC') for c in sorted(cases,key=lambda c:c['id'])],[.85,1.4,1.45,1.45,1.45])
    h(d,'附錄 C　來源與設定校驗')
    p(d,'正式模型權重識別碼：\n'+manifest['model_digest'])
    table(d,'表 C1　正式來源索引',['識別碼','來源及日期'],[(s['id'],s['title']+'；'+s.get('date','')) for s in sources],[1.8,4.9])
    p(d,'每筆來源完整網址保存在內嵌資料及隨附 support/sources.json。主要程式及題庫的個別 SHA-256 識別碼以 manifest.json 為準，Notebook 逐檔比對後才重算。檔案路徑在 Windows 使用反斜線，在 Colab 讀取時轉換為斜線；不更動原始清單。')
    h(d,'附錄 D　補充名詞');terms(d);file_appendix(d,'B')
    d.save(OUT/'Project1B_Report.docx')

if __name__=='__main__':
    charts();report_a();report_b()
    for name in ['Project1A_Report.docx','Project1B_Report.docx']:print(OUT/name)
