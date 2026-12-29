/* 実務テスト。解答はDOM上で完結させ、保存も送信もしない。 */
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
    const errors = [];
    for (const row of cases) {
      const value = answers[row.id];
      const empty = value == null || value === '';
      if (empty) missing++;
      if (!empty && value === row.answer) matched++;
      else errors.push({ row, value: empty ? '未回答' : JSON.stringify(value).slice(0, 100) });
    }
    return { matched, missing, errors, total:cases.length, extras:keys.filter(k => !allowed.has(k)).length };
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { grade };
  if (typeof document === 'undefined') return;
  function el(tag, text, css) {
    const element = document.createElement(tag);
    element.textContent = text;
    if (css) element.className = css;
    return element;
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
        const follow = el('dd','');
        const compare = el('a',row.id+'の回答例を12件見る（別タブ）');
        compare.href = 'results/#'+encodeURIComponent(row.id);
        compare.target = '_blank';
        compare.rel = 'noopener';
        follow.append(compare);
        line.append(follow);
        list.append(line);
      }
      target.append(list);
    } else {
      target.append(el('p','この例では全問一致です。次に、条件を1つ変えた例で試してみてください。'));
    }
  }
  document.querySelectorAll('[data-experiment]').forEach(section => {
    const get = sel => section.querySelector(sel);
    const input = get('textarea'), output = get('[data-score]');
    const cases = JSON.parse(get('[data-key]').textContent);
    const sample = JSON.parse(get('[data-sample]').textContent);
    const example = get('[data-example]');
    const reset = get('[data-reset]');
    const submit = get('[data-grade]');
    const key = section.dataset.experiment;
    let isSample = false;
    const setSample = () => {
      example.disabled = Boolean(input.value.trim());
      example.title = example.disabled ? '回答例に切り替えるには、先に回答を消去してください' : '';
    };
    submit.disabled = reset.disabled = false;
    setSample();
    const clearOutput = () => {
      isSample = false;
      output.hidden = true;
      output.replaceChildren();
      input.removeAttribute('aria-invalid');
      setSample();
    };
    function evaluate(isExample) {
      output.hidden = false;
      const result = (() => {
        try { return grade(input.value,cases); }
        catch (e) {
          output.classList.add('has-error');
          output.replaceChildren(el('p',e.message));
          input.setAttribute('aria-invalid','true');
          return null;
        }
      })();
      if (result) {
        input.removeAttribute('aria-invalid');
        show(result,output);
        if (isExample) output.prepend(el('strong','回答例　'+section.dataset.sampleLabel,'sample-note'));
        if (window.gtag) window.gtag('event','lab_grade',{task:key, example:isExample});
      }
      output.focus({preventScroll:true});
      if (output.getBoundingClientRect().bottom > innerHeight || output.getBoundingClientRect().top < 70) {
        output.scrollIntoView({block:'start'});
      }
    }
    input.addEventListener('input',clearOutput);
    submit.addEventListener('click',() => evaluate(isSample));
    example.addEventListener('click',() => {
      if (input.value.trim()) return;
      input.value = JSON.stringify(sample);
      isSample = true;
      setSample();
      evaluate(true);
    });
    reset.addEventListener('click',() => {
      input.value = '';
      clearOutput();
      input.focus();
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
