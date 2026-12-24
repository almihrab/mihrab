# -*- coding: utf-8 -*-
"""فحوصُ جداول الهويّة `assets/branding/manifest.py`: كلُّ أصلٍ يعلنه جدولٌ موجودٌ وسليمُ البنية، وصورُ المُثبِّت
تطابق قائمتَي code.iss، وكلُّ ملفٍّ في assets/branding يحرسه جدول [L0-7].

منقولةٌ من نقطة الدخول [TST-04]، ومعها جزءا الاختبار الذاتيّ اللذان يختبران مساعداتِ الصور (‏`_images.py`)
ومساعدَ الاكتمال، فحصَين باسمَيهما، وصار كلُّ أصلٍ فاسدٍ في فحص الصور يُطلب رفضُه بسببه هو. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module assets.branding.manifest` (ثانية)،
و`--where assets/branding/manifest.py` يسردها.
"""
import os

from lint_checks._framework import B, ROOT, _read, check
from lint_checks._images import _check_ico, _check_xpm, _png_size


# ── أصولُ الجداول واكتمالُها [L0-7] (من نقطة الدخول)
@check("أصول resources/win32 (أيقونة التطبيق والمستند وبلاطات ابدأ) موجودة وسليمة البنية",
       subject="assets/branding/manifest.py", reads=sorted({s for s, _t in B.BRANDING_ASSETS}))
def _branding_assets():
    # كلّ أصل معلَن موجود وسليمُ البنية (دليلُ ICO كاملًا، ومقاسُ PNG) — دون اعتماد PIL في CI.
    for src in {s for s, _t in B.BRANDING_ASSETS}:
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"أصل هوية مفقود: {src} (شغّل assets/branding/gen_ico.py)"
        if src.endswith(".ico"):
            _check_ico(p)
        elif src.endswith(".png"):
            assert src in B.BRANDING_PNG_SIZES, f"{src}: أضِف مقاسَه إلى BRANDING_PNG_SIZES (assets/branding/manifest.py)"
            px = B.BRANDING_PNG_SIZES[src]
            assert _png_size(p) == (px, px), f"{src}: مقاسه {_png_size(p)} لا {px}×{px}"


@check("أصول SVG للأسطح (رأس التطبيق + خلفية المحرّر): موجودة وسليمة وتحمل مِجَسّ محراب",
       subject="assets/branding/manifest.py", reads=[s for s, _d in B.BRANDING_SVG_ASSETS])
def _branding_svg_assets():
    import xml.dom.minidom
    q = chr(34)
    for src, dest in B.BRANDING_SVG_ASSETS:
        ap = os.path.join(ROOT, src)
        assert os.path.isfile(ap), f"أصل SVG مفقود: {src}"
        body = _read(ap)
        xml.dom.minidom.parseString(body.encode("utf-8"))  # يرفع عند XML غير سليم
        # مِجَسّ ASCII في **مصدر** الأصل يميّز شعار محراب عن أصل VSCodium. (svgo يجرّده في الحزمة ⇒
        # تحقّق المخرَج بتوقيع لونيّ في L2 _surface_svgs لا بهذا المِجَسّ.)
        assert ("id=" + q + "mihrab-arch" + q) in body, f"{src} لا يحمل مِجَسّ mihrab-arch (ليس شعار محراب؟)"


@check("أصول مساحة sessions: موجودة وسليمة وتحمل قوسَ محراب",
       subject="assets/branding/manifest.py", reads=[s for s, _d in B.BRANDING_SESSIONS_ASSETS])
def _branding_sessions_assets():
    import xml.dom.minidom
    q = chr(34)
    for src, _dest in B.BRANDING_SESSIONS_ASSETS:
        ap = os.path.join(ROOT, src)
        assert os.path.isfile(ap), f"أصل sessions مفقود: {src}"
        body = _read(ap)
        if src.endswith(".svg"):
            xml.dom.minidom.parseString(body.encode("utf-8"))
            assert ("id=" + q + "mihrab-arch" + q) in body, f"{src} بلا مِجَسّ mihrab-arch"
        else:  # vscodeLogoPath.ts: مسار محراب المطموس لا مسار VSCodium
            assert "M14 88" in body, f"{src} لا يحمل مسار قوس محراب (M14 88)"
            assert "M65.566" not in body, f"{src} ما زال يحمل مسار شعار VSCodium (M65.566)"


