import sys, re, csv, xml.etree.ElementTree as ET, collections
src, out = sys.argv[1], sys.argv[2]
ns={'wp':'http://wordpress.org/export/1.2/','content':'http://purl.org/rss/1.0/modules/content/','dc':'http://purl.org/dc/elements/1.1/'}
root=ET.parse(src).getroot()
items=root.find('channel').findall('item')
rows=[];types=collections.Counter();cats=collections.Counter()
for it in items:
    t=it.findtext('wp:post_type',namespaces=ns);s=it.findtext('wp:status',namespaces=ns)
    types[(t,s)]+=1
    if t!='post' or s!='publish': continue
    c=[x.text for x in it.findall('category') if x.get('domain')=='category']
    tags=[x.text for x in it.findall('category') if x.get('domain')=='post_tag']
    for x in c: cats[x]+=1
    body=it.findtext('content:encoded',namespaces=ns) or ''
    links=sorted(set(u for u in re.findall(r'https?://[^\s"\'<>）)]+',body) if 'brali' not in u and 'livedoor.blogimg' not in u))
    sns=[u for u in links if re.search(r'instagram\.com|twitter\.com|x\.com|facebook\.com',u)]
    text=re.sub(r'<[^>]+>',' ',body)
    m=re.search(r'(兵庫県|大阪府)?[^\s　]{0,6}(宝塚市|西宮市|伊丹市|川西市|池田市|三田市|尼崎市|芦屋市)[^\s　<]{0,25}',text)
    rows.append(dict(id=it.findtext('wp:post_id',namespaces=ns),date=it.findtext('wp:post_date',namespaces=ns)[:10],
      title=it.findtext('title'),url=it.findtext('link'),categories='|'.join(c),tags='|'.join(tags[:8]),
      address=m.group(0) if m else '',closed_note='1' if re.search(r'閉店|閉業|営業終了|移転しました',text) else '',
      sns='|'.join(sns[:4]),links='|'.join([u for u in links if u not in sns][:4])))
with open(out,'w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
print('types',dict(types));print('published posts',len(rows))
print('years',collections.Counter(r['date'][:4] for r in rows))
print('cats',cats.most_common(40))
