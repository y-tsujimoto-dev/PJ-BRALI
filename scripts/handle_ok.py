"""投稿案のIssueに OK とコメントされたとき：受付の確認と、Xの投稿用リンクをすぐに送る（Instagram・Facebookは次の10:00に投稿）。"""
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
x_url = "https://x.com/intent/post?" + urllib.parse.urlencode({"text": x_text, "url": d["url"]})
gh("issue", "comment", num, "--repo", REPO, "--body", "\n".join([
    "## OKを受け付けました",
    "InstagramとFacebookには、**次の10:00**に自動で投稿します。",
    "",
    "## X（手動で投稿してください）",
    "次のURLをいつものブラウザに貼り付けて開き、「ポスト」を押してください。",
    "", "```", x_url, "```",
]))
