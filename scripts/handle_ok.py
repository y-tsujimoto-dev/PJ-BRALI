"""投稿案のIssueに OK とコメントされたとき：受付の確認と、Xの投稿用リンクをすぐに送る（続けてワークフローが Instagram・Facebook に投稿する）。"""
import json, os, re, subprocess, urllib.parse

REPO, num = os.environ["GITHUB_REPOSITORY"], os.environ["ISSUE_NUMBER"]
if os.environ.get("COMMENT_BODY", "").strip().upper().replace("ＯＫ", "OK") != "OK":
    raise SystemExit(0)


def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout


body = json.loads(gh("issue", "view", num, "--repo", REPO, "--json", "body"))["body"]
m = re.search(r"<!--DATA (.*?) -->", body, re.S)
if not m:
    raise SystemExit("no data block")
d = json.loads(m.group(1))
mm = re.search(r"### X の本文\s*```\r?\n(.*?)\r?\n```", body, re.S)  # Issueで直した内容を優先
x_text = mm.group(1).strip() if mm and mm.group(1).strip() else d["x_text"]
x_url = "https://twitter.com/intent/tweet?" + urllib.parse.urlencode({"text": f"{x_text}\n{d['url']}"})
gh("issue", "comment", num, "--repo", REPO, "--body", "\n".join([
    "## OKを受け付けました",
    "InstagramとFacebookには、**このあとすぐ**に自動で投稿し、結果をこのIssueにお知らせします。",
    "",
    "## X（手動で投稿してください）",
    f"**[▶ Xの投稿画面を開く]({x_url})**（クリックするとブラウザでXの投稿画面が開きます）",
    "",
    "開かないときは、Xの投稿画面に次の文章をそのまま貼り付けてください（右上のコピーボタンでコピーできます）。",
    "", "```", x_text, d["url"], "```",
]))
open("post/ok_flag", "w").write(num)  # OKを受け付けたときだけ、続けて投稿の処理を動かす
