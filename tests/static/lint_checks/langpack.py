# -*- coding: utf-8 -*-
"""L0-5، بترتيب فحوصه: روابطُ product.json إلى صفحات الموقع، وتوصيلُ رقعة مجلّد الإعدادات،
ومصطلحاتُ التوثيق من المسرد، ومانيفستُ حزمة اللغة ↔ ملفّاتها.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ تستورده نقطةُ الدخول في موضع قسمها فيبقى ترتيبُ الفحوص.
"""
import glob
import json
import os
import re
import sys

from lint_checks.core import BUILD, M, ROOT, _product, _read, _urls_mod, check


@check("موقع التوثيق: كلّ رابطٍ في product.json يقابل صفحةً مولَّدة (لا 404)")
def _docs_urls_resolve_to_pages():
    """
    وعدُنا في خطّة التعريب: «كلُّ صفحةٍ تُفتَح من داخل محرابٍ تصل إلى صفحةٍ عربيّة،
    لا إلى 404 ولا إلى إنجليزيّة». والوعدُ بلا حارسٍ ينكسر عند أوّل إعادة تسمية:
    نعيد تسميةَ ملفٍّ في `site/content` فيصير بندُ «مرجع الاختصارات» في القائمة
    رابطًا ميّتًا — ولا شيءَ يصرخ حتّى يشتكي مستخدم.
    """
    prod = _product()
    content = os.path.join(ROOT, "site", "content")
    if not os.path.isdir(content):
        return  # لا موقع في هذا الفرع — تخطٍّ
    # ‏**الأصلُ يُقرأ ولا يُكتَب هنا.** كان مكتوبًا بيدٍ على مضيفٍ سابق،
    # ثمّ انتقل الأصلُ وصار ذاك مرآةً — فتوقّف الفحصُ عن
    # مطابقة رابطٍ واحد وبقي **أخضرَ يقيس صفرًا**. مصدرُ الحقيقة `site` في urls.json،
    # وهو ما يبنى منه `rel=canonical` في كلّ صفحة.
    site_root = _urls_mod().load()["site"]
    if not site_root.endswith("/"):
        site_root += "/"
    slugs = {fn[:-3] for fn in os.listdir(content) if fn.endswith(".md")}
    # وصفحاتٌ تُولَّد بلا ملفِّ محتوى (‏`docs/` و`download/`) — تُقرأ من المولِّد نفسِه
    # لا من قائمةٍ ثانيةٍ تنجرف.
    # والمولِّدُ مقسَّم: `build.py` نقطةُ الدخول ووحداتُه في `site/sitegen/` — فيُمسَح الكلّ،
    # ويُشترَط أن يُرى ما يُعرَف وجودُه (‏`docs` و`download`) كي لا يقيس التعبيرُ الهواءَ
    # إن نُقلت الكتابةُ إلى وحدةٍ أو تغيّرت صيغتُها.
    _gen_src = "".join(_read(p) for p in [os.path.join(ROOT, "site", "build.py")]
                       + sorted(glob.glob(os.path.join(ROOT, "site", "sitegen", "*.py"))))
    _gen_slugs = set(re.findall(r'write\(os\.path\.join\(OUT,\s*"([^"]+)",\s*"index\.html"', _gen_src))
    assert {"docs", "download"} <= _gen_slugs, (
        "قراءةُ الصفحات المولَّدة بلا ملفّ محتوى من site/build.py وsite/sitegen/ لم تجد "
        f"docs وdownload (وجدت: {sorted(_gen_slugs) or 'لا شيء'}) — تغيّرت صيغةُ `write(...)`؛ يُحدَّث الفحص")
    slugs |= _gen_slugs
    # ‏`notes/` ملفّاتُ Markdown يكتبها المولِّد (‏`sitegen/notes.py`) لا صفحة، ويحرسها [RN-01].
    NOT_PAGES = {"notes", "out"}
    seen = 0
    for k, v in prod.items():
        if not isinstance(v, str) or not v.startswith(site_root):
            continue
        seen += 1
        rest = v[len(site_root):].strip("/")
        if not rest:
            continue  # الجذر: الصفحة الأولى، تُولَّد دائمًا
        if rest.split("/")[0] in NOT_PAGES:
            continue
        assert rest in slugs, (
            f"{k} يشير إلى /{rest}/ ولا ملفَّ site/content/{rest}.md — رابطٌ ميّت في القائمة.")
    # شاهدُ تفعيلٍ موجَب: بلا رابطٍ واحدٍ مطابقٍ للأصل، الفحصُ أعلاه أخضرُ على العدم.
    assert seen >= 3, (
        f"‏{seen} روابطَ فقط في product.json تبدأ بأصل الموقع «{site_root}» — "
        "إمّا انتقل الأصلُ ولم يُنقَل معه، وإمّا حُذفت روابطُ القائمة. "
        "وفحصُ «لا 404» بلا روابطَ يفحصها أخضرُ على العدم.")


