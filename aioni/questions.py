"""記事一覧で読める回答。検索でも同じ短文と根拠へのリンクを使う。"""
from typing import NamedTuple


class Answer(NamedTuple):
    topic: str
    page: str
    question: str
    answer: str
    action: str
    target: str


GROUPS = (
    ("数字を登録する前に", (
        Answer("order", "articles/ai-order-change-mails/",
               "「もう少し増やせますか」と来たら、注文は確定？",
               "この演習では確定しません。元の発注数40個を履歴に残し、増量の返事を待つ間は注文全体を保留にします。29通を渡した追試では、同じ相談に「40個」「保留」の両方の答えが出ました。",
               "回答が分かれたメールと、追加した1行", "articles/ai-order-change-mails/#inbox"),
        Answer("invoice", "articles/ai-invoice-duplicate-check/",
               "AIが請求書の番号を読み違えても気づける？",
               "「一致」「未登録」だけを受け取ると転記ミスを見逃します。請求書と台帳から読み取った番号と行も出してもらい、原文と照らします。追試では、英字のOと数字の0を互いに読み違えたのに、「未登録」の判定だけは正しい回がありました。",
               "2行の転記と判定を見比べる", "articles/ai-invoice-duplicate-check/#16_1"),
        Answer("price", "articles/ai-price-change-rounding/",
               "値上げ後の合計が整数なら、そのまま請求できる？",
               "1袋830円を12％値上げすると929.6円です。5袋なら合計4,648円ですが、この演習の台帳に入るのは整数の単価だけ。どの段階でどう丸めるかが未定なら、請求額の登録を待ちます。",
               "同じ注文で変わった回答を比較", "lab/results/#P03"),
        Answer("quote", "articles/jissen-mitsumori-agent/",
               "見積依頼メールの仕分けはどこまで任せられる？",
               "材料を読み取り、返信案を作るまでをAIに任せました。受注の可否は設備の条件と照らして判断。架空の見積依頼10通で下書き7通、判断を人に戻したのが3通です。発注との分類や送信は試していません。",
               "記号のどこで取り違えたかを読む", "articles/jissen-mitsumori-agent/#_3"),
    )),
    ("会議と毎日の仕事", (
        Answer("meeting", "articles/ai-meeting-decisions/",
               "議事録で、提案を決定事項と取り違えないためには？",
               "「何を承認したか」を一つずつ書きます。例では、2店舗の試験は承認済みでも全店採用は来月の判断です。議題を分け、対象と決定の根拠になった発言を残します。",
               "次の会議で使える記入例", "articles/ai-meeting-decisions/#_3"),
        Answer("handoff", "articles/toe-handoff-board/",
               "AIとの作業を翌日、別の人に引き継ぐには？",
               "完了した範囲、作業に使ったファイル、次の担当者が確かめることを書きます。写真の差し替えなら、どの版の何ページか、誰の承認が出るまで印刷を待つかも残します。",
               "引き継ぎメモのひな形と記入例", "articles/toe-handoff-board/#handoff-test"),
        Answer("log", "pilot/",
               "毎日の自動処理が本当に動いたか、何を残せばいい？",
               "予定した1回を1行にして、開始、完了、受け手の確認を別々に残します。記入例の5回では4回が完了しましたが、受け手が結果を確かめたのは3回でした。",
               "記入例と100回分のExcel", "pilot/#run-log"),
        Answer("failure", "articles/ai-failure-cases-own/",
               "AIで事務を自動化して、実際にどこで失敗した？",
               "運営元の株式会社TOEでは、決裁をメール1通で済むようにしても利用は0通でした。記事を一括で処理したときは、553件中414件が失敗。12件それぞれの原因と、改善を確認できた範囲を記録しています。",
               "当社で起きた12件の一覧", "articles/ai-failure-cases-own/#12"),
    )),
    ("現場と集客の確認", (
        Answer("stock", "articles/hermes-stock-check/",
               "AIが在庫は9束と答えたら、補充を決めていい？",
               "棚の12束から取り置き3束を引いた計算が正しくても、在庫表が昨日のままでは今日の仕入れは決められません。対象日と元の表の更新日、空欄がゼロか未集計かを確かめます。",
               "同じ9束でも判断が違う例", "articles/hermes-stock-check/#23"),
        Answer("factory", "articles/ai-inspection-recheck-time/",
               "AIで外観検査を始めると、人の手間はどれだけ残る？",
               "試算例では1日1,098袋の再確認に、点検などの45分を加えます。導入前の延べ12時間と比べると、1袋30秒なら2時間6分減り、37秒なら2分6秒増えます。",
               "自社の件数で境目を計算", "articles/ai-inspection-recheck-time/#recheck-calc"),
        Answer("marketing", "articles/ad-results-per-cost-not-timing/",
               "AIで広告を作ると、成約後に残る金額は増える？",
               "試算例では、粗利から広告費とAI料金を引くとAIを使った週のほうが9,000円多く残ります。制作と確認の時間も1時間3,000円で換算して引くと、逆に6,000円少なくなります。",
               "成約と手直し時間で2期間を比較", "articles/ad-results-per-cost-not-timing/#campaign"),
        Answer("social", "articles/sns-crosspost-only-one-published/",
               "SNSに一斉投稿したのに、一部しか載らないときは？",
               "各SNSの公開ページを開き、確認した時刻と投稿先ごとの結果を残します。管理画面で投稿済みでも公開されなかった例がありました。再投稿前には反映待ちの可能性も確かめます。",
               "媒体ごとに公開状況を記録する例", "articles/sns-crosspost-only-one-published/#by-channel"),
    )),
    ("導入と調べ方", (
        Answer("roi", "roi/",
               "人が確認する時間を入れても、AIの費用を回収できる？",
               "人だけでかかる時間から、AIへの入力、手直し、確認の時間を引きます。短縮できた時間を時給で金額に直し、月額費用を賄える件数と、1件の確認に使える時間を試算します。",
               "人の手間を含めて試算", "roi/#roi-form"),
        Answer("practice", "lab/",
               "AIへの頼み方を変えて、答えの違いを試したい",
               "同じ問題を別の会話で試し、答えが変わった行から見比べます。価格改定では単価の入力ルールがある回とない回を比較できます。紙の演習12問と解説も配布しています。",
               "演習用のPDFと2つの回答の採点画面", "lab/#paper"),
        Answer("check", "check/",
               "AI検索で自社の正しいページが紹介されている？",
               "社名あり、具体的な困りごと、広い質問の3通りで試します。会社名が出たか、リンクが付いたか、そこから目的の本文まで読めたかを順に確認します。",
               "3つの質問でリンクを確認", "check/#link-check"),
        Answer("moved", "faq/#faq-missing",
               "前に読んだ記事が見つからない。移転先はどこ？",
               "以前のAIの鬼のURLがあれば、今も読める同じ記事があるか確認できます。移転を確認した記事と、テーマが近いだけの別の記事を分けています。",
               "古いURLで探す", "faq/#faq-missing"),
    )),
)
CARDS = {q.page: q for _, questions in GROUPS for q in questions}
