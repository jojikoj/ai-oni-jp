const { test } = require('node:test');
const assert = require('node:assert/strict');
const { normalize, matches } = require('../static/js/results.js');
const q = {text:normalize('D12　請求書　V710 ｜ L0-74 ｜ 38,500円　未登録'),work:'invoice',miss:1};
test('問題番号、全角文字、金額、複数の語で絞り込む',()=>{
  for (const term of ['','ｄ１２','D12 請求書','38500','３８，５００','Ｌ０－７４','未登録 38500'])
    assert.ok(matches(q,term,'',false),term);
  for (const term of ['D11','LO-74','空欄','[','<img src=x>'])
    assert.equal(matches(q,term,'invoice',false),false,term);
});
test('仕事と差の有無の両方を適用する',()=>{
  assert.ok(matches(q,'d12','invoice',true));
  assert.equal(matches(q,'','meeting',true),false);
  assert.equal(matches({...q,miss:0},'','invoice',true),false);
  assert.ok(matches({...q,miss:0},'未登録','invoice',false));
});
