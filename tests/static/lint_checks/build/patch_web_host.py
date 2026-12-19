# -*- coding: utf-8 -*-
"""فحوصُ ‏`build/patch_web_host.py`، مرقِّعِ مضيف الويب: جدولُ أيقوناته = BRANDING_WEB_ICONS، موجودةٌ وبمقاسها وبنيتها.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_web_host` (ثانية)،
و`--where build/patch_web_host.py` يسرده.
"""
import os

from lint_checks._framework import B, BUILD, ROOT, _read, check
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
