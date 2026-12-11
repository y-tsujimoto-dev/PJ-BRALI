# PJ-BRALI 作業ルール

## ロジックを変更するとき（必須）
1. 変更したら、**コミット・プッシュの前に**必ず再テストする
   - `python3 tests/test_publish_dryrun.py`（投稿判定のシナリオテスト。実際には投稿しない）
   - `python3 tests/test_pick_images.py`（写真選びのテスト）
   - `python3 tests/test_handle_ok.py`（OK受付のテスト）
   - `python3 tests/test_caption.py`（Instagram本文のテスト）
   - 投稿案づくりに関わる変更は、「Draft post (ph3)」を dry_run=1 で実行し、Issueを作らずに選ばれる記事と写真を確認する
   - 変更した動きに対応するシナリオがなければ、先にテストへ追加する
   - 投稿の判定に関わる変更は、本番のIssueに対しても「Publish post (ph3)」を dry_run=1 で実行して確認する
2. **すべて合格し、問題がないことを確かめてから**プッシュ（更新）する
3. 1件でも不合格なら更新しない。原因を直して再テストする
4. 何をテストしてどうだったかを、`docs/session-log-2026-12-05.md` に記録する

## そのほか
- 投稿は、オーナーのOKとボットの「OKを受け付けました」がある投稿案だけ（`docs/spec.md` 4章）
- トークンやキーをチャットやリポジトリに書かない（GitHub Secrets を使う）
- GitHubの操作案内は、直接のURLではなくメニューをたどる手順で示す
