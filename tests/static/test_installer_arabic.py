# -*- coding: utf-8 -*-
"""[INS-01] مثبِّتُ ويندوز بالعربيّة: ‏`build/patch_installer_arabic.py` على لقطة المنبع.

المثبِّتُ لا يُبنى إلّا على عدّاءِ ويندوز في آخر البناء، فرسالةٌ يستعملها `code.iss` ولا عربيّةَ لها تظهر
إنجليزيّةً في المعالج بعد ساعة، ولا يُمسكها شيء. فهنا يُقاس، على اللقطة (‏`code.iss` و`messages.en.isl`):

  ‏(١) ‏LF وCRLF: يطبَّق، ومرّةٌ ثانيةٌ لا تغيّر، والنهاياتُ لا تختلط ولا تنقلب.
  ‏(٢) ‏[Setup] لا يسأل عن اللغة ولا يقرأ لغةَ ويندوز ولا يعيد لغةَ التثبيت السابق؛ والعربيّةُ أوّلُ لغةٍ
       بسلسلة رسائلها كاملةً، واللغاتُ الأخرى باقيةٌ كما هي.
  ‏(٣) بنيةُ الناتج: قسما الرسائل قبل `[InstallDelete]` مباشرةً، وفيهما ما في المرقِّع بالبادئة بالضبط.
  ‏(٤) كلُّ رسالةٍ يستعملها `code.iss` (‏`{cm:…}` و`CustomMessage('…')`) ويعرّفها `messages.en.isl` لها عربيّة،
       وما يدهسه `messages.en.isl` في `[Messages]` كذلك؛ ورموزُ `%n` و`[name]` و`&` كالإنجليزيّة، و`%1` كذلك
       إلّا حيث هو اسمُ التطبيق فيُكتب «محراب»؛ والنصُّ عربيٌّ بلا تشكيل.
  ‏(٥) مرساةٌ غائبةٌ أو مكرَّرة، أو لغةٌ عربيّةٌ في المنبع: يُفشِل ولا يكتب نصفَ رقعة — ومن `main()` بخروجٍ ‎1‎.
  ‏(٦) مِجَسُّ L2 ‏(`check_injected._iss_arabic_errors`) يقبل اللقطةَ المُرقَّعة ويرفض غيرَها.
  ‏(٧) مفاتيحُ `[Messages]` موجودةٌ في Inno ورموزُها كرموزه، على جدولٍ مُلتزَم (‏tests/static/inno_default_messages.json):
       ‏ISCC يتجاهل المفتاحَ المجهولَ بتحذيرٍ ويخرج ‎0‎، فيُشحَن النصُّ الرسميُّ صامتًا. ويُقارَن الجدولُ بـDefault.isl نفسِه
       حين يحضر (‏`.upstream` أو `MIHRAB_INNO_DIR` إلى `innosetup/bin`) — وإلّا يُعلَن تخطّيه ولا يُعدّ نجاحًا، إلّا في وظيفة البناء
       ‏(`MIHRAB_REQUIRE_UPSTREAM=1`) فغيابُه فشل؛ وإصدارُ innosetup المثبَّت إصدارُ الجدول.

    python tests/static/test_installer_arabic.py
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
REL = "build/win32/code.iss"
SNAP_DIR = os.path.join(ROOT, "tests", "apply", "snapshot")
PATCHER = os.path.join(ROOT, "build", "patch_installer_arabic.py")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(mod)
    return mod


ar = _load("_installer_ar", PATCHER)
EDITS = next(e for r, _m, e in ar.FILES if r == REL)

# رسائلُ مخصّصةٌ يعرّفها Inno نفسُه في كلّ ملفّ لغة (‏Default.isl وArabic.isl). ما لا يدهسه منها
# ‏messages.en.isl تأتي عربيّتُه من Arabic.isl؛ وما يدهسه يلزمه عربيّتُنا.
INNO_BUILTIN = {"NameAndVersion", "AdditionalIcons", "CreateDesktopIcon", "CreateQuickLaunchIcon",
                "ProgramOnTheWeb", "UninstallProgram", "LaunchProgram", "AssocFileExtension",
                "AssocingFileExtension", "AutoStartProgramGroupDescription", "AutoStartProgram",
                "AddonHostProgramNotFound"}
HARAKAT = re.compile("[\u064B-\u065F\u0670]")
ARABIC = re.compile("[\u0621-\u064A]")

bad = ran = skipped = 0


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


def _rw(path, text=None):
    if text is None:
        with io.open(path, encoding="utf-8", newline="") as f:
            return f.read()
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _run(text):
    """يطبّق الرقعةَ مرّتين على نسخةٍ من `text`: (نجح أوّلًا، الناتج، نجح ثانيًا، ناتجُ الثانية، stderr)."""
    with tempfile.TemporaryDirectory() as root:
        p = os.path.join(root, *REL.split("/"))
        os.makedirs(os.path.dirname(p))
        _rw(p, text)
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            ok1 = ar._apply(root, REL, ar.MARK, EDITS)
            once = _rw(p)
            ok2 = ar._apply(root, REL, ar.MARK, EDITS)
            twice = _rw(p)
    return ok1, once, ok2, twice, err.getvalue()


def _section(text, name):
    m = re.search(r"^\[" + name + r"\]\r?\n(.*?)(?=^\[|\Z)", text, re.S | re.M)
    return m.group(1) if m else None


def _languages(text):
    return re.findall(r'^Name: "([^"]+)"', _section(text, "Languages") or "", re.M)


def _isl(text):
    """{القسم: {المفتاح: القيمة}} من ملفّ رسائل Inno أو من سكربتٍ (الأقسامُ المكرَّرةُ تُدمَج)."""
    out, cur = {}, None
    for ln in text.lstrip("﻿").splitlines():
        m = re.match(r"^\[(\w+)\]\s*$", ln)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r"^([A-Za-z][\w.]*)=(.*)$", ln)
        if m and cur:
            out.setdefault(cur, {})[m.group(1)] = m.group(2)
    return out


snap = _rw(os.path.join(SNAP_DIR, *REL.split("/"))).replace("\r\n", "\n")
en = _isl(_rw(os.path.join(SNAP_DIR, "build", "win32", "i18n", "messages.en.isl")))
MSG, CM = dict(ar.MESSAGES), dict(ar.CUSTOM_MESSAGES)
CODE = {k: (en_, ar_) for k, _f, en_, ar_, _t in ar.CODE_MESSAGES}

# ── (١) LF وCRLF ──
for eol in ("\n", "\r\n"):
    src = snap.replace("\n", eol)
    ok1, once, ok2, twice, err = _run(src)
    mixed = once.count("\r\n") not in (0, once.count("\n"))
    flipped = ("\r\n" in once) != (eol == "\r\n")
    report(ok1 and ok2 and twice == once and ar.MARK in once and not mixed and not flipped,
           f"{REL} ‏{eol!r}: يُطبَّق، ومرّةً ثانيةً لا يغيّر، ونهاياتُ السطور كما كانت",
           f"نجح={ok1}/{ok2}، مختلط={mixed}، انقلب={flipped}، {err.strip()[-200:]}")

_ok, out, *_ = _run(snap)

# ── (٢) [Setup] و[Languages] ──
setup = _section(out, "Setup") or ""
want = ("ShowLanguageDialog=no", "LanguageDetectionMethod=none", "UsePreviousLanguage=no")
report(all(re.search(r"^" + re.escape(w) + r"$", setup, re.M) for w in want)
       and not re.search(r"^(ShowLanguageDialog|LanguageDetectionMethod|UsePreviousLanguage)=", (_section(snap, "Setup") or "")
                         .replace("ShowLanguageDialog=auto", ""), re.M)
       and len(re.findall(r"^(ShowLanguageDialog|LanguageDetectionMethod|UsePreviousLanguage)=", setup, re.M)) == 3,
       "‏[Setup]: لا سؤالَ عن اللغة، ولا قراءةَ للغة ويندوز، ولا لغةَ التثبيت السابق",
       "في [Setup] ما يختار غيرَ العربيّة: " + " · ".join(re.findall(
           r"^(?:ShowLanguageDialog|LanguageDetectionMethod|UsePreviousLanguage)=.*$", setup, re.M)))
report(_languages(out) == [ar.LANGUAGE] + _languages(snap),
       "العربيّةُ أوّلُ لغةٍ في [Languages]، واللغاتُ الأخرى باقيةٌ بترتيبها", f"اللغات {_languages(out)}")
line = re.search(r'^Name: "' + ar.LANGUAGE + r'"; MessagesFile: "([^"]+)"(.*)$', out, re.M)
report(line is not None
       and line.group(1).split(",") == ["compiler:Languages\\Arabic.isl", "{#RepoDir}\\build\\win32\\i18n\\messages.en.isl"]
       and line.group(2).strip() == "{#LocalizedLanguageFile}",
       "سلسلةُ العربيّة: Arabic.isl الرسميّ ثمّ messages.en.isl (احتياطًا لرسائل المنبع الجديدة)، والرخصةُ الجذريّة",
       repr(line and line.group(0)))

# ── (٣) بنيةُ الناتج ──
heads = re.findall(r"^\[(\w+)\]\s*$", out, re.M)
orig = re.findall(r"^\[(\w+)\]\s*$", snap, re.M)
i = orig.index("InstallDelete")
report(heads == orig[:i] + ["Messages", "CustomMessages"] + orig[i:],
       "قسما [Messages] و[CustomMessages] يُدرَجان قبل [InstallDelete] مباشرةً، ولا يضيع قسم", str(heads[:14]))
secs = _isl(out)
want_cm = {ar.LANGUAGE + "." + k: v for k, v in ar.CUSTOM_MESSAGES}
for k, (en_, ar_) in CODE.items():
    want_cm[k] = en_
    want_cm[ar.LANGUAGE + "." + k] = ar_
report(secs.get("Messages") == {ar.LANGUAGE + "." + k: v for k, v in ar.MESSAGES}
       and secs.get("CustomMessages") == want_cm,
       "القسمان فيهما ما في المرقِّع بالبادئة `arabic.` بالضبط (ونافذتا [Code] بلا بادئةٍ ثمّ بها)",
       f"Messages: {sorted(set(secs.get('Messages', {})) ^ {ar.LANGUAGE + '.' + k for k in MSG})[:4]} · "
       f"CustomMessages: {sorted(set(secs.get('CustomMessages', {})) ^ set(want_cm))[:4]}")
code_left = re.findall(r"MsgBox\('[A-Z{]", _section(out, "Code") or "")
code_uses = re.findall(r"FmtMessage\(CustomMessage\('(\w+)'\), \['\{#NameShort\}'\]\)", out)
report(not code_left and sorted(code_uses) == sorted(CODE),
       "لا نافذةَ رسالةٍ مكتوبةً بالإنجليزيّة في [Code]: كلُّها CustomMessage", f"باقية {len(code_left)}، مستعمَلة {code_uses}")
_norm_in = re.sub(r"MsgBox\('(?:[^']|'')*'", "MsgBox(<M>", _section(snap, "Code") or "")
_norm_out = re.sub(r"MsgBox\(FmtMessage\(CustomMessage\('\w+'\), \['\{#NameShort\}'\]\)", "MsgBox(<M>",
                   _section(out, "Code") or "")
report(_norm_in == _norm_out, "‏[Code] كما كان إلّا نصَّ النافذتين: أيقونتُها وأزرارُها ومنطقُها لا تُمسّ",
       "تغيّر في [Code] غيرُ النصّ")
# ‏prepare_vscode.sh في VSCodium يستبدل في code.iss قبلنا (سطر 287–288): البناءُ الحقيقيُّ يرى هذه الصورة.
_vsc = "\n".join(ln.replace("https://code.visualstudio.com", "https://vscodium.com", 1)
                 .replace("Microsoft Corporation", "VSCodium", 1) for ln in snap.split("\n"))
ok_v, out_v, *_r, err_v = _run(_vsc)
report(ok_v and _vsc != snap and not re.search(r"MsgBox\('[A-Z{]", out_v),
       "صورةُ VSCodium (بعد sed في prepare_vscode.sh): يُطبَّق ولا تبقى نافذةٌ إنجليزيّة", err_v.strip()[-200:])
en_bad = [k for k, (e, _a) in CODE.items() if "%1" not in e or ar.NAME in e or "Mihrab" in e]
for k, forms, e, _a, _t in ar.CODE_MESSAGES:
    inner = forms[0][len("MsgBox('"):forms[0].index("', mb")]
    if "{#NameShort}" in inner and e != inner.replace("{#NameShort}", "%1"):
        en_bad.append(k + " ≠ المنبع")
report(not en_bad, "إنجليزيّةُ النافذتين لبقيّة اللغات: `%1` اسمُ التطبيق لا مكتوبًا، وما ورثناه من المنبع كما هو",
       "تخالف: " + ", ".join(en_bad))

# ── (٤) التغطية والرموز ──
uses, cm_args = {}, {}
for name, args in re.findall(r"\{cm:([A-Za-z]+)((?:,[^}]*)?)\}", snap):
    uses.setdefault(name, set()).add(bool(args))
    cm_args.setdefault(name, set()).add(args[1:])
for name in re.findall(r"CustomMessage\('(\w+)'\)", snap):
    uses.setdefault(name, set()).add(False)
en_cm = en.get("CustomMessages", {})
need = sorted(n for n in uses if n in en_cm or n not in INNO_BUILTIN)
missing = [n for n in need if n not in CM]
report(not missing, "كلُّ رسالةٍ يستعملها code.iss ويدهسها messages.en.isl (أو لا يعرّفها Inno) لها عربيّة",
       "بلا عربيّة: " + ", ".join(missing) + " — أضِفها إلى CUSTOM_MESSAGES في build/patch_installer_arabic.py")
unused = sorted(set(CM) - set(uses))
report(not unused, "لا رسالةَ عربيّةً في CUSTOM_MESSAGES لا يستعملها code.iss", "زائدة: " + ", ".join(unused))
en_msg = set(en.get("Messages", {}))
report(en_msg and en_msg <= set(MSG), "كلُّ ما يدهسه messages.en.isl في [Messages] معرَّب",
       "بلا عربيّة: " + ", ".join(sorted(en_msg - set(MSG))))

tok = lambda s: sorted(re.findall(r"%[1-9n]|\[\w+\]", s))  # noqa: E731
pairs = [(k, CM[k], en_cm[k]) for k in CM if k in en_cm] + [(k, MSG[k], en["Messages"][k]) for k in MSG
                                                            if k in en_msg] + [(k, a, e) for k, (e, a) in CODE.items()]
wrong = []
for k, a, e in pairs:
    if k in ar.APP_NAME_ARGS:
        if "%1" in a or ar.NAME not in a or tok(a) != [t for t in tok(e) if t != "%1"]:
            wrong.append(k)
    elif tok(a) != tok(e):
        wrong.append(k)
report(pairs and not wrong, "‏%1 و%n و[name] كالإنجليزيّة، و«محراب» مكتوبًا حيث `%1` اسمُ التطبيق",
       "تخالف: " + ", ".join(wrong))
arg_wrong = sorted(n for n, has in uses.items() if n in CM and n not in ar.APP_NAME_ARGS and (True in has) != ("%1" in CM[n]))
report(not arg_wrong, "‏%1 في الرسالة العربيّة حيث يمرّر code.iss وسيطًا (غيرَ اسم التطبيق) فقط", "تخالف: " + ", ".join(arg_wrong))
# الوسيطُ كما يلتقطه نمطُ {cm:…} أعلاه: يقف عند أوّل «}» فيُسقط قوسَ الثابت الختاميّ.
_NAMES = {"{#NameShort", "{#ShellNameShort", "{#NameLong"}
overreach = sorted(k for k in ar.APP_NAME_ARGS if k not in CODE and k not in {"SetupWindowTitle", "UninstallAppFullTitle"}
                   and not (cm_args.get(k) and cm_args[k] <= _NAMES))
report(not overreach, "‏APP_NAME_ARGS لا يضمّ إلّا ما يمرّر له code.iss اسمَ التطبيق (فلا يصير «ملف مصدر محراب»)",
       f"تخالف: {overreach}")
amp = [k for k, a, e in pairs if a.count("&") != e.count("&")]
report(not amp, "مفتاحُ الاختصار `&` حيث هو في الإنجليزيّة", "تخالف: " + ", ".join(amp))
values = list(MSG.items()) + list(CM.items()) + [(k, a) for k, (_e, a) in CODE.items()]
latin = [k for k, v in values if not ARABIC.search(v)
         or re.search("[A-Za-z]", re.sub(r"%[1-9n]|\[\w+\]|PATH|C:\\APP|\\\\server\\share", "", v))]
# ‏«جارٍ» وحدَها بتنوينها [UXJ-01]: صيغةُ واجهة محراب، ولا `&` في سطور الحالة يزاحمه.
def _marked(v):
    return HARAKAT.search(v.replace("جارٍ ", ""))


marked = [k for k, v in values if _marked(v)]
report(not latin and not marked and _marked("مثلٍ آخر") and not _marked("جارٍ التثبيت"), "كلُّ رسالةٍ عربيّة، وبلا تشكيل (كرسائل Inno الرسميّة التي تجاورها)",
       f"بلا عربيّة: {latin} · مشكولة: {marked}")
# «جارٍ» صيغةٌ واحدة [UXJ-01]: لا «جاري» ولا «يجري» ولا «يتم» ولا «جار» بلا تنوين. وما يقول «جاري» في Arabic.isl الرسميّ (6.4.1) ويراه
# المستخدمُ مدهوسٌ كلُّه، وإلّا قال المعالجُ الصيغتين في صفحةٍ واحدة (عنوانُ «جاري التثبيت» فوق سطر «جارٍ استخراج»).
_OFFICIAL_JARI = {"WizardInstalling", "StatusClosingApplications", "StatusCreateDirs", "StatusSavingUninstall",
                  "StatusRollback", "StatusUninstalling", "ShutdownBlockReasonInstallingApp",
                  "ShutdownBlockReasonUninstallingApp", "StatusCreateIcons", "StatusCreateRegistryEntries",
                  "StatusRunProgram", "StatusExtractFiles", "StatusRegisterFiles", "StatusRestartingApplications"}
_jari = [k for k, v in values if re.search(r"جاري|يجري|يتم|جار(?!ٍ)", v)]
report(not _jari and _OFFICIAL_JARI <= set(MSG), "سطورُ الحالة بصيغة «جارٍ» وحدها، وما يقول «جاري» في Arabic.isl مدهوس",
       f"بصيغةٍ أخرى: {_jari} · غيرُ مدهوس: {sorted(_OFFICIAL_JARI - set(MSG))}")
clash = [k for k, v in list(MSG.items()) + list(CM.items()) if re.search(r"&([سغت])", v)]
# صفحةُ «إعادة التشغيل مطلوبة»: زرُّها «إ&نهاء» (‏ButtonFinish الرسميّ) بجوار زرَّي الاختيار، ولكلٍّ حرفٌ غيرُ حرف أخيه.
_fin = [re.search(r"&(.)", MSG.get(k, "")) for k in ("YesRadio", "NoRadio")]
_fin = [m.group(1) if m else None for m in _fin] + ["ن"]
if None in _fin[:2] or len(set(_fin)) != 3:
    clash.append("YesRadio/NoRadio/ButtonFinish " + "".join(str(c) for c in _fin))
report(not clash, "لا مفتاحَ اختصارٍ يصطدم بأزرار المعالج (س «السابق»، ت «التالي»، غ «إلغاء الأمر») في أيّ صفحة،"
       " ولا بـ«إ&نهاء» في صفحة إعادة التشغيل", "تصطدم: " + ", ".join(clash))
brand = _load("_mihrab_brand", os.path.join(ROOT, "build", "mihrab_brand.py"))
report(ar.NAME == brand.NAME, "‏NAME في المرقِّع = اسمُ المنتج في build/mihrab_brand.py (‏nameLong)",
       f"{ar.NAME!r} ≠ {brand.NAME!r}")

# ── (٥) الإخفاق ──
for label, broken, needle in (
        ("بلا [InstallDelete]", snap.replace("[InstallDelete]", "[InstallDeleted]"), "[InstallDelete]"),
        ("‏[Languages] مرّتين", snap.replace("[Languages]", "[Languages]\n; [Languages]", 1), "المتوقَّع 1"),
        ("لغةٌ عربيّةٌ في المنبع", snap.replace("[Languages]\n", '[Languages]\nName: "arabic"; MessagesFile: "x"\n', 1),
         "م-٤٥")):
    ok1, once, _ok2, _twice, err = _run(broken)
    report(not ok1 and once == broken and needle in err, f"{REL} {label}: يُفشِل والملفُّ كما كان",
           f"نجح={ok1}، تغيّر={once != broken}، {err.strip()[-200:]}")
with tempfile.TemporaryDirectory() as root:
    p = os.path.join(root, *REL.split("/"))
    os.makedirs(os.path.dirname(p))
    broken = snap.replace("[InstallDelete]", "[InstallDeleted]")
    _rw(p, broken)
    r = subprocess.run([sys.executable, PATCHER, root], capture_output=True)
    after = _rw(p)
report(r.returncode == 1 and after == broken and not os.path.exists(p + ".mihrab-tmp"),
       "‏main(): مرساةٌ غائبةٌ ⇒ خروجٌ ‎1‎ (فيُسقط `|| exit 1` في الحقن البناءَ) والملفُّ كما كان", f"خرج {r.returncode}")

with tempfile.TemporaryDirectory() as root:
    p = os.path.join(root, *REL.split("/"))
    os.makedirs(os.path.dirname(p))
    _rw(p, snap)

    def _boom(*_a, **_k):
        raise OSError("مزروع")
    _replace, ar.os.replace = ar.os.replace, _boom
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            ok_w = ar._apply(root, REL, ar.MARK, EDITS)
    finally:
        ar.os.replace = _replace
    left = os.path.exists(p + ".mihrab-tmp")
    same = _rw(p) == snap
report(not ok_w and same and not left, "كتابةٌ تفشل: يُفشِل، والملفُّ كما كان، ولا يبقى .mihrab-tmp",
       f"نجح={ok_w}، كما كان={same}، بقي mihrab-tmp={left}")

# ── (٦) مِجَسُّ L2 ──
L2 = _load("_l2_installer_ar", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
e_ok = L2._iss_arabic_errors(out, ar)
e_raw = L2._iss_arabic_errors(snap, ar)
e_prev = L2._iss_arabic_errors(out.replace("UsePreviousLanguage=no\n", ""), ar)
def _strip(key):
    return L2._iss_arabic_errors(out.replace("\n" + ar.LANGUAGE + "." + key + "=", "\n" + key + "=", 1), ar)


_c0 = ar.CODE_MESSAGES[0][0]
fam = {k: _strip(k) for k in (ar.MESSAGES[0][0], ar.CUSTOM_MESSAGES[0][0], _c0)}
e_bare = L2._iss_arabic_errors(re.sub(r"(?m)^" + _c0 + r"=.*\n", "", out), ar)
e_box = L2._iss_arabic_errors(out.replace("FmtMessage(CustomMessage('" + _c0 + "'), ['{#NameShort}'])", "'English'", 1), ar)
# نافذةٌ إنجليزيّةٌ جديدةٌ يضيفها المنبع (‏CustomMessage كما هو، فالعدُّ لا يمسكها: الصيغةُ وحدها).
e_new = L2._iss_arabic_errors(out + "MsgBox('New text', mbInformation, MB_OK);\n", ar)
# العربيّةُ موجودةٌ لكن بعد الإنجليزيّة: ‏Inno يبدأ بأوّل لغة.
_ar_line = re.search(r'(?m)^Name: "' + ar.LANGUAGE + r'";.*\n', out).group(0)
_rest = out.replace(_ar_line, "", 1)
_en_line = re.search(r'(?m)^Name: "[^"]+";.*\n', _rest).group(0)
e_order = L2._iss_arabic_errors(_rest.replace(_en_line, _en_line + _ar_line, 1), ar)
# الخامُ يُرفَض بكلِّ سببٍ على حدة، لا بعددٍ يبقى كما هو إن سقط فحصٌ منها.
RAW_WANT = ["[Setup] بلا ShowLanguageDialog=no", "[Setup] بلا LanguageDetectionMethod=none",
            "[Setup] بلا UsePreviousLanguage=no", "أوّلُ لغةٍ ", "بلا عربيّة", "بلا سطرٍ لكلّ اللغات", "نافذةُ رسالةٍ"]
raw_miss = [w for w in RAW_WANT if not any(e.startswith(w) for e in e_raw)]
report(not e_ok and not raw_miss and len(e_raw) == len(RAW_WANT) and any("UsePreviousLanguage" in e for e in e_prev)
       and all(any(k in e for e in errs) for k, errs in fam.items())
       and any(_c0 in e for e in e_bare) and any("[Code]" in e for e in e_box) and any("[Code]" in e for e in e_new)
       and any(e.startswith("أوّلُ لغةٍ ") for e in e_order),
       "مِجَسُّ L2 يقبل اللقطةَ المُرقَّعة، ويرفض الخامَ بأسبابه السبعة، وسطرًا ناقصًا من [Setup]، ورسالةً بلا بادئةٍ من كلّ عائلة،"
       " ونافذةً بلا سطرٍ لكلّ اللغات أو بنصٍّ إنجليزيّ أو جديدة، والعربيّةَ بعد لغةٍ أخرى",
       f"مُرقَّعة {e_ok} · خام ينقصه {raw_miss} من {e_raw} · سابقة {e_prev} · عائلات {fam} · بلا سطر {e_bare}"
       f" · نافذة {e_box} · جديدة {e_new} · ترتيب {e_order}")

# ── (٧) على Inno: جدولٌ مُلتزَم، ومقارنتُه بـDefault.isl حين يحضر ──
REF_DOC = json.loads(_rw(os.path.join(ROOT, "tests", "static", "inno_default_messages.json")))
REF = REF_DOC["messages"]
unknown = [k for k in MSG if k not in REF]
bad_tok = [k for k in MSG if k in REF and k not in ar.APP_NAME_ARGS and tok(MSG[k]) != REF[k]]
report(not unknown and not bad_tok, "مفاتيحُ [Messages] معروفةٌ لـInno ورموزُها كرموزه (‏ISCC يتجاهل المجهولَ بتحذيرٍ صامت)",
       f"مجهولة {unknown} · رموزٌ تخالف {bad_tok}")
inno = os.environ.get("MIHRAB_INNO_DIR") or os.path.join(ROOT, ".upstream", "vscode", "node_modules", "innosetup", "bin")
if os.path.isfile(os.path.join(inno, "Default.isl")):
    live = {k: tok(v) for k, v in _isl(_rw(os.path.join(inno, "Default.isl"))).get("Messages", {}).items()}
    pkg = os.path.join(os.path.dirname(os.path.normpath(inno)), "package.json")  # ‏innosetup/package.json
    ver = json.loads(_rw(pkg)).get("version") if os.path.isfile(pkg) else None
    if ver is None and os.environ.get("MIHRAB_REQUIRE_UPSTREAM") != "1":
        # ‏MIHRAB_INNO_DIR إلى نسخةٍ بلا package.json: الجدولُ يُقاس، والإصدارُ يُعلَن غيرَ مقيس.
        print(f"  ⏭️  إصدارُ innosetup — لا package.json فوق {inno}")
        ver = REF_DOC["innosetup"]
    report(live == REF and ver == REF_DOC["innosetup"],
           "جدولُ مفاتيح Inno المُلتزَم = Default.isl الحاضر، وإصدارُه إصدارُ innosetup المثبَّت (ترقيتُه تُحدِّثه)",
           f"إصدار {ver} لا {REF_DOC['innosetup']} · ناقصة {sorted(set(live) - set(REF))[:4]} · "
           f"زائدة {sorted(set(REF) - set(live))[:4]} · رموز {[k for k in REF if k in live and live[k] != REF[k]][:4]}")
    # سطرُ حالةٍ بـ«جاري» أو «يجري» أو «يتم» في Arabic.isl الحاضر نفسِه [UXJ-01]: ترقيةُ Inno تضيف رسائل، فالقائمةُ
    # المكتوبةُ أعلاه لا تكفي. يُقرأ [Messages] كلُّه، و[CustomMessages] بما يستعمله code.iss وحدَه (‏{cm:…} و
    # ‏CustomMessage('…'))، فغيرُه لا يُعرض. والنمطُ أوّلَ النصّ: «لم يتم» و«يتمكن» داخل الجملة صحيحتان.
    # ويُستثنى ما لا يبلغه المعالجُ، ولكلٍّ سببُه.
    _UNUSED = {
        "ExtractingLabel": "صفحةُ فكّ الضغط (‏TExtractionWizardPage)، ولا يُنشئها code.iss",
        "ExtractionLabel": "اسمُها نفسُها في Inno 6.4.1 (‏ExtractingLabel بعده)",
        "StatusDownloadFiles": "صفحةُ التنزيل، ولا يُنشئها code.iss",
        "StatusCreateIniEntries": "لا قسمَ [INI] في code.iss",
    }
    _ar_isl = os.path.join(inno, "Languages", "Arabic.isl")
    _used_cm = set(re.findall(r"\{cm:(\w+)", out)) | set(re.findall(r"CustomMessage\('(\w+)'\)", out))
    _live_jari = None
    if os.path.isfile(_ar_isl):
        _secs = _isl(_rw(_ar_isl))
        _cands = list(_secs.get("Messages", {}).items()) + [kv for kv in _secs.get("CustomMessages", {}).items()
                                                            if kv[0] in _used_cm]
        _live_jari = {k for k, v in _cands if re.match(r"\s*(?:جاري|يجري|يتم)", v)}
    _left = sorted(_live_jari - set(MSG) - set(CM) - set(_UNUSED)) if _live_jari is not None else None
    report(_live_jari is not None and not _left,
           "كلُّ سطرِ حالةٍ بـ«جاري» أو «يجري» أو «يتم» في Arabic.isl الحاضر مدهوسٌ، أو لا يبلغه المعالجُ بسببٍ مكتوب",
           f"لا Arabic.isl في {_ar_isl}" if _live_jari is None else f"غيرُ مدهوس {_left}")
elif os.environ.get("MIHRAB_REQUIRE_UPSTREAM") == "1":
    # وظيفةُ البناء: ‏innosetup حاضرٌ بعد build.sh (‏`^6.4.1` في المنبع قد يصير 6.5)، فغيابُه عطبٌ لا تخطّ.
    report(False, "جدولُ مفاتيح Inno على Default.isl نفسِه", f"لا Default.isl في {inno} والمنبعُ مطلوب")
    report(False, "سطورُ الحالة في Arabic.isl الحاضر", f"لا innosetup في {inno} والمنبعُ مطلوب")
else:
    skipped += 2
    print("  ⏭️  جدولُ مفاتيح Inno على Default.isl، وسطورُ الحالة في Arabic.isl — لا innosetup هنا (‏.upstream أو MIHRAB_INNO_DIR)")

TOTAL = 2 + 3 + 6 + 11 + 5 + 1 + 3 - skipped
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL}" + (f" · ⏭️ {skipped} لم يُقَس" if skipped else "") + " ───")
sys.exit(1 if bad else 0)
