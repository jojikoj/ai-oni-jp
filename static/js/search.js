/* 本文を含む索引を1度だけ読み、最後に入力された条件を使う。 */
(function () {
  'use strict';
  const normal = text => String(text || '').normalize('NFKC').toLowerCase().replace(/[‐‑–−]/g,'-');
  function search(rows,query) {
    const words = [...new Set(normal(query).trim().split(/\s+/).filter(Boolean))];
    if (!words.length) return [];
    const hits = [];
    for (const item of rows) {
      const code = words.length===1 ? words[0].toUpperCase() : '';
      if (item.cases && Object.hasOwn(item.cases,code)) {
        hits.push({item:{...item,u:item.u+'#'+code,t:code+'の回答を比べる'},preview:item.cases[code],score:30});
        continue;
      }
      const fields = [item.t,item.d,(item.terms || '') + ' ' + (item.label || ''),item.body].map(normal);
      const places = words.map(term => fields.findIndex(f => f.includes(term)));
      if (places.includes(-1)) continue;
      const score = places.reduce((n,i) => n + [12,6,3,1][i],0);
      let preview = item.d;
      const word = words[places.indexOf(3)];
      if (word) {
        const at = fields[3].indexOf(word);
        const start = Math.max(0,at - 35);
        preview = (start ? '…' : '') + item.body.slice(start,start+115) + (start+115 < item.body.length ? '…' : '');
      }
      hits.push({item,preview,score});
    }
    return hits.sort((a,b) => b.score-a.score);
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
    info.textContent = found.length ? '「' + query + '」を含む記事・ツールなど ' + found.length + '件' :
      '一致する記事がありません。短い言葉に変えるか、上の検索例を試してください。';
    for (const {item,preview} of found) {
      const link = document.createElement('a');
      link.href = page.dataset.root + item.u;
      link.className = 'find-hit';
      const label = item.label || (item.k === 'tool' ? '無料ツール' : 'ご案内');
      link.append(element('span',label + (item.date ? '　' + item.date.replaceAll('-','.') : '')),
        element('h2',item.t),element('p',preview));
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
