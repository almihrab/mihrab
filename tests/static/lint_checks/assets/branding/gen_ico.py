# -*- coding: utf-8 -*-
"""فحوصُ ‏`assets/branding/gen_ico.py`، مولِّدِ الأصول النقطيّة: ما يولّده موجودٌ وسليمُ البنية بمقاساته،
وخطوةُ حارس الأيقونات في ci.yml تثبّت Pillow على `PILLOW_REF` وتُفشِل السير [L0-7].

منقولةٌ من نقطة الدخول كما هي [TST-04]، ومعها جزءُ الاختبار الذاتيّ الذي يختبر منطقَ ci فحصًا باسمه.
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module assets.branding.gen_ico` (ثانية)،
و`--where assets/branding/gen_ico.py` يسردها.
"""
import os

from lint_checks._framework import B, ROOT, _read, check
from lint_checks._images import _check_ico, _check_xpm, _icns_errors, _png_size


# ── ما يولّده gen_ico.py، وPillow في CI [L0-7] (من نقطة الدخول)
# ‏أيقوناتُ أنواع الملفّات التي يقرؤها الفحص: ‎.png‎ و‎.icns‎ لكلّ نوع، و‎.ico‎ لما له اقترانٌ في ويندوز.
_FILETYPE_FILES = [f"assets/branding/filetypes/{t}.{e}" for t in B.BRANDING_FILETYPES for e in ("png", "icns", "ico")
                   if not (e == "ico" and t in B.BRANDING_FILETYPES_MAC_ONLY)]


def _ci_steps(text):
    """خطواتُ ملفّ سير عمل (‏`      - ` في كلّ وظيفة) بعد حذف أسطر التعليق."""
    import re
    steps = []
    for ln in text.split("\n"):
        if ln.lstrip().startswith("#"):
            continue
        if re.match(r"^      - ", ln):
            steps.append([ln])
        elif steps and not re.match(r"^  \S|^    \S", ln):
            steps[-1].append(ln)
    return ["\n".join(x) for x in steps]


def _ci_icon_guard_errors(ci, ref):
    """أخطاءُ خطوة حارس الأيقونات في ci.yml (قائمةٌ فارغة = سليمة). نصٌّ لا ملفّ، فيُختبر ذاتيًّا."""
    import re
    errs = []
    # الإصدارُ في سطر pip الذي يسبق تشغيلَ الحارس مباشرةً، لا أيُّ ذكرٍ له في الملفّ؛ و**كلُّ** خطوة.
    pins = re.findall(r'pip install[^\n]*"Pillow==([0-9.]+)"[^\n]*\n\s*python tests/brand/check_icons\.py', ci)
    if not pins:
        errs.append("لا سطرَ pip يثبّت Pillow قبل تشغيل tests/brand/check_icons.py مباشرةً")
    elif set(pins) != {ref}:
        errs.append(f"Pillow=={sorted(set(pins))} لخطوات الحارس، وPILLOW_REF في assets/branding/gen_ico.py {ref}")
    upg = [ln.strip() for ln in ci.splitlines()
           if "pillow" in ln.lower() and re.search(r"(^|\s)(-U|--upgrade)(\s|$)", ln)]
    if upg:
        errs.append(f"يرقّي Pillow بعد تثبيته على PILLOW_REF: {upg[0]}")
    # كلُّ تشغيلٍ للحارس (بأيّ شكل) له كتلةُ env مطابَقة تطلب اختبارَ main بالسطر كاملًا.
    envs = re.findall(r'env:\n((?:\s+\w+: "?[^\n]*"?\n)+)\s+run: \|\n[^\n]*"Pillow==[^\n]*\n\s*python tests/brand/check_icons\.py', ci)
    runs = len(re.findall(r"(?m)^\s+(?:run:\s*)?python3? tests/brand/check_icons\.py\s*$", ci))
    if runs != len(envs):
        errs.append(f"{runs} تشغيلًا للحارس و{len(envs)} خطوةً منها بكتلة env مطابَقة")
    if not envs or not all(re.search(r'(?m)^\s+MIHRAB_TEST_GEN_MAIN: "1"$', e) for e in envs):
        errs.append("خطوةُ حارسٍ لا تضبط MIHRAB_TEST_GEN_MAIN: \"1\"")
    # ولا خطوةَ حارسٍ مشروطةٌ أو لا تُفشِل السير (القاعدةُ نفسُها لخطوة المنبع في [UP-01]).
    mine = [st for st in _ci_steps(ci) if "tests/brand/check_icons.py" in st]
    if not mine:
        errs.append("لا خطوةَ تشغّل tests/brand/check_icons.py")
    for st in mine:
        if re.search(r"""(?m)^\s+(?:-\s+)?["']?(continue-on-error|if|shell)["']?\s*:""", st):
            errs.append("خطوةُ الحارس مشروطةٌ أو لا تُفشِل السير أو بصدفةٍ أخرى (`if:`/`continue-on-error`/`shell:`)")
        # الحارسُ آخرُ أمرٍ في كتلة run: سطرٌ بعده (‏`true` مع ‏`bash {0}`، أو أيُّ أمر) يقرّر لونَ الخطوة.
        tail = st.split("tests/brand/check_icons.py", 1)[1].split("\n")[1:]
        if any(ln.strip() and len(ln) - len(ln.lstrip()) > 8 for ln in tail):
            errs.append("أمرٌ بعد tests/brand/check_icons.py في كتلة run الخطوة — يقرّر هو لونَها لا الحارس")
    return errs