@check("صورُ المُثبِّت: أسماؤها = قائمتا code.iss في اللقطة = BRANDING_INSTALLER_FILES، وL2 يقيسها في البوّابة إلزامًا",
       subject="assets/branding/manifest.py", reads=["tests/apply/snapshot/build/win32/code.iss", ".github/workflows/build-matrix.yml"])
def _branding_installer_names():
    import re
    iss = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "build", "win32", "code.iss"))
    names = []
    for key in ("WizardImageFile", "WizardSmallImageFile"):
        m = re.search(r'(?m)^' + key + r'="([^"]+)"', iss)
        assert m, f"لا {key} في لقطة code.iss (تغيّر المنبع؟)"
        names += [p.rsplit("\\", 1)[-1][:-len(".bmp")] for p in m.group(1).split(",")]
    tree = sorted(t[:-len(".bmp")] for _s, t in B.BRANDING_WIN32_TREE if t.endswith(".bmp"))
    files = sorted(os.path.basename(f)[:-len(".bmp")] for f in B.BRANDING_INSTALLER_FILES)
    assert sorted(names) == sorted(B.BRANDING_INNO) == tree == files, (
        f"صورُ المُثبِّت تفترق: code.iss {sorted(names)} · BRANDING_INNO {sorted(B.BRANDING_INNO)} · "
        f"BRANDING_WIN32_TREE {tree} · BRANDING_INSTALLER_FILES {files} — مقياسٌ ساقط يُشحن مكانَه صورةُ VSCodium")
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    step = wf[wf.index("run: python tests/bundle/check_injected.py"):]
    step = step[:step.index("\n      - ")] if "\n      - " in step else step
    for need in ("MIHRAB_TREE_ROOT:", "MIHRAB_REQUIRE_TREE: '1'"):
        assert need in step, f"خطوةُ L2 في build-matrix.yml بلا {need} — مِجسُّ صور المُثبِّت يتخطّى نفسَه في البوّابة"


def _branding_coverage_errors(files, tables):
    """ملفّاتُ assets/branding (مساراتٌ نسبيّة) التي لا يحرسها جدول: كلُّ امتدادٍ في جدولٍ يفحص بنيتَه.
    ‏tables: {اسم الجدول: مجموعةُ المسارات}؛ وسيطٌ لا M مباشرةً كي يُختبر ذاتيًّا."""
    want = {
        ".png": tables["PNG_SIZES"], ".bmp": tables["INSTALLER_FILES"], ".xpm": tables["LINUX_FILES"],
        ".ico": tables["ICO"],
        ".svg": tables["SVG"] | tables["SESSIONS"] | tables["LINUX_FILES"] | tables["REFERENCE"],
        ".ts": tables["SESSIONS"], ".py": tables["REFERENCE"], ".md": tables["REFERENCE"],
        ".xml": tables["WIN32_TREE"], ".icns": tables["MAC"],
    }
    errs = []
    for rel in sorted(files):
        src = "assets/branding/" + rel
        if rel.startswith("filetypes/"):
            stem, ext = os.path.splitext(rel[len("filetypes/"):])
            ok = (stem in tables["FILETYPES"] and ext in (".png", ".ico", ".icns")
                  and not (ext == ".ico" and stem in tables["MAC_ONLY"]))
        else:
            ok = src in want.get(os.path.splitext(rel)[1], set())
        if not ok:
            errs.append(src)
    return errs


