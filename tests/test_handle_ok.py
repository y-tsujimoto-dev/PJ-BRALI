"""OK受付（handle_ok.py）のテスト：OKのときだけ「続けて投稿する」合図（post/ok_flag）が立つか。
実行：python3 tests/test_handle_ok.py（実際のGitHubやSNSには一切アクセスしない）
"""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = {"date": "2026-12-11", "id": "1", "name": "店", "url": "https://example.com/a", "images": [], "x_text": "X"}
FAKE = r'''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
if a[:2] == ["issue", "view"]:
    print(json.dumps({"body": os.environ["BODY"]}))
elif a[:2] == ["issue", "comment"]:
    open(os.environ["LOG"], "a").write("comment\n")
else:
    sys.exit(1)
'''
CASES = [("OK", True), ("ok", True), (" ＯＫ \n", True), ("SKIP", False), ("写真を変えたい", False), ("OKです", False)]
ok_all = True
for body, expect in CASES:
    w = tempfile.mkdtemp(); os.makedirs(f"{w}/post"); os.makedirs(f"{w}/bin")
    open(f"{w}/bin/gh", "w").write(FAKE); os.chmod(f"{w}/bin/gh", 0o755)
    env = dict(os.environ, PATH=f"{w}/bin" + os.pathsep + os.environ["PATH"], GITHUB_REPOSITORY="o/r", ISSUE_NUMBER="9",
               COMMENT_BODY=body, BODY="x\n<!--DATA " + json.dumps(DATA) + " -->", LOG=f"{w}/log")
    p = subprocess.run([sys.executable, f"{ROOT}/scripts/handle_ok.py"], cwd=w, env=env, capture_output=True, text=True)
    flag = os.path.exists(f"{w}/post/ok_flag"); commented = os.path.exists(f"{w}/log")
    ok = p.returncode == 0 and flag == expect and commented == expect
    ok_all &= ok
    print(("OK  " if ok else "NG  ") + f"コメント「{body.strip()}」→ 投稿の合図 {'あり' if flag else 'なし'}（期待：{'あり' if expect else 'なし'}）")
    if not ok:
        print(p.stdout, p.stderr)
    shutil.rmtree(w)
print("\n" + ("すべて合格" if ok_all else "不合格あり"))
sys.exit(0 if ok_all else 1)
