# -*- coding: utf-8 -*-
"""فحوصُ ‏`build/patch_web_host.py`، مرقِّعِ مضيف الويب: جدولُ أيقوناته = BRANDING_WEB_ICONS، موجودةٌ وبمقاسها وبنيتها.

والثاني هويّةُ خادم الويب (‏`resources/server/`): ‏REH_MANIFEST صحيح، والمنبعُ يشحن ما نكتبه، والبناءُ يكتبه
ويفحصه قبل التحزيم؛ ويحمّل المرقِّعَ بلا أثرٍ باقٍ بالمساعد `_web_host_mod`.

منقولان من نقطة الدخول [TST-04]، ورسالةُ مرساة build.sh تسمّي ملفَّ الحارس. يكتشفهما L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module build.patch_web_host` (ثانية)،
و`--where build/patch_web_host.py` يسردهما.
"""
import json
import os
import sys

from lint_checks._framework import B, BUILD, ROOT, _read, _upstream, check
from lint_checks._images import _check_ico, _png_size


# ── أيقوناتُ مضيف الويب (من نقطة الدخول)
@check("أيقوناتُ مضيف الويب (ICONS في patch_web_host.py) = BRANDING_WEB_ICONS، موجودةٌ وبمقاسها وبنيتها",
       subject="build/patch_web_host.py", reads=["assets/branding/manifest.py", *(s_ for _n, s_ in B.BRANDING_WEB_ICONS)])
def _branding_web_icons():
    import re
    body = _read(os.path.join(BUILD, "patch_web_host.py"))
    m = re.search(r"(?ms)^ICONS = \((.*?)^\)", body)
    assert m, "build/patch_web_host.py: لا جدولَ ICONS"
    got = [(name, "assets/branding/" + "/".join(re.findall(r'"([^"]+)"', parts)))
           for name, parts in re.findall(r'\(\s*"([^"]+)",\s*os\.path\.join\(BRAND,\s*([^)]*)\)\s*\)', m.group(1))]
    assert got == B.BRANDING_WEB_ICONS, f"ICONS في build/patch_web_host.py {got} ≠ BRANDING_WEB_ICONS {B.BRANDING_WEB_ICONS}"
    # والجدولُ كاملٌ لا متطابقٌ فقط: favicon وكلُّ أيقونةٍ يذكرها manifest (حذفُها من الجدولين معًا يُبقي أيقونةَ VSCodium).
    srcs = set(re.findall(r'\{"src": "([^"]+)"', body))
    assert srcs, "build/patch_web_host.py: لا أيقونات في MANIFEST"
    assert {n for n, _s in B.BRANDING_WEB_ICONS} == {"favicon.ico"} | srcs, \
        f"BRANDING_WEB_ICONS {sorted(n for n, _s in B.BRANDING_WEB_ICONS)} ≠ favicon.ico + أيقونات manifest {sorted(srcs)}"
    # ومرورُ حلقتَي الكتابة والفحص على ICONS كلِّه يُقاس بتشغيلهما على شجرةٍ وهميّة في `_web_server_identity`.
    for name, src in B.BRANDING_WEB_ICONS:
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"أيقونةُ الويب {name}: مصدرُها {src} مفقود"
        if name.endswith(".ico"):
            _check_ico(p)
        else:
            px = int(re.fullmatch(r"code-(\d+)\.png", name).group(1))
            assert _png_size(p) == (px, px), f"{name} ← {src}: مقاسه {_png_size(p)} لا {px}×{px}"
            assert B.BRANDING_PNG_SIZES.get(src) == px, f"{src} غائبٌ عن BRANDING_PNG_SIZES بمقاس {px}"


