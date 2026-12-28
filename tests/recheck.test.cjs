// 実際に配信する計算器を外部依存なしで読み、1日の総人時と期間換算の境界を確認する。
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {runInNewContext} = require('node:vm');
const fragment = readFileSync('aioni/templates/recheck.html','utf8');
const elements = new Map();
for(const [,name,markup] of fragment.matchAll(/id="recheck-([\w-]+)"([^>]*)>/g)){
  const value = markup.match(/value="([^"]*)"/)?.[1];
  elements.set(name, {value,defaultValue:value,dataset:{},events:{},addEventListener(k,fn){this.events[k]=fn},
    setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]}});
}
const el = n => elements.get(n);
runInNewContext(readFileSync('static/js/recheck.js','utf8'),{document:{
  readyState:'complete',getElementById:id=>el(id.replace(/^recheck-/,''))}});
const out = name=>el(name).textContent;
const put = (k,v)=>{el(k).value=String(v);el(k).events.input({isComposing:false});};
assert.equal(out('work'),'9時間9分');
assert.equal(out('total'),'9時間54分');
assert.equal(out('period'),'75,600円分の減少');
assert.match(out('limit'), /36\.9秒/);
el('try').events.click();
assert.equal(out('diff'),'2分6秒の増加');
assert.equal(out('daily'),'63円分の増加');
assert.equal(out('period'),'1,260円分の増加');
put('alerts','１，０９８');
assert.equal(out('work'),'11時間17分6秒');
put('alerts',0);
assert.equal(out('limit'),'境目なし');
put('other','721');
assert.equal(out('diff'),'1分の増加');
put('alerts',1350);put('other',45);put('seconds',30);
assert.equal(out('diff'),'差なし');
put('seconds','30.01');
assert.equal(el('calc').dataset.state,'more');
for(const [key,value] of [['hours',''],['wage','-1'],['days','0'],['alerts','1.5'],['alerts','1,23'],['seconds','1e4'],['seconds','3601'],['hours','Infinity']]){
  put(key,value);
  assert.equal(out('period'),'—');
  assert.equal(el(key)['aria-invalid'],'true');
  el('reset').events.click();
  assert.equal(out('work'),'9時間9分');
}
console.log('再確認時間の増減・境界・未入力・リセットを確認');
