# -*- coding: utf-8 -*-
"""حسابُ التباين المشترك بين L0-6 (طبقة CSS) وL0-8ب (تباينُ السمتين) وحارسِ ورقة الزجاج [TST-04].

مساعدٌ بلا فحوص: تستورده نقطةُ الدخول ما دام فيها قسمٌ يستعمله، ثمّ وحداتُ الموضوع حين تُنقَل.
منقولٌ من lint_patchers.py كما هو.
"""

# ‏WCAG 2.1 معيار 1.4.3 لنصّ عاديّ صغير (كود المحرّر كلّه كذلك).
AA_MIN = 4.5


def _srgb_to_lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _parse_hex(h):
    """‏#RRGGBB → (r,g,b) بايتات. يرفض ما عداه (الشفافيّة #RRGGBBAA غير مدعومة هنا)."""
    h = h.lstrip("#")
    assert len(h) == 6, f"لون غير سداسيّ صريح: #{h}"
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _luminance(h):
    r, g, b = (_srgb_to_lin(c) for c in _parse_hex(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(fg, bg):
    a, b = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def colors_of(td):
    return td.get("colors", {})


# ‏منقولان من css_layer.py [TST-04]: مزجُ اللونين كما يفعل المتصفّح، وحدُّ تباين غير النصّ.
def _mix_hex(a, b, t):
    """`color-mix(in srgb, a t, b)` على قناة sRGB نفسِها كما يفعل المتصفّح."""
    ca, cb = _parse_hex(a), _parse_hex(b)
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02X}" for x, y in zip(ca, cb))


AA_NON_TEXT = 3.0