def _branding_tables():
    return {
        "PNG_SIZES": set(B.BRANDING_PNG_SIZES), "INSTALLER_FILES": set(B.BRANDING_INSTALLER_FILES),
        "LINUX_FILES": set(B.BRANDING_LINUX_FILES),
        "ICO": {s for s, _t in B.BRANDING_ASSETS if s.endswith(".ico")},
        "SVG": {s for s, _d in B.BRANDING_SVG_ASSETS}, "SESSIONS": {s for s, _d in B.BRANDING_SESSIONS_ASSETS},
        "REFERENCE": set(B.BRANDING_REFERENCE_FILES),
        "FILETYPES": set(B.BRANDING_FILETYPES), "MAC_ONLY": set(B.BRANDING_FILETYPES_MAC_ONLY),
        "WIN32_TREE": {s for s, _t in B.BRANDING_WIN32_TREE},
        "MAC": {B.BRANDING_MAC_SOURCE},
    }


def _branding_files():
    base = os.path.join(ROOT, "assets", "branding")
    out = []
    for dp, dns, fns in os.walk(base):
        dns[:] = [d for d in dns if d != "__pycache__"]
        out += [os.path.relpath(os.path.join(dp, f), base).replace(os.sep, "/") for f in fns]
    return out


@check("كلُّ ملفٍّ في assets/branding يحرسه جدول (لا أصلَ يُشحن بلا فحص بنية)",
       subject="assets/branding/manifest.py", reads=["assets/branding/" + f for f in sorted(_branding_files())])
def _branding_coverage():
    errs = _branding_coverage_errors(_branding_files(), _branding_tables())
    assert not errs, f"ملفّاتٌ خارج جداول المانيفست (أضِفها إلى جدولها أو إلى BRANDING_REFERENCE_FILES): {errs}"


@check("مساعداتُ صيغ الصور (‏ICO وPNG وXPM) تعضّ على أصولٍ فاسدة (اختبارٌ ذاتيّ)",
       subject="assets/branding/manifest.py", reads=["assets/branding/windows/mihrab.ico", "assets/branding/linux/mihrab.xpm"])
