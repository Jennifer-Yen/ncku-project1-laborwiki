// Regression checks for result visibility, text safety, and disclosure markup.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const nodes = new Map();
function node(id) {
 if (!nodes.has(id)) nodes.set(id, {hidden:id==='result',classList:{toggle(){}},
  focus(){assert.equal(this.hidden,false,'Result must be visible before focus');this.focused=true;},
  scrollIntoView(){this.scrolled=true;}, innerHTML:'',textContent:''});
 return nodes.get(id);
}
const context = vm.createContext({document:{getElementById:node,querySelectorAll:()=>[]},
 fetch:async path=>({ok:true,json:async()=>path==='/api/sources'?[]:{sources:0,model:{ready:true}}}),
 setInterval,clearInterval,setTimeout,Event:class{},console});
vm.runInContext(fs.readFileSync('web/app.js','utf8'),context);
const html=vm.runInContext('renderMarkdown("# Topic\\n\\n## Sources\\n\\n### [LAW-01] Title\\n\\n<script>alert(1)</script>\\n\\n## Related")',context);
assert.ok(html.includes('&lt;script&gt;'));
assert.ok(!html.includes('<script>'));
assert.ok(html.indexOf('</details>') < html.indexOf('<h2>Related'));
vm.runInContext('renderResult({generated:true,claims:[],evidence:[],news:[]})',context);
assert.equal(node('result').hidden,false);
assert.equal(node('result').focused,true);
assert.equal(node('result').scrolled,true);
console.log('PASS: escaped source text, closed disclosures, visible and focused result');

const error=vm.runInContext('friendlyError("模型未產生有效 JSON；換用較大模型")',context);
assert.ok(!error.includes('JSON'));
assert.ok(error.includes('重試'));
console.log('PASS: invalid model output gives a plain-language recovery message');

vm.runInContext(`renderResult({generated:true,claims:[{claim:'可以算出金額嗎？',verdict:'資訊不足',reason:'還缺工作時數。',source_ids:[],missing:['實際加班幾小時？'],question:'實際加班幾小時？'}],evidence:[],news:[]})`,context);
assert.ok(node('result').innerHTML.includes('補充情況，接著確認'));
assert.equal((node('result').innerHTML.match(/實際加班幾小時？/g)||[]).length,1,'Do not repeat the same clarification twice');
let submitted=0;
node('conversation').value='原始問題';
node('conversation').dispatchEvent=()=>{};
node('followup').value='加班兩小時';
node('check-form').requestSubmit=()=>submitted++;
node('followup-form').onsubmit({preventDefault(){}});
assert.equal(node('conversation').value,'原始問題\n補充情況：加班兩小時');
assert.equal(submitted,1);
node('conversation').value='甲'.repeat(4999);
node('followup-form').onsubmit({preventDefault(){}});
assert.equal(submitted,1,'Oversized combined input must not be submitted');
assert.ok(node('error').textContent.includes('超過5000字'));
console.log('PASS: clarification is unique, preserves context, and validates combined length');

vm.runInContext(`renderResult({generated:true,claims:[{claim:'主管說法',verdict:'與來源不符',reason:'模型自行延伸的規則',source_ids:['S'],missing:[],question:'',excerpts:[{source_id:'S',text:'補休須經同意。'}]}],evidence:[{id:'S',kind:'official',date:'2026',title:'來源',url:'https://example.org',text:'補休須經同意。',caveat:''}],news:[]})`,context);
assert.ok(node('result').innerHTML.includes('補休須經同意。'));
assert.ok(!node('result').innerHTML.includes('模型自行延伸的規則'));
console.log('PASS: visible rules are cited source excerpts, not free-form model additions');

vm.runInContext(`renderResult({generated:true,claims:[{claim:'資料外問題',verdict:'資訊不足',reason:'缺資料。',source_ids:[],missing:[],question:''}],evidence:[],news:[]})`,context);
assert.ok(node('result').innerHTML.includes('你可以補充具體情境'));
assert.ok(node('result').innerHTML.includes('補充情況，接著確認'));
console.log('PASS: an unresolved result still offers a next action when no clarification was generated');

vm.runInContext(`renderResult({generated:true,claims:[{claim:'待核對說法',verdict:'資訊不足',uncertainty_reason:'model_disagreement',reason:'後台內容',source_ids:[],missing:[],question:''}],evidence:[],news:[]})`,context);
assert.ok(node('result').innerHTML.includes('自動核對不一致，暫不下結論'));
assert.ok(!node('result').innerHTML.includes('還缺少影響判斷的背景'));
console.log('PASS: model disagreement is stated openly and is not blamed on missing user facts');

node('view-check').hidden=true;
vm.runInContext(`renderResult({generated:true,claims:[],evidence:[],news:[]})`,context);
assert.equal(node('completion-notice').hidden,false);
assert.equal(node('completion-message').textContent,'你的查證已完成。');
console.log('PASS: results finishing while reading Wiki show an in-page completion notice');

assert.equal(vm.runInContext('clarificationText("時薪")',context),'你的每小時工資是多少？');
assert.equal(vm.runInContext('clarificationText("加班時數")',context),'這次實際加班幾小時？');
console.log('PASS: terse clarification fields are presented as plain actionable questions');
node('conversation').value='我是兼職，請問我有沒有特休？\n補充情況：工作一年。';
vm.runInContext(`renderResult({generated:true,claims:[{claim:'兼職沒有特休',verdict:'與來源不符',source_ids:[],missing:[],question:''}],evidence:[],news:[]})`,context);
assert.ok(node('result').innerHTML.includes('我是兼職，請問我有沒有特休？'));
assert.ok(node('result').innerHTML.includes('查到以下相關規則'));
assert.ok(!node('result').innerHTML.includes('兼職沒有特休'));
assert.ok(!node('result').innerHTML.includes('這句話與查到的資料不符'));
node('conversation').value='主管說：「兼職沒有特休。」';
vm.runInContext(`renderResult({generated:true,claims:[{claim:'兼職沒有特休',verdict:'與來源不符',source_ids:[],missing:[],question:''}],evidence:[],news:[]})`,context);
assert.ok(node('result').innerHTML.includes('這句話與查到的資料不符'));
console.log('PASS: direct questions keep original wording; quoted claims retain verification labels');
