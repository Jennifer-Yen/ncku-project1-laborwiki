const $ = (id) => document.getElementById(id);
const escapeHTML = (value) => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const examples = {part_time:'主管說：「你只是週末兼職，所以一律沒有特別休假。」我已在同一家公司工作一年，想確認這個說法。',probation:'公司說：「試用期沒過，我們不需要提出任何考核事實或理由，就可以隨時開除你。」我還沒拿到考核資料，想了解官方說明與法院見解。',hours:'主管說：「你這次平日加班，公司規定只能補休，不會給加班費。」我是適用勞基法的一般工時勞工，還沒有同意換補休。'};
let sources = [], currentResult = null, sourceKind = 'evidence', busy = false, wikiRequest = 0;
function friendlyError(message) {
 const text=String(message||'');
 if (/JSON|schema|超過長度限制|模型分類|標籤|互相矛盾|主張格式|claims/.test(text)) return '這次沒有產生可靠的回答。請把問題縮短為一個說法，再按「開始查證」重試；也可以先到「勞動權益懶人包」查閱法規與案例。';
 if (/fetch|connect|timeout|timed out|URLError|11434|模型.*連|服務.*連/i.test(text)) return '查證服務目前無法完成連線。請稍後重試；你仍可先閱讀「勞動權益懶人包」。';
 return text;
}
function clarificationText(value) {
 const text=String(value||'').trim();
 if (/到職日期/.test(text)&&/排班/.test(text)) return '你何時到職？每週上班幾天、每天幾小時？';
 if (/[？?]$/.test(text)) return text;
 const common={時薪:'你的每小時工資是多少？',加班時數:'這次實際加班幾小時？',試用約定:'試用期間怎麼約定？例如多久、如何評估工作表現。',考核資料:'公司提供了哪些考核資料或不適任的說明？',年資具體天數:'你的到職日期是哪一天？',工時比例:'你和全時同事各自每週正常上班幾小時？',出勤型態細節:'你每週上班幾天、每天幾小時？'};
 return common[text]||`請補充「${text}」的具體情況。`;
}
async function api(path, options) {
 const r = await fetch(path, options); const data = await r.json(); if (!r.ok) throw Error(data.error || '無法取得資料'); return data;
}
async function refreshStatus() {
 try {const r=await api('/api/status'); $('source-count').textContent=`${r.sources} 筆來源`;
 $('status-text').textContent=r.model.ready ? '查證服務已就緒' : r.model.connected ? '查證服務尚未就緒 · 可先閱讀懶人包' : '查證服務未連接 · 可先閱讀懶人包';
 $('status-dot').classList.toggle('pending',!r.model.ready);
 } catch(e) {$('status-text').textContent='無法連接展示伺服器';$('status-dot').classList.add('pending');}
}
function renderSources() {
 const pool=currentResult ? [...currentResult.evidence,...currentResult.news] : sources;
 $('source-count').textContent=`${pool.length} 筆來源`;
 const filtered=pool.filter(s=>sourceKind==='news'?s.kind==='news':sourceKind==='judgment'?s.kind==='judgment':['law','official'].includes(s.kind));
 const types={law:'法規',official:'官方說明',judgment:'個案判決',news:'新聞・僅供參考'};
 $('source-list').innerHTML=filtered.length ? filtered.map(s=>`<article class="source"><div class="meta">${types[s.kind]} · ${escapeHTML(s.date)}</div><a href="${escapeHTML(s.url)}" target="_blank" rel="noopener">${escapeHTML(s.title)}</a><p>${escapeHTML(s.text)}</p><details><summary>適用條件與原文</summary><p>${escapeHTML(s.caveat.replace('或正式測試標準答案',''))}</p>${s.original_excerpt?`<p>原文短節錄：${escapeHTML(s.original_excerpt)}</p>`:''}</details></article>`).join('') : '<p class="muted">這次檢索沒有此類來源，可在勞動權益懶人包查看其他來源。</p>';
}
function renderResult(r) {
 currentResult=r; const preview=!r.generated;
 const original=String($('conversation').value||'').split('\n補充情況：')[0];
 const directQuestion=/[？?]|請問|想知道|有沒有/.test(original)&&!/[「『“"]|說[：:]/.test(original);
 const title=preview?'相關資料預覽':directQuestion?'你的問題，查到哪些依據？':'這個說法，有依據嗎？';
 const courtNote=r.evidence.filter(s=>s.kind==='judgment').length>1?'<aside class="court-note"><b>法院案例有不同看法</b><p>試用期的官方說明與不同判決，對結束僱傭關係的條件有不同看法。個案判決不能直接套用到每個人；請一併查看案情與適用條件。</p></aside>':'';
 $('result').innerHTML=`<div class="result-head"><div><h2>${title}</h2><small>依你提供的情境整理，請一併核對適用條件與原始來源。</small></div></div>`+r.claims.map((c,i)=>{
 const excerpts=c.excerpts||r.evidence.filter(s=>c.source_ids.includes(s.id)).map(s=>({source_id:s.id,text:s.text}));
 const explanation=c.uncertainty_reason==='model_disagreement'?'這次自動核對未能得到一致判定。以下僅列相關規則，請先核對原始來源。':c.verdict==='資訊不足'?(c.missing.length||c.question?'還缺少影響判斷的背景，請補充下方問題。':'目前收錄的資料不足以判定；你可以補充具體情境，或先核對原始來源。'):'以下是引用來源中的規則重點，請一併確認適用條件。';
 const cls=directQuestion?'unsure':c.verdict==='與來源不符'?'bad':c.verdict==='有依據'?'':'unsure';
 return `<article class="claim"><span class="verdict ${cls}">${escapeHTML(c.uncertainty_reason==='model_disagreement'?'自動核對不一致，暫不下結論':directQuestion&&c.verdict!=='資訊不足'?'查到以下相關規則':({有依據:"這句話有資料支持",與來源不符:"這句話與查到的資料不符",資訊不足:"還不能判斷，需要更多資料"})[c.verdict] || c.verdict)}</span><div class="claim-title">${escapeHTML(directQuestion?original:c.claim)}</div><p>${explanation}</p>${excerpts.length?`<h3>資料怎麼說（來源摘要摘錄）</h3>${excerpts.map(x=>`<blockquote class="grounded-excerpt">${escapeHTML(x.text)}</blockquote>`).join('')}`:''}<h3>判斷依據（點開看原文）</h3><div>${c.source_ids.map(id=>{const s=r.evidence.find(x=>x.id===id);return s?`<a class="citation" href="${escapeHTML(s.url)}" target="_blank" rel="noopener">${escapeHTML(s.title)}</a>`:''}).join('')}</div>${c.missing.length?`<h3>還需要確認</h3><ul>${c.missing.map(x=>`<li>${escapeHTML(clarificationText(x))}</li>`).join('')}</ul>`:''}${c.question&&!c.missing.length?`<div class="question"><h3>還需要釐清的問題</h3><p>${escapeHTML(clarificationText(c.question))}</p></div>`:''}</article>`;
 }).join('')+courtNote+(r.claims.some(c=>c.verdict==='資訊不足')?`<form id="followup-form" class="followup-form"><label for="followup">補充情況，接著確認</label><p>回答上面的問題即可，不必重新輸入整段對話。</p><textarea id="followup" maxlength="1200" placeholder="例如：到職多久、實際上班時間，或公司提供的說明。" required></textarea><button class="primary" type="submit">加入補充，重新查證</button></form>`:'')+`<div class="result-foot">以上依所提供情境與已收錄來源整理；若事實、適用條件或資料日期不同，結論可能改變。個案爭議可向所在地勞工主管機關進一步確認。</div>`;
 const followup=$('followup-form');if(followup)followup.onsubmit=e=>{e.preventDefault();const extra=$('followup').value.trim();if(!extra)return;const combined=$('conversation').value+'\n補充情況：'+extra;if(combined.length>5000){$('error').textContent='補充後超過5000字，請先精簡原問題再送出。';$('error').hidden=false;$('error').scrollIntoView({block:'center'});return;}$('conversation').value=combined;$('conversation').dispatchEvent(new Event('input'));$('check-form').requestSubmit();};
 renderSources(); $('result').hidden=false;if($('view-check').hidden){$('completion-message').textContent='你的查證已完成。';$('completion-notice').hidden=false;}else{$('result').focus({preventScroll:true});$('result').scrollIntoView({block:'start'});}
}
function renderMarkdown(text) {
 // Text remains escaped. Only trusted http(s) source links become clickable.
 let inSource=false;
 const content=text.split(/\n\n+/).filter(block=>!block.startsWith('收錄方式：')).map(block=>{
  block=block.replace(/\[[-A-Z0-9]+\] /g,'');
  for(const source of sources) block=block.replaceAll(source.id,source.title);
  block=block.replace('資料快照：','資料整理日期：').replace('此專案未確認是否確定','此處尚未確認判決是否已確定').replace('或正式測試標準答案','').replace('初版由本次AI助手依公開資料整理，未經法律專家審閱。','本頁依公開資料整理，未經法律專家審閱。').replace(/\[[-A-Z0-9]+\] /g,'');
  if(block.startsWith('### ')){const close=inSource?'</details>':'';inSource=true;return `${close}<details class="wiki-source"><summary>${escapeHTML(block.slice(4))}</summary>`;}
  if(block.startsWith('## ')){const close=inSource?'</details>':'';inSource=false;return `${close}<h2>${escapeHTML(block.slice(3))}</h2>`;}
  if(block.startsWith('# '))return `<h2>${escapeHTML(block.slice(2))}</h2>`;
  let safe=escapeHTML(block).replace(/https?:\/\/[^\s<]+/g,url=>`<a href="${url}" target="_blank" rel="noopener">查看原始來源</a>`).replace(/- \[([^\]]+)\]\((part_time|probation|hours)\.md\)/g,(_,title,id)=>`<button class="wiki-inline-link" data-topic-link="${id}">${title}</button>`);
  return `<p>${safe.replace(/\n/g,'<br>')}</p>`;
 }).join('');
 return content+(inSource?'</details>':'');
}
async function loadWiki(topic) {const request=++wikiRequest;$('wiki-content').textContent='正在載入這個主題…';try {const r=await api(`/api/wiki?topic=${topic}`);if(request!==wikiRequest)return;$('wiki-content').innerHTML=`<div class="wiki-start"><h2>把你的情況帶進來查</h2><p>${escapeHTML(({part_time:'想知道兼職有沒有特休？先準備年資與每週工作日數。',probation:'想知道試用期被解僱是否合理？先整理約定、公司說的理由與考核資料。',hours:'想問加班費或補休？先說明加班日期、時數，以及是否同意換補休。'})[topic])}</p><button class="primary" data-ask-topic="${topic}">用這個主題提問</button></div>`+renderMarkdown(r.markdown);}catch(e){if(request===wikiRequest)$('wiki-content').textContent=friendlyError(e.message);}}
$('wiki-content').onclick=e=>{const ask=e.target.closest('[data-ask-topic]');if(ask){document.querySelector('[data-view="check"]').click();$('topic').value=ask.dataset.askTopic;$('conversation').focus();return;}const b=e.target.closest('[data-topic-link]');if(b){document.querySelectorAll('[data-wiki]').forEach(x=>x.classList.toggle('selected',x.dataset.wiki===b.dataset.topicLink));loadWiki(b.dataset.topicLink);$('wiki-content').scrollIntoView({behavior:'smooth'});}};
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{document.querySelectorAll('.view').forEach(v=>v.hidden=v.id!==`view-${b.dataset.view}`);document.querySelectorAll('[data-view]').forEach(x=>x.classList.toggle('active',x===b));if(b.dataset.view==='wiki')loadWiki(document.querySelector('[data-wiki].selected').dataset.wiki); if(b.dataset.view==='check'&&currentResult){$('completion-notice').hidden=true;$('result').focus({preventScroll:true});$('result').scrollIntoView({block:'start'});}else document.querySelector('main').scrollIntoView({block:'start'});});
document.querySelectorAll('[data-example]').forEach(b=>b.onclick=()=>{$('conversation').value=examples[b.dataset.example];$('topic').value=b.dataset.example;$('conversation').dispatchEvent(new Event('input'));$('conversation').focus();});
document.querySelectorAll('[data-wiki]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[data-wiki]').forEach(x=>x.classList.toggle('selected',x===b));loadWiki(b.dataset.wiki);});
document.querySelectorAll('[data-source-kind]').forEach(b=>b.onclick=()=>{sourceKind=b.dataset.sourceKind;document.querySelectorAll('[data-source-kind]').forEach(x=>x.classList.toggle('selected',x===b));renderSources();});
$('conversation').oninvalid=()=>{$('conversation').setCustomValidity('請先輸入想確認的說法或情況。');};
$('conversation').oninput=()=>{$('conversation').setCustomValidity('');$('error').hidden=true;if(currentResult){currentResult=null;$('result').hidden=true;renderSources();}$('char-count').textContent=`${$('conversation').value.length} / 5000`;};
$('refresh-status').onclick=refreshStatus;
$('show-result').onclick=()=>{document.querySelector('[data-view="check"]').click();$('completion-notice').hidden=true;if(!$('error').hidden)$('error').scrollIntoView({block:'center'});};
$('check-form').onsubmit=async e=>{
 e.preventDefault();if(busy)return;if(!$('conversation').value.trim()){$('error').textContent='請先輸入想確認的說法或情況。';$('error').hidden=false;$('conversation').focus();return;}busy=true;currentResult=null;$('completion-notice').hidden=true;$('submit').disabled=true;$('submit').textContent='正在查證…';$('result').hidden=true;$('conversation').readOnly=true;$('topic').disabled=true;document.querySelectorAll('[data-example]').forEach(b=>b.disabled=true);$('error').hidden=true;$('activity').hidden=false;
 let stage='正在準備查證';
 const started=Date.now();const update=()=>{const message=`${stage}，請保留此頁。可能需要數分鐘`;$('activity-label').textContent!==message&&($('activity-label').textContent=message);$('activity-time').textContent=` · 已等待 ${Math.floor((Date.now()-started)/1000)} 秒`;};update();$('activity').scrollIntoView({block:'center'});const timer=setInterval(update,1000);
 try{let r=await api('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:$('conversation').value,topic:$('topic').value,mode:'C'})});
 const jobId=r.job_id;
 while(r.status==='running'){if(Date.now()-started>15*60*1000)throw Error('等待超過15分鐘。伺服器可能仍在處理，請稍後查看或重新啟動。');await new Promise(resolve=>setTimeout(resolve,1500));r=await api(`/api/jobs/${jobId}`);if(r.stage)stage=r.stage;}
 if(r.status==='error')throw Error(r.error);renderResult(r.result);
 }catch(err){$('error').textContent=friendlyError(err.message);$('error').hidden=false;if($('view-check').hidden){$('completion-message').textContent='這次查證有狀況，請返回查看說明。';$('completion-notice').hidden=false;}else $('error').scrollIntoView({block:'center'});}finally{clearInterval(timer);$('activity').hidden=true;$('submit').disabled=false;$('submit').textContent='開始查證';$('conversation').readOnly=false;$('topic').disabled=false;document.querySelectorAll('[data-example]').forEach(b=>b.disabled=false);$('result').hidden=!currentResult;busy=false;}
};
refreshStatus();api('/api/sources').then(r=>{sources=r;renderSources();}).catch(e=>{$('source-list').textContent=e.message;});
