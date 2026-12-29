const test=require('node:test');
const assert=require('node:assert/strict');
const {example,calculate,parse,money,csv,csvRows}=require('../static/js/marketing.js');
const compare=(overrides={})=>calculate({...example('base'),...overrides});

test('成約単価と時間を分けると差が逆転し、片方の条件だけを動かせる',()=>{
  const r=compare();
  assert.deepEqual([r.a.show.rate,r.b.show.rate,r.a.show.cpa,r.b.show.cpa],['40%','20%','25,000円','25,000円']);
  assert.deepEqual([r.a.show.net,r.b.show.net],['8,000円','2,000円']);
  assert.deepEqual([money(r.before,true),money(r.after,true)],['＋9,000円','−6,000円']);
  assert.equal(r.goal,9n);assert.equal(r.limit,360n);
  assert.doesNotMatch(r.dealText,/すべて成約/);
  assert.equal(calculate(example('time')).after,0n);
  assert.equal(compare({'b-review':361}).after,-50n*60n);
  assert.equal(calculate(example('sales')).b.show.net,'32,000円');
});
test('返事待ちは確定成約に混ぜず、暫定の試算と全件成約したときの額を分ける',()=>{
  const r=compare({'a-waiting':1,'b-waiting':3});
  assert.equal(r.a.upper,38000n*60n);
  assert.equal(r.b.upper,92000n*60n);
  assert.equal(r.goal,9n);
  assert.equal(r.after,-6000n*60n);
  assert.match(r.pending,/38,000円.*92,000円/);
  assert.doesNotMatch(r.dealText,/返事待ちは0件/);
  assert.match(compare({'b-waiting':1,'b-fee':41000}).dealText,/すべて成約/);
  assert.match(compare({'b-leads':8}).dealText,/今の申込件数では届きません/);
});
test('書式の誤りと空欄、実際のゼロを区別する',()=>{
  assert.equal(parse('１，０３４'),1034n);
  assert.equal(parse(' 0 '),0n);
  assert.equal(parse('　'),null);
  for(const bad of ['=1+1','0.0','–1','-1','+1','1,20','1,','1234567890123','123￥','1e2','12\n34']){
    const r=compare({'a-margin':bad});
    assert.equal(r.bad,'a-margin');assert.equal(csv(r,'無効'),'');
  }
  assert.deepEqual(compare({'b-review':'','b-fee':' '}).missing,['b-fee','b-review']);
  assert.equal(compare({'a-sales':11}).bad,'a-sales');
  assert.equal(compare({'b-waiting':33}).bad,'b-waiting');
  assert.equal(compare({'a-leads':'','a-sales':0,'a-waiting':4}).missing[0],'a-leads');
  const r=compare({'a-leads':0,'a-sales':0,'b-ad':0});
  assert.equal(r.a.show.net,'−112,000円');assert.equal(r.a.show.rate,'算出外');
  assert.equal(r.a.show.cpa,'算出外');assert.equal(r.b.show.cpa,'算出外');
  assert.match(r.advice,/広告費0円/);
});
test('費用や単価が0円の場合、確認時間の上限が負になる場合、成約0件で届く場合',()=>{
  assert.equal(compare({rate:0}).limit,null);
  assert.match(compare({rate:0}).timeText,/時間単価が0円/);
  assert.equal(compare({'b-margin':0}).goal,null);
  assert.equal(compare({'b-fee':29001}).limit,null);
  assert.equal(compare({'b-fee':29000}).limit,0n);
  assert.equal(compare({'b-fee':28999}).limit,0n);
  assert.equal(compare({'a-fee':500000,'b-margin':0}).goal,0n);
  assert.equal(compare({'a-fee':500000}).goal,0n);
});
test('毎分の換算額に端数があっても最後まで丸めず、上限と必要件数を求める',()=>{
  const v={rate:2500,'a-ad':70000,'a-leads':9,'a-sales':3,'a-margin':40001,'a-work':50,'a-review':25,
    'b-ad':90000,'b-leads':12,'b-sales':4,'b-waiting':2,'b-margin':40000,'b-fee':5000,'b-work':20,'b-review':80};
  const r=compare(v);
  assert.equal(r.a.show.net,'46,878円');assert.equal(r.b.show.net,'約60,833.33円');
  assert.equal(money(r.after,true),'約＋13,955.33円');
  assert.equal(r.limit,414n);assert.equal(r.goal,4n);
  assert.equal(money(compare({...v,'b-review':415}).after),'−3円');
  assert.equal(money(-1n,true),'約−0.02円');
  const z=compare({'a-ad':0,'a-sales':0,'a-leads':0,'a-work':0,'a-review':0,'b-ad':0,'b-fee':0,'b-work':0,'b-review':1,'b-sales':0,rate:1});
  assert.equal(z.after,-1n);assert.equal(z.limit,0n);assert.equal(z.goal,1n);
});
test('上限までの値で計算し、安全な整数を超える金額も桁落ちしない',()=>{
  const hi=999999999999n;
  const r=compare({'b-sales':hi,'b-leads':hi,'b-margin':hi});
  assert.equal(r.b.net,60n*(hi*hi-238000n));
  assert.equal(r.b.show.net,'999,999,999,997,999,999,762,001円');
});
test('CSVは入力と暫定結果、比較対象、算式を一緒に書き出す',()=>{
  const r=compare({'b-fee':'０１１，０００','a-waiting':1});
  const text=csv(r,'架空例');
  assert.ok(text.startsWith('\ufeff'));
  assert.ok(!text.includes('０１１，０００') && text.includes('"11000"'));
  assert.match(text,/確定分/);assert.match(text,/38,000円/);
  assert.ok(csvRows(r,'架空例').every(row=>row.length===3));
  assert.ok(csvRows(r,'架空例').flat().every(s=>!/^[-+=@\t\r\n]/.test(String(s))));
});
