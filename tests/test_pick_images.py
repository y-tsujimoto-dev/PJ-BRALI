"""写真選びのテスト：料理の写真が先頭（サムネイル）に来るか。実際の記事を短くした例で確かめる。
実行：python3 tests/test_pick_images.py
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "scripts", "draft_post.py"), encoding="utf-8").read()
exec(src[src.index("IMG_RX ="):src.index('featured = ""')])  # pick_images だけを読み込む


def img(name):
    return f'<a href="https://livedoor.blogimg.jp/x/imgs/a/b/{name}.jpg"><img src="https://livedoor.blogimg.jp/x/imgs/a/b/{name}-s.jpg"></a>'


CASES = [
    ("宝光亭（おでん・粕汁）", "清荒神 創業大正八年の「宝光亭」で冬の参道でひと息",
     "<p>参道では食堂という選択肢もあります。</p>" + img("exterior") + "<p>訪れたのは清荒神参道にある宝光亭、老舗のお食事処です。</p>"
     + img("front") + "<p>お店の前ではおでんがぐつぐつ。</p>" + img("seat") + "<p>奥側のちゃぶ台の席を選択。雰囲気がいい。</p>"
     + img("window") + "<p>窓際の席に着席。冬景色。</p>" + img("oden") + "<p>おでんを単品で注文。熱々のおでんはやっぱり最高。</p>"
     + img("kasujiru") + "<p>具沢山で鮭もたっぷり、温かい粕汁を食べると体が温まりました。</p>",
     {"oden", "kasujiru", "front"}, {"exterior", "seat", "window"}),  # front は店先のおでん鍋の写真
    ("ナムデムン（スンドゥブ）", "「ナムデムン」で味わう熱々スンドゥブ（逆瀬川）",
     "<p>逆瀬川駅近くの人気店でスンドゥブを食べてきました！</p>" + img("sign") + "<p>最近は朝晩が寒くなりました。</p>"
     + img("line") + "<p>訪れたのは土曜日の14時前。待ち列ができていました。</p>" + img("counter")
     + "<p>カウンター席のみの店内へ案内されました。</p>" + img("menu") + "<p>スンドゥブを注文するときに、辛さのレベルと麺を入れるかどうかを聞いてくれます。</p>"
     + img("pot") + "<p>スンドゥブは、鍋の中でぐつぐつと煮立って到着！</p>" + img("rice") + "<p>ごはんをおかわりして、おいしくいただきました。</p>",
     {"pot", "rice"}, {"sign", "line", "counter", "menu"}),
    ("写真が1枚だけ", "カフェ", img("only") + "<p>店内の様子</p>", {"only"}, set()),
    ("写真なし", "カフェ", "<p>文章だけ</p>", set(), set()),
]

ok_all = True
for name, title, html, good_first, bad in CASES:
    got = pick_images(html, "", title)
    names = [re.sub(r".*/|\.jpg$", "", u) for u in got]
    ok = (not good_first and not names) or (names and names[0] in good_first and (len(good_first) < 2 or names[1] in good_first))
    ok = ok and len(names) <= 4 and not any(n.endswith("-s") for n in names) and not (bad & set(names[:1]))
    ok_all &= bool(ok)
    print(("OK  " if ok else "NG  ") + f"{name}：選ばれた順 {names}")
print("\n" + ("すべて合格" if ok_all else "不合格あり"))
sys.exit(0 if ok_all else 1)
