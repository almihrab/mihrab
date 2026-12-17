# -*- coding: utf-8 -*-
"""L0-npm: افتراضُ npm.fetchOnlinePackageInfo في القشرة false [NPM-01]، يُقابَل بتعريف المفتاح في امتداد npm وبسطره
في network.json.

وفحصُ المرقِّع الذي يوقف به الإعدادُ كلَّ ما يتّصل بسجلّ npm انتقل إلى مرآته build/patch_npm_online_info.py
[TST-04]؛ وهذا الفحصُ ينتقل إلى مرآة `extensions/mihrab-shell/package.json` في الخطوة 6د (‏extensions/). يكتشفه
L0 (‏`_discover`) بلا سطرِ استيراد. وفحصُ المرقِّع يُشغَّل بـ`--module build.patch_npm_online_info`؛
و`--module npm_online` هذه الوحدةُ لا تلك.
"""
import copy
import json
import os
import re

from lint_checks._framework import ROOT, _read, check
from lint_checks.network import _SCOPE_NAMES, _net, _ts_properties

# ‏_SNAP و_KEY مكرَّران في build/patch_npm_online_info.py كي لا تستورد إحدى الوحدتين من الأخرى فيقترن
# `--changed` [TST-04].
_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")
_KEY = "npm.fetchOnlinePackageInfo"
# المنبعُ يحمي ما في restrictedConfigurations من مساحة عملٍ غيرِ موثوقة بهذا السطر وحدَه: لو غيّره لصارت الحمايةُ بلا أثر.
_RESTRICTED_READ = ("configuration.restrictedProperties = extension.description.capabilities?.untrustedWorkspaces?.supported === "
                    "'limited' ? extension.description.capabilities?.untrustedWorkspaces.restrictedConfigurations : undefined;")


def _npm_default_errors(defaults, npm_pkg, ext_point_ts, net):
    """أخطاءُ افتراض معلومات حزم npm: القشرةُ تضبط _KEY بـfalse، والمفتاحُ معرَّفٌ في امتداد npm بنطاقٍ تقبله
    افتراضاتُ الامتدادات وبلا disallowConfigurationDefault، واتّصالُ npm-package-info في network.json يقول إنّه
    مطفأٌ افتراضًا (‏on_request) ويُوقَف بـ_KEY. قيمٌ مقروءةٌ لا مسارات."""
    errs = []
    if defaults.get(_KEY) is not False:
        errs.append(f"`{_KEY}` = {defaults.get(_KEY)!r} لا False في extensions/mihrab-shell/package.json — "
                    "يعود ما تكتبه من أسماء الحزم يُرسَل إلى سجلّ npm بلا سؤال")
    allowed = re.search(r"const allowedScopes = \[(.*?)\];", ext_point_ts)
    allowed = set(re.findall(r"ConfigurationScope\.(\w+)", allowed.group(1))) if allowed else set()
    if not allowed:
        errs.append("لا ‏allowedScopes في configurationExtensionPoint.ts — تغيّر قبولُ افتراضات الامتدادات في المنبع؟ "
                    "اقرأه وحدِّث هذا الفحص")
    if _RESTRICTED_READ not in ext_point_ts:
        errs.append("configurationExtensionPoint.ts لم يعد يقرأ restrictedConfigurations من امتدادٍ «محدود» — حمايةُ الإعداد "
                    "في المجلّد غير الموثوق قد لا تعمل؛ اقرأه وحدِّث المرقِّعَ والحارس")
    prop = _ts_properties(npm_pkg).get(_KEY)
    if prop is None:
        errs.append(f"المنبعُ لم يعد يعرِّف `{_KEY}` في امتداد npm — افتراضُ القشرة يقع على مفتاحٍ لا يقرؤه أحد؛ "
                    "اقرأ onlineEnabled() في packageJSONContribution.ts وحدِّث القشرةَ وnetwork.json")
    else:
        scope = _SCOPE_NAMES.get(str(prop.get("scope", "window")), "WINDOW")
        if allowed and scope not in allowed:
            errs.append(f"`{_KEY}` صار بنطاق {scope} وافتراضاتُ الامتدادات لا تُقبل إلّا لـ{sorted(allowed)} — يحذف المنبعُ "
                        "افتراضَنا بتحذيرٍ في السجلّ فيعود الاتّصال")
        if prop.get("disallowConfigurationDefault"):
            errs.append(f"`{_KEY}` صار disallowConfigurationDefault — يحذف المنبعُ افتراضَنا فيعود الاتّصال")
    conn = [c for c in net.get("connections", []) if c.get("id") == "npm-package-info"]
    if len(conn) != 1:
        errs.append("لا اتّصالَ npm-package-info واحدًا في network.json — معلوماتُ حزم npm بلا سطرٍ يقولها للمستخدم")
    else:
        c = conn[0]
        if c.get("class") != "on_request":
            errs.append(f"npm-package-info في network.json صنفُه {c.get('class')!r} لا on_request — وهو مطفأٌ افتراضًا")
        if (c.get("source") or {}).get("setting") != [_KEY]:
            errs.append(f"npm-package-info في network.json مصدرُه {(c.get('source') or {}).get('setting')} لا [{_KEY}]")
        if c.get("off") != {"setting": _KEY, "value": False}:
            errs.append(f"npm-package-info في network.json يُوقَف بـ{c.get('off')} لا بـ`{_KEY}` = false")
    return errs


