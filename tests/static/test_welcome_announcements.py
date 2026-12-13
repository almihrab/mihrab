# -*- coding: utf-8 -*-
"""[SIGN-04] لوحُ الترحيب بلا طلبِ إعلاناتٍ من الشبكة، ولا قسمِ إعلاناتٍ فارغ.

  ‏(١) ‏`patch_welcome_announcements.py` على شجرة VSCodium من لقطة L1 لكلّ نظام، بنهايات LF وCRLF: لا يبقى
      ‏`announcements-extra` ولا `extraAnnouncements`، والبيانُ من القائمة المدمجة، وسطرا reset في العمود الأيمن
      لا يضعان قائمةَ الإعلانات إلّا حين لا تكون فارغة، والوسمُ في الملفَّين، والمرّةُ الثانيةُ لا تغيّر — **وكلُّ
      سطرٍ حُذف من الكتلتين**.
  ‏(٢) ما لا يُرقَّع: VS Code النقيّ (لا كتلةَ لأنّ الرقعةَ من VSCodium)، والكتلةُ مكرَّرة أو غائبة، ورابطُ
      الإعلانات مرّتين، والإعدادُ مكرَّر أو غائب، وقارئٌ ثانٍ للإعداد خارج الكتلة، ونصفُ ترقيع — كلُّها فشلٌ بلا كتابة.
  ‏(٣) بوّابة (ي-4) في build.sh: في المستوى الأعلى بعد ضبط مجلّدات الحزم، وتُشغَّل بخيارات build.sh على حزمٍ
      مصنوعة: النظيفةُ تمرّ، والطلبُ أو الإعدادُ في أيّ حزمةٍ يُسقط، وحزمةٌ غائبةٌ أو بلا لوح الترحيب تُسقط
      (لا «نظيفةٌ» على لا شيء).

    python tests/static/test_welcome_announcements.py
"""
import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")


def _load(name, path):
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.dont_write_bytecode = _dwb


P = _load("_welcome_announcements", os.path.join(ROOT, "build", "patch_welcome_announcements.py"))
VT = _load("_vscodium_tree", os.path.join(ROOT, "tests", "apply", "vscodium_tree.py"))
TS, CONTRIB = P.FILES

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


