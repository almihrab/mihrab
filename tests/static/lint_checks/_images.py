# -*- coding: utf-8 -*-
"""قراءةٌ بنيويّةٌ للأصول النقطيّة بلا Pillow (‏ICO وICNS وPNG وXPM) [L0-7] [TST-04].

مساعدٌ بلا فحوص: تستورده مرايا `assets/branding/manifest.py` و`assets/branding/gen_ico.py`
و`build/patch_web_host.py`، فلا تقترن الوحداتُ في `--changed`. منقولٌ من نقطة الدخول كما هو.
"""
import os

from lint_checks._framework import B, _read


# ── قراءةُ الأصول النقطيّة بلا Pillow (من نقطة الدخول)
# ───────────── L0-7: أصول الهوية البصريّة (أيقونة التطبيق) ─────────────
# قراءةٌ بنيويّةٌ للأصول النقطيّة **بلا Pillow**: L0 يعمل في CI بلا اعتماديّات. ومطابقةُ البكسلات
# لناتج المولِّد في tests/brand/check_icons.py (يحتاج Pillow).
def _ico_frames(path):
    """[(المقاس، 'png'|'bmp')] من دليل ICO، بعد التحقّق من أنّ كلّ إطارٍ داخل حدود الملفّ
    (ملفٌّ مبتورٌ ترويستُه سليمة كان يمرّ بفحص «00 00 01 00 وأكبر من 2000 بايت»)."""
    import struct
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"\x00\x00\x01\x00", f"ترويسة ICO غير صالحة: {path}"
    n = struct.unpack("<H", data[4:6])[0]
    out = []
    name = os.path.basename(path)
    for i in range(n):
        e = data[6 + 16 * i:22 + 16 * i]
        w = e[0] or 256
        planes, dir_bpp, size, off = struct.unpack("<HHII", e[4:16])
        assert planes == 1 and dir_bpp == 32, f"{name}: دليلُ الإطار {w} يقول planes={planes} bpp={dir_bpp}"
        assert off + size <= len(data), f"{name}: إطار {w} خارج حدود الملفّ (مبتور؟)"
        blob = data[off:off + size]
        if blob[:8] == b"\x89PNG\r\n\x1a\n":
            out.append((w, "png"))
            continue
        hw, hh, bpp = struct.unpack("<iiH", blob[4:12] + blob[14:16])[:3] if len(blob) >= 16 else (0, 0, 0)
        assert hw == w and hh == 2 * w and bpp == 32, f"{name}: إطار {w} ليس BMP بعمق 32 (‏{hw}×{hh}@{bpp})"
        # الصورةُ ثمّ قناعُ AND (سطرٌ محشوٌّ إلى 4 بايتات لكلّ صفّ)، وبتُّ القناع 1 حيث الشفافيّةُ تامّة
        # فقط — قناعٌ غائبٌ أو معكوس يرسم الإطارَ مربّعًا أسود عند من يقرأ القناعَ لا الألفا.
        stride = ((w + 31) // 32) * 4
        assert size == 40 + w * w * 4 + stride * w, \
            f"{name}: إطار {w} بحجم {size} والمتوقَّع {40 + w * w * 4 + stride * w} (صورة + قناع AND)"
        pix, mask = blob[40:40 + w * w * 4], blob[40 + w * w * 4:]
        for y in range(w):
            for x in range(w):
                transparent = pix[(y * w + x) * 4 + 3] == 0
                bit = (mask[y * stride + x // 8] >> (7 - x % 8)) & 1
                assert bit == transparent, f"{name}: قناعُ AND في الإطار {w} لا يطابق الألفا عند ({x},{w - 1 - y})"
        out.append((w, "bmp"))
    return out


def _check_ico(path):
    """إطاراتُ ICO كلُّها بمقاساتها، وبصيغة المنبع: الـ256 بـPNG وما دونه BMP."""
    frames = _ico_frames(path)
    got = sorted(w for w, _f in frames)
    assert got == sorted(B.BRANDING_ICO_SIZES), \
        f"{os.path.basename(path)}: إطارات {got} والمتوقَّع {list(B.BRANDING_ICO_SIZES)}"
    for w, fmt in frames:
        assert fmt == ("png" if w == 256 else "bmp"), \
            f"{os.path.basename(path)}: إطار {w} بصيغة {fmt} (المنبع: 256 PNG وما دونه BMP)"


def _icns_blocks(data):
    """[(النوع، العرض، الارتفاع)] من كتل PNG في ‎.icns‎ — بلا Pillow (CI لا يثبّتها لـL0)."""
    import struct
    assert data[:4] == b"icns", "ليست ‎.icns‎ (لا توقيع icns)"
    assert struct.unpack(">I", data[4:8])[0] == len(data), "طولُ ‎.icns‎ في ترويسته لا يطابق الملفّ"
    out, i = [], 8
    while i < len(data):
        typ, n = data[i:i + 4].decode("latin1"), struct.unpack(">I", data[i + 4:i + 8])[0]
        assert n >= 8 and i + n <= len(data), f"كتلةُ {typ} خارج حدود الملفّ (مبتور؟)"
        png = data[i + 8:i + n]
        assert png[:8] == b"\x89PNG\r\n\x1a\n" and png[12:16] == b"IHDR", f"كتلةُ {typ} ليست PNG"
        out.append((typ,) + struct.unpack(">II", png[16:24]))
        i += n
    return out


def _icns_errors(data, types=None):
    """كتلُ ‎.icns‎ = ‏types (افتراضًا BRANDING_ICNS_TYPES): كلُّ نوعٍ مرّةً بمقاسه المربّع، ولا نوعَ غيرها."""
    import struct
    try:
        got = _icns_blocks(data)
    except (AssertionError, struct.error) as e:    # ‏struct.error: بقيّةٌ أقصر من ترويسة كتلة
        return [str(e) or type(e).__name__]
    want = dict(types or B.BRANDING_ICNS_TYPES)
    errs = [f"كتلةُ {t} بمقاس {w}×{h} والمطلوب {want[t]}×{want[t]}" for t, w, h in got
            if t in want and (w, h) != (want[t], want[t])]
    types = [t for t, _w, _h in got]
    if sorted(types) != sorted(want):
        errs.append(f"الكتل {sorted(types)} والمطلوب {sorted(want)} (BRANDING_ICNS_TYPES/DOC_TYPES)")
    return errs


def _png_size(path):
    import struct
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR", f"{path} ليست PNG"
    return struct.unpack(">II", head[16:24])


def _check_xpm(path):
    """بنيةُ XPM كاملة: الترويسة (عرض، ارتفاع، ألوان، رموز لكلّ بكسل)، وجدولُ ألوانٍ بعددها
    ورموزٍ فريدة، وصفوفٌ بعدد الارتفاع وطولُ كلٍّ منها العرضُ × الرموز، ولا رمزَ مجهول."""
    import re
    rows = re.findall(r'"([^"]*)"', _read(path))
    w, h, nc, cpp = map(int, rows[0].split())
    table = rows[1:1 + nc]
    assert len(table) == nc, f"{path}: جدول الألوان {len(table)} والترويسة تقول {nc}"
    codes = [r[:cpp] for r in table]
    assert len(set(codes)) == nc, f"{path}: رموز ألوانٍ مكرّرة"
    pix = rows[1 + nc:]
    assert len(pix) == h, f"{path}: {len(pix)} صفًّا والترويسة تقول {h}"
    known = set(codes)
    for y, r in enumerate(pix):
        assert len(r) == w * cpp, f"{path}: الصفّ {y} بطول {len(r)} والمتوقَّع {w * cpp}"
        assert {r[i:i + cpp] for i in range(0, len(r), cpp)} <= known, f"{path}: رمزٌ مجهول في الصفّ {y}"
    return w, h
