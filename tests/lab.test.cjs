const test = require('node:test');
const assert = require('node:assert/strict');
const { grade } = require('../static/js/lab.js');
const fields = ['price','order','meeting','invoice'].map(key => require('../content/experiments/'+key+'.json'));
const sample = fields[0].cases;
test('実施した48件の回答を画面と同じ規則で再集計する', () => {
  let total = 0;
  for (const field of fields) for (const run of field.runs) {
    const result = grade(JSON.stringify(run.out),field.cases);
    assert.equal(result.missing,0);
    assert.equal(result.extras,0);
    const ids = result.errors.map(e => e.row.id);
    const invoiceError = field.id === 'invoice' && run.mode === 'image' && run.ai === 'gemini' && run.n === 3;
    assert.deepEqual(ids,field.id === 'price' && run.mode === 'short' ? ['P03','P10'] : invoiceError ? ['D12'] : []);
    total += result.total;
  }
  assert.equal(total,672);
});
test('フェンス付きJSONと取消の0、金額の型、欠損、余分な欄', () => {
  const out = grade('```json\n{"O06":0,"O03":"保留","XX":0}\n```',fields[1].cases);
  assert.equal(out.matched,2);
  assert.equal(out.extras,1);
  assert.equal(out.missing,14);
  assert.equal(grade('{"P01":"13440"}',sample).matched,0);
  assert.equal(grade('{"P01":13440,"P02":null}',sample).missing,11);
});
test('不正な形式、問題番号の重複、別の課題と長すぎる回答は弾く', () => {
  for (const text of ['','{}','{"O01":0}','null','[]','[1]','半端な文',
    '{"P01":1,"P01":13440}','{"P01":{}}','{"P01":[]}', 'a'.repeat(20001)]) {
    assert.throws(() => grade(text,sample),text.slice(0,16));
  }
});
