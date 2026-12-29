/* 入力はこの画面の中だけで扱う。URLを押せるリンクに変えない。 */
(function () {
  'use strict';
  const labels = {pending:'未記入', direct:'本文に到達', via:'転送で到達', other:'別の内容',
    broken:'開けない', named:'名前だけ', none:'なし', unknown:'検索を未確認'};
  const counts = states => {
    const pending = states.filter(s => s === 'pending').length;
    const unknown = states.filter(s => s === 'unknown').length;
    const total = states.length - pending - unknown;
    const via = states.filter(s => s === 'via').length;
    const reached = via + states.filter(s => s === 'direct').length;
    return {pending,unknown,total,via,reached};
  };
  function exportField(value) {
    // 表計算で式になる可能性のある入力は文字列として保存する。
    const str = String(value).replace(/[\u0000-\u001f\u007f\u0085\u2028\u2029]/g,' ');
    const test = str.normalize('NFKC').replace(/^[\s\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]+/u,'');
    const safe = /^[=+@-]/u.test(test) ? "'" + str : str;
    return '"' + safe.replace(/"/g,'""') + '"';
  }
  const asCsv = rows => '\ufeff'+rows.map(row=>row.map(exportField).join(',')).join('\r\n')+'\r\n';
  function archive(pkg,model) {
    // 保存版はビルド済みの同じ2断片とデータのみで組み立て、再保存時にも二重化しない。
    const record = JSON.stringify({shell:pkg.shell,example:pkg.example,model})
      .replace(/</g,'\\u003c').replace(/>/g,'\\u003e').replace(/&/g,'\\u0026');
    return pkg.shell[0] + record + pkg.shell[1];
  }
  const paired = round => round.results.map(r=>r.state);
  const untouched = data => !data.rounds.some(Boolean) && data.questions.every(q =>
    !q.text && q.results.every(r=>r.state==='pending' && !r.source && !r.target && !r.note));
  function guidance(states) {
    if (states.includes('broken')) return '開けなかったURLは、AIが示したものと実際に開いた先を分けて残します。移転やURLの誤りを確認しましょう。';
    if (states.includes('other')) return 'ページのどこに答えがなかったかを記録します。同名の製品や古い情報が混ざっていないかも確認できます。';
    if (states.includes('unknown')) return '検索を使ったと分からない回は数えていません。検索機能を有効にして新しい会話で試せます。';
    if (states.includes('named')) return '名前が出ても自社のページを開けなければ、到達には数えません。どの資料を根拠にしたかをメモできます。';
    if (states.includes('via')) return '転送で届いた場合、元のURLと移動先を両方残すと、後日同じ経路を確かめられます。';
    if (states.includes('none')) return '名前やリンクがなくても、検索に未登録とは限りません。選ばれた資料がどこまで具体的に答えたかを見比べます。';
    if (states.includes('direct')) return '質問の答えに当たる一文を確認し、URLと一緒に残せます。';
    return '回答を開き、本文の根拠まで確認した結果を選びます。';
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = {counts,asCsv,archive,untouched,guidance};
  if (typeof document === 'undefined') return;
  const get = id => document.getElementById('lc-'+id);
  const root = document.getElementById('link-check');
  if (!root || !get('package')) return;
  const pkg = JSON.parse(get('package').textContent);
  const list = (selector, el=root) => Array.from(el.querySelectorAll(selector));
  const rounds=list('[data-lc-round]'), tabs=list('[data-lc-tab]'), backs=list('[data-lc-back]');
  const heading=backs.map(b=>b.textContent);
  const rows = list('[data-lc-entry]').map(el=>({
    el, text:el.querySelector('[data-lc-text]'), copy:el.querySelector('[data-lc-copy]'),
    help:el.querySelector('[data-lc-help]'), hint:el.querySelector('[data-lc-advice]'),
    manual:el.querySelector('.lc-manual'), next:el.querySelector('[data-lc-next]'),
    sides:list('[data-lc-result]',el).map(box=>Object.fromEntries(
      ['state','source','target','note'].map(k=>[k,box.querySelector('[data-lc-'+k+']')])
    ))
  }));
  function read() {
    return {tab:Math.max(0,tabs.findIndex(t=>t.getAttribute('aria-pressed')==='true')),
      rounds:rounds.map(r=>r.value),questions:rows.map(row=>({
      text:row.text.value,results:row.sides.map(side=>Object.fromEntries(
        Object.entries(side).map(([k,x])=>[k,x.value])
      ))
    }))};
  }
  const empty={rounds:['',''],questions:rows.map(row=>({text:'',results:row.sides.map(()=>({
    state:'pending',source:'',target:'',note:''}))}))};
  function render() {
    const data=read();
    const blank=untouched(data);
    const same=data.questions.every((q,i)=>{
      const orig=pkg.example.questions[i];
      return q.text===orig.text && q.results.every((r,j)=>
        Object.keys(r).every(key=>r[key]===orig.results[j][key]));
    });
    get('demo').hidden=!same || data.rounds.some((v,i)=>v!==pkg.example.rounds[i]);
    get('example').disabled=!blank;
    get('reset').disabled=blank;
    if (!get('ask').hidden) get('ask').hidden=true;
    get('feedback').textContent='';
    for (const [i,row] of rows.entries()) {
      const q=data.questions[i], states=paired(q), selected=states.filter(s=>s!=='pending').length;
      const hasText=!!q.text.trim();
      const next=selected===0 ? (hasText?'質問あり':'未記入') : selected+' / 2件';
      tabs[i].querySelector('span').textContent=next;
      row.text.readOnly=selected>0;
      row.copy.disabled=!hasText;
      row.help.textContent = !hasText ? '質問を入れると記録できます。' :
        selected ? '両方を未記入に戻すと質問を直せます。' : '新しい会話で、同じ文を使います。';
      row.hint.textContent=guidance(states);
      for (const [j,side] of row.sides.entries()) {
        side.state.disabled=!hasText;
        const td=backs[i].closest('tr').cells[j+1];
        td.textContent=labels[side.state.value];
        td.dataset.status=side.state.value;
        const parent=side.note.closest('details');
        parent.classList.toggle('lc-filled',!!(side.note.value || side.source.value || side.target.value));
      }
    }
    const [brand,...other]=data.questions.map(paired);
    const plain=other.flat(), both=brand.concat(plain);
    for(const [id,states] of [['brand',brand],['plain',plain]]) {
      const n=counts(states);
      get(id).textContent=n.total ? n.reached+' / '+n.total+'件' : '未確認';
      get(id+'-via').textContent=n.total ? 'うち転送で到達 '+n.via+'件' : '';
    }
    const n=counts(both);
    get('other').textContent='集計外　未記入 '+n.pending+'件　検索を未確認 '+n.unknown+'件';
    get('note').textContent= n.total===0 ? '検索できた回の結果を選ぶと集計します。質問名を押すとその入力欄に戻れます。' :
      '到達した件数 / 検索を確認した回答数です。AとBで答えが違っても、原因はこの表だけでは分かりません。';
  }
  function load(data) {
    rounds.forEach((el,i)=>el.value=data.rounds[i]);
    rows.forEach((row,i)=>{
      const q=data.questions[i];
      row.text.value=q.text;
      row.manual.hidden=true;
      row.manual.querySelector('textarea').value='';
      for (const [j,side] of row.sides.entries()) {
        for(const key of Object.keys(side)) side[key].value=q.results[j][key];
        side.note.closest('details').open=false;
      }
    });
    render();
  }
  const focus = el => {el.focus({preventScroll:true});el.scrollIntoView({block:'start'});};
  function show(i,move) {
    rows.forEach((row,n)=>{
      row.el.hidden=n!==i;
      tabs[n].setAttribute('aria-pressed',String(n===i));
    });
    if(move) focus(tabs[i]);
  }
  const prompt = get('prompt').textContent;
  async function copy(row) {
    const text=prompt+'\n'+row.text.value.trim();
    try {
      await navigator.clipboard.writeText(text);
      row.copy.textContent='コピーしました';
      setTimeout(()=>row.copy.textContent='質問と依頼文をコピー',2400);
    } catch {
      row.manual.hidden=false;
      const ta=row.manual.querySelector('textarea');
      ta.value=text;ta.focus();ta.select();
    }
  }
  function download(name,mime,body) {
    const blob=new Blob([body],{type:mime});
    const link=document.createElement('a');
    const url=URL.createObjectURL(blob);
    link.download=name;link.href=url;
    link.style.display='none';document.body.appendChild(link);
    link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),60000);
  }
  const stamp=()=>{
    const d=new Date();
    return d.getFullYear()+[d.getMonth()+1,d.getDate(),d.getHours(),d.getMinutes(),d.getSeconds()]
      .map(n=>String(n).padStart(2,'0')).join('');
  };
  get('save').addEventListener('click',()=>{
    download('AIの鬼_リンク確認表_'+stamp()+'.html','text/html;charset=utf-8',archive(pkg,read()));
    get('feedback').textContent='保存したHTMLをブラウザで開くと入力を再開できます。';
  });
  get('csv').addEventListener('click',()=>{
    const data=read();
    const table=[['質問の種類','質問','再度試すときの依頼文（例）','記録欄','日時・AI名','結果','集計対象','本文への到達','AIが示したURL','移動先のURL','根拠・メモ']];
    data.questions.forEach((q,i)=>q.results.forEach((r,j)=>{
      const c=counts([r.state]);
      table.push([heading[i],q.text,prompt,j?'B':'A',data.rounds[j],rows[i].sides[j].state.selectedOptions[0].textContent,
        c.total?'対象':'対象外',c.total?String(c.reached):'',r.source,r.target,r.note]);
    }));
    download('AIの鬼_リンク確認結果_'+stamp()+'.csv','text/csv;charset=utf-8',asCsv(table));
    get('feedback').textContent='CSVには未記入の欄も含めて全6件を出力します。';
  });
  get('example').addEventListener('click',()=>{
    if (!untouched(read())) return;
    load(pkg.example);
    show(1,true);
    rows[1].sides.forEach(s=>s.source.closest('details').open=true);
    get('feedback').textContent='当社の検証から、Geminiで試した3問の結果を読み込みました。';
  });
  get('reset').addEventListener('click',()=>{
    get('ask').hidden=false;get('cancel').focus();
  });
  get('cancel').addEventListener('click',()=>{
    get('ask').hidden=true;get('reset').focus();
  });
  get('delete').addEventListener('click',()=>{
    load(empty);show(0,false);focus(rounds[0]);
  });
  rows.forEach((row,i)=>{
    tabs[i].addEventListener('click',()=>show(i,false));
    backs[i].addEventListener('click',()=>show(i,true));
    row.next.addEventListener('click',()=>i===rows.length-1?focus(get('summary')):show(i+1,true));
    row.copy.addEventListener('click',()=>copy(row));
    row.text.addEventListener('input',()=>{row.manual.hidden=true;});
  });
  root.addEventListener('input',render);
  root.addEventListener('change',render);
  load(pkg.model||empty);
  const previous=Number(pkg.model?.tab);
  show(rows[previous]?previous:0,false);
  root.classList.add('lc-ready');
})();
