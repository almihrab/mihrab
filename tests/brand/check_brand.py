#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L0 — حارسُ الهويّة في النصّ المُصيَّر (م1).

طبقتان في ملفٍّ واحدٍ لأنّهما تشهدان لشيءٍ واحد:

  (أ) **سلوكُ القاعدة**: أنّ `build/mihrab_brand.py` يستبدل ما ينبغي ويصون ما ينبغي.
      قاعدةٌ بلا اختبارٍ تنجرف بصمت — والانجرافُ هنا يعني إمّا تسرّبَ اسمٍ أو كذبًا
      على المستخدم (وعدًا بسوقٍ لا وجودَ له).

  (ب) **حالُ المصادر**: أنّ ملفّاتِ الترجمة **المصدريّة** في المستودع خاليةٌ من تسرّبٍ
      لا يغطّيه التطبيع. هذا جردٌ لا حكم: يطبع ما بقي ويُفشِل فقط على «VSCodium» بعد
      التطبيع — أي على تسرّبٍ لا عذرَ له.

الاستعمال: python tests/brand/check_brand.py
"""
import json
import os
import pathlib
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
sys.path.insert(0, os.path.join(ROOT, "build"))
import mihrab_brand as B  # noqa: E402

NAME = B.NAME
fails = []
oks = 0


def check(label, cond, detail=""):
    global oks
    if cond:
        oks += 1
    else:
        fails.append(f"{label}{(' — ' + detail) if detail else ''}")


def same(label, src, expected):
    got, _n = B.rebrand(src)
    check(label, got == expected, f"«{got}» ≠ «{expected}»")


# ── (أ) سلوكُ القاعدة ──────────────────────────────────────────────────────────
print("── الهويّة: سلوكُ قاعدة التطبيع ──")

# 1) اسمُ التوزيعة الأمّ: لا استثناءَ له في أيّ سياق.
same("VSCodium يُستبدَل في جملةٍ عربيّة",
     "افتراضيًّا، يُطلق VSCodium إكمال القيمة.",
     f"افتراضيًّا، يُطلق {NAME} إكمال القيمة.")
check("مسارٌ بفراغٍ داخله يُصان كاملًا",
      B.rebrand("افتح C:/Program Files/VSCodium/bin")[0]
      == "افتح C:/Program Files/VSCodium/bin",
      B.rebrand("افتح C:/Program Files/VSCodium/bin")[0])
check("ولا يبتلع المسارُ ما بعده فيُخفي تسرّبًا",
      B.rebrand("افتح C:/x ثمّ شغّل VSCodium")[0] == f"افتح C:/x ثمّ شغّل {NAME}",
      B.rebrand("افتح C:/x ثمّ شغّل VSCodium")[0])
same("لامُ الجرّ تلتحم: «لـVSCodium» ⇐ «لمحراب»",
     "دعم Emmet لـVSCodium", f"دعم Emmet ل{NAME}")
# والباءُ والكافُ والفاءُ مثلُها: «بـمحراب» عطبٌ إملائيٌّ كـ«لـمحراب» سواء.
same("باءُ الجرّ تلتحم", "دعم Emmet بـVSCodium", f"دعم Emmet ب{NAME}")
# **أثرٌ سياقيّ**: تمريرةُ إصلاحٍ لاحقةٌ على كامل النصّ كانت تُعيد كتابةَ «لـ محراب»
# الواردةِ أصلًا لمجرّد أنّ سلسلةً أخرى في الجملة استُبدلت. الالتحامُ داخل المسحة يمنعه.
same("«لـ محراب» الواردةُ أصلًا لا تُمَسّ حين يُستبدَل غيرُها",
     f"لـ {NAME} و VSCodium", f"لـ {NAME} و {NAME}")

# 2) اسمُ VS Code حين يتكلّم عن التطبيق الجاري: يُستبدَل.
same("«أعد تشغيل VS Code» عن التطبيق الجاري",
     "أعد تشغيل VS Code قبل إعادة التثبيت.",
     f"أعد تشغيل {NAME} قبل إعادة التثبيت.")
same("«Visual Studio Code» الطويل يُطابَق قبل القصير",
     "يرجى إعادة تحميل Visual Studio Code لتفعيلها.",
     f"يرجى إعادة تحميل {NAME} لتفعيلها.")
same("«VSCode» بلا فراغ",
     "افتح VSCode ثمّ أعد المحاولة.", f"افتح {NAME} ثمّ أعد المحاولة.")

# 2-ب) صِيَغُ الاسم التي كانت تتسرّب: فراغٌ مزدوجٌ وحروفٌ صغيرة.
same("«VS  Code» بفراغين لا تمرّ", "انظر VS  Code هنا", f"انظر {NAME} هنا")
same("«vscodium» بحروفٍ صغيرةٍ لا تمرّ", "شغّل vscodium الآن", f"شغّل {NAME} الآن")
same("«Code - OSS» اسمُ توزيعةٍ كذلك", "بُني على Code - OSS.", f"بُني على {NAME}.")

# 3) الإشاراتُ الصادقةُ إلى طرفٍ ثالث: تُصان — واستبدالُها كذبٌ لا تعريب.
for label, src in [
    ("سوقُ الإضافات (لا سوقَ لمحراب)", "بانر مستخدم في سوق VS Code."),
    ("معرضُ الإضافات", "الفئات المستخدمة من معرض VS Code لتصنيف الإضافة."),
    ("متجرٌ بكلمةٍ فاصلة", "افتح متجر إضافات VS Code."),
    ("سوقٌ باسم التوزيعة الأمّ لا يصير سوقًا لنا",
     "استعراض سوق VSCodium غير متاح."),
    ("معرضٌ بالإنجليزيّة", "Browse the VS Code Marketplace."),
    ("قناةُ Insiders (لا قنواتِ تحديثٍ لمحراب)",
     "إعادة التحميل للتبديل إلى إصدار Insiders من VS Code."),
    ("Insiders بشَرطةٍ فاصلة", "حمّل VS Code - Insiders."),
    ("ترتيبُ الصفة العربيّ (الصفةُ بعد الموصوف)", "إصدار VS Code التجريبيّ"),
    ("صِيغةُ الويب", "استعراض السوق غير متاح في VS Code للويب."),
    ("VS Code for the Web", "افتح VS Code for the Web."),
    ("خادمٌ ونفقٌ لا نبنيهما", "تثبيت VS Code Server ثمّ VS Code Tunnel."),
    ("سطرُ الأوامر البعيد", "جارٍ تثبيت VS Code CLI على البعيد..."),
    ("تحديثٌ لا مُحدِّثَ له", "تحديث VS Code"),
    ("حسابٌ لا مزوّدَ هويّةٍ له", "حساب VS Code"),
    ("نسبةُ السمة إلى صانعها", "سمة ألوان Monokai لـ Visual Studio Code"),
    ("النسبةُ بالصيغة القصيرة كذلك", "سمة Monokai لـVS Code"),
    ("تمييزٌ بين قوسين", "بسيط (Visual Studio Code)"),
    ("تمييزٌ بين قوسين بالصيغة القصيرة", "بسيط (VS Code)"),
]:
    got, n = B.rebrand(src)
    check(f"مصان: {label}", got == src and n == 0, f"تغيّر إلى «{got}»")

# 4) المساحاتُ الحرفيّة: عنوانٌ وشيفرةٌ ومُعوِّضٌ ومسارٌ لا تُلمَس.
for label, src in [
    ("عنوانٌ يحمل الاسم", "راجع https://code.visualstudio.com/VS Code-docs الآن"),
    ("شيفرةٌ بين شَولتين مائلتين", "استعمل `VSCodium --version` من الطرفيّة"),
    # الشَّولتان المزدوجتان: النمطُ المفردُ كان يبتلع المحدِّدَين ويترك المتنَ مكشوفًا،
    # فيصير الأمرُ المُملى على المستخدم أمرًا لا وجودَ له.
    ("شيفرةٌ بين شَولتين مزدوجتين", "شغّل ``VSCodium --version`` هنا"),
    ("مُعوِّضُ قالب", "الاسم ${VSCodium} هنا"),
]:
    got, _n = B.rebrand(src)
    check(f"مصان حرفيًّا: {label}", got == src, f"تغيّر إلى «{got}»")

# 4-ب) المسحةُ الواحدة: مصانٌ ومُستبدَلٌ في السلسلة نفسِها، كلٌّ بحكمه.
same("مصانٌ ومُستبدَلٌ جنبًا إلى جنب",
     "شغّل `VSCodium --version` ثمّ افتح VSCodium",
     f"شغّل `VSCodium --version` ثمّ افتح {NAME}")
same("سوقٌ مصانٌ وجملةٌ مُستبدَلةٌ في نصٍّ واحد",
     "افتح سوق VS Code من VS Code.", f"افتح سوق VS Code من {NAME}.")
# محرفُ NUL كان يُستعمَل مُعوِّضًا في تنفيذٍ سابقٍ بأقنعة؛ نصٌّ يحويه كان سيُفسَد صمتًا.
_nul = "قبل\x005\x00 بعد VSCodium"
check("محرفُ NUL في المصدر لا يُفسِد الناتج",
      B.rebrand(_nul)[0] == f"قبل\x005\x00 بعد {NAME}", repr(B.rebrand(_nul)[0]))

# 5) نصٌّ بلا اسمٍ لا يُمَسّ، وغيرُ النصّ يمرّ كما هو.
same("نصٌّ نظيفٌ يمرّ بلا تغيير", "افتح الملفّ ثمّ احفظه.", "افتح الملفّ ثمّ احفظه.")
check("العدمُ لا يُكسِر", B.rebrand(None) == (None, 0))
check("العددُ يمرّ كما هو", B.rebrand(7) == (7, 0))

# 6) التطبيعُ **مُتساكن** (idempotent): إعادةُ تطبيقه لا تغيّر شيئًا. لازمٌ لأنّ البناء
#    قد يمرّ على الشجرة نفسِها مرّتين، ونصٌّ يتضاعف تغييرُه يفسد صمتًا.
_once, _ = B.rebrand("يُطلق VSCodium إكمال القيمة في VS Code.")
_twice, _n2 = B.rebrand(_once)
check("التطبيعُ متساكن", _twice == _once and _n2 == 0, f"«{_once}» ⇐ «{_twice}»")

# 7) الشجرةُ المتداخلة تُطبَّع بكاملها.
_tree, _n3 = B.rebrand_tree({"a": "في VSCodium", "b": ["و VSCodium", 3], "c": None})
check("التطبيعُ يعبر القواميسَ والقوائم",
      _tree == {"a": f"في {NAME}", "b": [f"و {NAME}", 3], "c": None} and _n3 == 2,
      json.dumps(_tree, ensure_ascii=False))

# 8) اسمُ المنتج من مصدر الهويّة لا من سلسلةٍ مكرَّرة.
_pj = os.path.join(ROOT, "product-overrides", "product.json")
with open(_pj, encoding="utf-8") as _f:
    check("الاسمُ مقروءٌ من product-overrides", NAME == json.load(_f).get("nameLong"),
          f"NAME={NAME}")

# 9) مسحُ الحزمة (`scan_shipped`) — **سلوكُه مُختبَرٌ على شجرةٍ مصنوعة**، لا على الحزمة
#    وحدَها. حارسٌ لا يُختبَر إلّا على مُدخَلٍ نظيفٍ لا يُعرَف أنّه يرى شيئًا أصلًا: لو
#    عاد `[]` دائمًا لبقي أخضرَ إلى الأبد. فتُصنَع له شجرةٌ فيها تسرّبٌ يجب أن يمسكه،
#    ومفتاحٌ يجب ألّا يمسكه، وملفُّ أصلٍ يجب أن يتخطّاه.
import tempfile  # noqa: E402

with tempfile.TemporaryDirectory() as _d:
    def _w(rel, obj):
        p = os.path.join(_d, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)

    _w("out/nls.messages.json", ["مرحبًا", "أعد تشغيل VSCodium"])
    # المفتاحُ معرّفُ رسالةٍ لا يراه أحد — والقيمةُ نظيفة. قِيس في الحزمة: main.i18n.json
    # يحوي «VSCodium for Web» مفتاحًا. مسحٌ يقرأ المفاتيح يحمرّ على ما لا يُصيَّر.
    _w("ext/a/package.nls.json", {"x": "نصٌّ نظيف"})
    _w("ext/a/package.nls.ar.json", {"x": "نصٌّ نظيف"})
    _w("lp/translations/main.i18n.json", {"contents": {"m": {"VSCodium for Web": "{0} للويب"}}})
    # ملفّاتُ الأصل: فيها الاسمُ بحقٍّ (منها نُعيد البناء) — تُستثنى بالاسم لا تُصلَح.
    _w("out/nls.messages.en.json", ["Restart VSCodium"])
    _w("ext/a/package.nls.en.json", {"x": "Open VSCodium"})
    _w("lp/translations/main.i18n.orig.json", {"contents": {"m": {"k": "شغّل VSCodium"}}})

    _found, _stats = B.scan_shipped(_d)
    check("المسح: يمسك تسرّبًا في قيمةٍ مُصيَّرة", len(_found) == 1 and "nls.messages" in _found[0],
          f"{len(_found)}: {_found}")
    check("المسح: لا يحمرّ على اسمٍ في **مفتاح** رسالة",
          not any("i18n" in f_ for f_ in _found), str(_found))
    check("المسح: يتخطّى ملفّاتِ الأصل بالاسم ويعدّها", _stats["_hinges"] == 3, str(_stats))
    check("المسح: يعدّ كلَّ صنفِ سطحٍ على حدة",
          all(_stats.get(k) == 1 for k in
              ("nls.messages", "package.nls.json", "package.nls.ar.json", "i18n")), str(_stats))
    # وإن سقط التطبيعُ عن سطحٍ «محصَّنٍ» وحدَه — وهو ما كان يمرّ أخضرَ قبل هذا المسح:
    _w("ext/a/package.nls.ar.json", {"x": "أعد تشغيل VSCodium"})
    _f2, _ = B.scan_shipped(_d)
    check("المسح: يمسك سقوطَ التطبيع عن سطحٍ خامدٍ (nls.ar) — وكان يمرّ أخضرَ",
          any("package.nls.ar.json" in f_ for f_ in _f2), str(_f2))

# 10) المصطلح: «chat» كلمةٌ واحدةٌ «المحادثة» [BR-15 · T52 · D4]. جدولُ صيغٍ صريح، وما لم يُكتب يُرى ولا يُخمَّن.
print("── المصطلح: «الدردشة» ⇐ «المحادثة» ──")
same("الصيغة المعرَّفة", "افتح الدردشة", "افتح المحادثة")
same("النكرة", "دردشة جديدة", "محادثة جديدة")
same("بسوابقها: اللام والواو والباء معًا",
     "للدردشة والدردشة بالدردشة وللدردشة لدردشة", "للمحادثة والمحادثة بالمحادثة وللمحادثة لمحادثة")
same("الجمع", "الدردشات ودردشات", "المحادثات ومحادثات")
same("مع اسم المنبع في الجملة نفسِها", "الدردشة في VSCodium", f"المحادثة في {NAME}")
same("الحركةُ بعد الكلمة تبقى", "الدردشةُ", "المحادثةُ")
same("قبلها علامةُ ترقيم وبعدها", "«الدردشة»، (دردشة)", "«المحادثة»، (محادثة)")
check("صيغةٌ لم يكتبها الجدول لا تُخمَّن وتُرى", B.rebrand("دردشتك")[0] == "دردشتك"
      and B.term_residue("دردشتك") == ["دردشتك"], str(B.term_residue("دردشتك")))
check("حركةٌ وسط الكلمة لا تُخفيها عن الجرد", B.term_residue("الدَّردشة") == ["الدَّردشة"],
      str(B.term_residue("الدَّردشة")))
check("ولا جردَ على نصٍّ موحَّد", B.term_residue(B.rebrand("للدردشة السطريّة")[0]) == [])
check("المصطلحُ يُعدّ في الاستبدالات", B.rebrand("الدردشة والدردشة")[1] == 2, str(B.rebrand("الدردشة والدردشة")))
with tempfile.TemporaryDirectory() as _d:
    _w2 = lambda rel, obj: (os.makedirs(os.path.dirname(os.path.join(_d, rel)), exist_ok=True),
                            json.dump(obj, open(os.path.join(_d, rel), "w", encoding="utf-8"), ensure_ascii=False))
    _w2("out/nls.messages.json", ["افتح المحادثة", "افتح الدردشة"])          # التوحيدُ سقط عن النواة
    _w2("ext/a/package.nls.json", {"x": "دردشتك"})                          # صيغةٌ لم يكتبها الجدول
    _w2("ext/a/package.nls.ar.json", {"x": "المحادثة"})
    _w2("lp/translations/main.i18n.json", {"contents": {"m": {"الدردشة": "المحادثة"}}})  # في المفتاح: لا يُصيَّر
    _f3, _ = B.scan_shipped(_d)
    check("المسح: يمسك «الدردشة» حيث سقط التوحيد، وصيغةً لم يكتبها الجدول، لا المفتاح",
          len(_f3) == 2 and any("nls.messages" in f_ for f_ in _f3) and any("package.nls.json" in f_ for f_ in _f3), str(_f3))
    # وترجمةُ النواة في الحزمة قبل الخبز نصٌّ منبعيٌّ لم يُطبَّع بعد: البوّابةُ المبكّرة (‏include_core=False) تؤجّلها
    # مع nls.messages وتعدّها، والأخيرةُ بعد الخبز تحاسبها. كان هذا يُسقط كلَّ بناءٍ في (ط-0أ) [T52 · #289].
    _w2("lp/translations/main.i18n.json", {"contents": {"m": {"k": "افتح الدردشة"}}})
    _f5, _s5 = B.scan_shipped(_d, include_core=False)
    check("المسح المبكّر: يؤجّل ترجمةَ النواة في الحزمة (main.i18n.json) ويعدّها، لا يحاسبها قبل الخبز",
          not any("main.i18n.json" in f_ for f_ in _f5) and _s5.get("_deferred_core") == 2, f"{_f5} {_s5}")
    _f6, _ = B.scan_shipped(_d)
    check("المسح بعد الخبز: يحاسب main.i18n.json", any("main.i18n.json" in f_ for f_ in _f6), str(_f6))

# 11) «موثوق من Microsoft» ⇐ «موثوقٌ افتراضيًّا في محراب» [BR-15 · T51 · D3]. الجملُ كاملةً بنصّ المالك.
print("── المصطلح: «موثوق من Microsoft» ⇐ «موثوقٌ افتراضيًّا في محراب» ──")
same("الفاصل", "موثوق من Microsoft", f"موثوقٌ افتراضيًّا في {NAME}")
same("تلميحُ الإضافة، بفاصل السطر كما جاء (CRLF)",
     "هذه الإضافة موثوقة من Microsoft ولديها\r\nحق الوصول دائماً إلى هذا الحساب",
     f"هذه الإضافة موثوقةٌ افتراضيًّا في {NAME}،\r\nولها وصولٌ دائم إلى هذا الحساب")
same("تلميحُ خادم MCP، بفاصل السطر كما جاء (LF)",
     "خادم MCP هذا موثوق من Microsoft ولديه\nحق الوصول دائماً إلى هذا الحساب",
     f"خادم MCP هذا موثوقٌ افتراضيًّا في {NAME}،\nوله وصولٌ دائم إلى هذا الحساب")
check("العبارةُ وسط جملةٍ أخرى لا تُخمَّن وتُرى", B.rebrand("قائمة موثوق من Microsoft")[0] == "قائمة موثوق من Microsoft"
      and B.term_residue("قائمة موثوق من Microsoft") == ["موثوق من Microsoft"])
check("والإنجليزيّةُ القديمةُ تُرى (المرقِّع سقط)", B.term_residue("Trusted by Microsoft") == ["Trusted by Microsoft"]
      and B.term_residue("This extension is trusted by Microsoft and") == ["trusted by Microsoft"])
check("وصياغاتٌ أخرى بالعربيّة تُرى: «موثوق به من» و«مايكروسوفت»",
      B.term_residue("موثوق به من Microsoft") == ["موثوق به من Microsoft"]
      and B.term_residue("موثوقة من مايكروسوفت") == ["موثوقة من مايكروسوفت"],
      str((B.term_residue("موثوق به من Microsoft"), B.term_residue("موثوقة من مايكروسوفت"))))
check("ولا جردَ على الجديد بالعربيّة والإنجليزيّة",
      B.term_residue(f"موثوقٌ افتراضيًّا في {NAME} · Trusted by default in Mihrab") == [])
with tempfile.TemporaryDirectory() as _d:
    _w3 = lambda rel, obj: (os.makedirs(os.path.dirname(os.path.join(_d, rel)), exist_ok=True),
                            json.dump(obj, open(os.path.join(_d, rel), "w", encoding="utf-8"), ensure_ascii=False))
    _w3("out/nls.messages.json", [f"موثوقٌ افتراضيًّا في {NAME}", "موثوق من Microsoft"])   # التوحيدُ سقط
    _w3("ext/a/package.nls.json", {"x": "Trusted by Microsoft"})                            # المرقِّعُ سقط
    _f4, _ = B.scan_shipped(_d)
    check("المسح: يمسك نسبةَ الثقة إلى Microsoft بالعربيّة والإنجليزيّة",
          len(_f4) == 2 and any("nls.messages" in f_ for f_ in _f4) and any("package.nls.json" in f_ for f_ in _f4), str(_f4))
    check("المسح: الرسالةُ تسمّي جدولَ الإصلاح (TRUSTED_TEXTS لا CHAT_FORMS)",
          all("TRUSTED_TEXTS" in f_ and "CHAT_FORMS" not in f_ for f_ in _f4), str(_f4))

# ── (ب) حالُ ملفّات الترجمة المصدريّة ──────────────────────────────────────────
print("── الهويّة: جردُ ملفّات الترجمة المصدريّة ──")

for rel in ("build/mihrab_ext_nls_ar.json", "build/mihrab_ar_supplement.json"):
    path = os.path.join(ROOT, rel)
    if not os.path.isfile(path):
        continue
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    # **على القيمة الخام لا على المُطبَّعة**: التطبيعُ شبكةُ أمانٍ عند الكتابة، لا رخصةٌ
    # لكتابة اسم المنبع في مصدرٍ نملكه. مصدرٌ نظيفٌ يمنع أن يُنسَخ الأسلوبُ في السطر التالي.
    raw_leak, kept = [], {}
    for k, v in data.items():
        if not isinstance(v, str) or k.startswith("//"):
            continue
        if "VSCodium" in v or "Code - OSS" in v:
            raw_leak.append(v[:70])
        for m in B.leaks(v):
            kept[m] = kept.get(m, 0) + 1
    check(f"{rel}: لا «VSCodium» في قيمةٍ نملكها", not raw_leak,
          f"{len(raw_leak)} قيمة، أوّلها «{raw_leak[0] if raw_leak else ''}»")
    if kept:
        total = sum(kept.values())
        # الوصفُ يصف ما وُجد لا ما نتمنّاه: المصانُ قد يكون ميزةً لا نظيرَ لها (سوقٌ،
        # قناةٌ) وقد يكون تسميةً منسوبةً إلى صانعها — والجملةُ الواحدةُ لا تصدق عليهما.
        print(f"   ℹ️ {rel}: {total} إشارةً إلى المنبع مصانةً بقرار "
              f"({', '.join(f'{k}×{v}' for k, v in sorted(kept.items()))}).")

# والمصطلح: حزمةُ اللغة المنبعيّة بعد التطبيع بلا «الدردشة» (صيغةٌ جديدةٌ في المنبع تُرى هنا قبل أيّ بناء)،
# ومصادرُنا بلا «الدردشة» ولو قبل التطبيع: مصدرٌ نملكه يُكتب بالمصطلح لا يُصلَح عند الكتابة [T52].
_LP = os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")
with open(_LP, encoding="utf-8") as f:
    _lp = json.load(f)
_seen, _left = 0, {}
for _v in B._values(_lp):
    if "دردش" in _v:
        _seen += 1
    for _w in B.term_residue(B.rebrand(_v)[0]):
        _left[_w] = _left.get(_w, 0) + 1
check("حزمةُ اللغة: كلُّ «دردشة» فيها تصير «المحادثة» بالتطبيع (لا صيغةَ خارج CHAT_FORMS)", not _left,
      f"باقية: {_left} — أضِفها إلى CHAT_FORMS في build/mihrab_brand.py")
check("حزمةُ اللغة: الجردُ يرى الكلمة فعلًا (شاهد)", _seen > 0, "لا «دردشة» في main.i18n.json — تغيّر المسار أو الحزمة؟")
print(f"   ↳ main.i18n.json: {_seen} نصًّا فيه «الدردشة» يوحَّد كلُّه")
# وما تراه البوّابتان على الحزمة الحقيقيّة في موضعها المشحون [T52 · #289]: المبكّرةُ (قبل الخبز) ترى نصَّها الخام
# فتؤجّله ولا تحاسبه، والأخيرةُ تحاسبه — خامًا يحمرّ، وبعد التطبيع نظيف. هذا هو الترتيبُ الذي أسقط البناء.
with tempfile.TemporaryDirectory() as _d:
    _pk = os.path.join(_d, "extensions", "language-pack-ar", "translations", "main.i18n.json")
    os.makedirs(os.path.dirname(_pk))
    with open(_pk, "w", encoding="utf-8") as f:
        json.dump(_lp, f, ensure_ascii=False)
    _e, _es = B.scan_shipped(_d, include_core=False)
    check("الحزمةُ الحقيقيّة خامًا: البوّابةُ المبكّرة تؤجّلها ولا تحاسبها", not _e and _es.get("_deferred_core", 0) >= 1,
          f"{len(_e)} تسرّبًا، {_es}")
    _l, _ = B.scan_shipped(_d)
    check("الحزمةُ الحقيقيّة خامًا: البوّابةُ الأخيرة تحاسبها (فالتأجيلُ لازم)", len(_l) > 0, str(len(_l)))
    with open(_pk, "w", encoding="utf-8") as f:
        json.dump(B.rebrand_tree(_lp)[0], f, ensure_ascii=False)
    _l2, _ = B.scan_shipped(_d)
    check("الحزمةُ الحقيقيّة بعد التطبيع: البوّابةُ الأخيرة نظيفة", not _l2, str(_l2[:3]))
_isms = re.compile("موثوقة? من Microsoft")
_trusted = sum(1 for _v in B._values(_lp) if _isms.search(_v))
check("حزمةُ اللغة: عباراتُ «موثوق من Microsoft» الخمسُ كلُّها تتوحّد (شاهد)", _trusted == 5
      and not any("Microsoft" in B.rebrand(_v)[0] for _v in B._values(_lp) if _isms.search(_v)), str(_trusted))
# مصادرُنا: كلُّ ملفٍّ متتبَّعٍ لا قائمةٌ يدويّة — نقلُ ملفٍّ أو مصدرٌ عربيٌّ جديد (صفحةٌ، مرقِّعٌ يحقن نصًّا،
# رسالةُ مثبِّت) لا يُسقط الفحصَ صامتًا. المستثنى: حزمةُ اللغة (فحصُها أعلاه بعد التطبيع)، والاختبارات
# (تكتب الكلمة عمدًا حالاتٍ)، وجدولُ الصيغ نفسُه، ومرقِّعُ «Trusted by Microsoft» (القديمُ مرساتُه) [T51].
import subprocess  # noqa: E402
_TERM_SKIP = ("extensions/language-pack-ar/", "tests/", "build/mihrab_brand.py", "build/patch_trusted_label.py")
_ls = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True)
check("مصادرُنا: git ls-files يعمل", _ls.returncode == 0, _ls.stderr.decode("utf-8", "replace")[:200])
_tracked = [r for r in _ls.stdout.decode("utf-8").split("\0") if r and not r.startswith(_TERM_SKIP)]
_hits, _read, _readset = {}, 0, set()
for rel in _tracked:
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            _txt = f.read()
    except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
        continue
    _read += 1
    _readset.add(rel)
    _raw = B.term_residue(_txt)
    if _raw:
        _hits[rel] = _raw[:3]
check("مصادرُنا: «المحادثة» لا «الدردشة»، ولا ثقةٌ منسوبةٌ إلى Microsoft، في كلِّ ملفٍّ متتبَّعٍ نملكه", not _hits,
      "; ".join(f"{k}: {v}" for k, v in sorted(_hits.items())[:5]))
_must = ("build/mihrab_ext_nls_ar.json", "build/mihrab_ar_supplement.json",
         "patches/core/mihrabSettingsLexicon.ts", "site/content/policies.md")
check("مصادرُنا: المسحُ قرأ مصادرَ المصطلح فعلًا (شاهد)", all(m in _readset for m in _must),
      str([m for m in _must if m not in _readset]) + " — غابت أو لم تُقرأ (ليست UTF-8؟)")
print(f"   ↳ مصادرُنا: {_read} ملفًّا نصّيًّا متتبَّعًا بلا «الدردشة»")

# ── الخلاصة ───────────────────────────────────────────────────────────────────
print()
if fails:
    print(f"❌ حارسُ الهويّة: {len(fails)} إخفاق / {oks} نجاح")
    for f_ in fails:
        print("   ✗", f_)
    sys.exit(1)
print(f"✅ حارسُ الهويّة: {oks}/{oks}")
sys.exit(0)
