"""Googleに登録されたサイト（と記事内のサイト）を開いて、営業していそうかを調べる。

入力: ph1/places-result.csv（Googleのサイト）、ph1/checklist.csv（記事内のサイト）
出力: ph1/site-result.csv
SNS（Instagram・X・Facebook）とグルメサイトは対象外（ログインが必要・規約上の理由）。
"""
import csv, re, ssl, time, urllib.request
from datetime import date

SKIP = re.compile(r"instagram\.com|twitter\.com|//x\.com|facebook\.com|tabelog|hotpepper|gnavi|retty|youtube|youtu\.be|lin\.ee|line\.me")
CHAIN = re.compile(r"starbucks|skylark|zetteria|subway|bigboyjapan|ichibanya|srsholdings|zundouya|worldfoods|paris-miki|"
                   r"arclandservice|kineya|hirocoffee|kairikiya|navitime|pisola|hankyu|sorio|apia1-2|kanyacoffee|ys-holdings")
CLOSED = re.compile(r"閉店(いた)?しました|閉店のお知らせ|営業を?終了(いた)?しました|閉業(いた)?しました|閉店となりました")
DATE = re.compile(r"(20[2][4-9])\s*[年./\-]\s*(1[0-2]|0?[1-9])(?!\d)")
today = date.today()
ctx = ssl.create_default_context()


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (PJ-BRALI site check)"})
    with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
        return r.status, r.read(800_000).decode(r.headers.get_content_charset() or "utf-8", "replace")


def check(url):
    try:
        st, html = fetch(url)
    except Exception as e:
        return "リンク切れ・エラー", f"{type(e).__name__}", ""
    text = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", html, flags=re.S)
    if CLOSED.search(text):
        return "閉店の記載あり", CLOSED.search(text).group(0), ""
    months = []
    for y, m in DATE.findall(text):
        d = date(int(y), int(m), 1)
        if d <= today:
            months.append(d)
    latest = max(months).strftime("%Y-%m") if months else ""
    if months and (today - max(months)).days <= 92:
        return "最近の更新あり", "", latest
    if CHAIN.search(url):
        return "店舗ページあり", "チェーン店の店舗ページが存在", latest
    return "更新不明", "最近の日付なし", latest


g = {r["記事ID"]: r.get("Googleのサイト", "") for r in csv.DictReader(open("ph1/places-result.csv", encoding="utf-8-sig"))}
a = {r["記事ID"]: r.get("サイト", "") for r in csv.DictReader(open("ph1/checklist.csv", encoding="utf-8-sig"))}
out = []
for rid in g:
    urls = [u for u in dict.fromkeys([g[rid], a.get(rid, "")]) if u and not SKIP.search(u)]
    best = ("対象外（SNSのみ・サイトなし）", "", "", "")
    order = ["閉店の記載あり", "最近の更新あり", "店舗ページあり", "更新不明", "リンク切れ・エラー"]
    for u in urls:
        res = check(u) + (u,)
        if best[0].startswith("対象外") or order.index(res[0]) < order.index(best[0]):
            best = res
        time.sleep(0.5)
    out.append({"記事ID": rid, "サイト判定": best[0], "詳細": best[1], "最新の日付": best[2], "確認したURL": best[3]})

with open("ph1/site-result.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader(); w.writerows(out)
from collections import Counter
print(Counter(x["サイト判定"] for x in out))
