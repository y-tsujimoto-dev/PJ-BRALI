"""ph3 ステップ1：翌日の投稿案（Instagram）を作り、GitHubのIssueにする。

1. post/approved.csv（○の記事）から、まだ投稿していない記事を選ぶ
   - オープン記事・期間が決まった内容の記事はスキップ
   - 季節の言葉がある記事は、今の季節に合うものだけ（合う記事を優先）
2. Places API で営業状況を確認（閉業ならスキップ）
3. 記事ページから写真（最大4枚）と本文の冒頭を取り出し、Instagram の本文を作る
4. Issue の本文（Markdown）を post/draft.md に書き出す（Issue 作成はワークフローが行う）
"""
import csv, json, os, re, subprocess, urllib.request
from datetime import date, timedelta

OPENING = "過去記事の再投稿になりますが、皆様のお出かけのきっかけになればと思います。"
SKIP = re.compile(r"オープン|期間限定|開催|予定|まで|セール|キャンペーン|募集")
SEASON = {  # 季節の言葉 → 合う月
    "spring": (re.compile(r"桜|花見|春|いちご狩り|梅"), {2, 3, 4, 5}),
    "summer": (re.compile(r"かき氷|冷やし|夏|ひまわり|花火|冷麺|ビアガーデン"), {6, 7, 8, 9}),
    "autumn": (re.compile(r"紅葉|栗|秋|ハロウィン|新米"), {9, 10, 11}),
    "winter": (re.compile(r"鍋|おでん|雪|クリスマス|冬|ぜんざい|おせち"), {11, 12, 1, 2}),
}
CFG = json.load(open("post/config.json"))
target = date.fromisoformat(os.environ["POST_DATE"]) if os.environ.get("POST_DATE") else date.today() + timedelta(days=1)
def next_post_day():
    """次の投稿日 = 最後に投稿できた日 + interval_days（初回は config の next）。"""
    last = None
    if os.path.exists("post/posted.csv"):
        ds = [r["投稿日"] for r in csv.DictReader(open("post/posted.csv", encoding="utf-8-sig"))
              if "OK" in (r.get("Instagram"), r.get("Facebook"))]
        last = date.fromisoformat(max(ds)) if ds else None
    nxt = last + timedelta(days=CFG["interval_days"]) if last else date.fromisoformat(CFG["next"])
    if CFG.get("next") and (last is None or last < date.fromisoformat(CFG["next"])):
        nxt = min(nxt, date.fromisoformat(CFG["next"]))
    return nxt


if os.environ.get("SCHEDULED") == "1":
    open_drafts = subprocess.run(["gh", "issue", "list", "--repo", os.environ["GITHUB_REPOSITORY"], "--state", "open",
                                  "--search", "【投稿案】 in:title", "--json", "title"], capture_output=True, text=True).stdout
    if target < next_post_day() or "【投稿案】" in open_drafts:
        print("not a post day:", target, "next:", next_post_day()); open("post/skip", "w").write("1"); raise SystemExit(0)
