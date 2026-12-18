# -*- coding: utf-8 -*-
"""[LIC-01] رخصةُ محراب بصيغةٍ واحدةٍ في كلّ مكان، من `LICENSE` المستودع.

  ‏(١) ‏`LICENSE`: نصُّ MIT القياسيّ، وأوّلُ أصحابه `licensing.HOLDER`، وفيه كلُّ صاحبِ حقٍّ في رخصتَي المنبع:
      ‏vscode (لقطةُ L1) وVSCodium (‏`vscodium_license.txt` — ما ينسخه `prepare_vscode.sh` فوقها فعلًا، ويجده المرقِّع
      في البناء). والجدولُ المُلتزَم يُقارَن بالوسم المثبَّت في `.upstream` حين يحضر، وغيابُه فشلٌ في وظيفة البناء.
  ‏(٢) قراءةُ الرخص: ‏`holders()` على صيغ الإشعار (وسطرٌ لا يُفهم يُرفض)، و`is_mit()` على ما ليس MIT حرفًا.
  ‏(٣) صفحةُ المثبِّت (‏`licensing.rtf`): ‏ASCII، أقواسُها متوازنة، فقراتُها بعدد فقرات `LICENSE` واتّجاهُها، وكلُّ نصّها.
  ‏(٤) ‏`patch_license.py` على الرخصتين، بنهايات LF وCRLF: ‏`LICENSE.txt` = ‏`LICENSE`، و`code.iss` يعرض صفحتَنا لكلّ لغة
      ببنيةٍ يقبلها معالجُ Inno، والمرّةُ الثانية لا تغيّر. والرفضُ لا يكتب **شيئًا**. وحين يحضر ISCC على ويندوز
      يُصرَّف به سكربتٌ بالماكرو المرقَّع، ويُقرأ ناتجُ المعالج.
  ‏(٥) الصيغةُ نفسُها في الباقي: ‏`LegalCopyright` في `Mihrab.exe` وفي وثيقة التوقيع، و`licenseName` في الهويّة،
      وحقلُ `license` في امتدادات محراب، والجملةُ العربيّةُ في README.

    python tests/static/test_license.py
"""
import glob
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
BUILD = os.path.join(ROOT, "build")
SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")
VSCODIUM_FIXTURE = os.path.join(ROOT, "tests", "static", "vscodium_license.txt")
PATCHER = os.path.join(BUILD, "patch_license.py")
REQUIRE = os.environ.get("MIHRAB_REQUIRE_UPSTREAM") == "1"

