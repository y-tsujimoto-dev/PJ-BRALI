import csv,re,urllib.parse as u,sys,json
rows=list(csv.DictReader(open('data/candidates.csv',encoding='utf-8-sig')))
done={'9874','9863','9859','9853','9832','9820','9802','9779'}
out=[]
for r in rows:
    if r['date']<'2023-01-01': break
    if r['id'] in done and r['id']!='9853': pass
    t=r['title']
    t2=re.sub(r'^【[^】]*】\s*','',t)
    if re.search(r'\d+選|お知らせ|まとめ|変更',t): continue
    m=re.search(r'[「『【]([^」』】]+)[」』】]',t2)
    name=m.group(1) if m and not m.group(1).startswith('ぶらり') else re.split(r'[（(]|で[^す]|に行',t2)[0].strip()[:20]
    addr=re.sub(r'^住所[:：]','',r['address'])[:30]
    addr=addr if re.search(r'市.*\d',addr) else ''
    q=name+' '+(addr or '宝塚')
    gm='https://www.google.com/maps/search/?api=1&query='+u.quote(q)
    ig=next((x for x in r['sns'].split('|') if 'instagram' in x),'')
    out.append([r['id'],r['date'],name,t,addr,r['url'],gm,ig])
json.dump(out,open('/home/claude/checklist.json','w'),ensure_ascii=False)
with open('ph1/checklist.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['No','記事ID','記事日付','店名','記事タイトル','住所','記事URL','GoogleマップURL','Instagram','○×','メモ'])
    for i,x in enumerate(out,1): w.writerow([i]+x+['',''])
print(len(out)); print(out[:3])