UA = {"User-Agent": "Mozilla/5.0 (PJ-BRALI)"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def season_ok(text):
    hits = [k for k, (rx, _) in SEASON.items() if rx.search(text)]
    if not hits:
        return True, False
    return any(target.month in SEASON[k][1] for k in hits), True


def places(name, addr=""):
    key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not key:
        return "UNKNOWN", ""
    body = json.dumps({"textQuery": f"{name} 宝塚", "languageCode": "ja", "regionCode": "JP", "pageSize": 1}).encode()
    req = urllib.request.Request("https://places.googleapis.com/v1/places:searchText", data=body, method="POST",
                                 headers={"Content-Type": "application/json", "X-Goog-Api-Key": key,
                                          "X-Goog-FieldMask": "places.businessStatus,places.formattedAddress"})
    p = (json.load(urllib.request.urlopen(req, timeout=30)).get("places") or [{}])[0]
    return p.get("businessStatus", "NOT_FOUND"), p.get("formattedAddress", "")


posted = set()
if os.path.exists("post/posted.csv"):
    posted = {r["記事ID"] for r in csv.DictReader(open("post/posted.csv", encoding="utf-8-sig"))}
if os.path.exists("post/skipped.csv"):
    posted |= {row[1] for row in csv.reader(open("post/skipped.csv", encoding="utf-8-sig"))}
cands = [r for r in csv.DictReader(open("post/approved.csv", encoding="utf-8-sig")) if r["記事ID"] not in posted]

chosen, log = None, []
pages = {}
for pref_season in (True, False):  # まず季節が合う記事、次にそれ以外
    for r in cands:
        if SKIP.search(r["タイトル"]) or "オープン" in r["カテゴリー"]:
            log.append(f"スキップ（オープン・期間）: {r['店名']}"); continue
        html = pages.get(r["記事ID"]) or json.loads(get(
            f"https://www.brali-takarazuka.com/wp-json/wp/v2/posts/{r['記事ID']}?_fields=content"))["content"]["rendered"]
        pages[r["記事ID"]] = html
        body = re.sub(r"<[^>]+>", " ", html)
        ok, seasonal = season_ok(r["タイトル"] + body[:3000])
        if not ok:
            log.append(f"スキップ（季節が合わない）: {r['店名']}"); continue
        if pref_season and not seasonal:
            continue
        st, gaddr = places(r["店名"])
        if st not in ("OPERATIONAL", "UNKNOWN"):
            log.append(f"スキップ（Google: {st}）: {r['店名']}"); continue
        chosen = (r, html, body, st, gaddr); break
    if chosen:
        break

if not chosen:
    open("post/draft.md", "w").write("投稿できる記事が見つかりませんでした。\n\n" + "\n".join(log))
    open("post/draft_title.txt", "w").write(f"【投稿案】{target} 記事なし")
    raise SystemExit(0)

r, html, body, st, gaddr = chosen
IMG_RX = r'https://(?:livedoor\.blogimg\.jp|www\.brali-takarazuka\.com/wp-content/uploads)/[^"\s]+?\.(?:jpe?g|png)'
FOOD = re.compile(r"定食|ランチ|モーニング|ディナー|ラーメン|麺|パン|ケーキ|パフェ|スイーツ|コーヒー|珈琲|カレー|丼|寿司|ピザ|パスタ|料理|"
                  r"メニュー|セット|美味|おいし|味|いただ|焼き|揚げ|サンド|プレート|ドリンク|円|注文|到着|食べ|熱々|アツアツ|"
                  r"ぐつぐつ|具|鍋|おでん|汁|スープ|ごはん|ご飯|辛|甘|とろ|ふわ|サクサク|ジューシー|一品|お皿|盛り|トッピング|"
                  r"デザート|ソース|チーズ|肉|魚|野菜|刺身|天ぷら|餃子|唐揚|ハンバーグ|ステーキ|うどん|そば|蕎麦|和菓子|"
                  r"クッキー|タルト|プリン|アイス|かき氷|ジェラート|紅茶|ラテ|お茶|ビール|酒")
NOT_FOOD = re.compile(r"外観|店内|看板|入口|入り口|駐車場|店舗|お店の前|アクセス|地図|営業時間|訪れ|席|雰囲気|待ち|行列|窓|"
                      r"掲げ|関連記事|店名|住所|電話|定休日|オープン|駅|歩いて|徒歩|景色|参道|案内|聞いて|選べ|選ぶ|注文するとき|お品書き|メニュー表")


def pick_images(html, featured="", title=""):
    """料理の写真を先頭（サムネイル）にして最大4枚を選ぶ。
    写真の前後の文章（説明文）に料理の言葉・記事タイトルの料理名があるほど高得点。得点の高い順に並べる。"""
    words = [w for w in re.findall(r"[ァ-ヴー]{3,}|[一-龥]{2,}", re.sub(r"[「」『』【】（）()]", " ", title)) if not NOT_FOOD.search(w)]
    parts = re.split(r"(<img[^>]+>)", html)
    scored, seen = [], set()
    for i, part in enumerate(parts):
        m = re.search(IMG_RX, part) if part.startswith("<img") else None
        if not m:
            continue
        u = re.sub(r"-s\.(jpe?g|png)$", r".\1", m.group(0))  # livedoorの縮小版(-s)は原寸のURLに
        u = re.sub(r"-\d+x\d+\.(jpe?g|png)$", r".\1", u)       # WordPressの縮小版も原寸に
        if u in seen or "thumb" in u:
            continue
        seen.add(u)
        before = re.sub(r"<[^>]+>|\s+", " ", parts[i - 1])[-60:]
        after = re.sub(r"<[^>]+>|\s+", " ", " ".join(parts[i + 1:i + 2]))[:80]
        near = before + " " + after
        score = (len(FOOD.findall(after)) + len(FOOD.findall(before)) * 0.4
                 + 2 * sum(1 for w in words if w in near)
                 - 2 * len(NOT_FOOD.findall(after)) - 0.4 * len(NOT_FOOD.findall(before))
                 + (1 if featured and u.split("/")[-1].split(".")[0] in featured else 0))
        scored.append((score, len(scored), u))
    if not scored:
        return []
    ranked = sorted(scored, key=lambda x: (-x[0], x[1]))
    return [u for _, _, u in ranked[:4]]


featured = ""
try:
    fm = json.loads(get(f"https://www.brali-takarazuka.com/wp-json/wp/v2/posts/{r['記事ID']}?_fields=featured_media"))["featured_media"]
    if fm:
        featured = json.loads(get(f"https://www.brali-takarazuka.com/wp-json/wp/v2/media/{fm}?_fields=source_url"))["source_url"]
except Exception:
    pass
imgs = pick_images(html, featured, r["タイトル"])
lead = re.sub(r"\s+", " ", body).strip()
lead = re.split(r"(?<=。)", lead[:400])
lead = "".join(lead[:2]).strip()[:140]
title = re.sub(r"^【[^】]*】\s*", "", r["タイトル"])
area = re.search(r"（([^）]+)）", r["タイトル"])
tags = ["#宝塚", "#宝塚グルメ", "#ぶらり宝塚", "#brali宝塚"]
def build_ig_caption(name, title, lead, article_date, tags):
    """Instagramの本文。記事への案内の下に「（店名）で検索してください。」を入れる。"""
    return "\n".join([
        OPENING, "",
        f"📍{name}",
        title, "",
        lead, "",
        "▶詳しい記事はプロフィールのリンクから",
        f"{name}で検索してください。",
        f"（{article_date[:7].replace('-', '年')}月の記事です）", "",
        " ".join(tags),
    ])


caption = build_ig_caption(r["店名"], title, lead, r["記事日付"], tags)

def utm(url, source):
    return f"{url}?utm_source={source}&utm_medium=social&utm_campaign=repost&utm_content={r['記事ID']}"


fb_text = "\n".join([OPENING, "", f"📍{r['店名']}", title, "", lead, "", "▼記事はこちら", utm(r["URL"], "facebook")])
x_head = f"📍{r['店名']}｜{title}"
if len(x_head) > 100:  # Xの文字数制限（日本語は約140字）に収める
    x_head = x_head[:100] + "…"
x_text = f"【過去記事再投稿】\n{x_head}"
data = {"date": str(target), "id": r["記事ID"], "name": r["店名"], "url": utm(r["URL"], "x"), "images": imgs,
        "ig_caption": caption, "fb_text": fb_text, "x_text": x_text}
note = open("post/skip_note.txt").read() if os.path.exists("post/skip_note.txt") else ""
md = [
    f"## 投稿案：{r['店名']}（{target} 予定）",
    note,
    "",
    "### Instagram の本文",
    "```", caption, "```",
    "",
    "### Facebook の本文",
    "```", fb_text, "```",
    "",
    "### X の本文",
    "```", x_text, "```",
    "",
    "### 写真（この順で投稿）",
    *[f"![{i+1}]({u})" for i, u in enumerate(imgs)],
    "",
    "### 確認情報",
    f"- 記事：{r['URL']}",
    f"- Googleの営業状況：{st}（{gaddr}）",
    f"- 記事ID：{r['記事ID']}",
    "",
    "### 確認のお願い",
    "内容がよければ、このIssueにコメントで **OK** と書いてください。OKするとすぐにXの投稿用リンクがこのIssueに届き、続けてInstagramとFacebookへ自動で投稿します。",
    "- 文章や写真を直したいとき：このIssueの右上「…」→「Edit」で、上の本文や写真の行を直接書き換えて保存してから OK と書いてください（直した内容で投稿します。写真は行を消す・並べ替えるだけでもOK）",
    "- この記事を使わないとき：コメントで **SKIP** と書いてください（候補から外し、数分で次の記事の投稿案が届きます。1日最大5回）",
    "- 締め切りはありません。OKがあるまで投稿せずに待ちます（催促のメールも届きません）",
    "",
    "<details><summary>選定の記録</summary>", "", *log, "", "</details>",
    "", "<!--DATA " + json.dumps(data, ensure_ascii=False) + " -->",
]
open("post/draft.md", "w").write("\n".join(md))
open("post/draft_title.txt", "w").write(f"【投稿案】{target} {r['店名']}")
print("chosen:", r["店名"])
