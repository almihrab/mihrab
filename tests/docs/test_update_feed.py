#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جدولُ حالاتٍ لـ`site/sitegen/update.py` [UPD-01] — الوقت، ومعرّفُ البناء، وما يُرفَض.

    python tests/docs/test_update_feed.py

لماذا جدولٌ لا الحارسُ وحده: ‏[UPD-01] في `check_site.py` يقيس المولِّدَ على **مانيفست الإصدار
الحاليّ**، وهو سليم: إصدارُه X.Y.Z، وإيداعُه كامل، وبصماتُه صغيرةُ الحروف، وأصلُه https، ومعرّفاتُه
معروفة، ووقتُه في ديسمبر. فكلُّ فرعٍ يرفض مانيفستًا فاسدًا يُحذف والحارسُ أخضر (قِيس: عشرُ طفراتٍ
كلُّها تنجو قبل هذا الجدول). وأخطرُها حسابُ يناير وفبراير في التقويم: عطبُه لا يظهر إلّا في أوّل إصدارٍ في يناير —
بعد أن نُشر على GitHub. هنا يُقاس كلُّ فرعٍ بحالته، والوقتُ مقابلَ `calendar.timegm` (لا في المولِّد:
‏[DET-01] يمنع وحداتِ الوقت فيه).
"""
import calendar
import copy
import hashlib
import os
import pathlib
import sys
import time

sys.dont_write_bytecode = True   # لا `__pycache__` في site/sitegen — [GEN-01] يرفضه
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
sys.path.insert(0, os.path.join(ROOT, "site"))
from sitegen.update import UpdateFeedError, _timestamp_ms, build_commit, build_feeds  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

REJ = UpdateFeedError   # «يُرفَض»
PAGE = "https://example.invalid/download/"

# ‏(الوقت، الوسم) — يُقابَل بـ`calendar.timegm`. يناير وفبراير، والقرونُ الكبيسة وغيرُها، وحدودُ اليوم.
TIMES = [
    ("1970-01-01T00:00:00Z", "epoch"),
    ("2000-02-29T12:00:00Z", "leap-400"),
    ("2024-02-29T00:00:00Z", "leap-4"),
    ("2027-01-15T08:46:18Z", "jan"),
    ("2027-02-28T23:59:59Z", "feb"),
    ("2026-03-01T00:00:00Z", "mar"),
    ("2026-12-31T23:59:59Z", "dec"),
    ("2100-03-01T00:00:00Z", "century"),
    ("2400-02-29T06:00:00Z", "leap-400"),
]
# ‏(الوقت، الوسم) — يُرفَض.
BAD_TIMES = [
    ("2100-02-29T00:00:00Z", "not-leap-100"),
    ("2026-02-29T00:00:00Z", "not-leap"),
    ("2026-04-31T00:00:00Z", "month-len"),
    ("2026-13-01T00:00:00Z", "month"),
    ("2026-00-10T00:00:00Z", "month"),
    ("2026-12-00T00:00:00Z", "day"),
    ("2026-12-10T24:00:00Z", "hour"),
    ("2026-12-10T08:60:00Z", "minute"),
    ("2026-12-10T08:46:60Z", "second"),
    ("2026-12-10T08:46:18", "no-z"),
    ("2026-12-10 08:46:18Z", "format"),
    ("٢٠٢٦-12-10T08:46:18Z", "arabic-digits"),
    ("", "empty"),
]

OK = {
    "version": "1.143.18259",
    "commit": "dac711df8aad9735e4a3435280ba83db50601072",
    "published": "2026-12-10T08:46:18Z",
    "origin": "https://github.com/o/r/releases/download/",
    "base": "v1.143.18259/",
    "assets": [
        {"id": "win-x64-setup", "file": "M-win-x64-setup.exe", "sha256": "a" * 64},
        {"id": "win-x64-zip", "file": "M-win-x64.zip", "sha256": "b" * 64},
        {"id": "win-arm64-setup", "file": "M-win-arm64-setup.exe", "sha256": "c" * 64},
        {"id": "linux-x64-deb", "file": "M.deb", "sha256": "d" * 64},
        {"id": "linux-x64-rpm", "file": "M.rpm", "sha256": "e" * 64},
        {"id": "mac-arm64", "file": "M.dmg", "sha256": "f" * 64},
    ],
}


def _with(**kw):
    m = copy.deepcopy(OK)
    m.update(kw)
    return m


def _asset(i, **kw):
    m = copy.deepcopy(OK)
    m["assets"][i].update(kw)
    return m


# ‏(المانيفست، الوسم) — يُرفَض كلٌّ منها.
BAD_MANIFESTS = [
    (_with(version="1.143.18259.1"), "four-part"),
    (_with(version="1.143"), "two-part"),
    (_with(version="١.١٤٣.١"), "arabic-digits"),
    (_with(commit="dac711d"), "short-commit"),
    (_with(commit="g" * 40), "commit-hex"),
    (_with(published=None), "no-published"),
    (_with(published="2100-02-29T00:00:00Z"), "published-range"),
    (_with(origin="http://github.com/o/r/releases/download/"), "http"),
    (_with(base="v1.143.18259"), "base-slash"),
    (_asset(0, sha256=None), "no-sha"),
    (_asset(0, sha256="A" * 64), "sha-upper"),
    (_asset(0, file=None), "no-file"),
    (_asset(0, file="M win-x64-setup.exe"), "file-space"),
    (_asset(0, file="محراب-setup.exe"), "file-arabic"),
    (_asset(0, file="M%20setup.exe"), "file-percent"),
    (_asset(0, file="." * 2), "file-dotdot"),
    (_with(base="v1/v2/"), "base-two-segments"),
    (_with(base="./"), "base-dot"),
    (_asset(3, id="linux-armhf-deb"), "unknown-arch"),
    (_asset(0, id="win-ia32-setup"), "unknown-arch"),
    (_asset(1, id="win-x64-msi"), "unknown-kind"),
    (_with(assets=OK["assets"] + [{"id": "win-x64-setup", "file": "Other.exe", "sha256": "9" * 64}]), "dup-path"),
]


def main():
    fails = []
    for t, tag in TIMES:
        want = calendar.timegm(time.strptime(t, "%Y-%m-%dT%H:%M:%SZ")) * 1000
        try:
            got = _timestamp_ms(t)
        except UpdateFeedError as e:
            got = "رُفض: %s" % e
        if got != want:
            fails.append("[UPD-01/time-%s] %s ⇐ %r، والمتوقَّع %d" % (tag, t, got, want))
    for t, tag in BAD_TIMES:
        try:
            got = _timestamp_ms(t)
        except UpdateFeedError:
            continue
        fails.append("[UPD-01/bad-time-%s] %r قُبل (%r)، والمتوقَّع الرفض" % (tag, t, got))

    # معرّفُ البناء كما يحسبه `version.sh`: ‏`echo 1.143.17878 | sha1sum` — قيمةٌ مقيسةٌ من بناءٍ حقيقيّ
    # (‏`product.json:commit` في VSCode-win32-x64)، لا محسوبةٌ هنا بالطريقة نفسها.
    if build_commit("1.143.17878") != "fc8440e432986f9c20999bdc0c6f5fa647194f80":
        fails.append("[UPD-01/build-commit] ‏build_commit('1.143.17878') = %s، والبناءُ يحمل fc8440e4…"
                     % build_commit("1.143.17878"))

    try:
        feeds = build_feeds(OK, PAGE)
    except UpdateFeedError as e:
        feeds = {}
        fails.append("[UPD-01/ok] المانيفستُ السليمُ رُفض: %s" % e)
    want_paths = {"stable/win32/x64/user/latest.json", "stable/win32/x64/archive/latest.json",
                  "stable/win32/arm64/user/latest.json", "stable/win32/arm64/archive/latest.json",
                  "stable/linux/x64/latest.json"}
    if feeds and set(feeds) != want_paths:
        fails.append("[UPD-01/paths] %s، والمتوقَّع %s" % (sorted(feeds), sorted(want_paths)))
    u = feeds.get("stable/win32/x64/user/latest.json", {})
    sha1 = hashlib.sha1(b"1.143.18259\n").hexdigest()
    if feeds and (u.get("version") != sha1 or u.get("sha256hash") != "a" * 64
                  or u.get("url") != "https://github.com/o/r/releases/download/v1.143.18259/M-win-x64-setup.exe"):
        fails.append("[UPD-01/user-feed] %r" % u)
    if feeds and feeds.get("stable/linux/x64/latest.json", {}).get("url") != PAGE:
        fails.append("[UPD-01/linux-page] %r" % feeds.get("stable/linux/x64/latest.json"))
    # ‏[UPD-02b] أرشيفُ arm64 بلا أصلِ أرشيف: نسخةٌ لم يثبّتها Inno تطلبه، فيُكتب برابط الصفحة.
    if feeds and feeds.get("stable/win32/arm64/archive/latest.json", {}).get("url") != PAGE:
        fails.append("[UPD-02b/arm64-archive] %r" % feeds.get("stable/win32/arm64/archive/latest.json"))
    if build_feeds(_with(version=None), PAGE) != {}:
        fails.append("[UPD-01/empty] إصدارٌ فارغٌ كتب تغذية")

    for m, tag in BAD_MANIFESTS:
        try:
            got = build_feeds(m, PAGE)
        except UpdateFeedError:
            continue
        except Exception as e:  # noqa: BLE001 — انهيارٌ بدل رسالة عطبٌ أيضًا
            fails.append("[UPD-01/bad-%s] انهار بـ%s بدل UpdateFeedError" % (tag, type(e).__name__))
            continue
        fails.append("[UPD-01/bad-%s] قُبل وكُتبت %d تغذية، والمتوقَّع الرفض" % (tag, len(got)))

    total = len(TIMES) + len(BAD_TIMES) + len(BAD_MANIFESTS) + 7
    if fails:
        print("❌ %d حالةً خاطئة من %d:" % (len(fails), total))
        for f in fails:
            print("   · %s" % f)
        return 1
    print("╚══ ✅ %d حالةً كما يُتوقَّع [UPD-01] ══╝" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
