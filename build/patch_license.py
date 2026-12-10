#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رخصةُ محراب في التطبيق وفي المثبِّت [LIC-01] — الطبقة 3.

## العطب

‏`prepare_vscode.sh` (‏VSCodium) ينسخ رخصةَ VSCodium إلى `LICENSE.txt` في جذر الشجرة، ومنه:
  ‏• يُشحن `resources/app/LICENSE.txt` في التطبيق على المنصّات الثلاث (‏`product.licenseFileName`)؛
  ‏• ويحوّله `build/windows/rtf/make.sh` إلى `LICENSE.rtf` = صفحةُ الترخيص في مثبِّت ويندوز.
فكان من يثبّت محرابًا يقرأ رخصةً أصحابُها مساهمو VSCodium وMicrosoft، **ولا ذِكرَ لمحراب فيها** — بينما
‏`LICENSE` المستودع يقول صاحبًا آخر، وخصائصُ `Mihrab.exe` صيغةً ثالثة.

## الرقعة

١. ‏`LICENSE.txt` ⇐ `LICENSE` المستودع حرفًا (بنهايات الملفّ الذي وجده). **وقبل الكتابة** يُقرأ أصحابُ الحقوق
   في رخصة المنبع: من ليس منهم في `LICENSE` يُسقط البناء — MIT تشترط بقاءَ إشعاره، وحذفُه صامتًا مخالفة.
   وكذلك سطرُ حقوقٍ لا يُفهم (‏`licensing.NoticeError`)، ورخصةُ منبعٍ ليست نصَّ MIT القياسيَّ حرفًا: نسخُ رخصتنا
   فوق رخصةٍ أخرى — أو فوق MIT أُضيف إليها قيد — ليس قرارًا يُتّخذ صامتًا.
٢. ‏`LICENSE-mihrab.rtf` ⇐ `licensing.rtf()`: الجملةُ العربيّةُ من اليمين ثمّ النصُّ الإنجليزيّ. اسمٌ غيرُ
   ‏`LICENSE.rtf` لأنّ `make.sh` يُشغَّل **بعد** الحقن ويكتب ذاك من جديد بترميزٍ يُفسد العربيّة.
٣. ‏`build/win32/code.iss`: الماكرو `LocalizedLanguageFile` يعيد `LICENSE-mihrab.rtf` لكلّ لغة — فـ`LICENSE.rtf` الذي
   يكتبه `make.sh` بعدنا لا يُقرأ. وكان الماكرو يختار `licenses/LICENSE-<لغة>.rtf` إن وُجد المجلّد: لا يوجد اليوم في
   الشجرتين، لكنّ رخصةً تختلف باختلاف لغة المعالج نقيضُ المقصود، فلا يبقى الفرع.

**يُتحقَّق من كلّ شيءٍ قبل كتابة أيّ شيء**: رخصةٌ مرفوضةٌ لا تترك `code.iss` مرقَّعًا ولا صفحةً مكتوبة.
يُشغَّل **بعد** `prepare_vscode.sh`. idempotent: الوسمُ `mihrab-license` في `code.iss`، و`LICENSE.txt` يُتخطّى
إن طابق. كتابة ذرّيّة.

