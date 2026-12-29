const test=require('node:test');
const assert=require('node:assert/strict');
const {lookup}=require('../static/js/moved.js');
const data={
  exact:{record:{title:'記録',path:'/articles/record/'}},
  guides:[{title:'関連資料',path:'/pilot/',description:'点検表の記入例です。'}],
  related:{old:0}
};
test('引き継いだ記事へのリンクは、照合表にある新サイト内のパスだけを使う',()=>{
  for (const u of ['https://ai-oni.com/articles/record/', ' ai-oni.com/articles/record ',
     'http://www.ai-oni.com/articles/record#1', 'https://ai-oni.com/articles/record/?via=note#old']){
    const r=lookup(u,data);
    assert.equal(r.kind,'moved');
    assert.equal(r.path,'/articles/record/');
    assert.ok(!JSON.stringify(r).includes('note'));
  }
  assert.equal(lookup('https://ai-oni.com/jissen/',data).kind,'guide');
  assert.equal(lookup('ai-oni.com/',data).path,'/');
});
test('関連資料を元の記事として扱わず、不明なURLから移転先を合成しない',()=>{
  const extra=lookup('https://ai-oni.com/articles/old/',data);
  assert.equal(extra.kind,'related');
  assert.equal(extra.path,'/pilot/');
  assert.match(extra.text,/元の記事は掲載していません/);
  const none=lookup('https://ai-oni.com/articles/unknown/',data);
  assert.equal(none.kind,'missing');
  assert.equal(none.path,undefined);
  assert.equal(lookup(' ',data).kind,'empty');
});
test('異なるホスト、長すぎる入力、照合表にない名前からはリンクを作らない',()=>{
  for (const input of ['https://ai-oni.jp/articles/record/', 'https://elsewhere.invalid/ai-oni.com/articles/record/',
      'ai-oni.com.example.com/articles/record/','https://name@ai-oni.com/articles/record/',
      'https://ai-oni.com/articles/%72ecord/','https://ai-oni.com/articles/record/../',
      'https://ai-oni.com/articles/record extra','https://ai-oni.com/articles/__proto__/',
      'https://ai-oni.com/articles/constructor/','https://ai-oni.com/articles/'+('a'.repeat(3000))+'/']){
    const r=lookup(input,data);
    assert.ok(r.kind==='invalid' || r.kind==='missing');
    assert.equal(r.path,undefined);
  }
});
