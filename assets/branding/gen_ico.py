#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مولِّد كلّ الأصول النقطيّة لهويّة محراب من هندسة الشعار «القوس الخالص».
    py -3 assets/branding/gen_ico.py

الشعارُ النقطيّ (الإطارات من 48 فصاعدًا، والبلاطات، وPWA، والمثبِّت) يُرسَم من مسار الـSVG
نفسِه (logo/mihrab-mark-*.svg) بإحداثيّاتٍ مطابقة. **أمّا ما دون 48 فمرسومٌ يدويًّا** من جداول
‏HINTED وDOC_SMALL وGLYPHS هنا، لا مشتقٌّ من الـSVG: تعديلُ الشعار وحده لا يكفي، فراجِع الجداول.

المخرجات (انظر README.md في هذا المجلّد للخريطة الكاملة ← وجهتها في VS Code):
    logo/       mihrab-mark-{color,dark}-256.png · mihrab-mark-color-1024.png · mihrab.icns
    windows/    mihrab.ico · mihrab_{150x150,70x70}.png · installer/inno-{big,small}-*.bmp
    linux/      mihrab.xpm
    web/        mihrab-pwa-{192,512}.png
    filetypes/  <نوع>.png و<نوع>.icns لكلّ نوع، و<نوع>.ico لما له اقترانٌ في ويندوز