@check("مجلّد الإعدادات: الرقعة موصولة فعلًا (خطوةٌ في الخطّة + وحدتا TS حيث يجدهما المرقِّع)")
def _config_folder_patch_wired():
    """
    ثغرةٌ صامتة بامتياز: الرقعةُ نفسُها قد تكون سليمةً تمامًا — تجتاز L1 بستّةَ عشرَ
    ملفًّا وidempotent — ثمّ **لا تعمل أبدًا** لأنّ صفَّها ناقصٌ من خطّة التطبيق.
    حينئذٍ يبقى كلُّ شيءٍ أخضر ويظلّ البناءُ المشحون على `.vscode`، ولا شيءَ يشتكي.

    وشرطٌ ثانٍ: وحدتا TS الجديدتان في patches/core/، حيث يقرؤهما المرقِّعُ من المستودع (المنفِّذُ يشغّله
    في مكانه). لو غابتا لفشل البناءُ بصوتٍ عالٍ (استيرادٌ لملفٍّ غير موجود) — وهذا مقبول؛ لكنّ الفحصَ هنا
    أرخصُ من اكتشافه بعد أربعين دقيقةَ بناء.
    """
    patcher = os.path.join(BUILD, "patch_config_folder.py")
    if not os.path.isfile(patcher):
        return  # لا رقعة في هذا الفرع — تخطٍّ
    core = os.path.join(ROOT, "patches", "core")
    for name in ("mihrabConfigFolder.ts", "mihrabConfigFolderResolve.ts"):
        assert os.path.isfile(os.path.join(core, name)), (
            f"patches/core/{name} مفقود — الرقعة تستورده ولا تنسخه.")
    # والمرقِّعان اللذان ينسخان وحداتِ TS يقرآنها من هذا المجلّد نفسِه (‏CORE): مجلّدٌ آخر — نسخةٌ قديمةٌ بجوار
    # شجرة المنبع — لا يوجد بعد المنفِّذ، فيسقط البناءُ بعد جلب المنبع لا هنا [L3-03].
    import importlib.util
    # يُجمَعون من build/: كلُّ مرقِّعٍ يعرّف CORE (‏مصدرَ وحداتِ TS)؛ والاثنان المعروفان بينهم لزامًا.
    readers = sorted(f for f in os.listdir(BUILD) if f.startswith("patch_") and f.endswith(".py")
                     and re.search(r"^CORE\s*=", _read(os.path.join(BUILD, f)), re.M))
    lost = {"patch_config_folder.py", "patch_settings_labels.py"} - set(readers)
    assert not lost, f"لم يُجمَع من build/ قارئُ CORE: {sorted(lost)} — تغيّر تعريفُه؟"
    for fname in readers:
        dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec = importlib.util.spec_from_file_location("_l0_" + fname[:-3], os.path.join(BUILD, fname))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        finally:
            sys.dont_write_bytecode = dwb
        assert os.path.normcase(os.path.normpath(mod.CORE)) == os.path.normcase(os.path.normpath(core)), (
            f"{fname} يقرأ وحداتِ TS من {mod.CORE} لا من patches/core — المنفِّذُ يشغّله من مكانه في المستودع")
        gone = [s for s, _d in mod.NEW_FILES if not os.path.isfile(os.path.join(core, s))]
        assert not gone, f"{fname}: وحداتُ NEW_FILES غائبةٌ عن patches/core: {gone}"
    # ‏`.` وسيطُه: يرقّع ملفّاتِ قائمته FILES من جذر الشجرة. وسيطٌ آخر يمرّره المنفِّذُ فيرقّع غيرَ ما يُظَنّ.
    assert ("patcher", "build/patch_config_folder.py", ".") in [tuple(x) for x in M.APPLY_STEPS], (
        "رقعةُ مجلّد الإعدادات ليست خطوةً («patcher»، «build/patch_config_folder.py»، «.») في APPLY_STEPS — "
        "لا يطبّقها أحد: كلُّ الفحوص خضراء والبناءُ المشحون يبقى على .vscode.")


