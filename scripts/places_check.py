"""再投稿候補の営業状況を Places API (New) で確認する。

入力: ph1/checklist.csv
出力: ph1/places-result.csv（営業状況・最新の口コミ日・自動判定）
APIキー: 環境変数 GOOGLE_PLACES_API_KEY（GitHub Secrets から渡す）

保存するのは判定に必要な最小限（営業状況・最新口コミの日付・件数）だけで、
口コミ本文などは保存しない。
"""
import csv, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone

KEY = os.environ["GOOGLE_PLACES_API_KEY"]
URL = "https://places.googleapis.com/v1/places:searchText"
FIELDS = ",".join([
    "places.id", "places.displayName", "places.formattedAddress",
    "places.businessStatus", "places.googleMapsUri", "places.userRatingCount",
    "places.reviews.publishTime", "places.websiteUri",
])
LIMIT = int(os.environ.get("LIMIT", "200"))  # 1回の実行で呼ぶ上限（無料枠の保険）
RECENT_DAYS = 30
now = datetime.now(timezone.utc)


def search(query):
    body = json.dumps({
        "textQuery": query, "languageCode": "ja", "regionCode": "JP", "pageSize": 1,
        "locationBias": {"circle": {"center": {"latitude": 34.80, "longitude": 135.36}, "radius": 30000.0}},
    }).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "Content-Type": "application/json", "X-Goog-Api-Key": KEY, "X-Goog-FieldMask": FIELDS})
    with urllib.request.urlopen(req, timeout=30) as r:
        return (json.load(r).get("places") or [None])[0]


def judge(p, addr):
    if not p:
        return "？", "見つからない"
    st = p.get("businessStatus", "")
    if st == "CLOSED_PERMANENTLY":
        return "×", "閉業"
    if st == "CLOSED_TEMPORARILY":
        return "？", "一時休業"
    # 住所の照合（記事の住所の町名が、Googleの住所に含まれるか）
    town = re.sub(r"^.*?市", "", addr)
    town = re.split(r"[0-9０-９\-－丁]", town)[0] if town else ""
    if town and town not in (p.get("formattedAddress") or ""):
        return "？", "住所が記事と違う可能性"
    dates = [r.get("publishTime") for r in p.get("reviews", []) if r.get("publishTime")]
    if not dates:
        return "？", "口コミなし"
    latest = max(datetime.fromisoformat(d.replace("Z", "+00:00")) for d in dates)
    days = (now - latest).days
    if days <= RECENT_DAYS:
        return "○", f"最新口コミ{days}日前"
    return "？", f"最新口コミ{days}日前（古い）"


rows = list(csv.DictReader(open("ph1/checklist.csv", encoding="utf-8-sig")))
out = []
for i, r in enumerate(rows):
    if i >= LIMIT:
        break
    q = f"{r['店名']} {r['住所'] or '宝塚'}"
    try:
        p = search(q)
        res, why = judge(p, r["住所"])
    except Exception as e:  # 1件の失敗で全体を止めない
        p, res, why = None, "？", f"エラー: {type(e).__name__}"
    dates = [x.get("publishTime", "")[:10] for x in (p or {}).get("reviews", [])]
    out.append({
        "No": r["No"], "記事ID": r["記事ID"], "店名": r["店名"], "自動判定": res, "理由": why,
        "Googleの店名": ((p or {}).get("displayName") or {}).get("text", ""),
        "Googleの住所": (p or {}).get("formattedAddress", ""),
        "営業状況": (p or {}).get("businessStatus", ""),
        "最新口コミ日": max(dates) if dates else "",
        "口コミ件数": (p or {}).get("userRatingCount", ""),
        "Googleマップ": (p or {}).get("googleMapsUri", ""),
        "Googleのサイト": (p or {}).get("websiteUri", ""),
    })
    time.sleep(0.2)

with open("ph1/places-result.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader(); w.writerows(out)
c = {k: sum(1 for x in out if x["自動判定"] == k) for k in "○×？"}
print(f"checked {len(out)}: {c}")
