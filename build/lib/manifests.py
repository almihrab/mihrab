# -*- coding: utf-8 -*-
"""تحميلُ مانيفستَي محراب من مساريهما — موضعٌ واحدٌ يمرّ منه كلُّ قارئ.

- `patches(root)`: مانيفست الرُّقَع، `patches/manifest.py` (الطبقة الثالثة).
- `branding(root)`: جداولُ أصول الهويّة، `assets/branding/manifest.py`.

الملفّان باسمٍ واحد، فلا يُستورد أيٌّ منهما بـ`import manifest` من `sys.path`: اسمٌ عامٌّ كهذا
يسبقه أيُّ `manifest.py` في المسار، وإدراجُ `patches/` في المسار يجعل ما فيه قابلًا للاستيراد
قبل `build/`. فيُحمَّل كلٌّ من مساره باسمٍ لا يتكرّر، ونسخةً جديدةً في كلّ نداء. ويحرس L0
(‏`_manifest_homes`) أنّ ما حُمِّل هو الملفُّ المقصود، وأنّ كلَّ قارئٍ يمرّ من هنا:

    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    import manifests
    M = manifests.patches(ROOT)
    B = manifests.branding(ROOT)
"""
import importlib.util
import os
import sys


def _load(path, name):
    # لا `__pycache__` بجانب المانيفستين ولا في build/lib: نمطُ `_urls_mod` في L0 نفسُه.
    dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = dwb
    return mod


def patches(root):
    """مانيفست الرُّقَع: المرقِّعاتُ وأهدافُها، ورُقَعُ المنبع، والأوراقُ الثلاث."""
    return _load(os.path.join(root, "patches", "manifest.py"), "patches_manifest")


def branding(root):
    """جداولُ أصول الهويّة (‏`BRANDING_*`)."""
    return _load(os.path.join(root, "assets", "branding", "manifest.py"), "branding_manifest")