@check("أصولٌ مولَّدة (المُثبِّت · أنواع الملفّات · لينكس · PWA): موجودة وسليمةُ البنية، وPillow في CI ثابت",
       subject="assets/branding/gen_ico.py", reads=["assets/branding/manifest.py", *B.BRANDING_INSTALLER_FILES, *_FILETYPE_FILES, *B.BRANDING_PNG_SIZES, B.BRANDING_MAC_SOURCE,
               *B.BRANDING_LINUX_FILES, ".github/workflows/ci.yml", "tests/run.sh", "tests/brand/check_icons.py"])
def _branding_generated_assets():
    import struct
    import xml.dom.minidom
    # صور Inno: ‏BMP بلا ألفا (‎24‎ بت) وبمقاس صورة المنبع نفسِه — Inno يمطّ ما عداه فيُضبِّبه.
    # والحجمُ كاملٌ (ترويسة + صفوفٌ محشوّةٌ إلى 4 بايتات): ملفٌّ مبتورٌ ترويستُه سليمة لا يمرّ.
    for kind, table in B.BRANDING_INSTALLER_SIZES.items():
        assert sorted(table) == sorted(B.BRANDING_INSTALLER_SCALES), f"مقاييس inno-{kind} ناقصة"
    for src in B.BRANDING_INSTALLER_FILES:
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"صورة مُثبِّت مفقودة: {src} (شغّل assets/branding/gen_ico.py)"
        with open(p, "rb") as f:
            head = f.read(54)
        assert head[:2] == b"BM", f"{src} ليست BMP"
        w, h = struct.unpack("<ii", head[18:26])
        bpp = struct.unpack("<H", head[28:30])[0]
        assert bpp == 24, f"{src} ليست 24 بت (Inno يرفض الألفا)"
        kind, scale = os.path.basename(src)[len("inno-"):-len(".bmp")].split("-")
        assert (w, abs(h)) == B.BRANDING_INSTALLER_SIZES[kind][int(scale)], \
            f"{src}: مقاسه {w}×{abs(h)} والمنبع {B.BRANDING_INSTALLER_SIZES[kind][int(scale)]}"
        off = struct.unpack("<I", head[10:14])[0]
        need = off + ((w * 3 + 3) // 4 * 4) * abs(h)
        assert os.path.getsize(p) >= need, f"{src}: {os.path.getsize(p)} بايت والمطلوب {need} (مبتور؟)"
    # أنواع الملفّات: ‎.png‎ (256) و‎.icns‎ (كتلُ BRANDING_ICNS_DOC_TYPES بمقاساتها) لكلّ نوع، و‎.ico‎ لما له
    # اقترانٌ في ويندوز وحده — ‎.ico‎ لنوعٍ macOS وحده ملفٌّ ميّتٌ في الحزمة لا يشير إليه سجلّ.
    ftdir = os.path.join(ROOT, "assets", "branding", "filetypes")
    assert set(B.BRANDING_FILETYPES_MAC_ONLY) <= set(B.BRANDING_FILETYPES), "MAC_ONLY خارج BRANDING_FILETYPES"
    for ft in B.BRANDING_FILETYPES:
        png = os.path.join(ftdir, ft + ".png")
        assert os.path.isfile(png), f"أيقونة النوع «{ft}» ناقصة (png)"
        assert _png_size(png) == (256, 256), f"filetypes/{ft}.png ليست 256×256"
        icns = os.path.join(ftdir, ft + ".icns")
        assert os.path.isfile(icns), f"أيقونة النوع «{ft}» ناقصة (icns)"
        with open(icns, "rb") as f:
            ierr = _icns_errors(f.read(), B.BRANDING_ICNS_DOC_TYPES)
        assert not ierr, f"filetypes/{ft}.icns: " + "؛ ".join(ierr[:3])
        ico = os.path.join(ftdir, ft + ".ico")
        if ft in B.BRANDING_FILETYPES_MAC_ONLY:
            assert not os.path.exists(ico), f"filetypes/{ft}.ico يُشحن ولا اقترانَ له في ويندوز"
        else:
            assert os.path.isfile(ico), f"أيقونة النوع «{ft}» ناقصة (ico)"
            _check_ico(ico)
    stray = {f.rsplit(".", 1)[0] for f in os.listdir(ftdir)} - set(B.BRANDING_FILETYPES)
    assert not stray, f"أيقوناتُ أنواعٍ خارج BRANDING_FILETYPES (تُشحن بلا حارس): {sorted(stray)}"
    # البلاطات والشعار وPWA: مقاسُها من ترويسة PNG.
    for src, px in B.BRANDING_PNG_SIZES.items():
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"أصلٌ نقطيّ مفقود: {src}"
        assert _png_size(p) == (px, px), f"{src}: مقاسه {_png_size(p)} لا {px}×{px}"
    # أيقونةُ macOS: كتلُها = BRANDING_ICNS_TYPES (مواصفةُ Apple) — حذفُ كتلة 1024 أو قلبُ مقاسَي ‎@2x‎ في
    # المولِّد مع إعادة التوليد يمرّ من حارس «= ناتج المولِّد»، فيُقاس هنا من الملفّ نفسه.
    with open(os.path.join(ROOT, *B.BRANDING_MAC_SOURCE.split("/")), "rb") as f:
        _icns = f.read()
    errs = _icns_errors(_icns)
    assert not errs, f"{B.BRANDING_MAC_SOURCE}: " + " · ".join(errs) + " — أعِد توليده بـassets/branding/gen_ico.py"

    def _icns_of(blocks):
        body = b"".join(t.encode("ascii") + struct.pack(">I", 32) + b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                        + struct.pack(">II", w, w) for t, w in blocks)
        return b"icns" + struct.pack(">I", len(body) + 8) + body

    good = list(B.BRANDING_ICNS_TYPES)
    assert not _icns_errors(_icns_of(good)), "_icns_errors يرفض الكتلَ السليمة"
    for label, blocks, frag in (
            ("بلا كتلة 1024", [b for b in good if b[1] != 1024], "والمطلوب"),
            ("ic13 بمقاس 512", [(t, 512 if t == "ic13" else w) for t, w in good], "كتلةُ ic13 بمقاس 512"),
            ("بكتلةٍ زائدة", good + [("TOC ", 16)], "والمطلوب")):
        errs = _icns_errors(_icns_of(blocks))
        assert any(frag in e for e in errs), f"_icns_errors يقبل ‎.icns‎ {label}: {errs}"
    assert any("ترويسته" in e for e in _icns_errors(_icns[:-40])), "_icns_errors يقبل ‎.icns‎ بطولٍ لا يطابق ترويسته"
    _cut = _icns[:-40]                                     # مبتورٌ وترويستُه مصحَّحة: يصل إلى فرع «خارج الحدود»
    _cut = _cut[:4] + struct.pack(">I", len(_cut)) + _cut[8:]
    assert any("خارج حدود" in e for e in _icns_errors(_cut)), "_icns_errors يقبل كتلةً مبتورةً خارج حدود الملفّ"
    assert any("توقيع" in e for e in _icns_errors(b"icnz" + _icns[4:])), "_icns_errors يقبل ملفًّا بلا توقيع icns"
    _np = b"ic07" + struct.pack(">I", 40) + b"\0" * 32
    assert any("ليست PNG" in e for e in _icns_errors(b"icns" + struct.pack(">I", 8 + len(_np)) + _np)), \
        "_icns_errors يقبل كتلةً ليست PNG"
    _tail = _icns + b"TOC "                                # بقيّةٌ أقصر من ترويسة كتلة (‏struct.error)
    _tail = _tail[:4] + struct.pack(">I", len(_tail)) + _tail[8:]
    assert _icns_errors(_tail), "_icns_errors يقبل بقيّةً أقصر من ترويسة كتلة"
    # إصدارُ Pillow في CI وشكلُ خطوة الحارس: ‏_ci_icon_guard_errors (مختبَرةٌ ذاتيًّا أدناه).
    import re as _re
    _gen = _read(os.path.join(ROOT, "assets", "branding", "gen_ico.py"))
    _ref = _re.search(r'^PILLOW_REF = "([0-9.]+)"', _gen, _re.M)
    assert _ref, "PILLOW_REF غير معرَّف في assets/branding/gen_ico.py"
    errs = _ci_icon_guard_errors(_read(os.path.join(ROOT, ".github", "workflows", "ci.yml")), _ref.group(1))
    assert not errs, "ci.yml: " + " · ".join(errs)
    # ‏run.sh يشغّل الحارسَ ويُحمِّر به (سياسةُ الخطّ على ويندوز في الحارس نفسِه: require_fonts).
    _run = _read(os.path.join(ROOT, "tests", "run.sh"))
    assert _re.search(r'(?m)^"\$PY" "\$HERE/brand/check_icons\.py" \|\| rc=1\s*$', _run), \
        "tests/run.sh لا يشغّل tests/brand/check_icons.py بـ`|| rc=1`"
    # ولا يُبطلها run.sh بإسنادٍ (‏`export MIHRAB_REQUIRE_FONTS=0` «إصلاحٌ» مغرٍ يعيد المقارنةَ مقنَّعةً بصمت)،
    # والحارسُ يستدعي الدالّةَ المختبَرة بالمنصّة الفعليّة (اختبارُها الذاتيّ لا يرى موضعَ الاستدعاء).
    _code = "\n".join(ln for ln in _run.splitlines() if not ln.lstrip().startswith("#"))
    assert not _re.search(r"MIHRAB_REQUIRE_FONTS\s*=", _code), \
        "tests/run.sh يضبط MIHRAB_REQUIRE_FONTS — السياسةُ في require_fonts (‏check_icons.py) والاستثناءُ لمن يشغّله"
    assert _re.search(r'(?m)^REQUIRE_FONTS = require_fonts\(os\.environ\.get\("MIHRAB_REQUIRE_FONTS"\), os\.name == "nt"\)\s*$',
                      _read(os.path.join(ROOT, "tests", "brand", "check_icons.py"))), \
        "check_icons.py لا يستدعي require_fonts بـ`os.name == \"nt\"` (أُبطلت سياسةُ الخطّ على ويندوز؟)"
    # لينكس: SVG سليمٌ يحمل المِجَسّ، وXPM سليمُ البنية. (وشعارا sessions في _branding_sessions_assets.)
    for src in B.BRANDING_LINUX_FILES:
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"أصلٌ مفقود: {src}"
        body = _read(p)
        if src.endswith(".svg"):
            xml.dom.minidom.parseString(body.encode("utf-8"))
            assert 'id="mihrab-arch"' in body, f"{src} بلا مِجَسّ mihrab-arch"
        else:
            assert body.startswith("/* XPM */"), f"{src} ليس XPM"
            _check_xpm(p)


@check("منطقُ ci لحارس الأيقونات يعضّ على ci.yml فاسد (اختبارٌ ذاتيّ)",
       subject="assets/branding/gen_ico.py", reads=[".github/workflows/ci.yml"])
def _ci_icon_guard_selftest():
    import re
    # منطقُ ci: الأصلُ سليم، وكلُّ طفرةٍ تُحمِّر.
    ci = _read(os.path.join(ROOT, ".github", "workflows", "ci.yml"))
    ref = re.search(r'^PILLOW_REF = "([0-9.]+)"', _read(os.path.join(ROOT, "assets", "branding", "gen_ico.py")), re.M).group(1)
    assert not _ci_icon_guard_errors(ci, ref), "_ci_icon_guard_errors يرفض ci.yml السليم"
    step = "      - name: L0 — مولِّد الأيقونات وأصوله\n"
    run = "python tests/brand/check_icons.py\n"
    # ‏(النصُّ الفاسد، ونصٌّ يجب أن يرد في خطئه): «أيُّ خطأ» لا يكفي — حالةٌ تُحمِّرها قاعدةٌ أخرى تُخفي أنّ قاعدتها
    # بلا شاهد (‏«ترقية» بعد الحارس كان يعضّ عليها «أمرٌ بعد الحارس»).
    tail, cond, runs = "يقرّر هو لونَها", "خطوةُ الحارس مشروطةٌ", "تشغيلًا للحارس و"
    cbad = {
        ">=": (ci.replace('"Pillow==', '"Pillow>=', 1), "لا سطرَ pip يثبّت Pillow"),
        "إصدارٌ آخر": (ci.replace(f'"Pillow=={ref}"', '"Pillow==0.0.1"', 1), "لخطوات الحارس، وPILLOW_REF"),
        "بلا GEN_MAIN": (ci.replace('          MIHRAB_TEST_GEN_MAIN: "1"\n', "", 1), "لا تضبط MIHRAB_TEST_GEN_MAIN"),
        "|| true": (ci.replace(run, run[:-1] + " || true\n", 1), runs),
        "continue-on-error": (ci.replace(step, step + "        continue-on-error: true\n", 1), cond),
        "if: false": (ci.replace(step, step + "        if: false\n", 1), cond),
        '"if": false': (ci.replace(step, step + '        "if": false\n', 1), cond),
        "shell + true": (ci.replace(run, run + "          true\n", 1).replace(step, step + "        shell: bash {0}\n", 1), tail),
        "أمرٌ بعد الحارس": (ci.replace(run, run + "          echo done\n", 1), tail),
        # ‏على سطر التثبيت نفسِه، لا بعد الحارس: فلا يعضّ عليها غيرُ قاعدة الترقية.
        "ترقية": (ci.replace('pip install --quiet "Pillow==', 'pip install --quiet -U "Pillow==', 1), "يرقّي Pillow"),
        "خطوةٌ ثانية بلا env": (ci + step + "        run: " + run, runs),
    }
    for label, (text, want) in cbad.items():
        assert text != ci, f"طفرةُ ci «{label}» لم تغيّر شيئًا (تغيّر شكلُ ci.yml؟)"
        e = _ci_icon_guard_errors(text, ref)
        assert any(want in x for x in e), f"_ci_icon_guard_errors لا يعضّ على «{label}» بخطئه «{want}» ({e[:1]})"
