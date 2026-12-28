(() => {
  'use strict';

  const RULES = {
    hours: { label: '今の検査の人手', min: 0, max: 10000, decimals: 2 },
    alerts: { label: 'AIの警告数', min: 0, max: 10000000, decimals: 0 },
    seconds: { label: '再確認の時間', min: 0, max: 3600, decimals: 2 },
    other: { label: '再確認以外の作業', min: 0, max: 600000, decimals: 2 },
    wage: { label: '労務単価', min: 0, max: 100000, decimals: 0 },
    days: { label: '稼働日数', min: 1, max: 366, decimals: 0 }
  };
  const NAMES = Object.keys(RULES);

  // 誤差を避けるため、時間はすべて100分の1秒の整数で扱う
  const PER_HOUR = 360000;
  const PER_MINUTE = 6000;
  const PER_SECOND = 100;

  const byId = (name) => document.getElementById(`recheck-${name}`);
  const setText = (name, text) => {
    byId(name).textContent = text;
  };
  const formatNumber = (value, digits = 0) =>
    value.toLocaleString('ja-JP', { maximumFractionDigits: digits });

  function readField(name) {
    const rule = RULES[name];
    const text = byId(name).value
      .normalize('NFKC')
      .replace(/[−‐–ー]/g, '-')
      .trim();

    if (text === '') {
      return { error: '数字を入れてください。' };
    }
    if (!/^-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$/.test(text)) {
      return { error: '数字だけで入れてください。' };
    }

    const value = Number(text.replace(/,/g, '')) + 0;
    if (value < rule.min) {
      return { error: `${formatNumber(rule.min)}以上の数字を入れてください。` };
    }
    if (value > rule.max) {
      return { error: `${formatNumber(rule.max)}以下の数字を入れてください。` };
    }

    const decimals = (text.split('.')[1] || '').length;
    if (decimals > rule.decimals) {
      return {
        error: rule.decimals === 0
          ? '整数で入れてください。'
          : `小数は第${rule.decimals}位までにしてください。`
      };
    }
    return { value };
  }

  function showError(name, message) {
    const error = byId(`${name}-error`);
    error.textContent = message || '';
    error.hidden = !message;
    if (message) {
      byId(name).setAttribute('aria-invalid', 'true');
    } else {
      byId(name).removeAttribute('aria-invalid');
    }
  }

  function formatTime(amount) {
    const total = Math.round(amount / PER_SECOND);
    if (total === 0) {
      return amount === 0 ? '0分' : '1秒未満';
    }
    const hours = Math.floor(total / 3600);
    const minutes = Math.floor((total % 3600) / 60);
    const seconds = total % 60;
    return [
      hours ? `${formatNumber(hours)}時間` : '',
      minutes ? `${minutes}分` : '',
      seconds ? `${seconds}秒` : ''
    ].join('');
  }

  function formatMoney(amount) {
    const yen = Math.round(amount);
    return yen === 0 ? '1円未満' : `${formatNumber(yen)}円分`;
  }

  function formatChange(amount, format) {
    if (amount === 0) {
      return '差なし';
    }
    return `${format(Math.abs(amount))}の${amount > 0 ? '減少' : '増加'}`;
  }

  function describeLimit(now, other, alerts) {
    const room = now - other;
    if (room < 0) {
      return ['境目なし', 'ほかの作業だけで今の人手を超えています。再確認を0秒にしても人手は減りません。'];
    }
    if (alerts === 0) {
      return ['境目なし', '警告が0件なので、再確認の時間はかかりません。'];
    }
    if (room === 0) {
      return ['1袋 0秒', 'ほかの作業だけで今の人手と同じです。再確認に使える時間は残っていません。'];
    }

    const note = 'これより短ければ人手は減り、長ければ増えます。';
    const limit = room / PER_SECOND / alerts;
    if (limit < 0.1) {
      return ['1袋 0.1秒未満', note];
    }
    const isExact = room % (alerts * 10) === 0;
    return [`1袋 ${isExact ? '' : '約'}${formatNumber(limit, 1)}秒`, note];
  }

  function update() {
    const root = byId('calc');
    const values = {};
    const invalid = [];

    NAMES.forEach((name) => {
      const result = readField(name);
      showError(name, result.error);
      if (result.error) {
        invalid.push(RULES[name].label);
      }
      values[name] = result.value;
    });

    if (invalid.length > 0) {
      root.dataset.state = 'error';
      ['limit', 'work', 'total', 'diff', 'daily', 'period'].forEach((name) => {
        setText(name, '—');
      });
      setText('limit-note', '入力がそろうと表示します。');
      setText('period-label', '労務費に換算（期間合計）');
      setText('status', `「${invalid.join('」「')}」を直すと計算します。`);
      return;
    }

    const now = Math.round(values.hours * PER_HOUR);
    const work = values.alerts * Math.round(values.seconds * PER_SECOND);
    const other = Math.round(values.other * PER_MINUTE);
    const total = work + other;
    const diff = now - total;
    const daily = (diff * values.wage) / PER_HOUR;
    const [limit, limitNote] = describeLimit(now, other, values.alerts);

    setText('limit', limit);
    setText('limit-note', limitNote);
    setText('work', formatTime(work));
    setText('total', formatTime(total));
    setText('diff', formatChange(diff, formatTime));
    setText('daily', formatChange(daily, formatMoney));
    setText('period-label', `労務費に換算（${formatNumber(values.days)}日）`);
    setText('period', formatChange(daily * values.days, formatMoney));

    if (diff > 0) {
      root.dataset.state = 'less';
      setText('status', `この条件なら、1日の人手は${formatTime(diff)}減ります。`);
    } else if (diff < 0) {
      root.dataset.state = 'more';
      setText('status', `この条件では、1日の人手が${formatTime(-diff)}増えます。`);
    } else {
      root.dataset.state = 'same';
      setText('status', 'この条件では、今と同じ人手がかかります。');
    }
  }

  function start() {
    if (!byId('calc')) {
      return;
    }

    NAMES.forEach((name) => {
      const input = byId(name);
      input.readOnly = false;
      input.addEventListener('input', (event) => {
        // 日本語入力の変換中は、確定するまで待つ
        if (!event.isComposing) {
          update();
        }
      });
      input.addEventListener('compositionend', update);
    });

    byId('try').addEventListener('click', () => {
      byId('seconds').value = '37';
      update();
    });

    byId('reset').addEventListener('click', () => {
      NAMES.forEach((name) => {
        byId(name).value = byId(name).defaultValue;
      });
      update();
    });

    byId('static').hidden = true;
    byId('actions').hidden = false;
    update();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();
