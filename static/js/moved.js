/* 入力したURLは連絡先にも移転先にも使わない。リンク先はビルド時に確かめたサイト内の表から選ぶ。 */
(function () {
  'use strict';
  const routes = {
    '': ['/','現在のトップページ'], 'articles':['/articles/','記事一覧'],
    'jissen':['/jissen/','AI実践室'], 'shippai':['/shippai/','失敗の鬼'],
    'naka':['/naka/','中の鬼'], 'check':['/check/','AI検索チェック'],
    'faq':['/faq/','よくある質問']
  };
  function lookup(input, data) {
    const value=String(input || '').trim();
    if (!value) return {kind:'empty',text:'以前の記事のURLを入れてください。'};
    // 旧サイト以外のURL、認証情報、エンコードされたパスや相対移動は受け取らない。
    const match=/^(?:https?:\/\/)?(?:www\.)?ai-oni\.com(?:\/([a-z0-9_-]+)(?:\/([a-z0-9_-]+))?)?\/?(?:[?#]\S*)?$/i.exec(value);
    const invalid={kind:'invalid',text:'以前の「AIの鬼」の記事URLを確認してください。記事名やキーワードはサイト内検索で探せます。'};
    if (!match || value.length>2048) return invalid;
    const group=match[1] || '', key=match[2] || '';
    if (!key && Object.hasOwn(routes,group)) {
      const [path,title]=routes[group];
      return {kind:'guide',title,path,text:'現在の案内ページです。以前と掲載内容が異なる場合があります。'};
    }
    if (group!=='articles' || !key) return invalid;
    if (Object.hasOwn(data.exact,key)) {
      return {...data.exact[key],kind:'moved',text:'同じ記事の現行版です。移転後に題名や本文が変わっている場合があります。'};
    }
    if (Object.hasOwn(data.related,key)) {
      const found=data.guides[data.related[key]];
      return {...found,kind:'related',text:'元の記事は掲載していません。次の資料は別の内容です。'+found.description};
    }
    return {kind:'missing',text:'一覧にないURLです。入力を確かめるか、記事名の一部で探してください。'};
  }
  if (typeof module!=='undefined' && module.exports) module.exports={lookup};
  if (typeof document==='undefined') return;
  const by=id=>document.getElementById(id);
  const root=by('moved');
  if (!root) return;
  const names={empty:'URLを入力',invalid:'読み取れませんでした',moved:'移転した記事が見つかりました',guide:'現在のページ',related:'同じ作業に役立つ別の資料',missing:'移転先を確認できません'};
  const input=by('previous-url'),link=by('move-link'),box=root.querySelector('.move-match');
  const data=JSON.parse(by('move-data').textContent);
  let custom=false;
  function resetResult() {
    box.hidden=true;
    box.removeAttribute('data-state');
    input.removeAttribute('aria-invalid');
    by('move-state').textContent='';
    by('move-details').textContent='';
    link.removeAttribute('href');
    link.textContent='';
  }
  function run() {
    const r=lookup(input.value,data);
    const hasError=['invalid','empty'].includes(r.kind);
    input.setAttribute('aria-invalid',String(hasError));
    box.dataset.state=r.kind;
    by('move-state').textContent=names[r.kind];
    by('move-details').textContent=r.text;
    link.href=r.path || '/search/';
    link.textContent=(r.title || '記事名やキーワードで探す')+' →';
    box.hidden=false;
    if (document.activeElement===input && !hasError) input.blur();
    requestAnimationFrame(()=>{
      if (!box.hidden && box.getBoundingClientRect().bottom>window.innerHeight) {
        box.scrollIntoView({block:'nearest',behavior:'instant'});
      }
    });
  }
  input.addEventListener('input',()=>{custom=true;resetResult();});
  input.addEventListener('keydown',e=>{
    if(e.key==='Enter' && !e.isComposing){e.preventDefault();run();}
  });
  by('move-find').addEventListener('click',run);
  by('move-clear').addEventListener('click',()=>{input.value='';custom=false;resetResult();input.focus();});
  root.querySelectorAll('[data-move-sample]').forEach(b=>b.addEventListener('click',()=>{
    if(custom && input.value.trim() && !window.confirm('入力したURLを例に置き換えますか？'))return;
    custom=false;
    input.value='https://ai-oni.com/articles/'+b.dataset.moveSample+'/';
    run();
  }));
  function clearPage() {
    input.value='';custom=false;resetResult();
  }
  window.addEventListener('pagehide',clearPage);
  window.addEventListener('pageshow',e=>{
    // 戻る操作でブラウザが入力欄だけを復元し、古いURLが結果欄と食い違うのを避ける。
    if (e.persisted || performance.getEntriesByType('navigation')[0]?.type==='back_forward') {
      clearPage();
      setTimeout(()=>{if (!custom && box.hidden) clearPage();},0);
    }
  });
  root.querySelector('[data-moved-ui]').hidden=false;
})();
