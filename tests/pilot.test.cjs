const test = require('node:test');
const assert = require('node:assert/strict');
const { counts, inspect } = require('../static/js/pilot.js');

test('空欄と0回を区別する。全角の数字でも差分を計算する', () => {
  assert.equal(counts(['','','','']).empty,true);
  assert.deepEqual(counts(['５','4','４','3']).gaps,[1,0,1]);
  assert.deepEqual(counts(['5','','3','0']).gaps,[null,null,3]);
  assert.deepEqual(counts(['5','0','','']).gaps,[5,null,null]);
  assert.match(counts(['0','','','']).note,/判断できません/);
});

test('回数の逆転、負数、小数、数値以外はそのまま計算しない', () => {
  for (const s of [['1','2','',''],['2','','','3'],['2','','-1',''],
                   ['1','1.5','',''],['1','x','',''],['1','1e0','','']]) {
    assert.ok(counts(s).error);
  }
  assert.equal(counts(['2','','','3']).bad,3);
});

test('全ての少数例で差分の合計が予定から受取確認を引いた回数と一致する', () => {
  for(let planned=0; planned<=10; planned++) for(let start=0;start<=planned;start++)
    for(let end=0;end<=start;end++) for(let confirmed=0;confirmed<=end;confirmed++){
      const result=counts([planned,start,end,confirmed].map(String));
      assert.equal(result.gaps.reduce((a,b)=>a+b,0),planned-confirmed);
    }
});

test('要対応は未確認より優先。対象外は確認済みと区別する', () => {
  assert.deepEqual(inspect(['ok','skip','open','fix']),{count:{open:1,ok:1,fix:1,skip:1},next:3,answered:3});
  assert.equal(inspect(['ok','skip','open']).next,2);
  assert.equal(inspect(['ok','skip']).next,-1);
});
