# -*- coding: utf-8 -*-
"""‏`site/data/glossary.json`: المسردُ مصدرُ حقيقةٍ للمنتج لا للموقع وحدَه [VA-06] — لا لفظَ يمنعه في نصوصٍ نكتبها نحن
في إضافاتنا — وفجوتُه مع حزمة اللغة المورَّدة مقيسةٌ بخطٍّ أساسٍ ولا تتّسع [GLS-02]. ويمشي الأوّلُ شجرةَ `extensions/` كلَّها
(إلّا الحزمة) ولا يعلنها في `reads`: مرجعٌ يطابق كلَّ ما تحت المجلّد يكذب على `--where`.

منقولةٌ من نقطة الدخول كما هي [TST-04]. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module site.data.glossary_json` (ثوانٍ)، و`--where site/data/glossary.json` يسردها.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, check


# ── المسردُ يحكم نصوصَنا، وفجوتُه مع الحزمة لا تتّسع [VA-06] [GLS-02] (من نقطة الدخول)
@check("مسرَد المصطلحات مصدرُ حقيقةٍ للمنتج لا للموقع وحدَه [VA-06]",
       subject="site/data/glossary.json")
def _glossary_governs_product():
    """يحرس VA-06 — ولمحرابٍ مسؤوليّةٌ خاصّةٌ هنا.

    نحن نكتب نصوصَ ثلاثةِ مصادرَ في آن: إضافاتُنا (عربيّةٌ مصنوعة)، وحزمةُ `language-pack-ar`
    (**مورَّدةٌ من طرفٍ ثالث**)، ومعجمُ الإعدادات المشتقّ. فمن الطبيعيِّ أن يظهر المفهومُ
    الواحدُ بثلاثة ألفاظٍ في ثلاث نوافذَ من التطبيق نفسِه. وهذا يضرب **الثقةَ قبل الجمال**:
    المستخدمُ الذي يقرأ «ملحق» و«امتداد» و«إضافة» في مكانٍ واحدٍ يظنّها أشياءَ مختلفة.

    وكان المسرَدُ يحكم **التوثيقَ وحدَه**. هذا الحارسُ يمدّه إلى **نصوص المنتج**: مانيفستات
    إضافاتنا وسلاسلُ `COPY` فيها. ويفحص البدائلَ الممنوعةَ صراحةً — لا يخترع حكمًا.
    """
    gpath = os.path.join(ROOT, "site", "data", "glossary.json")
    if not os.path.isfile(gpath):
        return
    terms = json.load(open(gpath, encoding="utf-8")).get("terms", [])
    assert terms, "المسرَدُ فارغ — عمِيَ الحارس [VA-06]"

    # الأسطحُ المفحوصة: كلُّ نصٍّ **نكتبه نحن** ويراه المستخدم. حزمةُ `language-pack-ar`
    # مستثناةٌ صراحةً: مورَّدةٌ من طرفٍ ثالثٍ ولا نملك صياغتَها — وتوحيدُها بندٌ آخر.
    # **مشيٌ متكرّرٌ لا مستوًى واحد.** الصيغةُ الأولى مشت على المستوى الأوّل وقبلت
    # `package.json` و`*.js` وحدَهما — فعمِيَت عن `media/*.md`، وهو **محتوى الجولة الذي
    # يقرؤه المبتدئ حرفًا حرفًا**. وفاتها انجرافٌ حقيقيٌّ فيه أحدثته الموجةُ نفسُها.
    SKIP_DIRS = {"node_modules", "bin", "data", ".vscode", "__pycache__"}
    targets = []
    ext_root = os.path.join(ROOT, "extensions")
    for name in sorted(os.listdir(ext_root)) if os.path.isdir(ext_root) else []:
        if name == "language-pack-ar":   # مورَّدةٌ من طرفٍ ثالث — لا نملك صياغتَها
            continue
        base = os.path.join(ext_root, name)
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for f in sorted(files):
                if f.endswith(".test.js") or f == "README.md":
                    continue
                if f == "package.json" or f.endswith(".js") or f.endswith(".md"):
                    targets.append(os.path.join(root, f))
    assert targets, "لا أسطحَ نصٍّ لفحصها — عمِيَ الحارس [VA-06]"

    def _ui_text_only(path):
        """يعيد النصَّ **الذي يراه المستخدم** وحدَه — لا التعليقات.

        فحصُ التعليقات يُنتج ضجيجًا: «الخيارات» في شرحِ خياراتِ `Intl` ليست مصطلحَ واجهة،
        و«التصحيح» في تعليقٍ عن تصحيح خطأٍ برمجيّ ليست `Debug`. وحارسٌ يُنذِر على ما لا
        يراه المستخدمُ يُعلَّم تجاهُلُه — وهو العطبُ نفسُه الذي بُني `BS-01` كلُّه لتفاديه.
        """
        raw = _read(path)
        if path.endswith(".md"):
            return raw     # ماركداون الجولة نصٌّ يراه المستخدم كلُّه
        if path.endswith(".json"):
            # في المانيفست: القيمُ التي تُعرَض وحدَها (لا مفاتيحُ التعليق `_comment*`).
            try:
                data = json.loads(raw)
            except Exception:
                return raw
            shown, UI_KEYS = [], ("title", "shortTitle", "description",
                                  "markdownDescription", "displayName", "detail")
            def walk(node, key=None):
                if isinstance(node, dict):
                    for k, v in node.items():
                        if not str(k).startswith("_comment"):
                            walk(v, k)
                elif isinstance(node, list):
                    for v in node:
                        walk(v, key)
                elif isinstance(node, str) and key in UI_KEYS:
                    shown.append(node)
            walk(data)
            return "\n".join(shown)
        # في JS: تُجرَّد التعليقاتُ السطريّةُ والكتليّة، ويبقى ما بين علامات الاقتباس.
        no_block = re.sub(r"/\*.*?\*/", "\n", raw, flags=re.S)
        return "\n".join(re.sub(r"(^|[^:\"'\\])//.*$", r"\1", ln) for ln in no_block.splitlines())

    hits = []
    for path in targets:
        text = _ui_text_only(path)
        for t in terms:
            for bad in t.get("forbidden", []):
                # نبحث عن اللفظ الممنوع **محاطًا بحدود كلمة عربيّة**: «الإضافة» ممنوعةٌ
                # لـExtension، لكنّ «الإضافات» في سياقٍ آخرَ قد تكون كلمةً عاديّة. فنطلب
                # تطابقًا تامًّا للمقطع بين فواصلَ غيرِ حرفيّة.
                # حدُّ الكلمة: حرفٌ عربيٌّ أو لاتينيٌّ أو رقم. و**علاماتُ الترقيم العربيّة
                # مستثناة** (‏، ؛ ؟ …) رغم وقوعها في كتلة العربيّة — كانت تُقرأ حرفًا فيمرّ
                # لفظٌ ممنوعٌ يليه فاصلة: ثغرةٌ صامتةٌ في الحارس نفسِه.
                for m in re.finditer(re.escape(bad), text):
                    before = text[m.start() - 1] if m.start() else " "
                    after = text[m.end()] if m.end() < len(text) else " "
                    WORD = r"[\w\u0620-\u065F\u0660-\u0669\u066E-\u06D3\u06FA-\u06FF]"
                    if re.match(WORD, before) or re.match(WORD, after):
                        continue
                    line = text[:m.start()].count("\n") + 1
                    hits.append(f"{os.path.relpath(path, ROOT)}:{line} «{bad}» ⇐ المعتمَد «{t['ar']}»")
    assert not hits, (
        "ألفاظٌ ممنوعةٌ في نصوص المنتج (المسرَدُ يحكمها): \n       " + "\n       ".join(hits[:12])
        + ("\n       …" if len(hits) > 12 else "") + " [VA-06]")


@check("فجوةُ المسرد مع حزمة اللغة مقيسةٌ ولا تتّسع [GLS-02]",
       subject="site/data/glossary.json", reads=["extensions/language-pack-ar/translations/main.i18n.json"])
def _glossary_gap_with_langpack_measured():
    """المسردُ يمنع كلماتٍ تعرضها الشاشةُ — والحارسُ السابقُ يستثني الحزمةَ صراحةً.

    ‏`glossary.json` يقول في ديباجته إنّ التوثيقَ **يجب** أن يطابق `language-pack-ar`
    حرفًا بحرف، ثمّ يمنع «الإضافة» و«التصحيح» و«التحكّم بالمصدر» — وهي بالضبط ما
    تعرضه الحزمةُ المورَّدة من مايكروسوفت (‏«الإضافات» مئاتِ المرّات). فالتوثيقُ
    يقول «الامتداد» والشاشةُ تقول «الإضافة»، وهو ما وصفه المسردُ نفسُه بأنّه أسوأُ
    من توثيقٍ إنجليزيّ. و[VA-06] يستثني الحزمةَ عمدًا («مورَّدةٌ لا نملك صياغتَها»)،
    فبقي التعارضُ **غيرَ مقيس** — لا أخضرَ ولا أحمر — حتّى قرأه الكاتبُ التقنيّ.

    وقرارُ حلّه قرارُ منتج (توسيعُ الملحق `mihrab_ar_supplement.json` ليغطّي الحزمة،
    أو تبديلُ المسرد إلى ألفاظها). وما يملكه الحارسُ حتّى يُتَّخذ: **أن يُقاس ولا
    يتّسع** — عدُّ كلّ لفظٍ ممنوعٍ في الحزمة (كلماتٍ كاملةً) مقابلَ خطٍّ أساسٍ مثبَّتٍ
    هنا؛ فترقيةُ حزمةٍ تزيده تحمرّ، وملحقٌ يُنقِصه يُحدِّث الخطَّ نزولًا.
    """
    pack_path = os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")
    if not os.path.isfile(pack_path):
        return
    pack = _read(pack_path)
    gpath = os.path.join(ROOT, "site", "data", "glossary.json")
    terms = json.load(open(gpath, encoding="utf-8")).get("terms", [])
    assert terms, "المسرَدُ فارغ — عمِيَ الحارس [GLS-02]"
    # الخطُّ الأساس: ما تعرضه الحزمةُ اليومَ من الألفاظ الممنوعة. يُحدَّث نزولًا فقط.
    BASELINE = {
            "التفضيلات": 10,
            "الخيارات": 29,
            "بيئة العمل": 8,
            "الإضافة": 785,
            "الملحق": 75,
            "التصحيح": 232
    }
    # **التصريفُ لا الكلمةُ الكاملة**: العدُّ الأوّل رأى «الإضافة» ‎468‎ وأغفل «الإضافات»
    # ‎318‎ التي تذكرها ديباجةُ الحارس نفسِه — أي ‎37–58%‎ من الفجوة (قياسُ المحلّل).
    # فيُقبَل حرفُ عطفٍ/جرٍّ سابق، و«ال»، وجمعٌ وضمائرُ لاحقة.
    def _infl(w):
        stem = w[2:] if w.startswith("ال") else w
        # «ال» تُشترَط إن كانت في اللفظ: بلا شرطها يُعدّ «إضافة» بمعنى add (‏~‎800‎ سلسلة)
        # فيتضخّم الرقمُ بما ليس مصطلحًا. و«بالإضافة إلى» (‏9) تبقى إيجابًا كاذبًا معلومًا.
        pre = r"(?<![\w؀-ۿ])[وفبلك]?" + (r"ال" if w.startswith("ال") else r"(?:ال)?")
        post = r"(?![\w\u0600-\u06FF])"
        if " " in stem:
            return pre + re.escape(stem) + post
        if stem.endswith("ة"):
            return pre + re.escape(stem[:-1]) + r"(?:ة|ات|ته|تها|تهم|تك|تي)" + post
        return pre + re.escape(stem) + r"(?:ات|ون|ين|ه|ها|هم|ك|ي)?" + post

    counts = {}
    for t in terms:
        for w in t.get("forbidden", []):
            c = len(re.findall(_infl(w), pack))
            if c:
                counts[w] = c
    assert counts, (
        "لا لفظَ ممنوعًا في الحزمة — إمّا زال التعارضُ (فيُحذَف الحارس بقرار) أو تغيّر "
        "مسارُ الحزمة [GLS-02]")
    grew = {w: (BASELINE.get(w, 0), c) for w, c in counts.items() if c > BASELINE.get(w, 0)}
    assert not grew, (
        "الفجوةُ بين المسرد وحزمة اللغة اتّسعت — ألفاظٌ ممنوعةٌ زادت في الحزمة:\n       "
        + "\n       ".join("«%s»: %d ← %d" % (w, a, b) for w, (a, b) in sorted(grew.items()))
        + "\n       إمّا أن يغطّيها الملحقُ `build/mihrab_ar_supplement.json` أو يُحدَّث `BASELINE` في "
        "`_glossary_gap_with_langpack_measured` (‏tests/static/lint_checks/site/data/glossary_json.py) بقرارٍ مكتوب [GLS-02]")
    shrank = {w: (a, counts.get(w, 0)) for w, a in BASELINE.items() if counts.get(w, 0) < a}
    assert not shrank, (
        "الفجوةُ ضاقت — حدِّث `BASELINE` في `_glossary_gap_with_langpack_measured` "
        "(‏tests/static/lint_checks/site/data/glossary_json.py) نزولًا "
        "كي يبقى الحارسُ صادقًا:\n       "
        + "\n       ".join("«%s»: %d ← %d" % (w, a, b) for w, (a, b) in sorted(shrank.items()))
        + " [GLS-02]")
