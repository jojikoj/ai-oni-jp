/* 自動化の点検記録はブラウザ内で作る。入力値を通信・計測・永続化しない。 */
(function () {
  'use strict';
  const stages = ['予定','開始','完了','受取確認'];
  const gapNames = ['未着手','開始後に未完了','完了後に受取未確認'];
  const statusNames = {open:'未確認',ok:'確認済み',fix:'要対応',skip:'対象外'};
  function counts(inputs) {
    const values = inputs.map(v => String(v).normalize('NFKC').trim());
    const found = values.map(v => v === '' ? null : Number(v));
    const bad = values.findIndex(v => v && !/^\d{1,8}$/.test(v));
    if (bad >= 0) return {bad, error:stages[bad]+'は0以上の整数を8桁以内で入力してください。'};
    let previous = -1;
    for (let i=0; i<found.length; i++) {
      if (found[i] === null) continue;
      if (previous !== -1 && found[i]>found[previous]) {
        return {bad:i, error:stages[i]+'が'+stages[previous]+'を超えています。期間と、再実行の重複を確かめてください。'};
      }
      previous=i;
    }
    const gaps = gapNames.map((_,i) => found[i]==null || found[i+1]==null ? null : found[i]-found[i+1]);
    const info = found.map((v,i) => stages[i]+' '+(v==null?'未確認':v+'回')).join('　');
    const note = previous<0 ? '回数を入れると、どこで差が出たかを表示します。' :
      found[0]===0 ? '予定は0回です。稼働の成否は判断できません。' :
      gapNames.map((name,i) => name+' '+(gaps[i]==null?'未確認':gaps[i]+'回')).join('　');
    return {info,note,gaps,empty:previous<0};
  }
  function inspect(statuses) {
    const count = {open:0,ok:0,fix:0,skip:0};
    statuses.forEach(status => count[status]++);
    const next = statuses.includes('fix') ? statuses.indexOf('fix') : statuses.indexOf('open');
    return {count, next, answered:statuses.length-count.open};
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { counts,inspect };
  if (typeof document === 'undefined') return;
  const get = id => document.getElementById('pilot-'+id);
  const id = string => document.getElementById(string);
  const root = document.querySelector('.pilot');
  const rows = Array.from(root.querySelectorAll('[data-case]'));
  const fields = ['plan','start','end','receipt'].map(get);
  const inputs = [get('job'),get('period'),...fields];
  const values = () => fields.map(el=>el.value);
  function update() {
    const stages = counts(values());
    const results = rows.map(row => ({
      title:row.querySelector('h3').textContent,
      action:row.querySelector('.pilot-act span').textContent,
      value:row.querySelector('input:checked').value,
      record:row.dataset.case
    }));
    const { count, next, answered } = inspect(results.map(r=>r.value));
    for (const [key,n] of Object.entries(count)) id('count-'+key).textContent=n;
    get('meter').value = answered;
    get('meter-value').textContent=answered+' / '+rows.length;
    root.querySelectorAll('[data-mini]').forEach(el=>el.textContent=get('meter-value').textContent);
    get('example').disabled = inputs.some(el=>el.value.trim());
    fields.forEach((x,i)=>x.setAttribute('aria-invalid',String(i===stages.bad)));
    get('diff').textContent=stages.error || stages.note;
    get('diff').classList.toggle('error',Boolean(stages.error));
    get('notice').textContent='';
    get('save').disabled=get('copy').disabled=Boolean(stages.error);
    const focus = get('next');
    focus.replaceChildren();
    const link = document.createElement('a');
    if (stages.error) {
      link.href='#'+fields[stages.bad].id;
      link.textContent=stages.error;
    } else if (next !== -1) {
      const item=results[next];
      link.href='#'+rows[next].id;
      link.textContent=statusNames[item.value]+'　問'+(next+1)+'　'+item.title+' →';
    } else {
      focus.textContent=count.ok===0 ? '全て対象外です。業務に合わせて確認項目を選び直してください。' :
        '要対応と未確認はありません。対象外とした項目を見直し、結果を担当者と照合してください。';
    }
    if (link.href) focus.append(link);
    let memo = ['AIによる業務自動化の点検記録','仕事　'+(get('job').value.trim() || '未記入'),
      '集計期間　'+(get('period').value.trim() || '未記入'),'',
      stages.info,stages.empty?'回数の照合　未確認':stages.note,
      '受取未確認には、届いた後の返事待ちも含みます。','',
      Object.keys(statusNames).map(k=>statusNames[k]+' '+count[k]+'件').join('　'),
      'この記録は業務の合否や安全性を示すものではありません。'];
    for (const key of ['fix','open','ok','skip']) {
      if (!count[key]) continue;
      memo.push('','【'+statusNames[key]+'】');
      results.forEach((r,i)=>{
        if (r.value!==key) return;
        memo.push('問'+(i+1)+'　'+r.title+'（元の記録 '+r.record+'）');
        if (key==='fix' || key==='open') memo.push('　対応例　'+r.action);
      });
    }
    memo.push('','次の担当　','再確認日　','元の表　https://ai-oni.jp/pilot/');
    get('text').value = stages.error || memo.join('\n');
    rows.forEach((row,i)=>row.dataset.status=results[i].value);
  }
  get('example').addEventListener('click',()=>{
    if (inputs.some(el=>el.value.trim())) return;
    ['日報の集計（記入例）','12月1日〜5日','5','4','4','3'].forEach((v,i)=>inputs[i].value=v);
    update();
  });
  get('copy').addEventListener('click',async()=>{
    try {
      await navigator.clipboard.writeText(get('text').value);
      get('notice').textContent='記録をコピーしました。';
    } catch {
      get('preview').open=true;get('text').focus();get('text').select();
      get('notice').textContent='選択された記録をコピーしてください。';
    }
  });
  get('save').addEventListener('click',()=>{
    const url=URL.createObjectURL(new Blob(['\uFEFF',get('text').value],{type:'text/plain;charset=utf-8'}));
    const a=document.createElement('a');
    a.download='ai-oni-checklist.txt';a.href=url;document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),5000);
  });
  const resetChoice = show=>{
    get('reset').hidden=show;
    id('confirm-reset').hidden=!show;
    (show?id('cancel-reset'):get('reset')).focus({preventScroll:true});
  };
  get('reset').addEventListener('click',()=>resetChoice(true));
  id('cancel-reset').addEventListener('click',()=>resetChoice(false));
  id('do-reset').addEventListener('click',()=>{
    inputs.forEach(el=>el.value='');
    rows.forEach(row=>row.querySelector('[value="open"]').checked=true);
    get('preview').open=false;
    resetChoice(false);update();get('job').focus();
  });
  root.addEventListener('input',update);
  window.addEventListener('pageshow',update);
  update();
  root.querySelectorAll('[data-enhance]').forEach(el=>el.removeAttribute('data-enhance'));
})();
