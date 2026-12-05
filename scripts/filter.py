import csv,sys,collections
rows=list(csv.DictReader(open(sys.argv[1],encoding='utf-8-sig')))
food={'カフェ','ランチ','スイーツ','グルメ','テイクアウト','ベーカリー','食べる','モーニング','和食','ラーメン','店舗','土産','洋食','中華','居酒屋','焼肉'}
spot={'自然・景色','公園','おでかけ','歴史','建物・土地'}
ng={'イベント','お祭り','閉店','お得情報','工事中','コロナに負けるな','求人','防災','交通・駐車場'}
ngw=['閉店','開催','オープン予定','プレオープン','セール','募集','キャンペーン','期間限定','号外','中止','ランキング']
out=[]
for r in rows:
    c=set(r['categories'].split('|'))
    if c&ng or r['closed_note'] or any(w in r['title'] for w in ngw): continue
    kind='飲食' if c&food else ('スポット' if c&spot else '')
    if not kind: continue
    r['kind']=kind; out.append(r)
out.sort(key=lambda r:r['date'],reverse=True)
with open(sys.argv[2],'w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=['kind']+[k for k in rows[0] if k!='closed_note']+[],extrasaction='ignore');w.writeheader();w.writerows(out)
print(len(out),collections.Counter((r['date'][:4],r['kind']) for r in out).most_common())
print(sum(1 for r in out if r['sns']),'with SNS link')
