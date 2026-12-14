// 全件手作業の案件は従来どおり。残りは人の入力・照合・修正を含む。
function estimateAI({count, before, after, manual, hourly, monthly, initial}) {
  if (![count,before,after,manual,hourly,monthly,initial].every(n => Number.isFinite(n) && n >= 0)
      || !Number.isInteger(count) || manual > 100 || hourly === 0) return null;
  const perItem = (before - after) * (100 - manual) * hourly / 6000;
  const minutes = count * (before - after) * (100 - manual) / 100;
  const net = Math.round((count * perItem - monthly) * 100) / 100;
  return {minutes, net, months: net > 0 ? initial / net : null,
          threshold: perItem > 0 ? Math.ceil(monthly / perItem - 1e-10) : null};
}

if (typeof module !== 'undefined') module.exports = estimateAI;
if (typeof document !== 'undefined') {
  const form = document.querySelector('#roi-form');
  const fields = [...form.querySelectorAll('input')];
  const label = (id, value) => {document.getElementById(id).textContent = value;};
  const format = n => n.toLocaleString('ja-JP',{maximumFractionDigits:2});
  const refresh = () => {
    const result = estimateAI(Object.fromEntries(fields.map(el => [el.id,el.valueAsNumber])));
    const valid = result && fields.every(el => el.validity.valid);
    document.querySelector('#estimate').hidden = !valid;
    document.querySelector('#invalid').hidden = !!valid;
    if (!valid) return;
    const {minutes, net, months, threshold} = result;
    label('saved', format(minutes / 60) + ' 時間');
    label('net', format(net) + ' 円');
    label('months', form.querySelector('#initial').valueAsNumber === 0 ? '初期費用なし' :
      months === null ? '回収できません' : format(Math.ceil(months * 10) / 10) + ' か月');
    label('threshold', threshold === null ? '時間短縮なし' : format(threshold) + ' 件／月');
    label('advice', minutes < 0 ? '確認と修正に以前より時間がかかります。対象業務を絞ってみてください。' :
      net <= 0 ? '時間の短縮分で月額費用を上回るには、条件の見直しが必要です。' :
      '浮いた時間を他の仕事に使えた場合の目安です。実際の支出がこの金額だけ減るとは限りません。');
  };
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
    result.scrollIntoView({block:'nearest'});
  });
  refresh();
}
