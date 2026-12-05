# -*- coding: utf-8 -*-
"""[WEB-11] نسخةُ الويب أصلًا في الإصدار: ‏`build/lib/web_tree.py` يحزم الشجرةَ الثابتة.

لا يُشغَّل إلّا في تغليف لينكس بعد ساعة بناء، فيُقاس هنا على شجرةٍ صغيرةٍ مصنوعة:
  • الحدودُ قبل الرفع: ملفٌّ فوق حدّ المضيف، وعددٌ فوقه، وشجرةٌ بلا index.html — يُرفض ولا يُكتب أرشيف.
  • الحتميّة: الشجرةُ نفسُها تعطي البايتاتِ نفسَها ولو اختلفت أزمنةُ الملفّات.
  • ما في الأرشيف = ما في الشجرة بلا الملفّات المنقَّطة، وكلُّ عضوٍ ملفٌّ بأذوناتٍ ومالكٍ ثابتة.

    python tests/static/test_web_tree.py
"""
import contextlib
import importlib.util
import io
import os
import pathlib
import sys
import tarfile
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
LIB = os.path.join(ROOT, "build", "lib")
spec = importlib.util.spec_from_file_location("_web_tree", os.path.join(LIB, "web_tree.py"))
wt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wt)
bad = ran = 0


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


TREE = {"index.html": b"<!doctype html>\n", "boot.js": b"boot()\n",
        "out/vs/workbench/workbench.web.main.internal.js": b"x" * 4096,
        "extensions/ar/package.json": b"{}\n", ".mihrab-built-at": b"2026-12-04T00:00:00Z\n",
        "extensions/ar/.npmrc": b"//registry.example/:_authToken=x\n",
        "extensions/ar/.mihrab-nls-orig.json": b"{}\n", "node_modules/.bin/x": b"x\n"}


def make(root, tree=TREE, mtime=1_700_000_000):
    for rel, body in tree.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
        os.utime(p, (mtime, mtime))
    return root


def run(*argv):
    """⇒ (رمزُ الخروج، الخطأ المطبوع)."""
    err = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
        rc = wt.main(list(argv))
    return rc, err.getvalue()