@check("موقع التوثيق: مصطلحاتُ الترجمة من المسرد (لا انفصال عن الواجهة)")
def _docs_glossary_respected():
    """
    الشرطُ الذي يُفشِل مشروعَ التعريب إن أُغفِل: توثيقٌ يقول «لوحة الأوامر» وواجهةٌ
    تقول «لوحة الأوامر السريعة» **أسوأُ من توثيقٍ إنجليزيّ** — لأنّه يُشكِّك المستخدمَ
    في فهمه هو. فالمسردُ مصدرُ حقيقةٍ واحد، وهذا الفحصُ يمسك البدائلَ الممنوعة.
    """
    gpath = os.path.join(ROOT, "site", "data", "glossary.json")
    content = os.path.join(ROOT, "site", "content")
    if not (os.path.isfile(gpath) and os.path.isdir(content)):
        return
    terms = json.load(open(gpath, encoding="utf-8"))["terms"]

    # ── ما يُقتبَس بحرف الشاشة بين «» يُعفى ──
    # المسردُ فصيحٌ والشاشةُ (حزمةُ اللغة المورَّدة) تقول غيرَه في مواضع؛ فحين يذكر
    # التوثيقُ **زرًّا أو لسانًا** بحرفه («وحدة تحكم التصحيح») يجب أن يقول ما يراه
    # القارئُ لا ما يفضّله المسرد — وإلّا لم يجد الزرّ. الإعفاءُ مشروطٌ بأنّ المقتبَسَ
    # قيمةٌ **حرفيّةٌ** في الحزمة أو الملحقين (ما تعرضه الشاشةُ فعلًا) — فلا يُعفى
    # لفظٌ ممنوعٌ لمجرّد أنّه بين قوسين. النثرُ خارج «» يبقى للمسرد (قرار (ج) عند
    # الكاتب التقنيّ).
    screen = set()
    def _walk(o):
        if isinstance(o, dict):
            for v in o.values():
                _walk(v)
        elif isinstance(o, list):
            for v in o:
                _walk(v)
        elif isinstance(o, str):
            screen.add(o.strip())
    for _sp in ("extensions/language-pack-ar/translations/main.i18n.json",
                "build/mihrab_ar_supplement.json", "build/mihrab_ext_nls_ar.json"):
        _spp = os.path.join(ROOT, *_sp.split("/"))
        assert os.path.isfile(_spp), f"ملفُّ ترجمةٍ مفقود: {_sp} — المسرَدُ يُقاس على بعض النصوص"
        try:
            _walk(json.load(open(_spp, encoding="utf-8")))
        except ValueError as e:
            raise AssertionError(f"ملفُّ ترجمةٍ ليس JSON صالحًا: {_sp} — {e}")

    bad = []
    for fn in sorted(os.listdir(content)):
        if not fn.endswith(".md"):
            continue
        text = open(os.path.join(content, fn), encoding="utf-8").read()
        text = re.sub(r"«([^»\n]{1,80})»",
                      lambda m: "«…»" if m.group(1).strip() in screen else m.group(0), text)
        for t in terms:
            for wrong in t.get("forbidden", []):
                if wrong in text:
                    bad.append(f"{fn}: «{wrong}» ⇐ المعتمد «{t['ar']}» (أو اقتبس نصَّ الشاشة بحرفه بين «»)")
    assert not bad, "مصطلحاتٌ خارج المسرد:\n    " + "\n    ".join(bad)


@check("حزمة اللغة: كلّ ترجمة معلَنة موجودة، ولا ملفّ غير معلَن")
def _langpack_manifest_matches_files():
    pkg_dir = os.path.join(ROOT, "extensions", "language-pack-ar")
    if not os.path.isdir(pkg_dir):
        return  # لا حزمة لغة في هذا الفرع — تخطٍّ
    pkg = json.load(open(os.path.join(pkg_dir, "package.json"), encoding="utf-8"))
    locs = pkg.get("contributes", {}).get("localizations", [])
    declared = set()
    for loc in locs:
        for tr in loc.get("translations", []):
            rel = tr["path"].lstrip("./")
            declared.add(os.path.normpath(rel))
            assert os.path.isfile(os.path.join(pkg_dir, rel)), f"ترجمة معلَنة مفقودة: {rel}"
    # لا يتيم: كلّ ملفّ i18n في translations/ معلَن
    tdir = os.path.join(pkg_dir, "translations")
    on_disk = set()
    for root, _dirs, files in os.walk(tdir):
        for fn in files:
            if fn.endswith(".i18n.json"):
                rel = os.path.relpath(os.path.join(root, fn), pkg_dir)
                on_disk.add(os.path.normpath(rel))
    orphan = on_disk - declared
    assert not orphan, f"ملفّات ترجمة غير معلَنة في المانيفست: {sorted(orphan)[:5]}"
