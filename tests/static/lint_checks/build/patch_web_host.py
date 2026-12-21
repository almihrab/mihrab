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
    code = "\n".join(ln for ln in body.splitlines() if not ln.lstrip().startswith("#"))
    assert re.search(r"(?m)^\s+for name, src in ICONS:\s*$", code), \
        "build/patch_web_host.py: حلقةُ النسخ لا تمرّ على ICONS كلِّه (`for name, src in ICONS:`)"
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