# ── هويّةُ خادم الويب (‏resources/server/) (من نقطة الدخول)
def _web_host_mod():
    """‏`build/patch_web_host.py` محمَّلًا بلا أثرٍ باقٍ: هو يضبط `dont_write_bytecode` ويُدرج
    ‏`build/lib` في `sys.path` — فيُستعادان كما يفعل جيرانُه (نمط `_dwb`)."""
    import importlib.util
    _dwb, _path = sys.dont_write_bytecode, list(sys.path)
    sys.dont_write_bytecode = True     # لا `build/__pycache__` من فحص
    try:
        spec = importlib.util.spec_from_file_location("_web_host", os.path.join(BUILD, "patch_web_host.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
        sys.path[:] = _path
    return mod


@check("خادمُ الويب (‏resources/server/): ‏REH_MANIFEST صحيح، والمنبعُ يشحن ما نكتبه، والبناءُ يكتبه ويفحصه قبل التحزيم",
       subject="build/patch_web_host.py", reads=["build/build.sh", "tests/apply/snapshot/build/gulpfile.reh.ts",
                                                   *(s_ for _n, s_ in B.BRANDING_WEB_ICONS)])
def _web_server_identity():
    import re
    import tempfile
    import urllib.parse
    W = _web_host_mod()
    reh, st = W.REH_MANIFEST, W.MANIFEST
    # (1) المحتوى: ما يراه من يثبّت `serve-web`.
    assert "scope" not in reh, "REH_MANIFEST فيه scope — مطلقٌ يكسر المسارَ الأساسيّ، ونسبيٌّ يحصره في static/"
    for k in ("name", "short_name", "lang", "dir", "icons", "display", "background_color"):
        assert reh.get(k) == st.get(k), f"REH_MANIFEST.{k} = {reh.get(k)!r} ≠ MANIFEST.{k} = {st.get(k)!r}"
    assert reh.get("description") and reh["description"] != st["description"], \
        "وصفُ الخادم = وصفُ المضيف الثابت («داخل متصفّحك») — والخادمُ مثبَّتٌ على جهاز"
    for m, which in ((st, "MANIFEST"), (reh, "REH_MANIFEST")):
        assert "بلا تثبيت" not in m["description"], f"{which}.description يقول «بلا تثبيت» داخل نافذة «تثبيتُ التطبيق»"
        low = json.dumps(m, ensure_ascii=False).lower()
        assert not [x for x in W.LEAKS if x in low], f"{which} يذكر {[x for x in W.LEAKS if x in low]}"
    # ‏start_url يُحَلّ من عنوان المانيفست `{أساس}/{منتج}/static/resources/server/manifest.json` إلى `{أساس}/`،
    # بأساسٍ وبلا أساس (‏`--server-base-path` أو `X-Forwarded-Prefix`).
    for base in ("", "/mihrab", "/a/b"):
        url = f"https://h{base}/quality-commit/static/{W.REH_DIR}/manifest.json"
        got = urllib.parse.urljoin(url, reh["start_url"])
        assert got == f"https://h{base}/", f"start_url {reh['start_url']!r} من {url} ⇐ {got} لا https://h{base}/"
    # والنموذجُ أعلاه (‏`{أساس}/{منتج}/static/resources/server/`، والمنتجُ مقطعٌ واحد) يُقرأ من المنبع لا
    # يُفترَض: ترقيةٌ تغيّر عمقَه تُبقي الطبقاتِ خضراءَ والتطبيقُ المثبَّت يفتح مسارًا خاطئًا.
    # كلُّ حلقةٍ في السلسلة: المقطعُ مقطعٌ واحد ← `_productPath` هو `_serverProductPath` ← `staticRoute` =
    # أساسٌ+منتجٌ+`/static` ← `WORKBENCH_WEB_BASE_URL` هو `staticRoute` ← `href` المانيفست تحته ← والمحرّرُ على `/`.
    _depth = (
        ("vscode/src/vs/server/node/webClientServer.ts",
         (r"const STATIC_PATH = `/static`;", r"staticRoute = posix\.join\(basePath, this\._productPath, STATIC_PATH\)",
          r"WORKBENCH_WEB_BASE_URL: staticRoute,", r"if \(pathname === '/'\) \{\s*return this\._handleRoot\(")),
        ("vscode/src/vs/server/node/remoteExtensionHostAgentServer.ts",
         (r"_serverProductPath = `/\$\{getServerProductSegment\([^)]*\)\}`;",
          r"createInstance\(WebClientServer, [^,]+, serverBasePath \?\? '/', this\._serverProductPath\)")),
        ("vscode/src/vs/base/common/network.ts",
         (r"export function getServerProductSegment\([^)]*\)[^{]*\{\s*return `[^`/]*`;",)),
        ("vscode/src/vs/code/browser/workbench/workbench.html",
         (r'href="\{\{WORKBENCH_WEB_BASE_URL\}\}/' + re.escape(W.REH_DIR) + r'/manifest\.json"',)),
    )
    for rel, pats in _depth:
        p = _upstream(rel, "عمقُ عنوان مانيفست الخادم الذي يقوم عليه start_url")
        if p is None:
            continue
        body = _read(p)
        for pat in pats:
            assert re.search(pat, body), (f"‏.upstream/{rel} لم يعد فيه /{pat}/ — تغيّر عمقُ عنوان مانيفست الخادم؟ "
                                          f"راجِع REH_START_URL في build/patch_web_host.py")
    # (2) المنبعُ يشحن هذه الأربعةَ بأسمائها: ‏gulpfile.reh.ts يحزم `resources/server/<اسم>` لـreh-web.
    gulp = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "build", "gulpfile.reh.ts"))
    shipped = set(re.findall(r"'" + re.escape(W.REH_DIR) + r"/([^'/]+)'", gulp))
    want = {n for n, _s in W.ICONS} | {"manifest.json"}
    assert shipped == want, (f"gulpfile.reh.ts يحزم من {W.REH_DIR}/ {sorted(shipped)} ونحن نكتب {sorted(want)} — "
                             "أصلٌ يحزمه المنبعُ ولا نكتبه يُشحَن بهويّته")
    # (3) البناءُ يكتبها ثمّ يفحصها، على شجرة الخادم، قبل تحزيم أثره.
    sh = "\n".join(ln for ln in _read(os.path.join(BUILD, "build.sh")).splitlines() if not ln.lstrip().startswith("#"))
    i_dir, i_tar = sh.find('WEB_DIR="${_REH_DIRS[0]}"'), sh.find('tar czf "$REH_TGZ"')
    assert i_dir != -1 and i_tar != -1, \
        'مرساةُ `WEB_DIR="${_REH_DIRS[0]}"` أو `tar czf "$REH_TGZ"` تغيّرت في build.sh — حدِّث المرساةَ في tests/static/lint_checks/build/patch_web_host.py'
    for call in ('patch_web_host.py" --reh "$WEB_DIR" || {', 'patch_web_host.py" --verify --reh "$WEB_DIR" || {'):
        at = sh.find(call)
        assert at != -1, f"build.sh لا يستدعي `{call}` — خادمُ الويب يُشحَن بأيقونة VSCodium ومانيفستِه"
        assert i_dir < at < i_tar, f"`{call}` ليس بين تعيين WEB_DIR وتحزيمِ أثر الخادم"
    assert sh.find('--reh "$WEB_DIR"') < sh.find('--verify --reh "$WEB_DIR"'), \
        "build.sh يفحص هويّةَ الخادم قبل أن يكتبها — الكتابةُ (`--reh`) أوّلًا ثمّ `--verify --reh`"
    # (4) اختبارٌ ذاتيّ للبوّابة على شجرةٍ وهميّة.
    with tempfile.TemporaryDirectory() as t:
        assert any("ليست شجرةَ خادم" in e for e in W.reh_errors(t)), "reh_errors يقبل شجرةً بلا resources/server"
        d = os.path.join(t, *W.REH_DIR.split("/"))
        os.makedirs(d)
        assert len(W.reh_errors(t)) == 1 + len(W.ICONS), f"شجرةٌ فارغة: {W.reh_errors(t)}"
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            assert W.apply_reh(t) == 0
        assert W.reh_errors(t) == [], f"الشجرةُ بعد apply_reh مرفوضة: {W.reh_errors(t)}"
        mp, ip = os.path.join(d, "manifest.json"), os.path.join(d, W.ICONS[1][0])
        good_m, good_i = open(mp, "rb").read(), open(ip, "rb").read()
        open(ip, "wb").write(good_i[:-1] + bytes([good_i[-1] ^ 1]))
        assert any(W.ICONS[1][0] in e and "بايتيًّا" in e for e in W.reh_errors(t)), "بايتٌ مغيَّرٌ في أيقونةٍ يمرّ"
        open(ip, "wb").write(good_i)
        open(mp, "wb").write(W._manifest_bytes(dict(W.REH_MANIFEST, start_url="/")))
        assert any("start_url" in e for e in W.reh_errors(t)), "مانيفستٌ بـstart_url المنبع يمرّ"
        open(mp, "wb").write(b"{")
        assert any("ليس JSON" in e for e in W.reh_errors(t)), "مانيفستٌ ليس JSON يمرّ"
        os.remove(mp)
        assert any("manifest.json" in e for e in W.reh_errors(t)), "مانيفستٌ غائبٌ يمرّ"
        open(mp, "wb").write(good_m)
        assert W.reh_errors(t) == []
        # و`main` يوجّه `--reh` إلى شجرة الخادم: كتابةً، ثمّ فحصًا يرفض الفاسدة.
        _out = io.StringIO()
        with contextlib.redirect_stdout(_out), contextlib.redirect_stderr(_out):
            os.remove(mp)
            _rc = W.main(["--reh", t])
            _ok = _rc == 0 and W.reh_errors(t) == []
            open(ip, "wb").write(b"\x89PNG")
            _rc2 = W.main(["--verify", "--reh", t])
            open(ip, "wb").write(good_i)
        assert _ok, "main(--reh) لا يكتب هويّة الخادم: " + _out.getvalue()[-400:]
        assert _rc2 == 1, "main(--verify --reh) يقبل شجرةَ خادمٍ فاسدة: " + _out.getvalue()[-400:]
        # وأصلٌ غائبٌ في assets/branding يُبلَّغ عنه برسالة (‏L2 يستدعي البوّابةَ وحدَها، بلا كتابةٍ تسبقها).
        _icons = W.ICONS
        try:
            W.ICONS = ((W.ICONS[0][0], os.path.join(t, "لا-وجود.ico")),)
            assert any("أصلُ الأيقونة مفقود" in e for e in W.reh_errors(t)), "أصلٌ غائبٌ لا يُبلَّغ عنه برسالة"
        finally:
            W.ICONS = _icons
        # والشجرةُ الثابتة بالمقارنة نفسِها: كان فحصُها توقيعَ الملفّ وحدَه.
        with open(os.path.join(t, "favicon.ico"), "wb") as f:
            f.write(b"\x00\x00\x01\x00" + b"\x00" * 60)
        assert any("favicon.ico" in e and "بايتيًّا" in e for e in W._icon_errors(t, "")), \
            "_icon_errors يقبل ICO صالحَ التوقيع ليس أيقونتَنا"
        # ومانيفستُ الشجرة الثابتة يُطابَق كلُّه، لا اسمُه ولغتُه واتّجاهُه وحدَها.
        with open(os.path.join(t, "manifest.json"), "wb") as f:
            f.write(W._manifest_bytes(dict(W.MANIFEST, description="قديم")))
        _err = io.StringIO()
        with contextlib.redirect_stderr(_err):
            W.verify(t)
        assert "manifest.json ≠ MANIFEST في: description" in _err.getvalue(), "مانيفستٌ ثابتٌ قديمٌ يمرّ"
        assert "favicon.ico ≠" in _err.getvalue(), "verify الثابت لا يفحص أيقوناتِ الشجرة"


