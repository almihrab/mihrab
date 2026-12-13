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


@check("موقع التوثيق: كلّ رابطٍ في product.json يقابل صفحةً مولَّدة (لا 404)",
       subject="product-overrides/product.json",
       reads=["site/content", "site/build.py", "site/sitegen", "urls.json", "build/lib/urls.py"])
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


@check("مجلّد الإعدادات: الرقعة موصولة فعلًا (خطوةٌ في الخطّة + وحدتا TS حيث يجدهما المرقِّع)",
       # ‏ويقرأ كذلك كلَّ مرقِّعٍ في build/ يعرّف CORE: تُجمَع مسحًا، فلا يُصرَّح إلّا بالاثنين اللذين يلزمان.
       subject="build/patch_config_folder.py",
       reads=["patches/core/mihrabConfigFolder.ts", "patches/core/mihrabConfigFolderResolve.ts", "build/patch_settings_labels.py", "patches/manifest.py"])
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


@check("موقع التوثيق: مصطلحاتُ الترجمة من المسرد (لا انفصال عن الواجهة)",
       pattern="site/content/*.md",
       reads=["site/data/glossary.json", "extensions/language-pack-ar/translations/main.i18n.json", "build/mihrab_ar_supplement.json", "build/mihrab_ext_nls_ar.json"])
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


@check("حزمة اللغة: كلّ ترجمة معلَنة موجودة، ولا ملفّ غير معلَن",
       subject="extensions/language-pack-ar/package.json",
       reads=["extensions/language-pack-ar/translations"])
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


@check("نصوصُ نافذة الوكلاء التي تعني المحرّر تُخبَز «المحرّر» بالمصدر، لا «محراب» ولا إنجليزيّة [BR-09]",
       subject="build/mihrab_ar_supplement.json",
       reads=["build/bake_nls_arabic.py", "extensions/language-pack-ar/translations/main.i18n.json", "assets/branding/manifest.py"])
