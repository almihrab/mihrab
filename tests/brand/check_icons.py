#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L0 — حارسُ مولِّد الأيقونات (assets/branding/gen_ico.py) وأصولِه الملتزَمة.

يفحص دون أن يكتب أيَّ أصل:

  1. **الأصولُ الملتزَمة = ناتجُ المولِّد بكسلًا بكسلًا** (كلُّ إطارٍ في كلّ ‎.ico‎، وكلُّ PNG/BMP،
     ونصُّ XPM)، ولا ملفَّ زائدًا ولا ناقصًا. المرجعُ إطاراتُ build_frames في الذاكرة، لا ناتجُ كاتب
     ICO مفكوكًا — وإلّا قورن الكاتبُ بنفسه. واختبارٌ ذاتيٌّ يثبت أنّ المقارنة تُحمِّر على بكسلٍ واحد
     في كلّ صيغة وكلّ إطار.
     رمزُ تصميم 256 (ومنه 48…128) يحتاج Segoe UI Bold بنسخته المسجّلة. بدونه (CI على لينكس)
     تُقارَن إطاراتُ ≤32 كاملةً (خطٌّ نقطيّ)، وما فوقها بمرجعٍ بلا رمز يُقبَل فيه الفرقُ داخل الشريط
     إن كان خليطًا بين لونه والأبيض فقط؛ ويكون ذلك إخفاقًا على ويندوز افتراضًا أو بـ‏`MIHRAB_REQUIRE_FONTS=1` (‏require_fonts).
  2. تطابقُ جداول المولِّد مع assets/branding/manifest.py (الأنواع، وMAC_ONLY، ومقاسات ICO والمثبِّت).
  3. عقدُ ما تحت 32: المقاساتُ **التي يطلبها المولِّد فعلًا** (تُسجَّل باعتراض _hinted_mark لا تُعاد
     صياغتُها) بلا قوسٍ داخليّ، وبسُمكٍ صحيح، وعلى شبكة البكسل، ومؤشّرٍ متمركز. وقوسُ DOC_SMALL على
     أنصاف البكسل.
  4. الرموز: فريدة، وحرفان على الأكثر، ولكلّ نوعٍ رمزٌ يتّسع في 16 و24 و32 بخطّه النقطيّ؛ وحروفُ
     الخطّين (GLYPHS 3×5 وGLYPHS7 4×7) سليمةُ الشكل، وكلُّ حرفين بالعرض نفسه يختلفان في بكسلين فأكثر.
  5. الألوان: كلُّ لون عائلةٍ ≥4.5:1 مع النصّ الأبيض؛ ولونا الجسر ≥3:1 على الأبيض وعلى شريطَي
     المهامّ الفاتح والداكن؛ وأدنى فرقٍ لونيّ بين العائلات (‏ΔE76) ≥25 للنظر السليم و≥12 تحت محاكاة
     عمى الألوان (Machado 2009: protan/deutan/tritan) — اللونُ هو الإشارةُ الوحيدة عند 16 بكسل.
  6. ‏PWA: العلامةُ داخل منطقة الأمان القناعيّة (≤ 0.8 من الضلع).
  7. رسالةُ غياب Pillow عربيّةٌ مقروءة حتّى على كونسول cp1252، والخروج بـ2.

