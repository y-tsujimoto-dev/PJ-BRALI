# PJ-BRALI

BRALI宝塚（https://www.brali-takarazuka.com/ ・WordPress）の情報収集〜投稿〜SNS拡散を半自動化するプロジェクト。

## 目的
Google AdSense収益の向上（PV増加）。

## 方針
- **費用は原則0円**
- **AIで記事を量産して自動公開はしない**：外部情報を寄せ集めた低価値ページの量産はGoogleのスパムポリシー（scaled content abuse / scraped content）の対象で、AdSenseの広告停止・検索順位低下のリスクがあるため
- **AIは下ごしらえと拡散を担当し、独自の価値（写真・体験・コメント）は人が足す**
- 他人の文章・写真の転載や、SNSのスクレイピングはしない。要約＋出典リンクが基本

## 構成
| 工程 | 手段 | 自動／人 |
|---|---|---|
| 定期実行 | GitHub Actions | 自動 |
| 収集 | RSS・Googleアラート・市の新着情報 | 自動 |
| 選別・下書き | Gemini API（無料枠） | 自動 |
| WordPress | REST API（アプリケーションパスワード）で下書き保存 | 自動 |
| 写真・感想の追加と公開 | WordPress管理画面 | 人 |
| Facebook / Instagram | Graph API（公開に連動して投稿） | 自動 |
| 過去記事の再シェア | Graph API | 自動 |
| X | APIが有料（従量課金）のため保留：少額で払う／手動／対象外 | 未定 |
| YouTube | 動画が必要なため後回し | ― |

## SNS
- Facebook: https://www.facebook.com/brali.takarazuka/
- X: https://x.com/tsujy_brali
- Instagram: https://www.instagram.com/brali.takarazuka/
- YouTube: https://www.youtube.com/@brali-takarazuka

## 方針（2026-12-05 決定）
- 過去記事の**再投稿**を中心にする。今も生きている情報か（閉店・消滅していないか）を確認してから再投稿する

## フェーズ
1. **ph1**：再投稿する記事の精度の確認（トライアル結果は `ph1/`）
2. 自動化の流れの詳細を確定
3. ステップに区切り、順に自動化

## 当初の進め方案（参考）
1. 情報源のリストアップ（5〜10件）
2. 収集→Geminiで下書き→WordPressに下書き保存
3. 公開に連動してFacebook・Instagramに投稿
4. 過去記事の定期再シェア
5. Xの扱いを決める／YouTubeは必要に応じて

APIキーなどはGitHub Secretsで管理し、リポジトリには載せない。

## 仕様書
- [仕様書（現在の運用ルールとしくみ）](docs/spec.md)

## 記録
- [セッション記録 2026-12-05](docs/session-log-2026-12-05.md)：初回打ち合わせの全内容（経緯・調査結果・決定事項・未決事項）
