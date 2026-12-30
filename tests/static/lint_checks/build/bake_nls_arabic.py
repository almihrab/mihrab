# -*- coding: utf-8 -*-
"""فحصُ `build/bake_nls_arabic.py`: ترجمةٌ تُنقَل من وحدةٍ أخرى بالمفتاح نفسِه لا تصل نصًّا يقول غيرَها.

ظهر وصفُ إعدادٍ اسمًا لقائمةٍ («يتحكم في طريقة عرض أحرف المسافات البيضاء.» في عرض ← المظهر)، و«{0}، مثبت» عنوانًا بلا قيمة:
نحوُ أربعين نصًّا كهذه في 1.143.18660، لأنّ النقلَ كان يقيس المفتاحَ وحدَه. تشغيلُه وحدَه:
‏`python tests/static/lint_patchers.py --module build.bake_nls_arabic`.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import BUILD, ROOT, check

_AR = "عربيّةٌ منقولة"
# (ما يُقاس، إنجليزيّةُ الوحدة المترجَمة أو None لوحدةٍ ليست في المنبع، إنجليزيّةُ الموضع، العربيّة، أتُنقَل؟)
# والإنجليزيّةُ والعربيّةُ صفّان حين يكون المفتاحُ في وحدتين.
_CASES = (
    ("النصُّ نفسُه", "zz same", "zz same", _AR, True),
    ("حالةُ الأحرف وعلامةُ الاختصار", "&&Zz Save", "zz save", _AR, True),
    ("وحدةٌ ليست في المنبع", None, "zz moved", _AR, True),
    ("وحدةٌ ليست في المنبع وللنصّ ترجمتُه", None, "Delete...", _AR, False),
    ("نصٌّ آخر بالمفتاح نفسِه", "zz controls how it renders.", "zz render", _AR, False),
    ("نقاطُ الحذف", "zz delete", "zz delete...", _AR, False),
    ("حاملٌ لا يملؤه الموضع", None, "zz pinned", _AR + " {0}", False),
    ("وحاملٌ ثانٍ", None, "zz {0} pinned", _AR + " {0} {1}", False),
    ("وحدتان وإحداهما بالنصّ نفسِه", ("zz elsewhere", "zz two"), "zz two", (_AR, _AR), True),
    ("مفتاحٌ له ترجمتان", ("zz many", "zz many"), "zz many", (_AR, _AR + " أخرى"), False),
)


# ما كان يظهر بنصٍّ مستعارٍ خطأ، كما يُخبَز من الملفّين الحقيقيّين: (وحدة، مفتاح، إنجليزيّة، عربيّة). والموافقاتُ تحذيرٌ يُقرأ قبل القبول.
_WS = "vs/workbench/contrib/codeEditor/browser/toggleRenderWhitespace"
_WARN = "vs/workbench/contrib/chat/common/chatPermissionWarnings"
_TEXTS = (
    ("vs/workbench/contrib/emmet/browser/actions/expandAbbreviation", "miEmmetExpandAbbreviation", "Emmet: E&&xpand Abbreviation", "توسيع اختصار Emmet"),
    (_WS, "renderWhitespace", "Render Whitespace", "إظهار المسافات"),
    (_WS, "renderWhitespace.setNone", "Set Render Whitespace to None", "عدم إظهار المسافات"),
    (_WS, "renderWhitespace.setBoundary", "Set Render Whitespace to Boundary", "إظهار المسافات عدا المفردة بين الكلمات"),
    (_WS, "renderWhitespace.setSelection", "Set Render Whitespace to Selection", "إظهار المسافات في النص المحدد"),
    (_WS, "renderWhitespace.setAll", "Set Render Whitespace to All", "إظهار كل المسافات"),
    (_WS, "renderWhitespace.setTrailing", "Set Render Whitespace to Trailing", "إظهار المسافات في آخر السطر"),
    (_WARN, "permissions.assisted.warning.title", "Enable {0}?", "تفعيل «{0}»؟"),
    (_WARN, "permissions.autoApprove.warning.title", "Enable {0}?", "تفعيل «{0}»؟"),
    (_WARN, "permissions.autoApprove.warning.detail",
     "{0} will auto-approve all tool calls without asking for confirmation. This includes file edits, terminal commands, and external tool calls.\n\n"
     "To make this the starting permission level for new sessions, change the [{1}](command:workbench.action.openSettings?%5B%22{1}%22%5D) setting.",
     "مع «{0}» تجري الموافقة تلقائيًّا على كلّ استدعاءات الأدوات دون طلب تأكيد. يشمل ذلك تعديلات الملفّات، وأوامر الطرفيّة، واستدعاءات الأدوات الخارجيّة.\n\n"
     "لجعل هذا مستوى الأذونات المبدئيّ للجلسات الجديدة، غيّر إعداد [{1}](command:workbench.action.openSettings?%5B%22{1}%22%5D)."),
    (_WARN, "permissions.autopilot.warning.title", "Enable Autopilot?", "تفعيل «الطيّار الآليّ»؟"),
)


def _bake(pack, rows):
    """يشغّل الخَبزَ على شجرةٍ صغيرة: حزمةُ اللغة `pack`، ونصوصٌ (وحدة، مفتاح، إنجليزيّة) ⇒ النصوصُ بعده بترتيبها."""
    tmp = tempfile.mkdtemp(prefix="mihrab-borrow-")
    try:
        out, tr = os.path.join(tmp, "out"), os.path.join(tmp, "extensions", "language-pack-ar", "translations")
        os.makedirs(out)
        os.makedirs(tr)
        for path, data in ((os.path.join(out, "nls.keys.json"), [[m, [k]] for m, k, _en in rows]),
                           (os.path.join(out, "nls.messages.json"), [en for _m, _k, en in rows]),
                           (os.path.join(tr, "main.i18n.json"), {"contents": pack})):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        r = subprocess.run([sys.executable, "-B", os.path.join(BUILD, "bake_nls_arabic.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"bake_nls_arabic.py فشل على الشجرة الصغيرة: {(r.stderr or r.stdout).strip()[-300:]}"
        with open(os.path.join(out, "nls.messages.json"), encoding="utf-8") as f:
            return json.load(f)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("الخَبزُ لا ينقل ترجمةَ مفتاحٍ إلى نصٍّ إنجليزيٍّ آخر، ولا نصًّا يحمل {n} لا تُملأ", subject="build/bake_nls_arabic.py")
def _borrowed_text_matches():
    rows, pack = [], {}
    for i, (_name, source, text, ar, _moves) in enumerate(_CASES):
        for n, (en, one) in enumerate(zip(source, ar) if isinstance(source, tuple) else [(source, ar)]):
            pack[f"vs/from{i}-{n}"] = {f"k{i}": one}
            if en is not None:
                rows.append((f"vs/from{i}-{n}", f"k{i}", en))
        rows.append((f"vs/to{i}", f"k{i}", text))
    baked = dict(zip((m for m, _k, _en in rows), _bake(pack, rows)))
    with open(os.path.join(BUILD, "mihrab_ar_supplement.json"), encoding="utf-8") as f:
        own = json.load(f)
    assert any(text in own for _n, _s, text, _a, _m in _CASES), "لا حالةَ لنصٍّ له ترجمةٌ في الملفّ التكميليّ — بدّل «Delete...» بنصٍّ منه"
    wrong = [f"{name}: «{baked[f'vs/to{i}']}»" for i, (name, _s, text, ar, moves) in enumerate(_CASES)
             if baked[f"vs/to{i}"] != ((ar[0] if isinstance(ar, tuple) else ar) if moves else own.get(text, text))]
    assert not wrong, "نقلُ الترجمة بالمفتاح أخطأ في: " + " · ".join(wrong)


@check("أسماءٌ كانت تُستعار خطأً، وعناوينُ نوافذ الموافقة التلقائيّة: تُخبَز بنصّها من الحزمة والملفّ التكميليّ", subject="build/bake_nls_arabic.py",
       reads=["extensions/language-pack-ar/translations/main.i18n.json", "build/mihrab_ar_supplement.json"])
def _corrected_texts_baked():
    with open(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"), encoding="utf-8") as f:
        pack = json.load(f)["contents"]
    got = _bake(pack, [t[:3] for t in _TEXTS])
    wrong = [f"{key}: «{ar}» لا «{want}»" for (_m, key, _en, want), ar in zip(_TEXTS, got) if ar != want]
    assert not wrong, "نصٌّ مصحَّحٌ لا يُخبَز كما كُتب: " + " · ".join(wrong)
