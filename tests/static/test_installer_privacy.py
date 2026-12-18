# -*- coding: utf-8 -*-
"""[INS-PRIV] صفحةُ الخصوصيّة في مثبِّت ويندوز، من `network.json`.

  ‏(١) ‏`summary()`: ما يتّصل دون أن تطلب ثمّ بعد إذنك، **على ويندوز وحدَه** وبترتيب الملفّ، ولكلٍّ ما يوقفه بجملة
      ‏`network.off_text` نفسِها؛ ولا يُسرد ما يتّصل حين تطلبه. ثمّ ما يكشفه كلُّ اتّصال، ورابطُ صفحة الموقع (التي
      يبنيها مولِّدُ الموقع فعلًا). والعربيّةُ بلا حركات، وتبقى الشدّةُ وتنوينُ الفتح.
  ‏(٢) ‏`rtf()`: ‏ASCII، أقواسُه متوازنة، كلُّ فقرةٍ باتّجاهها، ونصُّها المرئيُّ هو `summary()` كلُّه.
  ‏(٣) المرقِّع على لقطة `code.iss`، بنهايات LF وCRLF: سطرُ `InfoBeforeFile` مرّةً في `[Setup]` بعد `WizardStyle`،
      والصفحةُ = ‏`rtf()`، والمرّةُ الثانية لا تغيّر. والرفضُ (مرساةٌ غائبة، صفحةُ معلوماتٍ في المنبع، ‏`network.json`
      بشكلٍ مرفوض) لا يكتب **شيئًا**. وحين يحضر ISCC على ويندوز يُصرَّف به سكربتٌ بالسطر المرقَّع وبالصفحة.
  ‏(٤) عنوانُ الصفحة وسطراها بالعربيّة في `patch_installer_arabic.py`.

    python tests/static/test_installer_privacy.py
"""
import copy
import io
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unicodedata

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
BUILD = os.path.join(ROOT, "build")
SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")
PATCHER = os.path.join(BUILD, "patch_installer_privacy.py")
REQUIRE = os.environ.get("MIHRAB_REQUIRE_UPSTREAM") == "1"

