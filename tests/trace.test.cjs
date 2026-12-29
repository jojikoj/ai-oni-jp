const test = require('node:test');
const assert = require('node:assert/strict');
const {compare}=require('../static/js/trace.js');
const {runs,expected}=require('../static/lab/invoice-trace-results.json');
test('追試で記録した6回分を転記、該当行、判定に分けて照合',()=>{
  assert.equal(runs.length,6);
  for (const {ai,n,out} of runs) {
    const report=compare(JSON.stringify(out),expected);
    const actual=report.map(row=>row.matched);
    assert.deepEqual(actual,ai==='claude'?[32,16,16]:n===1?[31,15,15]:[30,16,16]);
    if (ai==='gemini' && n!==1)
      assert.deepEqual(report[0].differences.map(r=>r.row),['L16','D12']);
  }
});
test('未回答、順序、番号の型、対象外の行、重複を確認',()=>{
  const ex=structuredClone(expected);
  ex.matches.D07.reverse();
  delete ex.invoice.L16;
  assert.deepEqual(compare(JSON.stringify(ex),expected).map(x=>x.matched),[31,16,16]);
  ex.invoice.D08=715;
  assert.throws(()=>compare(JSON.stringify(ex),expected),/D08/);
  for (const wrong of ['{}','null','{','[]','{"D01":"一致"}',JSON.stringify(expected).replace('"D12":','"D12":"","D12":'),
      JSON.stringify(expected).replace('"D11":','"D99":')]) assert.throws(()=>compare(wrong,expected));
});
