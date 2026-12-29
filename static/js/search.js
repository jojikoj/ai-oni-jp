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
  const filler=new Set('それ その どの どんな どこ どう ため もの よう ある ます あり ませ です でき できる する たい いる から まで について なら ください ほしい 結局 教え 教えて 知り 調べ 知りたい わかる それぞれ'.split(' '));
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
      if (suggest && item.topic) {
        const subject=normal(item.topic);
        score+=matched.filter(t=>subject.includes(t)).length*3;
      }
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
  // 会話の前置きや教材の形は加点に使い、仕事の名前や品番は省略しない。
  const context = new Set(('ai 生成 実際 具体 仕事 作業 会社 自社 小さな 日本語 手元 自分 実例 検証 記録 記事 '+
    'サイト 事例 大丈夫 教材 練習 架空 回答 回答例 正解 解答 質問 問題 例題 答え 方法 無料 ツール 体験 仕方').split(' '));
  function related(rows,text,tokens,labels) {
    // 短い語や AND 検索で該当がない条件を黙って緩めない。
    if (tokens.length<3 || text.length<13) return [];
    // 混ぜ書きの業務名（見積もり、値上げ等）も見出しや用語集で確認する。
    const must=tokens.filter(t=>!context.has(t) && (labels.has(t) ||
      /^[\p{Script=Han}\p{Script=Katakana}ーa-z0-9]+$/u.test(t)));
    if (must.length<2) return [];
    const out=[];
    for (const item of rows) {
      const fields=index(item);
      const place=t=>fields.findIndex(s=>s.includes(t));
      const core=must.map(place);
      if (core.includes(-1) || core.filter(i=>i<3).length<Math.ceil(must.length/2)) continue;
      const matches=tokens.filter(t=>place(t)>=0);
      const points=t=>[12,7,5,1][place(t)] || 0;
      const subject=normal(item.topic);
      const score=must.reduce((s,t)=>s+points(t)+(subject.includes(t)?5:0),0)
        +matches.reduce((s,t)=>s+points(t)/4,0);
      const words=[...must,...matches.filter(t=>!must.includes(t))].slice(0,8);
      out.push({item, score, words, preview:item.d, suggest:true});
    }
    return out.sort((a,b)=>b.score-a.score);
  }
  // 見出しの「重複」を「同じものを二回」と質問する場合など。
  // 具体的な用語は照合し、仕事と状況のどちらか一方では候補を出さない。
  // 相談の前置きは、業務と状況の両方がそろったときに限って補う。
  // 担当者、時期、判断の段階など。分野名や具体的な品番は残す。
  const requestWords=new Set(('不安 心配 資料 相談 やり方 通常 普通 連絡 取引先 相手 自分 自社 会社 業務 関連 '+
    '実務 実際 リアル 本当 実話 紹介 案内 工夫 方法 判断 作業 自動 活用 導入 段階 経過 結果 正常 正確 精度 条件 対応 別々 途中 '+
    '社員 担当 担当者 同僚 スタッフ 案件 人間 翌日 明日 今日 昨日 毎回 日々 計算 手順 仕組み 原因 対策 確認 チェック 具体例 事例 '+
    'チェック表 管理表 対象 場合 一部 全部 自動化 複数 一緒').split(' '));
  function bySubject(rows,text,tokens) {
    if (text.length<9 || !/[ぁ-ん]/.test(text)) return [];
    const nouns=tokens.filter(t=>!context.has(t) && /^[\p{Script=Han}\p{Script=Katakana}ー]+$/u.test(t));
    const matches=[];
    for (const item of rows) {
      if (!item.context) continue;
      const [label,...groups]=item.context;
      const clues=groups.map(s=>s.split(' ').filter(k=>text.includes(k)));
      if (clues.some(group=>!group.length)) continue;
      const words=[...new Set(clues.flat())];
      const fields=index(item);
      // 「毎日動いた」が「毎日動」と切られても、「毎日」と「動い」で補える。
      // 「自動車」の一部が「自動」で一致しただけでは対象にしない。
      const covers=t=>words.some(w=>w.includes(t) ||
        words.some(x=>w!==x && (w+x).includes(t) && text.includes(w+x)));
      const phrases=normal(item.phrases);
      const missing=t=>!covers(t) && !fields.some(f=>f.includes(t)) && !phrases.includes(t);
      // 「もう一回見る」のように数と動詞が同じ語にまとめられる場合にも対応する。
      const prefatory = t=>requestWords.has(t) || /^一(回|度)(見|読|探|聞)?$/.test(t);
      if (nouns.some(t=>missing(t) && !(item.guide && prefatory(t)))) continue;
      matches.push({item,preview:item.d,words,concept:label,suggest:true,score:groups.length*5+words.length});
    }
    return matches.sort((a,b)=>b.score-a.score);
  }
  function search(rows,query) {
    const raw=normal(query).trim();
    const words=[...new Set(raw.split(/\s+/).filter(Boolean))];
    if (!words.length) return [];
    const direct=find(rows,words,false);
    // 質問をそのまま引用した本文だけが一致する場合は、題名や概要に主題のある記事も先に示す。
    if (direct.length && (raw.length<20 || direct.some(h=>h.score>1))) return direct;
    const sentence=raw.replace(/([。!?])\s+(?=[^\s])/g,'$1');
    if (/\s/.test(sentence)) return direct;
    const tokens=parts(sentence);
    const labels=new Set(rows.flatMap(item=>normal(item.terms).split(/\s+/)));
    // 「開けません」のように細かく分割された表現は、編集済みの用語も使って補う。
    for (const label of labels) {
      if (label.length<3 || !/[ぁ-ん]/.test(label) || !sentence.includes(label) || tokens.includes(label)) continue;
      if (tokens.filter(t=>label.includes(t)).length<2) tokens.push(label);
    }
    if (!tokens.length || typeof Intl.Segmenter!=='function') return direct;
    const codes=sentence.match(/[a-z0-9]+(?:[-._][a-z0-9]+)*/g)||[];
    // 質問中の回数や問題数も、具体的な条件として残す。
    const quantities=sentence.match(/(?:毎?[年月週日])?\d+(?:つ|件|問|回|円|万円|本|日間)/g)||[];
    for (const term of quantities) if (!tokens.includes(term)) tokens.push(term);
    const required=codes.filter(t=>t!=='ai' && (t.length>1 || !/^\d$/.test(t)));
    const pool=rows.filter(item=>[...required,...quantities].every(code=>index(item).some(f=>f.includes(code))) &&
      !direct.some(hit=>hit.item===item));
    let choices=find(pool,tokens,true);
    const byTopic=bySubject(pool,sentence,tokens);
    if (!choices.length) choices=byTopic;
    else if (byTopic.length) {
      // 本文に同じ単語のある記事が増えても、目的に合う言い換え候補を落とさない。
      // 題名だけで主な語に答えられるページを残し、単語の一部が本文にあるだけのものは後にする。
      const topics=new Set(byTopic.map(row=>row.item));
      const found=new Set(choices.map(row=>row.item));
      const directTopic=row=>{
        if (topics.has(row.item)) return true;
        const main=row.words.filter(t=>!context.has(t));
        return main.length>=2 && main.every(t=>index(row.item)[0].includes(t));
      };
      choices=[
        ...choices.filter(directTopic).map(row=>byTopic.find(t=>t.item===row.item) || row),
        ...byTopic.filter(row=>!found.has(row.item)),
        ...choices.filter(row=>!directTopic(row))
      ];
    }
    if (!choices.length) choices=related(pool,sentence,tokens,labels);
    if (!choices.length) return direct;
    return choices.concat(direct.map(h=>({...h,quoted:true})));
  }
  // 完全に該当なしの場合。絞り込みを解除した結果は、読者が選ぶまで出さない。
  function simpler(rows,query) {
    const text=normal(query).trim();
    const tokens=[...new Set([...text.split(/\s+/),...parts(text)])];
    const tags=new Set(rows.flatMap(item=>normal(item.terms).split(/\s+/)));
    const words=tokens.filter(s=>s!==text && s.length>=2 && s.length<=18 && !context.has(s)
      && /[\p{Script=Han}\p{Script=Katakana}]/u.test(s)
      && !/[\p{Punctuation}\p{Symbol}]/u.test(s) && (tags.has(s) || (s.length>2 && rows.some(item=>index(item)[0].includes(s)))));
    return words.filter(s=>!words.some(w=>w!==s && w.includes(s))).slice(0,4);
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { search, simpler };
  if (typeof document === 'undefined') return;
  const page = document.querySelector('[data-index]');
  if (!page) return;
  const input = page.querySelector('#q');
  const list = page.querySelector('#search-results');
  const info = page.querySelector('#search-status');
  const refinements = page.querySelector('#search-retry');
  const directory = page.querySelector('#work-questions');
  const point = page.querySelector('#search-point');
  // 編集済みの質問に合うときだけ、同じ回答と記事の該当箇所を検索結果の上に置く。
  // 引用文や単語の一致しかない場合は、記事一覧の検索結果だけを表示する。
  function highlightGuide(found) {
    if (!point || !directory || !found?.concept || !found.item.guide) return;
    const entry = document.getElementById('ask-'+found.item.guide);
    if (!entry || !directory.contains(entry)) return;
    const label = element('p','近い質問　／　AIの鬼編集部');
    label.className='wq-topic';
    const question=element('h2',entry.querySelector('summary').textContent);
    const answer=entry.querySelector('.wq-answer');
    point.replaceChildren(label,question,...Array.from(answer.children,e=>e.cloneNode(true)));
    point.hidden=false;
  }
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
    refinements.replaceChildren();
    refinements.hidden = true;
    if (point) { point.hidden=true; point.replaceChildren(); }
    if (directory) directory.hidden=!!query;
    page.classList.remove('has-results');
    if (!query) { info.textContent = '検索したい言葉を入力してください。'; return; }
    if (retry) {
      info.textContent = 'データを読み込めませんでした。接続を確認して、もう一度「検索」を押してください。';
      return;
    }
    if (!data) { info.textContent = '記事を読み込んでいます…'; return; }
    const found = search(data,query);
    page.classList.toggle('has-results',found.length>0);
    highlightGuide(found[0]);
    info.textContent = found[0]?.suggest ? '質問に関連する候補　'+found.length+'件' :
      found.length ? '「' + query + '」の検索結果　' + found.length + '件' :
      '一致する記事がありません。短い言葉に変えるか、上の検索例を試してください。';
    if ((found[0]?.suggest || !found.length) && (query.length>10 || input.scrollWidth>input.clientWidth+1)) {
      info.append(element('span',query));
    }
    if (!found.length) {
      if (directory) directory.hidden=false;
      const terms=simpler(data,query);
      if (terms.length) {
        info.firstChild.textContent='一致する記事はありません。';
        refinements.hidden=false;
        refinements.append(element('span','1語だけで探し直す'));
        for (const word of terms) {
          const button=element('button',word);
          button.type='button';
          button.addEventListener('click',()=>{
            clearTimeout(timer);
            input.value=word;
            input.focus();
            saveURL(true);
            display();
          });
          refinements.append(button);
        }
      }
    }
    for (const {item,preview,words,suggest,quoted,concept} of found) {
      const link = document.createElement('a');
      link.href = page.dataset.root + item.u;
      link.className = 'find-hit';
      const label = item.label || (item.k === 'tool' ? '無料ツール' : 'ご案内');
      link.append(element('span',label + (item.date ? '　' + item.date.replaceAll('-','.') : '')),
        marked('h2',item.t,words),marked('p',preview,words));
      if (suggest || quoted) {
        const terms=words.filter(t=>!context.has(t) && !words.some(w=>w!==t && w.includes(t)));
        const shown=terms.length>=2 ? terms : words;
        const matching=element('p',quoted ? '本文に質問文を掲載' : concept ? '近いテーマ　'+concept : '一致した言葉　'+shown.slice(0,6).map(w=>w==='ai'?'AI':w).join('・'));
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
  function saveURL(push=false) {
    const url = new URL(location.href);
    if (input.value.trim()) url.searchParams.set('q',input.value.trim());
    else url.searchParams.delete('q');
    if (url.href !== location.href) {
      if (push) history.pushState(null,'',url);
      else history.replaceState(null,'',url);
    }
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
