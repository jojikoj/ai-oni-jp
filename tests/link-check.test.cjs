const {test} = require('node:test');
const assert = require('node:assert/strict');
const {counts,asCsv,archive,untouched,guidance} = require('../static/js/link-check.js');
test('未検索と未記入は分母から除き、直接と自動転送を分ける',()=>{
  assert.deepEqual(counts(['pending','unknown']), {total:0,pending:1,unknown:1,via:0,reached:0});
  assert.deepEqual(counts(['direct','via','other','broken','named','none','unknown','pending']),
    {total:6,pending:1,unknown:1,via:1,reached:2});
  assert.match(guidance(['broken','none']),/開けなかった/);
});
test('書きかけの質問・条件・URL・メモ・判定を実例で置き換えない',()=>{
  const base={rounds:['',''],questions:[{text:'',results:[{state:'pending',source:'',target:'',note:''}]}]};
  assert.ok(untouched(base));
  for(const key of ['state','source','target','note']) {
    const a=structuredClone(base); a.questions[0].results[0][key]='記入';
    assert.ok(!untouched(a));
  }
  base.rounds[0]='今日';assert.equal(untouched(base),false);
  base.rounds[0]='';base.questions[0].text='例';assert.equal(untouched(base),false);
});
test('保存HTMLには入力値をJSONとしてだけ渡す。再保存でファイルが膨らまない',()=>{
  const pkg={example:{},shell:['<script type="application/json">','</script>']};
  const answer={q:'表の記号 </script> 会社名 "文字"\n＆<> & ３'};
  const saved=archive(pkg,answer);
  assert.equal(saved.split('</script>').length,2);
  const parsed=JSON.parse(saved.slice(pkg.shell[0].length,-pkg.shell[1].length));
  assert.deepEqual(parsed.model,answer);
  assert.equal(archive(parsed,parsed.model),saved);
});
test('CSVは式の開始や改行を含む入力を文字として出す',()=>{
  const data=asCsv([['=1+2','\u200b ＝１＋２','\t@name','"\n,abc','日付','その他']]);
  assert.equal(data,'\ufeff"\'=1+2","\'\u200b ＝１＋２","\' @name",""" ,abc","日付","その他"\r\n');
});
