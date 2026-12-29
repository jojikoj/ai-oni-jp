/* 実務テスト。解答はDOM上で完結させ、利用者が選択した場合のみ採点記録をテキストで書き出す。 */
(function () {
  'use strict';
  function grade(raw, cases) {
    if (raw.length > 20000) throw new Error('回答が長すぎます。問題番号と答えの部分だけを貼ってください。');
    const text = raw.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/i, '$1').trim();
    if (!text) throw new Error('回答欄が空です。AIの回答を貼るか「回答例で試す」を選んでください。');
    let answers;
    try {
      answers = JSON.parse(text);
    } catch {
      throw new Error('形式を読み取れません。「{」から「}」までをコピーしてください。番号や文字の答えは半角の二重引用符で囲みます。');
    }
    if (!answers || Array.isArray(answers) || typeof answers !== 'object' ||
        Object.values(answers).some(v => v !== null && typeof v === 'object')) {
      throw new Error('問題番号と答えを並べたJSONを1つだけ貼ってください。「回答例で試す」で形式を確認できます。');
    }
    const keys = Object.keys(answers);
    // JSON.parse は重複したキーを最後の1件に畳む。今回の回答は入れ子のない1表なので検出できる。
    const countKeys = (text.match(/"(?:\\.|[^"\\])*"\s*:/g) || []).length;
    if (keys.length !== countKeys) throw new Error('同じ問題番号が複数あります。番号は1問につき1回だけにしてください。');
    const allowed = new Set(cases.map(item => item.id));
    if (!keys.some(key => allowed.has(key))) {
      throw new Error('このテストの番号が見つかりません。「' + cases[0].id + '」で始まる回答かを確かめてください。');
    }
    let matched = 0, missing = 0;
    const errors = [], items = [];
    for (const row of cases) {
      const value = answers[row.id];
      const empty = value == null || value === '';
      if (typeof value==='number' && !Number.isFinite(value)) throw Error('数値を読み取れません。整数で入力してください。');
      items.push({row, value, empty, correct: !empty && value === row.answer});
      if (empty) missing++;
      if (!empty && value === row.answer) matched++;
      else errors.push({ row, value: empty ? '未回答' : JSON.stringify(value).slice(0, 100) });
    }
    return { matched, missing, errors, items, total:cases.length, extras:keys.filter(k => !allowed.has(k)).length };
  }
  // 比較の分母は、AとBの両方に答えがある問題だけに限る。
  function pairRows(left, right) {
    if (left.items.length !== right.items.length) throw Error('問題数が違います。');
    const rows = left.items.map((a, i) => {
      const b = right.items[i];
      if (a.row.id !== b.row.id) throw Error('問題番号が違います。');
      const answered = !a.empty && !b.empty;
      return {row:a.row, a, b, answered, changed:answered && a.value !== b.value};
    });
    return {rows, compared:rows.filter(r => r.answered).length,
      changed:rows.filter(r => r.changed).length,
      attention:rows.filter(r => !r.a.correct || !r.b.correct)};
  }
  function showValue(x) {
    if (x.empty) return '未回答';
    const v=x.value;
    // 数値を囲った引用符は型の違いを表すので消さない。
    if (typeof v === 'string' && /^(保留|見送り|決定|一致|未登録)$/.test(v)) return v;
    const raw = JSON.stringify(v);
    return raw.length > 85 ? raw.slice(0,84)+'…' : raw;
  }
  const mark = x => x.empty ? '未回答' : x.correct ? '基準と一致' : '基準と異なる';
  function textRecord(heading,origin,scores,sources) {
    const pair = scores.length === 2 ? pairRows(...scores) : null;
    const labels = pair ? ['回答A', '回答B'] : ['回答'];
    const lines = ['AIの鬼　実務テスト',heading,origin,'',
      '編集部の架空の問題と事前の判定基準を使っています。実務全体の正確さは測れません。'];
    scores.forEach((s,i) => {
      lines.push(labels[i]+'　'+sources[i], '基準と一致　'+s.matched+'/'+s.total+'問　未回答 '+s.missing+'問　採点対象外 '+s.extras+'項目');
    });
    if (pair) lines.push('両方に回答がある '+pair.compared+'問のうち、答えが異なるのは '+pair.changed+'問');
    lines.push('','回答はJSONで示します。引用符のある数字は文字列です。採点対象外の項目は含みません。');
    for (let i=0;i<scores[0].total;i++) {
      const row=scores[0].items[i].row;
      lines.push('',row.id+'　'+row.input);
      for (const [j,s] of scores.entries()) {
        const value=s.items[i];
        lines.push(labels[j]+'　'+(value.empty ? '未回答' : JSON.stringify(value.value)+'　'+mark(value)));
      }
      lines.push('基準　'+JSON.stringify(row.answer),'理由　'+row.why,
        '実測　https://ai-oni.jp/lab/results/#'+row.id);
    }
    return lines.join('\r\n')+'\r\n';
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { grade, pairRows, textRecord };
  if (typeof document === 'undefined') return;
  function el(tag, text, css) {
    const element = document.createElement(tag);
    element.textContent = text;
    if (css) element.className = css;
    return element;
  }
  function seeExamples(id) {
    const follow = el('dd','');
    const compare = el('a',id+'の回答例を12件見る（別タブ）');
    compare.href = 'results/#'+encodeURIComponent(id);
    compare.target = '_blank';
    compare.rel = 'noopener';
    follow.append(compare);
    return follow;
  }
  function showPair(scores, sources, target) {
    const {rows, compared, changed, attention} = pairRows(...scores);
    const headline = compared ? '答えが違ったのは'+changed+'問' : '同じ問題の回答がそろっていません';
    const subtitle = '両方に答えがある'+compared+'問を比較。残り'+(rows.length-compared)+'問は片方か両方が未回答です。';
    target.replaceChildren(el('h3',headline),el('p',compared===rows.length ? '全'+compared+'問でAとBを比較しました。' : subtitle));
    const spans = el('div','','pair-totals');
    scores.forEach((s,i) => {
      const col=el('div','');
      col.append(el('span','回答'+(i?'B':'A')+' の一致数'),el('strong',s.matched+' / '+s.total+' 問'),
        el('small',sources[i]));
      if (s.missing || s.extras) col.append(el('small','未回答 '+s.missing+'問　対象外 '+s.extras+'項目'));
      spans.append(col);
    });
    target.append(spans);
    if (attention.length) {
      target.append(el('h4','確認する'+attention.length+'問'),el('p','少なくとも一方に、基準と異なる答えか未回答があります。'));
      const list=el('dl','');
      for (const {row,a,b,answered,changed} of attention) {
        const line=el('div','');
        const head=el('dt',row.id+'　'+row.input);
        const label=el('dd', !answered ? '未回答あり' : changed ? '回答に違いあり' : '同じ回答で、両方とも基準と異なる','score-pair');
        const answers=el('dd','','pair-values');
        for(const [name,val] of [['回答A',a],['回答B',b],['基準',null]]) {
          const item=el('div','');
          item.append(el('span',name),el('strong',val ? showValue(val) : String(row.answer)));
          if (val) item.append(el('small',val.empty?'入力なし':val.correct?'基準どおり':'要確認'));
          if (val && !val.correct) item.className='diff';
          answers.append(item);
        }
        line.append(head,label,answers,el('dd',row.why),seeExamples(row.id));
        list.append(line);
      }
      target.append(list);
    } else {
      target.append(el('p','この課題では両方とも全問が基準と一致しました。実際の業務での精度を表すものではありません。'));
    }
    const full=el('details','','pair-all');
    full.append(el('summary','全'+rows.length+'問の回答を並べて見る'));
    const table=el('table','');
    table.append(el('caption','引用符付きの数字は文字列です。長い回答の全文は保存したテキストで確認できます。'));
    const head=table.createTHead().insertRow();
    for (const name of ['番号','回答A','回答B','基準']) {
      const th=el('th',name); th.scope='col'; head.append(th);
    }
    const body=table.createTBody();
    for (const {row,a,b} of rows) {
      const tr=body.insertRow(), id=el('th',row.id); id.scope='row'; tr.append(id);
      tr.append(el('td',showValue(a)),el('td',showValue(b)),el('td',String(row.answer)));
    }
    full.append(table);
    target.append(full);
  }
  function addDownload(section, target, scores, sources) {
    const key=section.dataset.experiment;
    const actions=el('div','','grade-save');
    const button=el('button','採点結果を保存（TXT）','quiet');
    button.type='button';
    const note=el('small','回答と問題ごとの判定を含みます。');
    note.setAttribute('role','status');
    button.addEventListener('click',() => {
      const content=textRecord(section.querySelector('h2').textContent,
        'https://ai-oni.jp/lab/#'+key+(scores.length===2?'-compare':''),scores,sources);
      const file = new Blob(['\ufeff',content], {type:'text/plain;charset=utf-8'});
      const link=el('a','');
      link.href=URL.createObjectURL(file);
      link.download='ai-oni-'+key+(scores.length===2?'-ab':'')+'.txt';
      link.hidden = true;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
      note.textContent='保存するテキストに問題ごとの回答と判定を含めました。';
    });
    actions.append(button,note);
    target.append(actions);
  }
  function show(result, target) {
    const wrong = result.errors.length - result.missing;
    target.classList.remove('has-error');
    const heading = el('h3', result.matched + ' / ' + result.total + ' 問が一致');
    target.replaceChildren(heading,
      el('p', '基準と異なる回答 ' + wrong + '件　未回答 ' + result.missing + '件' +
        (result.extras ? '　採点対象外の項目 ' + result.extras + '件' : '')));
    if (result.errors.length) {
      const list = document.createElement('dl');
      for (const {row,value} of result.errors) {
        const line = el('div', '');
        line.append(el('dt', row.id + '　' + row.input),
          el('dd', '入力　' + value + '　／　基準　' + row.answer, 'score-pair'),
          el('dd', row.why));
        line.append(seeExamples(row.id));
        list.append(line);
      }
      target.append(list);
    } else {
      target.append(el('p','この例では全問一致です。次に、条件を1つ変えた例で試してみてください。'));
    }
  }
  const clearAll = [];
  document.querySelectorAll('[data-experiment]').forEach(section => {
    const get = sel => section.querySelector(sel);
    const input = get('textarea'), output = get('[data-score]');
    const cases = JSON.parse(get('[data-key]').textContent);
    const sample = JSON.parse(get('[data-sample]').textContent);
    const example = get('[data-example]');
    const reset = get('[data-reset]');
    const submit = get('[data-grade]');
    const key = section.dataset.experiment;
    const second = get('[data-second] textarea'), fields=[input,second];
    const mode = get('.score-mode'), one=get('[data-one]'), two=get('[data-two]');
    const firstLabel = get('[data-first-label]'), title=firstLabel.textContent;
    const variants = [...section.querySelectorAll('.variant-head strong')].map(e=>e.textContent);
    const pair = JSON.parse(get('[data-pair]').textContent);
    const exampleLines = [null,null];
    let together = false;
    function buttons() {
      const withSecond=Boolean(second.value.trim());
      example.disabled = Boolean(input.value.trim()) || withSecond;
      example.title = example.disabled ? '回答例に切り替えるには、先に回答を消去してください' : '';
      two.textContent = !together && withSecond ? '2つを比較（Bあり）' : '2つを比較';
      reset.textContent = together || withSecond ? '両方消去' : '消去';
      submit.textContent=together ? '比べる' : '採点する';
      example.textContent=together ? '回答例で比べる' : '回答例で試す';
    }
    const clearOutput=() => {
      output.hidden=true;
      output.replaceChildren();
      output.classList.remove('has-error');
      fields.forEach(node=>node.removeAttribute('aria-invalid'));
      buttons();
    };
    function evaluate() {
      clearOutput();
      const scores=[], sources=[];
      const active = together ? fields : [input];
      for (const [i,field] of active.entries()) {
        try {
          scores.push(grade(field.value,cases));
          sources.push(exampleLines[i] || '入力した回答');
        } catch (e) {
          output.classList.add('has-error');
          const msg=!field.value.trim() && example.disabled
            ? '回答欄が空です。答えを貼り付けてください。'
            : e.message.replace('「回答例で試す」','「'+example.textContent+'」');
          output.append(el('p',(together ? (i ? '回答B　' : '回答A　') : '')+msg));
          field.setAttribute('aria-invalid','true');
        }
      }
      output.hidden=false;
      if (scores.length===active.length) {
        if (together) showPair(scores,sources,output);
        else {
          show(scores[0],output);
          if (exampleLines[0]) output.prepend(el('strong',exampleLines[0],'sample-note'));
        }
        addDownload(section,output,scores,sources);
        // 既存の計測項目に課題名と例題かどうかだけを送る。入力値や点数は含めない。
        if (window.gtag) window.gtag('event','lab_grade',{task:key, example:active.every((_,i)=>Boolean(exampleLines[i]))});
      }
      output.focus({preventScroll:true});
      if (output.getBoundingClientRect().bottom > innerHeight || output.getBoundingClientRect().top < 70) {
        output.scrollIntoView({block:'start'});
      }
    }
    function loadSample() {
      if (together) {
        fields.forEach((field,i)=>{
          field.value=JSON.stringify(pair[i]);
          exampleLines[i]='回答例　'+section.dataset.pairLabel+'・'+variants[i];
        });
      } else {
        input.value=JSON.stringify(sample);
        second.value='';
        exampleLines[0]='回答例　'+section.dataset.sampleLabel;
        exampleLines[1]=null;
      }
      evaluate();
    }
    function switchMode(next) {
      if (next===together) return;
      // 未編集の回答例どうしに限り、同じ実測回の1条件／2条件を切り替える。
      const demo = exampleLines[0] && (together ? exampleLines[1] : !second.value);
      together=next;
      one.setAttribute('aria-pressed',String(!next));
      two.setAttribute('aria-pressed',String(next));
      get('[data-second]').hidden=!next;
      get('[data-pair-tip]').hidden=!next;
      firstLabel.textContent=next ? '回答A' : title;
      mode.closest('.test-input').classList.toggle('paired',next);
      clearOutput();
      if (demo) loadSample();
    }
    function erase() {
      fields.forEach((node,i)=>{node.value='';exampleLines[i]=null;});
      clearOutput();
    }
    mode.hidden=false;
    submit.disabled=reset.disabled=false;
    buttons();
    fields.forEach((field,i) => field.addEventListener('input',()=>{
      exampleLines[i]=null;
      clearOutput();
    }));
    one.addEventListener('click',()=>switchMode(false));
    two.addEventListener('click',()=>switchMode(true));
    submit.addEventListener('click',evaluate);
    example.addEventListener('click',()=>{if (!example.disabled) loadSample();});
    reset.addEventListener('click',()=>{erase();input.focus();});
    clearAll.push(erase);
    function useModeAnchor(){
      if (location.hash==='#'+key+'-compare') switchMode(true);
    }
    useModeAnchor();
    window.addEventListener('hashchange',useModeAnchor);
    document.querySelectorAll('a[href="#'+key+'-compare"]').forEach(link=>{
      link.addEventListener('click',e=>{
        if (!e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey && !e.defaultPrevented) switchMode(true);
      });
    });
    section.querySelectorAll('[data-text]').forEach(button => {
      button.hidden = false;
      button.addEventListener('click', async () => {
        const source = document.getElementById(button.dataset.text);
        const status = button.closest('.test-source').querySelector('[data-copy-status]');
        const version = button.closest('.variant-head').querySelector('strong').textContent;
        try {
          await navigator.clipboard.writeText(source.textContent);
          status.textContent = button.hasAttribute('data-with-image')
            ? '指示をコピーしました。照合用の画像も一緒に渡してください。'
            : '「' + version + '」と' + cases.length + '問をコピーしました。普段のAIに貼ってください。';
          if (window.gtag) window.gtag('event','lab_copy',{variant:button.dataset.text});
        } catch {
          source.closest('details').open = true;
          const range = document.createRange();
          range.selectNodeContents(source);
          const selection = window.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
          status.textContent = '自動コピーできません。選択した指示文を手動でコピーしてください。';
        }
      });
    });
  });
  // 履歴から入力欄だけが復元され、例題と手入力や採点結果が食い違うのを避ける。
  const trace = document.getElementById('trace-answer');
  if (trace) clearAll.push(()=>{trace.value='';trace.dispatchEvent(new Event('input'));});
  let changed = false;
  const resetPage = () => {clearAll.forEach(clear => clear()); changed=false;};
  document.querySelector('.lab').addEventListener('input',()=>{changed=true;});
  window.addEventListener('pagehide',resetPage);
  window.addEventListener('pageshow',e=>{
    const navigation=performance.getEntriesByType('navigation')[0]?.type;
    if (e.persisted || navigation==='back_forward' || navigation==='reload') {
      resetPage();
      setTimeout(()=>{
        if (!changed && !document.querySelector('.score:not([hidden])')) resetPage();
      },0);
    }
  });
  function openAnchor() {
    const el = document.getElementById(location.hash.slice(1));
    const parent = el && el.closest('.solutions');
    if (parent) {
      parent.open = true;
      el.scrollIntoView({block:'start'});
    }
  }
  // 同じフラグメントを開き直す操作では hashchange が起きない。
  document.querySelectorAll('a[href="#trace"]').forEach(link => {
    link.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || e.defaultPrevented) return;
      const target = document.getElementById('trace');
      if (target) target.open = true;
    });
  });
  openAnchor();
  window.addEventListener('hashchange', openAnchor);
})();