يحتاج Pillow ≥ 10.1. إن غاب يتخطّى، و‏`MIHRAB_REQUIRE_PILLOW=1` (في CI) يحوّل التخطّي إخفاقًا.
الاستعمال: python tests/brand/check_icons.py
"""
import importlib.util
import io
import itertools
import os
import pathlib
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
BRAND = os.path.join(ROOT, "assets", "branding")
GEN = os.path.join(BRAND, "gen_ico.py")
# في CI يُشترط Pillow دائمًا: بدونه يخرج الحارسُ أخضرَ عند فحص Pillow قبل أن يبلغ أيَّ فحصٍ آخر —
# فلا يُترك ذلك لشكل خطوة ci.yml (‏env ‏MIHRAB_REQUIRE_PILLOW) وحده.
# ‏«CI=false» أو «0» ليس CI: بعض أدوات المطوّرين تضبطه صراحةً، فيحمرّ التشغيلُ المحلّيّ بلا سبب.
_IN_CI = any(os.environ.get(v, "").strip().lower() not in ("", "0", "false", "no")
             for v in ("CI", "GITHUB_ACTIONS"))
REQUIRE_PILLOW = os.environ.get("MIHRAB_REQUIRE_PILLOW", "").strip() == "1" or _IN_CI


def require_fonts(value, is_windows):
    """الخطُّ مشروطٌ بـ«1»، وعلى ويندوز افتراضًا ما لم يُضبط «0»: بدونه يقارن الحارسُ مقنَّعًا ويخرج
    أخضر، فتمرّ أيقوناتٌ وُلِّدت بخطٍّ آخر. السياسةُ هنا لا في tests/run.sh: سطرٌ في صدفةٍ لا يحرسه شيء
    (وGit Bash يسمّي نفسَه MINGW…). وفي CI على لينكس لا خطَّ أصلًا، والمقارنةُ المقنَّعة هناك مقصودة."""
    v = (value or "").strip()
    return v == "1" or (is_windows and v != "0")


REQUIRE_FONTS = require_fonts(os.environ.get("MIHRAB_REQUIRE_FONTS"), os.name == "nt")
fails = []
oks = 0


def check(label, cond, detail=""):
    global oks
    if cond:
        oks += 1
    else:
        fails.append(f"{label}{(' — ' + detail) if detail else ''}")


def finish():
    if fails:
        print(f"  ✗ {len(fails)} إخفاق:")
        for f in fails:
            print(f"    - {f}")
        sys.exit(1)
    print(f"  ✓ {oks} فحصًا")
    sys.exit(0)


print("── الأيقونات: مولِّد gen_ico.py وأصوله ──")

for _v, _win, _want in (("", True, True), (None, True, True), ("0", True, False), (" 0 ", True, False),
                        ("1", True, True), ("", False, False), ("0", False, False), ("1", False, True)):
    check(f"سياسةُ الخطّ: MIHRAB_REQUIRE_FONTS={_v!r} على {'ويندوز' if _win else 'غيره'} ⇒ {_want}",
          require_fonts(_v, _win) is _want)

# 7) أوّلًا لأنّه لا يحتاج Pillow: نحجب PIL ونفرض cp1252 على المخرجات.
env = dict(os.environ, PYTHONIOENCODING="cp1252")
r = subprocess.run(
    [sys.executable, "-c",
     "import sys,runpy; sys.modules['PIL']=None; runpy.run_path(sys.argv[1], run_name='__main__')", GEN],
    capture_output=True, env=env)
err = r.stderr.decode("utf-8", "replace")
check("غيابُ Pillow ⇒ خروجٌ بـ2", r.returncode == 2, f"rc={r.returncode}")
check("غيابُ Pillow ⇒ رسالةٌ عربيّةٌ مقروءة (لا \\uXXXX)",
      "يحتاج Pillow" in err and "\\u" not in err, err[:120])

try:
    import PIL
    from PIL import Image
    if tuple(int(p) for p in PIL.__version__.split(".")[:2]) < (10, 1):
        raise ImportError(PIL.__version__)
except ImportError as e:
    if REQUIRE_PILLOW:
        fails.append(f"Pillow ≥ 10.1 غائب، وهو مشروطٌ ({'CI' if _IN_CI else 'MIHRAB_REQUIRE_PILLOW=1'}) — {e}")
        finish()
    print(f"  ⏭️  Pillow ≥ 10.1 غائب — تخطّي فحوص الرسم ({oks} ✓؛ MIHRAB_REQUIRE_PILLOW=1 يُفشِل)")
    sys.exit(1 if fails else 0)

sys.dont_write_bytecode = True                      # لا __pycache__ داخل assets/branding
spec = importlib.util.spec_from_file_location("gen_ico", GEN)
G = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(G)
except (Exception, SystemExit) as e:                  # noqa: BLE001 — عقدٌ مكسور عند التحميل
    fails.append(f"تحميل gen_ico.py انهار: {type(e).__name__}: {e}")
    finish()
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في build/lib
import manifests  # noqa: E402
sys.dont_write_bytecode = _dwb
B = manifests.branding(ROOT)

# 2) جداول المولِّد = المانيفست الذي يحرس به L0 الشحنَ.
if PIL.__version__ != G.PILLOW_REF:
    print(f"  ⚠️  Pillow {PIL.__version__} والأصولُ وُلِّدت بـ{G.PILLOW_REF} — إعادةُ التحجيم قد تختلف في بكسل، "
          f"فإخفاقاتُ «= ناتج المولِّد» أدناه قد تكون من الإصدار لا من الأصول (pip install \"Pillow=={G.PILLOW_REF}\")")
check("أنواعُ المولِّد = BRANDING_FILETYPES", set(G.FILETYPES) == set(B.BRANDING_FILETYPES),
      str(set(G.FILETYPES) ^ set(B.BRANDING_FILETYPES)))
check("MAC_ONLY = BRANDING_FILETYPES_MAC_ONLY", sorted(G.MAC_ONLY) == sorted(B.BRANDING_FILETYPES_MAC_ONLY))
check("SIZES = BRANDING_ICO_SIZES", list(G.SIZES) == list(B.BRANDING_ICO_SIZES))
check("ICNS_TYPES = BRANDING_ICNS_TYPES", tuple(G.ICNS_TYPES) == tuple(B.BRANDING_ICNS_TYPES),
      f"{G.ICNS_TYPES} ≠ {B.BRANDING_ICNS_TYPES}")
check("ICNS_DOC_TYPES = BRANDING_ICNS_DOC_TYPES", tuple(G.ICNS_DOC_TYPES) == tuple(B.BRANDING_ICNS_DOC_TYPES),
      f"{G.ICNS_DOC_TYPES} ≠ {B.BRANDING_ICNS_DOC_TYPES}")
check("INNO_BIG = BRANDING_INSTALLER_SIZES[big]", G.INNO_BIG == B.BRANDING_INSTALLER_SIZES["big"])
check("INNO_SMALL = BRANDING_INSTALLER_SIZES[small]", G.INNO_SMALL == B.BRANDING_INSTALLER_SIZES["small"])

# 3) عقدُ ما تحت 32 — المقاساتُ التي يطلبها المولِّد فعلًا، مسجَّلةً باعتراض _hinted_mark.
requested = set()
_orig_hinted = G._hinted_mark


# حدّا الطيّة: نصفُ بكسلاتهما على الأقلّ بلون الحافّة (فرقٌ ≤ FOLD_TOL في كلّ قناة). المقيس ≥0.6 بالحدّ
# و≤0.2 بدونه (في 16 وعلى ورقة default يتقاطعان مع القوس والعلامة، فلا يكون كلُّ بكسلٍ بلونها).
FOLD_MIN, FOLD_TOL = 0.5, 40


def _fold_pixels(sm):
    x1, f = sm["x1"], sm["f"]
    return [(x1 - f - 1, y) for y in range(1, f)] + [(x, f) for x in range(x1 - f, x1 - 1)]


def _fold_near(fr, sm):
    pts = [fr.getpixel(p)[:3] for p in _fold_pixels(sm)]
    return sum(max(abs(a - b) for a, b in zip(p, G.DOC_EDGE[:3])) <= FOLD_TOL for p in pts) / len(pts)


def _spy(px, *a, **kw):
    requested.add(px)
    return _orig_hinted(px, *a, **kw)


G._hinted_mark = _spy
_color = G._render("color")
G._appicon_frames(_color)
G._doc_frames("default", _color)
for size in G.INNO_SMALL.values():
    G._inno_small(size)
G._hinted_mark = _orig_hinted
check("التسجيلُ التقط مقاساتٍ تحت 32", any(p < 32 for p in requested), str(sorted(requested)))
for px in sorted(p for p in requested if p < 32):
    sp = G.HINTED.get(px) or G._spec_scaled(px)
    tag = f"علامة {px}px"
    check(f"{tag}: لا قوسَ داخليّ", sp.get("inner") is None)
    check(f"{tag}: سُمكٌ صحيح ≥1", float(sp["sw"]).is_integer() and sp["sw"] >= 1, str(sp["sw"]))
    on_grid = (sp["xl"] % 1 == 0.5) if sp["sw"] % 2 else (sp["xl"] % 1 == 0)
    check(f"{tag}: الفكّ على شبكة البكسل بزوجيّة السُّمك", on_grid, f"xl={sp['xl']} sw={sp['sw']}")
    check(f"{tag}: القوس متناظر", abs(sp["xl"] + sp["xr"] - px) < 1e-9, f"{sp['xl']}+{sp['xr']}≠{px}")
    x0, x1, y0, y1 = sp["cur"]
    check(f"{tag}: المؤشّر متمركز بحدودٍ صحيحة",
          all(float(v).is_integer() for v in sp["cur"]) and x1 > x0 and y1 > y0 and x0 + x1 == px,
          str(sp["cur"]))
check("أيقونة التطبيق: ≤32 مرسومةٌ يدويًّا", set(G.APPICON_HINTED) == {s for s in G.SIZES if s <= 32})
# ‏draw.line في Pillow غيرُ متناظر (يتسرّب جزءٌ من بكسل خارج الحافّة، ويُنعِّم فكًّا دون الآخر): يُفحص
# الأثرُ نفسُه — لا ألفا خارج أعمدة الورقة، وعلامةُ التطبيق متناظرةٌ مرآتيًّا بالبكسل.
for px in G.APPICON_HINTED:
    m = G._hinted_mark(px, G.BRIDGE_TEAL, G.BRIDGE_GOLD, inner_rgb=G.BRIDGE_INNER)
    a = m.getchannel("A")
    check(f"علامة التطبيق {px}: متناظرةٌ مرآتيًّا", a.tobytes() == a.transpose(Image.FLIP_LEFT_RIGHT).tobytes())
for name in ("python", "default"):
    for px, sm in G.DOC_SMALL.items():
        fr = G._doc_small(name, px)
        # الحافّتان اليسرى والسفلى خطّان مستقيمان بعرض بكسل: معتمتان كاملًا. خطٌّ منقَّط (خطوةُ مسحٍ
        # كبيرة) يمرّ بالتناظر وبغياب الأثر خارج الورقة، ويُمسَك هنا.
        x0, x1, y1, f = sm["x0"], sm["x1"], sm["y1"], sm["f"]
        edges = {
            "اليسرى": [fr.getpixel((x0, y))[3] for y in range(1, y1 - 1)],
            "السفلى": [fr.getpixel((x, y1 - 1))[3] for x in range(x0 + 1, x1 - 1)],
            "العليا": [fr.getpixel((x, 0))[3] for x in range(x0 + 1, x1 - f - 2)],
            "اليمنى": [fr.getpixel((x1 - 1, y))[3] for y in range(f + 1, y1 - 1)],
        }
        weak = {k: min(v) for k, v in edges.items() if min(v) < 255}
        check(f"‏{name} {px}: حوافُّ الورقة الأربع متّصلةٌ ومعتمة (داخلَ كلّ حافّة)", not weak, str(weak))
        # وحدّا الطيّة يُقاسان **لونًا** لا ألفا: هما مرسومان فوق مضلّع الطيّة المعتم، فحذفُ الحدّ يُبقي
        # الألفا 255 ويمحوه بصريًّا. وفي 16 وعلى ورقة default يتقاطعان مع القوس والعلامة، فيُشترط أن يكون
        # نصفُ بكسلاتهما على الأقلّ بلون الحافّة (فرقٌ ≤40 في كلّ قناة) — المقيس: ≥0.6 به و≤0.2 بدونه.
        near = _fold_near(fr, sm)
        check(f"‏{name} {px}: حدّا الطيّة مرسومان بلون الحافّة", near >= FOLD_MIN, f"{near:.2f} من بكسلاتهما")
        out = [fr.getpixel((x, y))[3] for y in range(px) for x in list(range(sm["x0"])) + list(range(sm["x1"], px))]
        check(f"‏{name} {px}: لا أثرَ خارج أعمدة الورقة", not any(out), f"أقصى ألفا {max(out) if out else 0}")
# اختبارٌ ذاتيّ لفحص الطيّة: حدّاها مطليّان بلون مضلّع الطيّة (كأنّ الحدّ حُذف) ⇒ تحت العتبة، والسليم فوقها.
_sm16 = G.DOC_SMALL[16]
_fr16 = G._doc_small("python", 16)
_erased = _fr16.copy()
for _x, _y in _fold_pixels(_sm16):
    _erased.putpixel((_x, _y), G.DOC_FOLD)
check("الاختبار الذاتيّ: حدّا طيّةٍ ممحوّان يسقطان تحت العتبة، والسليمان فوقها",
      _fold_near(_erased, _sm16) < FOLD_MIN <= _fold_near(_fr16, _sm16),
      f"{_fold_near(_erased, _sm16):.2f} / {_fold_near(_fr16, _sm16):.2f}")
check("الرموز: هامشُ بكسلٍ على الأقلّ بين الحرف وحافّة الورقة في كلّ إطار",
      all(s["pad"] >= 1 for s in G.DOC_SMALL.values()))
for px, s in G.DOC_SMALL.items():
    rows = len(next(iter(getattr(G, s["font"]).values())).split("|"))
    y = G._glyph_y(s, rows)
    # فوق الحرف صفٌّ من لون الشريط (وإلّا التصق أعلاه ببياض الورقة فقُرئت C «L»)، وتحته صفٌّ قبل
    # حافّة الورقة السفلى (‏y1 - 1).
    check(f"رمز {px}: صفٌّ من لون الشريط فوقه وتحته", y - s["band"] >= 1 and (s["y1"] - 1) - (y + rows) >= 1,
          f"band={s['band']} y={y} rows={rows} y1={s['y1']}")
for px, s in G.DOC_SMALL.items():
    xl, xr = s["arch"][0], s["arch"][1]
    check(f"قوسُ ورقة {px}: الفكّان على أنصاف البكسل (سُمك 1)", xl % 1 == 0.5 and xr % 1 == 0.5, f"{xl},{xr}")

# 4) الرموز.
seen = {}
for name, code in G.SHORT16.items():
    if code:
        seen.setdefault(code, []).append(name)
dups = {c: ns for c, ns in seen.items() if len(ns) > 1}
check("رموزُ SHORT16 فريدة", not dups, str(dups))
check("رموزُ SHORT16 حرفان على الأكثر", all(len(c) <= 2 for c in G.SHORT16.values()),
      str({n: c for n, c in G.SHORT16.items() if len(c) > 2}))
for fname, font, nrows in (("GLYPHS", G.GLYPHS, 5), ("GLYPHS7", G.GLYPHS7, 7)):
    for ch, rows in font.items():
        rs = rows.split("|")
        check(f"{fname} {ch!r}: {nrows} صفوفٍ متساوية العرض من # و.",
              len(rs) == nrows and len({len(r) for r in rs}) == 1 and set(rows) <= set("#.|"), rows)
    for (a, ra), (b, rb) in itertools.combinations(font.items(), 2):
        if len(ra) == len(rb):
            diff = sum(x != y for x, y in zip(ra, rb))
            check(f"{fname}: «{a}» و«{b}» متمايزان (≥2 بكسل)", diff >= 2, f"{diff}")
    # أزواجٌ قرأتها المراجعةُ البصريّة خطأً (‏JAVA «JAUA»، وCM «CH»): تمايزٌ أوسع من الحدّ العامّ —
    # أو عرضٌ مختلف، وهو تمايزٌ بذاته.
    for a, b in (("U", "V"), ("M", "H"), ("M", "N"), ("W", "H"), ("K", "X"), ("C", "L"), ("O", "U")):
        ra, rb = font[a], font[b]
        diff = sum(x != y for x, y in zip(ra, rb)) if len(ra) == len(rb) else 99
        check(f"{fname}: «{a}» و«{b}» متمايزان جيّدًا (≥4 بكسل أو عرضٌ مختلف)", diff >= 4, f"{diff}")

# 5) الألوان.


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _lum(rgb):
    r, g, b = (_lin(v) for v in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


WHITE, TASK_LIGHT, TASK_DARK = (255, 255, 255), (0xF3, 0xF3, 0xF3), (0x20, 0x20, 0x20)
for fam, (rgb, _names) in G.FAMILIES.items():
    check(f"عائلة {fam}: النصّ الأبيض ≥4.5:1", contrast(rgb, WHITE) >= 4.5, f"{contrast(rgb, WHITE):.2f}")
for nm, rgb in (("فيروز الجسر", G.BRIDGE_TEAL), ("ذهبيّ الجسر", G.BRIDGE_GOLD)):
    for bgn, bg in (("الأبيض", WHITE), ("الشريط الفاتح", TASK_LIGHT), ("الشريط الداكن", TASK_DARK)):
        check(f"{nm} على {bgn} ≥3:1", contrast(rgb, bg) >= 3.0, f"{contrast(rgb, bg):.2f}")

# محاكاةُ عمى الألوان (Machado et al. 2009، شدّة 1.0) في الفضاء الخطّيّ، ثمّ ΔE76 في Lab.
MACHADO = {
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216),
               (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413),
               (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602),
               (0.004733, 0.691367, 0.303900)),
}
CVD_MIN = {"normal": 25.0, "protan": 12.0, "deutan": 12.0, "tritan": 12.0}


def _lab(lin):
    r, g, b = lin
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def _sim(rgb, m):
    v = [_lin(c) for c in rgb]
    if m is None:
        return v
    return [max(0.0, min(1.0, sum(m[i][j] * v[j] for j in range(3)))) for i in range(3)]


def _worst_de(palette, mode):
    labs = {f: _lab(_sim(c, MACHADO.get(mode))) for f, c in palette.items()}
    return min((sum((p - q) ** 2 for p, q in zip(labs[a], labs[b])) ** 0.5, a, b)
               for a, b in itertools.combinations(labs, 2))


bands = {fam: rgb for fam, (rgb, names) in G.FAMILIES.items() if any(G.FILETYPES[n] for n in names)}
for mode, need in CVD_MIN.items():
    worst = _worst_de(bands, mode)
    check(f"ألوانُ العائلات متمايزة ({mode}): أدنى ΔE ≥{need:g}", worst[0] >= need,
          f"{worst[0]:.1f} بين {worst[1]} و{worst[2]}")
# اختبارٌ ذاتيّ للعتبة: اللوحةُ السابقة (برتقاليٌّ ‎#C2410C‎ وكهرمانيٌّ ‎#A15C07‎ يتطابقان عند ضعف
# الأخضر) يجب أن تسقط تحتها — وإلّا فالعتبةُ أضعفُ من أن تمسك العطبَ الذي وُضعت له.
_old = dict(bands, script=(0xA1, 0x5C, 0x07), style=(0x7E, 0x22, 0xCE), compiled=(0x1D, 0x4E, 0xD8))
check("الاختبار الذاتيّ: لوحةُ العائلات السابقة تسقط تحت عتبة deutan",
      _worst_de(_old, "deutan")[0] < CVD_MIN["deutan"], f"{_worst_de(_old, 'deutan')[0]:.1f}")

# 5ب) بلاطةُ قائمة ابدأ: البلاطتان شفّافتان في نحو 80% منهما، فأرضيّةُ VisualElementsManifest.xml تحت القوس.
# علامةُ القوس عليها ‎≥3:1‎ (عنصرٌ غيرُ نصّيّ) **في كلّ بكسلٍ معتم** — حوافُّها تُرى، وREADME يَعِد بذلك.
# (‏get_flattened_data لا getdata: تلك تُزال في Pillow 14.)
import re as _re  # noqa: E402
_tile_xml = open(os.path.join(BRAND, "windows", "VisualElementsManifest.xml"), encoding="utf-8").read()
_m = _re.search(r'BackgroundColor="#([0-9A-Fa-f]{6})"', _tile_xml)
check("البلاطة: أرضيّتُها لونٌ سداسيّ", bool(_m), "BackgroundColor")
if _m:
    _bg = tuple(int(_m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    def _opaque(png):
        im = Image.open(os.path.join(BRAND, "windows", png)).convert("RGBA")
        return [p for p in im.get_flattened_data() if p[3] >= 200]
    for _png in ("mihrab_150x150.png", "mihrab_70x70.png"):
        _px = _opaque(_png)
        _min = min((contrast(p[:3], _bg) for p in _px), default=0)
        check(f"البلاطة {_png}: القوسُ على أرضيّتها ‎≥3:1‎ في كلّ بكسلٍ معتم", bool(_px) and _min >= 3.0, f"{_min:.2f}")
    # اختبارٌ ذاتيّ: رماديُّ VSCodium يسقط تحت العتبة، ولونُ القوس نفسُه (‏#127C6E) يسقط.
    _px150 = _opaque("mihrab_150x150.png")
    for _nm, _bad in (("رماديّ VSCodium", (0x2D, 0x2D, 0x30)), ("فيروز القوس", (0x12, 0x7C, 0x6E))):
        _c = min(contrast(p[:3], _bad) for p in _px150)
        check(f"الاختبار الذاتيّ: أرضيّةُ {_nm} تسقط تحت عتبة البلاطة", _c < 3.0, f"{_c:.2f}")

# 6) ‏PWA.
check("PWA: العلامة ≤ 0.8 من الضلع (منطقة الأمان القناعيّة)", 0 < G.PWA_MARK_FRACTION <= 0.8,
      str(G.PWA_MARK_FRACTION))

# 1) الأصول الملتزَمة = ناتج المولِّد.
# المرجعُ إطاراتُ build_frames **في الذاكرة** لا ناتجُ كاتب ICO مفكوكًا: مقارنةُ الكاتب بنفسه
# تُمرّر عطبَه (صفوفٌ مقلوبة، BGRA مبدَّل، قناعٌ معكوس) متى أُعيد التوليد بعده.
for name in G.FILETYPES:
    for px in G.DOC_SMALL:
        if G.FILETYPES[name] or px == 16 and G.SHORT16[name]:
            check(f"‏{name}: رمزٌ يتّسع في إطار {px}", G.label_for(name, px) is not None)

font_problems = [p for p in (G._font_problem(n) for n in G.REQUIRED_FONTS) if p]
fonts = not font_problems
if font_problems and REQUIRE_FONTS:
    fails.append("؛ ".join(font_problems) + " — والخطُّ مشروطٌ هنا (ويندوز افتراضًا، أو MIHRAB_REQUIRE_FONTS=1): "
                 "بدونه لا يُقارَن رمزُ الإطارات من 48 فصاعدًا. لا تعمل على الأيقونات؟ "
                 "MIHRAB_REQUIRE_FONTS=0 tests/run.sh · تعيد توليدها؟ انظر «البيئة» في assets/branding/README.md")


def _decode(data, rel=""):
    """{المقاس: RGBA} من بايتات ICO/ICNS/PNG/BMP. ‏‎.icns‎ أيقونات الأنواع (‏filetypes/) كتلُها حتّى 256
    (‏BRANDING_ICNS_DOC_TYPES)، وأيقونةُ التطبيق كلُّ BRANDING_ICNS_TYPES."""
    if data[:4] == b"icns":
        return _decode_icns(data, B.BRANDING_ICNS_DOC_TYPES if rel.startswith("filetypes/") else None)
    im = Image.open(io.BytesIO(data))
    if im.format == "ICO":
        return {s[0]: im.ico.getimage(s).convert("RGBA") for s in sorted(im.ico.sizes())}
    return {im.size[0] if im.size[0] == im.size[1] else im.size: im.convert("RGBA")}


def _decode_icns(data, types=None):
    """{المقاس: RGBA} من كتل PNG في ‎.icns‎ بقراءةٍ صريحة (لا IcnsImagePlugin: يختار كتلةً واحدةً للمقاس).
    كتلتا المقاس الواحد (‏ic08/ic13، ‏ic09/ic14) متطابقتان وإلّا فالملفُّ لا يُفكّ؛ والأنواعُ ومقاساتُها من
    BRANDING_ICNS_TYPES في المانيفست (مواصفةُ Apple) لا من المولِّد، فخطأُ جدوله لا يمرّ بقراءته نفسه."""
    import struct
    if struct.unpack(">I", data[4:8])[0] != len(data):
        raise ValueError("طولُ ‎.icns‎ في ترويسته لا يطابق الملفّ")
    want = dict(types or B.BRANDING_ICNS_TYPES)
    out, seen, i = {}, [], 8
    while i < len(data):
        typ, n = data[i:i + 4].decode("latin1"), struct.unpack(">I", data[i + 4:i + 8])[0]
        if n < 8 or i + n > len(data):
            raise ValueError(f"كتلةُ {typ} خارج حدود الملفّ (مبتور؟)")
        if typ not in want:
            raise ValueError(f"كتلةٌ غيرُ متوقَّعة {typ}")
        im = Image.open(io.BytesIO(data[i + 8:i + n])).convert("RGBA")
        if im.size != (want[typ], want[typ]):
            raise ValueError(f"كتلةُ {typ} بمقاس {im.size} والمطلوب {want[typ]}")
        if want[typ] in out and out[want[typ]].tobytes() != im.tobytes():
            raise ValueError(f"كتلتا المقاس {want[typ]} تختلفان")
        out[want[typ]] = im
        seen.append(typ)
        i += n
    if sorted(seen) != sorted(want):
        raise ValueError(f"الكتل {sorted(seen)} والمطلوب {sorted(want)}")
    return out


def _key(rel, size):
    return size[0] if isinstance(size, tuple) and size[0] == size[1] else size


def _on_white_line(exp, com, tol=3):
    """هل البكسلُ الملتزَم خليطٌ بين لون المرجع (الشريط بلا رمز) والأبيض؟ — حبرُ الرمز المنعَّم."""
    if exp[3] != com[3]:
        return False
    # نسبةُ المزج من القناة الأوسع مدًى إلى الأبيض (الأدقّ)، ثمّ يُتوقَّع منها كلُّ قناة بفرقٍ مطلق.
    # نسبةٌ لكلّ قناةٍ على حدة تنفجر في قناةٍ قريبةٍ من 255 (الأزرق في ‎#9333EA‎: مداه 21).
    i = max(range(3), key=lambda j: 255 - exp[j])
    if 255 - exp[i] < 8:
        return all(abs(c - e) <= tol for e, c in zip(exp[:3], com[:3]))
    t = (com[i] - exp[i]) / (255 - exp[i])
    if not -0.02 <= t <= 1.02:
        return False
    return all(abs(e + t * (255 - e) - c) <= tol + 1 for e, c in zip(exp[:3], com[:3]))


def compare(rel, committed, expected, text_masked=False):
    """إخفاقاتُ مقارنة أصلٍ ملتزَم (بايتات) بمرجعه (إطاراتٌ في الذاكرة، أو نصّ XPM).
    ‏text_masked: المرجعُ بلا رمز (لا خطّ)، فيُقبل الفرقُ داخل الشريط إن كان خليطًا بين لونه
    والأبيض فقط — فيُمسَك لونُ الشريط والهندسةُ وكلُّ ما حول الرمز حتّى بلا خطّ."""
    if isinstance(expected, str):
        return [] if committed == expected.encode("ascii") else ["نصُّ XPM يختلف"]
    try:
        got = _decode(committed, rel)
    except Exception as e:                            # noqa: BLE001 — ملفٌّ لا يُفكّ إخفاقٌ لا انهيار
        return [f"لا يُفكّ: {e}"]
    want = {_key(rel, k): v.convert("RGBA") for k, v in expected.items()}
    if set(got) != set(want):
        return [f"الإطارات {sorted(got, key=str)} والمولِّد {sorted(want, key=str)}"]
    bad = []
    for k, w in want.items():
        g = got[k]
        if g.size != w.size:
            bad.append(f"{k}: مقاس {g.size}")
            continue
        masked = text_masked and not (isinstance(k, int) and k <= 32)
        if masked:
            bad += _masked_diff(k, g, w)              # ولو تطابقا: شريطٌ فارغٌ = لا رمز
        elif g.tobytes() != w.tobytes():
            bad.append(str(k))
    return [f"يختلف في {b}" for b in bad]


# منطقةُ حبر الرمز داخل شريط تصميم 256 (تُحجَّم مع الإطار). ما خارجها يُطابَق حرفيًّا حتّى بلا خطّ:
# صفوفُ الشريط الأولى، وعُشرُه الأيسر والأيمن — فلا يمرّ شريطٌ مبيَّضٌ أو مفتَّحٌ كلُّه. وحبرُ أعرض
# رمزٍ مرسوم (‏BOWER) يقع داخلها بهامش.
INK_BOX = (40 + 18, G.DOC_BAND_TOP + 8, 216 - 18, 248 - 4)
# نسبةُ ما يغيّره حبرُ الرمز من مساحة المنطقة، مقيسةً في الأصول الحاليّة: من ‎0.095‎ (‏«C» وحده عند
# 256) إلى ‎0.53‎ (‏HBS عند 48: التصغير يمزج الحبر بكلّ بكسلٍ تحته تقريبًا). الحدّان بهامشٍ عنهما:
# الأعلى يمسك منطقةً مبيَّضةً أو مفتَّحةً كلَّها، والأدنى يمسك أيقونةً **بلا رمز** — وهي بالضبط ما
# يُنتجه المولِّدُ بلا خطٍّ لو انكسر مرشِّحُه في main، والمرجعُ المقنَّع نفسُه شريطٌ فارغ فلا يفرّقهما.
INK_MAX_SHARE = 0.60
INK_MIN_SHARE = 0.04


def _masked_diff(k, g, w):
    """فروقُ إطارٍ مقنَّع: كلُّ فرقٍ داخل منطقة الحبر وخليطٌ بين لون المرجع والأبيض، ولا يتجاوز عددُها
    حصّةَ الحبر. ‏[] إن قُبل."""
    sc = g.size[0] / 256
    x0, y0, x1, y1 = (round(v * sc) for v in INK_BOX)
    gp, wp = g.load(), w.load()
    n = 0
    for y in range(g.size[1]):
        for x in range(g.size[0]):
            if gp[x, y] == wp[x, y]:
                continue
            inside = x0 <= x < x1 and y0 <= y < y1
            if not inside:
                return [f"{k}: ({x},{y}) {gp[x, y]} والمرجع {wp[x, y]} (خارج منطقة الحبر)"]
            if not _on_white_line(wp[x, y], gp[x, y]):
                return [f"{k}: ({x},{y}) {gp[x, y]} والمرجع {wp[x, y]} (خارج حبر الرمز: ليس خليطًا بالأبيض)"]
            n += 1
    area = (x1 - x0) * (y1 - y0)
    if n > INK_MAX_SHARE * area:
        return [f"{k}: {n} بكسلًا مختلفًا داخل الشريط — أكثرُ من حبر رمز"]
    if n < INK_MIN_SHARE * area:
        return [f"{k}: {n} بكسلًا فقط تختلف عن الشريط الفارغ — لا رمزَ مرسومًا"]
    return []


# ‏ImageDraw لا ينعِّم: إطارٌ كبيرٌ من الرسم الأمّ دون تصغيرٍ كافٍ حوافُّه مسنّنة (‏3 مستويات ألفا) ويطابق
# المولِّدَ نفسَه، فلا تمسكه «= ناتج المولِّد». فيُقاس التنعيمُ في المرجع نفسه.
MIN_ALPHA_LEVELS = 32


def aliased(frames):
    """[(المقاس، مستوياتُ الألفا)] لكلّ إطارٍ شفّافٍ بـ512 فأكثر حوافُّه بلا تنعيم."""
    bad = []
    for k, im in sorted(frames.items(), key=lambda kv: str(kv[0])):
        if isinstance(k, int) and k >= 512:
            levels = {i for i, n in enumerate(im.convert("RGBA").getchannel("A").histogram()) if n}
            if 0 in levels and len(levels) < MIN_ALPHA_LEVELS:
                bad.append((k, len(levels)))
    return bad


def icns_invariants(icns, ico, png1024, png256):
    """ما يَعِد به ‎code.icns‎ بين الملفّات الملتزَمة نفسها (لا المولِّد): 16 و32 و64 = إطاراتُ ICO المُلمَّحة،
    و1024 = صورةُ لينكس، و512 = تصغيرُها، و256 = الشعارُ 256. ‏«= ناتج المولِّد» لا يمسك تراجعًا أُعيد بعده
    التوليد (تلميحٌ ضائع، أو 256 مكبَّرةٌ في الكتل الكبيرة)؛ هذه تمسكه."""
    bad = []
    for px in (16, 32, 64):
        if icns.get(px) is None or ico.get(px) is None or icns[px].tobytes() != ico[px].tobytes():
            bad.append(f"كتلةُ {px} ≠ إطار {px} من mihrab.ico (التلميح)")
    want = {1024: png1024, 512: png1024.resize((512, 512), Image.LANCZOS), 256: png256}
    for px, w in want.items():
        if icns.get(px) is None or icns[px].tobytes() != w.convert("RGBA").tobytes():
            bad.append(f"كتلةُ {px} ≠ " + ("mihrab-mark-color-1024.png" if px == 1024 else
                                            "تصغيرُ mihrab-mark-color-1024.png" if px == 512 else
                                            "mihrab-mark-color-256.png"))
    return bad


def bytes_problem(committed, data):
    """مطابقةُ البايتات (مع الخطّ فقط): البكسلات متطابقةٌ والترميزُ مختلف ⇒ كاتبٌ عُدِّل بلا إعادة توليد."""
    return None if committed == data else "البكسلات متطابقة والترميزُ يختلف — أُعيد التوليد بعد تعديل الكاتب؟"


# اختبارٌ ذاتيّ: الحارسُ يُحمِّر فعلًا على عطبٍ ببكسلٍ واحد في كلّ صيغة، وفي كلّ إطارٍ من ICO لا
# أكبرِها وحده، وعلى لونِ شريطٍ خاطئٍ في الوضع بلا خطّ. حارسٌ لا يُختبَر يُضعَف بصمت.
try:
    _icns_fr = {px: _color.resize((px, px), G.Image.LANCZOS)
                for px in sorted({p for _t, p in B.BRANDING_ICNS_TYPES})}
    _st = {"windows/mihrab.ico": G._appicon_frames(_color),
           "web/mihrab-pwa-192.png": {192: G._pwa(G._render("dark"), 192)},
           "windows/installer/inno-small-100.bmp": {(55, 55): G._inno_small((55, 55))}}

    def _poke(im):
        im = im.convert("RGBA")
        x, y = im.size[0] // 2, im.size[1] // 2
        r, g_, b, a = im.getpixel((x, y))
        im.putpixel((x, y), ((r + 77) % 256, g_, b, a))
        return im

    for px in G.SIZES:
        fr = dict(_st["windows/mihrab.ico"])
        fr[px] = _poke(fr[px])
        check(f"الاختبار الذاتيّ: بكسلٌ في إطار {px} من ICO يُمسَك",
              bool(compare("windows/mihrab.ico", G._ico_bytes(fr), _st["windows/mihrab.ico"])))
    # ‏icns: بكسلٌ في كلّ مقاس يُمسَك، وكتلةٌ ناقصة، وكتلتا مقاسٍ واحدٍ مختلفتان، وكتلةٌ بمقاسٍ لا يطابق نوعَها،
    # وكتلةٌ غريبة، وترويسةٌ بطولٍ خاطئ، وملفٌّ مبتور.
    # (‏_dup أوّلُ نوعٍ يشارك نوعًا آخر مقاسَه.)
    for px in sorted(_icns_fr):
        fr = dict(_icns_fr)
        fr[px] = _poke(fr[px])
        check(f"الاختبار الذاتيّ: بكسلٌ في إطار {px} من ICNS يُمسَك",
              bool(compare("logo/mihrab.icns", G._icns_bytes(fr), _icns_fr)))
    check("الاختبار الذاتيّ: إطارٌ من الرسم الأمّ بلا تصغير يُمسَك مسنَّنًا", bool(aliased({1024: _color})))
    check("الاختبار الذاتيّ: الإطارُ المصغَّر من الرسم عالي التنعيم يمرّ",
          not aliased({512: G._render("color", G.HI_SS).resize((512, 512), G.Image.LANCZOS)}))
    _ref = G.build_frames(text=False)
    _ri, _rc = _ref["logo/mihrab.icns"], _ref["windows/mihrab.ico"]
    _r1, _r2 = _ref["logo/mihrab-mark-color-1024.png"][1024], _ref["logo/mihrab-mark-color-256.png"][256]
    check("الاختبار الذاتيّ: ثوابتُ ICNS تمرّ على ناتج المولِّد", not icns_invariants(_ri, _rc, _r1, _r2),
          "؛ ".join(icns_invariants(_ri, _rc, _r1, _r2)))
    check("الاختبار الذاتيّ: كتلةُ 32 بلا تلميح تُمسَك",
          "كتلةُ 32" in " ".join(icns_invariants({**_ri, 32: _color.resize((32, 32), G.Image.LANCZOS)},
                                                  _rc, _r1, _r2)))
    _up = _r2.resize((1024, 1024), G.Image.LANCZOS)
    check("الاختبار الذاتيّ: كتلٌ كبيرةٌ من 256 مكبَّرة تُمسَك",
          "كتلةُ 1024" in " ".join(icns_invariants({**_ri, 1024: _up, 512: _up.resize((512, 512))},
                                                    _rc, _r1, _r2)))
    check("الاختبار الذاتيّ: ICNS السليمُ يمرّ", not compare("logo/mihrab.icns", G._icns_bytes(_icns_fr), _icns_fr))
    _good_icns = G._icns_bytes(_icns_fr)
    _n1 = int.from_bytes(_good_icns[12:16], "big")              # الكتلةُ الأولى تُحذف
    _short = b"icns" + (len(_good_icns) - _n1).to_bytes(4, "big") + _good_icns[8 + _n1:]
    check("الاختبار الذاتيّ: ICNS بكتلةٍ ناقصة يُمسَك", bool(compare("logo/mihrab.icns", _short, _icns_fr)))

    def _icns_raw(blocks):
        body = b"".join(t.encode("ascii") + (len(p) + 8).to_bytes(4, "big") + p for t, p in blocks)
        return b"icns" + (len(body) + 8).to_bytes(4, "big") + body

    def _blocks(swap=None):
        """كتلُ الملفّ السليم، مع استبدال PNG كتلةٍ واحدة: swap = (النوع، الصورة)."""
        return [(t, G._png_bytes(swap[1] if swap and swap[0] == t else _icns_fr[p], optimize=True))
                for t, p in B.BRANDING_ICNS_TYPES]

    check("الاختبار الذاتيّ: ICNS المبنيُّ يدويًّا يمرّ (أساسُ الحالات التالية)",
          not compare("logo/mihrab.icns", _icns_raw(_blocks()), _icns_fr))
    _dup = next(t for t, p in B.BRANDING_ICNS_TYPES if [q for _u, q in B.BRANDING_ICNS_TYPES].count(p) == 2)
    _dpx = dict(B.BRANDING_ICNS_TYPES)[_dup]
    check(f"الاختبار الذاتيّ: ICNS بكتلتَي مقاس {_dpx} مختلفتين يُمسَك",
          "تختلفان" in " ".join(compare("logo/mihrab.icns", _icns_raw(_blocks((_dup, _poke(_icns_fr[_dpx])))),
                                         _icns_fr)))
    check("الاختبار الذاتيّ: ICNS بكتلةٍ بمقاسٍ لا يطابق نوعَها يُمسَك",
          "والمطلوب" in " ".join(compare("logo/mihrab.icns", _icns_raw(_blocks(("ic13", _icns_fr[512]))),
                                         _icns_fr)))
    check("الاختبار الذاتيّ: ICNS بكتلةٍ غريبة يُمسَك",
          "غيرُ متوقَّعة" in " ".join(compare("logo/mihrab.icns",
                                              _icns_raw(_blocks() + [("TOC ", G._png_bytes(_icns_fr[32]))]),
                                              _icns_fr)))
    _raw = _icns_raw(_blocks())
    check("الاختبار الذاتيّ: ICNS بطولٍ خاطئ في ترويسته يُمسَك",
          "ترويسته" in " ".join(compare("logo/mihrab.icns",
                                        _raw[:4] + (len(_raw) + 1).to_bytes(4, "big") + _raw[8:], _icns_fr)))
    _cut = _raw[:-50]
    check("الاختبار الذاتيّ: ICNS مبتورُ الآخر يُمسَك",
          bool(compare("logo/mihrab.icns", _cut[:4] + len(_cut).to_bytes(4, "big") + _cut[8:], _icns_fr)))
    png = G._png_bytes(_poke(_st["web/mihrab-pwa-192.png"][192]))
    check("الاختبار الذاتيّ: بكسلٌ في PNG يُمسَك", bool(compare("web/mihrab-pwa-192.png", png,
                                                                     _st["web/mihrab-pwa-192.png"])))
    bmp = G._bmp_bytes(_poke(_st["windows/installer/inno-small-100.bmp"][(55, 55)]), (55, 55))
    check("الاختبار الذاتيّ: بكسلٌ في BMP يُمسَك", bool(compare("windows/installer/inno-small-100.bmp", bmp,
                                                                     _st["windows/installer/inno-small-100.bmp"])))
    xpm = G._xpm(_color)
    check("الاختبار الذاتيّ: محرفٌ في XPM يُمسَك",
          bool(compare("linux/mihrab.xpm", xpm.replace('"   c None"', '"   c #000000"').encode("ascii"), xpm)))
    plain = G._doc_frames("rust", _color, text=False)
    wrong = {k: v.copy() for k, v in plain.items()}
    w256 = wrong[256]
    for y in range(G.DOC_BAND_TOP + 4, G.DOC_BAND_TOP + 8):
        for x in range(60, 70):
            w256.putpixel((x, y), (0x15, 0x80, 0x3D, 255))
    check("الاختبار الذاتيّ: لونُ شريطٍ خاطئ يُمسَك بلا خطّ",
          bool(compare("filetypes/rust.png", G._png_bytes(w256), {256: plain[256]}, text_masked=True)))

    def _band_mix(im, t):
        """الشريطُ كلُّه ممزوجًا بالأبيض بنسبة t (‏1 = أبيض تامّ) — يبقى «خليطًا بين لونه والأبيض»."""
        im = im.copy()
        px = im.load()
        for y in range(G.DOC_BAND_TOP, 248):
            for x in range(40, 216):
                r, g_, b, a = px[x, y]
                px[x, y] = (round(r + t * (255 - r)), round(g_ + t * (255 - g_)), round(b + t * (255 - b)), a)
        return im

    # ولونٌ غريبٌ **داخل** منطقة الحبر (لا يُمسَك بمطابقة الحواشي): لا يُقبل إلّا خليطُ الشريط والأبيض.

    # كلُّ آليّةٍ بمعزل: الحواشي وحدها (والعددُ تحت السقف)، ومنطقةُ الحبر وحدها (والحواشي حرفيّة)،
    # والشريطُ الفارغ (بلا رمز). اختبارٌ يلمس آليّتين معًا يُخفي تعطيلَ إحداهما.
    sc = 1.0
    bx0, by0, bx1, by1 = INK_BOX

    def _paint(im, rects, rgb=(255, 255, 255)):
        im = im.copy()
        for (ax, ay, bx, by) in rects:
            for y in range(ay, by):
                for x in range(ax, bx):
                    im.putpixel((x, y), (*rgb, 255))
        return im

    with_ink = _paint(plain[256], [(100, 200, 118, 222)])       # «حبرٌ» صناعيٌّ ≈ رمزٌ صغير داخل المنطقة
    margins_only = _paint(with_ink, [(40, G.DOC_BAND_TOP, bx0, 248)])
    check("الاختبار الذاتيّ: حاشيةُ الشريط وحدها مبيَّضة تُمسَك بلا خطّ",
          bool(_masked_diff(256, margins_only, plain[256])))
    ink_only = _paint(plain[256], [(bx0, by0, bx1, by1)])
    check("الاختبار الذاتيّ: منطقةُ الحبر كلُّها مبيَّضة (والحواشي سليمة) تُمسَك بلا خطّ",
          bool(_masked_diff(256, ink_only, plain[256])))
    check("الاختبار الذاتيّ: شريطٌ بلا رمز يُمسَك بلا خطّ", bool(_masked_diff(256, plain[256], plain[256])))
    # ‏…وعبر compare حين يطابق الملتزَمُ المرجعَ حرفيًّا: الشريطُ الفارغ لا يُعفى لأنّه «مطابق».
    check("الاختبار الذاتيّ: ملتزَمٌ بلا رمز (= المرجع المقنَّع) يُمسَك عبر compare",
          bool(compare("filetypes/rust.png", G._png_bytes(plain[256]), {256: plain[256]}, text_masked=True)))
    # لونٌ غريبٌ **داخل** منطقة الحبر، فوق إطارٍ فيه حبرٌ صحيح (وإلّا أمسكه «لا رمز» لا هذا الفحص):
    # لا يُقبل إلّا خليطُ الشريط والأبيض — والسببُ المطلوب «ليس خليطًا»، لا «لا رمز».
    odd = _paint(with_ink, [(130, 200, 142, 206)], rgb=(0x15, 0x80, 0x3D))
    why = _masked_diff(256, odd, plain[256])
    check("الاختبار الذاتيّ: لونٌ غريبٌ داخل منطقة الحبر يُمسَك لأنّه ليس خليطًا",
          bool(why) and "خارج حبر الرمز" in why[0], str(why[:1]))
    # والسقف: 60% من منطقة الحبر بيضاء (فوق المقيس 0.53) تُرفض لأنّها أكثرُ من حبر رمز.
    w60 = _paint(plain[256], [(bx0, by0, bx0 + int((bx1 - bx0) * 0.62), by1)])
    why = _masked_diff(256, w60, plain[256])
    check("الاختبار الذاتيّ: 62% من منطقة الحبر بيضاء تُرفَض (فوق السقف)",
          bool(why) and "أكثرُ من حبر رمز" in why[0], str(why[:1]))
    check("الاختبار الذاتيّ: حبرُ رمزٍ صغير يُقبَل بلا خطّ", not _masked_diff(256, with_ink, plain[256]))
    _png = G._png_bytes(plain[256])
    check("الاختبار الذاتيّ: ترميزٌ مختلفٌ للبكسلات نفسها يُمسَك بمطابقة البايتات",
          bytes_problem(G._png_bytes(plain[256], optimize=True), _png) is not None
          and bytes_problem(_png, _png) is None)

    for t, what in ((1.0, "مبيَّض"), (0.35, "مفتَّح 35%")):
        check(f"الاختبار الذاتيّ: شريطٌ {what} يُمسَك بلا خطّ",
              bool(compare("filetypes/rust.png", G._png_bytes(_band_mix(plain[256], t)), {256: plain[256]},
                           text_masked=True)))
except (Exception, SystemExit) as e:                  # noqa: BLE001
    fails.append(f"الاختبار الذاتيّ انهار: {type(e).__name__}: {e}")

try:
    reference = G.build_frames(text=fonts)
except (Exception, SystemExit) as e:                  # noqa: BLE001 — انهيار المولِّد إخفاقٌ معنون
    fails.append(f"المولِّد انهار: {type(e).__name__}: {e}")
    finish()

labeled = {rel for rel in reference
           if rel.startswith("filetypes/") and G.FILETYPES[rel.split("/")[1].rsplit(".", 1)[0]]}
for rel, expected in sorted(reference.items()):
    path = os.path.join(BRAND, *rel.split("/"))
    if not os.path.isfile(path):
        check(f"{rel}: ملتزَم", False, "يولّده المولِّد ولا ملفَّ في المستودع")
        continue
    with open(path, "rb") as fh:
        committed = fh.read()
    problems = compare(rel, committed, expected, text_masked=(not fonts and rel in labeled))
    check(f"{rel} = ناتج المولِّد", not problems, "؛ ".join(problems[:3]))
    if not isinstance(expected, str):
        rough = aliased(expected)
        check(f"{rel}: حوافُّ ما فوق 512 منعَّمة (‏≥{MIN_ALPHA_LEVELS} مستوى ألفا)", not rough,
              f"{rough} — من الرسم الأمّ بلا تصغير؟ ارسمه بـHI_SS في gen_ico.py")
if fonts:
    # ومع الخطّ تُطابَق البايتاتُ أيضًا: تعديلُ كاتب ICO أو ضغطِ PNG دون إعادة التوليد يُبقي البكسلات
    # متطابقةً ويغيّر ما يُشحن. (بلا الخطّ لا: الضغطُ قد يختلف بين المنصّات، والبكسلاتُ هي العقد.)
    encoded = G.encode_all(reference)
    for rel, data in sorted(encoded.items()):
        path = os.path.join(BRAND, *rel.split("/"))
        if os.path.isfile(path):
            with open(path, "rb") as fh:
                prob = bytes_problem(fh.read(), data)
            check(f"{rel} = ناتج المولِّد بايتًا ببايت", prob is None, prob or "")
else:
    print(f"  ⏭️  {'؛ '.join(font_problems)} — قُورنت {len(labeled)} أيقونةَ نوعٍ ذاتِ رمز بلا رمز "
          f"48 فصاعدًا (إطاراتُ ≤32 كاملةً، ولونُ الشريط وما حوله)؛ "
          + ("والخطُّ مشروطٌ هنا، انظر الإخفاق أدناه" if REQUIRE_FONTS
             else "مشروطٌ على ويندوز افتراضًا، وبـMIHRAB_REQUIRE_FONTS=1 في غيره"))

# ثوابتُ ‎code.icns‎ بين الملفّات الملتزَمة (تصمد لإعادة التوليد).
try:
    def _committed(rel):
        with open(os.path.join(BRAND, *rel.split("/")), "rb") as fh:
            return _decode(fh.read())
    _inv = icns_invariants(_committed("logo/mihrab.icns"), _committed("windows/mihrab.ico"),
                           _committed("logo/mihrab-mark-color-1024.png")[1024],
                           _committed("logo/mihrab-mark-color-256.png")[256])
    check("logo/mihrab.icns: ‏16/32/64 = إطاراتُ ICO، و256/512/1024 = الشعارُ وصورةُ لينكس", not _inv,
          "؛ ".join(_inv) + " — تغيّر مصدرُ الكتل في gen_ico.py؟")
except (OSError, ValueError, KeyError) as e:
    check("logo/mihrab.icns: ثوابتُه تُقرأ", False, f"{type(e).__name__}: {e}")

# ولا ملفَّ في نطاق المولِّد خارج ناتجه (أصلٌ يتيم أو نوعٌ حُذف من الجداول).
committed_files = set()
for dirpath, _d, files in os.walk(BRAND):
    for fn in files:
        rel = os.path.relpath(os.path.join(dirpath, fn), BRAND).replace(os.sep, "/")
        if rel.startswith(G.OUTPUT_SCOPE) and rel.endswith(G.OUTPUT_SUFFIXES):
            committed_files.add(rel)
stray = sorted(committed_files - set(reference))
check("لا أصلَ نقطيًّا خارج ناتج المولِّد", not stray, ", ".join(stray[:6]))


# 8) ‏main نفسُه على نسخةٍ مؤقّتة: مساراه اللذان يكتبان ويحذفان على قرص المطوّر.
def _run_main(root):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, "-B", os.path.join(root, "gen_ico.py")], capture_output=True, env=env)


def _copy_brand():
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix="mihrab-gen-")
    root = os.path.join(tmp, "branding")
    shutil.copytree(BRAND, root, ignore=shutil.ignore_patterns("__pycache__"))
    return tmp, root


def _read(path):
    with open(path, "rb") as fh:
        return fh.read()


def _gen_changed():
    """هل في gen_ico.py تغييرٌ عن HEAD (مرحَّلٌ أو لا)؟ — None إن تعذّر السؤال."""
    try:
        r = subprocess.run(["git", "status", "--porcelain", "--", GEN], capture_output=True, cwd=ROOT)
    except OSError:
        return None
    return bool(r.stdout.strip()) if r.returncode == 0 else None


# القسم 8 يشغّل main كاملًا في نسخٍ مؤقّتة (نحو 25 ثانية): يجري حين يكون gen_ico.py معدَّلًا عن HEAD،
# أو بطلبٍ صريح (‏MIHRAB_TEST_GEN_MAIN=1، ويضبطه ci.yml). وفي CI **يُشترط** أن يجري: على checkout نظيف
# يكون المولِّد غيرَ معدَّل، فلو سقط الطلبُ الصريح لتخطّاه CI بسطرِ ⏭️ وخرج أخضر.
_want_main = os.environ.get("MIHRAB_TEST_GEN_MAIN", "").strip() == "1" or _gen_changed() is not False


def _test_main():
    import shutil
    # (أ) بلا الخطّ (بصمةٌ أخرى): يكتب ما لا يحتاجه، ولا يمسّ أيقونات الأنواع ذات الرموز، ولا اليتيم.
    tmp, root = _copy_brand()
    try:
        gp = os.path.join(root, "gen_ico.py")
        src = _read(gp).decode("utf-8")
        for digest in G.FONT_SHA256.values():
            src = src.replace(digest, "0" * 64)
        with open(gp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src)
        before = {r: _read(os.path.join(root, r)) for r in ("filetypes/python.png", "filetypes/python.ico")}
        with open(os.path.join(root, "filetypes", "zzz.png"), "wb") as fh:
            fh.write(b"orphan")
        # داخل git ومتعقَّبةً كلُّها: بلا الخطّ لا تُولَّد أيقوناتُ الأنواع ذاتُ الرموز، فلو بلغ main
        # حلقةَ الحذف لحذفها كلَّها (متعقَّبةٌ ولم تُولَّد). خارج git لا يحذف شيئًا أيًّا كان الشرط.
        if not shutil.which("git"):
            print("  ⏭️  git غائب: الحالة (أ) لا تختبر منعَ الحذف بلا خطّ (تختبر الكتابةَ والخروجَ وحدهما)")
        else:
            g = ["git", "-c", "core.autocrlf=false", "-C", root]
            subprocess.run(["git", "-C", root, "init", "-q"], check=True, capture_output=True)
            subprocess.run(g + ["add", "--", "."], check=True, capture_output=True)
        r = _run_main(root)
        check("main بلا خطّ: يخرج بـ3", r.returncode == 3, f"rc={r.returncode} {r.stderr.decode('utf-8', 'replace')[-160:]}")
        check("main بلا خطّ: لا يمسّ أيقونات الأنواع ذات الرموز (لا يحذفها ولا يغيّرها)",
              all(os.path.isfile(os.path.join(root, rel)) and _read(os.path.join(root, rel)) == data
                  for rel, data in before.items()))
        check("main بلا خطّ: لا يحذف شيئًا (ولا المتعقَّب في git)",
              os.path.isfile(os.path.join(root, "filetypes", "zzz.png"))
              and all(os.path.isfile(os.path.join(root, "filetypes", f"{n}.png")) for n in G.FILETYPES))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # (ب) مع الخطّ: يحذف اليتيمَ المتعقَّب في git، ويُبقي غيرَ المتعقَّب (عملٌ يدويٌّ لم يُلتزَم).
    if fonts and shutil.which("git"):
        tmp, root = _copy_brand()
        try:
            for name, data in (("old.png", b"tracked-orphan"), ("zzz.png", b"untracked-orphan")):
                with open(os.path.join(root, "filetypes", name), "wb") as fh:
                    fh.write(data)
            git = ["git", "-c", "core.autocrlf=false", "-C", root]
            subprocess.run(git[:3] + ["-C", root, "init", "-q"], check=True, capture_output=True)
            subprocess.run(git + ["add", "--", "."], check=True, capture_output=True)
            subprocess.run(git + ["rm", "-q", "--cached", "--", "filetypes/zzz.png"], check=True, capture_output=True)
            r = _run_main(root)
            check("main مع الخطّ: يخرج بـ0", r.returncode == 0, f"rc={r.returncode}")
            check("main: يحذف اليتيمَ المتعقَّب", not os.path.exists(os.path.join(root, "filetypes", "old.png")))
            check("main: يُبقي غيرَ المتعقَّب", os.path.isfile(os.path.join(root, "filetypes", "zzz.png")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    elif not fonts:
        print("  ⏭️  مسار الحذف في main يُختبَر مع الخطّ وحده (بلا الخطّ لا يحذف main شيئًا)")


if _want_main:
    try:
        _test_main()
    except (Exception, SystemExit) as e:              # noqa: BLE001
        fails.append(f"اختبار main انهار: {type(e).__name__}: {e}")
elif _IN_CI:
    fails.append("في CI يجب أن يجري اختبارُ main (القسم 8): اضبط MIHRAB_TEST_GEN_MAIN=1 في خطوة الحارس")
else:
    print("  ⏭️  اختبارُ main في نسخٍ مؤقّتة متخطًّى: gen_ico.py غيرُ معدَّل (‏MIHRAB_TEST_GEN_MAIN=1 يفرضه)")

finish()
