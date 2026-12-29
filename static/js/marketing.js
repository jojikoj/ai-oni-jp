/* 比較の内部単位は1/60円。金額・時間の丸めは表示時のみ行う。 */
(function(){
  'use strict';
  const rows = [
    ['ad','広告費（円）',100000,200000], ['leads','申し込み（件）',10,40],
    ['sales','確定した成約（件）',4,8], ['waiting','返事待ち（件）',0,0],
    ['margin','成約1件で残る額（円）',30000,30000], ['fee','この仕事のAI料金（円）',0,11000],
    ['work','制作（分）',180,60], ['review','確認・手直し（分）',60,480]
  ];
  const labels = {rate:'共通の時間単価（円／時）'};
  for(const [name,title] of rows) for(const k of ['a','b']) labels[k+'-'+name]='期間'+k.toUpperCase()+'の'+title;
  const names=Object.keys(labels);
  const fmt=new Intl.NumberFormat('ja-JP');
  function example(key){
    const raw={rate:3000};
    for(const [name,,a,b] of rows){
      raw['a-'+name]=a;
      raw['b-'+name]=b;
    }
    if(key==='time') raw['b-review']=360;
    if(key==='sales') raw['b-sales']=9;
    return raw;
  }
  function parse(s){
    const t=String(s??'').normalize('NFKC').trim();
    if(!t) return null;
    if(!/^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(t)) return undefined;
    const n=t.replace(/,/g,'');
    return n.length>12?undefined:BigInt(n);
  }
  function value(p,q,unit,sign=false){
    if(q===0n) return '算出外';
    const abs=p<0n?-p:p;
    const prefix=p<0n?'−':(sign && p>0n?'＋':'');
    if(abs && abs*100n<q) return prefix+'0.01'+unit+'未満';
    const digits=(abs*100n+q/2n)/q;
    const tail=String(digits%100n).padStart(2,'0').replace(/0+$/,'');
    return (abs*100n%q?'約':'')+prefix+fmt.format(digits/100n)+(tail?'.'+tail:'')+unit;
  }
  const money=(amount,signed=false)=>value(amount,60n,'円',signed);
  function calculate(raw){
    const x={};
    const missing=[];
    for(const field of names){
      x[field]=parse(raw[field]);
      if(x[field]===undefined) return {bad:field,error:labels[field]+'は、0以上の整数を12桁以内で入力してください。'};
      if(x[field]===null) missing.push(field);
    }
    for(const k of ['a','b']){
      const leads=x[k+'-leads'],sales=x[k+'-sales'],waiting=x[k+'-waiting'];
      if(leads!==null && sales!==null && sales>leads)
        return {bad:k+'-sales',error:'期間'+k.toUpperCase()+'の成約件数が申込件数を超えています。'};
      if(leads!==null && waiting!==null && waiting+(sales??0n)>leads)
        return {bad:k+'-waiting',error:'期間'+k.toUpperCase()+'の成約と返事待ちの合計が申込件数を超えています。'};
    }
    if(missing.length) return {missing,error:'未入力は'+missing.length+'項目です。'+labels[missing[0]]+'から入力してください。空欄は0として扱いません。'};
    const rate=x.rate;
    function period(k){
      const d=Object.fromEntries(rows.map(([name])=>[name,x[k+'-'+name]]));
      d.before=(d.sales*d.margin-d.ad-d.fee)*60n;
      d.time=(d.work+d.review)*rate;
      d.net=d.before-d.time;
      d.upper=d.net+d.waiting*d.margin*60n;
      d.show={
        rate:value(d.sales*100n,d.leads,'%'),
        cpa:d.ad?value(d.ad,d.sales,'円'):'算出外',
        before:money(d.before),time:money(d.time),net:money(d.net)
      };
      return d;
    }
    const a=period('a'), b=period('b');
    const before=b.before-a.before, after=b.net-a.net;
    const room=b.before-b.work*rate-a.net;
    // 分単位で入力できる最大値。負数の整数除算は0方向へ丸まるので先に判定する。
    const limit=!rate || room<0n?null:room/rate;
    const need=a.net+60n*(b.ad+b.fee)+b.time;
    const per=b.margin*60n;
    const goal=need<=0n?0n:(!per?null:(need+per-1n)/per);
    const explanation=after===0n?'AとBは同額です。':
      'BはAより'+money(after<0n?-after:after)+(after<0n?'少なく':'多く')+'なります。';
    const diff='差はBからAを引いた額。人の時間まで含めると、'+explanation;
    const advice=[];
    if(!a.ad || !b.ad) advice.push('広告費0円の期間は成約1件の広告費を出していません。広告経由の集計か確認してください。');
    if(!a.sales || !b.sales) advice.push('成約0件の期間は成約1件の広告費を出せません。');
    if(!a.leads || !b.leads) advice.push('申込0件の期間は成約率を出せません。');
    const pending=(a.waiting || b.waiting)?
      '返事待ちはAが'+fmt.format(a.waiting)+'件、Bが'+fmt.format(b.waiting)+'件。上は確定分だけの暫定結果です。費用と時間が増えず、返事待ちが全件成約した場合の残額は、Aが'+money(a.upper)+'、Bが'+money(b.upper)+'です。':'';
    let timeText,dealText;
    if(!rate) timeText='時間単価が0円のため、確認時間を変えても残額は変わりません。';
    else if(limit===null) timeText='成約数を固定すると、Bの確認を0分にしてもAに届きません。';
    else timeText='成約数を固定すると、Bの確認は'+fmt.format(limit)+'分まで。'+
      (limit===b.review?'今の時間が上限です。':limit<b.review?'今より'+fmt.format(b.review-limit)+'分短い時間です。':'今の確認時間は範囲内です。');
    if(goal===null) dealText='Bの成約1件で残る額が0円のため、成約を増やしてもAに届きません。';
    else if(!goal) dealText='時間を固定すると、Bの成約が0件でもAと同額以上です。';
    else dealText='時間を固定すると、Bの成約は'+fmt.format(goal)+'件以上。'+
      (goal<=b.sales?'今の成約数で届いています。':
      'あと'+fmt.format(goal-b.sales)+'件です。'+
      (goal>b.leads?'今の申込件数では届きません。':!b.waiting?'返事待ちは0件。成約数が違った場合の試算です。':goal>b.sales+b.waiting?'今の返事待ちがすべて成約しても届きません。':''));
    return {x,a,b,before,after,limit,goal,diff,advice:advice.join(''),pending,timeText,dealText};
  }
  function csvRows(result,label){
    if(result.error) return [];
    const {x,a,b,before,after,timeText,dealText,pending,advice}=result;
    return [
      ['広告制作と成約の比較',label,''],
      ['条件','1申込につき1成約まで','返事待ちは成約に含めない'],
      ['入力','期間A','期間B'],
      ['社内の時間単価（円/時）',x.rate,x.rate],
      ...rows.map(([code,title])=>[title,a[code],b[code]]),
      ['結果（表示額）','期間A','期間B'],
      ['成約率',a.show.rate,b.show.rate],
      ['成約1件の広告費',a.show.cpa,b.show.cpa],
      ['広告費・AI料金を引いた後',a.show.before,b.show.before],
      ['制作・確認の時間換算額',a.show.time,b.show.time],
      ['人の時間も引いた後',a.show.net,b.show.net],
      ['差（BからAを引く）','広告費・AI料金を引いた後','人の時間も引いた後'],
      ['差額',money(before,true),money(after,true)],
      ['Aの確定分と同額以上にする別々の目安',timeText,dealText],
      ...(pending?[['返事待ち',pending,'']]:[]),
      ...(advice?[['算出外',advice,'']]:[]),
      ['計算','成約件数 × 1件で残る額 − 広告費 − AI料金 −（制作分数 ＋ 確認分数）× 時間単価 ÷ 60','比較と目安は丸める前の値で計算'],
      ['注意','会社全体の純利益やAI単独の効果は示しません。','必要な確認は省かないでください。'],
      ['計算機','https://ai-oni.jp/articles/ad-results-per-cost-not-timing/#marketing-roi','']
    ];
  }
  function csv(result,label){
    // 出力は定数、検証済みの数値、計算結果だけ。入力文字列をそのままCSVには入れない。
    const data=csvRows(result,label);
    if(!data.length) return '';
    return '\ufeff'+data.map(row=>row.map(field=>'"'+String(field).replace(/"/g,'""')+'"').join(',')).join('\r\n')+'\r\n';
  }
  if(typeof module!=='undefined' && module.exports) module.exports={parse,example,calculate,rows,money,csv,csvRows};
  if(typeof document==='undefined') return;
  const root=document.getElementById('campaign');
  if(!root) return;
  const by=k=>document.getElementById('mkt-'+k);
  const editor=by('editor');
  const buttons=Array.from(root.querySelectorAll('[data-mkt-example]'));
  const examples={base:'Bの確認は480分、成約は8件です。',time:'Bの確認だけを360分にしました。',sales:'Bの成約だけを9件にしました。'};
  let mode='base', edited=false, current;
  function read(){
    return Object.fromEntries(names.map(name=>[name,by(name).value]));
  }
  function context(){
    if(examples[mode]) return (edited?'架空例を一部編集しています。残りの例の数字も確認してください。':'架空例　Aは2週前、Bは直前1週。'+examples[mode]);
    return mode==='import'?'上の比較から4項目を読み込んで入力。架空例の数字が含まれていないか確認してください。':'空欄から入力した2期間の比較です。';
  }
  function update(){
    const raw=read(), r=current=calculate(raw);
    by('context').textContent=context();
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mktExample===mode && !edited)));
    by('feedback').textContent='';
    by('error').textContent=r.error||'';
    by('error').hidden=by('fix').hidden=!r.error;
    by('result').hidden=by('save').disabled=!!r.error;
    const local=by('inline-error');
    const here=document.activeElement;
    local.hidden=!r.bad;
    if(r.bad){
      // スマホでも、合計件数のエラーや書式の誤りを編集中の欄のすぐ下で読めるようにする。
      const active=here && here.closest('#mkt-editor .mkt-field');
      const row=active || by(r.bad).closest('.mkt-field');
      if(local.previousElementSibling!==row) row.after(local);
      local.textContent=r.error;
    }
    by('caption').textContent=context();
    for(const k of names) by(k).setAttribute('aria-invalid',String(k===r.bad));
    if(r.error) return;
    by('before').textContent=money(r.before,true);
    by('after').textContent=money(r.after,true);
    by('diff').textContent=r.diff;
    by('time-limit').textContent=r.timeText;
    by('goal').textContent=r.dealText;
    by('pending').textContent=r.pending;
    by('pending').hidden=!r.pending;
    by('note').textContent=r.advice;
    by('note').hidden=!r.advice;
    for(const k of ['a','b']) for(const [key,text] of Object.entries(r[k].show)) by(key+'-'+k).textContent=text;
  }
  function put(key){
    const values=examples[key]?example(key):{};
    if(key==='import'){
      for(const k of ['a','b']) for(const [dest,src] of [['ad','spend'],['leads','count']]){
        const n=parse(document.getElementById('cost-'+k+'-'+src).value);
        if(typeof n!=='bigint'){
          by('message').textContent='上の計算機の広告費と申込数を4つとも確認してください。元の入力を残しました。';
          return;
        }
        values[k+'-'+dest]=n;
      }
    }
    if((edited || mode==='import') && names.some(k=>by(k).value.trim()) && !window.confirm('この試算の入力内容を置き換えますか？')) return;
    for(const k of names) by(k).value=values[k]===undefined?'':fmt.format(values[k]);
    mode=key;edited=false;
    by('message').textContent=key==='import'?'広告費と申込数の4項目を読み込みました。ほかの項目を入力してください。':'';
    update();
    if(examples[key]) editor.open=false;
    else { editor.open=true; by('rate').focus(); }
  }
  for(const name of names){
    const el=by(name);
    el.addEventListener('focus',()=>{
      const n=parse(el.value);
      if(typeof n==='bigint' && el.value.includes(',')){
        el.value=String(n);
        el.select();
      }
      if(current && name===current.bad) el.closest('.mkt-field').after(by('inline-error'));
    });
    el.addEventListener('input',()=>{edited=true;by('message').textContent='';update();});
    el.addEventListener('blur',()=>{const n=parse(el.value);if(typeof n==='bigint') el.value=fmt.format(n);});
  }
  buttons.forEach(btn=>btn.addEventListener('click',()=>put(btn.dataset.mktExample)));
  for(const k of ['blank','import']) by(k).addEventListener('click',()=>put(k));
  by('fix').addEventListener('click',()=>{
    if(current.error){editor.open=true;by(current.bad||current.missing[0]).focus();}
  });
  by('save').addEventListener('click',()=>{
    update();
    if(current.error) return;
    const out=csv(current,context());
    const uri=URL.createObjectURL(new Blob([out],{type:'text/csv;charset=utf-8'}));
    const a=document.createElement('a');
    a.href=uri;a.download='ai-oni-marketing.csv';
    root.appendChild(a);a.click();a.remove();
    window.setTimeout(()=>URL.revokeObjectURL(uri),15000);
    by('feedback').textContent='CSVを作成しました。';
  });
  const initial=example('base');
  if(names.some(k=>parse(by(k).value)!==BigInt(initial[k]))) edited=true;
  update();
  root.querySelectorAll('[data-mkt-ui]').forEach(el=>el.hidden=false);
})();