def _image_helpers_selftest():
    import re
    import struct
    import tempfile

    def refusal(fn, data, suffix):
        """⇒ سببُ الرفض، أو None إن قُبل الملفّ."""
        fd, p = tempfile.mkstemp(suffix=suffix)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            try:
                fn(p)
            except (AssertionError, ValueError, struct.error, IndexError) as e:
                return str(e) or type(e).__name__
            return None
        finally:
            os.remove(p)

    def unmet(got, why):
        """وصفُ ما جرى حين لم يُرفض الملفُّ بالسبب المنتظَر."""
        if got is None:
            return "قبله"
        return (f"رفضه بـ: {got} — والمنتظَرُ سببٌ فيه «{why}»؛ وإن تغيّر نصُّ السبب عمدًا فحدِّثه في "
                "tests/static/lint_checks/assets/branding/manifest.py")

    with open(os.path.join(ROOT, "assets", "branding", "windows", "mihrab.ico"), "rb") as f:
        ico = f.read()
    assert refusal(_check_ico, ico, ".ico") is None, "_check_ico يرفض الأصلَ السليم نفسَه"
    n = struct.unpack("<H", ico[4:6])[0]
    ents = {(ico[6 + 16 * i] or 256): i for i in range(n)}
    off16 = struct.unpack("<I", ico[6 + 16 * ents[16] + 12:6 + 16 * ents[16] + 16])[0]

    def at(data, pos, new):
        return data[:pos] + new + data[pos + len(new):]
    bad = {
        "مبتور": (ico[:-100], "خارج حدود الملفّ"),
        "planes=0": (at(ico, 6 + 4, b"\x00\x00"), "planes=0"),
        "قناعٌ معكوس": (at(ico, off16 + 40 + 16 * 16 * 4, bytes([ico[off16 + 40 + 16 * 16 * 4] ^ 0xFF])), "قناعُ AND"),
        "BMP بعمق 24": (at(ico, off16 + 14, struct.pack("<H", 24)), "ليس BMP بعمق 32"),
        "إطارٌ ناقص": (at(ico, 4, struct.pack("<H", n - 1)), "إطارات ["),
    }
    # ‏وبسببِه لا بأيّ خطأ: ملفٌّ مبتورٌ يرفضه شرطٌ آخرُ صدفةً لا يُثبت شرطَ الحدود.
    for label, (data, why) in bad.items():
        got = refusal(_check_ico, data, ".ico")
        assert got and why in got, f"_check_ico لا يعضّ على ICO {label}: {unmet(got, why)}"
    got = refusal(_png_size, b"GIF89a" + b"\x00" * 30, ".png")
    assert got and "ليست PNG" in got, f"_png_size يقبل ما ليس PNG: {unmet(got, 'ليست PNG')}"
    xpm = _read(os.path.join(ROOT, "assets", "branding", "linux", "mihrab.xpm"))
    assert refusal(_check_xpm, xpm.encode("utf-8"), ".xpm") is None, "_check_xpm يرفض الأصلَ السليم نفسَه"
    rows = re.findall(r'"[^"]*"', xpm)
    w, h, nc, cpp = map(int, rows[0].strip('"').split())
    pix0, col0, col1 = rows[1 + nc], rows[1], rows[2]
    xbad = {
        "صفٌّ ناقص": (xpm.replace(pix0 + ",", "", 1), "صفًّا والترويسة تقول"),
        "صفٌّ قصير": (xpm.replace(pix0, pix0[:-1 - cpp] + '"', 1), "بطول"),
        "رمزٌ مكرّر": (xpm.replace(col1, col1[0] + col0[1:1 + cpp] + col1[1 + cpp:], 1), "مكرّرة"),
        "رمزٌ مجهول": (xpm.replace(pix0, '"' + "\x7f" * cpp + pix0[1 + cpp:], 1), "رمزٌ مجهول"),
    }
    for label, (text, why) in xbad.items():
        assert text != xpm, f"اختبارُ XPM «{label}» لم يغيّر شيئًا"
        got = refusal(_check_xpm, text.encode("utf-8"), ".xpm")
        assert got and why in got, f"_check_xpm لا يعضّ على XPM {label}: {unmet(got, why)}"


@check("مساعدُ الاكتمال يعضّ على ملفٍّ شاردٍ وعلى حذف مدخلٍ من كلّ جدول (اختبارٌ ذاتيّ)",
       subject="assets/branding/manifest.py", reads=["assets/branding/" + f for f in sorted(_branding_files())])
def _coverage_helper_selftest():
    # الاكتمال: ملفٌّ شارد، ونوعٌ مجهول، و‎.ico‎ لنوع macOS، وحذفُ مدخلٍ من كلّ جدول.
    files, tables = _branding_files(), _branding_tables()
    if _branding_coverage_errors(files, tables):
        return  # الشجرةُ خارج الجداول ⇒ يُحمِّر حارسُ الاكتمال بسببها؛ لا يُختبر المساعدُ عليها هنا
    for extra in ("windows/x.txt", "filetypes/zzz.png", "filetypes/bat.ico", "web/x.png", "logo/x.svg"):
        assert _branding_coverage_errors(files + [extra], tables), f"الاكتمال لا يعضّ على ملفٍّ شارد {extra}"
    for key in ("PNG_SIZES", "INSTALLER_FILES", "LINUX_FILES", "ICO", "SVG", "SESSIONS", "REFERENCE",
                "WIN32_TREE", "MAC"):
        # حذفُ مدخلٍ ما يُعرّي ملفَّه: لا الأوّلُ بالضرورة، فشعارُ التطبيق في SVG وSESSIONS معًا وحذفُه من أحدهما
        # لا يُعرّيه. فالشرطُ أن يحرس الجدولُ ملفًّا واحدًا على الأقلّ لا يحرسه غيرُه.
        bites = [x for x in sorted(tables[key])
                 if _branding_coverage_errors(files, {**tables, key: set(tables[key]) - {x}})]
        assert bites, f"الاكتمال لا يعضّ على حذف أيِّ مدخلٍ من {key}"
