/* 2期間の集計値を同じ広告費で比べる。入力値はブラウザの外へ送らない。 */
(function () {
  'use strict';
  const samples = {
    last:{values:[100000,10,200000,40],label:'Aは2週前、Bは直前1週です。'},
    early:{values:[40000,4,60000,6],label:'Aは6〜5週前、Bは4〜3週前です。'},
    total:{values:[200000,20,200000,40],label:'Aは6〜2週前の5週間、Bは直前1週。期間の長さが異なります。'}
  };
  const fields=['Aの広告費','Aの申込件数','Bの広告費','Bの申込件数'];
  function parse(s) {
    const t=String(s).normalize('NFKC').trim();
    if (!t) return null;
    if (!/^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)$/.test(t)) return NaN;
    const x=t.replace(/,/g,'');
    return x.length<=12 ? Number(x) : NaN;
  }
  function compare(values) {
    const nums=values.map(parse);
    const bad=nums.findIndex(Number.isNaN);
    if (bad>=0) return {bad,error:'期間'+fields[bad]+'は、0以上の整数を12桁以内で入力してください。'};
    if (nums.includes(null)) return {waiting:true};
    const [a,x,b,y]=nums;
    const ok=a>0 && b>0;
    const raw=x>0 ? y/x : null;
    const perA=a>0 ? x*10000/a : null;
    const perB=b>0 ? y*10000/b : null;
    const cpaA=a>0 && x>0 ? a/x : null;
    const cpaB=b>0 && y>0 ? b/y : null;
    const net=ok && x>0 ? y*a/(x*b) : null;
    // 丸めた表示値で大小関係を決めない。整数の積をそのまま照合する。
    const delta=BigInt(y)*BigInt(a)-BigInt(x)*BigInt(b);
    const sign=!ok ? null : delta>0n ? 1 : delta<0n ? -1 : 0;
    let note;
    if (!ok) note='広告費が0円の期間があります。広告を経由した件数か確かめてください。費用あたりの比較は保留です。';
    else if (!x && !y) note='どちらも申込0件です。倍率と、1件の広告費は計算できません。';
    else if (!x) note='Aは申込0件、Bは'+format(y,'件')+'です。Aを基準にした倍率は出せません。';
    else if (!y) note='Bは申込0件です。Bの1件あたりの広告費は計算できません。';
    else if (!sign) note=x===y ? '申込総数も、広告費1万円あたりの件数も同じです。' :
        '申込総数には差がありますが、広告費1万円あたりの件数は同じです。';
    else if ((y>x && sign<0) || (y<x && sign>0))
      note='件数が多いのは'+(y>x?'B':'A')+'。広告費1万円あたりで見ると、'+(sign>0?'B':'A')+'のほうが多くなります。';
    else note=(x===y?'申込総数は同じです。':'')+'同じ広告費で比べると、'+(sign>0?'B':'A')+'のほうが申込件数は多くなります。';
    const [ca,na,cb,nb]=nums.map(BigInt);
    const display={
      raw:fraction(nb,na,'倍'),net:ok?fraction(nb*ca,na*cb,'倍'):'算出外',
      perA:fraction(na*10000n,ca,'件'),perB:fraction(nb*10000n,cb,'件'),
      cpaA:a?fraction(ca,na,'円'):'算出外',cpaB:b?fraction(cb,nb,'円'):'算出外'
    };
    if (net!==null && display.net==='約1倍') note+='差が小さいため、倍率は丸めると1倍です。';
    return {nums,raw,perA,perB,cpaA,cpaB,net,sign,note,display};
  }
  const fmt=new Intl.NumberFormat('ja-JP',{maximumFractionDigits:2});
  function fraction(p,q,unit) {
    if (!q) return '算出外';
    if (p>0n && p*100n<q) return '0.01'+unit+'未満';
    // 合計や積が安全な整数の範囲を超えても、最終表示の直前に一度だけ四捨五入する。
    const cents=(p*100n+q/2n)/q;
    const suffix=String(cents%100n).padStart(2,'0').replace(/0+$/,'');
    return (p*100n%q ? '約':'')+fmt.format(cents/100n)+(suffix?'.'+suffix:'')+unit;
  }
  const format=(n,unit)=>fmt.format(n)+unit;
  function lines(r,label) {
    if (r.error || r.waiting) return '';
    return ['広告費と申し込みの比較',label,
      'A　'+format(r.nums[0],'円')+'　'+format(r.nums[1],'件'),
      'B　'+format(r.nums[2],'円')+'　'+format(r.nums[3],'件'),
      '広告費1万円あたり　A '+r.display.perA+'　B '+r.display.perB,
      '1件の広告費　A '+r.display.cpaA+'　B '+r.display.cpaB,
      'B ÷ A　申込総数 '+r.display.raw+'　1万円あたり '+r.display.net,
      r.note,'比較したのは広告費と申込件数のみ。時期の効果や利益は判断できません。',
      'https://ai-oni.jp/articles/ad-results-per-cost-not-timing/#ad-compare'].join('\n');
  }
  if(typeof module!=='undefined' && module.exports)module.exports={parse,compare,fraction,lines,samples};
  if(typeof document==='undefined') return;
  const root=document.getElementById('ad-compare');
  if(!root) return;
  const by=key=>document.getElementById('cost-'+key);
  const fieldsUI=['a-spend','a-count','b-spend','b-count'].map(by);
  const choices=Array.from(root.querySelectorAll('[data-period]'));
  let record='',hasInput=false;
  function update(key) {
    const ex=samples[key];
    const r=compare(fieldsUI.map(t=>t.value));
    choices.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.period===key)));
    by('context').textContent=ex?'上の表の架空例です。'+ex.label:'入力した2期間を比較します。';
    by('feedback').textContent='';
    by('manual').hidden=true;
    by('manual').querySelector('textarea').value='';
    fieldsUI.forEach((t,i)=>t.setAttribute('aria-invalid',String(i===r.bad)));
    by('result').hidden=by('copy').disabled=!!(r.error || r.waiting);
    by('error').hidden=!by('result').hidden;
    by('error').textContent=r.error || (r.waiting?'2期間の広告費と件数を入れてください。空欄は0として扱いません。':'');
    record=lines(r,by('context').textContent);
    if (!record) return;
    for (const [name,k,prefix] of [
      ['raw','raw',''],['net','net',''],['per-a','perA','A　'],
      ['per-b','perB','B　'],['cpa-a','cpaA','A　'],['cpa-b','cpaB','B　']
    ]) by(name).textContent=prefix+r.display[k];
    by('summary').textContent='期間Aを基準にしたBの比較です。'+r.note;
  }
  function put(key) {
    if (hasInput && fieldsUI.some(t=>t.value.trim()) &&
        !window.confirm('入力した数字を'+(key?'架空例に置き換えますか？':'消しますか？'))) return;
    fieldsUI.forEach((t,i)=>t.value=key?fmt.format(samples[key].values[i]):'');
    hasInput=false;
    update(key);
    if (!key) fieldsUI[0].focus();
  }
  fieldsUI.forEach(el=>{
    // 数字キーボードでも桁を増減できるよう、入力中だけ既存の桁区切りを外す。
    el.addEventListener('focus',()=>{
      const n=parse(el.value);
      if (Number.isFinite(n) && el.value.includes(',')){
        el.value=String(n);
        el.select();
      }
    });
    el.addEventListener('input',()=>{hasInput=true;update('');});
    // 選択して貼り替えるときにキャレットを動かさないよう、整形は欄を離れた後に限る。
    el.addEventListener('blur',()=>{const n=parse(el.value);if (Number.isFinite(n)) el.value=fmt.format(n);});
  });
  choices.forEach(b=>b.addEventListener('click',()=>put(b.dataset.period)));
  by('clear').addEventListener('click',()=>put(''));
  by('copy').addEventListener('click',async()=>{
    if (!record) return;
    try { await navigator.clipboard.writeText(record);by('feedback').textContent='コピーしました'; }
    catch {const el=by('manual').querySelector('textarea');by('manual').hidden=false;el.value=record;el.focus();el.select();}
  });
  root.querySelectorAll('[data-cost-ui]').forEach(el=>el.hidden=false);
  put('last');
})();
