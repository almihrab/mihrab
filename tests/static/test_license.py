# -*- coding: utf-8 -*-
"""[LIC-01] رخصةُ محراب بصيغةٍ واحدةٍ في كلّ مكان، من `LICENSE` المستودع.

  ‏(١) ‏`LICENSE`: نصُّ MIT، وأوّلُ أصحابه `licensing.HOLDER`، وفيه كلُّ صاحبِ حقٍّ في رخصة المنبع (اللقطة).
  ‏(٢) صفحةُ المثبِّت (‏`licensing.rtf`): ‏ASCII، أقواسُها متوازنة، والجملةُ العربيّةُ ونصُّ `LICENSE` كلُّه فيها.
  ‏(٣) ‏`patch_license.py` على لقطة المنبع، بنهايات LF وCRLF: ‏`LICENSE.txt` = ‏`LICENSE`، و`code.iss` يعرض
      صفحتَنا لكلّ لغة، والمرّةُ الثانية لا تغيّر. ورخصةُ منبعٍ فيها صاحبٌ ليس عندنا، أو ليست MIT، تُسقطه.
  ‏(٤) الصيغةُ نفسُها في الباقي: ‏`LegalCopyright` في `Mihrab.exe`، و`licenseName` في الهويّة، وحقلُ
      ‏`license` في امتدادات محراب، والجملةُ العربيّةُ في README.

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
PATCHER = os.path.join(BUILD, "patch_license.py")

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


OURS = licensing.license_text()
UP_LICENSE = _rw(os.path.join(SNAP, "LICENSE.txt"))
UP_ISS = _rw(os.path.join(SNAP, *patch.ISS.split("/")))

# ── (١) LICENSE ──
hs = licensing.holders(OURS)
report(licensing.is_mit(OURS), "LICENSE نصُّ MIT", OURS[:80])
report(hs[:1] == [licensing.HOLDER], "أوّلُ أصحاب الحقوق في LICENSE: " + licensing.HOLDER, repr(hs))
lost = [h for h in licensing.holders(UP_LICENSE) if h.lower() not in {x.lower() for x in hs}]
report(not lost, "كلُّ صاحبِ حقٍّ في رخصة المنبع (اللقطة) في LICENSE", " · ".join(lost))
report(not re.search(r"[^\x00-\x7f]", OURS), "LICENSE إنجليزيٌّ خالص (أدواتُ كشف الرخص تقارنه بنصّ MIT)",
       "حرفٌ غيرُ ASCII")

# ── (٢) صفحةُ المثبِّت ──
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
report(plain.startswith(licensing.STATEMENT_AR), "الجملةُ العربيّةُ أوّلَ الصفحة", plain[:80])
report(re.sub(r"\s+", " ", OURS).strip() in plain, "نصُّ LICENSE كلُّه في الصفحة، بترتيبه")
report("\\rtlpar" in rtf and "\\fcharset178" in rtf, "العربيّةُ فقرةٌ من اليمين بخطٍّ عربيّ")

# ── (٣) المرقِّع على لقطة المنبع ──
for eol in ("\n", "\r\n"):
    tag = "LF" if eol == "\n" else "CRLF"
    with tempfile.TemporaryDirectory() as d:
        lic, iss = os.path.join(d, "LICENSE.txt"), os.path.join(d, *patch.ISS.split("/"))
        _rw(lic, UP_LICENSE.replace("\n", eol))
        _rw(iss, UP_ISS.replace("\n", eol))
        rc1, out1 = _run(d)
        a_lic, a_iss = _rw(lic), _rw(iss)
        page = io.open(os.path.join(d, patch.RTF_NAME), encoding="ascii").read()
        rc2, out2 = _run(d)
        twice = (_rw(lic), _rw(iss))
    report(rc1 == 0 and a_lic.replace("\r\n", "\n") == OURS, tag + ": ‏LICENSE.txt = ‏LICENSE", out1[-300:])
    report(a_lic.count("\r\n") == (a_lic.count("\n") if eol == "\r\n" else 0)
           and a_iss.count("\r\n") == (a_iss.count("\n") if eol == "\r\n" else 0),
           tag + ": نهاياتُ الملفّين كما وُجدت")
    report(page == rtf, tag + ": ‏" + patch.RTF_NAME + " = ‏licensing.rtf()")
    sec = re.search(r"^\[Languages\]\r?\n(.*?)(?=^\[)", a_iss, re.S | re.M)
    langs = re.findall(r"^Name: .*$", sec.group(1) if sec else "", re.M)
    report(patch.MARK in a_iss and "licenses\\LICENSE-" not in a_iss and "RootLicenseFileName" not in a_iss
           and "'\\" + patch.RTF_NAME + "\"'" in a_iss
           and langs and all("{#LocalizedLanguageFile" in ln for ln in langs),
           tag + ": ‏code.iss يعرض " + patch.RTF_NAME + " لكلّ لغة (" + str(len(langs)) + ")", a_iss[:300])
    report(rc2 == 0 and twice == (a_lic, a_iss), tag + ": المرّةُ الثانيةُ لا تغيّر", out2[-300:])

# رخصةُ منبعٍ فيها صاحبٌ ليس في LICENSE، وأخرى ليست MIT: يسقط البناءُ ولا يُكتب شيء.
for label, text in (("صاحبُ حقٍّ جديدٌ في المنبع", UP_LICENSE.replace(
                        "Microsoft Corporation", "Microsoft Corporation\nCopyright (c) 2027 Someone New", 1)),
                    ("رخصةُ المنبع ليست MIT", "Apache License\nVersion 2.0, January 2004\n")):
    with tempfile.TemporaryDirectory() as d:
        lic = os.path.join(d, "LICENSE.txt")
        _rw(lic, text)
        _rw(os.path.join(d, *patch.ISS.split("/")), UP_ISS)
        rc, out = _run(d)
        report(rc == 1 and _rw(lic) == text, label + " ⇐ يسقط البناءُ ولا تُنسخ رخصتُنا", "خرج %d" % rc)

# ── (٤) الصيغةُ نفسُها في الباقي ──
report(meta.COPYRIGHT_TAIL == " %s — %s License" % (licensing.HOLDER, licensing.SPDX),
       "LegalCopyright في Mihrab.exe: ‏<السنة>" + meta.COPYRIGHT_TAIL, repr(meta.COPYRIGHT_TAIL))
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
