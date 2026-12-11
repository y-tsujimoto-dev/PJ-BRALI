# テスト
- `python3 tests/test_publish_dryrun.py`：投稿判定（実際には投稿しない）
- `python3 tests/test_pick_images.py`：写真選び（料理の写真が先頭に来るか）
- `python3 tests/test_handle_ok.py`：OK受付（OKのときだけ投稿に進むか）
- `python3 tests/test_caption.py`：Instagram本文（検索の案内の行など）
ロジックを変えたら、両方を実行してすべて合格してから更新する（`CLAUDE.md`）。
