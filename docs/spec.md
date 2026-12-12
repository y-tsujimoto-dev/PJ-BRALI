# PJ-BRALI 仕様書（2026-12-05 時点）

BRALI宝塚（https://www.brali-takarazuka.com/ ・WordPress）の**過去記事をSNSで再投稿**し、Google AdSense の収益（PV）を伸ばすしくみ。

## 1. 目的と基本方針
- 目的：AdSense 収益の向上（PV増加）
- 費用：原則0円（Google Cloud は無料枠内で運用）
- AIによる記事の量産・自動公開はしない（Google のスパムポリシー対策）
- **過去記事の再投稿**を中心にする。今も営業している（情報が生きている）と確認できた記事だけを使う
- WordPress の記事は自動では変更しない。SNSで展開するだけ（例外：検索改善のため、オーナーが手動でタイトル・説明文を直す。`docs/seo-improvement.md`）
- 投稿前に必ず人（ユーザー）が確認する

## 2. 記事の選定
### 2-1. 候補（ph1で作成）
- WordPress のエクスポートから公開記事1,539件 → 飲食・スポットの記事に絞って575件（`data/candidates.csv`）→ 2023年以降の170件（`ph1/checklist.csv`）
- Places API で営業状況を確認 → 営業中160件（`ph1/places-result.csv`）
- サイトの更新状況を確認（`ph1/site-result.csv`）
- ユーザーが目視で○×を判定（シート「BRALI Google判定」）→ **○86件**（`post/approved.csv`）

### 2-2. 生きているかの判定ルール（`ph1/judgment-logic.md`）
- Google の営業状況が「閉業」→ ×
- 最新の口コミが1か月以内 → ○
- それ以外は、公式SNS・サイトの最近の更新、Googleマップの口コミ（2か月以内）を人が確認
- 住所・店名・業態が記事と違う、情報があいまい → 使わない

### 2-3. 投稿のたびの選び方（自動）
- `post/approved.csv` のうち、投稿済み・SKIP済みでない記事を上から選ぶ
- オープン記事・期間が決まった内容（期間限定・開催・予定・まで 等）はスキップ
- 季節の言葉（桜・かき氷・紅葉・鍋 等）がある記事は、季節が合うときだけ。合う記事を優先
- 投稿案を作る時点で Places API により営業状況を再確認し、閉業ならスキップ

## 3. 投稿の内容
| SNS | 方法 | 内容 |
|---|---|---|
| Instagram | Graph API で自動投稿 | 写真（記事から最大4枚・カルーセル。料理の写真を先頭に）＋本文 |
| Facebook | Graph API で自動投稿 | 写真1枚＋本文＋記事リンク |
| X | ユーザーが手動で投稿（API は有料のため） | 投稿用リンク（x.com/intent/post）を Issue で受け取る |

- Instagram・Facebook の本文の冒頭：「過去記事の再投稿になりますが、皆様のお出かけのきっかけになればと思います。」
- Instagram の本文の末尾：「▶詳しい記事はプロフィールのリンクから」「（店名）で検索してください。」「（yyyy年mm月の記事です）」
- X の冒頭：「【過去記事再投稿】」。ハッシュタグなし
- Instagram のハッシュタグは5個以内（現在4個）。Facebook はなし
- 本文は記事の冒頭の文章を使うテンプレート方式（必要になれば Gemini に切り替え）
- 効果測定のため、リンクに UTM を付ける
  - Facebook・X：`?utm_source={facebook|x}&utm_medium=social&utm_campaign=repost&utm_content={記事ID}`
  - Instagram：プロフィールのリンク `https://www.brali-takarazuka.com/ig`（WordPress の Redirection で UTM 付きのトップページに転送）

## 4. 運用の流れとしくみ（締め切りなし）
GitHub リポジトリ y-tsujimoto-dev/PJ-BRALI の Actions で自動実行する。

| # | いつ | 何が起きるか | ユーザーの作業 | ワークフロー／スクリプト |
|---|---|---|---|---|
| 1 | 投稿の3日後の17:50 JST | 投稿案の Issue「【投稿案】日付 店名」を作成 → メール（1回だけ） | Issue を確認 | `draft-post.yml` ／ `draft_post.py` |
| 2 | ユーザーが OK とコメントした直後（数十秒〜1分） | 受付の確認と X の投稿用リンクをコメント → メール。続けて Instagram・Facebook に**即時投稿**し、結果をコメント → メール。タイトルを【投稿済】に。記録を更新 | X に投稿。【投稿済】になったら Issue を閉じてよい | `on-ok.yml` ／ `handle_ok.py`・`publish_post.py`・`approved_log.py` |
| — | ユーザーが SKIP とコメントした直後 | 候補から外し、タイトルを【SKIP済】に。すぐ次の記事の投稿案を作成（1日最大5回） | 新しい投稿案を確認 | `on-skip.yml` ／ `handle_skip.py` |

