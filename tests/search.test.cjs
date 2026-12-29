const test = require('node:test');
const assert = require('node:assert/strict');
const { search } = require('../static/js/search.js');
const rows = [
  {t:'他の事例', d:'工具', body:'チタン合金 Ti-6Al-4V と材料'},
  {t:'見積もり依頼', d:'工具の扱い', terms:'仕分け', body:'試験した Ti-6Al-4V'},
  {t:'仕分け', d:'手順を確認する'}];
test('全角英数字やダッシュ、空白を正規化して本文も探す', () => {
  const hits = search(rows,'　Ｔｉ‐６Ａｌ‐４Ｖ　 仕分け');
  assert.equal(hits.length,1);
  assert.equal(hits[0].item.t,rows[1].t);
  assert.match(hits[0].preview,/Ti-6Al-4V/);
});
test('表題を優先し、未入力、本文がない場合にもエラーにならない', () => {
  assert.equal(search(rows,'仕分け')[0].item.t,'仕分け');
  assert.equal(search(rows,'材料 工具').length,1);
  assert.equal(search(rows,'').length,0);
  assert.equal(search(rows,'[.*').length,0);
});