الاستعمال: python build/patch_license.py <جذر مصدر vscode>
"""
import io
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.join(_HERE, "lib")
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
sys.path.insert(0, _LIB)
try:
    import licensing  # noqa: E402
finally:
    sys.dont_write_bytecode = _dwb
    sys.path.remove(_LIB)

MARK = "mihrab-license"
RTF_NAME = "LICENSE-mihrab.rtf"
LICENSE_TXT = "LICENSE.txt"
ISS = "build/win32/code.iss"

FILES = [LICENSE_TXT, ISS]

# الأسطرُ الخمسةُ الأولى في `code.iss` كما هي في المنبع (نهاياتُ LF؛ يُطابَق بعد توحيدها).
_ISS_OLD = (
    "#define RootLicenseFileName FileExists(RepoDir + '\\LICENSE.rtf') ? 'LICENSE.rtf' : 'LICENSE.txt'\n"
    "#define LocalizedLanguageFile(Language = \"\") \\\n"
    "    DirExists(RepoDir + \"\\licenses\") && Language != \"\" \\\n"
    "      ? ('; LicenseFile: \"' + RepoDir + '\\licenses\\LICENSE-' + Language + '.rtf\"') \\\n"
    "      : '; LicenseFile: \"' + RepoDir + '\\' + RootLicenseFileName + '\"'\n"
)
# التوقيعُ كما هو (‏12 سطرًا في `[Languages]` تمرّر `Language`، والإنجليزيّةُ والعربيّةُ بلا وسيط)، والجسمُ لا يقرؤه.
_ISS_NEW = (
    "; " + MARK + " [LIC-01]: رخصةٌ واحدةٌ لكلّ لغة، من LICENSE المستودع (build/patch_license.py)\n"
    "#define LocalizedLanguageFile(Language = \"\") \\\n"
    "    '; LicenseFile: \"' + RepoDir + '\\" + RTF_NAME + "\"'\n"
)


def _read(path):
    with io.open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _eol(text):
    crlf = text.count("\r\n")
    return "\r\n" if crlf > text.count("\n") - crlf else "\n"


def _write_atomic(path, text, eol="\n", encoding="utf-8"):
    if eol == "\r\n":
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    tmp = path + ".mihrab-tmp"
    try:
        with io.open(tmp, "w", encoding=encoding, newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _plan_license_txt(root, ours):
    """⇐ (نصٌّ يُكتب أو None للتخطّي، نهاياتُه) — أو يرفع ValueError برسالته."""
    raw = _read(os.path.join(root, LICENSE_TXT))
    text = raw.replace("\r\n", "\n")
    if text.strip() == ours.strip():
        print("  ⏭️  %s — رخصةُ محراب مسبقًا." % LICENSE_TXT)
        return None, None
    if not licensing.is_mit(text):
        raise ValueError("%s في المنبع ليس نصَّ MIT القياسيّ — تغيّرت رخصةُ المنبع أو أُضيف إليها قيد؟ "
                         "راجعها قبل أن تُنسخ رخصتُنا فوقها." % LICENSE_TXT)
    try:
        theirs = licensing.holders(text)
    except licensing.NoticeError as e:
        raise ValueError("في رخصة المنبع سطرُ حقوقٍ لا يُفهم صاحبُه: %s — أضِف سطرَه إلى LICENSE وصيغتَه إلى "
                         "build/lib/licensing.py." % " · ".join(e.args[0]))
    have = {h.lower() for h in licensing.holders(ours)}
    lost = [h for h in theirs if h.lower() not in have]
    if lost:
        raise ValueError("في رخصة المنبع صاحبُ حقٍّ ليس في LICENSE: %s — أضِف سطرَه إلى LICENSE (‏MIT تشترط "
                         "بقاءَ إشعاره)." % " · ".join(lost))
    return ours, _eol(raw)


def _plan_code_iss(root):
    raw = _read(os.path.join(root, *ISS.split("/")))
    if MARK in raw:
        print("  ⏭️  %s — مُرقَّع مسبقًا." % ISS)
        return None, None
    text = raw.replace("\r\n", "\n")
    n = text.count(_ISS_OLD)
    if n != 1:
        raise ValueError("%s: ماكرو الرخصة وُجد %d مرّة والمتوقَّع 1 — تغيّر المنبع؟\n   المرساة: %s"
                         % (ISS, n, _ISS_OLD.split("\n")[0]))
    return text.replace(_ISS_OLD, _ISS_NEW), _eol(raw)


def main():
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_license.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    root = sys.argv[1]
    ours = licensing.license_text()

    plans, errors = [], []
    for rel, plan in ((LICENSE_TXT, lambda: _plan_license_txt(root, ours)), (ISS, lambda: _plan_code_iss(root))):
        try:
            text, eol = plan()
        except (OSError, ValueError) as e:
            errors.append("%s: %s" % (rel, e))
            continue
        if text is not None:
            plans.append((rel, text, eol))
    if errors:
        for e in errors:
            print("⚠️ " + e, file=sys.stderr)
        print("❌ رقعةُ الرخصة لم تُطبَّق، ولم يُكتب شيء.", file=sys.stderr)
        return 1

    try:
        for rel, text, eol in plans:
            _write_atomic(os.path.join(root, *rel.split("/")), text, eol)
            print("  ✅ %s" % rel)
        _write_atomic(os.path.join(root, RTF_NAME), licensing.rtf(ours), encoding="ascii")
    except OSError as e:
        print("⚠️ تعذّرت الكتابة: %s" % e, file=sys.stderr)
        print("❌ رقعةُ الرخصة لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ رُقِّعت الرخصة: LICENSE.txt وصفحةُ المثبِّت (%s) من LICENSE المستودع." % RTF_NAME)
    return 0


if __name__ == "__main__":
    sys.exit(main())