**البيئة:** ‏Pillow ‏12.1.1 (‏PILLOW_REF؛ يعمل بـ≥10.1 لكنّ الأصول المرجعيّة به)، وخطّ ويندوز Segoe UI Bold (‏segoeuib.ttf) **بنسخته المسجّلة في
FONT_SHA256** لرموز الإطارات من 48 فصاعدًا. أمّا رموز 16 و24 و32 فبخطّين نقطيّين مرسومَين هنا
(GLYPHS وGLYPHS7) لا يحتاجان أيّ خطّ. يتوقّف المولِّد إن غاب الخطّ أو اختلفت نسخته، ولا يستبدل
به غيرَه: الاستبدالُ الصامت كان يُنتج أيقوناتٍ تتبدّل بتبدّل الجهاز. والحارس
tests/brand/check_icons.py يقارن الأصولَ الملتزَمة بناتج هذا المولِّد بكسلًا بكسلًا.
"""
import hashlib
import io
import math
import struct
import sys
from pathlib import Path

# فرض UTF-8 على المخرجات: كونسول ويندوز قد يكون cp125x فيفشل طبعُ ✓ والعربيّة. نفس كتلة
# بقيّة مرقِّعات المشروع. قبل استيراد Pillow عمدًا: رسالةُ غيابه عربيّة، وبدون هذا تخرج \uXXXX.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

PILLOW_MIN = (10, 1)
# الإصدارُ الذي وُلِّدت به الأصولُ الملتزَمة ويثبّته CI: إعادةُ التحجيم قد تختلف بين الإصدارات في
# بكسل، والحارسُ يقارن بكسلًا بكسلًا. أعِد التوليد بهذا الإصدار (‏pip install "Pillow==12.1.1").
PILLOW_REF = "12.1.1"
try:
    import PIL
    from PIL import Image, ImageDraw, ImageFont
    if tuple(int(p) for p in PIL.__version__.split(".")[:2]) < PILLOW_MIN:
        raise ImportError(PIL.__version__)
except ImportError:
    sys.stderr.write(
        "gen_ico.py يحتاج Pillow ‏≥ 10.1 (pip install \"Pillow>=10.1\"). الأصول المولَّدة ملتزَمة في\n"
        "المستودع؛ لا يلزم تشغيل هذا إلّا عند تغيير هندسة الشعار.\n"
    )
    raise SystemExit(2)

# ── مصدر الحقيقة الهندسيّ: نسخ حرفيّ لبيانات مسار mihrab-mark-*.svg (فضاء 100×128) ──
# كلّ قوس = قطعتا قوس SVG «A r r 0 0 1» بنفس نقاط النهاية ونصف القطر والقمّة، فالشعارُ النقطيّ
# بمقاساته الكبيرة يطابق الشعار المتّجه (مصدر حقيقة واحد، لا مقاربة متساوية الأضلاع).
PAD_X = 14                      # حشو أفقيّ يجعل اللوحة مربّعة 128×128
SS = 8                          # عامل التنعيم الفائق (supersampling)
# ‏ImageDraw لا ينعِّم: الرسمُ الأمّ (128×SS = 1024) حوافُّه مسنّنة، والتصغيرُ مصدرُ التنعيم كلِّه. فما يُشحن
# بـ512 فأكثر (لينكس 1024، وكتلُ ‎.icns‎ الكبيرة) يُرسم بـHI_SS (‏4096) ويُصغَّر — لا الأمُّ كما هو.
HI_SS = 32
OUTER = dict(xl=22, xr=78, ys=58, yb=116, apex=(50, 8), r=56, w=6.5)
INNER = dict(xl=35, xr=65, ys=74, yb=116, apex=(50, 50), r=28, w=4.0)
CURSOR = dict(x=47, y=82, w=6, h=30, r=3)
SIZES = [16, 24, 32, 48, 64, 128, 256]

# ألوان النسختين (فاتحة/داكنة) — تطابق SVG
THEMES = {
    "color": dict(stroke=(0x12, 0x7C, 0x6E), inner_a=0.38, cursor=(0xC7, 0x9A, 0x3E)),
    "dark":  dict(stroke=(0x31, 0xA7, 0x96), inner_a=0.42, cursor=(0xE3, 0xBE, 0x68)),
}

# «فيروزُ الجسر» لأيقونة التطبيق حتّى 64 بكسل: تباينٌ ≥3:1 على الأبيض وعلى شريطَي المهامّ الفاتح
# (‏#F3F3F3) والداكن (‏#202020) معًا (WCAG 1.4.11) — يحرسه check_icons. الفيروز الأصليّ يهبط إلى
# ‏3.2:1 على الداكن، والذهبيّ إلى 2.6:1 على الأبيض. وهو **زوجُ mihrab-appicon.svg نفسُه** (أيقونة رأس
# النافذة)، فأيقونتا الرأس وشريط المهامّ المعروضتان معًا بلونٍ واحد. (كان ذهبيُّه ‎#B8892F‎ فهبط إلى
# ‏2.84:1 على الشريط الفاتح.) والقوسُ الداخليّ لونٌ معتم: بشفافيّة ‎0.38‎ يكاد يختفي على الداكن.
BRIDGE_TEAL, BRIDGE_GOLD = (0x1E, 0x8A, 0x79), (0xA8, 0x7A, 0x22)
BRIDGE_INNER = (0x4F, 0xA8, 0x9A)
BRIDGE = dict(stroke=BRIDGE_TEAL, inner_a=1.0, inner=BRIDGE_INNER, cursor=BRIDGE_GOLD)


def _svg_arc(p1, p2, r, steps=48, fa=0, fs=1):
    """عيّنات قوسٍ دائريّ بدلالة نقطتَي النهاية ونصف القطر — دلالة SVG «A r r 0 fa fs»
    (تحويل endpoint→center حسب مواصفة W3C). يطابق ما يرسمه المتصفّح للـSVG تمامًا."""
    x1, y1 = p1
    x2, y2 = p2
    rx = ry = float(r)
    x1p, y1p = (x1 - x2) / 2.0, (y1 - y2) / 2.0               # منتصف نسبيّ (لا دوران)
    lam = x1p * x1p / (rx * rx) + y1p * y1p / (ry * ry)       # كبّر نصف القطر إن صغُر
    if lam > 1:
        rx *= math.sqrt(lam)
        ry *= math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    coef = math.sqrt(max(0.0, num / den))
    if fa == fs:
        coef = -coef
    cxp, cyp = coef * rx * y1p / ry, -coef * ry * x1p / rx
    cx, cy = cxp + (x1 + x2) / 2.0, cyp + (y1 + y2) / 2.0     # المركز المطلق

    def _ang(ux, uy, vx, vy):
        d = (ux * vx + uy * vy) / (math.hypot(ux, uy) * math.hypot(vx, vy))
        a = math.acos(max(-1.0, min(1.0, d)))
        return -a if (ux * vy - uy * vx) < 0 else a

    ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    t1 = _ang(1, 0, ux, uy)
    dt = _ang(ux, uy, vx, vy)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    # التقريبُ إلى ستّ منازل: ‏math.cos/sin تأتي من مكتبة الرياضيّات في كلّ منصّة وتختلف في آخر
    # بت، فتنقلب نقطةٌ على حدّ بكسل ويختلف إطار 16 بين ويندوز ولينكس (قِيس: بكسلٌ واحد في
    # mihrab.ico). والحارس يقارن الأصول بكسلًا بكسلًا على المنصّتين.
    return [(round(cx + rx * math.cos(t1 + dt * i / steps), 6),
             round(cy + ry * math.sin(t1 + dt * i / steps), 6)) for i in range(steps + 1)]


def _arch_points(arch):
    """نقاط قوس مدبَّب = فكّ أيسر + قوسا SVG (رِكز→قمّة، قمّة→رِكز) + فكّ أيمن، فضاء المصدر."""
    xl, xr, ys, yb, apex, r = (arch["xl"], arch["xr"], arch["ys"],
                               arch["yb"], arch["apex"], arch["r"])
    pts = [(xl, yb), (xl, ys)]                                # الفكّ الأيسر صعودًا
    pts += _svg_arc((xl, ys), apex, r)                        # القوس الأيسر ← قمّة
    pts += _svg_arc(apex, (xr, ys), r)                        # قمّة → القوس الأيمن
    pts += [(xr, ys), (xr, yb)]                               # الفكّ الأيمن نزولًا
    return pts


def _tx(p, ss=SS):
    return ((p[0] + PAD_X) * ss, p[1] * ss)


def _round_line(draw, pts, rgba, w):
    """خطٌّ بوصلاتٍ مستديرة **عند كلّ رأس** (لا عند الطرفين وحدهما).
    ‏`joint="curve"` في Pillow يترك شقوقًا شعريّةً بين القطع عند الزوايا الضحلة — وقوسُ
    الشعار ٩٨ قطعةً بزوايا ضحلة كلُّها، فظهرت الشقوق في الـ256 على طول الحافّة الداخليّة."""
    draw.line(pts, fill=rgba, width=w, joint="curve")
    # صندوقُ ellipse شاملٌ طرفيه: ‏[x-r, x+r] يرسم ‎w+1‎ بكسلًا، فيتسرّب من كلّ دائرةٍ جزءٌ إلى العمود
    # المجاور (أثرٌ شفّافٌ خارج حافّة الورقة في 16/24/32). فالطرفُ الثاني ناقصٌ بكسلًا: ‎w‎ بالضبط.
    rad = w / 2.0
    for x, y in pts:
        draw.ellipse([x - rad, y - rad, x + rad - 1, y + rad - 1], fill=rgba)


SWEEP_STEP = 0.5                                    # نصفُ بكسلٍ مكبَّر بين دائرتين متتاليتين


def _sweep(draw, pts, rgba, w):
    """خطٌّ بعرض w بكسلًا مكبَّرًا = مسحُ دائرةٍ بقطر w على طول المسار (خطوةُ نصف بكسل).
    ‏draw.line في Pillow غيرُ متناظر: بعرضٍ زوجيّ يغطّي من c−w/2+1 إلى c+w/2 في الخطّ المستقيم، وفي
    الخطّ المتعدّد القطع من c−w/2 إلى c+w/2 (قِيس) — فكان الفكُّ الأيمن من علامة 16 أنعمَ من الأيسر
    (ألفا 239/255/16 مقابل 255/255) ويتسرّب منه أثرٌ خارج الورقة. ودائرةٌ صندوقُها [x−r, x−r+w−1]
    تغطّي w بكسلًا بالضبط حول مركزها، فالمسحُ متناظرٌ بالتعريف. (للإطارات الصغيرة والمثبِّت؛ الشعارُ
    الأمّ يُرسم بـ_round_line ويُصغَّر ثماني مرّات فلا يظهر فيه هذا الفرق.)"""
    def dot(x, y):
        x0, y0 = round(x - w / 2.0), round(y - w / 2.0)
        draw.ellipse([x0, y0, x0 + w - 1, y0 + w - 1], fill=rgba)
    # خطوةٌ أكبر من نصف القطر تترك بين الدوائر فراغاتٍ فيصير الخطُّ نقاطًا متفرّقة (قِيس بخطوة 40).
    if not 0 < SWEEP_STEP <= w / 2.0:
        raise GenError(f"خطوة المسح {SWEEP_STEP} خارج المدى (0، {w / 2.0}] — نصفُ قطر الخطّ")
    if len(pts) == 1:
        dot(*pts[0])
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.hypot(x2 - x1, y2 - y1) / SWEEP_STEP))
        for i in range(n + 1):
            dot(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n)


def _stroke(draw, arch, rgba, ss=SS):
    pts = [_tx(p, ss) for p in _arch_points(arch)]
    _round_line(draw, pts, rgba, int(round(arch["w"] * ss)))   # سُمك الخطّ من الأصل


def _render(theme, ss=SS):
    t = THEMES[theme] if isinstance(theme, str) else theme
    W = 128 * ss
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _stroke(d, OUTER, (*t["stroke"], 255), ss)
    inner = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    _stroke(ImageDraw.Draw(inner), INNER, (*t.get("inner", t["stroke"]), int(255 * t["inner_a"])), ss)
    img.alpha_composite(inner)
    c = CURSOR
    x0, y0 = _tx((c["x"], c["y"]), ss)
    x1, y1 = _tx((c["x"] + c["w"], c["y"] + c["h"]), ss)
    d.rounded_rectangle([x0, y0, x1, y1], radius=c["r"] * ss, fill=(*t["cursor"], 255))
    return img


# ── أيقونتا PWA لمحرابِ المتصفّح ──
# غيرُ شفّافتين عمدًا: «تثبيتُ التطبيق» يضع الأيقونةَ على خلفيّةِ نظامٍ مجهولةِ اللون،
# والقوسُ المفرَّغ يختفي على داكن. والأرضيّةُ هي أرضيّةُ شاشة الإقلاع نفسُها (`#0d1f1c`)
# فلا تُرى قفزةُ لونٍ بين الأيقونة وأوّلِ إطار.
# والعلامةُ عند 60% من الضلع: منطقةُ الأمان القناعيّة (maskable) تقتطع حتّى 20% من كلّ
# حافّة، فما دون ذلك يُقصّ طرفا القوس على أندرويد.
PWA_SIZES = [192, 512]
PWA_GROUND = (0x0D, 0x1F, 0x1C, 255)
PWA_MARK_FRACTION = 0.60


def _pwa(master, px):
    """العلامةُ الداكنةُ مركزيّةً على أرضيّةِ محرابٍ الصلبة، بمقاسِ أيقونةِ PWA."""
    canvas = Image.new("RGBA", (px, px), PWA_GROUND)
    side = int(round(px * PWA_MARK_FRACTION))
    mark = master.resize((side, side), Image.LANCZOS)
    off = (px - side) // 2
    canvas.alpha_composite(mark, (off, off))
    return canvas


# ── صور مُثبِّت Inno (resources/win32/inno-{big,small}-<مقياس>.bmp) ──
# المقاسات منسوخة من أصول المنبع (code.iss يسردها بمقياس DPI ‏100…250%). الكبيرة لوحةُ
# الترحيب، والصغيرة ترويسةُ الصفحات الداخليّة (التصميم في _inno_big/_inno_small أدناه).
INNO_BIG = {100: (164, 314), 125: (192, 386), 150: (246, 459), 175: (273, 556),
            200: (328, 604), 225: (355, 700), 250: (410, 797)}
INNO_SMALL = {100: (55, 55), 125: (64, 68), 150: (83, 80), 175: (92, 97),
              200: (110, 106), 225: (119, 123), 250: (138, 140)}


# ── أيقونة RPM (resources/linux/rpm/code.xpm) ──
# ‏XPM نصّ C ولا يعرف إلّا الشفافيّة الثنائيّة (None). Pillow لا يكتبه ⇒ نكتبه يدويًّا:
# عتبة ألفا للشفافيّة، وتكميم اللون إلى لوحةٍ صغيرة. 256 بكسل تكفي (المنبع 1024 بلا داعٍ).
XPM_SIZE = 256
XPM_COLORS = 64
# عتبة منخفضة عمدًا: القوس الداخليّ ألفاه ‎0.38‎ (≈97)، وعتبةُ 128 تمحوه من الأيقونة.
# ما فوق العتبة يُخلَط بالأبيض قبل التكميم ⇒ يظهر بلونه على أرضيّةٍ فاتحة.
XPM_ALPHA_CUT = 48
_XPM_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#$%&*+-=@"


def _xpm(master):
    img = master.resize((XPM_SIZE, XPM_SIZE), Image.LANCZOS)
    alpha = img.getchannel("A")
    rgb = Image.new("RGB", img.size, (255, 255, 255))
    rgb.paste(img.convert("RGB"), mask=alpha)       # الحوافّ نصف الشفّافة تُخلَط بالأبيض
    q = rgb.quantize(colors=XPM_COLORS, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: 3 * XPM_COLORS]
    used = sorted(set(q.tobytes()))           # وضع P: بايتٌ = فهرسُ لون
    code = {}
    for n, idx in enumerate(used):                  # رمزان لكلّ لون (حتّى 71² لونًا)
        code[idx] = _XPM_CHARS[n // len(_XPM_CHARS)] + _XPM_CHARS[n % len(_XPM_CHARS)]
    lines = ["/* XPM */", "static char *code[] = {",
             f'"{XPM_SIZE} {XPM_SIZE} {len(used) + 1} 2 ",', '"   c None",']
    for idx in used:
        r, g, b = pal[3 * idx: 3 * idx + 3]
        lines.append(f'"{code[idx]} c #{r:02X}{g:02X}{b:02X}",')
    px, al = q.load(), alpha.load()
    for y in range(XPM_SIZE):
        row = "".join("  " if al[x, y] < XPM_ALPHA_CUT else code[px[x, y]] for x in range(XPM_SIZE))
        lines.append(f'"{row}"' + ("," if y < XPM_SIZE - 1 else ""))
    lines.append("};")
    return "\n".join(lines) + "\n"


# ── أدوات رسم الإطارات الصغيرة (مرسومةٌ يدويًّا على شبكة البكسل لا مصغَّرةٌ آليًّا) ──
# اعتُمدت بعد مراجعة تجربة المستخدم: ملفّات «A» · مثبِّت «B» · أيقونة «S1» (انظر README.md).
TEAL_L, GOLD_L = THEMES["color"]["stroke"], THEMES["color"]["cursor"]
TEAL_D, GOLD_D = THEMES["dark"]["stroke"], THEMES["dark"]["cursor"]
GROUND = PWA_GROUND[:3]
TILE_BORDER = (0x2A, 0x55, 0x4D)
_FC = {}
# خطُّ رموز تصميم 256 (ومنه إطارات 48…128): ‏Segoe UI Bold. لا بديلَ ولا خطَّ احتياط، **ولا نسخةَ
# أخرى منه**: نسخُ ويندوز تختلف في رسم الحروف وتلميحها، فتنجرف مئةُ أيقونةٍ بلا تغييرٍ فيها.
FONT_BIG = "segoeuib.ttf"
FONT_SHA256 = {FONT_BIG: "b169e636719880976a97e94e3b1cb3dbe5f4a38eabc037bf9f2a9165154c3ad2"}
REQUIRED_FONTS = (FONT_BIG,)


class FontMissing(RuntimeError):
    pass


class GenError(ValueError):
    """عقدٌ مكسور أثناء التوليد (جدولٌ ناقص، رمزٌ لا يتّسع، مقاسٌ خاطئ). ‏main يحوّله رسالةً
    وخروجًا بـ4؛ والحارس يسجّله إخفاقًا معنونًا (لا SystemExit يبتلع الإخفاقات المتراكمة)."""


def _font_problem(name):
    """سببُ عدم صلاح الخطّ (غائب، أو نسخةٌ أخرى) — أو None إن صلح."""
    try:
        f = ImageFont.truetype(name, 10)
    except OSError:
        return f"الخطّ {name} غير مثبَّت"
    with open(f.path, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    if digest != FONT_SHA256[name]:
        return f"الخطّ {name} بنسخةٍ غير المسجّلة (sha256 {digest[:12]}… لا {FONT_SHA256[name][:12]}…)"
    return None


def fonts_available():
    """هل الخطوط المطلوبة مثبَّتةٌ بنسخها المسجّلة؟ (الحارس يتخطّى ما يحتاجها بدونها.)"""
    return all(_font_problem(n) is None for n in REQUIRED_FONTS)


def _font(px, name):
    key = (px, name)
    if key not in _FC:
        problem = _font_problem(name)
        if problem:
            raise FontMissing(problem + " — انظر رأس gen_ico.py")
        _FC[key] = ImageFont.truetype(name, px)
    return _FC[key]


def _arch_pts(xl, xr, ys, ya, yb, steps=48, r=None):
    """قوسٌ مدبَّب بإحداثيّات البكسل النهائيّ: فكّان رأسيّان وقوسا دائرة."""
    cx = (xl + xr) / 2.0
    a, h = cx - xl, ys - ya
    r = r or (a * a + h * h) / (2 * a)
    return ([(xl, yb), (xl, ys)] + _svg_arc((xl, ys), (cx, ya), r, steps)
            + _svg_arc((cx, ya), (xr, ys), r, steps) + [(xr, ys), (xr, yb)])


class _Canvas:
    """رسمٌ بإحداثيّات البكسل النهائيّ مع تنعيمٍ فائق، ثمّ تصغير BOX (يحفظ الحوافّ المحاذاة)."""

    def __init__(self, w, h=None, ss=16):
        self.w, self.h, self.ss = w, h or w, ss
        self.img = Image.new("RGBA", (self.w * ss, self.h * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def P(self, pts):
        return [(x * self.ss, y * self.ss) for x, y in pts]

    def poly(self, pts, fill):
        self.d.polygon(self.P(pts), fill=fill)

    def path(self, pts, width, fill, closed=False):
        P = self.P(pts + ([pts[0]] if closed else []))
        _sweep(self.d, P, fill, max(1, int(round(width * self.ss))))

    def rect(self, x0, y0, x1, y1, fill, r=0):
        s = self.ss
        box = [x0 * s, y0 * s, x1 * s - 1, y1 * s - 1]
        if r:
            self.d.rounded_rectangle(box, radius=r * s, fill=fill)
        else:
            self.d.rectangle(box, fill=fill)

    def layer(self):
        c = _Canvas.__new__(_Canvas)
        c.w, c.h, c.ss = self.w, self.h, self.ss
        c.img = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        c.d = ImageDraw.Draw(c.img)
        return c

    def merge(self, other, alpha=1.0):
        im = other.img
        if alpha < 1:
            im = im.copy()
            im.putalpha(other.img.getchannel("A").point(lambda v: int(v * alpha)))
        self.img.alpha_composite(im)

    def down(self, resample=Image.BOX):
        return self.img.resize((self.w, self.h), resample)


# علامةٌ مُلمَّحة: القوس الخارجيّ أثخن، والداخليّ يُحذف تحت 32 (يذوب ضبابًا)، والمؤشّر بعرض 2 بكسل.
# الفكّان على حدود بكسل/أنصاف بكسل بحسب زوجيّة السُّمك ⇒ حدّةٌ بلا ضبابيّة.
HINTED = {
    16: dict(sw=2, xl=4, xr=12, ya=1.2, ys=7, yb=15, cur=(7, 9, 9, 15), inner=None),
    20: dict(sw=2, xl=5, xr=15, ya=1.2, ys=8.5, yb=19, cur=(9, 11, 11, 19), inner=None),
    24: dict(sw=2, xl=6, xr=18, ya=1.5, ys=10, yb=23, cur=(11, 13, 13, 22), inner=None),
    32: dict(sw=3, xl=8.5, xr=23.5, ya=2, ys=13, yb=30.5, cur=(15, 17, 19, 29),
             inner=dict(sw=2, xl=12, xr=20, ya=12.5, ys=18.5, yb=31, a=0.42)),
}


def _spec_scaled(px):
    """للمقاسات غير المجدولة: قالب 32 مُحجَّم.
    تحت 32 يسري عقدُ الجدول نفسُه (لا تحجيمٌ خطّيّ): لا قوسَ داخليّ، وسُمكٌ صحيح، والفكّان
    على شبكة البكسل بحسب زوجيّة السُّمك، والمؤشّر متمركزٌ بحدودٍ صحيحة. التحجيمُ الخطّيّ هنا
    كان يُبقي الداخليّ لطخةً ويُنتج سُمكًا كسريًّا (1.31، 2.44) فيضبِّب الفكَّين."""
    k, s = px / 32.0, HINTED[32]
    i = s["inner"]

    def sc(v):
        return v * k
    if px < 32:
        sw = max(1, round(s["sw"] * k))
        xl = math.floor(sc(s["xl"])) + 0.5 if sw % 2 else float(round(sc(s["xl"])))
        cw = max(2, round((s["cur"][1] - s["cur"][0]) * k))
        cw += (px - cw) % 2                                   # عرضٌ بزوجيّة px ⇒ تمركزٌ صحيح
        cx0 = (px - cw) // 2
        return dict(sw=sw, xl=xl, xr=px - xl, ya=sc(s["ya"]), ys=sc(s["ys"]), yb=sc(s["yb"]),
                    cur=(cx0, cx0 + cw, round(sc(s["cur"][2])), round(sc(s["cur"][3]))),
                    inner=None)
    return dict(sw=s["sw"] * k, xl=sc(s["xl"]), xr=sc(s["xr"]), ya=sc(s["ya"]), ys=sc(s["ys"]),
                yb=sc(s["yb"]), cur=tuple(sc(v) for v in s["cur"]),
                inner=dict(sw=i["sw"] * k, xl=sc(i["xl"]), xr=sc(i["xr"]), ya=sc(i["ya"]),
                           ys=sc(i["ys"]), yb=sc(i["yb"]), a=i["a"]))


def _hinted_mark(px, teal, gold, ground=None, radius=0, inner=True, border=None, inner_rgb=None):
    """علامةٌ مبسّطة بمقاس px (اختياريًّا على بلاطة ground بزوايا radius).
    ‏inner_rgb: لونٌ معتمٌ للقوس الداخليّ بدل الفيروز الشفّاف (أيقونة التطبيق على الشريط الداكن)."""
    spec = HINTED.get(px) or _spec_scaled(px)
    c = _Canvas(px)
    if ground:
        c.rect(0, 0, px, px, (*ground, 255), r=radius)
        if border:
            lay = c.layer()
            lay.d.rounded_rectangle([0, 0, px * c.ss - 1, px * c.ss - 1], radius=radius * c.ss,
                                    outline=(*border, 255), width=c.ss)
            c.merge(lay)
        k, off = 0.78, px * 0.11                      # على البلاطة تتقلّص العلامة لتترك هامشًا
    else:
        k, off = 1, 0

    def T(v):
        return v * k + off
    c.path([(T(x), T(y)) for x, y in _arch_pts(spec["xl"], spec["xr"], spec["ys"], spec["ya"], spec["yb"])],
           spec["sw"] * k, (*teal, 255))
    ins = spec.get("inner")
    if inner and ins:
        lay = c.layer()
        lay.path([(T(x), T(y)) for x, y in _arch_pts(ins["xl"], ins["xr"], ins["ys"], ins["ya"], ins["yb"])],
                 ins["sw"] * k, (*(inner_rgb or teal), 255))
        c.merge(lay, 1.0 if inner_rgb else ins["a"])
    x0, x1, y0, y1 = spec["cur"]
    c.rect(T(x0), T(y0), T(x1), T(y1), (*gold, 255))
    return c.down()


# ── أيقونة التطبيق (S1 «القوس المُلمَّح») ──
# ‏16/24/32 مرسومةٌ يدويًّا بألوان الجسر (BRIDGE أعلاه، وقوسُ 32 الداخليّ معتمٌ كقوس 48)، و48/64
# الشعارُ نفسُه بألوان الجسر
# (يُعرضان في شريط المهامّ بمقياس 150–200%، فيسري عليهما شرطُ التباين نفسُه)، و128/256 الشعار
# الأصليّ.
APPICON_HINTED = (16, 24, 32)
APPICON_BRIDGE = (48, 64)


def _png_bytes(im, optimize=False):
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=optimize)
    return buf.getvalue()


def _bmp_dib(im):
    """إطارُ ICO بصيغة BMP: ترويسة BITMAPINFOHEADER، و32 بت BGRA من الأسفل إلى الأعلى، وقناعُ AND
    (‏1 حيث الشفافيّة تامّة). ارتفاعُ الترويسة مضاعَف كما يشترط ICO (الصورة + القناع)."""
    w, h = im.size
    px = im.convert("RGBA").tobytes()
    rows = [px[y * w * 4:(y + 1) * w * 4] for y in range(h)]
    bgra = b"".join(bytes(b for i in range(0, len(r), 4) for b in (r[i + 2], r[i + 1], r[i], r[i + 3]))
                    for r in reversed(rows))
    stride = ((w + 31) // 32) * 4
    mask = bytearray()
    for r in reversed(rows):
        line = bytearray(stride)
        for x in range(w):
            if r[x * 4 + 3] == 0:
                line[x // 8] |= 0x80 >> (x % 8)
        mask += line
    head = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(bgra) + len(mask), 0, 0, 0, 0)
    return head + bgra + bytes(mask)


def _ico_bytes(frames):
    """‏ICO بإطارٍ مستقلٍّ لكلّ مقاس، كما يشحن المنبع: الـ256 بصيغة PNG وما دونه BMP.
    إطارٌ صغيرٌ بصيغة PNG يقبله ويندوز Vista فما بعده، لكنّ أدوات الموارد القديمة و
    ‏System.Drawing.Icon تتوقّع BMP — فنتبع صيغةَ أيقونات المنبع حرفيًّا."""
    blobs = [(s, _png_bytes(frames[s]) if s == 256 else _bmp_dib(frames[s])) for s in SIZES]
    out = struct.pack("<HHH", 0, 1, len(blobs))
    off = 6 + 16 * len(blobs)
    for s, b in blobs:
        out += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(b), off)
        off += len(b)
    return out + b"".join(b for _s, b in blobs)


def _appicon_frames(master):
    bridge = _render(BRIDGE)
    frames = {}
    for px in SIZES:
        if px in APPICON_HINTED:
            frames[px] = _hinted_mark(px, BRIDGE_TEAL, BRIDGE_GOLD, inner_rgb=BRIDGE_INNER)
        else:
            frames[px] = (bridge if px in APPICON_BRIDGE else master).resize((px, px), Image.LANCZOS)
    return frames


# ── صور مُثبِّت Inno (المثبِّت B «الخاتم والبلاطة») ──
# الكبيرة: أرضيّة محراب يصعد من قاعها نسيجُ نجومٍ ثمانيّة خافتٌ يتلاشى قبل العلامة، وخيطٌ
# ذهبيّ تحتها. الصغيرة: بلاطةٌ داكنة بزوايا مدوّرة تحمل العلامة — تُقرأ على ترويسةٍ بيضاء أو داكنة.
def _star(cx, cy, r):
    """نجمةٌ ثمانيّة = مربّعان متراكبان (أحدهما مُدار 45°)."""
    def sq(rot):
        return [(round(cx + r * math.cos(rot + k * math.pi / 2), 6),
                 round(cy + r * math.sin(rot + k * math.pi / 2), 6)) for k in range(4)]
    return sq(math.pi / 4), sq(0)


def _inno_big(size, dark_master):
    from PIL import ImageChops
    w, h = size
    s = w / 164.0
    img = Image.new("RGBA", (w, h), (*GROUND, 255))
    pat = _Canvas(w, h, ss=3)
    step = 34 * s
    for j in range(int(h / step) + 2):
        for i in range(-1, int(w / step) + 2):
            cx, cy = i * step + (step / 2 if j % 2 else 0), j * step
            for sq in _star(cx, cy, step * 0.56):
                pat.path(sq, max(1.0, s), (*TEAL_D, 255), closed=True)
    layer = pat.down(Image.LANCZOS)
    mask = Image.new("L", (w, h), 0)                  # صفرٌ حتّى منتصف الارتفاع ثمّ يصعد إلى 22%
    md = ImageDraw.Draw(mask)
    for y in range(h):
        t = max(0.0, (y / h - 0.50) / 0.50)
        md.line([(0, y), (w, y)], fill=int(255 * 0.22 * t ** 1.2))
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
    img.alpha_composite(layer)
    side = int(0.62 * w)
    img.alpha_composite(dark_master.resize((side, side), Image.LANCZOS),
                        (int(w / 2 - side / 2), int(h * 0.30 - side / 2)))
    y = h * 0.30 + side * 0.5 + 6 * s
    ImageDraw.Draw(img).line([(w / 2 - 12 * s, y), (w / 2 + 12 * s, y)], fill=(*GOLD_D, 255),
                             width=max(1, int(round(s))))
    return img.convert("RGB")


def _inno_small(size):
    w, h = size
    img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    side = int(min(w, h) * 0.80)
    tile = _hinted_mark(side, TEAL_D, GOLD_D, ground=GROUND, radius=max(3, round(side * 0.2)),
                        border=TILE_BORDER)
    img.alpha_composite(tile, ((w - side) // 2, (h - side) // 2))
    return img.convert("RGB")


# ── أيقونات أنواع الملفّات (الاتّجاه A «شريط العائلة») ──
# الأسماء هي ما يسرده المنبع (code.iss على ويندوز، darwin/*.icns على macOS): مفاتيحُ يقرؤها
# المثبِّت وInfo.plist، فلا تُترجَم ولا تُغيَّر. ورقةٌ بزاويةٍ مطويّة، وعلامة محراب أعلاها، وشريطٌ
# **بلون عائلة الملفّ** يحمل رمز النوع: اللون يجيب «أيّ صنف؟» حتّى عند 16 بكسل، والرمز «أيّ لغة؟».
FILETYPES = {
    "bat": "BAT", "bower": "BOWER", "c": "C", "config": "CFG", "cpp": "C++",
    "csharp": "C#", "css": "CSS", "default": "", "go": "GO", "html": "HTML",
    "jade": "PUG", "java": "JAVA", "javascript": "JS", "json": "JSON", "less": "LESS",
    "markdown": "MD", "php": "PHP", "powershell": "PS", "python": "PY", "react": "JSX",
    "ruby": "RB", "sass": "SASS", "shell": "SH", "sql": "SQL", "typescript": "TS",
    "vue": "VUE", "xml": "XML", "yaml": "YAML",
    # ── أنواعٌ يقرنها المنبع بمحراب ويرسمها بـdefault — ربطها بأيقونتها patch_filetype_icons.py ──
    "clojure": "CLJ", "cmake": "CMAKE", "coffee": "COF", "csv": "CSV", "dart": "DART",
    "diff": "DIFF", "docker": "DOCK", "dot": "DOT", "fsharp": "F#", "groovy": "GVY",
    "handlebars": "HBS", "ipynb": "IPYNB", "log": "LOG", "lua": "LUA", "makefile": "MAKE",
    "objc": "OBJC", "ocaml": "ML", "perl": "PL", "r": "R", "rst": "RST", "rust": "RS",
    "svg": "SVG", "swift": "SWIFT", "tex": "TEX", "toml": "TOML", "txt": "TXT", "vb": "VB",
}
# أنواعٌ لا اقترانَ لها في سجلّ ويندوز (code.iss): ‏.bat/.cmd و.swift غيرُ مقترنة، و.ipynb
# يقرنه المنبع بأيقونة python.ico. فلا يُشحن لها ‎.ico‎ لا يشير إليه أحد — ‎.png‎ وحده (مصدرُ ‎.icns‎).
MAC_ONLY = ("bat", "ipynb", "swift")
# كلّ لونٍ يحمل نصًّا أبيض ⇒ تباينٌ ≥ 4.5:1 مع الأبيض. ألوانٌ للتمييز لا محاكاةٌ لشعارات اللغات.
# **ومتمايزةٌ عند عمى الألوان**: عند 16 بكسل اللونُ هو الإشارةُ الأولى، وصاحبُ ضعف الأخضر أو
# الأحمر (نحو 6% من الرجال) كان يرى البرتقاليَّ ‎#C2410C‎ والكهرمانيَّ ‎#A15C07‎ لونًا واحدًا.
# يحرس check_icons التباينَ وأدنى فرقٍ لونيّ بين العائلات تحت محاكاة deutan/protan/tritan.
FAMILIES = {
    "markup":   ((0xC2, 0x41, 0x0C), ["html", "xml", "jade", "vue", "markdown", "handlebars", "rst",
                                      "svg", "tex"]),
    "style":    ((0x93, 0x33, 0xEA), ["css", "less", "sass"]),
    "script":   ((0x71, 0x3F, 0x12), ["javascript", "typescript", "react", "python", "ruby", "php",
                                      "clojure", "coffee", "groovy", "ipynb", "lua", "perl", "r"]),
    "compiled": ((0x1E, 0x40, 0xAF), ["c", "cpp", "csharp", "go", "java", "dart", "fsharp", "objc",
                                      "ocaml", "rust", "swift", "vb"]),
    "data":     ((0x47, 0x55, 0x69), ["json", "yaml", "config", "sql", "bower", "csv", "diff", "dot",
                                      "log", "toml", "txt"]),
    "shell":    ((0x15, 0x80, 0x3D), ["bat", "powershell", "shell", "cmake", "docker", "makefile"]),
    "default":  ((0x12, 0x7C, 0x6E), ["default"]),
}
FAMILY_OF = {n: c for c, ns in FAMILIES.values() for n in ns}
# رمزٌ أوسط يُجرَّب حين لا يتّسع الكامل: «YML» امتدادٌ حقيقيّ، و«YM» ليس امتدادًا لشيء.
MID = {"yaml": "YML"}
# رموزٌ من حرفين على الأكثر: إطار 16 يرسمها بالخطّ النقطيّ GLYPHS، و24/32 يسقطان إليها حين لا
# يتّسع الكامل ولا الأوسط.
SHORT16 = {
    "bat": "BA", "bower": "BW", "c": "C", "config": "CF", "cpp": "C+", "csharp": "C#",
    "css": "CS", "default": "", "go": "GO", "html": "<>", "jade": "PG", "java": "JV",
    "javascript": "JS", "json": "{}", "less": "LS", "markdown": "MD", "php": "PH",
    "powershell": "PS", "python": "PY", "react": "JX", "ruby": "RB", "sass": "SA",
    "shell": "SH", "sql": "SQ", "typescript": "TS", "vue": "VU", "xml": "XM", "yaml": "YM",
    "clojure": "CJ", "cmake": "CM", "coffee": "CO", "csv": "CV", "dart": "DA", "diff": "DF",
    "docker": "DK", "dot": "DT", "fsharp": "F#", "groovy": "GV", "handlebars": "HB",
    "ipynb": "NB", "log": "LG", "lua": "LU", "makefile": "MK", "objc": "OC", "ocaml": "ML",
    "perl": "PL", "r": "R", "rst": "RT", "rust": "RS", "svg": "SV", "swift": "SW",
    "tex": "TE", "toml": "TM", "txt": "TX", "vb": "VB",
}


def _check_tables():
    if not set(FAMILY_OF) == set(FILETYPES) == set(SHORT16):
        raise GenError("جداول FILETYPES وFAMILIES وSHORT16 غير متطابقة")

# خطٌّ نقطيّ 3×5 لإطار 16: الشريطُ هناك سبعةُ صفوف وعرضُه الداخليّ عشرة بكسلات، ولا خطَّ
# TrueType يُقرأ بهذا المقاس — يصير لطخةً منعَّمة. كلُّ حرفٍ خمسةُ صفوفٍ من ثلاثة بكسلات،
# إلّا «#» و«M» و«W» فخمسة: بثلاثةٍ تُقرأ كلُّها «H» (فيصير C# «CH» وCM «CH»). والرمزان مع
# الفاصل يتّسعان في العشرة. ويحرس check_icons أنّ كلّ حرفين بالعرض نفسه يختلفان في بكسلين فأكثر.
GLYPHS = {
    "A": ".#.|#.#|###|#.#|#.#", "B": "##.|#.#|##.|#.#|##.", "C": ".##|#..|#..|#..|.##",
    "D": "##.|#.#|#.#|#.#|##.", "E": "###|#..|##.|#..|###", "F": "###|#..|##.|#..|#..",
    "G": ".##|#..|#.#|#.#|.##", "H": "#.#|#.#|###|#.#|#.#", "I": "###|.#.|.#.|.#.|###",
    "J": "..#|..#|..#|#.#|.#.", "K": "#.#|##.|#..|##.|#.#", "L": "#..|#..|#..|#..|###",
    "M": "#...#|##.##|#.#.#|#...#|#...#", "N": "##.|#.#|#.#|#.#|#.#", "O": ".#.|#.#|#.#|#.#|.#.",
    "P": "##.|#.#|##.|#..|#..", "Q": ".#.|#.#|#.#|##.|.##", "R": "##.|#.#|##.|#.#|#.#",
    "S": ".##|#..|.#.|..#|##.", "T": "###|.#.|.#.|.#.|.#.", "U": "#.#|#.#|#.#|#.#|###",
    "V": "#.#|#.#|#.#|.#.|.#.", "W": "#...#|#...#|#.#.#|##.##|#...#", "X": "#.#|#.#|.#.|#.#|#.#",
    "Y": "#.#|#.#|.#.|.#.|.#.", "Z": "###|..#|.#.|#..|###",
    "+": "...|.#.|###|.#.|...", "#": ".#.#.|#####|.#.#.|#####|.#.#.",
    "{": ".##|.#.|##.|.#.|.##", "}": "##.|.#.|.##|.#.|##.",
    "<": "..#|.#.|#..|.#.|..#", ">": "#..|.#.|..#|.#.|#..",
}
# خطٌّ نقطيّ 4×7 لإطارَي 24 و32. كان Tahoma Bold بلا تنعيم: التلميحُ بمقاس 7–8 يُسقط أعمدةً من
# الحروف فتُقرأ HTML «HTNL» وPS «FS»، ومنعَّمًا يصير ضبابًا. والعرضُ 4 إلّا ما لا يتناظر بها:
# ‏I وT وX وY و«+» بثلاثة، وM وW و«#» بخمسة — فيتّسع الثلاثيّ في 24 والرباعيّ في 32 (‏HTML ‏19).
# و‏U مربّعُ القاع وV مدبَّبٌ في ثلاثة صفوف: بقاعٍ مستديرٍ لكليهما كانت JAVA تُقرأ «JAUA».
GLYPHS7 = {
    "A": ".##.|#..#|#..#|####|#..#|#..#|#..#", "B": "###.|#..#|#..#|###.|#..#|#..#|###.",
    "C": ".###|#...|#...|#...|#...|#...|.###", "D": "###.|#..#|#..#|#..#|#..#|#..#|###.",
    "E": "####|#...|#...|###.|#...|#...|####", "F": "####|#...|#...|###.|#...|#...|#...",
    "G": ".###|#...|#...|#.##|#..#|#..#|.###", "H": "#..#|#..#|#..#|####|#..#|#..#|#..#",
    "I": "###|.#.|.#.|.#.|.#.|.#.|###", "J": "..##|...#|...#|...#|...#|#..#|.##.",
    "K": "#..#|#.#.|##..|##..|#.#.|#..#|#..#", "L": "#...|#...|#...|#...|#...|#...|####",
    "M": "#...#|##.##|#.#.#|#...#|#...#|#...#|#...#", "N": "#..#|##.#|##.#|#.##|#.##|#..#|#..#",
    "O": ".##.|#..#|#..#|#..#|#..#|#..#|.##.", "P": "###.|#..#|#..#|###.|#...|#...|#...",
    "Q": ".##.|#..#|#..#|#..#|#.##|.##.|...#", "R": "###.|#..#|#..#|###.|#.#.|#..#|#..#",
    "S": ".###|#...|#...|.##.|...#|...#|###.", "T": "###|.#.|.#.|.#.|.#.|.#.|.#.",
    "U": "#..#|#..#|#..#|#..#|#..#|#..#|####", "V": "#..#|#..#|#..#|#..#|.##.|.##.|.##.",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#", "X": "#.#|#.#|#.#|.#.|#.#|#.#|#.#",
    "Y": "#.#|#.#|#.#|.#.|.#.|.#.|.#.", "Z": "####|...#|..#.|.##.|.#..|#...|####",
    "+": "...|...|.#.|###|.#.|...|...", "#": ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.",
    "{": "..##|.#..|.#..|##..|.#..|.#..|..##", "}": "##..|..#.|..#.|..##|..#.|..#.|##..",
    "<": "...#|..#.|.#..|#...|.#..|..#.|...#", ">": "#...|.#..|..#.|...#|..#.|.#..|#...",
}
DOC_PAGE = (0xFF, 0xFF, 0xFF, 255)
DOC_EDGE = (0x7F, 0x95, 0x92, 255)                  # أغمق من ‎#B8C7C4‎ القديم: كان يذوب على الأبيض
DOC_FOLD = (0xDC, 0xE6, 0xE4, 255)
# حدُّ الشريط في تصميم 256: مضاعفٌ لـ16 فيقع على الشبكة في التصغير إلى 48 و64 و128 (لا صفَّ
# ممزوجًا عند الحدّ). كان 168 فيقع عند 31.5 في إطار 48.
DOC_BAND_TOP = 176
WHITE = (255, 255, 255, 255)


def _label(draw, cx, cy, txt, font):
    """رمزٌ أبيض متمركزٌ **بحدود حبره** لا بمرساة الخطّ: حرفٌ ذو إزاحةٍ جانبيّةٍ سالبة (J) أو
    ذيلٍ تحت السطر يُزيح الكلمةَ عن منتصف الشريط بمرساة «mm»، فيلامس الحرفُ حافّتَه."""
    b = draw.textbbox((0, 0), txt, font=font)
    draw.text((cx - (b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2), txt, font=font, fill=WHITE)


def _big_label(name, px):
    """رمزُ الإطار px المشتقّ من تصميم 256: الكامل، إلّا في 48 و64 حيث يصير الخماسيُّ لطخةً
    (‏CMAKE/IPYNB/SWIFT/BOWER) فيُستعمل الأوسط أو القصير."""
    full = FILETYPES[name]
    if px > 64 or len(full) <= 4:
        return full
    return MID.get(name) or SHORT16[name]


def _doc_big(name, color_master, label=None, text=True):
    c = _Canvas(256, ss=4)
    x0, y0, x1, y1, f = 40, 8, 216, 248, 52
    page = [(x0, y0), (x1 - f, y0), (x1, y0 + f), (x1, y1), (x0, y1)]
    fold = [(x1 - f, y0), (x1 - f, y0 + f), (x1, y0 + f)]
    c.poly(page, DOC_PAGE)
    label = FILETYPES[name] if label is None else label
    if label:
        c.rect(x0, DOC_BAND_TOP, x1, y1, (*FAMILY_OF[name], 255))
    c.path(page, 7, DOC_EDGE, closed=True)
    c.poly(fold, DOC_FOLD)
    c.path(fold, 7, DOC_EDGE)
    side, cy = (132, 92) if label else (176, 132)
    m = color_master.resize((side * 4, side * 4), Image.LANCZOS)
    c.img.alpha_composite(m, (int((x0 + x1) / 2 * 4 - m.width / 2), int(cy * 4 - m.height / 2)))
    if label and text:
        size = 60 if len(label) <= 3 else 46 if len(label) == 4 else 38
        _label(c.d, (x0 + x1) / 2 * 4, (DOC_BAND_TOP + y1) / 2 * 4, label, _font(size * 4, FONT_BIG))
    return c.down()                                   # BOX: يحفظ الحوافّ المحاذاة (لا هالةَ LANCZOS)


# إطاراتٌ صغيرة بإحداثيّات البكسل (الحوافّ على أنصاف البكسل ⇒ خطوط 1px حادّة).
# ‏font: الخطّ النقطيّ (‏GLYPHS 3×5 لـ16، وGLYPHS7 4×7 لـ24 و32). ‏texts: يُجرَّب الكامل ثمّ الأوسط
# ثمّ القصير، وأوّلُ ما يتّسع يُرسَم. ‏pad: بكسلٌ على الأقلّ بين الحرف وحافّة الورقة على كلّ جانب،
# وإلّا اندمج طرفُ الحرف بالحافّة (‏BW كانت تُقرأ «3W»). ولذلك ورقةُ 16 من العمود 1 إلى 15: شريطُها
# الداخليّ اثنا عشر بكسلًا، وأعرضُ رمزٍ تسعة (‏3 + 1 + 5 لـBW وCM وMD).
# والشريطُ يبدأ بصفٍّ من لونه فوق الحرف (‏_glyph_y): حرفٌ يبدأ في أوّل صفوف الشريط يلتصق أعلاه
# ببياض الورقة فوقه، فتُقرأ C «L» وGO «UU». فشريطُ 16 يبدأ في الصفّ 8 (والقوسُ أقصرُ بصفّ).
# ‏mark: ضلعُ العلامة المُلمَّحة على ورقة «default».
DOC_SMALL = {
    16: dict(x0=1, x1=15, y1=16, f=4, band=8, arch=(5.5, 10.5, 4, 1.5, 7), cur=None, mark=14,
             font="GLYPHS", texts=("short",), pad=1),
    24: dict(x0=3, x1=21, y1=24, f=6, band=13, arch=(8.5, 13.5, 6, 2.5, 11), cur=(10, 12, 7, 11), mark=20,
             font="GLYPHS7", texts=("full", "mid", "short"), pad=1),
    32: dict(x0=4, x1=28, y1=32, f=8, band=17, arch=(11.5, 18.5, 8, 3, 15), cur=(14, 16, 9, 15), mark=26,
             font="GLYPHS7", texts=("full", "mid", "short"), pad=1),
}


def _glyph_width(font, code):
    return sum(len(font[ch].split("|")[0]) for ch in code) + len(code) - 1


def label_for(name, px):
    """رمزُ الإطار الصغير px: أوّلُ نصٍّ (كامل ← أوسط ← قصير) يتّسع بخطّه النقطيّ — أو None."""
    s = DOC_SMALL[px]
    font = globals()[s["font"]]
    room = s["x1"] - s["x0"] - 2 - 2 * s["pad"]
    pool = {"full": FILETYPES[name], "mid": MID.get(name), "short": SHORT16[name]}
    for kind in s["texts"]:
        t = pool[kind]
        if t and all(ch in font for ch in t) and _glyph_width(font, t) <= room:
            return t
    return None


def _glyph_y(s, rows):
    """أوّلُ صفوف الحرف: متمركزٌ في الشريط (من أوّل صفّه إلى ما فوق حافّة الورقة السفلى)."""
    inner_h = s["y1"] - 1 - s["band"]
    return s["band"] + (inner_h - rows) // 2


def _glyph_label(im, s, code):
    """الرمزُ بالخطّ النقطيّ: أبيضُ صافٍ بلا تنعيم، متمركزٌ في الشريط بين حافّتَي الورقة."""
    font = globals()[s["font"]]
    px = im.load()
    inner_x0, inner_w = s["x0"] + 1, s["x1"] - s["x0"] - 2
    rows = len(font[code[0]].split("|"))
    w = _glyph_width(font, code)
    x = inner_x0 + (inner_w - w) // 2
    y = _glyph_y(s, rows)
    for ch in code:
        cw = len(font[ch].split("|")[0])
        for r, row in enumerate(font[ch].split("|")):
            for k, bit in enumerate(row):
                if bit == "#":
                    px[x + k, y + r] = WHITE
        x += cw + 1


def _doc_small(name, px):
    s = DOC_SMALL[px]
    c = _Canvas(px)
    x0, x1, y1, f, y0 = s["x0"] + .5, s["x1"] - .5, s["y1"] - .5, s["f"], .5
    page = [(x0, y0), (x1 - f, y0), (x1, y0 + f), (x1, y1), (x0, y1)]
    fold = [(x1 - f, y0), (x1 - f, y0 + f), (x1, y0 + f)]
    c.poly(page, DOC_PAGE)
    label = FILETYPES[name]
    if label:
        c.rect(s["x0"], s["band"], s["x1"], s["y1"], (*FAMILY_OF[name], 255))
    c.path(page, 1, DOC_EDGE, closed=True)
    c.poly(fold, DOC_FOLD)
    c.path(fold, 1, DOC_EDGE)
    if label:
        xl, xr, ys, ya, yb = s["arch"]
        c.path(_arch_pts(xl, xr, ys, ya, yb), 1, (*TEAL_L, 255))
        if s["cur"]:
            a, b, t, e = s["cur"]
            c.rect(a, t, b, e, (*GOLD_L, 255))
    im = c.down()
    if not label:                                     # «default»: العلامة المُلمَّحة كاملةً على الورقة
        mk = _hinted_mark(s["mark"], TEAL_L, GOLD_L)
        im.alpha_composite(mk, ((px - mk.width) // 2, px - mk.height - 1))
    if not label:
        return im
    code = label_for(name, px)
    if code is None:
        raise GenError(f"لا رمزَ يتّسع في إطار {px} للنوع {name}")
    _glyph_label(im, s, code)
    return im


def _doc_frames(name, color_master, text=True):
    """إطاراتُ أيقونة النوع. ‏text=False: الإطاراتُ من 48 فصاعدًا بلا رمز (شريطٌ فارغ) — لا تحتاج
    خطًّا، ويقارن بها الحارسُ ما حولَ الرمز في CI. والإطاراتُ حتّى 32 لا تتغيّر (خطٌّ نقطيّ)."""
    big = _doc_big(name, color_master, text=text)
    frames = {}
    for px in SIZES:
        if px in DOC_SMALL:
            frames[px] = _doc_small(name, px)
        elif px == 256:
            frames[px] = big
        else:
            lab = _big_label(name, px)
            src = big if lab == FILETYPES[name] else _doc_big(name, color_master, lab, text=text)
            frames[px] = src.resize((px, px), Image.BOX)   # الحدُّ على الشبكة؛ BOX يُبقيه حادًّا
    return frames


def build_frames(text=True):
    """الأصولُ **قبل الترميز**: {المسار: {المقاس: صورة RGBA}} لكلّ نقطيّ، و{المسار: نصّ} لـXPM.
    الحارس يقارن الملتزَمَ المفكوك بهذه مباشرةً — لا بناتج كاتب ICO مفكوكًا، وإلّا قارن الكاتبَ
    بنفسه فمرّ عطبُه (صفوفٌ مقلوبة، BGRA مبدَّل، قناعٌ معكوس) متى أُعيد التوليد بعده.
    ‏text=False: لا خطَّ مطلوبًا؛ أيقوناتُ الأنواع ذاتُ الرموز تأتي إطاراتُها من 48 بلا رمز."""
    _check_tables()
    out = {}
    masters = {theme: _render(theme) for theme in THEMES}
    color, dark = masters["color"], masters["dark"]
    app = _appicon_frames(color)
    out["windows/mihrab.ico"] = app
    for theme, master in masters.items():
        out[f"logo/mihrab-mark-{theme}-256.png"] = {256: master.resize((256, 256), Image.LANCZOS)}
    # لينكس (‏resources/linux/code.png) بـ1024 — VSCodium يشحن 1024، وكان محرابُ يشحن 256 مكبَّرةً على شاشات
    # الكثافة العالية. من الرسم عالي التنعيم (HI_SS) لا الأمّ: الأمُّ بحجمها هذا حوافُّه مسنّنة.
    linux = _render("color", HI_SS).resize((1024, 1024), Image.LANCZOS)
    out["logo/mihrab-mark-color-1024.png"] = {1024: linux}
    # ‏macOS (‏resources/darwin/code.icns): كلُّ مقاسٍ مرسومٌ لا 256 واحدةٌ في كلّ الكتل (كانت كتلةُ 512
    # مكبَّرةً، ولا كتلةَ 1024). و16 و32 و64 (قائمةُ Finder وSpotlight، عاديّةً وRetina) هي إطاراتُ ICO: ‏16
    # و32 مُلمَّحتان و64 بألوان الجسر، فلا يذوب القوسُ الداخليّ في أصغر عرض. و1024 هي صورةُ لينكس، و512 مصغَّرةٌ
    # منها، و256 هي الشعارُ 256 — فيقيس الحارسُ هذه الثوابتَ بين الملفّات الملتزَمة (icns_invariants).
    out["logo/mihrab.icns"] = {px: (app[px] if px in APPICON_HINTED + APPICON_BRIDGE else
                                    linux.resize((px, px), Image.LANCZOS) if px > 256 and px < linux.width else
                                    linux.copy() if px == linux.width else
                                    out["logo/mihrab-mark-color-256.png"][256].copy() if px == 256 else
                                    color.resize((px, px), Image.LANCZOS))
                               for px in sorted({px for _t, px in ICNS_TYPES})}
    for px in (150, 70):
        out[f"windows/mihrab_{px}x{px}.png"] = {px: color.resize((px, px), Image.LANCZOS)}
    for px in PWA_SIZES:
        out[f"web/mihrab-pwa-{px}.png"] = {px: _pwa(dark, px)}
    for scale, size in INNO_BIG.items():
        out[f"windows/installer/inno-big-{scale}.bmp"] = {size: _inno_big(size, dark)}
    for scale, size in INNO_SMALL.items():
        out[f"windows/installer/inno-small-{scale}.bmp"] = {size: _inno_small(size)}
    out["linux/mihrab.xpm"] = _xpm(color)
    for name in FILETYPES:
        frames = _doc_frames(name, color, text=text)
        out[f"filetypes/{name}.png"] = {256: frames[256]}
        if name not in MAC_ONLY:
            out[f"filetypes/{name}.ico"] = frames
        # ‏macOS: كتلٌ بمقاساتها حتّى 256 من إطارات ICO نفسِها (‏16 و32 مُلمَّحة، فيبقى شريطُ النوع مقروءًا في
        # قائمة Finder على الشاشات العاديّة). لا كتلةَ 512/1024: رسمُ المستند 256، وتكبيرُه تنعيمٌ لا تفصيل.
        out[f"filetypes/{name}.icns"] = {px: frames[px] for _t, px in ICNS_DOC_TYPES}
    return out


def build_all(text=True):
    """كلُّ الأصول مرمَّزةً: {المسار النسبيّ في assets/branding: البايتات}. ‏main يكتبها.
    مشتقّةٌ من build_frames وحدها، فلا مسارَ توليدٍ ثانٍ يفترق عن الذي يقارن به الحارس."""
    return encode_all(build_frames(text=text))


# كتلُ ‎.icns‎ (النوع، المقاسُ بالبكسل) بمواصفة Apple: ‏icp4 = 16، ‏icp5 = 32، ‏ic11 = ‏16@2x، ‏ic12 = ‏32@2x،
# ‏ic07 = 128، ‏ic08 = 256، ‏ic13 = ‏128@2x، ‏ic09 = 512، ‏ic14 = ‏256@2x، ‏ic10 = ‏512@2x (1024). فكتلُ ‎@2x‎
# تحمل صورةَ نظيرتها بالبكسل نفسِها (ic11 = icp5، ‏ic13 = ic08، ‏ic14 = ic09). الجدولُ = BRANDING_ICNS_TYPES.
ICNS_TYPES = (("icp4", 16), ("icp5", 32), ("ic11", 32), ("ic12", 64), ("ic07", 128), ("ic08", 256),
              ("ic13", 256), ("ic09", 512), ("ic14", 512), ("ic10", 1024))
# كتلُ ‎.icns‎ أيقونات الأنواع: ما حتّى 256 من الجدول نفسِه (= BRANDING_ICNS_DOC_TYPES).
ICNS_DOC_TYPES = tuple((t, px) for t, px in ICNS_TYPES if px <= 256)


def _icns_bytes(frames, types=None):
    """‏icns بكتل PNG (‏ic07 فما فوق تحمل PNG كما هو). الترتيبُ ثابت، فالبايتاتُ حتميّة."""
    import struct
    chunks = b""
    for typ, px in (types or ICNS_TYPES):
        if px not in frames:
            raise GenError(f"لا إطارَ {px} لكتلة {typ}")
        png = _png_bytes(frames[px], optimize=True)
        chunks += typ.encode("ascii") + struct.pack(">I", len(png) + 8) + png
    return b"icns" + struct.pack(">I", len(chunks) + 8) + chunks


def encode_all(frames_by_rel):
    """ترميزُ ناتج build_frames إلى بايتات الملفّات (ICO وICNS وPNG وBMP وXPM)."""
    out = {}
    for rel, frames in frames_by_rel.items():
        if rel.endswith(".xpm"):
            out[rel] = frames.encode("ascii")
        elif rel.endswith(".icns"):
            out[rel] = _icns_bytes(frames, ICNS_DOC_TYPES if rel.startswith("filetypes/") else ICNS_TYPES)
        elif rel.endswith(".ico"):
            out[rel] = _ico_bytes(frames)
        elif rel.endswith(".bmp"):
            (size, im), = frames.items()
            out[rel] = _bmp_bytes(im, size)
        else:
            (_px, im), = frames.items()
            out[rel] = _png_bytes(im, optimize=rel.startswith("filetypes/"))
    return out


# نطاقُ المولِّد في assets/branding: كلُّ ملفٍّ نقطيٍّ هنا يولّده build_all، ويحرس check_icons ذلك.
OUTPUT_SCOPE = ("logo/", "windows/", "web/", "filetypes/", "linux/mihrab.xpm")
OUTPUT_SUFFIXES = (".png", ".ico", ".icns", ".bmp", ".xpm")


def _bmp_bytes(im, size):
    if im.size != size:
        raise GenError(f"صورة مثبِّت بمقاس {im.size} والمطلوب {size}")
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="BMP")
    return buf.getvalue()


def _tracked(out):
    """ملفّاتُ assets/branding المتعقَّبة في git (نسبيّةً) — أو None إن تعذّر السؤال."""
    import subprocess
    try:
        r = subprocess.run(["git", "ls-files", "-z", "--", "."], cwd=out, capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return {f for f in r.stdout.decode("utf-8").split("\0") if f}


def main():
    out = Path(__file__).parent
    if PIL.__version__ != PILLOW_REF:
        print(f"⚠️ Pillow {PIL.__version__} والأصولُ المرجعيّة بـ{PILLOW_REF}: قد تختلف إعادةُ التحجيم في بكسل، "
              f"فيُحمِّر CI (المثبَّتُ على {PILLOW_REF}). ثبّت الإصدار: pip install \"Pillow=={PILLOW_REF}\"")
    problems = [p for p in (_font_problem(n) for n in REQUIRED_FONTS) if p]
    try:
        if problems:
            # بلا الخطّ (أو بنسخةٍ أخرى منه) يُكتب ما لا يحتاجه، وتُترك أيقوناتُ الأنواع ذاتُ الرموز.
            # وإن تعمّدتَ ترقيةَ الخطّ: حدِّث FONT_SHA256 بالبصمة الجديدة ثمّ أعِد التوليد والتزم.
            assets = {r: d for r, d in build_all(text=False).items()
                      if not (r.startswith("filetypes/") and FILETYPES[r[10:].rsplit(".", 1)[0]])}
        else:
            assets = build_all()
    except GenError as e:
        sys.stderr.write(f"gen_ico.py: {e}\n")
        raise SystemExit(4)
    for rel, data in assets.items():
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    # ما في نطاق المولِّد ولم يُولَّد (نوعٌ حُذف أو نُقل إلى MAC_ONLY) يُحذف **إن كان متعقَّبًا في
    # git** — فلا يضيع عملٌ يدويٌّ لم يُلتزَم. وغيرُ المتعقَّب يُنبَّه عليه ولا يُمَسّ (والحارس يرفضه).
    if not problems:
        tracked = _tracked(out)
        for p in sorted(out.rglob("*")):
            rel = p.relative_to(out).as_posix()
            if not (p.is_file() and rel.startswith(OUTPUT_SCOPE) and p.suffix in OUTPUT_SUFFIXES) or rel in assets:
                continue
            if tracked is not None and rel in tracked:
                p.unlink()
                print(f"✗ حُذف {rel} (لم يعد يُولَّد)")
            else:
                print(f"⚠️ {rel} في نطاق المولِّد ولا يولّده، وليس متعقَّبًا — لم يُحذف (احذفه أو أعِد اسمه)")
    ft = [r for r in assets if r.startswith("filetypes/")]
    print(f"✓ {len(assets)} أصلًا: أيقونة التطبيق، والشعار، والبلاطات، وPWA، و"
          f"{len(INNO_BIG) + len(INNO_SMALL)} صورة مثبِّت، وXPM، و{len(ft)} ملفًّا لأيقونات الأنواع")
    if problems:
        sys.stderr.write("gen_ico.py: " + "؛ ".join(problems) + " — لم تُولَّد أيقوناتُ الأنواع ذاتُ الرموز.\n")
        raise SystemExit(3)


if __name__ == "__main__":
    main()
