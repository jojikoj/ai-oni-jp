/* AIの鬼。本文と移動はHTML、絞り込みと回答の照合だけをブラウザで補う。 */
(() => {
  'use strict';
  const one = (selector,root=document) => root.querySelector(selector);
  const all = (selector,root=document) => Array.from(root.querySelectorAll(selector));
  const toggle = one('.nav-toggle'), drawer = one('#sidebar'), shade = one('.nav-shade');
  const previous=one('[data-from-old]');
  if (previous && document.referrer) {
    try {
      const source=new URL(document.referrer);
      if (['ai-oni.com','www.ai-oni.com'].includes(source.hostname)) previous.hidden=false;
    } catch { /* 参照元が不明なときは通常のトップページを表示する。 */ }
  }
  if (one('.faq-item, details.wq')) {
    // リンク先の回答を開く。質問の並び替えでリンクが切れないように固定IDで参照する。
    const openAnswer = () => {
      const target = document.getElementById(location.hash.slice(1));
      if (target?.matches('details.faq-item, details.wq')) target.open=true;
    };
    openAnswer();
    window.addEventListener('hashchange',openAnswer);
    window.addEventListener('pageshow',openAnswer);
  }
  // 失敗例の全行はHTMLで読める。作業別に絞るときも点検表の番号を使う。
  const caseTable = one('[data-story="ai-failure-cases-own"] table');
  if (caseTable) {
    const rows = all('tbody tr',caseTable).map(tr => ({
      tr, id:Number(one('a[href*="#item-"]',tr)?.hash.slice(6))
    }));
    const filters = [
      ['全件',rows.map(row=>row.id)],['仕事と品質',[1,2,3,7]],
      ['稼働と利用',[4,5,8,9,10]],['検索',[6,11,12]]
    ];
    const choices = document.createElement('div');
    choices.className = 'topic-filters case-filters';
    choices.setAttribute('role','group');
    choices.setAttribute('aria-label','つまずいた仕事で絞り込む');
    const status = document.createElement('span');
    status.setAttribute('role','status');
    status.className='case-status';
    const ids = rows.map(r=>r.id);
    // 表の内容が変わった場合も分類から取りこぼさない。
    if (ids.length===12 && new Set(ids).size===12 && filters.slice(1).every(([,ns])=>ns.every(n=>ids.includes(n)))) {
      filters.forEach(([title,numbers],idx) => {
        const btn = document.createElement('button');
        btn.type='button';
        btn.textContent=title+' '+numbers.length;
        btn.setAttribute('aria-pressed',String(idx===0));
        btn.addEventListener('click',()=>{
          all('button',choices).forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
          rows.forEach(({tr,id})=>tr.hidden=!numbers.includes(id));
          status.textContent=title+'　'+numbers.length+'件を表示中';
        });
        choices.append(btn);
      });
      choices.append(status);
      caseTable.before(choices);
    }
  }
  const compact = matchMedia('(max-width: 1000px)');
  const main = one('.main-col');
  if (toggle && drawer && shade) {
    function setMenu(show,returnFocus=true) {
      show = show && compact.matches;
      drawer.inert = compact.matches && !show;
      main.inert = show;
      drawer.classList.toggle('open',show);
      document.body.classList.toggle('menu-open',show);
      shade.hidden = !show;
      toggle.setAttribute('aria-expanded',String(show));
      if (show) one('.nav-close',drawer).focus();
      else if (returnFocus) toggle.focus({preventScroll:true});
    }
    setMenu(false,false);
    toggle.addEventListener('click',() => setMenu(true));
    shade.addEventListener('click',() => setMenu(false));
    one('.nav-close',drawer).addEventListener('click',() => setMenu(false));
    compact.addEventListener('change',() => setMenu(false,false));
    window.addEventListener('pageshow',() => setMenu(false,false));
    document.addEventListener('keydown',event => {
      if (!drawer.classList.contains('open')) return;
      if (event.key === 'Escape') { setMenu(false); return; }
      if (event.key !== 'Tab') return;
      const items = all('a[href],button,input',drawer).filter(item => item.offsetParent);
      const last = items[items.length-1];
      if (event.shiftKey && document.activeElement === items[0]) {
        event.preventDefault(); last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault(); items[0].focus();
      }
    });
  }

  const catalog = one('[data-catalog]');
  if (catalog) {
    const grid = one('.story-grid',catalog);
    const entries = all('[data-topics]',grid), choices = all('[data-filter]',catalog);
    const classification = one('#evidence',catalog), sort = one('#arrange',catalog);
    const clear = one('[data-clear]',catalog);
    const controls = one('.catalog-controls',catalog);
    let topic = '';
    controls.removeAttribute('data-enhance');
    function update(save=true) {
      const kind = classification.value;
      const order = sort.value;
      choices.forEach(b => b.setAttribute('aria-pressed',String(b.dataset.filter === topic)));
      const ordered = entries.slice().sort((a,b) =>
        (order === 'short' && (Number(a.dataset.min)-Number(b.dataset.min))) ||
          (Number(a.dataset.order)-Number(b.dataset.order)));
      let visible = 0;
      const reorder = ordered.some((entry,i) => entry !== grid.children[i]);
      for (const card of ordered) {
        card.hidden = Boolean((topic && !card.dataset.topics.split(' ').includes(topic)) ||
          (kind && card.dataset.kind !== kind));
        if (!card.hidden) visible++;
        if (reorder) grid.append(card);
      }
      one('#showing',catalog).textContent = visible + '件の記事';
      one('.empty-view',catalog).hidden = visible > 0;
      if (save) {
        const url = new URL(window.location.href);
        for (const [key,value] of Object.entries({topic,kind,sort:order === 'short' ? order : ''})) {
          if (value) url.searchParams.set(key,value);
          else url.searchParams.delete(key);
        }
        if (url.href !== location.href) history.pushState(null,'',url);
        if (window.gtag) window.gtag('event','select_content',{content_type:'articles',item_id:topic || 'all'});
      }
    }
    function restore() {
      const params = new URLSearchParams(location.search);
      topic = choices.some(c => c.dataset.filter === params.get('topic')) ? params.get('topic') : '';
      classification.value = params.get('kind') || '';
      if (classification.selectedIndex < 0) classification.value = '';
      sort.value = params.get('sort') === 'short' ? 'short' : 'date';
      update(false);
    }
    restore();
    window.addEventListener('popstate',restore);
    choices.forEach(b => b.addEventListener('click',() => { topic = b.dataset.filter; update(); }));
    [classification,sort].forEach(el => el.addEventListener('change',() => update()));
    clear.addEventListener('click',() => {
      topic = ''; classification.value = ''; sort.value = 'date'; update(); choices[0].focus();
    });
  }

  for (const quiz of all('[data-quiz]')) {
    const buttons = all('[data-choice]',quiz);
    const correct = Number(quiz.dataset.right);
    const answer = one('.answer',quiz);
    buttons.forEach((button,i) => button.addEventListener('click',() => {
      buttons.forEach((b,n) => {
        b.setAttribute('aria-pressed',String(n === i));
        b.classList.toggle('right',n === correct);
      });
      answer.hidden = false;
      one('[data-respond]',quiz).textContent = (i === correct ? '正解です。' : '答えは' + 'ABCD'[correct] + 'です。');
      if (window.gtag) window.gtag('event','practice_answer',{task:quiz.dataset.quiz});
    }));
  }

  const toc = one('.reading-toc details');
  if (toc) {
    const narrow = matchMedia('(max-width: 820px)');
    toc.open = !narrow.matches;
    narrow.addEventListener?.('change',ev => { toc.open = !ev.matches; });
    const links = all('a[href^="#"]',toc);
    const anchors = links.map(a => document.getElementById(a.hash.slice(1))).filter(Boolean);
    if (typeof IntersectionObserver === 'function') {
      const observe = new IntersectionObserver(() => {
        const current = anchors.filter(el => el.getBoundingClientRect().top < innerHeight * .45).pop();
        for (const a of links) {
          if (current && a.hash.slice(1) === current.id) a.setAttribute('aria-current','location');
          else a.removeAttribute('aria-current');
        }
      }, {rootMargin:'0px 0px -55% 0px'});
      anchors.forEach(h => observe.observe(h));
    }
  }

  function copyButton(button,text,done,action) {
    if (!navigator.clipboard) return;
    button.hidden = false;
    const initial = button.textContent;
    let timeout;
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = done;
        if (window.gtag) window.gtag('event',action,{method:'copy',content_type:'article'});
        clearTimeout(timeout);
        timeout = setTimeout(() => { button.textContent = initial; },3200);
      } catch { window.prompt('コピーしてください',text); }
    });
  }
  const linkButton = one('[data-copy-link]');
  if (linkButton) copyButton(linkButton,one('link[rel="canonical"]').href,'リンクをコピーしました','share');
  if (navigator.clipboard) {
    for (const code of all('.article-body pre > code')) {
      const button = document.createElement('button');
      button.type = 'button'; button.className = 'copy-code'; button.textContent = 'この例をコピー';
      code.parentElement.insertAdjacentElement('beforebegin',button);
      copyButton(button,code.textContent.trim(),'コピーしました','copy_example');
    }
  }
  document.addEventListener('click',event => {
    const link = event.target.closest('a[href]');
    if (!link || link.origin !== location.origin || !window.gtag) return;
    const area = link.closest('.topic-strip,.hub-list,.article-related,.article-body,.roi-summary,.recent,.front-trials,.lab,.lead-test,.comparison');
    if (area) window.gtag('event','reading_path',{placement:area.classList[0],destination:link.pathname});
  });
})();
