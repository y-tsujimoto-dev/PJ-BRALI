"""ph3：OK済みの投稿案を Instagram・Facebook に投稿し、Xの投稿用リンクを Issue に知らせる。

- 今日の日付の「【投稿案】」Issue を探す
- リポジトリのオーナーが「OK」とコメントしていれば投稿する
- 結果を Issue にコメントして閉じ、post/posted.csv に記録する
"""
import approved_log, csv, json, os, re, subprocess, time, urllib.error, urllib.parse, urllib.request
from datetime import date

V = "https://graph.facebook.com/v27.0"
TOKEN = os.environ["META_PAGE_TOKEN"]
PAGE, IG = os.environ["FB_PAGE_ID"], os.environ["IG_USER_ID"]
REPO, OWNER = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_REPOSITORY"].split("/")[0]
today = os.environ.get("POST_DATE") or str(date.today())


def page_token(tok):
    """ユーザーのトークンが登録されていても、ページ用のトークンに切り替えて使う。"""
    try:
        q = urllib.parse.urlencode({"fields": "access_token", "access_token": tok})
        return json.load(urllib.request.urlopen(f"{V}/{PAGE}?{q}", timeout=30)).get("access_token") or tok
    except Exception:
        return tok


TOKEN = page_token(TOKEN) if os.environ.get("DRY_RUN") != "1" else TOKEN


DRY_RUN = os.environ.get("DRY_RUN") == "1"


def gh(*args):
    if DRY_RUN and (args[:2] in (("issue", "comment"), ("issue", "close")) or "PATCH" in args):
        print("[DRY_RUN] skip gh", " ".join(args[:3])); return ""
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def graph(path, **params):
    if os.environ.get("DRY_RUN") == "1":
        raise RuntimeError("DRY_RUN: Graph API への送信は禁止")
    params["access_token"] = TOKEN
    req = urllib.request.Request(f"{V}/{path}", data=urllib.parse.urlencode(params).encode(), method="POST")
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode()[:500])


def wait_ready(cid):
    for _ in range(30):
        q = urllib.parse.urlencode({"fields": "status_code", "access_token": TOKEN})
        st = json.load(urllib.request.urlopen(f"{V}/{cid}?{q}", timeout=30)).get("status_code")
        if st == "FINISHED":
            return
        if st == "ERROR":
            raise RuntimeError(f"container {cid} error")
        time.sleep(5)
    raise RuntimeError("container timeout")


def post_instagram(d):
    if DRY_RUN:
        print("[DRY_RUN] WOULD POST Instagram:", d["id"], d["name"], len(d["images"]), "images"); return "dry-run"
    imgs = d["images"]
    if len(imgs) == 1:
        cid = graph(f"{IG}/media", image_url=imgs[0], caption=d["ig_caption"])["id"]
    else:
        kids = [graph(f"{IG}/media", image_url=u, is_carousel_item="true")["id"] for u in imgs]
        for k in kids:
            wait_ready(k)
        cid = graph(f"{IG}/media", media_type="CAROUSEL", children=",".join(kids), caption=d["ig_caption"])["id"]
    wait_ready(cid)
    for i in range(6):  # 「公開の準備ができていません」のときは少し待って再試行
        try:
            return graph(f"{IG}/media_publish", creation_id=cid)["id"]
        except RuntimeError as e:
            if "9007" not in str(e) or i == 5:
                raise
            time.sleep(15)


def post_facebook(d):
    if DRY_RUN:
        print("[DRY_RUN] WOULD POST Facebook:", d["id"], d["name"]); return "dry-run"
    return graph(f"{PAGE}/photos", url=d["images"][0], message=d["fb_text"])["id"]


# 閉じたIssueは対象にしない（開いている【投稿案】だけ）
all_open = json.loads(gh("issue", "list", "--repo", REPO, "--state", "open", "--search", "【投稿案】 in:title",
                         "--json", "number,title,body,state"))
MIN_ISSUE = int(json.load(open("post/config.json")).get("min_issue", 0))
done_ids = set()
if os.path.exists("post/posted.csv"):
    done_ids = {r["記事ID"] for r in csv.DictReader(open("post/posted.csv", encoding="utf-8-sig"))}


