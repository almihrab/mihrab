#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحةُ الخصوصيّة في مثبِّت ويندوز [INS-PRIV] — الطبقة 3.

## العطب

كان المعالجُ ينتقل من الترخيص إلى مكان التثبيت، ولا يقول شيئًا عمّا يتّصل به محرابٌ عبر الشبكة.
فمن يثبّته لا يعرف قبل التثبيت أنّه يسأل عن التحديثات وقائمةِ الامتدادات الخبيثة دون أن يُطلب منه، ولا
كيف يوقف ذلك. وشروطُ برنامج توقيع الشيفرة الذي نتقدّم إليه تطلب عرضَ ذلك أثناء التثبيت.

## الرقعة

١. ‏`PRIVACY-mihrab.rtf` في جذر الشجرة ⇐ `rtf()`: ما يتّصل دون أن تطلب وما يتّصل بعد إذنك **على ويندوز**، ولكلٍّ
   ما يوقفه، ثمّ ما يكشفه كلُّ اتّصال، ثمّ رابطُ صفحة الخصوصيّة على الموقع. كلُّه من `network.json` — المصدرِ الذي
   تُولَّد منه صفحةُ الموقع (‏`site/sitegen/privacy.py`)، وجملةُ الإيقاف من `network.off_text` نفسِها — فلا يقول
   المثبِّتُ غيرَ ما تقوله الصفحة. وتبدأ بنفي قياس الاستعمال وبأين الإعدادات، وتختم بسطرٍ إنجليزيٍّ والرابطِ ثانيةً.
   والعربيّةُ بلا حركات، وتبقى الشدّةُ وتنوينُ الفتح (‏`_HARAKAT`)، في النصوص الثابتة هنا وفيما يأتي من `network.json`.
٢. ‏`build/win32/code.iss`: ‏`InfoBeforeFile` في `[Setup]` ⇒ صفحةُ «معلومات» بعد صفحة الترخيص، لكلّ لغة.
   صفحةُ قراءةٍ بلا مربّع اختيار: ما يوقف كلَّ اتّصالٍ إعدادٌ في التطبيق، لا خيارٌ يُحفظ وقتَ التثبيت.
   وعنوانُ الصفحة وسطراها بالعربيّة في `patch_installer_arabic.py` (‏`WizardInfoBefore` وأخواتها).

والتثبيتُ الصامت (‏`/VERYSILENT`، ومنه التحديثُ التلقائيّ) لا يعرض صفحات، فلا يمسّه هذا.

**يُتحقَّق من كلّ شيءٍ قبل كتابة أيّ شيء**: ‏`network.json` بشكلٍ مرفوض، أو مرساةٌ لا توجد، لا تترك `code.iss`
مرقَّعًا ولا صفحةً مكتوبة. يُشغَّل **بعد** `prepare_vscode.sh`. idempotent: الوسمُ `mihrab-installer-privacy` في
`code.iss`، والصفحةُ تُكتب من جديد كلَّ مرّة (ناتجُها واحدٌ لمدخلٍ واحد). كتابة ذرّيّة.

الاستعمال: python build/patch_installer_privacy.py <جذر مصدر vscode>
"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# ‏`network.json` وعناوينُ المشروع عبر `build/lib` بجوار المرقِّع: المنفِّذُ يشغّله من مكانه في المستودع [URL-04].
_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.join(_HERE, "lib")
if not os.path.isfile(os.path.join(_LIB, "urls.py")):
    sys.exit("❌ لا build/lib/urls.py بجوار المرقِّع (" + _HERE + ") — يُشغَّل من build/ في المستودع "
             "(‏patches/apply.py)، لا من نسخةٍ في موضعٍ آخر [URL-04]")
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
sys.path.insert(0, _LIB)
try:
    import licensing  # noqa: E402
    import network  # noqa: E402
    import urls  # noqa: E402
finally:
    sys.dont_write_bytecode = _dwb
    sys.path.remove(_LIB)

MARK = "mihrab-installer-privacy"
RTF_NAME = "PRIVACY-mihrab.rtf"
ISS = "build/win32/code.iss"

FILES = [ISS]

