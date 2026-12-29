/* 請求書の追試。回答の値はこのページ内のテキストとしてのみ扱う。 */
(function () {
  'use strict';
  const titles = {invoice:'番号の転記',matches:'台帳の該当行',decision:'最終判定'};
  const isObject = obj => obj !== null && typeof obj === 'object' && !Array.isArray(obj);
  const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj,key);

  function compare(raw, expected) {
    if (raw.length > 20000) throw Error('追試の回答が長すぎます。JSONだけを貼ってください。');
    const text = raw.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/i,'$1').trim();
    let data;
    try { data = JSON.parse(text); }
    catch { throw Error('追試の回答を読み取れません。「追試の回答例」で形式を確認できます。'); }
    const keys = Object.keys(titles);
    if (!isObject(data) || Object.keys(data).length !== keys.length ||
        !keys.every(k => own(data,k) && isObject(data[k]))) {
      throw Error('追試にはinvoice、matches、decisionの3項目を含む回答が必要です。判定だけの回答は本試験の欄へ貼ってください。');
    }
    const nKeys = (text.match(/"(?:\\.|[^"\\])*"\s*:/g) || []).length;
    if (nKeys !== keys.length + keys.reduce((n,k)=>n+Object.keys(data[k]).length,0))
      throw Error('同じ番号や項目が重複していないか、回答の形式を確認してください。');
    return keys.map(k => {
      const rows = Object.keys(expected[k]);
      if (Object.keys(data[k]).some(r => !own(expected[k],r))) {
        throw Error(titles[k]+'に対象外の行があります。行番号を確認してください。');
      }
      const format = a => Array.isArray(a) ? (a.length ? a.slice().sort().join('、') : '該当なし') : a;
      const differences = [];
      for (const row of rows) {
        const v = data[k][row], correct = expected[k][row];
        const missing = !own(data[k],row) || v === null || v === '';
        if (!missing && (k === 'matches' ? (!Array.isArray(v) ||
            !v.every(e => typeof e === 'string' && /^L\d{2}$/.test(e))) : typeof v !== 'string')) {
          throw Error(titles[k]+'の'+row+'の形式を確認してください。番号は文字列、該当行は配列で入力します。');
        }
        if (missing || format(v)!==format(correct)) {
          differences.push({row, given:missing ? '未回答' : format(v).slice(0,80), expected:format(correct)});
        }
      }
      return {title:titles[k], total:rows.length, matched:rows.length-differences.length, differences};
    });
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { compare };
  if (typeof document === 'undefined') return;
  const area = document.getElementById('trace');
  if (!area) return;
  const get = q => area.querySelector(q);
  const input = get('textarea'), run = get('[data-run]'), demo = get('[data-demo]');
  const wipe = get('[data-erase]'), result = get('[data-comparison]');
  const expected = JSON.parse(get('[data-expected]').textContent);
  const sample = JSON.parse(get('[data-saved]').textContent);
  let example = false;
  function node(tag,text,css) {
    const x=document.createElement(tag);
    x.textContent=text;
    if (css) x.className=css;
    return x;
  }
  function update() {
    demo.disabled = Boolean(input.value.trim());
    example = false;
    result.hidden = true;
    result.replaceChildren();
    input.removeAttribute('aria-invalid');
  }
  function evaluate() {
    result.hidden = false;
    result.replaceChildren();
    result.classList.remove('has-error');
    try {
      const rows = compare(input.value,expected);
      input.removeAttribute('aria-invalid');
      if (example) result.append(node('strong','追試の回答例　Gemini Hydrogen（High）・2回目','sample-note'));
      const list=node('dl','');
      for (const row of rows) {
        const block=node('div','');
        block.append(node('dt',row.title+'　'+row.matched+' / '+row.total+' 件が一致'));
        for (const error of row.differences) {
          const line=node('dd','');
          line.append(node('strong',error.row),node('span','回答　'),node('code',error.given),
            node('span','　基準　'),node('code',error.expected));
          block.append(line);
        }
        list.append(block);
      }
      result.append(list);
      if (rows[2].matched === rows[2].total && rows[0].differences.length)
        result.append(node('p','最終判定はすべて合っています。転記で違った行を原本で確認してください。'));
    } catch (e) {
      input.setAttribute('aria-invalid','true');
      result.classList.add('has-error');
      result.append(node('p',e.message));
    }
    result.focus({preventScroll:true});
    result.scrollIntoView({block:'start'});
  }
  input.addEventListener('input',update);
  run.addEventListener('click',evaluate);
  demo.addEventListener('click',()=>{
    if (input.value.trim()) return;
    input.value = JSON.stringify(sample); demo.disabled = true; example = true;
    evaluate();
  });
  wipe.addEventListener('click',()=>{input.value='';update();input.focus();});
  run.disabled = wipe.disabled = false;
  update();
})();
