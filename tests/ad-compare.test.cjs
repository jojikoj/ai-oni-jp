const {test}=require('node:test');
const assert=require('node:assert/strict');
const {parse,compare,fraction,lines,samples}=require('../static/js/ad-compare.js');

test('表の最後の2週は申込件数4倍、同額あたり2倍、1件あたり5千円',()=>{
  const a=compare(samples.last.values);
  assert.deepEqual([a.perA,a.perB,a.cpaA,a.cpaB,a.raw,a.net],[1,2,10000,5000,4,2]);
  assert.deepEqual([compare(samples.early.values).raw,compare(samples.early.values).net],[1.5,1]);
  const b=compare(samples.total.values);
  assert.deepEqual([b.raw,b.net,b.perA,b.cpaB],[2,2,1,5000]);
  assert.match(lines(a,'例'),/B　200,000円　40件/);
});

test('全角数字とカンマ、未入力と入力ミスを区別する',()=>{
  assert.equal(parse(' １２０，０００ '),120000);
  assert.equal(parse('０００００'),0);
  for(const s of ['１．０','-1','+1','1e9','1,00','12 000','二万','9999999999999'])assert.ok(Number.isNaN(parse(s)));
  assert.ok(compare(['',1,2,3]).waiting);
  assert.equal(compare([100,1,-1,3]).bad,2);
  assert.equal(lines(compare([1,'',2,3]),'a'),'');
});

test('0件、0円と単価を計算できる場合を分離する',()=>{
  for(const [args,ans] of [
    [[10000,0,10000,2],[null,null,null,5000,0,2]],
    [[10000,2,10000,0],[0,0,5000,null,2,0]],
    [[0,2,10000,2],[1,null,null,5000,null,2]],
    [[0,0,0,0],[null,null,null,null,null,null]],
  ]){
    const r=compare(args);
    assert.deepEqual([r.raw,r.net,r.cpaA,r.cpaB,r.perA,r.perB],ans);
    assert.doesNotMatch(lines(r,'記録'),/(NaN|Infinity|undefined|約0円)/);
  }
  assert.equal(fraction(0n,10n,'件'),'0件');
  assert.equal(fraction(1n,1000n,'倍'),'0.01倍未満');
});

test('表示とコピーは金額の積が大きくても整数比から1度だけ丸める',()=>{
  const a=compare([999999999999,1,1,999999999999]);
  assert.equal(a.display.net,'999,999,999,998,000,000,000,001倍');
  assert.ok(lines(a,'大きい入力').includes(a.display.net));
  assert.equal(fraction(201n,200n,'円'),'約1.01円');
  assert.equal(fraction(200n,200n,'円'),'1円');
  assert.equal(fraction(1n,0n,'件'),'算出外');
  const b=compare([999999999999,999999999998,999999999998,999999999997]);
  assert.equal(b.display.net,'約1倍');
  assert.match(b.note,/丸めると1倍/);
});

test('件数と広告費あたりの件数の逆転を丸めずに確認',()=>{
  const r=compare([50000,10,200000,20]);
  assert.equal(r.sign,-1);
  assert.match(r.note,/多いのはB。.*Aのほう/);
  assert.equal(compare([999999999999,999999999998,999999999998,999999999997]).sign,-1);
  for(const spend of [1,111,10000,38911]) for(const n of [1,7,20,95]){
    const a=compare([spend,n,7*spend,7*n]);
    assert.equal(a.net,1);
    assert.equal(a.raw,7);
    assert.equal(a.sign,0);
  }
});
