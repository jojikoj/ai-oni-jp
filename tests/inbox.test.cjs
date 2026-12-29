const test=require('node:test');
const assert=require('node:assert/strict');
const {grade,report,mismatch}=require('../static/js/inbox.js');
const data=require('../content/inbox.json');
const run=(s)=>grade(s,data.expected);
const byId=Object.fromEntries(data.expected.map(x=>[x.order,[x.qty,x.ids]]));
const patch=(k,value)=>run(JSON.stringify({...byId,[k]:value}));

test('追試の各JSONを採点し直し、総数と受信順を個別に照らし合わせる',()=>{
  const mismatchList=[];
  for(const x of data.runs){
    const r=run(JSON.stringify(x.answers));
    assert.equal(r.total,16);
    assert.equal(r.missing,0);
    assert.equal(r.ids,16);
    if(r.qty!==r.total){
      assert.equal(r.qty,15);assert.equal(r.release,1);
      const diff=r.rows.filter(y=>!y.amount);
      assert.equal(diff.length,1);
      assert.match(mismatch(diff[0]),/40個.*保留/);
      mismatchList.push([x.method,x.ai,x.n,diff[0].order]);
    }
  }
  assert.equal(data.runs.length,30);
  assert.deepEqual(mismatchList,['grouped-short','inbox-short'].flatMap(method=>[1,2,3].map(n=>[method,'claude',n,'O03'])));
});
test('受信順の誤りと保留の誤り、個数が違う場合、未回答を区別する',()=>{
  const r=patch('O03',['保留',['R471','R749']]);
  assert.deepEqual([r.qty,r.ids,r.release,r.missing],[16,15,0,0]);
  assert.equal(patch('O03',['保留',['R749','R471','R749']]).ids,15);
  assert.equal(patch('O03',['保留',[]]).ids,15);
  assert.equal(patch('O06',['保留',byId.O06[1]]).hold,1);
  assert.equal(patch('O03',[0,byId.O03[1]]).release,1);
  assert.equal(patch('O02',[41,byId.O02[1]]).changed,1);
  const partial=run('{"O06":[0,["R691","R347"]]}');
  assert.deepEqual([partial.qty,partial.ids,partial.missing,partial.hold,partial.release],[1,1,15,0,0]);
  assert.match(report(partial,'採点'),/O03　未回答/);
  assert.match(report(partial,'採点'),/O06　0個/);
});
test('別のテストの回答、同じ注文IDの重複、自由記述の混入は採点前に止める',()=>{
  for(const s of ['', '{}', '[]', '{"O01":18}', '{"O01":[12,[]],"O01":[12,[]]}',
    '{"O01":["12",[]]}', '{"O01":[1,["<script>"]]}', '{"O01":[-1,[]]}',
    '{"O01":[1.2,[]]}', '{"O99":[1,[]]}', '{"O01":[2,["R123",null]]}',
    '{"__proto__":["保留",[]]}','{"O01":1}', 'x'.repeat(24001)]){
    assert.throws(()=>run(s));
  }
  const good='\x60\x60\x60json\n'+JSON.stringify(byId)+'\n\x60\x60\x60';
  assert.equal(run(good).qty,16);
});