@check("معلوماتُ حزم npm مطفأةٌ افتراضًا: المفتاحُ في القشرة false، ويقبله المنبعُ من امتداد، وnetwork.json يقوله [NPM-01]",
       subject="extensions/mihrab-shell/package.json",
       reads=["network.json", "tests/apply/snapshot/extensions/npm/package.json",
              "tests/apply/snapshot/src/vs/workbench/api/common/configurationExtensionPoint.ts"])
def _npm_online_default():
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    npm_pkg = json.load(open(os.path.join(_SNAP, "extensions", "npm", "package.json"), encoding="utf-8"))
    ext_point_ts = _read(os.path.join(_SNAP, "src", "vs", "workbench", "api", "common",
                                      "configurationExtensionPoint.ts")).replace("\r\n", "\n")
    net = _net().load()
    errs = _npm_default_errors(defaults, npm_pkg, ext_point_ts, net)
    assert not errs, " · ".join(errs)

    def pkg_with(**change):
        p = copy.deepcopy(npm_pkg)
        conf = p["contributes"]["configuration"]
        for block in conf if isinstance(conf, list) else [conf]:
            if _KEY in block.get("properties", {}):
                if change.get("drop"):
                    del block["properties"][_KEY]
                else:
                    block["properties"][_KEY].update(change)
        return p

    def net_with(**change):
        n = copy.deepcopy(net)
        for c in n["connections"]:
            if c.get("id") == "npm-package-info":
                if change.get("drop"):
                    c["id"] = "npm-package-info-old"
                else:
                    c.update(change)
        return n
    base = (defaults, npm_pkg, ext_point_ts, net)
    cases = (
        ("الافتراضُ محذوف", ({k: v for k, v in defaults.items() if k != _KEY},) + base[1:], "يعود ما تكتبه"),
        ("الافتراضُ true", ({**defaults, _KEY: True},) + base[1:], "يعود ما تكتبه"),
        ("المنبعُ أسقط المفتاح", (defaults, pkg_with(drop=True), ext_point_ts, net), "لم يعد يعرِّف"),
        ("نطاقُ APPLICATION", (defaults, pkg_with(scope="application"), ext_point_ts, net), "بنطاق APPLICATION"),
        ("disallowConfigurationDefault", (defaults, pkg_with(disallowConfigurationDefault=True), ext_point_ts, net),
         "disallowConfigurationDefault"),
        ("المنبعُ غيّر قبولَ الافتراضات", (defaults, npm_pkg, ext_point_ts.replace(
            "const allowedScopes = [", "const permittedScopes = [", 1), net), "allowedScopes"),
        ("المنبعُ لم يعد يحمي", (defaults, npm_pkg, ext_point_ts.replace("restrictedConfigurations", "trustedOnly"), net),
         "لم يعد يقرأ restrictedConfigurations"),
        ("network.json بلا npm-package-info", (defaults, npm_pkg, ext_point_ts, net_with(drop=True)),
         "لا اتّصالَ npm-package-info"),
        ("صنفٌ automatic", (defaults, npm_pkg, ext_point_ts, net_with(**{"class": "automatic"})), "صنفُه"),
        ("مصدرٌ آخر", (defaults, npm_pkg, ext_point_ts, net_with(source={"setting": ["npm.other"], "inherited": True})),
         "مصدرُه"),
        ("إيقافٌ بفعل", (defaults, npm_pkg, ext_point_ts, net_with(off={"action": "x"})), "يُوقَف بـ"),
    )
    for label, args, frag in cases:
        e = _npm_default_errors(*args)
        assert any(frag in x for x in e), f"_npm_default_errors لا يعضّ على «{label}» ({e[:2]})"
    for sc in ("resource", "no-such-scope"):
        assert not _npm_default_errors(defaults, pkg_with(scope=sc), ext_point_ts, net), (
            f"_npm_default_errors يرفض نطاقَ {sc} الذي يقبله المنبع")
