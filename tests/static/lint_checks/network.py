# -*- coding: utf-8 -*-
"""اتّصالاتُ محراب الشبكيّة [NET-02]: ‏`network.json` سليمُ الشكل، وكلُّ مفتاح عنوانٍ نكتبه في product-overrides
وكلُّ ملفِّ امتدادٍ يتّصل بالشبكة مصنَّفٌ فيه مرّةً واحدة، وأصلُ كلِّ عنوانٍ من أصول اتّصاله.

لماذا: صفحةُ الخصوصيّة (‏`/privacy/`) تقول للمستخدم ما يتّصل به محراب وكيف يوقفه من هذا الملفّ، وستقوله صفحةُ المثبِّت. فعنوانٌ جديدٌ
في product.json، أو `fetch` جديدٌ في امتداد، يدخل بلا سطرٍ هنا يجعل ما نقوله ناقصًا ولا يحمرّ شيء. وما يرثه
البناءُ من المنبع ولا نكتبه لا يراه L0: يحرسه L2 على product.json المشحون بالقاعدة نفسِها (‏`build/lib/network.py`).

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد [TST-04]. وفحصُ تنزيل أنواع TypeScript [DEF-01] انتقل إلى مرآة القشرة
extensions/mihrab_shell/package_json.py، وهي تستورد `_net` من هنا.
"""
import glob
import importlib.util as _ilu
import json
import os
import sys

from lint_checks._framework import ROOT, _read, _urls_mod, check

# ‏product.json وكلُّ تجاوزٍ لمنصّة مكتبيّة (‏product.win32.json اليوم): ملفٌّ جديدٌ يُقرأ دون أن يُذكَر هنا. وتجاوزُ
# نسخة الويب (‏product.web*.json) خارجَه: network.json لنسخة المكتب وحدها.
OVERRIDES = tuple(sorted(os.path.relpath(p, ROOT).replace(os.sep, "/")
                         for p in glob.glob(os.path.join(ROOT, "product-overrides", "product*.json"))
                         if not os.path.basename(p).startswith("product.web")))
# ما يُبنى أو يُنزَّل في مجلّد امتداد (‏dist، out، node_modules) أو اختباراتُه (‏test): ليس شيفرةً تُشحن.
_NOT_SOURCE = {"node_modules", "dist", "out", "test"}
_SCRIPT_EXT = (".js", ".mjs", ".cjs", ".ts")
# جدولُ `_is_source`: ما يُفحص وما يُتخطّى — يحمرّ L0 إن صار التخطّي أوسعَ أو أضيق.
SOURCE_SAMPLES = (
    ("extensions/a/x.js", True),
    ("extensions/a/lib/x.mjs", True),
    ("extensions/a/x.cjs", True),
    ("extensions/a/x.ts", True),
    ("extensions/out/x.js", True),
    ("extensions/a/x.json", False),
    ("extensions/a/x.d.ts", False),
    ("extensions/a/x.test.js", False),
    ("extensions/a/x.test.ts", False),
    ("extensions/a/dist/web/x.js", False),
    ("extensions/a/out/x.js", False),
    ("extensions/a/test/x.js", False),
    ("extensions/a/node_modules/p/x.js", False),
)


def _is_source(rel):
    """شيفرةُ امتدادٍ تُشحن: ملفُّ نصٍّ برمجيٍّ لا تعريفُ أنواعٍ ولا اختبار، وليس في مجلّد بناءٍ أو اختبار."""
    name = rel.rsplit("/", 1)[-1]
    if not name.endswith(_SCRIPT_EXT) or name.endswith(".d.ts") or ".test." in name:
        return False
    return not (_NOT_SOURCE & set(rel.split("/")[2:-1]))
_NET = None


def _net():
    """‏`build/lib/network.py` يُحمَّل مرّةً، بلا `__pycache__` يكتبه في المستودع."""
    global _NET
    if _NET is None:
        _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec = _ilu.spec_from_file_location("_mihrab_network", os.path.join(ROOT, "build", "lib", "network.py"))
            _NET = _ilu.module_from_spec(spec)
            spec.loader.exec_module(_NET)
        finally:
            sys.dont_write_bytecode = _dwb
    return _NET


