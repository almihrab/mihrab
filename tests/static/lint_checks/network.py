# -*- coding: utf-8 -*-
"""اتّصالاتُ محراب الشبكيّة [NET-02]: ‏`network.json` سليمُ الشكل، وكلُّ مفتاح عنوانٍ نكتبه في product-overrides
وكلُّ ملفِّ امتدادٍ يتّصل بالشبكة مصنَّفٌ فيه مرّةً واحدة، وأصلُ كلِّ عنوانٍ من أصول اتّصاله.

لماذا: صفحةُ الخصوصيّة والمثبِّت سيقولان للمستخدم ما يتّصل به محراب وكيف يوقفه، من هذا الملفّ. فعنوانٌ جديدٌ
في product.json، أو `fetch` جديدٌ في امتداد، يدخل بلا سطرٍ هنا يجعل ما نقوله ناقصًا ولا يحمرّ شيء. وما يرثه
البناءُ من المنبع ولا نكتبه لا يراه L0: يحرسه L2 على product.json المشحون بالقاعدة نفسِها (‏`build/lib/network.py`).

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد [TST-04].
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


# ── تنزيلُ أنواع TypeScript مطفأٌ افتراضًا [DEF-01]: مفتاحان في قشرة محراب، لأنّ المنبعَ لا يقرأ الموحَّدَ إلّا إن ضبطه
# المستخدمُ (‏readUnifiedConfig) ويرجع إلى القديم. وعقودُ L1 (‏patches/manifest.py) تقيس سطرَي القراءة والرجوع وأثرَ
# الإطفاء في spawner.ts على شجرة كلّ نظام؛ وهنا يُقاس أنّ المفتاحين معرَّفان في امتداد المنبع ويقبل افتراضَ امتدادٍ لهما.
_ATA_OLD, _ATA_NEW = "typescript.disableAutomaticTypeAcquisition", "js/ts.tsserver.automaticTypeAcquisition.enabled"
_ATA_WANT = {_ATA_OLD: True, _ATA_NEW: False}
# ‏readUnifiedConfig لا يرجع إلى _ATA_OLD مباشرةً: يقرأ أوّلًا هذا المفتاحَ في قسم typescript (‏fallbackSection)، ولا يبلغ
# القديمَ إلّا إن لم يُعرَّف. وللمنبع مثلُه في نسخة الويب (‏typescript.tsserver.web.typeAcquisition.enabled، افتراضُه true):
# فلو عرّفه للمكتب بافتراض true لعاد التنزيلُ ولم يُقرأ افتراضُنا القديم، وكلُّ عقدٍ أخضر.
_ATA_ALIAS = "typescript.tsserver.automaticTypeAcquisition.enabled"
# نطاقاتُ package.json بأسماء ConfigurationScope التي تعدّها allowedScopes (‏configurationExtensionPoint.ts). والمنبعُ
# يجعل الغائبَ وما لا يعرفه WINDOW (‏parseScope)، فكذلك هنا.
_SCOPE_NAMES = {"application": "APPLICATION", "machine": "MACHINE", "window": "WINDOW", "resource": "RESOURCE",
                "language-overridable": "LANGUAGE_OVERRIDABLE", "machine-overridable": "MACHINE_OVERRIDABLE"}


def _ts_properties(ts_pkg):
    conf = ts_pkg.get("contributes", {}).get("configuration", [])
    props = {}
    for block in conf if isinstance(conf, list) else [conf]:
        props.update(block.get("properties", {}))
    return props


def _type_acquisition_errors(defaults, ts_pkg, ext_point_ts, net):
    """أخطاءُ افتراض تنزيل الأنواع: القشرةُ تضبط المفتاحين بقيمتَي الإطفاء، والمفتاحان معرَّفان في
    extensions/typescript-language-features/package.json بنطاقٍ تقبله افتراضاتُ الامتدادات وبلا disallowConfigurationDefault،
    ولا يعرّف المنبعُ المفتاحَ الوسيط _ATA_ALIAS (وإن عرّفه فالقشرةُ تطفئه كذلك)، واتّصالُ ts-types في network.json يذكرهما
    مصدرًا ويوقفه الموحَّدُ. قيمٌ مقروءةٌ لا مسارات."""
    import re
    errs = []
    for key, want in _ATA_WANT.items():
        if defaults.get(key) is not want:
            errs.append(f"`{key}` = {defaults.get(key)!r} لا {want!r} في extensions/mihrab-shell/package.json — "
                        + ("يعود npm يُنزِّل الأنواعَ بلا سؤال" if key == _ATA_OLD
                           else "تقول صفحةُ الإعدادات «مفعَّل» والميزةُ مطفأة"))
    allowed = re.search(r"const allowedScopes = \[(.*?)\];", ext_point_ts)
    allowed = set(re.findall(r"ConfigurationScope\.(\w+)", allowed.group(1))) if allowed else set()
    if not allowed:
        errs.append("لا ‏allowedScopes في configurationExtensionPoint.ts — تغيّر قبولُ افتراضات الامتدادات في المنبع؟ "
                    "اقرأه وحدِّث هذا الفحصَ وعقدَه")
    props = _ts_properties(ts_pkg)
    for key in list(_ATA_WANT) + ([_ATA_ALIAS] if _ATA_ALIAS in props else []):
        prop = props.get(key)
        if prop is None:
            errs.append(f"المنبعُ لم يعد يعرِّف `{key}` في امتداد TypeScript — افتراضُ القشرة يقع على مفتاحٍ لا يقرؤه "
                        "أحد؛ اقرأ readDisableAutomaticTypeAcquisition في المنبع وحدِّث القشرةَ وnetwork.json")
            continue
        scope = _SCOPE_NAMES.get(str(prop.get("scope", "window")), "WINDOW")
        if allowed and scope not in allowed:
            errs.append(f"`{key}` صار بنطاق {scope} وافتراضاتُ الامتدادات لا تُقبل إلّا لـ{sorted(allowed)} — يحذف المنبعُ "
                        "افتراضَنا بتحذيرٍ في السجلّ فيعود التنزيل (يحتاج رقعةً لا configurationDefaults)")
        if prop.get("disallowConfigurationDefault"):
            errs.append(f"`{key}` صار disallowConfigurationDefault — يحذف المنبعُ افتراضَنا فيعود التنزيل")
    if _ATA_ALIAS in props and defaults.get(_ATA_ALIAS) is not False:
        errs.append(f"المنبعُ صار يعرّف `{_ATA_ALIAS}` (افتراضُه {props[_ATA_ALIAS].get('default')!r}) — ‏readUnifiedConfig يقرؤه قبل "
                    f"المفتاح القديم، فيعود التنزيلُ ولا يُقرأ افتراضُنا؛ اضبطه false في القشرة وفي network.json")
    conn = [c for c in net.get("connections", []) if c.get("id") == "ts-types"]
    if len(conn) != 1:
        errs.append("لا اتّصالَ ts-types واحدًا في network.json — تنزيلُ الأنواع بلا سطرٍ يقوله للمستخدم")
    else:
        src = (conn[0].get("source") or {}).get("setting") or []
        want_src = sorted(set(_ATA_WANT) | ({_ATA_ALIAS} & set(props)))
        if sorted(src) != want_src:
            errs.append(f"ts-types في network.json مصدرُه {src} لا المفاتيحُ التي يقرؤها المنبع {want_src}")
        if conn[0].get("off") != {"setting": _ATA_NEW, "value": False}:
            errs.append(f"ts-types في network.json يُوقَف بـ{conn[0].get('off')} لا بـ`{_ATA_NEW}` = false — "
                        "المفتاحُ الذي يراه المستخدمُ في صفحة الإعدادات")
    return errs


@check("تنزيلُ أنواع TypeScript مطفأٌ افتراضًا: المفتاحان في القشرة بقيمتَي الإطفاء، ويقبلهما المنبعُ من امتداد، "
       "وnetwork.json يقولهما [DEF-01]",
       subject="extensions/mihrab-shell/package.json",
       reads=["network.json", "tests/apply/snapshot/extensions/typescript-language-features/package.json",
              "tests/apply/snapshot/src/vs/workbench/api/common/configurationExtensionPoint.ts"])
def _type_acquisition_default():
    """في المنبع يشغّل محرّرُ JavaScript برنامجَ npm فيُنزِّل حزمَ ‎@types‎ بلا سؤال (قِيس 17 اتّصالًا على 1.143.18337).
    والقشرةُ تطفئه بمفتاحين، ولا مرقِّعَ يمسّه: لو أعاد المنبعُ تسميةَ مفتاحٍ أو منع افتراضَه لعاد التنزيلُ بصمت."""
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    ts_pkg = json.load(open(os.path.join(snap, "extensions", "typescript-language-features", "package.json"),
                            encoding="utf-8"))
    ext_point_ts = _read(os.path.join(snap, "src", "vs", "workbench", "api", "common",
                                      "configurationExtensionPoint.ts")).replace("\r\n", "\n")
    net = _net().load()
    base = (defaults, ts_pkg, ext_point_ts, net)
    errs = _type_acquisition_errors(*base)
    assert not errs, " · ".join(errs)
    # اختبارٌ ذاتيّ: كلُّ عطبٍ واقعيٍّ يُحمِّر.
    import copy

    def pkg_alias(default):
        p = copy.deepcopy(ts_pkg)
        conf = p["contributes"]["configuration"]
        block = next(b for b in (conf if isinstance(conf, list) else [conf]) if _ATA_OLD in b.get("properties", {}))
        block["properties"][_ATA_ALIAS] = {"type": "boolean", "default": default, "scope": "window"}
        return p

    def pkg_with(key, **change):
        p = copy.deepcopy(ts_pkg)
        conf = p["contributes"]["configuration"]
        for block in conf if isinstance(conf, list) else [conf]:
            if key in block.get("properties", {}):
                if change.get("drop"):
                    del block["properties"][key]
                else:
                    block["properties"][key].update(change)
        return p

    def net_with(**change):
        n = copy.deepcopy(net)
        for c in n["connections"]:
            if c.get("id") == "ts-types":
                if change.get("drop"):
                    c["id"] = "ts-types-old"
                else:
                    c.update(change)
        return n
    cases = (
        ("القديمُ محذوف", ({k: v for k, v in defaults.items() if k != _ATA_OLD}, ts_pkg, ext_point_ts, net), "يعود npm"),
        ("القديمُ false", ({**defaults, _ATA_OLD: False}, ts_pkg, ext_point_ts, net), "يعود npm"),
        ("الموحَّدُ true", ({**defaults, _ATA_NEW: True}, ts_pkg, ext_point_ts, net), "«مفعَّل»"),
        ("المنبعُ أسقط القديم", (defaults, pkg_with(_ATA_OLD, drop=True), ext_point_ts, net), "لم يعد يعرِّف"),
        ("نطاقُ APPLICATION", (defaults, pkg_with(_ATA_OLD, scope="application"), ext_point_ts, net), "بنطاق APPLICATION"),
        ("disallowConfigurationDefault", (defaults, pkg_with(_ATA_NEW, disallowConfigurationDefault=True), ext_point_ts,
                                          net), "disallowConfigurationDefault"),
        ("المنبعُ عرّف المفتاحَ الوسيط", (defaults, pkg_alias(True), ext_point_ts, net), "قبل المفتاح القديم، فيعود"),
        ("المنبعُ غيّر قبولَ الافتراضات", (defaults, ts_pkg, ext_point_ts.replace(
            "const allowedScopes = [", "const permittedScopes = [", 1), net), "allowedScopes"),
        ("network.json بلا ts-types", (defaults, ts_pkg, ext_point_ts, net_with(drop=True)), "لا اتّصالَ ts-types"),
        ("مصدرٌ بمفتاحٍ واحد", (defaults, ts_pkg, ext_point_ts, net_with(
            source={"setting": [_ATA_OLD], "inherited": True})), "مصدرُه"),
        ("إيقافٌ بالمفتاح القديم", (defaults, ts_pkg, ext_point_ts, net_with(
            off={"setting": _ATA_OLD, "value": True})), "يُوقَف بـ"),
    )
    for label, args, frag in cases:
        e = _type_acquisition_errors(*args)
        assert any(frag in x for x in e), f"_type_acquisition_errors لا يعضّ على «{label}» ({e[:2]})"
    # والمفتاحُ الوسيطُ معرَّفًا: القشرةُ تطفئه وnetwork.json يذكره ⇒ سليم؛ ونسيانُه في المصدر يُحمِّر.
    alias_defaults = {**defaults, _ATA_ALIAS: False}
    alias_src = {"setting": sorted(set(_ATA_WANT) | {_ATA_ALIAS}), "inherited": True}
    assert not _type_acquisition_errors(alias_defaults, pkg_alias(True), ext_point_ts, net_with(source=alias_src)), (
        "_type_acquisition_errors يرفض المفتاحَ الوسيطَ مطفأً في القشرة ومذكورًا في network.json")
    e = _type_acquisition_errors(alias_defaults, pkg_alias(True), ext_point_ts, net)
    assert any("مصدرُه" in x for x in e), f"_type_acquisition_errors لا يعضّ على مفتاحٍ وسيطٍ غائبٍ عن المصدر ({e[:2]})"
    # ونطاقٌ مسموحٌ لا يُحمِّر، ولا نطاقٌ لا يعرفه المنبع (يجعله WINDOW).
    for sc in ("resource", "no-such-scope"):
        assert not _type_acquisition_errors(defaults, pkg_with(_ATA_OLD, scope=sc), ext_point_ts, net), (
            f"_type_acquisition_errors يرفض نطاقَ {sc} الذي يقبله المنبع")
