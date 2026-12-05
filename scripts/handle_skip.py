"""投稿案のIssueに SKIP とコメントされたとき：候補から外して閉じ、同じ投稿日の次の投稿案を作る（1日最大5回）。"""
import csv, json, os, re, subprocess

REPO = os.environ["GITHUB_REPOSITORY"]
num = os.environ["ISSUE_NUMBER"]
MAX_SKIP = 5


def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout


if os.environ.get("COMMENT_BODY", "").strip().upper().replace("ＳＫＩＰ", "SKIP") != "SKIP":
    open("ph3/not_skip", "w").write("1"); raise SystemExit(0)
body = json.loads(gh("issue", "view", num, "--repo", REPO, "--json", "body"))["body"]
m = re.search(r"<!--DATA (.*?) -->", body, re.S)
if not m:
    raise SystemExit("no data block")
d = json.loads(m.group(1))

with open("ph3/skipped.csv", "a", newline="", encoding="utf-8-sig") as f:
    csv.writer(f).writerow([d["date"], d["id"], d["name"]])
count = sum(1 for r in csv.reader(open("ph3/skipped.csv", encoding="utf-8-sig")) if r and r[0] == d["date"])

gh("issue", "close", num, "--repo", REPO)
if count >= MAX_SKIP:
    gh("issue", "comment", num, "--repo", REPO, "--body",
       f"SKIPしました（候補から外しました）。この日のSKIPが{MAX_SKIP}回に達したため、{d['date']}の投稿はお休みします。")
    open("ph3/no_next", "w").write("1")
else:
    gh("issue", "comment", num, "--repo", REPO, "--body",
       f"SKIPしました（候補から外しました）。次の記事で投稿案を作り直します（この日 {count}/{MAX_SKIP} 回目）。")
open("ph3/post_date.txt", "w").write(d["date"])
