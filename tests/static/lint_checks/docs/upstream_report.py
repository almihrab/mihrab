# -*- coding: utf-8 -*-
"""L0-3ب، بترتيب فحوصه: تقريرُ المنبع (‏`docs/اقتراحات تعديلات المصدر/README.md`) يغطّي كلَّ رقعةٍ ولا يذكر
زائلة، ولكلّ صفٍّ قسمُه، ومراسيه تحلّ، وأرقامُه مفاتيح، وأعدادُ ملفّاته ما يمسّه المرقِّع فعلًا.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد. وما كان فيه لغير التقرير
انتقل إلى مرآته: اتّساقُ المانيفست مع القرص إلى patches/manifest.py، وشجرةُ patches/README.md إلى
patches/README_md.py، واستدعاءُ مرقِّعات الطبقة الثالثة إلى build/build_sh.py، وموضعُ المانيفستَين إلى
build/lib/manifests.py.

سُمّيت lint_checks/manifest.py حتى TST-04 6هـ-2. ولا تعكس مسارَ التقرير: اسمُ مجلّده ليس معرِّفًا في بايثون، فيسكن
فحصُه `lint_checks/docs/` باسم الميزة (‏`_where_home`). تشغيلُها وحدَها:
‏`python tests/static/lint_patchers.py --module docs.upstream_report` (ثانية)، و`--where "docs/اقتراحات تعديلات المصدر/README.md"`
يسردها. وفحوصُ `patches/manifest.py` نفسِه تُشغَّل بـ`--module patches.manifest`، و`--module manifests` وحدةُ
build/lib/manifests.py؛ و`--module manifest` بالاسم القديم لا يشغّل شيئًا: يسرد الوحداتِ التي ذهبت إليها فحوصُه، ومنها هذه (‏`OLD_MODULES`).
"""
import os
import re

from lint_checks._framework import BUILD, M, ROOT, _read, check


# ──────── L0-3ب: تقريرُ المنبع يواكب الرُقَع ────────
UPSTREAM_REPORT = os.path.join(ROOT, "docs", "اقتراحات تعديلات المصدر", "README.md")


def _report_drop_column():
    """عمودُ «الرُقَع التي يُسقطها» من الجدول الموجز وحده — لا كلُّ التقرير ولا كلُّ الجدول.

    قصرُ الفحص على هذا العمود مقصود من الطرفين: ذِكرُ الرقعة عَرَضًا في فقرةٍ لا يعني أنّ
    لها مقترحًا مقابلًا (فيمرّ الفحصُ كذبًا)، و`dir` و`nameShort` في عمود الوصف أسماءُ
    خصائصَ لا رُقَعٍ (فيُخفق كذبًا). العمودُ الثالث وحده هو الربطُ رقعةً↔مقترحًا.
    """
    text = _read(UPSTREAM_REPORT)
    i = text.find("## الجدول الموجز")
    assert i >= 0, "لا «## الجدول الموجز» في تقرير المنبع — تغيّرت بنيتُه فعمِيَ الفحص."
    j = text.find("\n## ", i + 1)
    rows = [ln for ln in text[i:j if j > 0 else len(text)].splitlines()
            if ln.lstrip().startswith("|")]
    assert len(rows) >= 5, f"الجدول الموجز شبهُ فارغ ({len(rows)} سطرًا) — عمِيَ الفحص."
    cells = []
    for ln in rows:
        parts = ln.split("|")
        assert len(parts) >= 6, f"صفٌّ بأعمدةٍ غيرِ متوقَّعة في الجدول الموجز: {ln[:60]}"
        cells.append(parts[3])
    return "\n".join(cells)


@check("تقريرُ المنبع يغطّي كلّ رقعة (رقعةٌ بلا مقترحٍ = دَينٌ خفيّ)",
       subject="docs/اقتراحات تعديلات المصدر/README.md", reads=["build", "patches/manifest.py"])
def _upstream_report_covers_patchers():
    """طلبُ المستخدم: «التقرير يُحدَّث بعد كلّ إضافةِ رقعةٍ في محراب».

    بلا حارسٍ يبقى ذلك وعدًا يعتمد على الذاكرة: تُضاف رقعةٌ، ويُنسى بندُها، فيبدو
    التقريرُ كاملًا وهو ناقص — وهذا أسوأ من غيابه، لأنّه يُطمئن. القائمةُ تُشتقّ من
    **القرص** لا من المانيفست: `patch_cli_macapp` مثلًا ليس في المانيفست (يرقّع
    VSCodium لا vscode) ومع ذلك يستحقّ بندًا (م-١٠).
    """
    assert os.path.isfile(UPSTREAM_REPORT), (
        "تقريرُ اقتراحات المنبع مفقود: docs/اقتراحات تعديلات المصدر/README.md")
    table = _report_drop_column()

    stems = {f[len("patch_"):-3] for f in os.listdir(BUILD)
             if f.startswith("patch_") and f.endswith(".py")}
    stems |= {f[:-3] for f in M.BUILD_PATCHERS if not f.startswith("patch_")}
    missing = sorted(s for s in stems if f"`{s}`" not in table)
    assert not missing, (
        "رُقَعٌ بلا بندٍ في الجدول الموجز — أضِف لكلٍّ مقترحَ المنبع الذي يُسقطها: "
        + " · ".join(missing))


