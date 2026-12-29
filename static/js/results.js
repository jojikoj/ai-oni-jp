/* 実測結果はHTMLに収録。絞り込み語と選択状態は送信せず、共有URLには問題番号のみを使う。 */
(() => {
  'use strict';
  const normalize = value => String(value).normalize('NFKC').toLowerCase().replace(/[,\s、。，｜|]/gu, '');
  const matches = (entry, query, topic, onlySplit) =>
    (!topic || entry.work === topic) && (!onlySplit || entry.miss > 0) &&
    query.trim().split(/\s+/u).every(word => entry.text.includes(normalize(word)));
  if (typeof module !== 'undefined' && module.exports) module.exports = { normalize, matches };
  if (typeof document === 'undefined') return;
  const root = document.querySelector('.comparison');
  if (!root) return;
  const $ = id => document.getElementById(id);
  const all = (selector, start = root) => Array.from(start.querySelectorAll(selector));
  const query = $('find-item'), topic = $('pick-topic'), split = $('split-cases');
  const narrow = matchMedia('(max-width: 840px)');
  const chooser = $('questions');
  const list = root.querySelector('.case-list');
  const links = all('a[data-select]');
  const choices = all('a[data-select]', list).map(link => {
    const id = link.dataset.select, sheet = $(id);
    const text = [id, link.textContent,
      ...all('h2,.compare-input,.case-note,.answer-grid td',sheet).map(el=>el.textContent)
    ].join(' ');
    return {link, id, sheet, work:link.dataset.work, miss:Number(link.dataset.miss), text:normalize(text)};
  });
  const lookup = id => choices.find(entry => entry.id === id);
  const hashChoice = () => lookup(location.hash.slice(1).toUpperCase());
  const canonical = document.querySelector('link[rel="canonical"]').href;
  const report = $('found-count'), blank = $('compare-blank');
  let active = hashChoice() || choices[0];
  let filtered = choices;
  function mark(entry, bringIntoView) {
    active = entry;
    for (const item of choices) item.sheet.hidden = item !== entry;
    for (const link of links) {
      if (link.dataset.select === entry?.id) link.setAttribute('aria-current','true');
      else link.removeAttribute('aria-current');
    }
    blank.hidden = !!entry;
    if (!entry) return;
    if (chooser.open && bringIntoView) {
      const pos = entry.link.getBoundingClientRect(), box = list.getBoundingClientRect();
      if (pos.top < box.top || pos.bottom > box.bottom) list.scrollTop += pos.top-box.top-3;
    }
    const index = filtered.indexOf(entry);
    all('button[data-go]',entry.sheet).forEach(b => {
      const next = filtered[index+Number(b.dataset.go)];
      b.disabled = !next;
      b.setAttribute('aria-label',b.textContent + (next ? '　'+next.id : ''));
    });
  }
  function clearFilters() {
    query.value = ''; topic.value = ''; split.checked = false;
    list.scrollTop = 0;
  }
  function address(entry, push) {
    const url = new URL(location.href);
    url.hash = entry ? entry.id : '';
    if (location.href === url.href) return;
    try {
      history[push?'pushState':'replaceState'](null,'',url);
    } catch (error) {
      // WebKitなどで履歴の連続更新に制限がかかっても、表示と個別リンクは維持する。
      if (error.name !== 'SecurityError') throw error;
    }
  }
  function filter(updateLink) {
    filtered = choices.filter(q=>matches(q,query.value,topic.value,split.checked));
    choices.forEach(entry=>entry.link.hidden = !filtered.includes(entry));
    $('no-choice').hidden = !!filtered.length;
    report.textContent = filtered.length+'問を表示';
    const entry = filtered.includes(active) ? active : filtered[0];
    mark(entry,true);
    if (updateLink) address(entry,false);
  }
  function choose(entry, push, focus) {
    if (!entry) return;
    if (!filtered.includes(entry)) {clearFilters();filter(false);}
    if (narrow.matches) chooser.open = false;
    else chooser.open = true;
    mark(entry,true);
    if (push) address(entry,true);
    if (focus) {
      entry.sheet.focus({preventScroll:true});
      const top = entry.sheet.getBoundingClientRect().top;
      if (narrow.matches || top < 78 || top > innerHeight*.45)
        entry.sheet.scrollIntoView({block:'start',behavior:'instant'});
    }
  }
  function adjust() {
    chooser.open = !narrow.matches;
    if (chooser.open && active) mark(active,true);
  }
  function restore() {
    const entry = hashChoice();
    if (entry) choose(entry,false,false);
    else if (location.hash==='#questions') chooser.open = true;
    else if (!location.hash) {
      clearFilters();filter(false);choose(choices[0],false,false);
    }
  }
  function reset() { clearFilters();filter(true);query.focus({preventScroll:true}); }
  root.addEventListener('click',async ev=>{
    const pick = ev.target.closest('a[data-select]');
    if (pick && !ev.altKey && !ev.ctrlKey && !ev.metaKey && !ev.shiftKey && !ev.button) {
      ev.preventDefault();
      choose(lookup(pick.dataset.select),true,true);
      return;
    }
    if (ev.target.closest('.back-question')) {
      ev.preventDefault();chooser.open = true;chooser.scrollIntoView({block:'start'});
      query.focus({preventScroll:true});return;
    }
    const step = ev.target.closest('button[data-go]');
    if (step) choose(filtered[filtered.indexOf(active)+Number(step.dataset.go)],true,true);
    const copy = ev.target.closest('[data-copy-id]');
    if (copy && active) {
      const link = canonical+'#'+active.id;
      const original = copy.textContent;
      if (copy.dataset.busy) return;
      copy.dataset.busy = 'yes';
      try {
        await navigator.clipboard.writeText(link);
        copy.textContent='コピーしました';
        setTimeout(()=>{copy.textContent=original;delete copy.dataset.busy;},2300);
      } catch {
        delete copy.dataset.busy;
        window.prompt('この問題のURLをコピーしてください',link);
      }
    }
  });
  for (const e of [query,topic,split]) e.addEventListener('input',()=>{list.scrollTop=0;filter(true);});
  query.addEventListener('keydown',ev=>{
    if (ev.key==='Enter' && !ev.isComposing && filtered.length) {
      ev.preventDefault();choose(filtered[0],true,true);
    }
  });
  $('reset-find').addEventListener('click',reset);
  $('view-all').addEventListener('click',()=>{chooser.open=true;reset();chooser.scrollIntoView();});
  narrow.addEventListener?.('change',adjust);
  window.addEventListener('popstate',restore);
  window.addEventListener('hashchange',restore);
  if (navigator.clipboard) all('[data-copy-id]').forEach(el=>el.hidden=false);
  adjust();filter(false);restore();
  all('[data-enhance]').forEach(el=>el.removeAttribute('data-enhance'));
  root.classList.add('ready');
})();