# المرساة: آخرُ سطرٍ في كتلة المعالج من `[Setup]`. والسطرُ الجديد بعده.
_ISS_OLD = "\nWizardStyle=modern\n"
_ANCHOR = re.compile(r"(?m)^" + re.escape(_ISS_OLD.strip()) + r"$")
_ISS_NEW = (
    "\nWizardStyle=modern\n"
    "; " + MARK + " [INS-PRIV]: ما يتّصل به محرابٌ وما يوقفه، قبل التثبيت (build/patch_installer_privacy.py)\n"
    "InfoBeforeFile={#RepoDir}\\" + RTF_NAME + "\n"
)

# نصوصُ المعالج بلا تشكيل (‏`patch_installer_arabic.py`)، و`network.json` مشكولٌ لصفحة الموقع: تُحذف الحركاتُ
# والسكونُ وتنوينا الضمّ والكسر. وتبقى الشدّةُ (بلاها تُقرأ «سجّل خروجك» «سجل») وتنوينُ الفتح («شكرًا»).
_HARAKAT = re.compile("[\u064C\u064D\u064E\u064F\u0650\u0652]")

HEAD = "اتّصال محراب بالشبكة"
NO_TELEMETRY = "لا يرسل محراب قياس استعمال ولا تقارير أعطال: بناؤه بلا عناوينها."
# من يقرأ المعالجَ لم يفتح محرابًا بعد: أين الإعدادات، بأسماء القوائم في حزمة اللغة العربيّة.
WHERE = "تفتح الإعدادات في محراب من قائمة «ملف» ثمّ «التفضيلات» ثمّ «الإعدادات»، وتبحث فيها باسم الإعداد."
LEAD = {
    "automatic": "يتّصل دون أن تطلب:",
    "after_consent": "ويتّصل بعد إذنك:",
}
MORE = "وما يرسله كلّ اتّصال وإلى من، وما يتّصل حين تطلبه أنت، وما قسناه من ذلك، في صفحة الخصوصيّة:"
EN = ("Mihrab sends no telemetry or crash reports. Every connection reveals your IP address and Mihrab version. "
      "What it connects to, what each connection sends, and how to turn it off:")


def privacy_url():
    return urls.get("site") + "privacy/"


def _bare(value):
    """القيمةُ بلا علامتَي تنصيص JSON (‏`"none"` ⇐ `none`): علامةُ التنصيص محايدةُ الاتّجاه، وبين كلمةٍ لاتينيّةٍ وأخرى عربيّة
    في فقرةٍ من اليمين قد تُرسم في غير موضعها، وعنصرُ RTF في المعالج لا يعزل الاتّجاه. وفي الإعدادات تُختار القيمةُ من قائمة."""
    return value[1:-1] if len(value) >= 2 and value[0] == value[-1] == '"' else value


def _plain(s):
    return _HARAKAT.sub("", s)


def summary(data):
    """⇐ فقراتُ الصفحة بترتيبها: (‏نوع، نصّ). الأنواع: ‏head وpara وitem (عربيّةٌ من اليمين) وurl وen (من اليسار)."""
    out = [("head", HEAD), ("para", NO_TELEMETRY), ("para", WHERE)]
    for cls in ("automatic", "after_consent"):
        conns = [c for c in data["connections"] if c["class"] == cls and "win" in c["platforms"]]
        if not conns:
            continue
        out.append(("para", LEAD[cls]))
        for c in conns:
            off = c.get("off")
            out.append(("item", _plain(c["title"]) + (" \u2014 " + _plain(network.off_text(off, code=_bare)) if off else "")))
    out += [("para", _plain(data["every_connection"])), ("para", MORE), ("url", privacy_url()), ("en", EN),
            ("url", privacy_url())]
    return out


# ‏RichEdit 5.0 (‏msftedit، وهو ما يرسم به Inno صفحتَه) لا يعكس «» في سطرٍ من اليمين، ويعكس الأقواس.
# فكان «ملف» يُرى »ملف« على عدّاء ويندوز 2025 [RTL-13]. يُخزَّن كلٌّ منهما في مكان صاحبه في الفقرات العربيّة
# وحدها، فيُرى كما كُتب. وRichEdit 2.0 يعكسهما، فلو عاد إليه Inno لانقلبا: تُريه صورةُ r01 في رحلات المستخدم لمن يراجعها.
RICHEDIT50_GUILLEMETS = str.maketrans("\u00ab\u00bb", "\u00bb\u00ab")
RTL_KINDS = ("head", "para", "item")


def _stored_for_richedit50(kind, text):
    """⇐ ما يُخزَّن في الصفحة كي يرسم RichEdit 5.0 النصَّ `text` كما كُتب."""
    return text.translate(RICHEDIT50_GUILLEMETS) if kind in RTL_KINDS else text


