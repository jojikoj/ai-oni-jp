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

const { pairRows, textRecord } = require('../static/js/lab.js');
test('実測の24組を比較し、差があった13件を再現する', () => {
  const counts = {};
  let n=0, pairs=0;
  for (const field of fields) {
    const methods=Object.keys(field.methods || {short:1,rules:1});
    for (const ai of ['gemini','claude']) for (const attempt of [1,2,3]) {
      const scores=methods.map(mode => {
        const x=field.runs.find(row => row.ai===ai && row.mode===mode && row.n===attempt);
        return grade(JSON.stringify(x.out),field.cases);
      });
      const p=pairRows(...scores);
      assert.equal(p.compared, field.cases.length);
      assert.equal(p.attention.length,p.changed);
      for(const row of p.rows.filter(r=>r.changed)) counts[row.row.id]=(counts[row.row.id]||0)+1;
      n+=p.compared;
      pairs++;
    }
  }
  assert.equal(pairs,24);
  assert.equal(n,336);
  assert.deepEqual(counts,{P03:6,P10:6,D12:1});
});
test('合計点が同じでも、答えた種類と未回答を区別する', () => {
  const cases = [{id:'O1',answer:0},{id:'O2',answer:1},{id:'O3',answer:'保留'},{id:'O4',answer:40},{id:'O5',answer:70}];
  const a=grade('{"O1": 0,"O2": "1","O3":null,"O4":39}',cases);
  const b=grade('{"O1":"0","O2":1,"O3":"違う","O4":39,"O5":null}',cases);
  const p=pairRows(a,b);
  assert.equal(a.matched,b.matched);
  assert.equal(p.compared,3);
  assert.equal(p.changed,2);
  assert.equal(p.attention.length,5);
  assert.equal(p.rows[0].a.empty,false);
  assert.equal(p.rows[3].changed,false);
  assert.equal(p.rows[4].answered,false);
  assert.equal(pairRows(grade('{"O1":0}',cases),grade('{"O2":1}',cases)).compared,0);
  assert.throws(()=>pairRows(a,grade('{"O2":1}',cases.slice().reverse())),/問題番号/);
  assert.throws(()=>grade('{"P01":1e999}',sample),/数値/);
});
test('保存記録の列と行を照合。対象外の値を含めず、入力中の改行はエスケープする', () => {
  const base=grade('{"P01":"13440","P02":"abc\\ndef","item":"対象外の内容"}',sample);
  const other=grade('{"P01":13440}',sample);
  const text=textRecord('価格改定','https://ai-oni.jp/lab/#price-compare',[base,other],['入力した回答','回答例']);
  assert.equal(text.match(/https:\/\/ai-oni\.jp\/lab\/results\/#P\d\d/g).length,12);
  assert.match(text,/回答A　"13440"　基準と異なる/);
  assert.match(text,/回答B　13440　基準と一致/);
  assert.match(text,/回答A　"abc\\ndef"/);
  assert.ok(text.includes('採点対象外 1項目') && !text.includes('対象外の内容'));
  const one=textRecord('単独','https://ai-oni.jp/lab/#price',[base],['入力した回答']);
  assert.ok(!one.includes('回答B') && !one.includes('回答A'));
});
