"""post/approved.csv の「結果」「結果の日付」「Issue」列を更新する。"""
import csv

PATH = "post/approved.csv"
COLS = ["結果", "結果の日付", "Issue"]


def update(article_id, result, day, issue=""):
    rows = list(csv.DictReader(open(PATH, encoding="utf-8-sig")))
    fields = list(rows[0].keys())
    for c in COLS:
        if c not in fields:
            fields.append(c)
    for r in rows:
        for c in COLS:
            r.setdefault(c, "")
        if str(r["記事ID"]) == str(article_id):
            r["結果"], r["結果の日付"], r["Issue"] = result, day, f"#{issue}" if issue else ""
    with open(PATH, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)
