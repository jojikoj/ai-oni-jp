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

test('長い質問を調査例として引用したページも残し、仕事を解説するページを先に出す',()=>{
  const query='新しい請求書が重複していないかAIで確認する方法を教えてください';
  const quoted={t:'実際に検索した記録',d:'どのサイトが出たか',body:'調査に使った質問。'+query};
  const help={t:'請求書の重複を確認する',d:'AIで調べる方法',topic:'請求書の重複'};
  const results=search([quoted,help],query);
  assert.deepEqual(results.map(h=>h.item),[help,quoted]);
  assert.ok(results[0].suggest);
  assert.ok(results[1].quoted);
  assert.equal(search([quoted],query)[0].quoted,undefined);
  assert.equal(search([quoted,help,{t:query}],query)[0].item.t,query);
});
test('長文を分けて探すときも品番、回数、明示した単語を落とさない',()=>{
  const topic={t:'請求書の重複を確認する',d:'AIで調べる方法を10回試す',body:'担当の手元にはAB-31とAB-80'};
  const query='手元の請求書の重複をAIで確認する方法を教えてください';
  for (const q of [query+' AB-32',query+'。AB-32もお願いします',query+'。15回試す例',query+'　製造工程']) {
    assert.equal(search([topic],q).length,0,q);
  }
  assert.equal(search([topic],query).length,1);
});

test('該当なしから1語で探し直すには、見出しや用語集にある言葉だけを使う',()=>{
  const {simpler}=require('../static/js/search.js');
  const topics=[{t:'請求書の重複',d:'手元の資料で試す',terms:'請求書 重複'}];
  assert.deepEqual(simpler(topics,'請求書 X77'),['請求書']);
  assert.deepEqual(simpler(topics,'AIで勤怠の請求書を作りたい'),['請求書']);
  assert.deepEqual(simpler(topics,'請求書'),[]);
  assert.deepEqual(simpler(topics,'X77未登録'),[]);
  assert.deepEqual(simpler(topics,'<b>資料</b>'),[]);
  assert.equal(search(topics,'請求書 X77').length,0);
});

test('仕事と困りごとがそろったときだけ、言い換えを手がかりに同じテーマを提案する',()=>{
  const article={t:'業務自動化の点検記録',d:'予定した時刻に実行したか調べる',
    context:['処理の稼働記録','自動 定期','動い 起動 停止','台帳 記録 用紙']};
  const hits=search([article],'自動で動いたか台帳に残す方法はある？');
  assert.equal(hits.length,1);
  assert.equal(hits[0].concept,'処理の稼働記録');
  assert.equal(search([article],'自動車が動いたか台帳に残す方法はある？').length,0);
  assert.equal(search([article],'台帳をどこから保存できますか').length,0);
  assert.equal(search([article],'自動で動いたか台帳に残す方法はある？ X77').length,0);
});

test('単語が一致した別の仕事の記事が増えたときも、尋ねられた試算を先に出す',()=>{
  const target={t:'AI導入の回収期間',d:'確認に使える時間を計算',u:'roi/',
    context:['費用対効果','ai 導入','作業 手直 時間','元が取 費用 見合']};
  const second={t:'AIに広告を作らせた',d:'時間の計算',u:'ad/',body:'作業の手直しに入れる',terms:'手直し',
    context:['広告宣伝','広告 宣伝','時間 作業 手直']};
  const q='AIを入れた後の手直し時間も含めて元が取れるか計算したい';
  const results=search([second,target],q);
  assert.equal(results[0].item,target);
  assert.equal(results.filter(hit=>hit.item===target).length,1);
  assert.equal(search([second,target],q+' X77').length,0);
  assert.equal(search([second,target],'広告の手直しにかける時間を計算したい')[0].item,second);
});

test('注文が決まる前の増量相談や受信順を探せる。明示の品番や別分野は外さない',()=>{
  const help={t:'受注の訂正',d:'発注総数を確認します',guide:'order',terms:'注文 受注 相談 保留',u:'articles/ai-order-change-mails/',
    context:['受注メールの変更','受注 発注 注文','確定 増や 時系列'],phrases:'取引先に注文内容を確認。メールの時系列'};
  const q='取引先から「もっと増やせますか」と来たメールをAIに読ませたら、注文確定にされそうで不安です。防ぐ方法を実際に試せる資料はありますか？';
  const hit=search([help],q)[0];
  assert.equal(hit.item,help);
  assert.equal(hit.concept,'受注メールの変更');
  assert.equal(search([help],'注文メールを時系列に並べてAIに読ませたい')[0].item,help);
  for(const input of [q+' R999',q+'R999',q+' 損害保険',q+'裁判手続きについて知りたい','ホテルの宴会を予約確定するメールを作る']) {
    assert.equal(search([help],input).length,0,input);
  }
});
test('対象外の自動運転や採用の候補を、業務の自動化やAI検索にすり替えない',()=>{
  const rows=[{t:'業務自動化の点検記録',guide:'log',context:['業務の稼働記録','定期 自動','稼働 処理 実行 動い','記録 確認 ログ']},
    {t:'社名を含むAIの回答を調べる',guide:'check',context:['AIが自社を紹介するか','ai','会社 企業','候補 紹介 検索']}];
  for(const input of ['自動車が毎日動いたか調べる記録表がほしい','社用車の自動運転がきちんとできているか記録で確認したい','AIで会社の採用候補を自動で選びたい']) {
    assert.equal(search(rows,input).length,0,input);
  }
});

test('週1本を聞かれたときに、月1本の記述で代用しない',()=>{
  const faq={t:'AIの鬼の記事は毎週更新ですか？',d:'更新頻度は週1本などの固定本数では決めていません。',k:'faq'};
  const calendar={t:'AIの鬼の更新表',d:'月1本の作業です。'};
  const rows=[calendar,faq];
  assert.deepEqual(search(rows,'AIの鬼は週1本の更新ですか？').map(h=>h.item),[faq]);
  assert.deepEqual(search(rows,'AIの鬼は月1本の更新ですか？').map(h=>h.item),[calendar]);
  assert.equal(search(rows,'AIの鬼は週3本の更新ですか？').length,0);
});
