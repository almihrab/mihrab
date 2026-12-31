#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""متى تُعَدّ الصفحةُ منجرفةً في `check_drift.py`؟ [DRIFT-01..07] — بلا شبكة.

الفحصُ الحيّ يعمل مجدولًا وبعد الدفع إلى main، ولا يُفشل التشغيل، فعطبُه لا يراه أحد. فيُشغَّل هنا `main()` نفسُه
على مجلّد محتوى مؤقّت، ونسخُ المنبع ثابتةٌ في هذا الملفّ، و`gh` والشبكةُ يُسقطان الاختبارَ إن طُلبا.

    python tests/docs/test_check_drift.py
"""
import base64
import contextlib
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_drift as cd  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

OLD = """---
ContentId: 1
DateApproved: 11/18/2026
MetaDescription: Themes.
---
# Themes

Ships with two themes.

DateApproved: 11/18/2026
"""
DATED = OLD.replace("11/18/2026", "12/15/2026", 1)
BODY_DATE = "\n\nDateApproved: 11/18/2026\n"

# (الوسم، ما تغيّر، النسخة المسجَّلة، النسخة الحاليّة، المنتظَر: None = مواكِبة، أو (زاد، نقص))
CASES = [
    ("DRIFT-01", "التاريخُ وحده", OLD, DATED, None),
    ("DRIFT-01", "التاريخُ وحده، وشهرُه ويومُه بخانةٍ واحدة", OLD.replace("11/18/2026", "9/2/2026", 1), DATED, None),
    ("DRIFT-02", "مسافةٌ بادئةٌ وحدها", OLD, OLD.replace("Ships", "  Ships"), (1, 1)),
    ("DRIFT-02", "التاريخُ وسطرٌ في المتن", OLD, DATED.replace("two", "four"), (1, 1)),
    ("DRIFT-02", "التاريخُ وسطرٌ في الترويسة", OLD, DATED.replace("Themes.", "Icons."), (1, 1)),
    ("DRIFT-02", "التاريخُ وسطرٌ زاد", OLD, DATED + "New.\n", (1, 0)),
    ("DRIFT-02", "المتنُ وحده", OLD, OLD.replace("two", "four"), (1, 1)),
    ("DRIFT-03", "سطرُ تاريخٍ في المتن لا الترويسة", OLD, OLD.replace(BODY_DATE, BODY_DATE.replace("11/18", "12/15")), (1, 1)),
    ("DRIFT-03", "سطرُ التاريخ حُذف", OLD, OLD.replace("DateApproved: 11/18/2026\n", "", 1), (0, 1)),
    ("DRIFT-03", "نصٌّ بعد التاريخ", OLD, DATED.replace("12/15/2026", "12/15/2026 draft"), (1, 1)),
    ("DRIFT-03", "قيمةٌ ليست تاريخًا", OLD, OLD.replace("11/18/2026", "pending", 1), (1, 1)),
    ("DRIFT-03", "حقلٌ آخر ينتهي بالاسم نفسه", OLD.replace("DateApproved", "OldDateApproved", 1),
     DATED.replace("DateApproved", "OldDateApproved", 1), (1, 1)),
    ("DRIFT-03", "سطرُ تاريخٍ ثانٍ في الترويسة", OLD.replace("MetaD", "DateApproved: 1/1/2026\nMetaD"),
     OLD.replace("MetaD", "DateApproved: 2/2/2026\nMetaD"), (1, 1)),
    ("DRIFT-03", "ملفٌّ بلا ترويسة", "DateApproved: 1/1/2026\n", "DateApproved: 2/2/2026\n", (1, 1)),
]
fails, passed = [], []


def expect(tag, cond, msg):
    if cond:
        passed.append(tag)
        print("  ✅ [%s] %s" % (tag, msg))
    else:
        fails.append("[%s] %s" % (tag, msg))


def no_network(*_a, **_k):
    raise AssertionError("الاختبارُ طلب الشبكة")


def reply(sha, text):
    # GitHub يكسر base64 أسطرًا، فكذلك هنا.
    return {"sha": sha, "content": base64.encodebytes(text.encode("utf-8")).decode("ascii")}


def run(pages):
    """يشغّل `main()` على صفحات {الاسم: (النسخة المسجَّلة، الحاليّة)}. و`None`: لا تُجلَب.

    ⇒ (الرمز، المطبوع، هل بقيت الملفّاتُ كما هي).
    """
    def api(path):
        for name, (old, new) in pages.items():
            if path == "repos/%s/contents/docs/%s.md?ref=main" % (cd.REPO, name):
                if new is None:
                    raise ValueError("HTTP 503")
                return reply(name + ("-old" if new == old else "-new"), new)
            if path == "repos/%s/git/blobs/%s-old" % (cd.REPO, name):
                return {"message": "Not Found"} if old is None else reply(name + "-old", old)
        raise AssertionError("طلبٌ غيرُ منتظَر: " + path)

    out = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp:
        page = '---\nsource_path: docs/%s.md\nsource_sha: "%s-old"\n---\nنصّ\n'
        for name in pages:
            with open(os.path.join(tmp, name + ".md"), "w", encoding="utf-8", newline="\n") as f:
                f.write(page % (name, name))
        cd.CONTENT, cd.api = tmp, api
        with contextlib.redirect_stdout(out):
            code = cd.main()
        kept = True
        for name in pages:
            with open(os.path.join(tmp, name + ".md"), encoding="utf-8") as f:
                kept = kept and f.read() == page % (name, name)
    return code, out.getvalue(), kept


def main():
    cd.subprocess.run = cd.urllib.request.urlopen = no_network
    sys.argv = ["check_drift.py"]

    code, out, _ = run({"a": (OLD, OLD)})
    expect("DRIFT-01", code == 0 and "1 مواكِبة، 0 منجرفة" in out and "تاريخُ الإصدار" not in out, "البصمةُ نفسُها: مواكِبة")
    for tag, what, old, new, want in CASES:
        assert old != new, what
        code, out, _ = run({"a": (old, new)})
        if want is None:
            good = code == 0 and "1 مواكِبة، 0 منجرفة" in out and "أصل 1 من المواكِبة إلّا تاريخُ الإصدار" in out
        else:
            good = code == 1 and "0 مواكِبة، 1 منجرفة" in out and "docs/a.md (أسطرٌ زادت: %d، ونقصت: %d)" % want in out
        expect(tag, good, "%s: %s" % (what, "مواكِبة" if want is None else "منجرفة، زادت %d ونقصت %d" % want))

    code, out, _ = run({"a": (None, DATED)})
    expect("DRIFT-04", code == 1 and "1 منجرفة" in out and "تعذّرت المقارنة" in out, "النسخةُ المسجَّلة لا تُجلَب: منجرفة")

    # كلُّ بابٍ مرّة، وبعده صفحةٌ منجرفة: من توقّف عند بابٍ لم يرَ ما بعده.
    moved = OLD.replace("two", "four")
    code, out, kept = run({"a": (None, DATED), "b": (OLD, DATED), "c": (OLD, None), "d": (OLD, moved), "e": (OLD, moved)})
    expect("DRIFT-05", code == 1 and "1 مواكِبة، 3 منجرفة، 0 ناقصة، 1 غير محقَّقة" in out, "صفحاتٌ معًا: كلٌّ في بابها")
    links = ["https://github.com/%s/commits/main/docs/%s.md\n" % (cd.REPO, n) in out for n in "abcde"]
    expect("DRIFT-05", links == [True, False, False, True, True], "رابطُ ما تغيّر تحت كلّ منجرفةٍ وحدها")
    expect("DRIFT-05", out.count("شغّل --seed") == 1, "الخطوةُ التالية مرّةً واحدة")
    expect("DRIFT-05", kept, "الفحصُ لا يكتب في الصفحات")

    code, out, _ = run({"a": (OLD, None)})
    expect("DRIFT-06", code == 0 and "0 مواكِبة، 0 منجرفة، 0 ناقصة، 1 غير محقَّقة" in out and "شغّل --seed" not in out,
           "المنبعُ لا يُبلَغ: غيرُ محقَّقة، بلا احمرار")

    # الصفحةُ الأصيلة: لا تُسأل الشبكةُ عنها ولا تُعدّ ناقصة، ولا يُقبَل معها منبع.
    for head, want, what in (("original: true\n", (0, "0 مواكِبة، 0 منجرفة، 0 ناقصة، 0 غير محقَّقة", "1 أصيلة"), "أصيلةٌ بلا منبع"),
                             ("original: true\nsource_path: docs/x.md\n", (1, "1 ناقصة", "original ومعه source_path —"), "أصيلةٌ لها منبع"),
                             ("original: true\nsource_sha: \"x\"\ntranslated_at: 2026-01-01\ndrift: major\n",
                              (1, "1 ناقصة", "original ومعه source_sha، translated_at، drift —"), "أصيلةٌ بقي فيها حقلُ ترجمة"),
                             ("description: نصّ\n", (1, "1 ناقصة", "لا source_path"), "لا هذه ولا تلك")):
        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "p.md"), "w", encoding="utf-8", newline="\n") as f:
                f.write("---\n" + head + "---\nنصّ\n")
            cd.CONTENT, cd.api = tmp, no_network
            with contextlib.redirect_stdout(buf):
                code = cd.main()
        out = buf.getvalue()
        expect("DRIFT-07", code == want[0] and want[1] in out and want[2] in out, what)

    if fails:
        print("\n❌ %d فشلت:" % len(fails))
        for f in fails:
            print("  - " + f)
        return 1
    print("\n✅ انجرافُ الترجمة: %d فحصًا" % len(passed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
