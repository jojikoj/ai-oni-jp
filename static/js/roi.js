// 全件手作業の案件は従来どおり。残りは人の入力・照合・修正を含む。
function estimateAI({count, before, after, manual, hourly, monthly, initial}) {
  if (![count,before,after,manual,hourly,monthly,initial].every(n => Number.isFinite(n) && n >= 0)
      || !Number.isInteger(count) || manual > 100 || hourly === 0) return null;
  const perItem = (before - after) * (100 - manual) * hourly / 6000;
  const minutes = count * (before - after) * (100 - manual) / 100;
  const raw = count * perItem - monthly;
  const net = Math.round(raw * 100) / 100;
  const cost = initial + monthly * 12;
  const annual = raw * 12 - initial;
  const perMinute = count * (100 - manual) * hourly / 6000;
  const secondsLeft = target => {
    if (perMinute <= 0) return null;
    const limit = (before - target / perMinute) * 60;
    return limit < -1e-8 ? null : Math.max(0,Math.floor(limit + 1e-8));
  };
  return {
    minutes, net, perMinute, annual:Math.round(annual*100)/100,
    roi: cost === 0 ? null : annual / cost * 100,
    months: raw > 1e-8 ? initial / raw : null,
    monthlySeconds:secondsLeft(monthly),
    yearSeconds:secondsLeft(monthly + initial / 12),
    threshold: perItem > 0 ? Math.max(0,Math.ceil(monthly / perItem - 1e-10)) : null
  };
}

if (typeof module !== 'undefined') module.exports = estimateAI;
if (typeof document !== 'undefined') {
  const form = document.querySelector('#roi-form');
  const fields = [...form.querySelectorAll('input')];
  const get = id => document.getElementById(id);
  const label = (id, value) => {get(id).textContent = value;};
  const format = n => n.toLocaleString('ja-JP',{maximumFractionDigits:2});
  const monthsText = months => get('initial').valueAsNumber === 0 ? '初期費用なし' :
    months === null ? '回収できません' : format(Math.ceil(months * 10 - 1e-10) / 10) + 'か月';
  const limitText = seconds => seconds === null ? '条件内では賄えません' :
    Math.floor(seconds/60) + '分' + seconds%60 + '秒以内';
  let exportRows = [];
  const refresh = () => {
    const values = Object.fromEntries(fields.map(el => [el.id,el.valueAsNumber]));
    const result = estimateAI(values);
    const valid = result && fields.every(el => el.validity.valid);
    get('estimate').hidden = get('compare').hidden = !valid;
    get('invalid').hidden = !!valid;
    if (!valid) { exportRows = []; return; }
    const {minutes, net, months, threshold, annual, roi, perMinute, monthlySeconds, yearSeconds} = result;
    label('saved', format(minutes / 60) + ' 時間');
    label('net', format(net) + ' 円');
    label('annual', format(annual) + ' 円');
    label('percent', roi === null ? '費用が0円のため算出せず' : format(roi) + '％');
    label('months', monthsText(months));
    label('threshold', threshold === null ? '時間短縮なし' : format(threshold) + ' 件／月');
    label('advice', minutes < 0 ? '確認と修正に以前より時間がかかります。対象業務を絞ってみてください。' :
      net <= 0 ? '時間の短縮分で月額費用を上回るには、条件の見直しが必要です。' :
      '浮いた時間を他の仕事に使えた場合の目安です。実際の支出がこの金額だけ減るとは限りません。');
    label('ceiling', perMinute === 0 ? 'AIを使う案件がないため、時間の上限は計算できません。' :
      '月額費用を賄うなら　' + limitText(monthlySeconds));
    label('year-limit', perMinute && values.initial > 0 ? '初期費用も1年で賄うなら　' + limitText(yearSeconds) : '');
    get('year-limit').hidden = !get('year-limit').textContent;
    const body = get('time-scenarios');
    body.replaceChildren();
    exportRows = [['AIの鬼　AI導入の費用対効果','https://ai-oni.jp/roi/'],
      ['月の処理件数','導入前の分／件','AI利用時の分／件','手作業の割合（％）','時間単価（円）','月額費用（円）','初期費用（円）'],
      [values.count,values.before,values.after,values.manual,values.hourly,values.monthly,values.initial],
      ['月額を賄う上限（秒）','初期費用も1年で賄う上限（秒）','月額を賄う件数'],
      [monthlySeconds ?? '算出対象外',yearSeconds ?? '算出対象外',threshold ?? '時間短縮なし'],
      [],['条件','AI利用時の分／件','月の短縮時間（分）','月の差引額（円）','回収期間','1年目の差引額（円）','1年目のROI（％）']];
    for (const extra of [0,1,3,6]) {
      const time = Math.round((values.after + extra)*10)/10;
      const row = estimateAI({...values,after:time});
      const name = extra ? extra + '分延長' : '入力値';
      const tr = document.createElement('tr');
      for (const [i,value] of [name,format(time)+'分',format(row.net)+'円',monthsText(row.months)].entries()) {
        const cell = document.createElement(i ? 'td' : 'th');
        if (!i) cell.scope = 'row';
        cell.textContent = value;
        if (i === 2 && row.net < 0) cell.className = 'negative';
        tr.append(cell);
      }
      body.append(tr);
      exportRows.push([name,time,Math.round(row.minutes*100)/100,row.net,monthsText(row.months),
        row.annual,row.roi === null ? '算出対象外' : Math.round(row.roi*100)/100]);
    }
    label('one-minute',perMinute > 0 ? '1件の確認が1分延びるごとに、月の差引額は' + format(perMinute) + '円分下がります。' :
      'AIを使う案件がないため、時間を変えても結果は同じです。');
  };
  get('save-estimate').addEventListener('click',() => {
    if (!exportRows.length) return;
    const csv = exportRows.map(row => row.map(x => '"' + String(x).replaceAll('"','""') + '"').join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url; link.download = 'ai-oni-roi.csv'; document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url),5000);
    if (window.gtag) window.gtag('event','roi_download');
  });
  form.addEventListener('input',refresh);
  let measured = false;
  const measure = () => {
    if (!measured && form.checkValidity() && window.gtag) {
      window.gtag('event','roi_calculate');
      measured = true;
    }
  };
  form.addEventListener('change',measure);
  form.addEventListener('reset',() => requestAnimationFrame(refresh));
  form.addEventListener('submit',e => {
    e.preventDefault();
    refresh();
    measure();
    const result = document.querySelector('.roi-summary');
    result.focus({preventScroll:true});
    result.scrollIntoView({block:'start'});
  });
  refresh();
}