def rtf(data):
    """صفحةُ «معلومات» في المعالج. ‏ASCII خالص (العربيّةُ `\\uN?`)، كصفحة الترخيص (‏`licensing.rtf`)."""
    style = {
        "head": "\\pard\\rtlpar\\qr\\sa120{\\f1\\af1\\b\\ab\\fs22\\afs22 %s}\\par\n",
        "para": "\\pard\\rtlpar\\qr\\sa120{\\f1\\af1\\fs20\\afs20 %s}\\par\n",
        "item": "\\pard\\rtlpar\\qr\\sa60\\li0\\ri240{\\f1\\af1\\fs20\\afs20 \\u8226? %s}\\par\n",
        "url": "\\pard\\ltrpar\\ql\\sa160{\\f0\\fs20 %s}\\par\n",
        "en": "\\pard\\ltrpar\\ql\\sa60{\\f0\\fs18 %s}\\par\n",
    }
    return ("{\\rtf1\\ansi\\ansicpg1252\\deff0\\uc1\n"
            "{\\fonttbl{\\f0\\fswiss\\fcharset0 Segoe UI;}{\\f1\\fswiss\\fcharset178 Segoe UI;}}\n"
            "\\viewkind4\n"
            + "".join(style[kind] % licensing.rtf_escape(_stored_for_richedit50(kind, text)) for kind, text in summary(data))
            + "}\n")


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


def _plan_code_iss(root):
    raw = _read(os.path.join(root, *ISS.split("/")))
    if MARK in raw:
        print("  ⏭️  %s — مُرقَّع مسبقًا." % ISS)
        return None, None
    text = raw.replace("\r\n", "\n")
    # عدُّ الأسطر لا النصّ: سطران متتاليان يتشاركان «\n» فيُعدّان بـcount() مرّةً واحدة. والاستبدالُ بالنمط نفسِه.
    n = len(_ANCHOR.findall(text))
    if n != 1:
        raise ValueError("%s: سطرُ «%s» وُجد %d مرّة والمتوقَّع 1 — تغيّر المنبع؟" % (ISS, _ISS_OLD.strip(), n))
    # ‏`InfoBeforeFile=` في `[Setup]`، أو `InfoBeforeFile:` وسيطًا في سطر لغةٍ من `[Languages]` (يغلب سطرَنا لتلك اللغة).
    if re.search(r"\bInfoBeforeFile\s*[=:]", text):
        raise ValueError("%s: في المنبع InfoBeforeFile مسبقًا — صفحةُ معلوماتٍ أخرى؟ راجعها قبل أن تُستبدل." % ISS)
    return _ANCHOR.sub(lambda m: _ISS_NEW.strip("\n"), text, count=1), _eol(raw)


def main():
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_installer_privacy.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    root = sys.argv[1]

    errors, page, plan = [], None, (None, None)
    try:
        data = network.load()
        bad = network.shape_problems(data, render=urls.render)
        if bad:
            raise ValueError("network.json: " + "؛ ".join(bad))
        page = rtf(data)
    except (OSError, ValueError) as e:
        errors.append(str(e))
    try:
        plan = _plan_code_iss(root)
    except (OSError, ValueError) as e:
        errors.append(str(e))
    if errors:
        for e in errors:
            print("⚠️ " + e, file=sys.stderr)
        print("❌ صفحةُ الخصوصيّة في المثبِّت لم تُطبَّق، ولم يُكتب شيء.", file=sys.stderr)
        return 1

    try:
        # الصفحةُ أوّلًا: إن فشلت كتابةُ code.iss بعدها بقيت صفحةٌ لا يشير إليها شيء، لا سطرٌ يشير إلى ملفٍّ غائب.
        _write_atomic(os.path.join(root, RTF_NAME), page, encoding="ascii")
        text, eol = plan
        if text is not None:
            _write_atomic(os.path.join(root, *ISS.split("/")), text, eol)
            print("  ✅ %s" % ISS)
    except OSError as e:
        print("⚠️ تعذّرت الكتابة: %s" % e, file=sys.stderr)
        print("❌ صفحةُ الخصوصيّة في المثبِّت لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ صفحةُ الخصوصيّة في المثبِّت (%s) من network.json، بعد صفحة الترخيص." % RTF_NAME)
    return 0


if __name__ == "__main__":
    sys.exit(main())
