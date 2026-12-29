const test = require('node:test');
const assert = require('node:assert/strict');
const estimate = require('../static/js/roi.js');
const sample = {count: 100, before: 15, after: 4, manual: 30, hourly: 2400, monthly: 10000, initial: 62400};

test('人が全工程を担当する分と確認時間を差し引く', () => {
  const r = estimate(sample);
  assert.equal(r.minutes, 770);
  assert.equal(r.net, 20800);
  assert.equal(r.months, 3);
  assert.equal(r.threshold, 33);
});
test('全件が手作業、全件が自動、確認で時間が増える場合', () => {
  assert.equal(estimate({...sample,manual:100}).threshold, null);
  assert.equal(estimate({...sample,manual:0}).minutes, 1100);
  assert.equal(estimate({...sample,after:20}).minutes, -350);
  assert.equal(estimate({...sample,after:20}).months, null);
});
test('初期費用ゼロ、収支ゼロ、境界、未入力', () => {
  assert.equal(estimate({...sample,initial:0}).months, 0);
  assert.equal(estimate({...sample,monthly:30800}).months, null);
  assert.equal(estimate({...sample,monthly:30800}).threshold, 100);
  for (const change of [{manual:101},{hourly:0},{before:-1},{count:1.5},{monthly:NaN},{initial:''}])
    assert.equal(estimate({...sample,...change}), null);
});

test('費用を賄える秒数は超過しないように切り捨てる', () => {
  const r = estimate(sample);
  assert.equal(r.perMinute,2800);
  assert.equal(r.monthlySeconds,685);
  assert.equal(r.yearSeconds,574);
  assert.equal(r.annual,187200);
  assert.ok(Math.abs(r.roi-102.631578947)<1e-8);
  assert.equal(estimate({...sample,after:10}).months,15.6);
  for (const [key,amount] of [['monthlySeconds','net'],['yearSeconds','annual']]) {
    assert.ok(estimate({...sample,after:r[key]/60})[amount]>=0);
    assert.ok(estimate({...sample,after:(r[key]+1)/60})[amount]<0);
  }
});
test('無料、利用0件、元が取れない条件を区別する', () => {
  assert.equal(estimate({...sample,count:0}).monthlySeconds,null);
  assert.equal(estimate({...sample,manual:100}).yearSeconds,null);
  assert.equal(estimate({...sample,monthly:42000}).monthlySeconds,0);
  assert.equal(estimate({...sample,monthly:42001}).monthlySeconds,null);
  assert.equal(estimate({...sample,monthly:0,initial:0}).roi,null);
  assert.equal(estimate({...sample,monthly:0,initial:0}).monthlySeconds,900);
});