# ── [T451] معرّفاتُ إضافاتنا محجوزةٌ في المتصفّح: القائمةُ من `extensions/` والرسالةُ معرَّبة
@check("هويّةُ الويب تحجز معرّفَ كلّ إضافةٍ لنا، ورسالةُ الرفض معرَّبة، و‎--verify‎ يرفض القائمةَ الغائبةَ والناقصة [T451]",
       subject="build/patch_web_host.py", reads=["build/mihrab_ar_supplement.json", "patches/core/064-reserved-extension-ids.patch"])
def _web_reserved_ids():
    import contextlib
    import io
    import re
    import tempfile
    W = _web_host_mod()
    # (1) مقيسةٌ من المجلّد مستقلّةً عن الاشتقاق، ومعها حزمةُ اللغة وناشرُها غيرُ `mihrab`.
    exts = os.path.join(ROOT, "extensions")
    mans = {n: json.loads(_read(os.path.join(exts, n, "package.json"))) for n in os.listdir(exts)
            if os.path.isfile(os.path.join(exts, n, "package.json"))}
    want = {f"{m['publisher']}.{m['name']}" for m in mans.values()}
    got = W._web_product(W._read_overrides()).get("reservedExtensionIds")
    assert got and set(got) == want and len(want) >= 5, f"المحجوزُ في هويّة الويب {got} لا {sorted(want)}"
    assert "arabic-dev.vscode-language-pack-ar" in got, "حزمةُ اللغة خارج القائمة"
    # (2) الرسالةُ نفسُها، حرفًا، في مُلحَق الترجمة.
    patch = _read(os.path.join(ROOT, "patches", "core", "064-reserved-extension-ids.patch"))
    texts = re.findall(r"localize\('reservedExtension', \"([^\"]+)\"", patch)
    supp = json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
    assert len(texts) == 1 and "محجوز" in supp.get(texts[0], ""), f"رسالةُ الرفض بلا ترجمة: {texts}"
    # (3) الفحصُ من الشجرة المبنيّة، وإضافاتُ المنبع فيها لا تُحجز.
    with tempfile.TemporaryDirectory() as t:
        for name, man in {**mans, "emmet": {"publisher": "vscode", "name": "emmet"}}.items():
            os.makedirs(os.path.join(t, "extensions", name))
            with open(os.path.join(t, "extensions", name, "package.json"), "w", encoding="utf-8") as f:
                json.dump(man, f)
        assert W._reserved_id_errors(t, got) == [], "شجرةٌ سليمةٌ تُرفض"
        assert W._reserved_id_errors(t, [i.upper() for i in got]) == [], "حالةُ الأحرف تُرفض، والرقعةُ لا تفرّق بينها"
        for bad in (None, []):
            assert any("غائبٌ أو فارغ" in e for e in W._reserved_id_errors(t, bad)), f"قائمةٌ {bad!r} تمرّ"
        for one in got:
            errs = W._reserved_id_errors(t, [i for i in got if i != one])
            assert len(errs) == 1 and one in errs[0], f"غيابُ {one} يمرّ: {errs}"
        # (4) و‎--verify‎ يستدعيه: الخطأُ في مخرجه لا في الدالّة وحدَها.
        prod = {**W._web_product(W._read_overrides()), "reservedExtensionIds": []}
        with open(os.path.join(t, W.PRODUCT_JS), "w", encoding="utf-8") as f:
            f.write(W.PRODUCT_PREFIX + json.dumps(prod, ensure_ascii=False) + ";\n")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            W.verify(t)
        assert "reservedExtensionIds غائبٌ أو فارغ" in err.getvalue(), "‎--verify‎ لا يفحص القائمة"


