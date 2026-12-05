"""投稿案のIssueに SKIP とコメントされたとき：候補から外して閉じ、同じ投稿日の次の投稿案を作る（1日最大5回）。"""
import approved_log, csv, json, os, re, subprocess

REPO = os.environ["GITHUB_REPOSITORY"]
num = os.environ["ISSUE_NUMBER"]
MAX_SKIP = 5


def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout


if os.environ.get("COMMENT_BODY", "").strip().upper().replace("ＳＫＩＰ", "SKIP") != "SKIP":
    open("post/not_skip", "w").write("1"); raise SystemExit(0)
body = json.loads(gh("issue", "view", num, "--repo", REPO, "--json", "body"))["body"]
m = re.search(r"<!--DATA (.*?) -->", body, re.S)
if not m:
    raise SystemExit("no data block")
d = json.loads(m.group(1))

with open("post/skipped.csv", "a", newline="", encoding="utf-8-sig") as f:
    csv.writer(f).writerow([d["date"], d["id"], d["name"]])
approved_log.update(d["id"], "SKIP", d["date"], num)
count = sum(1 for r in csv.reader(open("post/skipped.csv", encoding="utf-8-sig")) if r and r[0] == d["date"])

# 通知メールを増やさないよう、コメントやクローズはせず、タイトルを書き換えるだけにする
title = json.loads(gh("issue", "view", num, "--repo", REPO, "--json", "title"))["title"]
gh("api", "-X", "PATCH", f"repos/{REPO}/issues/{num}", "-f", "title=" + title.replace("【投稿案】", "【SKIP済】", 1))
note = f"（前の案「{d['name']}」はSKIPしました：この日 {count}/{MAX_SKIP} 回目）"
if count >= MAX_SKIP:
    open("post/no_next", "w").write("1")
open("post/skip_note.txt", "w").write(note)
open("post/post_date.txt", "w").write(d["date"])
