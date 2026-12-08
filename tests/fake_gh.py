#!/usr/bin/env python3
"""テスト用の偽 gh コマンド：SCENARIO（JSON）の Issue とコメントを返す。書き込み系は呼ばれたら失敗させる。"""
import json, os, sys
sc = json.load(open(os.environ["SCENARIO"]))
a = sys.argv[1:]
if a[:2] == ["issue", "list"]:
    print(json.dumps([{k: i[k] for k in ("number", "title", "body", "state")} for i in sc["issues"]]))
elif a[:2] == ["issue", "view"]:
    n = int(a[2]); i = next(x for x in sc["issues"] if x["number"] == n)
    print(json.dumps({"comments": [{"author": {"login": c[0]}, "body": c[1]} for c in i["comments"]]}))
else:
    sys.stderr.write("UNEXPECTED gh " + " ".join(a)); sys.exit(1)