# ── [WEB-28] ملفّاتُ الإضافة في المتصفّح: ‏resourceUrlTemplate مشتقٌّ في هويّة الويب وحدَها
@check("هويّةُ الويب تحمل extensionsGallery.resourceUrlTemplate مشتقًّا من serviceUrl، والمكتبيُّ بلاه، و‎--verify‎ يرفض غيابَه وعيبَه [WEB-28]",
       subject="build/patch_web_host.py", reads=["product-overrides/product.json"])
def _web_gallery_resources():
    import contextlib
    import io
    import tempfile
    W = _web_host_mod()
    over = W._read_overrides()
    # (1) المكتبيُّ بلا المفتاح: يثبّت من ‎.vsix‎ بلاه، ووجودُه هناك يفتح طلباتِ معاينة سمات السوق، ولم تُقَس.
    assert "resourceUrlTemplate" not in (over.get("extensionsGallery") or {}), \
        "product-overrides/product.json فيه extensionsGallery.resourceUrlTemplate — مكانُه هويّةُ الويب وحدَها"
    # (2) هويّةُ الويب تحمله، بالقيمة التي قِيست حيّةً على Open VSX (قائمةُ الملفّات وpackage.json بـCORS *).
    gal = W._web_product(over)["extensionsGallery"]
    assert gal.get("resourceUrlTemplate") == "https://open-vsx.org/vscode/unpkg/{publisher}/{name}/{version}/{path}", \
        f"product.web.js: extensionsGallery.resourceUrlTemplate = {gal.get('resourceUrlTemplate')!r} — " \
        "المتصفّحُ لا يثبّت إضافةً من السوق بلاه («No extension gallery service configured»)"
    assert {k: v for k, v in gal.items() if k != "resourceUrlTemplate"} == over["extensionsGallery"], \
        "هويّةُ الويب غيّرت مفاتيحَ السوق الأخرى — الاشتقاقُ يُضيف ولا يبدّل"
    # (3) سوقٌ لا يُعرف منه العنوانُ يُسقط الاشتقاقَ برسالة، ولا يُختلَق له عنوان — ولا لما يحوي اللاحقةَ في وسطه.
    for svc in ("https://example.org/api", "https://x.example/vscode/gallery/extra"):
        try:
            W._gallery_resource_template({"serviceUrl": svc})
        except ValueError as e:
            assert "WEB-28" in str(e), f"رسالةُ السوق المجهول بلا وسمها: {e}"
        else:
            raise AssertionError(f"serviceUrl {svc} لا ينتهي بـ/vscode/gallery ويُشتقّ منه عنوانٌ مختلَق")
    # (4) ‎--verify‎ يقيسه مستقلًّا: كلُّ عيبٍ يُرفَض برسالته ولو أسقطه الاشتقاقُ من الطرفين.
    good = dict(over["extensionsGallery"])
    cases = (
        ("غياب", dict(good), "resourceUrlTemplate غائب"),
        ("أصلٌ آخر", dict(good, resourceUrlTemplate="https://evil.example/vscode/unpkg/{publisher}/{name}/{version}/{path}"),
         "ليس على أصل serviceUrl"),
        ("بادئةُ الأصل", dict(good, resourceUrlTemplate="https://open-vsx.org.evil.example/vscode/unpkg/{publisher}/{name}/{version}/{path}"),
         "ليس على أصل serviceUrl"),
        ("مسارٌ آخر", dict(good, resourceUrlTemplate="https://open-vsx.org/{publisher}/{name}/{version}/{path}"),
         "ليس على أصل serviceUrl"),
        ("رمزٌ ناقص", dict(good, resourceUrlTemplate="https://open-vsx.org/vscode/unpkg/{publisher}/{name}/{version}"),
         "ينقصه {path}"),
        ("بلا سوق", None, "extensionsGallery بلا serviceUrl"),
    )
    with tempfile.TemporaryDirectory() as t:
        for what, g, needle in cases:
            prod = dict(W._web_product(over))
            if g is None:
                prod.pop("extensionsGallery")
            else:
                prod["extensionsGallery"] = g
            with open(os.path.join(t, W.PRODUCT_JS), "w", encoding="utf-8") as f:
                f.write(W.PRODUCT_PREFIX + json.dumps(prod, ensure_ascii=False) + ";\n")
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                W.verify(t)
            assert needle in err.getvalue(), f"‎--verify‎ يقبل هويّةَ ويبٍ معيبةً ({what}): لا «{needle}»"
    # (5) سوقٌ مجهولٌ في product-overrides: ‏apply يسقط برسالةٍ ولا يكتب هويّة، و‎--verify‎ يقولها ولا ينهار.
    _orig_overrides = W._read_overrides
    try:
        W._read_overrides = lambda: dict(over, extensionsGallery=dict(good, serviceUrl="https://example.org/api"))
        with tempfile.TemporaryDirectory() as t:
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                rc = W.apply(t)
            assert rc != 0 and "WEB-28" in err.getvalue(), \
                f"apply يقبل سوقًا لا يُعرف منه عنوانُ ملفّات الإضافة (rc={rc}): {err.getvalue()[-200:]}"
            assert not os.path.exists(os.path.join(t, W.PRODUCT_JS)), "apply كتب product.web.js قبل أن يسقط"
            with open(os.path.join(t, W.PRODUCT_JS), "w", encoding="utf-8") as f:
                f.write(W.PRODUCT_PREFIX + json.dumps(dict(over, extensionsGallery=gal), ensure_ascii=False) + ";\n")
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                W.verify(t)
            assert "WEB-28" in err.getvalue(), "‎--verify‎ لا يقول إنّ السوقَ لا يُعرف منه عنوان"
    finally:
        W._read_overrides = _orig_overrides
    # (6) والمنبعُ ما زال يقرأ المفتاحَ ويملأ رموزَه الأربعةَ ويبني منه موضعَ الإضافة: إن تغيّر اسمٌ سكت الإصلاحُ وعاد العطب.
    for rel, needles in (
            ("platform/extensionManagement/common/extensionGalleryManifestService.ts",
             ("extensionsGallery.resourceUrlTemplate", "ExtensionResourceUri")),
            ("platform/extensionResourceLoader/common/extensionResourceLoader.ts",
             ("format2(this._extensionGalleryResourceUrlTemplate, {", "\t\t\t\tpublisher,\n", "\t\t\t\tname,\n",
              "\t\t\t\tversion: ", "path: 'extension'")),
            ("workbench/services/extensionManagement/browser/webExtensionsScannerService.ts",
             ("this.extensionResourceLoaderService.getExtensionGalleryResourceURL({",)),
    ):
        p = _upstream("vscode/src/vs/" + rel, f"المنبعُ يبني عنوانَ ملفّات الإضافة من resourceUrlTemplate ({rel.split('/')[-1]}) [WEB-28]")
        if p:
            src = _read(p).replace("\r\n", "\n")  # نسخةُ عملٍ بـCRLF على ويندوز: الإبرُ بـ\n
            for n in needles:
                assert n in src, f"{rel}: لا «{n.strip()}» — المنبعُ غيّر كيف يقرأ resourceUrlTemplate أو يملؤه"


