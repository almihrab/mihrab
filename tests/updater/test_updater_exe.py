# -*- coding: utf-8 -*-
"""[UPD-09] أداةُ التحديث التي نبنيها (‏build/build_inno_updater.sh): نوافذُها عربيّة، وتبديلُها كأداة VSCodium.

الأداةُ تحذف نسخةَ محراب المثبَّتة وتضع الجديدةَ مكانها، فخطؤها يترك المستخدمَ بلا محراب. ورقعتُنا نصوصٌ وعرض،
وهذا يقيس ذلك على الملفّ التنفيذيّ نفسِه، بلا تثبيت محراب:

  ‏(١) الملفّ: لا اسمَ من أسماء VS Code فيه، ولا مكتبةَ يطلبها غيرُ ما يطلبه ملفُّ VSCodium وshell32 (مكتبةٌ تغيب ⇐ لا تبدأ).
  ‏(٢) التبديل: الأداتان على مجلّدَي تثبيتٍ متطابقَين في المسار نفسِه ⇐ رمزُ الخروج والشجرةُ بايتًا ببايت سواء؛
      ومنه التحديثُ الصامت (‏silent=true، حين يُغلَق محراب والتحديثُ جاهز).
  ‏(٣) الفشل: ملفٌّ يمسكه برنامجٌ آخر ⇐ نافذةُ إعادة المحاولة ثمّ نافذةُ الفشل، والنسخةُ المثبَّتةُ كما كانت؛
      وإن أُفلت الملفُّ ثمّ ضُغطت «إعادة المحاولة» ⇐ يتمّ التحديث. وفي الصامت: بلا نافذة تقدّم، و× كـ«إلغاء». ويُقاس غيابُ
      النافذة هنا لا في التبديل التامّ: ذاك ينتهي في أقلَّ من ثانية فتفوت نافذتُه من يبحث عنها.
  ‏(٤) النوافذ: عنوانُها ونصوصُها وأزرارُها عربيّة، من اليمين، فوق غيرها؛ ومسارُ السجلّ وحدَه لاتينيّ.

النوافذُ على سطح مكتبٍ لا يُرى (‏hidden_desktop.py). والفشلُ يستغرق دقيقة: الأداةُ تعيد المحاولةَ 16 مرّةً قبل أن تسأل.

    python tests/updater/test_updater_exe.py <inno_updater.exe> [--shots <مجلّد>] [--reference <ملفُّ VSCodium>]
"""
import argparse
import hashlib
import http.client
import json
import os
import pathlib
import re
import shutil
import struct
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")
if os.name != "nt":
    sys.exit("❌ أداةُ ويندوز: يُشغَّل هذا الاختبارُ على ويندوز")

from hidden_desktop import drive  # noqa: E402

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
PIN = json.load(open(os.path.join(ROOT, "upstream.json"), encoding="utf-8"))["innoUpdater"]
CAPTION, LABEL = "تحديث محراب", "جارٍ تحديث محراب..."
RETRY, CANCEL, CLOSE = "إعادة المحاولة", "إلغاء", "إغلاق"
FORBIDDEN = ("Visual Studio Code", "VS Code", "VSCode", "vscode-inno-updater", "Microsoft Corporation")

