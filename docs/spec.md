# PJ-BRALI 仕様書（2026-12-05 時点）

BRALI宝塚（https://www.brali-takarazuka.com/ ・WordPress）の**過去記事をSNSで再投稿**し、Google AdSense の収益（PV）を伸ばすしくみ。

## 1. 目的と基本方針
- 目的：AdSense 収益の向上（PV増加）
- 費用：原則0円（Google Cloud は無料枠内で運用）
- AIによる記事の量産・自動公開はしない（Google のスパムポリシー対策）
- **過去記事の再投稿**を中心にする。今も営業している（情報が生きている）と確認できた記事だけを使う
- WordPress の記事は変更しない。SNSで展開するだけ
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
- X の冒頭：「【過去記事再投稿】」。ハッシュタグなし
- Instagram のハッシュタグは5個以内（現在4個）。Facebook はなし
- 本文は記事の冒頭の文章を使うテンプレート方式（必要になれば Gemini に切り替え）
- 効果測定のため、リンクに UTM を付ける
  - Facebook・X：`?utm_source={facebook|x}&utm_medium=social&utm_campaign=repost&utm_content={記事ID}`
  - Instagram：プロフィールのリンク `https://www.brali-takarazuka.com/ig`（WordPress の Redirection で UTM 付きのトップページに転送）

## 4. 運用の流れ（締め切りなし）
1. **投稿の3日後の17:50**（初回は 2026-12-06 18:00）に、投稿案を GitHub の Issue「【投稿案】日付 店名」として作成 → **メールで通知**（1回だけ）
2. ユーザーが Issue を確認
   - よければコメントで **OK**
   - 直すとき：Issue 本文の「…」→「Edit」で、Instagram／Facebook／X の本文や写真の行を書き換えて保存してから OK
   - 使わないとき：コメントで **SKIP** → 候補から外し、すぐに次の記事の投稿案を作る（1日最大5回）
3. OK するとすぐに、受付の確認と **X の投稿用リンク**が Issue にコメントされる（メール）→ ユーザーが X に投稿
4. **OK のあと最初の9:40**に Instagram・Facebook へ投稿し、結果を Issue にコメント（メール）
5. OK がないあいだは何もしない（催促なし、新しい投稿案も作らない）

通知メールを増やさないよう、Issue は閉じずにタイトルを書き換える：【投稿済】／【SKIP済】

## 5. しくみ（GitHub リポジトリ y-tsujimoto-dev/PJ-BRALI）
| ワークフロー（Actions） | 実行 | 内容 | スクリプト |
|---|---|---|---|
| Draft post (ph3) | 毎日17:50 JST（手動も可） | 次の投稿日なら投稿案の Issue を作成 | `scripts/draft_post.py` |
| Publish post (ph3) | 毎日9:40 JST（手動も可） | OK済みの投稿案を投稿 | `scripts/publish_post.py` |
| OK received (ph3) | OK のコメント時 | 受付の確認と X の投稿用リンクを送る | `scripts/handle_ok.py` |
| Skip and redraft (ph3) | SKIP のコメント時 | 候補から外して次の投稿案を作成 | `scripts/handle_skip.py` |
| Places check (ph1) | 手動 | 候補の営業状況・口コミ日・サイトを取得 | `scripts/places_check.py` |
| Site check (ph1) | 手動 | 公式サイトの更新状況を確認 | `scripts/site_check.py` |
| Notify test | 手動 | 通知のテスト | — |

- 設定：`post/config.json`（`next`：初回の投稿日、`interval_days`：4）
- 記録：`post/approved.csv`（候補と結果：投稿済／SKIP・日付・Issue）、`post/posted.csv`（投稿の記録）、`post/skipped.csv`（SKIPの記録）
- GitHub の自動実行は数分〜十数分遅れることがある

## 5-2. 自動化のロジックの置き場所
| 種類 | 場所 | 内容 |
|---|---|---|
| いつ・何を動かすか | `.github/workflows/draft-post.yml` | 毎日17:50 JSTに投稿案を作る |
| | `.github/workflows/publish-post.yml` | 毎日9:40 JSTに投稿する |
| | `.github/workflows/on-ok.yml` | OKのコメントで、Xの投稿用リンクを送る |
| | `.github/workflows/on-skip.yml` | SKIPのコメントで、次の投稿案を作る |
| 処理の中身 | `scripts/draft_post.py` | 記事・写真の選び方、本文の作り方、投稿日の判定 |
| | `scripts/publish_post.py` | OKの確認、Instagram・Facebookへの投稿、記録 |
| | `scripts/handle_ok.py` | Xの投稿用リンクの作成 |
| | `scripts/handle_skip.py` | SKIPの記録 |
| | `scripts/approved_log.py` | 候補一覧への結果の書き込み |
| 設定 | `post/config.json` | 初回の投稿日（next）と投稿の間隔（interval_days：4） |
| ルール（日本語） | `docs/spec.md` | この仕様書 |

ワークフローは、GitHubの「Actions」→ 左側のワークフロー名 → 右上の「…」→「View workflow file」からも開ける。

## 6. 外部サービスと認証情報
| サービス | 用途 | 保管場所（GitHub Secrets） |
|---|---|---|
| Google Cloud（プロジェクト mapinfo-brali）Places API (New) | 営業状況・口コミ日・サイトの確認 | `GOOGLE_PLACES_API_KEY`（Places API (New) のみに制限） |
| Meta アプリ「BRALI autopost」 | Instagram・Facebook への投稿 | `META_PAGE_TOKEN`（ページ用・期限なし）、`FB_PAGE_ID`（1490357651028288）、`IG_USER_ID`（17841404210337945） |
| GitHub | 実行・記録・通知 | — |

- Google Cloud は無料トライアル中（90日または$300で終了）。トライアル後も使うなら有料アカウントへのアップグレードが必要（無料枠はそのまま）
- Places API の無料枠：Pro 月5,000回、Enterprise 月1,000回
- トークンやキーはチャットに貼らない。Secrets の更新時の本人確認は GitHub Mobile で承認

## 7. 今後の予定
- 1〜2か月後：GA4 Data API（サービスアカウント・閲覧者権限）で再投稿ごとのアクセスを集計し、記事の選び方に反映
- 候補が少なくなったら：2022年以前の記事から追加（ph1 と同じ手順）
- 必要に応じて：Instagram ストーリーズ（リンクスタンプは手動）、リール・YouTube（動画が必要なので後回し）

## 8. 詳しい経緯
`docs/session-log-2026-12-05.md`