@check("تقريرُ المنبع لا يذكر رقعةً زائلة (بندٌ ميّت يوهم بدَينٍ لم يعد قائمًا)",
       subject="docs/اقتراحات تعديلات المصدر/README.md", reads=["build"])
def _upstream_report_has_no_stale_rows():
    table = _report_drop_column()
    known = set(os.listdir(BUILD))
    stale = []
    for tok in re.findall(r"`([^`]+)`", table):
        if "." in tok or "/" in tok:   # ملفّاتٌ ومساراتٌ لا أسماءُ رُقَع
            continue
        if f"patch_{tok}.py" not in known and f"{tok}.py" not in known:
            stale.append(tok)
    assert not stale, (
        "أسماءُ رُقَعٍ في الجدول الموجز بلا ملفٍّ في build/ — أُزيلت الرقعةُ ولم يُحدَّث "
        "التقرير، أو أُخطئ الاسم: " + " · ".join(sorted(set(stale))))


def _report_proposal_heads(text):
    """عناوينُ البنود: `[(الرقم، المحرفُ الذي يليه مباشرةً، الموضع)]`.

    **مستخرِجٌ واحدٌ يستهلكه حارسان** عمدًا. كانا يعرّفان الصيغةَ مرّتين — أحدُهما
    `find("## م-N)")` نصًّا والآخرُ تعبيرًا نمطيًّا — فانجرفا: عنوانٌ بشَرطةٍ سقط من
    الأوّل بصمت. تعريفان لعرفٍ واحدٍ ينجرفان حتمًا؛ فليكن التعريفُ هنا وحدَه.

    و**لا `\\s*` بين الرقم والمحرف**: `## م-٢٥ ) عنوان` بمسافةٍ واحدة كان يمرّ من فحص
    الصيغة (المسافةُ تُبتلَع فيُرى القوس) ولا يطابقه `find` — أي عينُ الثقب. و`(.?)`
    لا `(.)` كي يُلتقَط عنوانٌ عارٍ في آخر السطر بدل أن يفلت من الفحصين معًا.
    """
    return [(m.group(1), m.group(2), m.start())
            for m in re.finditer(r"(?m)^##[ \t]+م-([٠-٩]+)(.?)", text)]


def _report_table_nums(text):
    """أرقامُ البنود في الجدول الموجز، بترتيب ورودها (التكرارُ محفوظٌ عمدًا)."""
    i = text.find("## الجدول الموجز")
    j = text.find("\n## ", i + 1)
    rows = [ln for ln in text[i:j if j > 0 else len(text)].splitlines()
            if ln.lstrip().startswith("|")]
    return [m.group(1) for ln in rows for m in [re.search(r"\[م-([٠-٩]+)\]", ln)] if m]


@check("تقريرُ المنبع: لكلّ صفٍّ في الجدول قسمٌ مكتوب (لا فهرسَ يحيل إلى فراغ)",
       subject="docs/اقتراحات تعديلات المصدر/README.md")
def _upstream_report_rows_have_sections():
    """الصفُّ وحده ليس بندًا. حذفُ قسم «م-13» كاملًا مع إبقاء صفّه كان يمرّ أخضرَ —
    فيبدو التقريرُ مغطّيًا وهو فهرسٌ يحيل إلى لا شيء. (رصدَته مراجعةٌ هندسيّة بطفرة.)
    """
    text = _read(UPSTREAM_REPORT)
    nums = _report_table_nums(text)
    assert len(nums) >= 10, f"لم أستخرج أرقامَ البنود من الجدول ({len(nums)}) — عمِيَ الفحص."
    pos = {n: k for n, nxt, k in _report_proposal_heads(text) if nxt == ")"}
    thin = []
    for n in nums:
        k = pos.get(n, -1)
        if k < 0:
            thin.append(f"م-{n} (لا قسم)")
            continue
        end = text.find("\n## ", k + 1)
        body = [ln for ln in text[k:end if end > 0 else len(text)].splitlines()[1:]
                if ln.strip() and ln.strip() != "---"]
        # المقياسُ **الفراغُ** لا الطول: حدُّ 400 محرفٍ جرّبناه فأخفق على م-12 وم-14 وهما
        # قسمان تامّان قصيران (عطبُ سطرين لا يحتاج صفحة). ثلاثةُ أسطرٍ ومئةُ محرفٍ تفصل
        # «قسمٌ مكتوب» عن «عنوانٌ يليه فاصل» بلا حكمٍ على الإسهاب.
        if len(body) < 3 or len(" ".join(body)) < 100:
            thin.append(f"م-{n} (قسمٌ فارغ)")
    assert not thin, (
        "بنودٌ في الفهرس بلا متنٍ مكتوب — مقترحٌ بلا نصٍّ لا يُرفَع ولا يُسقِط رقعة: "
        + " · ".join(thin))


