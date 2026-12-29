/* 本文を含む索引を1度だけ読み、最後に入力された条件を使う。 */
(function () {
  'use strict';
  const normal = text => String(text || '').normalize('NFKC').toLowerCase().replace(/[‐‑–−]/g,'-');
  const fieldsByItem=new WeakMap();
  function index(item) {
    if (!fieldsByItem.has(item)) {
      const fields=[item.t,item.d,(item.terms || '') + ' ' + (item.label || ''),item.body];
      fieldsByItem.set(item,fields.map(normal));
    }
    return fieldsByItem.get(item);
  }
  // 空白で明示した絞り込みを優先。日本語の一文で一致しなかった時だけ候補を出す。
  const filler=new Set('それ その どの どんな どこ どう ため もの よう ある ます あり ませ です でき できる する たい いる から まで について なら ください ほしい 教え 教えて 知り 調べ 知りたい わかる それぞれ'.split(' '));
  let segmenter;
  function parts(text) {
    if (text.length<6 || !/[ぁ-ん]/.test(text) || typeof Intl.Segmenter!=='function') return [];
    segmenter ||= new Intl.Segmenter('ja',{granularity:'word'});
    const terms=[];
    let end=-1;
    for (const {segment:s,index:i,isWordLike} of segmenter.segment(text)) {
      if (!isWordLike || filler.has(s)) continue;
      if (i===end && /^\p{Script=Han}$/u.test(s)) {
        // 「請求 + 書」「見え + 方」などに区切られた場合は続けて探す。
        terms[terms.length-1]+=s;end=i+s.length;
      } else if (s.length>1 && !/^[ぁ-ん]+$/.test(s)) {
        terms.push(s);end=i+s.length;
      }
    }
    return [...new Set(terms)];
  }
  function find(rows,words,suggest) {
    const hits=[];
    const code = !suggest && words.length===1 ? words[0].toUpperCase() : '';
    for (const item of rows) {
      if (code && item.cases && Object.hasOwn(item.cases,code)) {
        hits.push({item:{...item,u:item.u+'#'+code,t:code+'の回答を比べる'},preview:item.cases[code],score:30,words});
        continue;
      }
      const fields = index(item);
      const places = words.map(term=>fields.findIndex(f=>f.includes(term)));
      const matched=words.filter((_,i)=>places[i]!==-1);
      if (suggest) {
        if (matched.length<Math.max(2,Math.ceil(words.length*.75))) continue;
        // 品番、漢字とカタカナの用語を落とした候補を出さない。
        if (words.some((t,i)=>places[i]===-1 && (/[a-z0-9]/.test(t) || /^[\p{Script=Han}\p{Script=Katakana}ー]+$/u.test(t)))) continue;
        if (places.every(i=>i===3 || i===-1)) continue;
      } else if (places.includes(-1)) continue;
      let score=places.reduce((n,i)=>n+([12,6,3,1][i]||0),0) / words.length
        +(suggest?15*matched.length:0);
      if (places.every(i=>i===0)) {
        const offsets=words.map(w=>fields[0].indexOf(w));
        score+=1/(1+Math.max(...offsets)-Math.min(...offsets));
        if (fields[0].startsWith(words[0])) score+=.02;
      }
      if (item.k==='faq' && !words.some(w=>w.endsWith('?'))) score-=.1;
      let preview = item.d;
      const inBody=words.filter((_,i)=>places[i]===3);
      if (inBody.length) {
        const at=fields[3].indexOf(inBody[0]);
        let anchor=at;
        if (suggest && inBody.length>1) {
          // 例「開発ツール」と「AI検索」が本文の離れた段落に出ただけのものを避ける。
          while (anchor>=0) {
            const near=fields[3].slice(Math.max(0,anchor-150),anchor+150);
            if (inBody.every(w=>near.includes(w))) break;
            anchor=fields[3].indexOf(inBody[0],anchor+inBody[0].length);
          }
          if (anchor<0) continue;
        }
        const boundary=fields[3].lastIndexOf('。',anchor);
        const start=Math.max(0,boundary+1,anchor-38);
        const stop=item.body.indexOf('。',Math.max(anchor,start+65));
        const end=stop!==-1 && stop<=start+130?stop+1:start+115;
        preview = (start && start!==boundary+1?'…':'')+item.body.slice(start,end).trim()+(end<item.body.length && end!==stop+1?'…':'');
      }
      hits.push({item,preview,score,words:matched,suggest});
    }
    return hits.sort((a,b) => b.score-a.score);
  }
  function search(rows,query) {
    const words=[...new Set(normal(query).trim().split(/\s+/).filter(Boolean))];
    if (!words.length) return [];
    const direct=find(rows,words,false);
    if (direct.length || words.length!==1) return direct;
    const tokens=parts(words[0]);
    return tokens.length<2?[]:find(rows,tokens,true);
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { search };
  if (typeof document === 'undefined') return;
  const page = document.querySelector('[data-index]');
  if (!page) return;
  const input = page.querySelector('#q');
  const list = page.querySelector('#search-results');
  const info = page.querySelector('#search-status');
  const getQuery = () => (new URLSearchParams(location.search).get('q') || '').slice(0,120);
  let data = null, retry = false, timer;
  const element = (tag,text) => {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
  };
  function marked(tag,value,words) {
    const raw=String(value || ''),text=normal(raw);
    if (raw.length!==text.length) return element(tag,raw);
    const box=document.createElement(tag);
    let pos=0;
    while (pos<text.length) {
      let start=text.length,width=0;
      for (const w of words) {
        const i=text.indexOf(w,pos);
        if (i>=0 && (i<start || (i===start && w.length>width))) {
          start=i;width=w.length;
        }
      }
      box.append(raw.slice(pos,start));
      if (!width) break;
      const end=start+width;
      box.append(element('mark',raw.slice(start,end)));
      pos=end;
    }
    return box;
  }
  function display() {
    const query = input.value.trim();
    list.replaceChildren();
    if (!query) { info.textContent = '検索したい言葉を入力してください。'; return; }
    if (retry) {
      info.textContent = 'データを読み込めませんでした。接続を確認して、もう一度「検索」を押してください。';
      return;
    }
    if (!data) { info.textContent = '記事を読み込んでいます…'; return; }
    const found = search(data,query);
    info.textContent = found[0]?.suggest ? '質問文を言葉に分けて探した候補　'+found.length+'件' :
      found.length ? '「' + query + '」の検索結果　' + found.length + '件' :
      '一致する記事がありません。短い言葉に変えるか、上の検索例を試してください。';
    for (const {item,preview,words,suggest} of found) {
      const link = document.createElement('a');
      link.href = page.dataset.root + item.u;
      link.className = 'find-hit';
      const label = item.label || (item.k === 'tool' ? '無料ツール' : 'ご案内');
      link.append(element('span',label + (item.date ? '　' + item.date.replaceAll('-','.') : '')),
        marked('h2',item.t,words),marked('p',preview,words));
      if (suggest) {
        const matching=element('p','一致した言葉　'+words.map(w=>w==='ai'?'AI':w).join('・'));
        matching.className='hit-terms';
        link.append(matching);
      }
      list.append(link);
    }
  }
  async function load() {
    retry = false;
    display();
    try {
      const response = await fetch(page.dataset.index);
      if (!response.ok) throw new Error('index');
      const json = await response.json();
      if (!Array.isArray(json)) throw new Error('format');
      data = json;
    } catch { retry = true; }
    display();
  }
  function saveURL() {
    const url = new URL(location.href);
    if (input.value.trim()) url.searchParams.set('q',input.value.trim());
    else url.searchParams.delete('q');
    if (url.href !== location.href) history.replaceState(null,'',url);
  }
  input.value = getQuery();
  input.addEventListener('input',event => {
    clearTimeout(timer);
    if (!event.isComposing) timer = setTimeout(() => { saveURL(); display(); },160);
  });
  input.addEventListener('compositionend',() => { saveURL(); display(); });
  window.addEventListener('popstate',() => { input.value = getQuery(); display(); });
  page.querySelector('form').addEventListener('submit',event => {
    event.preventDefault(); clearTimeout(timer); saveURL();
    if (retry) load(); else display();
  });
  load();
})();
