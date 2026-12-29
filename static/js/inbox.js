/* 受注の追試。注文ごとに、発注総数と原文に戻れる受信ID列を独立採点する。 */
(function(){
  'use strict';
  const has=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);
  const value=n=>n==='保留'?'保留':n+'個';
  function grade(raw,expected){
    if(raw.length>24000) throw Error('回答が長すぎます。16件のJSON部分だけを貼ってください。');
    const text=raw.trim().replace(/^\x60{3}(?:json)?\s*([\s\S]*?)\s*\x60{3}$/i,'$1').trim();
    if(!text) throw Error('回答を貼るか、上の回答例を試してください。');
    let data;
    try{data=JSON.parse(text);}
    catch{throw Error('JSONを読み取れません。最初の「{」から最後の「}」までを貼ってください。');}
    if(!data || Array.isArray(data) || typeof data!=='object' || !Object.keys(data).length)
      throw Error('注文IDをキーにした回答を貼ってください。空の回答は採点できません。');
    const keys=Object.keys(data);
    if((text.match(/"(?:\\.|[^"\\])*"\s*:/g)||[]).length!==keys.length)
      throw Error('同じ注文IDを2回使っていないか、回答の形式を確認してください。');
    if(keys.some(id=>!expected.some(row=>row.order===id)))
      throw Error('対象外の注文があります。注文IDは半角のO01〜O16を使います。');
    const qty=n=>n==='保留'||(Number.isSafeInteger(n)&&n>=0);
    const rows=expected.map(row=>{
      const k=row.order;
      if(!has(data,k)) return {...row,absent:true};
      const result=data[k];
      if(!Array.isArray(result)||result.length!==2||!Array.isArray(result[1]))
        throw Error(k+'の形式を確認してください。追試には個数と受信IDの両方が必要です。短文16問の採点は実務テストのページを使います。');
      const [n,ids]=result;
      if(!qty(n)) throw Error(k+'の発注総数は0以上の整数か「保留」です。個数は引用符を付けない数字で書きます。');
      if(ids.length>29 || ids.some(s=>typeof s!=='string'||!/^R[0-9]{3}$/.test(s)))
        throw Error(k+'の受信IDを確認してください。Rと半角数字3桁で書き、再送も別の受信IDで数えます。');
      const seq=ids.length===row.ids.length && ids.every((id,i)=>id===row.ids[i]);
      return {...row,got:n,found:ids,amount:row.qty===n,seq};
    });
    const count=fn=>rows.filter(fn).length;
    return {rows,total:rows.length,
      qty:count(v=>v.amount),ids:count(v=>v.seq),missing:count(v=>v.absent),
      release:count(v=>!v.absent && v.qty==='保留' && v.got!=='保留'),
      hold:count(v=>v.qty!=='保留' && v.got==='保留'),
      changed:count(v=>!v.absent && !v.amount && v.qty!=='保留' && v.got!=='保留')};
  }
  function reasons(r){
    return '保留を数で回答 '+r.release+'件、確定数を保留 '+r.hold+'件、個数の違い '+r.changed+'件、未回答 '+r.missing+'件。';
  }
  function mismatch(row){
    if(row.absent) return '未回答。基準は'+value(row.qty)+'、受信順は'+row.ids.join(' → ')+'です。';
    const s=[];
    if(!row.amount) s.push('発注総数　回答 '+value(row.got)+' ／ 基準 '+value(row.qty));
    if(!row.seq) s.push('受信順　回答 '+(row.found.join(' → ')||'空欄')+' ／ 基準 '+row.ids.join(' → '));
    return s.join('\n');
  }
  function report(r,title){
    return ['AIの鬼　受信メール29通の追試',title,
      '発注総数 '+r.qty+'/'+r.total+'件、受信順 '+r.ids+'/'+r.total+'件が一致。',reasons(r),'',
      ...r.rows.map(x=>x.order+'　'+(x.absent?'未回答':value(x.got)+'　'+(x.found.join(' → ')||'受信IDなし'))+
        '\n基準　'+value(x.qty)+'　'+x.ids.join(' → ')+'\n'+x.why+'\n'),
      '演習用の判定です。実際の受注登録や出荷の許可には使えません。',
      'https://ai-oni.jp/articles/ai-order-change-mails/#inbox'].join('\n');
  }
  if(typeof module!=='undefined' && module.exports) module.exports={grade,reasons,mismatch,report};
  if(typeof document==='undefined') return;
  const root=document.getElementById('mailbox');
  if(!root) return;
  const el=id=>document.getElementById('mb-'+id);
  const {prompts,expected,sample}=JSON.parse(el('data').textContent);
  const result=el('output'),input=el('answer'),mode=el('mode');
  const node=(tag,text,css)=>{
    const n=document.createElement(tag);
    if(css)n.className=css;
    n.textContent=text;
    return n;
  };
  const labels={claude:'Claude Opus 5.6',gemini:'Gemini Hydrogen（High）'};
  let record='',demo='',previous=mode.value;
  function clearResult(){
    record='';
    for(const b of root.querySelectorAll('[data-mb-example]')) b.setAttribute('aria-pressed',String(b.dataset.mbExample===demo));
    result.replaceChildren();result.hidden=true;
    el('record').hidden=el('error').hidden=true;
    el('status').textContent=el('error').textContent='';
    input.setAttribute('aria-invalid','false');
  }
  function condition(){
    const key=mode.value;
    const sentence=key==='inbox-single'?'共通指示に、未決の数量変更を保留にする1行だけを追加しました。':
      key.endsWith('-rules')?'発注数の数え方や保留の条件を含む社内ルールを加えました。':'出力形式と受信IDの記録方法を指定し、社内ルールは加えていません。';
    el('condition').textContent=sentence;
    el('text').href=el('text').href.replace(/[^/]*\.txt$/,key+'.txt');
    el('manual').hidden=true;el('manual').querySelector('textarea').value='';
    el('copied').textContent='';
  }
  function show(){
    clearResult();
    let r;
    try{r=grade(input.value,expected);}
    catch(e){
      el('error').textContent=e.message;el('error').hidden=false;
      input.setAttribute('aria-invalid','true');input.focus();return;
    }
    const title=(demo?labels[demo]+' 1回目の回答例':'貼り付けた回答')+'　'+mode.selectedOptions[0].textContent;
    result.append(node('p',title,'mb-caption'));
    const metrics=node('div','','mb-metrics');
    for(const [label,num] of [['発注総数の一致',r.qty],['受信順の一致',r.ids]]){
      const stat=node('div',label);
      stat.append(node('b',num+' / '+r.total+'件'));
      metrics.append(stat);
    }
    result.append(metrics,node('p',reasons(r),'mb-delta'));
    const wrong=r.rows.filter(v=>!v.amount || !v.seq);
    const alert=r.rows.filter(v=>v.qty==='保留' && !v.absent && !v.amount).map(v=>v.order);
    if(alert.length) result.append(node('p',alert.join('、')+'は確認待ちです。数を採用する前に、未決の点を確かめてください。','mb-alert'));
    if(!wrong.length) result.append(node('p','この演習では両方とも基準と一致しました。実際の登録や出荷には別に承認が必要です。'));
    for(const row of wrong){
      const card=node('div','','mb-difference');
      card.append(node('b',row.order),node('p',mismatch(row)),node('p',row.why,'mb-minor'));
      result.append(card);
    }
    record=report(r,title);
    result.hidden=el('record').hidden=false;
    result.focus({preventScroll:true});
    result.scrollIntoView({block:'start'});
  }
  function allowReplace(){
    return demo || !input.value.trim() || window.confirm('貼り付けた回答と採点結果を消して続けますか？');
  }
  mode.addEventListener('change',()=>{
    if(!allowReplace()){mode.value=previous;return;}
    previous=mode.value;demo='';input.value='';clearResult();condition();
  });
  input.addEventListener('input',()=>{demo='';clearResult();});
  for(const b of root.querySelectorAll('[data-mb-example]')){
    b.addEventListener('click',()=>{
      if(!allowReplace())return;
      demo=b.dataset.mbExample;
      input.value=JSON.stringify(sample[mode.value+'-'+demo]);
      show();
    });
  }
  el('grade').addEventListener('click',show);
  el('clear').addEventListener('click',()=>{
    if(!allowReplace())return;
    demo='';clearResult();input.value='';input.focus();
  });
  el('copy').addEventListener('click',async()=>{
    const key=mode.value;
    const text=prompts[key];
    el('manual').hidden=true;
    try{
      await navigator.clipboard.writeText(text);
      if(key===mode.value)el('copied').textContent='指示とメールをコピーしました。';
    }catch{
      if(key!==mode.value)return;
      const area=el('manual').querySelector('textarea');
      el('manual').hidden=false;
      area.value=text;area.focus();area.select();
      el('copied').textContent='下の欄を手動でコピーしてください。';
    }
  });
  el('save').addEventListener('click',()=>{
    if(!record)return;
    const a=document.createElement('a');
    const uri=URL.createObjectURL(new Blob([record+'\n'],{type:'text/plain;charset=utf-8'}));
    a.download='ai-oni-inbox-'+mode.value+(demo?'-'+demo:'')+'.txt';
    a.href=uri;root.append(a);a.click();a.remove();
    window.setTimeout(()=>URL.revokeObjectURL(uri),15000);
    el('status').textContent='採点結果を作成しました。';
  });
  // 見出し付近の「手元のAIで試す」からは直接、コピーと回答の欄を開く。
  for(const link of document.querySelectorAll('a.mailbox-direct[href="#mailbox"]')){
    link.href='#mb-input';
    link.addEventListener('click',()=>{el('input').open=true;});
  }
  function followLink(){if(location.hash==='#mb-input') el('input').open=true;}
  window.addEventListener('hashchange',followLink);
  clearResult();
  condition();
  root.querySelector('[data-mailbox-tools]').hidden=false;
  followLink();
})();