@check("اتّصالاتُ الشبكة: ‏network.json سليمُ الشكل، ولكلّ اتّصالٍ لا يطلبه المستخدم طريقةُ إيقاف [NET-02]",
       subject="network.json", reads=["urls.json", "build/lib/network.py"])
def _network_shape():
    N = _net()
    problems = N.shape_problems(N.load(), render=_urls_mod().render)
    assert not problems, "network.json: " + " · ".join(problems)


@check("اتّصالاتُ الشبكة: كلُّ مفتاح عنوانٍ في product-overrides مصنَّفٌ في network.json مرّةً واحدة، "
       "وأصلُه من أصول اتّصاله [NET-02]",
       subject="network.json", reads=["product-overrides", "urls.json", "build/lib/network.py"])
def _network_product_keys():
    N = _net()
    data = N.load()
    keys = {}
    for rel in OVERRIDES:
        with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as f:
            keys.update(N.url_keys(json.load(f)))
    assert keys, "لا مفاتيحَ عناوين في product-overrides — الحارسُ يقيس الهواء"
    problems, hits = N.classify(keys, data, include_inherited=False)
    inherited = {(tag, p) for tag, ps, inh in N.entries(data) if inh for p in ps}
    stale = ["%s ⇐ %s" % k for k, n in hits.items() if n == 0 and k not in inherited]
    if stale:
        problems.append("أنماطٌ لا يطابقها مفتاحٌ في product-overrides (حُذف المفتاح أو تغيّر اسمُه؛ "
                        "أو هو موروثٌ فعلِّمه inherited، داخلَ source في الاتّصال): " + "، ".join(stale))
    render = _urls_mod().render
    problems += N.origin_problems({k: render(v) for k, v in keys.items()}, data, render=render)
    assert not problems, " · ".join(problems)


def _extension_scripts():
    for p in sorted(glob.glob(os.path.join(ROOT, "extensions", "**", "*"), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        if _is_source(rel) and os.path.isfile(p):
            yield rel


# ‏يقرأ شيفرةَ الامتدادات كلَّها ولا يصرّح بمجلّدها: ‏`--where extensions/<امتداد>` يدلّ على فحوص ذلك الامتداد
# وحدها، وهذا الفحصُ يجده اسمُه (‏`--where network`).
@check("اتّصالاتُ الشبكة: كلُّ ملفِّ امتدادٍ يتّصل بالشبكة مصنَّفٌ في network.json [NET-02]",
       subject="network.json", reads=["build/lib/network.py"])
def _network_extensions():
    N = _net()
    wrong = [s for s, want in N.NET_CALL_SAMPLES if bool(N.NET_CALL.search(s)) != want]
    assert not wrong, "نمطُ نداء الشبكة (‏NET_CALL) يخالف جدولَه (‏NET_CALL_SAMPLES): " + " · ".join(wrong)
    wrong = [r for r, want in SOURCE_SAMPLES if _is_source(r) != want]
    assert not wrong, "تخطّي ملفّات الامتدادات (‏_is_source) يخالف جدولَه (‏SOURCE_SAMPLES): " + " · ".join(wrong)
    listed = N.extension_sources(N.load())
    dup = sorted({r for r in listed if listed.count(r) > 1})
    assert not dup, "ملفُّ امتدادٍ مذكورٌ في أكثرَ من اتّصال: " + "، ".join(dup)
    calling = [rel for rel in _extension_scripts() if N.NET_CALL.search(_read(os.path.join(ROOT, rel)))]
    assert calling, "لا ملفَّ امتدادٍ يتّصل بالشبكة — نمطُ النداء (‏NET_CALL) لم يعد يرى fetch، فالحارسُ يقيس الهواء"
    missing = [r for r in calling if r not in listed]
    assert not missing, ("ملفّاتُ امتدادٍ تتّصل بالشبكة ولا يذكرها network.json (‏source.extension): "
                         + "، ".join(missing))
    for rel in listed:
        path = os.path.join(ROOT, *rel.split("/"))
        assert os.path.isfile(path), "network.json يذكر ملفَّ امتدادٍ غيرَ موجود: %s" % rel
        assert N.NET_CALL.search(_read(path)), "network.json يذكر %s مصدرَ اتّصال، ولا نداءَ شبكةٍ فيه" % rel