@check("تقريرُ المنبع: مراسي الفهرس تحلّ إلى عناوينَ موجودة",
       subject="docs/اقتراحات تعديلات المصدر/README.md")
def _upstream_report_anchors_resolve():
    """رابطٌ ميّتٌ في فهرسٍ من ٥٠٠ سطرٍ لا يُكتشَف بالقراءة. المرساةُ تُشتقّ من العنوان
    بقاعدة GitHub: خفضُ الحالة، حذفُ الترقيم، والمسافةُ شَرطة."""
    text = _read(UPSTREAM_REPORT)
    # كلُّ مستويات العناوين لا `## ` وحدَها: أوّلُ عنوانٍ فرعيٍّ برابطٍ **صحيح** كان
    # يُسقِط الفحصَ أحمرَ كاذبًا. ولاحقةُ التكرار (`-1`) كما تفعل GitHub.
    heads, seen = set(), {}
    for ln in text.splitlines():
        m = re.match(r"(#{2,6})\s+(.*)", ln)
        if not m:
            continue
        slug = re.sub(r"[^\w؀-ۿ\s-]", "", m.group(2).strip().lower(), flags=re.UNICODE)
        slug = re.sub(r"\s+", "-", slug.strip())
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        heads.add(slug if n == 0 else f"{slug}-{n}")
    dead = sorted({a for a in re.findall(r"\]\(#([^)]+)\)", text) if a not in heads})
    assert not dead, "مراسٍ في الفهرس لا عنوانَ لها: " + " · ".join(dead)


@check("تقريرُ المنبع: رقمُ البند مفتاحٌ — لا تكرارَ ولا صيغةَ عنوانٍ شاذّة",
       subject="docs/اقتراحات تعديلات المصدر/README.md")