- **直したいとき**：Issue 本文の「…」→「Edit」で、Instagram／Facebook／X の本文や写真の行を書き換えて保存してから OK（直した内容で投稿）
- **勝手に投稿しないための条件**（すべて満たすときだけ投稿）：Issue が開いている／タイトルが【投稿案】／本番開始後のIssue（#7以降、`post/config.json` の `min_issue`）／オーナーの OK と、それを受け付けたボットの「OKを受け付けました」のコメントがある／その記事がまだ投稿されていない（`post/posted.csv`）
- **検証**：`tests/test_publish_dryrun.py` で、投稿の判定を13のシナリオで実際に動かして確認（投稿はしない）。スクリプトを変更すると Actions「Test publish logic (dry run)」で自動実行。本番のIssueに対しては、「Publish post (ph3)」を dry_run=1 で手動実行すると、判定だけを確認できる
- **閉じたIssueでは何も動かない**：投稿・OK受付・SKIPのどれも、開いているIssueだけが対象
- 翌朝の定時投稿は廃止（GitHubの定時実行は1時間以上遅れることがあるため）。「Publish post (ph3)」は手動の予備としてだけ残す
- **OK がないあいだ**は何もしない（催促なし、新しい投稿案も作らない）
- 通知メールを増やさないため、ボットは Issue を閉じずにタイトルを書き換える
- GitHub の自動実行は数分〜十数分遅れることがある
- ワークフローは「Actions」→ ワークフロー名 →「…」→「View workflow file」からも開ける

### ファイル
| 種類 | 場所 |
|---|---|
| ワークフロー | `.github/workflows/`（上表のほか、手動の予備 `publish-post.yml`、ph1用の `places-check.yml`・`site-check.yml`、`notify-test.yml`・`notify-comment.yml`、テスト `test-publish.yml`） |
| スクリプト | `scripts/`（上表のほか、ph1用の `places_check.py`・`site_check.py`） |
| 設定 | `post/config.json`（`next`：初回の投稿日、`interval_days`：4） |
| 記録 | `post/approved.csv`（候補と結果：投稿済／SKIP・日付・Issue）、`post/posted.csv`（投稿）、`post/skipped.csv`（SKIP） |

## 5. 外部サービスと認証情報
| サービス | 用途 | 保管場所（GitHub Secrets） |
|---|---|---|
| Google Cloud（プロジェクト mapinfo-brali）Places API (New) | 営業状況・口コミ日・サイトの確認 | `GOOGLE_PLACES_API_KEY`（Places API (New) のみに制限） |
| Meta アプリ「BRALI autopost」 | Instagram・Facebook への投稿 | `META_PAGE_TOKEN`（ページ用・期限なし）、`FB_PAGE_ID`（1490357651028288）、`IG_USER_ID`（17841404210337945） |
| GitHub | 実行・記録・通知 | — |

- Google Cloud は無料トライアル中（90日または$300で終了）。トライアル後も使うなら有料アカウントへのアップグレードが必要（無料枠はそのまま）
- Places API の無料枠：Pro 月5,000回、Enterprise 月1,000回
- トークンやキーはチャットに貼らない。Secrets の更新時の本人確認は GitHub Mobile で承認

## 6. 今後の予定
- 毎月10日（初回 2027-01-10）：検索改善の月次レポート（Search Console・AdSenseを共有 → Claudeが変更案。`docs/seo-improvement.md`）。WordPress編集の完全自動化は保留
- 1〜2か月後：GA4 Data API（サービスアカウント・閲覧者権限）で再投稿ごとのアクセスを集計し、記事の選び方に反映
- 候補が少なくなったら：2022年以前の記事から追加（ph1 と同じ手順）
- 必要に応じて：Instagram ストーリーズ（リンクスタンプは手動）、リール・YouTube（動画が必要なので後回し）

## 7. 変更のルール
ロジックを変更するときは、コミット・プッシュの前に必ず再テスト（`tests/test_publish_dryrun.py`、必要に応じて本番のIssueに対する dry_run）を行い、すべて問題がないことを確かめてから更新する。詳細は `CLAUDE.md`。

## 8. 詳しい経緯
`docs/session-log-2026-12-05.md`