def _pristine(rel):
    with open(os.path.join(SNAP, *rel.split("/")), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def _vscodium(os_name):
    return VT.build_from_snapshot(SNAP, ROOT, list(P.FILES), _pristine, os_name)


def _removed_lines(before, after):
    """الأسطرُ التي في `before` وليست في `after` (بعدّها)، بترتيبها."""
    import difflib
    return [l[2:] for l in difflib.ndiff(before.split("\n"), after.split("\n")) if l.startswith("- ")]


# ── (١) على شجرة VSCodium ─────────────────────────────────────────────────────
print("── (١) المرقِّعُ على شجرة VSCodium من اللقطة ──")
for os_name in VT.OSES:
    trees = _vscodium(os_name)
    ts0, co0 = trees[TS], trees[CONTRIB]
    report(ts0 is not None and "announcements-extra.json" in ts0 and "extraAnnouncements" in (co0 or ""),
           f"[{os_name}] شجرةُ VSCodium فيها الطلبُ والإعداد (وإلّا لا يُقاس شيء)")
    if ts0 is None or co0 is None:
        continue
    for eol in ("\n", "\r\n"):
        tag = f"[{os_name}·{'CRLF' if eol != chr(10) else 'LF'}]"
        ts_in, co_in = ts0.replace("\n", eol), co0.replace("\n", eol)
        ts, why_ts = P.apply_text(TS, ts_in)
        co, why_co = P.apply_text(CONTRIB, co_in)
        report(why_ts is None and why_co is None, f"{tag} طبَّق الملفَّين", f"{why_ts} · {why_co}")
        if ts is None or co is None:
            continue
        both = ts + co
        report(not any(g in both for g in P.GONE), f"{tag} لا announcements-extra ولا extraAnnouncements")
        report("fetch(" not in ts and "raw.githubusercontent" not in ts, f"{tag} لا fetch ولا وجهةَ GitHub في الملفّ")
        report(ts.count(P.MARK) == 2 and co.count(P.MARK) == 1, f"{tag} الوسمُ في موضعَيه وفي الإعداد",
               f"{ts.count(P.MARK)} · {co.count(P.MARK)}")
        report("this.announcementData ??= BUILTIN_ANNOUNCEMENTS;" + eol + eol
               + "\t\tannouncementList.setEntries(this.announcementData);" in ts,
               f"{tag} البيانُ من القائمة المدمجة، قبل setEntries مباشرةً")
        report("const announcementElements = announcementList.itemCount ? [announcementList.getDomElement()] : [];" in ts
               and "reset(rightColumn, gettingStartedList.getDomElement(), ...announcementElements);" in ts
               and "reset(rightColumn, ...announcementElements);" in ts
               and "announcementList.getDomElement());" not in ts,
               f"{tag} العمودان لا يضعان القائمةَ إلّا حين ليست فارغة")
        out = ts + co
        same_eol = ("\r" not in out) if eol == "\n" else (out.count("\n") == out.count("\r\n"))
        report(same_eol, f"{tag} نهاياتُ الأسطر كما دخلت")
        # ما حُذف هو الكتلتان وحدهما: الأسطرُ المحذوفة من الملفّ الأوّل بين `if (!this.announcementData)` وإغلاقها
        # وسطرا reset، ومن الثاني كتلةُ الإعداد. وجارا الإعداد باقيان.
        gone_ts = _removed_lines(ts_in.replace(eol, "\n"), ts.replace(eol, "\n"))
        start = ts0.index("\t\tif (!this.announcementData) {")
        block = ts0[start:ts0.index("\n\n\t\tannouncementList.setEntries(", start)].split("\n")
        resets = [l for l in ts0.split("\n") if "reset(rightColumn" in l and "announcementList.getDomElement()" in l]
        report(sorted(gone_ts) == sorted(block + resets), f"{tag} لم يُحذف من gettingStarted.ts غيرُ كتلة الجلب وسطرَي reset",
               [l for l in gone_ts if l not in block + resets][:3])
        gone_co = _removed_lines(co_in.replace(eol, "\n"), co.replace(eol, "\n"))
        report(len(gone_co) == 7 and gone_co[0].strip().startswith("'workbench.welcomePage.extraAnnouncements'")
               and "'workbench.welcomePage.walkthroughs.openOnInstall'" in co and "'workbench.startupEditor'" in co,
               f"{tag} لم يُحذف من الإسهام غيرُ الإعداد (7 أسطر)، وجاراه باقيان", gone_co[:2])
        again_ts, w1 = P.apply_text(TS, ts)
        again_co, w2 = P.apply_text(CONTRIB, co)
        report(w1 == "skip" and w2 == "skip" and again_ts == ts and again_co == co, f"{tag} المرّةُ الثانيةُ لا تغيّر")

# ── (٢) ما لا يُرقَّع ─────────────────────────────────────────────────────────
print("── (٢) ما لا يُرقَّع: فشلٌ بلا كتابة ──")
trees = _vscodium("windows")
ts0, co0 = trees[TS], trees[CONTRIB]
fetch_start = ts0.index("\t\tif (!this.announcementData) {")
fetch_end = ts0.index("\n\n\t\tannouncementList.setEntries(", fetch_start) + 1
fetch_block = ts0[fetch_start:fetch_end]
set_start = co0.index("\t\t'workbench.welcomePage.extraAnnouncements': {")
set_end = co0.index("\t\t'workbench.startupEditor': {", set_start)
set_block = co0[set_start:set_end]
CASES = [
    ("VS Code النقيّ: لا كتلةَ جلبٍ لأنّ الرقعةَ من VSCodium", TS, _pristine(TS), "أسقطت الميزة"),
    ("VS Code النقيّ: لا إعداد", CONTRIB, _pristine(CONTRIB), "أسقطت الميزة"),
    ("قارئٌ ثانٍ للإعداد خارج كتلة الجلب", TS,
     ts0.replace("\tprivate buildStartList()",
                 "\tprivate x = this.configurationService.getValue('workbench.welcomePage.extraAnnouncements');\n"
                 "\tprivate buildStartList()"), "بقي بعد الترقيع"),
    ("كتلةُ الجلب مرّتين", TS, ts0.replace(fetch_block, fetch_block + "\n" + fetch_block), "كتلةُ الجلب"),
    ("كتلةُ الجلب لا تسبق setEntries", TS,
     ts0.replace("\n\t\tannouncementList.setEntries(this.announcementData);", "\n\t\tvoid 0;\n\t\tannouncementList.setEntries(this.announcementData);"),
     "كتلةُ الجلب"),
    ("رابطُ الإعلانات مرّتين (طلبٌ ثانٍ في الملفّ)", TS,
     ts0.replace("\tprivate buildStartList()", "\t// announcements-extra.json\n\tprivate buildStartList()"), "announcements-extra.json"),
    ("سطرُ reset بالقائمة غائب", TS,
     ts0.replace("reset(rightColumn, announcementList.getDomElement());", "reset(rightColumn);"), "عمودُ الإعلانات وحدها"),
    ("قائمةُ الإعلانات تُبنى مرّتين", TS,
     ts0.replace("\t\tconst announcementList = await this.buildAnnouncementList();\n",
                 "\t\tconst announcementList = await this.buildAnnouncementList();\n" * 2), "قائمةُ الإعلانات الفارغة"),
    ("الإعدادُ مرّتين", CONTRIB, co0.replace(set_block, set_block + set_block), "الإعداد"),
    ("الإعدادُ بلا إغلاقٍ في موضعه", CONTRIB, co0.replace(set_block, set_block.replace("\t\t},\n", "\t\t}\n")), "الإعداد"),
    ("نصفُ ترقيع: الوسمُ والطلبُ معًا", TS, "// " + P.MARK + "\n" + ts0, "نصفُ ترقيع"),
    ("نصفُ ترقيع: الوسمُ والإعدادُ معًا", CONTRIB, "// " + P.MARK + "\n" + co0, "نصفُ ترقيع"),
    ("نصفُ ترقيع: الوسمُ وسطرُ reset القديم معًا", TS,
     P.apply_text(TS, ts0)[0].replace("reset(rightColumn, ...announcementElements);",
                                       "reset(rightColumn, announcementList.getDomElement());"), "نصفُ ترقيع"),
]
for label, rel, text, expect in CASES:
    new, why = P.apply_text(rel, text)
    report(new is None and why and expect in why, label, why)

# وعلى القرص: ملفٌّ يفشل لا يُكتَب، والمرقِّعُ يخرج بـ1، ولا يبقى .tmp.
tmp = tempfile.mkdtemp(prefix="mihrab_sign04_")
try:
    for rel, text in ((TS, _pristine(TS)), (CONTRIB, co0)):
        p = os.path.join(tmp, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "build", "patch_welcome_announcements.py"), tmp],
                       capture_output=True, text=True, encoding="utf-8")
    with open(os.path.join(tmp, *TS.split("/")), encoding="utf-8", newline="") as f:
        ts_after = f.read()
    leftovers = [n for _d, _s, fs in os.walk(tmp) for n in fs if n.endswith(".tmp")]
    report(r.returncode == 1 and ts_after == _pristine(TS) and "[SIGN-04]" in r.stderr and not leftovers,
           "على القرص: ملفٌّ بلا كتلةٍ يُسقط المرقِّعَ (خرج 1) ولا يُكتَب، ولا يبقى .tmp",
           f"خرج {r.returncode} · {r.stderr.strip()[:120]}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ── (٣) بوّابة (ي-4) في build.sh ─────────────────────────────────────────────
print("── (٣) بوّابةُ الحزمة (ي-4) تُشغَّل ──")
with open(os.path.join(ROOT, "build", "build.sh"), encoding="utf-8") as f:
    sh = f.read()
m = re.search(r"^# ── \(ي-4\).*?\n(.*?^done\n)", sh, re.M | re.S)
report(bool(m), "كتلةُ (ي-4) موجودةٌ في build.sh")
bash = shutil.which("bash")
if m and not bash:
    report(False, "لا bash لتشغيل الكتلة")
elif m:
    gate = m.group(1)
    # ‏موضعُها: في المستوى الأعلى (لا داخل شرطٍ أو دالّة)، وبعد آخر إسنادٍ لمجلّدات الحزم الثلاثة.
    sys.path.insert(0, os.path.join(ROOT, "tests", "static"))
    from lint_checks._sh import _sh_block_depths  # noqa: E402
    lines = sh.split("\n")
    head = sh[:m.start()].count("\n")
    _end, depths, _neg = _sh_block_depths(sh)
    gate_lines = gate.split("\n")
    loop = head + 1 + next(i for i, l in enumerate(gate_lines) if l.startswith("for _bundle"))
    report(depths[head] == 0 and depths[loop] == 0, "الكتلةُ في المستوى الأعلى من build.sh (لا داخل شرطٍ أو دالّة)",
           f"{depths[head]} · {depths[loop]}")
    last = max(i for i, l in enumerate(lines) if re.match(r"\s*(APP_DIR|WEB_DIR|STATIC_DIR)=", l))
    report(last < head, "الكتلةُ بعد آخر إسنادٍ لـAPP_DIR وWEB_DIR وSTATIC_DIR", f"السطر {last + 1} بعدها")
    # ‏مساراتُ الحزم: جدولٌ **مقيسٌ** على مخرَجٍ حقيقيّ (1.143.17878)، لا منسوخٌ من build.sh. والشجرتان مختلفتان:
    # حزمةُ `vscode-reh-web-*` ليست في موضع حزمة `vscode-web`. كانت البوّابتان تقرآن الثانيةَ في الشجرتين
    # وتتخطّيان الغائبة، فلم تُقرأ حزمةُ reh-web قطّ.
    MEASURED = {
        "_DESKTOP_BUNDLE": "out/vs/workbench/workbench.desktop.main.js",
        "_REH_WEB_BUNDLE": "out/vs/code/browser/workbench/workbench.js",
        "_STATIC_BUNDLE": "out/vs/workbench/workbench.web.main.internal.js",
    }
    defs = dict(re.findall(r'^(_(?:DESKTOP|REH_WEB|STATIC)_BUNDLE)="([^"]+)"$', sh[:m.start()], re.M))
    report(defs == MEASURED, "مساراتُ الحزم في build.sh هي المقيسةُ على بناءٍ حقيقيّ (‏reh-web غيرُ vscode-web)", defs)
    prelude = "".join(f'{k}="{v}"\n' for k, v in defs.items())
    DESK, WEB, STATIC = MEASURED["_DESKTOP_BUNDLE"], MEASURED["_REH_WEB_BUNDLE"], MEASURED["_STATIC_BUNDLE"]
    # ‏وعلى المخرَج الحقيقيّ إن وُجد (محلّيًّا: ‏.upstream بعد بناء، أو ‏MIHRAB_UPSTREAM_DIR): الحزمةُ في موضعها وفيها اللوح.
    # ‏في CI لا مخرَج هنا، والقياسُ الحاسمُ هو البوّابةُ نفسُها في وظيفة البناء: حزمةٌ في غير موضعها تُسقطه.
    up = os.environ.get("MIHRAB_UPSTREAM_DIR") or os.path.join(ROOT, ".upstream")
    real = [(os.path.join(up, "vscode-web"), STATIC)]
    real += [(os.path.join(up, n), WEB) for n in sorted(os.listdir(up)) if n.startswith("vscode-reh-web-")] \
        if os.path.isdir(up) else []
    real = [(d, rel) for d, rel in real if os.path.isdir(d)]
    for d, rel in real:
        p = os.path.join(d, *rel.split("/"))
        ok = os.path.isfile(p)
        if ok:
            with open(p, "rb") as f:
                ok = b'"gettingStartedPage"' in f.read()
        report(ok, f"على المخرَج الحقيقيّ: {os.path.basename(d)}/{rel} موجودةٌ وفيها لوحُ الترحيب")
    if not real:
        print("  ⏭️  لا مخرَجَ بناءٍ محلّيّ (‏.upstream أو MIHRAB_UPSTREAM_DIR) — تقيسه بوّابةُ وظيفة البناء")

    def run_gate(files, web=False, static=False):
        d = tempfile.mkdtemp(prefix="mihrab_sign04_gate_")
        try:
            for rel, body in files.items():
                p = os.path.join(d, *rel.split("/"))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8") as f:
                    f.write(body)
            env = dict(os.environ, APP_DIR=d.replace("\\", "/") + "/app")
            env.pop("WEB_DIR", None)
            env.pop("STATIC_DIR", None)
            if web:
                env["WEB_DIR"] = d.replace("\\", "/") + "/web"
            if static:
                env["STATIC_DIR"] = d.replace("\\", "/") + "/static"
            r = subprocess.run([bash, "-c", "set -euo pipefail\n" + prelude + gate], env=env, capture_output=True, text=True, encoding="utf-8")
            return r.returncode, r.stderr
        finally:
            shutil.rmtree(d, ignore_errors=True)

    PAGE = 'static{this.ID="gettingStartedPage"}'
    CLEAN = PAGE + "x.announcementData??=y;"
    BAD = PAGE + 'fetch(`https://raw.githubusercontent.com/o/r/${b}/announcements-extra.json`)'
    SETTING = PAGE + '"workbench.welcomePage.extraAnnouncements":{type:"boolean"}'
    GATE = [
        ("الحزمُ الثلاث نظيفة ⇒ تمرّ", {"app/" + DESK: CLEAN, "web/" + WEB: CLEAN, "static/" + STATIC: CLEAN}, True, True, 0, ""),
        ("سطحُ المكتب وحدَه نظيف ⇒ تمرّ", {"app/" + DESK: CLEAN}, False, False, 0, ""),
        ("الطلبُ في حزمة سطح المكتب ⇒ تُسقط", {"app/" + DESK: BAD}, False, False, 1, "patch_welcome_announcements"),
        ("الإعدادُ وحدَه في حزمة سطح المكتب ⇒ تُسقط", {"app/" + DESK: SETTING}, False, False, 1, "patch_welcome_announcements"),
        ("الطلبُ في حزمة الويب ⇒ تُسقط", {"app/" + DESK: CLEAN, "web/" + WEB: BAD}, True, False, 1, "web"),
        ("حزمةُ الويب في موضع حزمة الثابتة ⇒ تُسقط (موضعان مختلفان)", {"app/" + DESK: CLEAN, "web/" + STATIC: CLEAN},
         True, False, 1, "لا حزمةَ"),
        ("الطلبُ في الحزمة الثابتة ⇒ تُسقط", {"app/" + DESK: CLEAN, "static/" + STATIC: BAD}, False, True, 1, "static"),
        ("لا حزمةَ سطح مكتب ⇒ تُسقط (لا «نظيفة» على لا شيء)", {"web/" + WEB: CLEAN}, True, False, 1, "workbench.desktop.main.js"),
        ("‏WEB_DIR مضبوطٌ بلا حزمة ⇒ تُسقط", {"app/" + DESK: CLEAN}, True, False, 1, "لا حزمةَ"),
        ("‏STATIC_DIR مضبوطٌ بلا حزمة ⇒ تُسقط", {"app/" + DESK: CLEAN}, False, True, 1, "لا حزمةَ"),
        ("حزمةٌ بلا لوح الترحيب ⇒ تُسقط (البوّابةُ تقرأ ملفًّا لا يحويه)", {"app/" + DESK: "x.y=1;"}, False, False, 1,
         "لوحُ الترحيب ليس في"),
    ]
    for label, files, web, static, code, needle in GATE:
        rc, err = run_gate(files, web, static)
        report(rc == code and needle in err, label, f"خرج {rc} · {err.strip()[:100]}")

print(f"─── {ran - bad}/{ran} نجحت ───")
sys.exit(1 if bad else 0)