# صدرُ النصّ في نافذتَي الفشل، ولكلٍّ زرٌّ لا يكون في الأخرى: نافذةٌ بأزرارٍ بلا رسالةٍ تحمرّ
MESSAGE = {RETRY: "تعذر تبديل ملفات محراب أثناء التحديث.", CLOSE: "لم يكتمل تحديث محراب."}
LOG_LABEL = "التفاصيل في ملف السجل:"
KEPT = ("unins", "tools/", "appx/", "bootstrap/")       # ما لا تمسّه الأداةُ من مجلّد التثبيت (‏delete_existing_version)
SYSTEM = {"shell32.dll"}                                # في كلّ ويندوز: أيقونةُ الخطأ

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    bad += not ok
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or detail == "" else f" — {detail}"), flush=True)


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def imports(path):
    """أسماءُ المكتبات التي يطلبها ملفُّ PE عند بدئه."""
    b = open(path, "rb").read()
    pe = struct.unpack_from("<I", b, 0x3C)[0]
    nsec, optsize = struct.unpack_from("<H", b, pe + 6)[0], struct.unpack_from("<H", b, pe + 20)[0]
    opt = pe + 24
    dirs = opt + (96 if struct.unpack_from("<H", b, opt)[0] == 0x10B else 112)
    secs = [struct.unpack_from("<IIII", b, opt + optsize + 40 * i + 8) for i in range(nsec)]

    def off(rva):
        return next(rva - va + raw for vs, va, rs, raw in secs if va <= rva < va + max(vs, rs))

    at, names = off(struct.unpack_from("<I", b, dirs + 8)[0]), set()
    while True:
        name = struct.unpack_from("<I", b, at + 12)[0]
        if not name:
            return names
        names.add(b[off(name):b.index(b"\0", off(name))].decode().lower())
        at += 20


def fetch(url, dest, digest):
    """ينزّل ملفًّا ويقيس بصمتَه؛ وتنزيلٌ مبتورٌ يُعاد كالفاشل."""
    for left in (2, 1, 0):
        try:
            with urllib.request.urlopen(url, timeout=60) as r, open(dest, "wb") as f:
                shutil.copyfileobj(r, f)
            if sha256(dest) == digest:
                return
            raise OSError(f"بصمتُه ليست المثبَّتة: {sha256(dest)}")
        except (OSError, http.client.HTTPException) as e:
            if not left:
                sys.exit(f"❌ لم تُنزَّل أداةُ VSCodium في ثلاث محاولات: {e}")
            time.sleep(5)


def rename(src, dst):
    """ويندوز قد يمسك مجلّدًا لحظةً بعد خروج البرنامج (برنامجُ الحماية): يُعاد إلى خمس ثوانٍ."""
    for left in range(10, -1, -1):
        try:
            return os.rename(src, dst)
        except PermissionError:
            if not left:
                raise
            time.sleep(0.5)