with tempfile.TemporaryDirectory() as t:
    a = make(os.path.join(t, "a"))
    b = make(os.path.join(t, "b"), mtime=1_800_000_000)
    pa, pb = os.path.join(t, "a.tar.gz"), os.path.join(t, "b.tar.gz")
    rc_a, err_a = run("pack", a, pa)
    rc_b, _ = run("pack", b, pb)
    # ورأسُ gzip بلا زمن (البايتات 4..8): الحزمتان تُكتبان في الثانية نفسِها، فتطابقُهما وحدَه لا يكفي.
    same = (rc_a == rc_b == 0 and open(pa, "rb").read() == open(pb, "rb").read()
            and open(pa, "rb").read()[4:8] == b"\0" * 4)
    report(same, "الحتميّة: الشجرةُ نفسُها بأزمنةٍ مختلفة ⇒ البايتاتُ نفسُها، ورأسُ gzip بلا زمن",
           repr((rc_a, rc_b, err_a, open(pa, "rb").read()[4:8])))

    with tarfile.open(pa, "r:gz") as tar:
        members = tar.getmembers()
        names = [m.name for m in members]
        bodies = {m.name: tar.extractfile(m).read() for m in members if m.isfile()}
    want = sorted(k for k in TREE if not any(p.startswith(".") for p in k.split("/")))
    report(names == want and all(bodies[k] == TREE[k] for k in want),
           "ما في الأرشيف = الشجرةُ بلا المنقَّط (شاهدُ البناء، ‏.npmrc، نسخُ الترقيع)، مرتّبًا", repr(names))
    report(all(m.isfile() and m.mode == 0o644 and m.uid == m.gid == 0 and m.mtime == 0
               and not m.uname and not m.gname for m in members),
           "كلُّ عضوٍ ملفٌّ بأذونات 644 ومالكٍ صفر وزمنٍ صفر",
           repr([(m.name, oct(m.mode), m.uid, m.mtime, m.uname) for m in members]))

    # التحقّقُ بعد الحزم يرى ما تغيّر: بايتٌ في ملفٍّ وملفٌّ جديد بعد الحزم.
    c = make(os.path.join(t, "c"))
    pc = os.path.join(t, "c.tar.gz")
    run("pack", c, pc)
    with open(os.path.join(c, "boot.js"), "wb") as f:
        f.write(b"boot(1)\n")
    make(c, {"late.js": b"late\n"})
    _v = wt.verify(pc, c)
    report(any("boot.js: محتواه في الأرشيف غيرُ ما في الشجرة" in x for x in _v)
           and any("الأسماءُ تخالف الشجرة" in x for x in _v),
           "التحقّقُ يرى بايتًا تغيّر وملفًّا زاد بعد الحزم", repr(_v))

    _verify = wt.verify
    try:
        wt.verify = lambda out, root: ["مزروع"]
        bad_out = os.path.join(t, "bad.tar.gz")
        rc, err = run("pack", a, bad_out)
        report(rc == 1 and not os.path.exists(bad_out) and "مزروع" in err,
               "تحقّقٌ فاشلٌ بعد الحزم ⇒ يُرفض ويُحذف الأرشيف", repr((rc, err)))
    finally:
        wt.verify = _verify

    # وصلةٌ رمزيّة تُقاس بلا وصلةٍ حقيقيّة (ويندوز لا يصنعها بلا صلاحيّة): يُبدَل كاشفُها وحده، فيمرّ
    # الكشفُ في files() على ملفٍّ وعلى مجلّد.
    _islink = wt.os.path.islink
    try:
        wt.os.path.islink = lambda p: p.endswith(os.sep + "boot.js") or p.endswith(os.sep + "out")
        rc, err = run("check", a)
    finally:
        wt.os.path.islink = _islink
    report(rc == 1 and "boot.js: وصلةٌ رمزيّة" in err and "out: وصلةٌ رمزيّة" in err,
           "وصلةٌ رمزيّة (ملفٌّ ومجلّد) في الشجرة ⇒ تُرفض", repr((rc, err)))

    host = make(os.path.join(t, "host"), {"index.html": b"<!doctype html>\n", "_headers": b"/*\n",
                                          "functions/x.js": b"x\n"})
    rc, err = run("check", host)
    report(rc == 1 and "_headers: يقرؤه المضيفُ إعدادًا" in err and "functions/x.js: يقرؤه المضيفُ إعدادًا" in err,
           "اسمٌ يقرؤه المضيفُ إعدادًا في الجذر، ملفًّا أو مجلّدًا ⇒ يُرفض",
           repr((rc, err)))

    _saved = wt.MAX_FILE, wt.MAX_FILES
    try:
        wt.MAX_FILE, wt.MAX_FILES = 4096, 4
        rc, err = run("check", a)
        report(rc == 0, "عند الحدّ تمامًا (ملفٌّ بحجم الحدّ، وعددٌ بالحدّ والشاهدُ لا يُعَدّ) ⇒ يمرّ", repr((rc, err)))
        wt.MAX_FILES = _saved[1]
        wt.MAX_FILE = 4095
        big = os.path.join(t, "big.tar.gz")
        rc, err = run("pack", a, big)
        report(rc == 1 and not os.path.exists(big) and "4096 بايتًا والحدُّ 4095" in err,
               "ملفٌّ فوق حدّ المضيف ⇒ يُرفض ولا يُكتب أرشيف", repr((rc, err)))
        wt.MAX_FILE = _saved[0]
        wt.MAX_FILES = 3
        rc, err = run("check", a)
        report(rc == 1 and "4 ملفًّا والحدُّ 3" in err, "عددُ ملفّاتٍ فوق حدّ المضيف ⇒ يُرفض (والشاهدُ لا يُعَدّ)",
               repr((rc, err)))
    finally:
        wt.MAX_FILE, wt.MAX_FILES = _saved

    noidx = make(os.path.join(t, "noidx"), {"boot.js": b"boot()\n"})
    rc, err = run("check", noidx)
    report(rc == 1 and "index.html" in err, "شجرةٌ بلا index.html ⇒ تُرفض", repr((rc, err)))

    rc, err = run("check", os.path.join(t, "nothing"))
    report(rc == 1 and "لا شجرة" in err, "مسارٌ لا شجرةَ فيه ⇒ يُرفض", repr((rc, err)))

TOTAL = 12
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
