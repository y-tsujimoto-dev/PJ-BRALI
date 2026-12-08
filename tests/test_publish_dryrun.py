"""publish_post.py の投稿判定を、実際には投稿せずに（DRY_RUN）シナリオごとに動かして確かめる。
実行：python3 tests/test_publish_dryrun.py
"""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER, BOT = "y-tsujimoto-dev", "github-actions[bot]"
RECEIPT = "## OKを受け付けました\nInstagramとFacebookには…"


def issue(n, title, aid, state="OPEN", comments=()):
    data = {"date": "2026-12-11", "id": str(aid), "name": f"店{aid}", "url": "https://example.com/a",
            "images": ["https://example.com/1.jpg", "https://example.com/2.jpg"],
            "ig_caption": "IG", "fb_text": "FB", "x_text": "X"}
    return {"number": n, "title": title, "state": state, "comments": list(comments),
            "body": f"本文\n<!--DATA {json.dumps(data, ensure_ascii=False)} -->"}


T = "【投稿案】2026-12-11 店"
CASES = [
    # (名前, Issue一覧, 投稿済みの記事ID, 期待：投稿する記事ID or None)
    ("投稿案なし", [], [], None),
    ("試運転のIssue（#6）はOK＋受付があっても投稿しない", [issue(6, T, 100, comments=[(OWNER, "OK"), (BOT, RECEIPT)])], [], None),
    ("OKだけで受付コメントがない → 投稿しない", [issue(9, T, 101, comments=[(OWNER, "OK")])], [], None),
    ("受付コメントだけでオーナーのOKがない → 投稿しない", [issue(9, T, 102, comments=[(BOT, RECEIPT)])], [], None),
    ("他人のOK＋受付 → 投稿しない", [issue(9, T, 103, comments=[("someone", "OK"), (BOT, RECEIPT)])], [], None),
    ("OKなし（確認待ち）→ 投稿しない", [issue(9, T, 104)], [], None),
    ("投稿済みの記事 → 投稿しない（二重投稿防止）", [issue(9, T, 105, comments=[(OWNER, "OK"), (BOT, RECEIPT)])], ["105"], None),
    ("タイトルが【投稿済】→ 投稿しない", [issue(9, "【投稿済】2026-12-11 店", 106, comments=[(OWNER, "OK"), (BOT, RECEIPT)])], [], None),
    ("SKIP済み → 投稿しない", [issue(9, "【SKIP済】2026-12-11 店", 107, comments=[(OWNER, "SKIP")])], [], None),
    ("正常：開いたIssue・OK＋受付・未投稿 → 投稿する", [issue(9, T, 108, comments=[(OWNER, "OK"), (BOT, RECEIPT)])], [], "108"),
    ("閉じたIssue（OK＋受付・未投稿でも）→ 投稿しない", [issue(9, T, 109, "CLOSED", [(OWNER, "ok"), (BOT, RECEIPT)])], [], None),
    ("閉じたIssueと開いたIssueが混在 → 開いた方だけ投稿",
     [issue(9, T, 113, "CLOSED", [(OWNER, "OK"), (BOT, RECEIPT)]), issue(10, T, 114, comments=[(OWNER, "OK"), (BOT, RECEIPT)])], [], "114"),
    ("試運転の古いIssue（#2 OK済み）と本番のIssueが混在 → 本番だけ投稿",
     [issue(2, T, 8104, "CLOSED", [(OWNER, "OK")]), issue(9, T, 110, comments=[(OWNER, "OK"), (BOT, RECEIPT)])], [], "110"),
    ("対象外の古い投稿案があっても、次の正しい投稿案を見る",
     [issue(9, T, 111, "CLOSED", [(OWNER, "OK")]), issue(10, T, 112, comments=[(OWNER, "OK"), (BOT, RECEIPT)])], [], "112"),
]


def run(name, issues, posted, expect):
    work = tempfile.mkdtemp()
    shutil.copytree(os.path.join(ROOT, "scripts"), os.path.join(work, "scripts"))
    os.makedirs(os.path.join(work, "post"))
    shutil.copy(os.path.join(ROOT, "post", "config.json"), os.path.join(work, "post"))
    shutil.copy(os.path.join(ROOT, "post", "approved.csv"), os.path.join(work, "post"))
    if posted:
        with open(os.path.join(work, "post", "posted.csv"), "w", encoding="utf-8-sig") as f:
            f.write("投稿日,記事ID,店名,Instagram,Facebook,Issue\n" + "".join(f"2026-12-01,{p},x,OK,OK,1\n" for p in posted))
    bindir = os.path.join(work, "bin"); os.makedirs(bindir)
    os.symlink(os.path.join(ROOT, "tests", "fake_gh.py"), os.path.join(bindir, "gh"))
    json.dump({"issues": issues}, open(os.path.join(work, "scenario.json"), "w"))
    env = dict(os.environ, PATH=bindir + os.pathsep + os.environ["PATH"], SCENARIO=os.path.join(work, "scenario.json"),
               DRY_RUN="1", META_PAGE_TOKEN="dummy", FB_PAGE_ID="1", IG_USER_ID="2",
               GITHUB_REPOSITORY=f"{OWNER}/pj-brali", POST_DATE="")
    p = subprocess.run([sys.executable, "scripts/publish_post.py"], cwd=work, env=env, capture_output=True, text=True)
    out = p.stdout + p.stderr
    posted_ids = [l.split(":")[1].split()[0] for l in out.splitlines() if l.startswith("[DRY_RUN] WOULD POST Instagram")]
    got = posted_ids[0] if posted_ids else None
    wrote = os.path.exists(os.path.join(work, "post", "posted.csv")) and not posted
    ok = got == expect and p.returncode == 0 and not wrote and "Graph API への送信は禁止" not in out
    print(("OK  " if ok else "NG  ") + name + f"（期待={expect} 結果={got}）")
    if not ok:
        print(out)
    shutil.rmtree(work)
    return ok


results = [run(*c) for c in CASES]
print(f"\n{sum(results)}/{len(results)} 件 合格")
sys.exit(0 if all(results) else 1)