def install_tree(app, uninstdat, tool):
    """مجلّدُ تثبيتٍ كما يتركه مثبِّتُ التحديث: النسخةُ القديمة، والجديدةُ في `_`، وسجلُّ المزيل.

    و`tools` الجديدُ في موضعه لا في `_`: ‏code.iss يكتبه هناك ليشغّل الأداةَ منه، والأداةُ لا تمسّه. ومنه تُشغَّل هنا.
    """
    files = {
        "Mihrab.exe": b"old exe", "gone.dll": b"only in the old one", "resources/app/main.js": b"old js",
        "resources/قديم/ملف.txt": b"old arabic", "tools/inno_updater.exe": open(tool, "rb").read(),
        "bin/mihrab.cmd": b"old cmd", "updating_version": b"1", "appx/a.appx": b"appx", "bootstrap/b.exe": b"bootstrap", "unins000.exe": b"uninstaller",
        "unins000.dat": uninstdat,
        "_/Mihrab.exe": b"new exe", "_/added.dll": b"only in the new one", "_/resources/app/main.js": b"new js",
        "_/bin/mihrab.cmd": b"new cmd",
        "_/resources/جديد/ملف.txt": b"new arabic",
    }
    for rel, data in files.items():
        path = os.path.join(app, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    return os.path.join(app, "tools", "inno_updater.exe")


def snapshot(app):
    return {os.path.relpath(os.path.join(d, f), app).replace(os.sep, "/"): sha256(os.path.join(d, f))
            for d, _, fs in os.walk(app) for f in fs}


def is_arabic(text):
    return bool(re.search(r"[\u0600-\u06ff]", text)) and not re.search(r"[A-Za-z]", text)


def check_windows(name, result, expected):
    """`expected`: لكلّ نافذةٍ أزرارُها (قائمةٌ فارغةٌ لنافذة التقدّم)."""
    wins = result["windows"]
    report(result["error"] is None and len(wins) == len(expected), f"{name}: {len(expected)} نافذة",
           result["error"] or [w["title"] for w in wins])
    for w, buttons in zip(wins, expected):
        names = [i["name"] for i in w["items"] if i["name"]]
        path = [n for n in names if re.fullmatch(r"[A-Z]:\\.*\\mihrab-updater-\d+\.log", n)]
        what = f"{name}، نافذةُ {'/'.join(buttons) or 'التقدّم'}"
        report(w["title"] == CAPTION and w["rtl"] and w["topmost"], f"{what}: عنوانُها «{CAPTION}»، من اليمين، فوق غيرها",
               (w["title"], w["rtl"], w["topmost"]))
        report(bool(names) and all(is_arabic(n) for n in names if n not in path), f"{what}: كلُّ ما فيها عربيّ", names)
        report(set(buttons) <= set(names), f"{what}: أزرارُها", names)
        said = [m for b, m in MESSAGE.items() if b in buttons]
        report(all(any(n.startswith(m) for n in names) for m in said), f"{what}: رسالتُها", names)
        report((LOG_LABEL in names) == (CLOSE in buttons) and len(path) == (CLOSE in buttons), f"{what}: مسارُ السجلّ حيث يُنتظر", names)
        if not buttons:
            report(names == [LABEL], f"{what}: السطرُ الذي أعطاه المثبِّتُ باقٍ", names)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("--reference")
    ap.add_argument("--shots")
    a = ap.parse_args()
    exe = os.path.abspath(a.exe)
    tmp = tempfile.mkdtemp(prefix="mihrab-updater-")
    shots = os.path.abspath(a.shots or os.path.join(tmp, "shots"))
    os.makedirs(shots, exist_ok=True)
    try:
        ref = os.path.abspath(a.reference) if a.reference else os.path.join(tmp, "reference.exe")
        if not a.reference:
            fetch(f"{PIN['repo']}/releases/download/{PIN['tag']}/inno_updater.exe", ref, PIN["releaseSha256"])
        if sha256(ref) != PIN["releaseSha256"]:
            sys.exit(f"❌ بصمةُ أداة VSCodium ليست المثبَّتة: {sha256(ref)}")

        print("── (١) الملفّ")
        data = open(exe, "rb").read()
        found = [f for f in FORBIDDEN if f.encode() in data or f.encode("utf-16-le") in data]
        report(not found, "لا اسمَ من أسماء VS Code فيه", found)
        report("Mihrab Updater".encode("utf-16-le") in data, "بياناتُه باسم محراب")
        extra = imports(exe) - imports(ref) - SYSTEM
        report(bool(imports(ref)) and not extra, "لا مكتبةَ يطلبها غيرُ ما تطلبه أداةُ VSCodium وshell32", sorted(extra))

        # سجلُّ مزيلٍ حقيقيٌّ من اختبارات الأداة، يضعه سكربتُ البناء بجوارها
        real = open(os.path.join(os.path.dirname(exe), "unins000.dat"), "rb").read()

        def update(name, tool, app, silent="false", **kw):
            args = [os.path.join(app, "Mihrab.exe"), silent, LABEL]
            return drive(tool, args, os.path.join(shots, name), **kw)

        def swap(name, uninstdat, silent="false"):
            """الأداتان في المسار نفسِه، فلا يدخل الفرقَ بينهما اختلافُ المسار."""
            out = []
            for tool, tag in ((ref, "reference"), (exe, "ours")):
                app = os.path.join(tmp, name, "app")
                placed = install_tree(app, uninstdat, tool)
                before = snapshot(app)
                r = update(f"{name}-{tag}", placed, app, silent)
                out.append((r, before, snapshot(app)))
                rename(app, os.path.join(tmp, name, tag))
            return out

        def failure(name, press, unlock=None, silent="false"):
            app = os.path.join(tmp, name, "app")
            placed = install_tree(app, real, exe)
            before = snapshot(app)
            r = update(name, placed, app, silent, press=press, lock=os.path.join(app, "gone.dll"), unlock=unlock, timeout=150)
            return r, before, snapshot(app)

        with ThreadPoolExecutor(7) as pool:
            jobs = {
                "swap": pool.submit(swap, "swap", real),
                "corrupt": pool.submit(swap, "corrupt", b"not an uninstall log"),
                "silent": pool.submit(swap, "silent", real, "true"),
                "cancel": pool.submit(failure, "cancel", [CANCEL, CLOSE]),
                "silent-cancel": pool.submit(failure, "silent-cancel", ["[X]", "[X]"], None, "true"),
                "retry": pool.submit(failure, "retry", [RETRY], RETRY),
                "gui": pool.submit(drive, exe, ["--gui", LABEL, "10"], os.path.join(shots, "progress"), timeout=60),
            }
            got = {k: j.result() for k, j in jobs.items()}

        print("── (٢) التبديل كأداة VSCodium")
        for name, what in (("swap", "تحديثٌ تامّ"), ("corrupt", "وسجلُّ المزيل تالف"), ("silent", "صامت")):
            (r0, before0, after0), (r1, before, after1) = got[name]
            report(r0["exit"] == 0 and r1["exit"] == 0, f"{what}: الأداتان تخرجان بـ0", (r0["exit"], r1["exit"], r1["error"]))
            tool = "tools/inno_updater.exe"          # ملفُّ الأداة نفسِها: يختلف بين الاثنتين، وكلٌّ كما كان
            report((after0.pop(tool, None), after1.pop(tool, None)) == (before0.pop(tool), before.pop(tool)),
                   f"{what}: الأداةُ في موضعها كما كانت")
            report(after0 == after1, f"{what}: الشجرتان سواءٌ بايتًا ببايت",
                   sorted(set(after0.items()) ^ set(after1.items())))
            new = {k[2:]: v for k, v in before.items() if k.startswith("_/")}
            report({k: v for k, v in after1.items() if not k.startswith(KEPT)} == new,
                   f"{what}: الباقي ملفّاتُ النسخة الجديدة وحدَها", sorted(after1))
            report({k for k in after1 if k.startswith(KEPT)} == {k for k in before if k.startswith(KEPT)},
                   f"{what}: وما لا يخصّ النسخةَ باقٍ", sorted(after1))
        report(got["swap"][1][1]["unins000.dat"] != got["swap"][1][2]["unins000.dat"], "وسجلُّ المزيل عُدِّل فعلًا (الشاهد)")

        print("── (٣) الفشل، وملفٌّ يمسكه برنامجٌ آخر")
        r, before, after = got["cancel"]
        report(r["exit"] == 1, "الإلغاء: رمزُ الخروج 1", r["exit"])
        report(before == after, "الإلغاء: النسخةُ المثبَّتةُ كما كانت", sorted(set(before.items()) ^ set(after.items())))
        check_windows("الإلغاء", r, [[], [RETRY, CANCEL], [CLOSE]])
        r, before, after = got["silent-cancel"]
        report(r["exit"] == 1 and before == after, "صامت، و× في النافذتين: رمزُ الخروج 1 والنسخةُ كما كانت",
               (r["exit"], sorted(set(before.items()) ^ set(after.items()))))
        check_windows("صامت", r, [[RETRY, CANCEL], [CLOSE]])
        r, before, after = got["retry"]
        report(r["exit"] == 0 and "gone.dll" not in after and "added.dll" in after,
               "أُفلت الملفُّ ثمّ «إعادة المحاولة»: تمّ التحديث", (r["exit"], sorted(after)))
        check_windows("الإعادة", r, [[], [RETRY, CANCEL]])

        print("── (٤) نافذةُ التقدّم")
        check_windows("التقدّم", got["gui"], [[]])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{ran - bad}/{ran} {'✅' if not bad else '❌'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