def _agents_editor_texts_baked():
    """نافذةُ الوكلاء تسمّي نافذةَ المحرّر «VS Code». وتطبيعُ الاسم وحده يُخرج «فتح محراب» من داخل محراب نفسِه،
    ويُبقي «Return to محراب Editor» إنجليزيّةً لأنّها بلا ترجمة (قِيس على بناءٍ حقيقيّ). فالعربيّةُ «المحرّر».

    ولا يكفي أن يُقرأ الملفُّ التكميليّ: في الخَبز يفوز مفتاحُ حزمة اللغة على نصّ الملفّ التكميليّ، و`openInVSCode`
    في الحزمة. فيُشغَّل `bake_nls_arabic.py` نفسُه على شجرةٍ صغيرة فيها حزمتُنا ومفاتيحُ الجدول، ويُقاس ما خبزه.
    وفي الجدول `openInVSCode` من وحدةٍ لا تعرفها الحزمة («Open in Editor»): يأخذ ترجمتَه بارتداد المفتاح، وهذا لا
    يعمل إلّا إن اتّفقت ترجماتُ المفتاح في الحزمة كلُّها.
    """
    import shutil
    import subprocess
    import tempfile
    from lint_checks.core import B, _upstream
    rows = list(B.BRANDING_AGENTS_EDITOR_TEXTS)
    assert len(rows) >= 11, f"جدولُ BRANDING_AGENTS_EDITOR_TEXTS فيه {len(rows)} صفًّا — يقيس أقلَّ ممّا صُنع له"
    for _mod, key, _en, ar in rows:
        assert "المحرّر" in ar and not re.search(r"[A-Za-z]", ar) and "محراب" not in ar, (
            f"‏{key}: «{ar}» — تُقال «المحرّر» بالعربيّة، لا اسمُ المنتج ولا إنجليزيّة [BR-09]")
        # المصدرُ بالاسم لا بنفي صيغ الأمر: «اعرض» و«تحقّق» وأخواتُها أكثرُ من أن يُحصى نفيُها.
        assert ar.split()[0] in ("فتح", "العودة", "التحقّق"), (
            f"‏{key}: «{ar}» لا يبدأ بمصدرٍ معروف (بصيغة الأمر؟) — أوامرُ الواجهة بالمصدر [BR-09]")
    # المنبعُ ما زال يقول ذلك: نصٌّ تغيّر في المنبع يترك الجدولَ يقيس نصًّا لا يُعرَض.
    for mod, key, en, _ar in rows:
        p = _upstream(f"vscode/src/{mod}.ts", f"نصُّ {key} في المنبع [BR-09]")
        if p is None:
            continue
        pat = r"localize2?\(\s*'" + re.escape(key) + r"',\s*(['\"])" + re.escape(en) + r"\1"
        assert re.search(pat, _read(p)), f"‏{mod}.ts: لا ‎localize('{key}', \"{en}\")‎ — تغيّر نصُّ المنبع [BR-09]"
    groups = {}
    for mod, key, en, ar in rows:
        groups.setdefault(mod, []).append((key, en, ar))
    nls_keys = [[mod, [k for k, _e, _a in items]] for mod, items in groups.items()]
    ordered = [(mod, k, e, a) for mod, items in groups.items() for k, e, a in items]
    tmp = tempfile.mkdtemp(prefix="mihrab-br09-")
    try:
        out = os.path.join(tmp, "out")
        tr = os.path.join(tmp, "extensions", "language-pack-ar", "translations")
        os.makedirs(out)
        os.makedirs(tr)
        shutil.copyfile(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"),
                        os.path.join(tr, "main.i18n.json"))
        with open(os.path.join(out, "nls.keys.json"), "w", encoding="utf-8") as f:
            json.dump(nls_keys, f, ensure_ascii=False)
        with open(os.path.join(out, "nls.messages.json"), "w", encoding="utf-8") as f:
            json.dump([e for _m, _k, e, _a in ordered], f, ensure_ascii=False)
        r = subprocess.run([sys.executable, "-B", os.path.join(BUILD, "bake_nls_arabic.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"bake_nls_arabic.py فشل على الشجرة الصغيرة: {(r.stderr or r.stdout).strip()[-300:]}"
        with open(os.path.join(out, "nls.messages.json"), encoding="utf-8") as f:
            baked = json.load(f)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert len(baked) == len(ordered), f"الخَبزُ أعاد {len(baked)} رسالةً لا {len(ordered)}"
    bad = [f"{mod.rsplit('/', 1)[-1]} ‏{key}: «{got}» لا «{ar}»" for (mod, key, _e, ar), got in zip(ordered, baked)
           if got != ar]
    assert not bad, ("نصوصُ نافذة الوكلاء لا تُخبَز «المحرّر» [BR-09] (العربيّةُ في build/mihrab_ar_supplement.json، "
                     "و`openInVSCode` في حزمة اللغة بكلّ وحداتها):\n    " + "\n    ".join(bad))


@check("مِجَسُّ L2 لنصوص نافذة الوكلاء يعضّ على حزمٍ وهميّة (سليمة · بلا الصوت · نصٌّ خاطئ · مفتاحٌ غائب · نصٌّ لم يُقرَّر · خريطةٌ لا تطابق) [BR-09]",
       subject="tests/bundle/check_injected.py",
       reads=["assets/branding/manifest.py"])
def _l2_agents_editor_texts_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    from lint_checks.core import B
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _agents_editor_texts_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لنصوص نافذة الوكلاء في check_injected.py [BR-09]"
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_br09", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    rows = list(B.BRANDING_AGENTS_EDITOR_TEXTS)
    sessions = [r for r in rows if r[0].startswith("vs/sessions/")]
    voice = [r for r in rows if not r[0].startswith("vs/sessions/")]
    assert sessions and voice, "الجدولُ بلا صفوف الوكلاء أو بلا صفوف الصوت — الحالاتُ أدناه لا تقيس شيئًا"
    other = ("vs/workbench/contrib/files/browser/files.contribution", "mihrab.probe", "Open", "فتح")
    pm, pk = B.BRANDING_AGENTS_PRODUCT_TEXTS[0]
    product = (pm, pk, "Customizations synced from VS Code.", "Customizations synced from محراب.")
    fresh = ("vs/sessions/contrib/mihrab/browser/probe", "mihrab.switchToVSCode", "Switch to VS Code", "Switch to محراب")
    lower = ("vs/sessions/contrib/mihrab/browser/probe", "mihrab.slash", "Toggle (/vscode-probe)", "Toggle (/vscode-probe)")
    tmp = tempfile.mkdtemp(prefix="mihrab-br09-l2-")
    try:
        L2.APP = tmp
        out = os.path.join(tmp, "out")
        os.makedirs(out)

        def ok(cases, extra=0, english=True):
            groups = {}
            for mod, key, en, ar in cases:
                groups.setdefault(mod, []).append((key, en, ar))
            with open(os.path.join(out, "nls.keys.json"), "w", encoding="utf-8") as f:
                json.dump([[m, [k for k, _e, _a in items]] for m, items in groups.items()], f, ensure_ascii=False)
            with open(os.path.join(out, "nls.messages.json"), "w", encoding="utf-8") as f:
                json.dump([a for items in groups.values() for _k, _e, a in items] + ["x"] * extra, f, ensure_ascii=False)
            en_path = os.path.join(out, "nls.messages.en.json")
            if english:
                with open(en_path, "w", encoding="utf-8") as f:
                    json.dump([e for items in groups.values() for _k, e, _a in items] + ["x"] * extra, f,
                              ensure_ascii=False)
            elif os.path.exists(en_path):
                os.remove(en_path)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._agents_editor_texts_shipped()
                return True
            except AssertionError:
                return False

        def wrong(r):
            return (r[0], r[1], r[2], "فتح محراب")
        cases = (
            ("سليمة", True, [other] + rows, 0, True),
            ("بلا وحدتَي الصوت", True, [other] + sessions, 0, True),
            ("ومعها نصٌّ يعني المنتجَ مقرَّر", True, [other, product] + rows, 0, True),
            ("نصٌّ للوكلاء خاطئ", False, [other, wrong(sessions[0])] + sessions[1:] + voice, 0, True),
            ("نصٌّ للصوت خاطئ", False, [other] + sessions + [wrong(voice[0])] + voice[1:], 0, True),
            ("مفتاحٌ للوكلاء غائب", False, [other] + sessions[1:] + voice, 0, True),
            ("نصٌّ جديدٌ يسمّي VS Code لم يُقرَّر", False, [other, fresh] + rows, 0, True),
            ("نصٌّ جديدٌ يسمّي vscode بأحرفٍ صغيرة لم يُقرَّر", False, [other, lower] + rows, 0, True),
            ("بلا الإنجليزيّة الأصليّة", False, [other] + rows, 0, False),
            ("خريطةٌ لا تطابق المصفوفة", False, [other] + rows, 1, True),
        )
        for label, want, rows_, extra, english in cases:
            assert ok(rows_, extra, english) == want, f"مِجَسُّ L2 لنصوص نافذة الوكلاء {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _progress_l2():
    """وحدةُ L2 محمَّلةً هنا: فحصُ الخَبز والاختبارُ الذاتيّ يقيسان بمِجَسّ الحزمة نفسِه، لا بنسخةٍ منه."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_nls02", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    return L2


def _progress_write_out(out, rows, extra=0, english=False):
    """‏(وحدة، مفتاح، نصّ[، إنجليزيّة]) ← ‏out/nls.keys.json وout/nls.messages.json بترتيب الوحدات، ومع ‏`english`
    ‏out/nls.messages.en.json كما يحفظه الخَبز (الإنجليزيّةُ «x» لصفٍّ بلا رابع)."""
    groups = {}
    for row in rows:
        groups.setdefault(row[0], []).append((row[1], row[2], row[3] if len(row) > 3 else "x"))
    with open(os.path.join(out, "nls.keys.json"), "w", encoding="utf-8") as f:
        json.dump([[m, [k for k, _t, _e in items]] for m, items in groups.items()], f, ensure_ascii=False)
    with open(os.path.join(out, "nls.messages.json"), "w", encoding="utf-8") as f:
        json.dump([t for items in groups.values() for _k, t, _e in items] + ["x"] * extra, f, ensure_ascii=False)
    if english:
        with open(os.path.join(out, "nls.messages.en.json"), "w", encoding="utf-8") as f:
            json.dump([e for items in groups.values() for _k, _t, e in items] + ["x"] * extra, f, ensure_ascii=False)


@check("مؤشّرُ «يعمل…» وإعداداتُه تُخبَز عربيّةً صادقة: لا إنجليزيّة، ولا «محراب mark»، والافتراضُ باسمه وقيمتِه [NLS-02]",
       subject="build/mihrab_ar_supplement.json",
       reads=["build/bake_nls_arabic.py", "extensions/mihrab-shell/package.json", "extensions/language-pack-ar/translations/main.i18n.json", "assets/branding/manifest.py", "tests/bundle/check_injected.py"])
def _progress_texts_baked():
    """نصوصُ مؤشّر «يعمل…» أحدثُ من حزمة اللغة، فكانت إنجليزيّةً، وما يذكر علامةَ VS Code منها صار بتطبيع الاسم
    «the محراب mark» (قِيس على بناء 1.143.18298). العربيّةُ في الملفّ التكميليّ بمفتاح النصّ الإنجليزيّ: نصٌّ يتغيّر
    في المنبع يفقد ترجمتَه صامتًا، فيُقابَل المنبعُ إن وُجد، ويُشغَّل الخَبزُ نفسُه على شجرةٍ صغيرة ويُقاس بمِجَسّ L2.
    والأوصافُ تقول افتراضَ محراب باسمه وقيمتِه: قيمةٌ تتغيّر في القشرة تُحمِّر هنا قبل أن يكذب الوصف."""
    import shutil
    import subprocess
    import tempfile
    from lint_checks.core import B, _upstream
    rows = list(B.BRANDING_PROGRESS_TEXTS)
    assert len(rows) >= 28, f"جدولُ BRANDING_PROGRESS_TEXTS فيه {len(rows)} صفًّا — يقيس أقلَّ ممّا صُنع له [NLS-02]"
    supp = json.load(open(os.path.join(BUILD, "mihrab_ar_supplement.json"), encoding="utf-8"))
    full, errs = [], []
    for mod, key, head in rows:
        # النصُّ كاملًا إن كان قصيرًا («1 subagent» بادئةُ «1 subagent running»)، وإلّا أوّلُه.
        hits = [en for en in supp if en == head] or [en for en in supp if en.startswith(head)]
        if len(hits) != 1:
            errs.append(f"‏{key}: {len(hits)} نصًّا في الملفّ التكميليّ يبدأ بـ«{head}» لا نصٌّ واحد")
            continue
        full.append((mod, key, hits[0]))
        p = _upstream(f"vscode/src/{mod}.ts", f"نصُّ {key} في المنبع [NLS-02]")
        if p is not None and not re.search(r"localize2?\(\s*'" + re.escape(key) + r"',\s*\"" + re.escape(hits[0]) + "\"",
                                           _read(p)):
            errs.append(f"‏{mod.rsplit('/', 1)[-1]}.ts: لا ‎localize('{key}', …)‎ بنصّ الملفّ التكميليّ — تغيّر نصُّ المنبع")
    assert not errs, "نصوصُ مؤشّر «يعمل…» [NLS-02]:\n    " + "\n    ".join(errs)
    # الافتراضُ الذي تقوله الأوصاف هو ما تضبطه القشرة.
    shell = json.load(open(os.path.join(ROOT, "extensions", "mihrab-shell", "package.json"), encoding="utf-8"))
    value = shell["contributes"]["configurationDefaults"]["chat.experimental.persistentProgress"]
    said = f"«{B.BRANDING_PROGRESS_DEFAULT_AR}» ({value})"
    for mod, key, en in full:
        if key in ("chat.persistentProgress", "chat.experimental.persistentProgress"):
            assert said in supp[en], f"‏{key}: الوصفُ لا يقول افتراضَ محراب {said} — قيمةُ القشرة تغيّرت أو الوصف [NLS-02]"
    # والاسمُ اسمُ **تلك** القيمة في القائمة، لا اسمٌ ثابتٌ لقيمةٍ أخرى.
    label_key = f"chat.progressAnimation.{value}.label"
    label = [supp[en] for _m, key, en in full if key == label_key]
    assert label == [B.BRANDING_PROGRESS_DEFAULT_AR], (
        f"اسمُ قيمة القشرة ‏{value} في القائمة {label} لا «{B.BRANDING_PROGRESS_DEFAULT_AR}» الذي تذكره الأوصاف [NLS-02]")
    tmp = tempfile.mkdtemp(prefix="mihrab-nls02-")
    try:
        out = os.path.join(tmp, "out")
        tr = os.path.join(tmp, "extensions", "language-pack-ar", "translations")
        os.makedirs(out)
        os.makedirs(tr)
        shutil.copyfile(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"),
                        os.path.join(tr, "main.i18n.json"))
        _progress_write_out(out, full)
        r = subprocess.run([sys.executable, "-B", os.path.join(BUILD, "bake_nls_arabic.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"bake_nls_arabic.py فشل على الشجرة الصغيرة: {(r.stderr or r.stdout).strip()[-300:]}"
        L2 = _progress_l2()
        L2.APP = tmp
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            L2._progress_texts_shipped()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لمؤشّر «يعمل…» يعضّ على حزمٍ وهميّة (سليمة · إنجليزيّةٌ باقية · مفتاحٌ جديدٌ في النطاق · «محراب mark» · "
       "«شعار محراب» · «أيقونة محراب» · نصٌّ مشترك · اسمُ الافتراض · مفتاحٌ غائب · خريطةٌ لا تطابق) [NLS-02]",
       subject="tests/bundle/check_injected.py",
       reads=["assets/branding/manifest.py"])
def _l2_progress_texts_selftest():
    import contextlib
    import io
    import shutil
    import tempfile
    from lint_checks.core import B
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _progress_texts_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لمؤشّر «يعمل…» في check_injected.py [NLS-02]"
    L2 = _progress_l2()
    label_key = "chat.progressAnimation.drawMonochromeNoIcon.label"
    good = [(m, k, B.BRANDING_PROGRESS_DEFAULT_AR if k == label_key else "نصٌّ عربيّ") for m, k, _en in
            B.BRANDING_PROGRESS_TEXTS]
    cfg = next(m for m, k, _t in good if k == label_key)
    other = ("vs/workbench/contrib/files/browser/files.contribution", "files.probe", "Open the file")

    def shared(english):
        return ("vs/workbench/contrib/chat/browser/agentHost/probe", "probe.value", "معطّل", english)

    def at(key, text):
        return [(m, k, text if k == key else t) for m, k, t in good]
    tmp = tempfile.mkdtemp(prefix="mihrab-nls02-l2-")
    try:
        L2.APP = tmp
        out = os.path.join(tmp, "out")
        os.makedirs(out)

        def ok(rows, extra=0):
            _progress_write_out(out, rows, extra, english=True)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._progress_texts_shipped()
                return True
            except AssertionError:
                return False
        cases = (
            ("سليمة", True, [other] + good, 0),
            ("ومعها «(VS Code)» ومعرّفاتُ إعدادات", True,
             [other] + at("chat.progressAnimation.draw", "يعقد شعارَ المنبع (VS Code) — chat.agent.collapseCompletedResponses"), 0),
            ("إنجليزيّةٌ باقية", False, [other] + at("persistentProgress.takingLonger", "This is taking a little longer"), 0),
            ("جملةٌ إنجليزيّةٌ في نصٍّ عربيّ", False,
             [other] + at("persistentProgress.takingLonger", "يستغرق هذا — taking a little longer"), 0),
            ("مفتاحٌ جديدٌ في النطاق بلا ترجمة", False,
             [other] + good + [(cfg, "chat.progressAnimation.sparkle", "Sparkle the mark")], 0),
            ("«محراب mark»", False, [other] + at("chat.progressAnimation.draw", "يعقد the محراب mark"), 0),
            ("«شعار محراب»", False, [other] + at("chat.progressAnimation.draw", "يعقد شعارَ محراب ويحلّه"), 0),
            ("«أيقونة محراب»", False, [other] + at("chat.progressAnimation.drawMonochrome", "كما في أيقونةِ محراب"), 0),
            ("نصٌّ مشتركٌ مقرَّر خارج المؤشّر", True, [other, shared("Off")] + good, 0),
            ("نصٌّ مشتركٌ لم يُقرَّر خارج المؤشّر", False, [other, shared("Verbose")] + good, 0),
            ("اسمُ الافتراض", False, [other] + at(label_key, "رسم (أحاديّ اللون، بلا أيقونة)"), 0),
            ("مفتاحٌ غائب", False, [other] + [r for r in good if r[1] != "persistentProgress.oneSubagent"], 0),
            ("خريطةٌ لا تطابق المصفوفة", False, [other] + good, 1),
        )
        for label, want, rows, extra in cases:
            assert ok(rows, extra) == want, f"مِجَسُّ L2 لمؤشّر «يعمل…» {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
