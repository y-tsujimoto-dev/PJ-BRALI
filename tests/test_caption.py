"""Instagram本文のテスト：案内の行の並びと、店名入りの検索の案内が入るか。
実行：python3 tests/test_caption.py
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "scripts", "draft_post.py"), encoding="utf-8").read()
exec(src[src.index("OPENING ="):src.index("\n", src.index("OPENING ="))])
exec(src[src.index("def build_ig_caption"):src.index("caption = build_ig_caption")])

cap = build_ig_caption("スンドゥプ&韓国料理 ナムデムン", "熱々スンドゥブ", "本文の冒頭。", "2025-11-20", ["#宝塚", "#ぶらり宝塚"])
lines = cap.split("\n")
i = lines.index("▶詳しい記事はプロフィールのリンクから")
checks = [
    ("冒頭の一文", lines[0] == OPENING),
    ("案内の次の行が「店名で検索してください。」", lines[i + 1] == "スンドゥプ&韓国料理 ナムデムンで検索してください。"),
    ("その次の行が「（yyyy年mm月の記事です）」", lines[i + 2] == "（2025年11月の記事です）"),
    ("ハッシュタグが最後", lines[-1] == "#宝塚 #ぶらり宝塚"),
]
for name, ok in checks:
    print(("OK  " if ok else "NG  ") + name)
print("\n" + cap)
sys.exit(0 if all(ok for _, ok in checks) else 1)