_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
import importlib.util  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location("_" + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


patch = _load("patch_installer_privacy", PATCHER)
ar = _load("patch_installer_arabic", os.path.join(BUILD, "patch_installer_arabic.py"))
network, urls = patch.network, patch.urls
sys.dont_write_bytecode = _dwb
bad = ran = 0


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


def _rw(path, text=None):
    if text is None:
        return io.open(path, encoding="utf-8", newline="").read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    io.open(path, "w", encoding="utf-8", newline="").write(text)


def _run(tree):
    r = subprocess.run([sys.executable, "-B", PATCHER, tree], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


DATA = network.load()
URL = urls.get("site") + "privacy/"
# الحركاتُ والسكونُ وتنوينا الضمّ والكسر؛ لا الشدّةُ ولا تنوينُ الفتح.
HARAKAT = re.compile("[\u064C\u064D\u064E\u064F\u0650\u0652]")

# ── (١) الخلاصة ──
out = patch.summary(DATA)
kinds = [k for k, _ in out]
items = [t for k, t in out if k == "item"]
want = []
for cls in ("automatic", "after_consent"):
    for c in DATA["connections"]:
        if c["class"] == cls and "win" in c["platforms"]:
            want.append(HARAKAT.sub("", c["title"] + " \u2014 " + network.off_text(c["off"], code=lambda v: v.strip('"'))))
report(items == want, "البنود = ما يتّصل دون أن تطلب ثمّ بعد إذنك على ويندوز، بترتيب network.json، وما يوقف كلًّا",
       "\n      " + "\n      ".join(items))
report(len(want) >= 2 and all("\u2014" in t for t in items), "لكلّ بندٍ ما يوقفه (‏network.json يشترطه للصنفين)")
report(not any('"' in t for t in items), "القيمُ بلا علامتَي تنصيص (‏update.mode على none): تنقلبان بين اللاتينيّة والعربيّة",
       " · ".join(t for t in items if '"' in t))
report(patch.WHERE in [t for k, t in out if k == "para"] and all(w in patch.WHERE for w in ("«ملف»", "«التفضيلات»", "«الإعدادات»")),
       "سطرٌ يقول أين الإعدادات، بأسماء القوائم")
on_request = [HARAKAT.sub("", c["title"]) for c in DATA["connections"] if c["class"] == "on_request"]
report(not any(t.split(" \u2014 ")[0] in on_request for t in items), "ما يتّصل حين تطلبه لا يُسرد بندًا (الصفحةُ تحيل إليه)")
texts = [t for _, t in out]
report(HARAKAT.sub("", DATA["every_connection"]) in texts, "ما يكشفه كلُّ اتّصالٍ في الصفحة")
report(not any(HARAKAT.search(t) for t in texts), "العربيّةُ بلا حركاتٍ (كنصوص المعالج)",
       " · ".join(t[:30] for t in texts if HARAKAT.search(t)))
report(any("\u0651" in t for t in items), "والشدّةُ باقية («سجّل خروجك» لا «سجل»)")
report(kinds[:2] == ["head", "para"] and kinds[-2:] == ["en", "url"] and kinds.count("url") == 2
       and all(t == URL for k, t in out if k == "url"),
       "الرابطُ " + URL + " بعد العربيّة وبعد الإنجليزيّة", str(kinds))

# صفحةُ الموقع التي يحيل إليها: ‏SLUG مولِّد الموقع هو المسار.
_priv_py = _rw(os.path.join(ROOT, "site", "sitegen", "privacy.py"))
report(re.search(r'^SLUG = "privacy"$', _priv_py, re.M) is not None and URL.endswith("/privacy/"),
       "الرابطُ = صفحةٌ يبنيها مولِّدُ الموقع (‏SLUG في site/sitegen/privacy.py)", URL)

# بياناتٌ مصنوعة: اتّصالٌ على ماك وحده لا يُسرد في مثبِّت ويندوز، وصنفٌ بلا اتّصالٍ على ويندوز يسقط عنوانُه.
fake = copy.deepcopy(DATA)
for c in fake["connections"]:
    if c["class"] == "after_consent":
        c["platforms"] = ["mac"]
fake_out = patch.summary(fake)
report(patch.LEAD["after_consent"] not in [t for _, t in fake_out]
       and len([k for k, _ in fake_out if k == "item"]) == len(want) - sum(
           1 for c in DATA["connections"] if c["class"] == "after_consent" and "win" in c["platforms"]),
       "اتّصالٌ ليس على ويندوز لا يُسرد، وعنوانُ صنفٍ فارغٍ لا يبقى")

# ── (٢) RTF ──
rtf = patch.rtf(DATA)


def _depth_ok(s):
    d = 0
    for m in re.finditer(r"\\[\\{}]|[{}]", s):
        d += (m.group(0) == "{") - (m.group(0) == "}")
        if d < 0:
            return False
    return d == 0


def _visible(par):
    s = re.sub(r"\\u(-?\d+)\?", lambda m: chr(int(m.group(1)) % 65536), par)
    s = re.sub(r"\\par\b ?", " ", s)
    s = re.sub(r"\\[a-z]+-?\d* ?", "", s)
    s = re.sub(r"\\([\\{}])", r"\1", s).replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", s).strip()


paras = re.findall(r"\\pard.*?\\par\n", rtf, re.S)
report(rtf.isascii(), "الصفحةُ ASCII (العربيّةُ ‎\\uN?‎ لا بايتاتٌ تحت ‎\\ansi‎)")
report(rtf.startswith("{\\rtf1") and _depth_ok(rtf), "الصفحةُ RTF أقواسُه متوازنة")
SWAP = str.maketrans("\u00ab\u00bb", "\u00bb\u00ab")   # حرفًا لا من المرقِّع
_want = [("\u2022 " if k == "item" else "") + (t.translate(SWAP) if k not in ("url", "en") else t) for k, t in out]
_got = [_visible(p) for p in paras]
_diff = next(((w, g) for w, g in zip(_want, _got) if w != g), None)
report(_got == _want, "نصُّ كلِّ فقرةٍ هو summary() بترتيبه",
       "عددُ الفقرات %d لا %d" % (len(_got), len(_want)) if _diff is None else "المنتظر: %s\nالموجود: %s" % _diff)
# ‏[RTL-13] ‏RichEdit 5.0 لا يعكس «» في سطرٍ من اليمين: يُخزَّن «ملف» ‎»ملف«‎ ليُرى كما كُتب.
_rtl_text = " ".join(_visible(p) for p, k in zip(paras, kinds) if k not in ("url", "en"))
_at = max(_rtl_text.find("\u0645\u0644\u0641"), 0)
report("\u00bb\u0645\u0644\u0641\u00ab" in _rtl_text and "\u00ab\u0645\u0644\u0641\u00bb" not in _rtl_text,
       "«ملف» في الفقرة العربيّة مخزَّنٌ معكوسًا لـRichEdit 5.0 [RTL-13]", _rtl_text[max(_at - 20, 0):_at + 30])
# كلُّ نوعِ فقرةٍ عربيّ يُبدَّل، ولو خلا اليومَ من «»: العنوانُ قد يكتسبها غدًا.
report(set(patch.RTL_KINDS) == {k for k in kinds if k not in ("url", "en")},
       "التبديلُ يشمل كلَّ أنواع الفقرات العربيّة [RTL-13]", str(patch.RTL_KINDS))
# ما قيس على RichEdit 5.0: الأقواسُ تنعكس، و«» لا. حرفٌ آخرُ ينعكس (‏‹› أو [] …) يحتاج قياسًا قبل أن يدخل.
_MEASURED = set("()\u00ab\u00bb")
_mirrored = sorted({c for k, t in out if k not in ("url", "en") for c in t if unicodedata.mirrored(c)} - _MEASURED)
report(not _mirrored, "لا حرفَ ينعكس في الفقرات العربيّة إلّا ما قيس على RichEdit 5.0: () و«» [RTL-13]", " ".join(_mirrored))

dirs = ["rtl" if p.startswith("\\pard\\rtlpar\\qr") and "\\af1" in p else
        "ltr" if p.startswith("\\pard\\ltrpar\\ql") else "?" for p in paras]
report(dirs == ["ltr" if k in ("url", "en") else "rtl" for k in kinds],
       "العربيّةُ من اليمين بخطّها للاتّجاهين، والرابطُ والإنجليزيّةُ من اليسار", str(dirs))

# ── (٣) المرقِّع ──
UP_ISS = _rw(os.path.join(SNAP, *patch.ISS.split("/"))).replace("\r\n", "\n")
WANT_LINE = "InfoBeforeFile={#RepoDir}\\PRIVACY-mihrab.rtf"   # حرفًا لا من المرقِّع: مقارنةُ الشيء بنفسه لا تمسك عطبه.


def _setup(iss):
    m = re.search(r"^\[Setup\]\n(.*?)(?=^\[)", iss.replace("\r\n", "\n"), re.S | re.M)
    return m.group(1) if m else ""


for eol in ("\n", "\r\n"):
    tag = "LF" if eol == "\n" else "CRLF"
    with tempfile.TemporaryDirectory() as d:
        iss = os.path.join(d, *patch.ISS.split("/"))
        _rw(iss, UP_ISS.replace("\n", eol))
        rc1, out1 = _run(d)
        a_iss = _rw(iss)
        page_path = os.path.join(d, patch.RTF_NAME)
        page = io.open(page_path, encoding="ascii").read() if os.path.isfile(page_path) else ""
        if os.path.isfile(page_path):   # الثانيةُ تعيد كتابةَ الصفحة ولو كان code.iss موسومًا: شجرةٌ مرقَّعةٌ و‏network.json تغيّر
            io.open(page_path, "w", encoding="ascii", newline="").write("{\\rtf1 stale}\n")
        rc2, out2 = _run(d)
        twice = (_rw(iss), io.open(page_path, encoding="ascii").read() if os.path.isfile(page_path) else "")
    setup = _setup(a_iss)
    report(rc1 == 0 and setup.count(WANT_LINE + "\n") == 1 and a_iss.count("InfoBeforeFile=") == 1
           and "\nWizardStyle=modern\n; " + patch.MARK in a_iss.replace("\r\n", "\n"),
           tag + ": سطرُ InfoBeforeFile مرّةً في [Setup] بعد WizardStyle، وبوسمه", out1[-300:])
    report(a_iss.replace("\r\n", "\n").replace("; " + patch.MARK, "", 1).count("\n") == UP_ISS.count("\n") + 2
           and a_iss.count("\r\n") == (a_iss.count("\n") if eol == "\r\n" else 0),
           tag + ": سطران لا غيرُ، ونهاياتُ الملفّ كما وُجدت")
    report(page == rtf, tag + ": ‏" + patch.RTF_NAME + " = ‏rtf()")
    report(rc2 == 0 and twice == (a_iss, page), tag + ": المرّةُ الثانيةُ لا تغيّر code.iss، وتعيد كتابةَ صفحةٍ قديمة", out2[-300:])

# الرفضُ لا يكتب شيئًا: لا code.iss مرقَّعًا، ولا صفحة.
REJECTS = [
    ("لا WizardStyle=modern في المنبع", UP_ISS.replace("\nWizardStyle=modern\n", "\nWizardStyle=classic\n")),
    ("WizardStyle=modern مرّتين", UP_ISS.replace("\nWizardStyle=modern\n", "\nWizardStyle=modern\nWizardStyle=modern\n")),
    ("InfoBeforeFile في المنبع مسبقًا", UP_ISS.replace("\n[Languages]\n", "\nInfoBeforeFile=readme.rtf\n\n[Languages]\n")),
    ("InfoBeforeFile: وسيطًا في سطر لغة", UP_ISS.replace('MessagesFile: "compiler:Default.isl,', 'InfoBeforeFile: "readme.rtf"; MessagesFile: "compiler:Default.isl,', 1)),
]
for label, text in REJECTS:
    with tempfile.TemporaryDirectory() as d:
        iss = os.path.join(d, *patch.ISS.split("/"))
        _rw(iss, text)
        rc, out1 = _run(d)
        untouched = _rw(iss) == text and not os.path.exists(os.path.join(d, patch.RTF_NAME))
    report(rc == 1 and untouched, label + " ⇐ يسقط البناءُ ولا يُكتب شيء", "خرج %d · %s" % (rc, out1.strip()[-200:]))

# ‏network.json بشكلٍ مرفوض: ‏main() في العمليّة نفسِها بمحمِّلٍ مستبدَل (المسارُ ثابتٌ في network.PATH).
broken = copy.deepcopy(DATA)
del broken["connections"][0]["title"]
with tempfile.TemporaryDirectory() as d:
    iss = os.path.join(d, *patch.ISS.split("/"))
    _rw(iss, UP_ISS)
    saved, saved_argv = network.load, sys.argv
    network.load, sys.argv = (lambda path=None: broken), ["patch_installer_privacy.py", d]
    try:
        rc = patch.main()
    except Exception as e:   # استثناءٌ لا يُمسك داخلَ المرقِّع: سقوطٌ بلا رسالة، لا رفضٌ مقصود
        rc = type(e).__name__
    finally:
        network.load, sys.argv = saved, saved_argv
    untouched = _rw(iss) == UP_ISS and not os.path.exists(os.path.join(d, patch.RTF_NAME))
report(rc == 1 and untouched, "‏network.json بلا عنوانٍ لاتّصال ⇐ يسقط البناءُ ولا يُكتب شيء", "خرج %r" % rc)

# مِجَسُّ L2 (‏`check_injected._iss_privacy_errors`): يقبل اللقطةَ المرقَّعة، ويرفض الخامَ وصفحةً غائبةً أو قديمة.
_dwb2, sys.dont_write_bytecode = sys.dont_write_bytecode, True
L2 = _load("_l2_installer_privacy", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
sys.dont_write_bytecode = _dwb2
with tempfile.TemporaryDirectory() as d:
    _rw(os.path.join(d, *patch.ISS.split("/")), UP_ISS)
    _run(d)
    patched = _rw(os.path.join(d, *patch.ISS.split("/")))
e_ok = L2._iss_privacy_errors(patched, rtf, patch)
e_raw = L2._iss_privacy_errors(UP_ISS, rtf, patch)
e_gone = L2._iss_privacy_errors(patched, None, patch)
e_stale = L2._iss_privacy_errors(patched, rtf.replace("Mihrab sends", "Mihrab sent", 1), patch)
e_twice = L2._iss_privacy_errors(patched.replace("\n[Languages]\n", "\nInfoBeforeFile=x.rtf\n[Languages]\n", 1), rtf, patch)
report(not e_ok and e_raw and e_gone and e_stale and e_twice,
       "مِجَسُّ L2 يقبل اللقطةَ المرقَّعة، ويرفض الخامَ وصفحةً غائبةً أو قديمةً وسطرَ InfoBeforeFile ثانيًا",
       str([e_ok, bool(e_raw), bool(e_gone), bool(e_stale), bool(e_twice)]))

# ISCC نفسُه: سكربتٌ صغيرٌ بالسطر المرقَّع وبالعربيّة، يُصرَّف (ويقرأ الصفحةَ وقتَ التصريف: غيابُها خطأ).
inno = os.environ.get("MIHRAB_INNO_DIR") or os.path.join(ROOT, ".upstream", "vscode", "node_modules", "innosetup", "bin")
iscc = os.path.join(inno, "ISCC.exe")
if os.name == "nt" and os.path.isfile(iscc):
    with tempfile.TemporaryDirectory() as d:
        _rw(os.path.join(d, *patch.ISS.split("/")), UP_ISS)
        rc0, _o = _run(d)
        line = next(ln for ln in _setup(_rw(os.path.join(d, *patch.ISS.split("/")))).split("\n")
                    if ln.startswith("InfoBeforeFile="))
        script = os.path.join(d, "t.iss")
        _rw(script, '#define RepoDir "' + d + '"\n[Setup]\nAppName=t\nAppVersion=1\nDefaultDirName={tmp}\\t\n'
            "OutputDir=" + d + "\\out\n" + line + "\n\n[Languages]\n"
            'Name: "arabic"; MessagesFile: "compiler:Languages\\Arabic.isl"\n')
        r = subprocess.run([iscc, "/Q", script], capture_output=True, text=True, encoding="utf-8", errors="replace")
        os.remove(os.path.join(d, patch.RTF_NAME))
        r_gone = subprocess.run([iscc, "/Q", script], capture_output=True, text=True, encoding="utf-8", errors="replace")
    report(rc0 == 0 and r.returncode == 0 and r_gone.returncode != 0,
           "ISCC يصرّف السطرَ المرقَّع ويقرأ " + patch.RTF_NAME + " (وبلاها يفشل التصريف)",
           "خرج %d · بلا الصفحة %d · %s" % (r.returncode, r_gone.returncode, (r.stdout + r.stderr).strip()[-200:]))
elif REQUIRE and os.name == "nt":
    report(False, "ISCC يصرّف السطرَ المرقَّع", "لا ISCC.exe في " + inno + " والمنبعُ مطلوب")
else:
    print("  ⏭️  ISCC على السطر المرقَّع — " + ("ليس ويندوز" if os.name != "nt" else "لا ISCC.exe في " + inno)
          + " (يُقاس في وظيفة بناء ويندوز)")

# ── (٤) عنوانُ الصفحة وسطراها ──
msgs = dict(ar.MESSAGES)
need = ("WizardInfoBefore", "InfoBeforeLabel", "InfoBeforeClickLabel")
report(all(k in msgs for k in need) and msgs.get("InfoBeforeClickLabel") == "للمتابعة اضغط «التالي»."
       and not any("  " in msgs.get(k, "") for k in need),
       "عنوانُ صفحة المعلومات وسطراها بالعربيّة في patch_installer_arabic.py، و«التالي» بين علامتَي تنصيص",
       str({k: msgs.get(k) for k in need}))

print(("✅" if not bad else "❌") + " [INS-PRIV] %d/%d" % (ran - bad, ran))
sys.exit(1 if bad else 0)