def _upstream_report_numbers_are_keys():
    """‏رقمُ البند هو ما نُحيل به إليه من الوثائق ومن رسائل الالتزام ومن الرُقَع. فإن
    حمَله بندان صار المرجعُ ملتبسًا، **والأسوأُ أنّ الحارسَ القائمَ يعمى عنده**:
    `_upstream_report_rows_have_sections` يبحث عن `## م-{n})` فيجد أوّلَ صاحبِ الرقم
    ويمرّ أخضرَ، بينما البندُ الثاني قد يكون بلا قسمٍ أصلًا. وهذا ما وقع فعلًا: بندان
    برقم `م-١٨`، وأحدُهما عنوانُه بشَرطةٍ لا بقوس (`## م-١٨ — …`) فما طابقه فحصُ
    المتن قطُّ — ومع ذلك كان اللوحُ كلُّه أخضر.

    ولذلك يؤكِّد هذا الفحصُ **الصيغةَ** كذلك لا التكرارَ وحدَه: عنوانُ بندٍ لا ينتهي
    رقمُه بقوسٍ هو عنوانٌ خارجَ مدى كلِّ حارسٍ يعتمد `## م-N)`، أي ثقبٌ صامتٌ في
    التغطية لا مسألةَ ذوقٍ في التنسيق.
    """
    text = _read(UPSTREAM_REPORT)
    # شاهدُ تفعيلٍ موجَب قبل أيّ توكيدٍ سالب: لو تغيّرت بنيةُ العناوين فلم نستخرج شيئًا
    # لصار «لا تكرار» صادقًا على الفراغ — وهو أخضرُ كاذبٌ من الصنف الذي نطارده هنا.
    # وشاهدان لأنّ العَرَضَ كان في **الجدول والعناوين معًا**؛ فحصُ العناوين وحدَه كان
    # يترك صفَّين برقمٍ واحدٍ يمرّان خضراوين، وهما نصفُ ما بُلِّغ.
    heads = _report_proposal_heads(text)
    table = _report_table_nums(text)
    assert len(heads) >= 10, (
        f"لم أستخرج عناوينَ البنود ({len(heads)}) — تغيّرت بنيةُ التقرير فعمِيَ الفحص.")
    assert len(table) >= 10, (
        f"لم أستخرج صفوفَ الجدول ({len(table)}) — تغيّرت بنيتُه فعمِيَ نصفُ الفحص.")

    odd = sorted({f"م-{n}" for n, nxt, _ in heads if nxt != ")"})
    assert not odd, (
        "عناوينُ بنودٍ بصيغةٍ لا تُطابِق `## م-N)` — وهي الصيغةُ التي تبحث عنها حرّاسُ "
        "التغطية، فالبندُ يبقى بلا فحصِ متنٍ وهو يبدو مغطّى: " + " · ".join(odd))

    nums = [n for n, _, _ in heads]
    dup = sorted({f"م-{n}" for n in nums if nums.count(n) > 1}
                 | {f"م-{n}" for n in table if table.count(n) > 1})
    assert not dup, (
        "رقمُ بندٍ يحمله عنوانان أو صفّان — المرجعُ يصير ملتبسًا وفحصُ المتن يعمى عن "
        "الثاني: " + " · ".join(dup))

    # والاتّجاهُ المعاكس: قسمٌ لا صفَّ له. `rows_have_sections` يمشي جدولًا ⇐ قسمًا وحده،
    # فبندٌ يُكتَب متنُه ويُنسى صفُّه يبقى غيرَ مذكورٍ في الجدول الموجز — وهو الجدولُ الذي
    # يقرؤه حارسُ تغطية الرُقَع. فيصير البندُ موجودًا ومحجوبًا في آن.
    orphan = sorted({f"م-{n}" for n in nums} - {f"م-{n}" for n in table})
    assert not orphan, (
        "أقسامُ بنودٍ بلا صفٍّ في الجدول الموجز — المتنُ مكتوبٌ والفهرسُ لا يذكره: "
        + " · ".join(orphan))


@check("تقريرُ المنبع: أعدادُ الملفّات في الجدول = ما يمسّه المرقِّع فعلًا",
       subject="docs/اقتراحات تعديلات المصدر/README.md", reads=["patches/manifest.py", "build"])
def _upstream_report_counts_match():
    """‏«٩ ملفّات» و«١٦ ملفًّا» أرقامٌ منسوخةٌ يدويًّا تتقادم بصمتٍ عند تغيّر `FILES` —
    فيُرفَع إلى المنبع مقترحٌ يَعِد بإسقاط تسعةٍ وهي أحدَ عشر. (رصدَته مراجعةٌ هندسيّة.)
    """
    ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    table = _report_drop_column()
    # أرقامٌ عربيّةٌ **ولاتينيّة**: حصرُها في `[٠-٩]` كان يُمرِّر «(11 ملفًّا)» أخضرَ.
    # و«ملف» بلا شدّةٍ ولا تنوين ليطابق «ملفّات» و«ملفًّا» معًا.
    pairs = [(s, n) for cell in table.splitlines()
             for s, n in re.findall(r"`([a-z_]+)`\s*\(([٠-٩\d]+)\s*ملف", cell)]
    assert pairs, "لا عددَ ملفّاتٍ في عمود الرُقَع — تغيّرت صياغةُ الجدول فعمِيَ الفحص."
    unchecked = []
    for stem, num in pairs:
        patcher = f"patch_{stem}.py"
        # لا تخطٍّ صامت: رقمٌ لمرقِّعٍ لا نعرف كيف نتحقّق منه يُعلَن، لا يُبتلَع — وهو
        # عينُ «التخطّي الصامت» الذي أُزيل من L2. (رصدَته مراجعةٌ هندسيّة.)
        if patcher not in M.ROOT_PATCHER_FILES_ATTR:
            unchecked.append(f"{stem} ({num})")
            continue
        actual = len(M.root_target_files(BUILD, patcher))
        claimed = int(num.translate(ARABIC_DIGITS))
        assert claimed == actual, (
            f"التقرير يقول إنّ `{stem}` يمسّ {claimed} ملفًّا، و`FILES` تقول {actual} "
            "— رقمٌ متقادمٌ في مقترحٍ يُرفَع إلى المنبع")
    assert not unchecked, (
        "أعدادُ ملفّاتٍ في الجدول لا مصدرَ يتحقّق منها (المرقِّعُ ليس مرقِّعَ جذرٍ ذا `FILES`) "
        "— اذكرها بلا رقمٍ أو اجعلها مشتقّة: " + " · ".join(unchecked))