def eligible(i):
    """投稿の対象になる投稿案か（二重投稿の防止・閉じたIssueはOK受付があるものだけ）。"""
    mm = re.search(r"<!--DATA (.*?) -->", i["body"], re.S)
    if not mm or str(json.loads(mm.group(1))["id"]) in done_ids:
        return None
    if i["number"] < MIN_ISSUE:  # 本番開始前（試運転）のIssueは対象外
        return None
    if i.get("state", "OPEN").upper() != "OPEN":  # 閉じたIssueは何があっても対象外
        return None
    cs = json.loads(gh("issue", "view", str(i["number"]), "--repo", REPO, "--json", "comments"))["comments"]
    # 開いていても閉じていても、ボットの「OKを受け付けました」（＝オーナーのOKを受け付けた証拠）があるものだけ
    if not any(c["author"]["login"].startswith("github-actions") and "OKを受け付けました" in c["body"] for c in cs):
        return None
    return cs


cands = [i for i in all_open if i["title"].startswith("【投稿案】")]
if os.environ.get("POST_DATE"):
    cands = [i for i in cands if i["title"].startswith(f"【投稿案】{today}")]
iss = comments = None
for i in sorted(cands, key=lambda i: i["number"]):  # 古い順に、対象になる最初の投稿案を使う
    cs = eligible(i)
    if cs is not None:
        iss, comments = i, cs
        break
if not iss:
    print("no draft for", today); raise SystemExit(0)
num = str(iss["number"])
d = json.loads(re.search(r"<!--DATA (.*?) -->", iss["body"], re.S).group(1))
# Issue を編集して直した内容を優先する（本文・写真）
body_md = iss["body"]
for key, head in (("ig_caption", "### Instagram の本文"), ("fb_text", "### Facebook の本文")):
    mm = re.search(re.escape(head) + r"\s*```\r?\n(.*?)\r?\n```", body_md, re.S)
    if mm and mm.group(1).strip():
        d[key] = mm.group(1).strip()
sec = re.search(r"### 写真（この順で投稿）(.*?)###", body_md, re.S)
if sec:
    urls = re.findall(r"!\[[^\]]*\]\((https?://[^)\s]+)\)", sec.group(1))
    if urls:
        d["images"] = urls[:10]

def norm(t):
    return t.strip().upper().replace("ＯＫ", "OK").replace("ＳＫＩＰ", "SKIP")
mine = [norm(c["body"]) for c in comments if c["author"]["login"] == OWNER]
if "SKIP" in mine:
    if DRY_RUN:
        print("[DRY_RUN] SKIP指示あり → 投稿しない:", iss["title"]); raise SystemExit(0)
    gh("api", "-X", "PATCH", f"repos/{REPO}/issues/{num}", "-f", "title=" + iss["title"].replace("【投稿案】", "【SKIP済】", 1))
    with open("post/skipped.csv", "a", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerow([today, d["id"], d["name"]])
    approved_log.update(d["id"], "SKIP", today, num)
    raise SystemExit(0)
ok = "OK" in mine
if not ok:
    print("waiting for OK:", iss["title"])  # 何もせず、次の9:40にまた確認する（通知なし）
    raise SystemExit(0)

res = []
try:
    res.append(f"- Instagram：投稿しました（ID {post_instagram(d)}）")
    ig_ok = True
except Exception as e:
    res.append(f"- Instagram：失敗しました（{e}）"); ig_ok = False
try:
    res.append(f"- Facebook：投稿しました（ID {post_facebook(d)}）")
    fb_ok = True
except Exception as e:
    res.append(f"- Facebook：失敗しました（{e}）"); fb_ok = False

x_url = "https://x.com/intent/post?" + urllib.parse.urlencode({"text": d["x_text"], "url": d["url"]})
body = "\n".join(["## 投稿の結果", *res, "", "（Xの投稿用リンクは、OKのときにお送りしたものをお使いください）"])
gh("issue", "comment", num, "--repo", REPO, "--body", body)
if (ig_ok or fb_ok) and not DRY_RUN:
    # 通知メールを増やさないよう、閉じずにタイトルを書き換える
    gh("api", "-X", "PATCH", f"repos/{REPO}/issues/{num}", "-f", "title=" + iss["title"].replace("【投稿案】", "【投稿済】", 1))
    new = not os.path.exists("post/posted.csv")
    with open("post/posted.csv", "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["投稿日", "記事ID", "店名", "Instagram", "Facebook", "Issue"])
        w.writerow([str(date.today()), d["id"], d["name"], "OK" if ig_ok else "NG", "OK" if fb_ok else "NG", num])
    approved_log.update(d["id"], "投稿済", str(date.today()), num)
print("\n".join(res))