_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
sys.path.insert(0, os.path.join(BUILD, "lib"))
import licensing  # noqa: E402
sys.path.pop(0)
import importlib.util  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location("_" + name, os.path.join(BUILD, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


patch = _load("patch_license")
meta = _load("patch_win_metadata")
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


def _holders(text):
    try:
        return licensing.holders(text)
    except licensing.NoticeError as e:
        return ["<يُرفض: " + " · ".join(e.args[0]) + ">"]


OURS = licensing.license_text()
UP_VSCODE = _rw(os.path.join(SNAP, "LICENSE.txt"))
UP_VSCODIUM = _rw(VSCODIUM_FIXTURE)
UP_ISS = _rw(os.path.join(SNAP, *patch.ISS.split("/")))
UPSTREAMS = (("vscode", UP_VSCODE), ("VSCodium", UP_VSCODIUM))

# ── (١) LICENSE ──
hs = _holders(OURS)
report(licensing.is_mit(OURS), "LICENSE نصُّ MIT القياسيّ", OURS[:80])
report(hs[:1] == [licensing.HOLDER], "أوّلُ أصحاب الحقوق في LICENSE: " + licensing.HOLDER, repr(hs))
for name, up in UPSTREAMS:
    lost = [h for h in _holders(up) if h.lower() not in {x.lower() for x in hs}]
    report(not lost and licensing.is_mit(up), "كلُّ صاحبِ حقٍّ في رخصة " + name + " في LICENSE", " · ".join(lost))
report(OURS.isascii(), "LICENSE إنجليزيٌّ خالص (أدواتُ كشف الرخص تقارنه بنصّ MIT)", "حرفٌ غيرُ ASCII")

# جدولُ VSCodium المُلتزَم = الوسمُ المثبَّت في upstream.json (‏.upstream مستودعُ git حين يحضر).
_tag = json.load(io.open(os.path.join(ROOT, "upstream.json"), encoding="utf-8"))["vscodium"]["tag"]
_up = os.path.join(ROOT, ".upstream")
live = None
if os.path.isdir(os.path.join(_up, ".git")):
    # الوسمُ أوّلًا (‏prepare.sh يستنسخه بـ`--branch`)، ثمّ HEAD: شجرةٌ عند الوسم بلا مرجعه محليًّا.
    for ref in (_tag, "HEAD"):
        r = subprocess.run(["git", "-C", _up, "show", ref + ":LICENSE"], capture_output=True)
        if r.returncode == 0:
            live = r.stdout.decode("utf-8").replace("\r\n", "\n")
            break
if live is not None:
    report(live == UP_VSCODIUM, "vscodium_license.txt = ‏LICENSE في وسم VSCodium المثبَّت (" + _tag + ")",
           "تغيّرت رخصةُ VSCodium: حدِّث الجدولَ من `git -C .upstream show " + _tag + ":LICENSE` وراجع LICENSE")
elif REQUIRE:
    report(False, "vscodium_license.txt على وسم VSCodium المثبَّت", "لا .upstream مستودعًا والمنبعُ مطلوب")
else:
    print("  ⏭️  vscodium_license.txt على الوسم المثبَّت — لا .upstream (يُقاس في وظيفة البناء)")

# ── (٢) قراءةُ الرخص ──
CASES = [
    ("Copyright (c) 2015 - present Microsoft Corporation", ["Microsoft Corporation"]),
    ("Copyright (c) Microsoft Corporation. All rights reserved.", ["Microsoft Corporation"]),
    ("Copyright (c) 2020 Foo, All Rights Reserved", ["Foo"]),
    ("Copyright © The Qux Authors", ["The Qux Authors"]),
    ("COPYRIGHT (C) 2015, 2016 Bar", ["Bar"]),
    ("Copyright (c) 2015 – present Baz Inc.", ["Baz Inc"]),
    ("Portions Copyright (c) 2020 Quux", ["Quux"]),
    ("(c) 2020 Corge", ["Corge"]),
    ("SPDX-FileCopyrightText: 2020 Grault", ["Grault"]),
    ("Copyright (c) 2020", None),
    ("Copyright", None),
    ("The above copyright notice and this permission notice shall be included", []),
]
for line, want in CASES:
    try:
        got = licensing.holders(line)
    except licensing.NoticeError:
        got = None
    report(got == want, "holders(" + line[:48] + ") ⇐ " + ("يُرفض" if want is None else repr(want)), repr(got))

_mit = "MIT License\n\nCopyright (c) 2020 X\n\n" + licensing.MIT_BODY + "\n"
# لفٌّ شائع: «…AUTHORS OR» آخرَ سطرٍ و«COPYRIGHT HOLDERS BE LIABLE…» أوّلَ التالي.
_wrapped = _mit.replace("AUTHORS OR COPYRIGHT HOLDERS", "AUTHORS OR\nCOPYRIGHT HOLDERS", 1)
assert _wrapped != _mit
MIT_CASES = [
    ("MIT بعنوان «The MIT License (MIT)» وBOM", "\ufeff" + _mit.replace("MIT License", "The MIT License (MIT)", 1), True),
    ("MIT أُضيف إليه قيد", _mit + "\nCommons Clause: you may not Sell the Software.\n", False),
    ("MIT بلا إخلاء الضمان", _mit.split("THE SOFTWARE IS PROVIDED")[0], False),
    ("MIT بلا جملة المنح", _mit.replace("Permission is hereby granted, free of charge,", "", 1), False),
    ("MIT بلا جملة الإشعار", _mit.replace("The above copyright notice and this permission notice shall be", "", 1), False),
    ("عنوان MIT ونصٌّ آخر", "MIT License\n\nAll rights reserved.\n", False),
    ("Apache", "Apache License\nVersion 2.0, January 2004\n", False),
    ("سطرٌ فارغٌ قبل العنوان", "\n\n" + _mit, True),
    ("MIT ملفوفًا وسطرٌ من متنه يبدأ بـ COPYRIGHT HOLDERS", _wrapped, True),
    ("سطرُ حقوقٍ بعد المتن", _mit + "\nCopyright (c) 2026 Someone Else\n", False),
]
for label, text, want in MIT_CASES:
    report(licensing.is_mit(text) is want, "is_mit: " + label + " ⇐ " + str(want))
report(licensing.holders(_wrapped) == licensing.holders(_mit),
       "holders: سطرُ المتن الملفوفُ «COPYRIGHT HOLDERS BE LIABLE» ليس صاحبَ حقوق")

# ── (٣) صفحةُ المثبِّت ──
rtf = licensing.rtf(OURS)


def _depth_ok(s):
    d = 0
    for m in re.finditer(r"\\[\\{}]|[{}]", s):
        t = m.group(0)
        d += (t == "{") - (t == "}")
        if d < 0:
            return False
    return d == 0


def _plain(s):
    """نصُّ RTF المرئيُّ تقريبًا: يفكّ `\\uN?` ويحذف الأوامر والأقواس."""
    s = re.sub(r"\\u(-?\d+)\?", lambda m: chr(int(m.group(1)) % 65536), s)
    s = re.sub(r"\\(line|par)\b ?", " ", s)
    s = re.sub(r"\{\\fonttbl.*?\}\}", "", s, flags=re.S)
    s = re.sub(r"\\[a-z]+-?\d* ?", "", s)
    s = re.sub(r"\\([\\{}])", r"\1", s).replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", s).strip()


plain = _plain(rtf)
report(rtf.isascii(), "صفحةُ المثبِّت ASCII (العربيّةُ ‎\\uN?‎ لا بايتاتٌ تحت ‎\\ansi‎)")
report(rtf.startswith("{\\rtf1") and _depth_ok(rtf), "صفحةُ المثبِّت RTF أقواسُه متوازنة")
report(plain.startswith(licensing.STATEMENT_AR + " " + licensing.INSTALLER_TAIL_AR), "الجملةُ العربيّةُ أوّلَ الصفحة",
       plain[:80])
report(re.sub(r"\s+", " ", OURS).strip() in plain, "نصُّ LICENSE كلُّه في الصفحة، بترتيبه")
# ‏[RTL-13] ‏RichEdit 5.0 لا يعكس «» ‹› في سطرٍ من اليمين، وفقرةُ المثبِّت العربيّةُ لا تبدّلها كصفحة الخصوصيّة.
_head_ar = licensing.STATEMENT_AR + " " + licensing.INSTALLER_TAIL_AR
report(not set(_head_ar) & set("\u00ab\u00bb\u2039\u203a"), "لا «» ولا ‹› في الفقرة العربيّة من صفحة الترخيص في المثبِّت [RTL-13]",
       "تُبدَّل كما في patch_installer_privacy.py، أو تُحذف")
paras = re.findall(r"\\pard.*?\\par\n", rtf, re.S)
lic_paras = re.split(r"\n\s*\n", OURS.strip())
notice_para = next((p for p in paras if "Copyright" in p and "Permission" not in p), "")
report(len(paras) == 1 + len(lic_paras), "فقراتُ الصفحة = الجملةُ + فقراتُ LICENSE (%d)" % len(lic_paras),
       "%d فقرة" % len(paras))
report(bool(paras) and paras[0].startswith("\\pard\\rtlpar\\qr") and "\\f1" in paras[0] and "\\af1" in paras[0],
       "الجملةُ فقرةٌ من اليمين، وخطُّها العربيُّ للاتّجاهين (‏«MIT» فيها لا ترجع إلى Consolas)", (paras or [""])[0][:80])
report(all(p.startswith("\\pard\\ltrpar\\ql") for p in paras[1:]), "فقراتُ LICENSE من اليسار (لا ترث اتّجاهَ الجملة)")
report(notice_para.count("\\line") == len(hs) - 1, "سطورُ الحقوق كلٌّ في سطره (%d)" % len(hs),
       "%d ‎\\line‎" % notice_para.count("\\line"))
report(licensing.rtf_escape("\ufffd\U0001F600{\\}") == "\\u-3?\\u-10179?\\u-8704?\\{\\\\\\}",
       "‎\\uN?‎ موقَّعٌ فوق 0x7FFF، وزوجٌ بديلٌ خارج المستوى الأوّل، والمحارفُ الخاصّةُ مهرَّبة",
       licensing.rtf_escape("\ufffd\U0001F600{\\}"))

# ── (٤) المرقِّع ──
# الماكرو المتوقَّع مكتوبٌ هنا حرفًا لا مأخوذًا من المرقِّع: مقارنةُ الشيء بنفسه لا تمسك عطبَه.
WANT_MACRO = ("#define LocalizedLanguageFile(Language = \"\") \\\n"
              "    '; LicenseFile: \"' + RepoDir + '\\LICENSE-mihrab.rtf\"'\n")


def _iss_errors(iss):
    """بنيةُ ما قبل `[Setup]` كما يقرؤها معالجُ Inno، والماكرو حرفًا، ونداؤه في كلّ لغة."""
    errs = []
    iss = iss.replace("\r\n", "\n")
    head = iss.split("\n[Setup]\n", 1)[0].split("\n")
    i = 0
    while i < len(head):
        ln = head[i]
        if not ln.strip() or ln.startswith(";"):
            i += 1
        elif ln.startswith("#define "):
            while i < len(head) and head[i].endswith(" \\"):
                i += 1
            if i >= len(head):
                errs.append("#define ينتهي بـ\\ قبل [Setup]")
            i += 1
        else:
            errs.append("سطرٌ خارج أيّ قسمٍ قبل [Setup]: " + ln[:60])
            i += 1
    if WANT_MACRO not in iss:
        errs.append("الماكرو ليس الصيغةَ المتوقَّعة")
    sec = re.search(r"^\[Languages\]\n(.*?)(?=^\[)", iss, re.S | re.M)
    langs = re.findall(r"^Name: .*$", sec.group(1) if sec else "", re.M)
    if not langs or not all("{#LocalizedLanguageFile" in ln for ln in langs):
        errs.append("لغةٌ لا تستدعي الماكرو")
    if patch.MARK not in iss or "RootLicenseFileName" in iss or "licenses\\" in iss:
        errs.append("بقايا الماكرو القديم أو بلا وسم")
    return errs


for up_name, up in UPSTREAMS:
    for eol in ("\n", "\r\n"):
        tag = up_name + " " + ("LF" if eol == "\n" else "CRLF")
        with tempfile.TemporaryDirectory() as d:
            lic, iss = os.path.join(d, "LICENSE.txt"), os.path.join(d, *patch.ISS.split("/"))
            _rw(lic, up.replace("\n", eol))
            _rw(iss, UP_ISS.replace("\n", eol))
            rc1, out1 = _run(d)
            a_lic, a_iss = _rw(lic), _rw(iss)
            page = io.open(os.path.join(d, patch.RTF_NAME), encoding="ascii").read() \
                if os.path.isfile(os.path.join(d, patch.RTF_NAME)) else ""
            rc2, out2 = _run(d)
            twice = (_rw(lic), _rw(iss))
        report(rc1 == 0 and a_lic.replace("\r\n", "\n") == OURS, tag + ": ‏LICENSE.txt = ‏LICENSE", out1[-300:])
        report(a_lic.count("\r\n") == (a_lic.count("\n") if eol == "\r\n" else 0)
               and a_iss.count("\r\n") == (a_iss.count("\n") if eol == "\r\n" else 0),
               tag + ": نهاياتُ الملفّين كما وُجدت")
        report(page == rtf, tag + ": ‏" + patch.RTF_NAME + " = ‏licensing.rtf()")
        errs = _iss_errors(a_iss)
        report(not errs, tag + ": ‏code.iss يعرض " + patch.RTF_NAME + " لكلّ لغة، ببنيةٍ يقبلها معالجُ Inno",
               " · ".join(errs))
        report(rc2 == 0 and twice == (a_lic, a_iss), tag + ": المرّةُ الثانيةُ لا تغيّر", out2[-300:])

# الرفضُ لا يكتب شيئًا: لا LICENSE.txt، ولا code.iss مرقَّعًا، ولا صفحة.
REJECTS = [
    ("صاحبُ حقٍّ جديدٌ في المنبع", UP_VSCODIUM.replace(
        "Microsoft Corporation", "Microsoft Corporation\nCopyright (c) 2027 Someone New", 1)),
    ("صاحبُ حقٍّ جديدٌ بلا سنة", UP_VSCODIUM.replace(
        "Microsoft Corporation", "Microsoft Corporation\nCopyright (c) Someone New. All rights reserved.", 1)),
    ("سطرُ حقوقٍ بلا صاحب", UP_VSCODIUM.replace(
        "Microsoft Corporation", "Microsoft Corporation\nCopyright (c) 2027", 1)),
    ("رخصةُ المنبع ليست MIT", "Apache License\nVersion 2.0, January 2004\n"),
    ("MIT أُضيف إليه قيد", UP_VSCODIUM + "\nCommons Clause: you may not Sell the Software.\n"),
]
for label, text in REJECTS:
    with tempfile.TemporaryDirectory() as d:
        lic, iss = os.path.join(d, "LICENSE.txt"), os.path.join(d, *patch.ISS.split("/"))
        _rw(lic, text)
        _rw(iss, UP_ISS)
        rc, out = _run(d)
        untouched = _rw(lic) == text and _rw(iss) == UP_ISS and not os.path.exists(os.path.join(d, patch.RTF_NAME))
    report(rc == 1 and untouched, label + " ⇐ يسقط البناءُ ولا يُكتب شيء", "خرج %d · %s" % (rc, out.strip()[-200:]))

# ISCC نفسُه: سكربتٌ صغيرٌ بالماكرو المرقَّع ولغتين (بلا وسيطٍ وبوسيط)، وناتجُ المعالج يُقرأ.
inno = os.environ.get("MIHRAB_INNO_DIR") or os.path.join(ROOT, ".upstream", "vscode", "node_modules", "innosetup", "bin")
iscc = os.path.join(inno, "ISCC.exe")
if os.name == "nt" and os.path.isfile(iscc):
    with tempfile.TemporaryDirectory() as d:
        _rw(os.path.join(d, "LICENSE.txt"), UP_VSCODIUM)
        _rw(os.path.join(d, *patch.ISS.split("/")), UP_ISS)
        rc0, _o = _run(d)
        head = _rw(os.path.join(d, *patch.ISS.split("/"))).replace("\r\n", "\n").split("\n[Setup]\n", 1)[0]
        script = os.path.join(d, "t.iss")
        _rw(script, '#define RepoDir "' + d + '"\n' + head + "\n[Setup]\nAppName=t\nAppVersion=1\n"
            "DefaultDirName={tmp}\\t\nOutputDir=" + d + "\\out\n\n[Languages]\n"
            'Name: "english"; MessagesFile: "compiler:Default.isl" {#LocalizedLanguageFile}\n'
            'Name: "german"; MessagesFile: "compiler:Languages\\German.isl" {#LocalizedLanguageFile("deu")}\n'
            '#expr SaveToFile(AddBackslash(SourcePath) + "pp.iss")\n')
        r = subprocess.run([iscc, "/Q", script], capture_output=True, text=True, encoding="utf-8", errors="replace")
        pp = _rw(os.path.join(d, "pp.iss")) if os.path.isfile(os.path.join(d, "pp.iss")) else ""
        want = 'LicenseFile: "' + d + '\\LICENSE-mihrab.rtf"'
    report(rc0 == 0 and r.returncode == 0 and pp.count(want) == 2,
           "ISCC يصرّف الماكرو المرقَّع، وكلُّ لغةٍ (بلا وسيطٍ وبوسيط) تعرض " + patch.RTF_NAME,
           "خرج %d · %d/2 · %s" % (r.returncode, pp.count(want), (r.stdout + r.stderr).strip()[-200:]))
elif REQUIRE and os.name == "nt":
    report(False, "ISCC يصرّف الماكرو المرقَّع", "لا ISCC.exe في " + inno + " والمنبعُ مطلوب")
else:
    print("  ⏭️  ISCC على الماكرو المرقَّع — " + ("ليس ويندوز" if os.name != "nt" else "لا ISCC.exe في " + inno)
          + " (يُقاس في وظيفة بناء ويندوز)")

# ── (٥) الصيغةُ نفسُها في الباقي ──
report(meta.COPYRIGHT_TAIL == " %s — %s License" % (licensing.HOLDER, licensing.SPDX),
       "LegalCopyright في Mihrab.exe: ‏<السنة>" + meta.COPYRIGHT_TAIL, repr(meta.COPYRIGHT_TAIL))
policy = _rw(os.path.join(ROOT, "docs", "سياسة-توقيع-الشيفرة.md"))
report("`Copyright © <السنة>" + meta.COPYRIGHT_TAIL + "` |" in policy, "وثيقةُ التوقيع تكتب LegalCopyright بالصيغة نفسِها")
with io.open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8") as f:
    product = json.load(f)
report(product.get("licenseName") == licensing.SPDX, "licenseName في الهويّة = " + licensing.SPDX
       + " (‏RPM وappdata لا يرثانه صامتًا)", repr(product.get("licenseName")))
report(product.get("licenseUrl", "").endswith("/blob/main/LICENSE"), "licenseUrl إلى LICENSE المستودع",
       product.get("licenseUrl", ""))
wrong = []
for p in sorted(glob.glob(os.path.join(ROOT, "extensions", "mihrab-*", "package.json"))):
    with io.open(p, encoding="utf-8") as f:
        if json.load(f).get("license") != licensing.SPDX:
            wrong.append(os.path.basename(os.path.dirname(p)))
report(not wrong, "حقلُ license في امتدادات محراب = " + licensing.SPDX, " · ".join(wrong))
readme = _rw(os.path.join(ROOT, "README.md"))
sec = re.search(r"^## الرخصة\n(.*?)(?=^## |\Z)", readme, re.S | re.M)
body = sec.group(1) if sec else ""
report(licensing.STATEMENT_AR in body and "](LICENSE)" in body and licensing.HOLDER in body,
       "README «الرخصة»: الجملةُ العربيّة حرفًا، ورابطُ LICENSE، وصاحبُ الحقوق", body[:120])

print(("✅" if not bad else "❌") + " [LIC-01] %d/%d" % (ran - bad, ran))
sys.exit(1 if bad else 0)
