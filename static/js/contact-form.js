/* 問い合わせフォーム。
 *
 * 静的サイトのためサーバー側でPOSTを受けられない。
 * 2つの経路を用意し、設定に応じて切り替える:
 *
 *   1. FORM_ENDPOINT が設定されていれば、そこへ非同期POSTする
 *      （Web3Forms / Formspree などのフォームサービスを想定）
 *   2. 未設定なら送信できないことを表示する
 */
(function () {
  "use strict";
  var cfg = window.AIONI_FORM;
  var form = document.getElementById("inquiry-form");
  if (!cfg || !form) return;

  var status = document.getElementById("form-status");

  var loadTs = Date.now();
  var bhvCount = 0;
  function bumpBhv() { bhvCount++; }
  ["keydown", "input", "pointerdown", "focusin"].forEach(function (ev) {
    document.addEventListener(ev, bumpBhv, { passive: true, capture: true });
  });

  var DISPOSABLE_DOMAINS = [
    "mailinator.com", "guerrillamail.com", "tempmail.com", "10minutemail.com",
    "yopmail.com", "trashmail.com", "sharklasers.com", "getnada.com"
  ];
  var SALES_RULES = [
    [3, ["突然のご連絡", "突然のご案内", "突然のメール", "突然のご一報", "急な連絡", "営業代行",
         "テレアポ", "アポイント", "商談化", "リード獲得", "送客", "業務提携", "協業",
         "パートナー募集", "外注先", "リソース補完", "人材のご紹介", "新規開拓", "成果報酬",
         "お力添えできる", "電気料金", "電力会社", "コスト削減", "削減サポート",
         "無料ウェビナー", "Zoomセミナー", "プロ人材", "即戦力", "採用支援", "記事作成代行",
         "SNS運用代行", "MEO対策", "LLMO", "M&A", "事業承継", "資産承継", "老後対策",
         "年金受給額", "不動産投資", "節税対策", "フォームから失礼", "お問合せフォームより",
         "お問い合わせフォームより", "HPを拝見し", "貴社サイトを拝見"]],
    [2, ["ご担当者様", "担当者 様", "担当者様", "代表者様", "責任者様", "弊社は", "弊社では",
         "実績がございます", "情報交換", "お忙しいところ", "一度お打ち合わせ", "オンライン面談",
         "ご興味をお持ち", "ご案内させていただ", "お役に立て", "配信不要", "不要でしたら",
         "ウェビナー", "ご説明できれば", "ご興味がございましたら", "ご連絡頂けますと",
         "ご連絡いただけますと", "稼働が可能", "対応できる人材", "支援可能領域",
         "オンラインでお話し", "削減できる余地", "見直すだけで"]],
    [1, ["初期費用", "格安", "低単価", "即日", "実績多数", "30分", "15分", "貴社"]]
  ];
  var SALES_URLS = [
    "canva.link", "canva.site", "notion.site", "x.gd", "bit.ly", "lin.ee",
    "coconala.com", "prairie.cards", "peraichi.com", "studio.site", "framer.website",
    "calendar.app.google", "timerex.net", "youcanbook.me", "spirinc.com", "lstep.app",
    "utage-system.com", "my.canva", "meetings.hubspot.com", "meetings-na2.hubspot.com",
    "info-page.jp", "calendly.com", "jicoo.com", "form.run"
  ];

  function scoreSalesSpam(company, site, message) {
    var text = (message || "") + "\n" + (company || "") + "\n" + (site || "");
    var lower = text.toLowerCase();
    var total = 0;
    for (var r = 0; r < SALES_RULES.length; r++) {
      var w = SALES_RULES[r][0], words = SALES_RULES[r][1];
      for (var i = 0; i < words.length; i++) {
        if (text.indexOf(words[i]) !== -1) total += w;
      }
    }
    for (var u = 0; u < SALES_URLS.length; u++) {
      if (lower.indexOf(SALES_URLS[u]) !== -1) total += 3;
    }
    var m = text.match(/https?:\/\//gi);
    if (m && m.length >= 2) total += 2;
    if (!company && (message || "").length > 300) total += 2;
    return total;
  }


  function val(name) {
    var el = form.elements[name];
    return el ? el.value.trim() : "";
  }

  function buildBody() {
    var lines = [
      cfg.labels.kind + "：" + val("kind"),
      "",
      cfg.labels.company + "：" + val("company"),
      cfg.labels.name + "：" + val("name"),
      cfg.labels.email + "：" + val("email"),
      cfg.labels.tel + "：" + (val("tel") || "-"),
      cfg.labels.site + "：" + (val("site") || "-"),
      "",
      cfg.labels.message + "：",
      val("message"),
      "",
      "――――――――――",
      cfg.labels.sent_from,
    ];
    // 記事末バナー経由なら、どのバナー・どの記事から来たかを本文末に残す。
    // 受け取る側が「どの記事が相談を生んだか」を見られるようにするため。
    if (cfg.service) {
      lines.push("流入：記事末バナー（" + cfg.service + "）"
                 + (cfg.utm_content ? " / " + cfg.utm_content : ""));
    }
    return lines.join("\n");
  }

  function setStatus(msg, kind) {
    status.textContent = msg;
    status.className = "form-status" + (kind ? " is-" + kind : "");
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();

    // ブラウザ標準のバリデーションを使う
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    var send = form.querySelector('button[type="submit"]');
    if (send.disabled) return;
    if (val("hp")) {
      setStatus(cfg.strings.failed, "error");
      return;
    }
    var subject = "[AIの鬼] " + val("kind");
    var body = buildBody();

    // --- 経路1: 受信プログラムへ直接POST ---
    if (cfg.endpoint) {
      send.disabled = true;
      setStatus(cfg.strings.sending, "sending");
      // 共通GAS（コンテンツ部）の仕様に合わせる。
      // site でメディアを判別し、type で申込種別を決める。
      // origin は送信元チェックに使われる。
      var payload = {
        site: cfg.site_key || "aioni",
        type: "consult",
        // 受信側(GAS)の許可リストは正規のURLで登録されている。
        // HTTPS証明書の発行前はサイトが http で動くため location.origin を
        // そのまま送ると弾かれる。正規のURLを送る。
        // この値はもともとクライアントが自由に送れるもので、
        // 認証ではなく送信元の目印として使われている。
        origin: cfg.site_origin || location.origin,
        kind: val("kind"),
        company: val("company"),
        name: val("name"),
        email: val("email"),
        tel: val("tel"),
        url: val("site"),
        message: val("message") + "\n\n【ご用件】" + val("kind"),
        fax: val("hp"),        // ハニーポット（GAS側の想定フィールド名）
        // FormSubmit 互換（エンドポイントを戻した場合に備える）
        _subject: subject,
        _captcha: "false",
        _template: "table"
      };

      // Google Apps Script はCORSプリフライトに応答しないため、
      // Content-Type を text/plain にして「単純リクエスト」として送る。
      // これによりプリフライトが発生せず、追加設定なしで送信できる。
      var isGas = cfg.endpoint.indexOf("script.google.com") !== -1;
      var opts = isGas
        ? { method: "POST", body: JSON.stringify(payload),
            headers: { "Content-Type": "text/plain;charset=utf-8" } }
        : { method: "POST", body: JSON.stringify(payload),
            headers: { "Content-Type": "application/json", Accept: "application/json" } };

      fetch(cfg.endpoint, opts)
        .then(function (r) {
          if (!r.ok) throw new Error("Submission failed");
          return r.json();
        })
        .then(function (j) {
          // FormSubmit は success を文字列で返すため両方を見る
          // GASは {ok:true}、FormSubmitは {success:"true"} を返す
          var ok = j.ok === true || j.success === true || j.success === "true";
          if (ok) {
            form.reset();
            setStatus(cfg.strings.sent, "ok");
          } else {
            // GASはエラー理由を返すので、そのまま見せた方が親切
            setStatus(j.error || cfg.strings.failed, "error");
          }
        })
        .catch(function () { setStatus(cfg.strings.failed, "error"); })
        .finally(function () { send.disabled = false; });
      return;
    }

    // 送信先が未設定の場合はフォームを使えないことを明示する。
    // メールアドレスをHTMLに埋め込むとスパム収集ボットに拾われるため、
    // mailto へのフォールバックは行わない。
    setStatus(cfg.strings.failed, "error");
  });

  // URLの ?kind= で用件を初期選択する（各所のCTAから遷移する用）
  form.querySelector('button[type="submit"]').disabled = false;
  var want = new URLSearchParams(location.search).get("kind");
  if (want) {
    var sel = form.elements["kind"];
    if (sel) {
      for (var i = 0; i < sel.options.length; i++) {
        if (sel.options[i].value === want) { sel.selectedIndex = i; break; }
      }
    }
  }
})();