# ── [WEB-30] ترجماتُ الإضافات المدمجة في المتصفّح من حزمتنا المشحونة، لا من حزمةٍ يجدها البحثُ في السوق
@check("‏boot.js يسمّي حزمةَ اللغة المشحونة (رقعةُ 048)، والحزمةُ في المستودع كاملة، و‎--verify‎ يرفض حزمةً غائبةً أو ناقصة [WEB-30]",
       subject="build/patch_web_host.py",
       reads=["web/boot.js", "product-overrides/product.json", "extensions/language-pack-ar/package.json",
              "patches/core/048-web-shipped-language-pack.patch",
              "tests/apply/snapshot/src/vs/platform/languagePacks/browser/languagePacks.ts",
              "tests/apply/snapshot/src/vs/workbench/services/localization/browser/localeService.ts"])
def _web_shipped_language_pack():
    import contextlib
    import io
    import tempfile
    W = _web_host_mod()
    key = "builtInExtensionsLanguagePackUrlTemplate"
    # (1) ‏boot.js يملأ المفتاحَ من أصل الصفحة إلى المجلّد الذي يفحصه ‎--verify‎ نفسِه.
    boot = _read(os.path.join(ROOT, "web", "boot.js"))
    line = key + ": new URL('extensions/', location.href).href + 'language-pack-{language}'"
    assert line in boot, f"web/boot.js بلا «{line}» — المتصفّحُ يسأل السوقَ عن حزمة لغةٍ فتجيب حزمةُ طرفٍ ثالث [WEB-30]"
    assert W.LANGUAGE_PACK_DIR == "extensions/language-pack-{language}", \
        f"LANGUAGE_PACK_DIR = {W.LANGUAGE_PACK_DIR!r} ≠ ما يسمّيه boot.js — ‎--verify‎ يفحص مجلّدًا لا يُقرأ"
    # (2) والحزمةُ في المستودع كما ستُشحن: لغةُ الواجهة فيها، وكلُّ ملفٍّ تذكره موجود.
    lang = W._read_overrides().get("defaultLocale")
    assert lang == "ar", f"product-overrides: defaultLocale = {lang!r}"
    errs = W._language_pack_errors(ROOT, lang)
    assert not errs, "حزمةُ اللغة في المستودع: " + " · ".join(errs[:3])
    # (3) ‎--verify‎ يرفض: حزمةً غائبة، وحزمةً بلا لغة الواجهة، وترجمةً تشير إلى ملفٍّ غائب — كلٌّ برسالته.
    with tempfile.TemporaryDirectory() as t:
        pack = os.path.join(t, "extensions", "language-pack-ar")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            W.verify(t)
        assert "language-pack-ar/package.json غيرُ مقروء" in err.getvalue(), \
            "‎--verify‎ يقبل شجرةً بلا حزمة اللغة التي يسمّيها boot.js [WEB-30]"
        os.makedirs(os.path.join(pack, "translations"))
        def _write(locs):
            with open(os.path.join(pack, "package.json"), "w", encoding="utf-8") as f:
                json.dump({"contributes": {"localizations": locs}}, f)
        _write([{"languageId": "fr", "translations": []}])
        assert any("بلا localizations للغة 'ar'" in e for e in W._language_pack_errors(t, "ar")), \
            "حزمةٌ بلا لغة الواجهة تمرّ [WEB-30]"
        _write([{"languageId": "ar", "translations": [
            {"id": "vscode.git-base", "path": "./translations/vscode.git-base.i18n.json"},
            {"id": "vscode.emmet", "path": "./translations/vscode.emmet.i18n.json"}]}])
        with open(os.path.join(pack, "translations", "vscode.git-base.i18n.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        got = W._language_pack_errors(t, "ar")
        assert len(got) == 1 and "ترجمةُ vscode.emmet" in got[0], f"ترجمةٌ إلى ملفٍّ غائبٍ لا تُبلَّغ وحدَها: {got}"
        # وملفُّ package.json معطوبٌ يُبلَّغ ولا يُسقط ‎--verify‎ بتتبّع.
        with open(os.path.join(pack, "package.json"), "w", encoding="utf-8") as f:
            f.write("{")
        got = W._language_pack_errors(t, "ar")
        assert len(got) == 1 and "غيرُ مقروء (JSONDecodeError)" in got[0], f"package.json معطوب: {got}"
        # وعنصرٌ ليس كائنًا يُبلَّغ ولا يُسقط ‎--verify‎ بتتبّع.
        _write([{"languageId": "ar", "translations": ["vscode.emmet"]}])
        got = W._language_pack_errors(t, "ar")
        assert len(got) == 1 and "ليس كائنًا" in got[0], f"عنصرٌ غريبٌ في translations: {got}"
    # (4) والرقعةُ تصيب الموضعَ الذي يسأل السوق: في المنبع (اللقطة) السؤالُ نفسُه، وفي الرقعة المفتاحُ يسبقه بلا رجوعٍ إليه.
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "platform", "languagePacks", "browser", "languagePacks.ts"))
    for n in ("async getBuiltInExtensionTranslationsUri(id: string, language: string)", 'text: `tag:"lp-${language}"`'):
        assert n in snap, f"اللقطة: لا «{n}» — المنبعُ غيّر كيف يجد حزمةَ اللغة في المتصفّح؛ أعِد قياسَ الرقعة 048"
    patch = _read(os.path.join(ROOT, "patches", "core", "048-web-shipped-language-pack.patch"))
    for n in ("+\treadonly " + key + "?: string;",
              "+\t\tconst languagePackUrlTemplate = this.productService." + key + ";",
              "+\t\t\treturn this.getShippedTranslationsUri(",
              # ‏`.then(ok, err)` لا يلتقط ما يرميه `JSON.parse` في الأوّل: حزمةٌ فاسدةٌ تبقى وعدًا مرفوضًا بلا تحذير.
              "+\t\t\t\t.then(content => JSON.parse(content) as IExtensionManifest)\n+\t\t\t\t.catch(err => {"):
        assert n in patch, f"الرقعة 048: لا «{n.strip('+').strip()}» [WEB-30]"
    # والفرعُ قبل سؤال السوق في الدالّة، وما تضيفه الرقعةُ لا يسأل السوقَ في أيّ موضع: لا رجوعَ إليه من داخل الفرع.
    _key_at = patch.find("+\t\tconst languagePackUrlTemplate")
    _query_at = patch.find("\t\tconst queryTimeout = new CancellationTokenSource();")
    assert 0 <= _key_at < _query_at, "الرقعة 048: فرعُ الحزمة المشحونة ليس قبل سؤال السوق في getBuiltInExtensionTranslationsUri [WEB-30]"
    _added = [ln for ln in patch.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    _asks = [ln for ln in _added if "extensionGalleryService" in ln or "query(" in ln]
    assert not _asks, f"الرقعة 048 تضيف سؤالًا للسوق: {_asks[0].strip()} [WEB-30]"
    # (5) [T740] ومع خادمٍ (أندرويد) يسمّي هذا الموضعُ حزمةً من السوق فيثبّتها الخادم: كانت الإسبانيّة. والمحفوظُ من قبل لا يُقرأ كذلك.
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench", "services", "localization", "browser", "localeService.ts"))
    assert "query({ text: `tag:lp-${language}` }" in snap, "اللقطة: المنبعُ غيّر كيف يسمّي حزمةَ اللغة للخادم؛ أعِد قياسَ الرقعة 048 [T740]"
    _none_at = patch.find("+\t\tif (this.productService." + key + ") {\n+\t\t\treturn undefined;\n+\t\t}\n")
    assert 0 <= _none_at < patch.find(" \t\tconst extensionId = localeStorage.getExtensionId();"), \
        "الرقعة 048: الخادمُ يثبّت حزمةَ لغةٍ يجدها البحثُ في السوق [T740]"
