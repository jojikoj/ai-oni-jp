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

test('問題番号だけの検索では対応する実測記録を優先し、入力文字列をURLに入れない',()=>{
  const page={t:'全問',d:'事務の比較',u:'lab/results/',cases:{D12:'請求書',P10:'分納'},terms:'D12 P10'};
  assert.equal(search([page],'ｄ１２')[0].item.u,'lab/results/#D12');
  assert.equal(search([page],'D12 分納').length,0);
  assert.equal(search([page],'P10')[0].preview,'分納');
  assert.equal(search([page],'__proto__').length,0);
  assert.equal(page.u,'lab/results/');
});

test('質問を言葉に分けて関連候補を示すのは元の一文で一致しないときだけ',()=>{
  const tool={t:'自社の見え方をAI検索で比べる',d:'自社のURLにたどり着けるかを確認するツール',u:'check/#link-check'};
  const query='AI検索での自社の見え方を測れるツールは？';
  const suggestions=search([tool],query);
  assert.equal(suggestions.length,1);
  assert.equal(suggestions[0].item.u,'check/#link-check');
  assert.ok(suggestions[0].suggest);
  assert.ok(suggestions[0].words.includes('検索'));
  const unrelated={t:'自社の失敗',d:'仕事の記録',body:'開発ツールの更新。'+'別の記録。'.repeat(60)+'AI検索での見え方'};
  assert.equal(search([unrelated],query).length,0);
  const exact={t:query,d:'記録表',u:'faq/#faq-visibility'};
  const direct=search([tool,exact],query);
  assert.equal(direct.length,1);
  assert.equal(direct[0].suggest,false);
  assert.equal(direct[0].item.u,exact.u);
});

test('空白区切りの条件や品番、対象の用語を落として候補にしない',()=>{
  const topic={t:'請求書の重複を確認する',d:'AIで請求書の確認と報告書作りを試す'};
  assert.equal(search([topic],'AIで勤怠の請求書を作りたい').length,0);
  assert.equal(search([topic],'AIで請求書の重複を確認するには X77').length,0);
  assert.equal(search([topic],'AIで請求書のX77の重複を確認したい').length,0);
  assert.equal(search([topic],'AIで請求書の重複を確認するには').length,1);
});
