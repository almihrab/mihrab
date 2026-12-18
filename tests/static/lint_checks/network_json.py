# -*- coding: utf-8 -*-
"""فحوصُ ‏`network.json`، ملفِّ اتّصالات محراب الشبكيّة [NET-02، NET-SETTINGS]: سليمُ الشكل، وكلُّ مفتاح عنوانٍ نكتبه في
product-overrides وكلُّ ملفِّ امتدادٍ يتّصل بالشبكة مصنَّفٌ فيه مرّةً واحدة وأصلُ كلِّ عنوانٍ من أصول اتّصاله، وكلُّ إعدادٍ
موسومٍ usesOnlineServices في المنبع يذكره أو يذكر سببَه `_ACCOUNTED` أدناه.

لماذا: صفحةُ الخصوصيّة (‏`/privacy/`) تقول للمستخدم ما يتّصل به محراب وكيف يوقفه من هذا الملفّ، وتقوله صفحةُ الخصوصيّة في مثبِّت ويندوز (‏`build/patch_installer_privacy.py`).
فعنوانٌ جديدٌ في product.json، أو `fetch` جديدٌ في امتداد، يدخل بلا سطرٍ هنا يجعل ما نقوله ناقصًا ولا يحمرّ شيء. وما يرثه
البناءُ من المنبع ولا نكتبه لا يراه L0: يحرسه L2 على product.json المشحون بالقاعدة نفسِها (‏`build/lib/network.py`).

مرآةُ network.json في الجذر [TST-04]: الفحوصُ الثلاثةُ الأولى من network.py، وحسابُ إعدادات المنبع من online_settings.py،
فحُذفت الوحدتان. و`_net` في المساعد _network.py، تستورده هذه الوحدةُ ومرآةُ القشرة (‏DEF-01 وNPM-01). يكتشفها L0
(‏`_discover`) بلا سطرِ استيراد. تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module network_json`
(بضعُ ثوانٍ)، و`--where network.json` يسردها.
"""
import glob
import importlib.util as _ilu
import json
import os
import re
import sys

from lint_checks._framework import M, ROOT, _read, _urls_mod, check
from lint_checks._network import _net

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


# ── إعداداتُ المنبع التي تتّصل [NET-SETTINGS] (من online_settings.py)
# كلُّ إعدادٍ موسومٍ usesOnlineServices في المنبع محسوبٌ مرّةً واحدة: إمّا اتّصالٌ في network.json يسمّيه
# (‏source.setting أو off.setting)، وإمّا سطرٌ في `_ACCOUNTED` أدناه بسببه.
#
# لماذا: صفحةُ الخصوصيّة تقول ما يتّصل به محراب من network.json. والمنبعُ يضيف إعداداتٍ تتّصل كلَّ شهر؛ فإعدادٌ
# جديدٌ لا يُسأل عنه يجعل ما نقوله ناقصًا ولا يحمرّ شيء. وما لا يتّصل في محراب (خدمتُه بلا عنوانٍ في product.json، أو هو
# معدِّلٌ لاتّصالٍ آخر) لا يُعرض على المستخدم: سببُه هنا للمراجِع وحده، لا في network.json.
#
# يقرأ ثلاثة: شجرةَ VSCodium لكلّ نظامٍ من اللقطة (‏tests/apply/snapshot) — ما يُبنى لا VS Code النقيّ، فـVSCodium يضيف
# إعداداتٍ موسومة (‏extensions.excludeUnsafes مثلًا) — ويقيس فيها افتراضَ ما يوقف اتّصالًا؛ وجردَ الوسم في اللقطة
# (‏online_tags.json، يكتبه refresh_snapshot): ملفٌّ جديدٌ يحمله ليس في الجدولين يحمرّ هنا في CI؛ وما تُدخله رُقَعُنا
# (‏patches/core). وL1 بمنبعٍ محضَّر يقيس أنّ الجردَ حديث. وما لا يحمل الوسمَ أصلًا، أو يُدخله سطرُ sed أو مرقِّعٌ في build/،
# لا يراه هذا: يراه اختبارُ الشبكة الحيّ (‏tests/runtime/network.live.mjs، على ويندوز) إن وقع في سيناريوهاته إلى أصلٍ
# غيرِ مذكورٍ لصنفٍ مسموح.
TAG = "usesOnlineServices"
_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")

# ‏(الاتّصالُ في network.json الذي يخصّه أو None، والسبب). المعدِّلُ يسمّي اتّصالَه: يُفحص أنّه موجود.
_ACCOUNTED = {
    "json.schemaDownload.trustedDomains": (
        "json-schemas", "يحدّد المواقعَ التي تُنزَّل منها المخطّطاتُ بلا سؤال، ويذكره نصُّ json-schemas."),
    "extensions.autoUpdate": (
        "extension-updates", "يثبّت ما يجده الفحصُ الذي يشغّله extensions.autoCheckUpdates (‏eventuallyCheckForUpdates)، "
        "فإطفاءُ الفحص يوقفه."),
    "extensions.showRecommendationsOnlyOnDemand": (
        "extension-gallery", "يُسكت تنبيهاتِ الاقتراحات؛ لا يتّصل بنفسه."),
    "extensions.gallery.serviceUrl": (
        "extension-gallery", "عنوانُ معرضٍ بديلٍ مخفيّ (‏included: false) تضعه سياسةُ مؤسّسة: يغيّر وجهةَ extension-gallery."),
    "extensions.requestTimeout": ("extension-gallery", "مهلةُ طلبات المعرض؛ لا يتّصل بنفسه."),
    "extensions.minReleaseAge": ("extension-updates", "يؤخّر تثبيتَ تحديث الامتداد حتّى يمضي على نشره عددُ ساعاته؛ لا يتّصل بنفسه."),
    "network.meteredConnection": (None, "يوقف اتّصالاتٍ أخرى على الاتّصال المحدود؛ لا يتّصل بنفسه."),
    "git.autofetch": (None, "مطفأٌ افتراضًا؛ إن شغّله المستخدمُ جلب git من خوادم مستودعه التي يضبطها هو، لا من طرفٍ يختاره "
                            "محراب. وامتدادُ git لا يعمل في مجلّدٍ غير موثوق (‏untrustedWorkspaces: false)."),
    "chat.mcp.gallery.serviceUrl": (None, "مخفيّ (‏included: false) تضعه سياسةُ مؤسّسة؛ ومعرضُ MCP بلا mcpGallery في "
                                          "product.json غيرُ متاح (‏mcpGalleryManifestService)."),
    "telemetry.telemetryLevel": (None, "لا مستقبِلَ للقياس: product.json بلا aiConfig (‏sharedProcessMain)."),
    "telemetry.enableTelemetry": (None, "المفتاحُ القديمُ لـtelemetry.telemetryLevel؛ لا مستقبِلَ للقياس."),
    "telemetry.enableCrashReporter": (None, "لا رفعَ للأعطال: product.json بلا appCenter (‏configureCrashReporter)."),
    "workbench.enableExperiments": (None, "لا تجارب: product.json بلا tasConfig (‏experimentsEnabled). وعليه يقوم «مطفأٌ افتراضًا» في "
                                           "post-install-info: ‏update.showPostInstallInfo بعلامة experiment: auto."),
    "settingsSync.keybindingsPerPlatform": (None, "مزامنةُ الإعدادات بلا خادم: product.json بلا configurationSync.store."),
    "settingsSync.ignoredExtensions": (None, "مزامنةُ الإعدادات بلا خادم: product.json بلا configurationSync.store."),
    "settingsSync.ignoredSettings": (None, "مزامنةُ الإعدادات بلا خادم: product.json بلا configurationSync.store."),
    "workbench.experimental.cloudChanges.autoStore": (None, "التغييراتُ السحابيّة بلا خادم: product.json بلا editSessions.store."),
    "workbench.cloudChanges.autoResume": (None, "التغييراتُ السحابيّة بلا خادم: product.json بلا editSessions.store."),
    "workbench.cloudChanges.continueOn": (None, "التغييراتُ السحابيّة بلا خادم: product.json بلا editSessions.store."),
    "workbench.experimental.cloudChanges.partialMatches.enabled": (
        None, "التغييراتُ السحابيّة بلا خادم: product.json بلا editSessions.store."),
    "workbench.welcomePage.extraAnnouncements": (
        None, "يضيفه VSCodium لجلب إعلانات لوح الترحيب، ويحذفه build/patch_welcome_announcements.py مع الجلب [SIGN-04]."),
    "workbench.settings.enableNaturalLanguageSearch": (
        "copilot", "البحثُ بلغةٍ طبيعيّة يمرّ بامتداد Copilot وحده (‏IAiSettingsSearchService)، فيقع تحت اتّصاله."),
}

_TAG_LINE = re.compile(r"""['"]%s['"]""" % TAG)
_CONTAINER = re.compile(r"""^\s*['"]?(tags|keywords)['"]?\s*:""")
_OWNER = re.compile(r"""^\s*(\[[A-Za-z_][A-Za-z0-9_]*\]|'[^']+'|"[^"]+")\s*:\s*\{""")


def _indent(line):
    return len(line) - len(line.lstrip())


def tagged_owners(text):
    """[المفتاحُ كما يُكتب] لكلّ وسمٍ في النصّ: أقربُ خاصّيّةٍ قبله أقلُّ إزاحةً من قائمة الوسوم (‏tags أو keywords) —
    فخاصّيّةٌ أختٌ لها (‏"default": {) لا تُحسب. ووسمٌ لا قائمةَ له أو لا مالكَ ⇒ None."""
    lines = text.replace("\r\n", "\n").split("\n")
    out = []
    for n, line in enumerate(lines):
        if not _TAG_LINE.search(line):
            continue
        lvl = None
        for i in range(n, max(-1, n - 8), -1):
            if _CONTAINER.match(lines[i]):
                lvl = _indent(lines[i])
                break
        owner = None
        if lvl is not None:
            for i in range(n - 1, max(-1, n - 80), -1):
                m = _OWNER.match(lines[i])
                if m and _indent(lines[i]) < lvl:
                    owner = m.group(1)
                    break
        out.append(owner)
    return out


_DEFAULT = re.compile(r"""^\s*['"]?default['"]?\s*:\s*(.*?)\s*,?\s*$""")
# ‏قيمةٌ حرفيّة وحدها: تعبيرٌ (‏isWeb ? …، TelemetryConfiguration.ON) لا يُعرف ما يُشحن منه، فلا يُقرأ افتراضًا.
_LITERAL = re.compile(r"""^(true|false|'[^']*'|"[^"]*"|-?\d+)$""")
_SCOPE = re.compile(r"""^\s*['"]?scope['"]?\s*:\s*(?:ConfigurationScope\.)?['"]?([\w-]+)""")
# ‏النطاقاتُ التي يقبل VS Code افتراضَ امتدادٍ لها (‏allowedScopes في configurationExtensionPoint.ts): لغيرها يُحذف
# افتراضُ القشرة بتحذيرٍ في السجلّ ويبقى افتراضُ المنبع.
_SHELL_SCOPES = {"window", "resource", "machine-overridable", "language-overridable"}
_ALLOWED_SCOPES_LINE = ("const allowedScopes = [ConfigurationScope.MACHINE_OVERRIDABLE, ConfigurationScope.WINDOW, "
                        "ConfigurationScope.RESOURCE, ConfigurationScope.LANGUAGE_OVERRIDABLE];")


def owner_default(text, token):
    """(الافتراض، النطاق) للإعداد الذي يُكتب مفتاحُه `token` في النصّ، من خاصّيّات كتلته بإزاحتها (‏`default` لخاصّيّةٍ أعمقَ
    كـpolicy لا يُحسب). الافتراضُ True/False/نصٌّ/عدد، أو None إن غاب أو كان تعبيرًا؛ والنطاقُ بأسماء package.json
    (‏application، machine-overridable…) و"window" إن غاب، كما يجعله المنبع (‏parseScope)."""
    lines = text.replace("\r\n", "\n").split("\n")
    for n, line in enumerate(lines):
        m = _OWNER.match(line)
        if not m or m.group(1) != token:
            continue
        base, inner, value, scope = _indent(line), None, None, "window"
        for nxt in lines[n + 1:]:
            if not nxt.strip():
                continue
            ind = _indent(nxt)
            if ind <= base:
                break
            inner = ind if inner is None else inner
            if ind != inner:
                continue
            d, s = _DEFAULT.match(nxt), _SCOPE.match(nxt)
            if d and _LITERAL.match(d.group(1)):
                v = d.group(1)
                value = {"true": True, "false": False}.get(v, v[1:-1] if v[:1] in "'\"" else v)
            if s:
                scope = s.group(1).lower().replace("_", "-")
        return value, scope
    return None, None


def _default_errors(texts, table, net, shell_defaults):
    """افتراضُ كلِّ إعدادٍ يوقف اتّصالًا (‏off.setting) من الجدول، كما يراه المستخدم (قشرةُ محراب ثمّ المنبع): ‏on_request
    «مطفأٌ افتراضًا» فافتراضُه قيمةُ الإيقاف؛ وautomatic «يقع بلا سؤال» فافتراضُه غيرُها. وإلّا فـnetwork.json يقول غيرَ ما
    يُشحن — مثلًا علامةُ experiment في المنبع قلبت الافتراض."""
    owner = {k: (rel, tok) for rel, pairs in table.items() for tok, k in pairs}
    errs = []
    for c in net.get("connections", []):
        off = c.get("off") or {}
        k = off.get("setting")
        if k not in owner or c.get("class") not in ("on_request", "automatic"):
            continue
        rel, tok = owner[k]
        value, scope = owner_default(texts.get(rel) or "", tok)
        where = rel
        if k in shell_defaults:
            if scope not in _SHELL_SCOPES:
                errs.append(f"{c.get('id')}: قشرةُ محراب تضبط افتراضَ `{k}` ونطاقُه {scope}: يتجاهله VS Code "
                            "(‏allowedScopes في configurationExtensionPoint.ts) فيبقى افتراضُ المنبع — يحتاج رقعة")
                continue
            value, where = shell_defaults[k], "قشرةُ محراب"
        if value is None:
            errs.append(f"{c.get('id')}: لا افتراضَ مقروءًا لـ`{k}` في {rel} — اقرأه وحدِّث owner_default")
        elif (value == off.get("value")) != (c.get("class") == "on_request"):
            errs.append(f"{c.get('id')} ({c.get('class')}): افتراضُ `{k}` = {value!r} ({where}) وقيمةُ إيقافه "
                        f"{off.get('value')!r} — network.json يقول غيرَ ما يُشحن")
    return errs


def _stamp_errors(inv, vscodium_commit, vscode_commit):
    """جردُ اللقطة من الإيداعين المثبَّتين في upstream.json، وإلّا فهو من غير ما يُبنى (ترقيةٌ بأداةٍ قديمة، أو تحريرٌ باليد)
    ويخضرّ L0 على جردٍ لا يصف ما يُبنى."""
    errs = []
    for key, want in (("vscodium_commit", vscodium_commit), ("vscode_commit", vscode_commit)):
        if not want or inv.get(key) != want:
            errs.append(f"جردُ اللقطة ({key} = {str(inv.get(key))[:12]}) ليس من المثبَّت في upstream.json ({str(want)[:12]}) — "
                        "شغّل tests/apply/refresh_snapshot.py")
    return errs


def _vscodium_air_errors(tree, pristine, inv):
    """ملفٌّ في الجدول يزيد فيه VSCodium الوسمَ (مالكو الوسم في شجرته أكثرُ منهم في النقيّ) ولا يذكره جردُ اللقطة رقعةً
    تُدخله ⇒ الجردُ لا يرى رُقَعَ VSCodium (نمطُ ملفّاتها انكسر؟) — فيقيس الهواءَ في الملفّات الجديدة. ويقوم على أنّ VSCodium
    يُدخل الوسمَ في ملفّاتٍ من الجدول (اليومَ: extensions.contribution.ts وgettingStarted.contribution.ts)؛ وإلّا فلا يقيس شيئًا."""
    added = inv.get("vscodium_added") or {}
    return [f"جردُ اللقطة لا يذكر رقعةً من VSCodium تُدخل الوسمَ في {rel}، وشجرتُه تزيده — online_inventory لا يرى رُقَعَ VSCodium؟"
            for rel, text in sorted(tree.items())
            if text and len(tagged_owners(text)) > len(tagged_owners(pristine.get(rel) or "")) and rel not in added]


def _network_settings(net):
    """{إعداد: [معرِّفاتُ الاتّصالات]} لما يسمّيه network.json: ‏source.setting وoff.setting."""
    named = {}
    for c in net.get("connections", []):
        keys = list((c.get("source") or {}).get("setting") or [])
        off = c.get("off") or {}
        if "setting" in off:
            keys.append(off["setting"])
        for k in dict.fromkeys(keys):
            named.setdefault(k, []).append(c.get("id"))
    return named


def _added_errors(added, table, mentions, where):
    """ملفٌّ تُدخل فيه رقعةٌ منّا (‏patches/core) سطرًا يحمل الوسم وليس في الجدولين ⇒ خطأ: جردُ اللقطة يرى VS Code النقيّ
    ورُقَعَ VSCodium لا رُقَعَنا، فإعدادٌ نضيفه في ملفٍّ آخرَ لا يراه. ‏`added`: {ملفّ: عدد}."""
    new = sorted(r for r in added if r not in table and r not in mentions)
    return [f"{where} تُدخل الوسمَ {TAG} في ملفّاتٍ ليست في ONLINE_SETTINGS ولا ONLINE_TAG_MENTIONS: {', '.join(new)} — "
            "إعدادٌ جديدٌ يتّصل؟ أضِفه إلى الجدول ثمّ إلى network.json أو _ACCOUNTED"] if new else []


def _online_errors(texts, table, net, accounted):
    """أخطاءُ الحساب. ‏`texts`: {ملفّ: نصٌّ أو None}؛ و`table`: ‏M.ONLINE_SETTINGS؛ و`accounted`: ‏_ACCOUNTED."""
    errs = []
    keys = {}
    for rel, pairs in table.items():
        for tok, k in pairs:
            if tok[:1] in "'\"" and tok[1:-1] != k:
                errs.append(f"{rel}: المفتاحُ {tok} في ONLINE_SETTINGS يُنسَب إلى `{k}` — اسمان مختلفان")
        text = texts.get(rel)
        if text is None:
            errs.append(f"{rel} غائبٌ عن اللقطة — شغّل tests/apply/refresh_snapshot.py")
            continue
        owners = tagged_owners(text)
        want = [tok for tok, _k in pairs]
        if sorted(o or "?" for o in owners) != sorted(want):
            extra = [o or "وسمٌ بلا مالك" for o in owners if o not in want]
            gone = [t for t in want if t not in owners]
            errs.append(f"{rel}: الوسمُ {TAG} على {len(owners)} لا {len(want)}"
                        + (f"؛ جديدٌ لا يعرفه ONLINE_SETTINGS: {extra}" if extra else "")
                        + (f"؛ فقد الوسمَ أو زال: {gone}" if gone else "")
                        + " — اقرأ ما يتّصل به، وحدِّث patches/manifest.py وnetwork.json أو _ACCOUNTED")
        for _tok, k in pairs:
            keys[k] = rel
    named = _network_settings(net)
    ids = {c.get("id") for c in net.get("connections", [])}
    for k in sorted(keys):
        if k in named and k in accounted:
            errs.append(f"`{k}` في network.json ({named[k]}) وفي _ACCOUNTED معًا — مكانٌ واحد")
        elif k not in named and k not in accounted:
            errs.append(f"`{k}` ({keys[k]}) موسومٌ {TAG} ولا يذكره network.json ولا _ACCOUNTED — "
                        "اتّصالٌ لا تقوله صفحةُ الخصوصيّة، أو سببٌ لم يُكتب")
    for k, (conn, why) in sorted(accounted.items()):
        if k not in keys:
            errs.append(f"_ACCOUNTED يذكر `{k}` وليس في ONLINE_SETTINGS — زال من المنبع أو فقد وسمَه؟ احذفه")
        if conn is not None and conn not in ids:
            errs.append(f"_ACCOUNTED: `{k}` يخصّ اتّصالَ {conn} ولا اتّصالَ بهذا المعرِّف في network.json")
        if not (why or "").strip():
            errs.append(f"_ACCOUNTED: `{k}` بلا سبب")
    for c in net.get("connections", []):
        for k in (c.get("source") or {}).get("setting") or []:
            if k not in keys:
                errs.append(f"{c.get('id')}: ‏source.setting `{k}` ليس إعدادًا موسومًا في ONLINE_SETTINGS — "
                            "اسمٌ خطأ أو أعاد المنبعُ تسميتَه")
    return errs


@check("اتّصالاتُ الشبكة: كلُّ إعدادٍ موسومٍ usesOnlineServices في المنبع يذكره network.json أو سببٌ مكتوب [NET-SETTINGS]",
       subject="network.json",
       reads=["patches/manifest.py", "tests/apply/snapshot", "patches/core", "tests/apply/vscodium_tree.py",
              "tests/static/lint_checks/_network.py", "build/lib/network.py", "extensions/mihrab-shell/package.json",
              "upstream.json", "build/build.sh"])
def _online_settings_accounted():
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = _ilu.spec_from_file_location("_mihrab_vscodium_tree", os.path.join(ROOT, "tests", "apply", "vscodium_tree.py"))
        VT = _ilu.module_from_spec(spec)
        spec.loader.exec_module(VT)
    finally:
        sys.dont_write_bytecode = _dwb

    def pristine(rel):
        p = os.path.join(_SNAP, *rel.split("/"))
        if not os.path.isfile(p):
            return None
        with open(p, encoding="utf-8", newline="") as f:
            return f.read()
    net = _net().load()
    files = list(M.ONLINE_SETTINGS)
    errs, trees = [], {}
    for os_name in VT.OSES:
        trees[os_name] = VT.build_from_snapshot(_SNAP, ROOT, files, pristine, os_name)
        errs += [f"[{os_name}] {e}" for e in _online_errors(trees[os_name], M.ONLINE_SETTINGS, net, _ACCOUNTED)]
    with open(os.path.join(ROOT, "extensions", "mihrab-shell", "package.json"), encoding="utf-8") as f:
        shell = json.load(f)
    shell_defaults = shell.get("contributes", {}).get("configurationDefaults", {})
    for os_name in VT.OSES:
        errs += [f"[{os_name}] {e}" for e in _default_errors(trees[os_name], M.ONLINE_SETTINGS, net, shell_defaults)]
    # ‏جردُ الوسم في اللقطة (يكتبه refresh_snapshot من المنبع ومن رُقَع VSCodium كلِّها): ملفٌّ جديدٌ يحمله يحمرّ هنا في CI،
    # لا في L1 بمنبعٍ محضَّر وحده.
    inv_path = os.path.join(_SNAP, VT.ONLINE_INVENTORY)
    if not os.path.isfile(inv_path):
        errs.append(f"لا {VT.ONLINE_INVENTORY} في اللقطة — شغّل tests/apply/refresh_snapshot.py")
    else:
        with open(inv_path, encoding="utf-8") as f:
            inv = json.load(f)
        errs += ["جردُ اللقطة: " + e for e in VT.online_tag_errors(inv, M.ONLINE_SETTINGS, M.ONLINE_TAG_MENTIONS)]
        with open(os.path.join(ROOT, "upstream.json"), encoding="utf-8") as f:
            pin = json.load(f)
        errs += _stamp_errors(inv, pin.get("vscodium", {}).get("commit"), pin.get("vscode", {}).get("commit"))
        for os_name in VT.OSES:
            errs += [f"[{os_name}] {e}" for e in _vscodium_air_errors(trees[os_name], {r: pristine(r) for r in files}, inv)]
    errs += VT.online_tag_selftest()
    # ‏‎_SHELL_SCOPES‎ نسخةُ allowedScopes في المنبع: سطرُها في اللقطة كما نُسخ، وإلّا فقد تغيّر ما تقبله افتراضاتُ الامتدادات.
    with open(os.path.join(_SNAP, "src", "vs", "workbench", "api", "common", "configurationExtensionPoint.ts"),
              encoding="utf-8") as f:
        if _ALLOWED_SCOPES_LINE not in f.read():
            errs.append("سطرُ allowedScopes في configurationExtensionPoint.ts تغيّر — حدِّث _SHELL_SCOPES ونصَّه")
    ours = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "patches", "core", "*.patch"))):
        with open(p, encoding="utf-8", newline="") as f:
            for rel, n in VT.added_with(f.read(), TAG).items():
                ours[rel] = ours.get(rel, 0) + n
    errs += _added_errors(ours, M.ONLINE_SETTINGS, M.ONLINE_TAG_MENTIONS, "رقعُنا (‏patches/core)")
    assert not errs, " · ".join(dict.fromkeys(errs))
    texts = trees[VT.OSES[0]]
    # ‏مسحُ الأسطر المضافة: سياقٌ لا يُعدّ، وملفٌّ خارجَ الجدولين يُحمِّر، وما فيهما لا.
    diff = ("--- a/x.ts\n+++ b/x.ts\n@@ -1 +1,2 @@\n tags: ['usesOnlineServices']\n+\ttags: ['usesOnlineServices']\n"
            "--- a/y.ts\n+++ b/y.ts\n@@ -1 +1 @@\n tags: ['usesOnlineServices']\n")
    assert VT.added_with(diff, TAG) == {"x.ts": 1}, f"added_with يخطئ ({VT.added_with(diff, TAG)})"
    assert _added_errors({"x.ts": 1}, M.ONLINE_SETTINGS, M.ONLINE_TAG_MENTIONS, "ع"), "_added_errors لا يعضّ على ملفٍّ جديد"
    assert not _added_errors({next(iter(M.ONLINE_SETTINGS)): 1}, M.ONLINE_SETTINGS, M.ONLINE_TAG_MENTIONS, "ع"), (
        "_added_errors يرفض ملفًّا في الجدول")

    # اختبارٌ ذاتيّ: المحلِّلُ يجد المالكَ ولا يخطئه إلى أختٍ له، وكلُّ عطبٍ واقعيٍّ يُحمِّر.
    import copy
    sample_json = ('{\n  "a.b": {\n    "type": "object",\n    "default": {\n      "x": true\n    },\n'
                   '    "tags": [\n      "usesOnlineServices"\n    ]\n  }\n}\n')
    assert tagged_owners(sample_json) == ['"a.b"'], f"tagged_owners يخطئ في JSON ({tagged_owners(sample_json)})"
    sample_ts = "\t\t[KEY]: {\n\t\t\tdefault: true,\n\t\t\ttags: ['sync', 'usesOnlineServices']\n\t\t},\n"
    assert tagged_owners(sample_ts) == ["[KEY]"], f"tagged_owners يخطئ في TS ({tagged_owners(sample_ts)})"

    rel_u = "src/vs/platform/update/common/update.config.contribution.ts"
    added = texts[rel_u].replace("\t\t'update.showReleaseNotes': {",
                                 "\t\t'update.peek': {\n\t\t\ttype: 'boolean',\n\t\t\ttags: ['usesOnlineServices']\n\t\t},\n"
                                 "\t\t'update.showReleaseNotes': {", 1)
    dropped = re.sub(r"(\t\t'update\.showPostInstallInfo': \{.*?)tags: \['usesOnlineServices'\]",
                     r"\1tags: []", texts[rel_u], count=1, flags=re.S)
    assert added != texts[rel_u] and dropped != texts[rel_u], "عيّنةُ الاختبار الذاتيّ لم تعد تطابق اللقطة"

    def net_with(cid, **change):
        n = copy.deepcopy(net)
        for c in n["connections"]:
            if c.get("id") == cid:
                c.update(change)
        return n
    acc_wo = {k: v for k, v in _ACCOUNTED.items() if k != "git.autofetch"}
    cases = (
        ("إعدادٌ جديدٌ موسوم", ({**texts, rel_u: added}, M.ONLINE_SETTINGS, net, _ACCOUNTED), "'update.peek'"),
        ("وسمٌ زال", ({**texts, rel_u: dropped}, M.ONLINE_SETTINGS, net, _ACCOUNTED), "فقد الوسمَ"),
        ("ملفٌّ غائب", ({**texts, rel_u: None}, M.ONLINE_SETTINGS, net, _ACCOUNTED), "غائبٌ عن اللقطة"),
        ("إعدادٌ بلا حساب", (texts, M.ONLINE_SETTINGS, net, acc_wo), "`git.autofetch`"),
        ("حسابٌ مكرَّر", (texts, M.ONLINE_SETTINGS, net, {**_ACCOUNTED, "update.mode": (None, "س")}), "معًا"),
        ("حسابٌ لإعدادٍ زال", (texts, M.ONLINE_SETTINGS, net, {**_ACCOUNTED, "x.gone": (None, "س")}), "`x.gone`"),
        ("اتّصالٌ لا وجودَ له", (texts, M.ONLINE_SETTINGS, net,
                                 {**_ACCOUNTED, "git.autofetch": ("git-fetch", "س")}), "git-fetch"),
        ("سببٌ فارغ", (texts, M.ONLINE_SETTINGS, net, {**_ACCOUNTED, "git.autofetch": (None, " ")}), "بلا سبب"),
        ("مفتاحٌ يُنسَب إلى غير اسمه", (texts, {**M.ONLINE_SETTINGS, rel_u: tuple(
            (t, "update.showPostInstallInfo" if k == "update.mode" else k) for t, k in M.ONLINE_SETTINGS[rel_u])},
            net, _ACCOUNTED), "اسمان مختلفان"),
        ("مصدرٌ باسمٍ خطأ", (texts, M.ONLINE_SETTINGS, net_with(
            "npm-package-info", source={"setting": ["npm.fetchOnlinePackageInfoo"], "inherited": True}),
            _ACCOUNTED), "npm.fetchOnlinePackageInfoo"),
        ("اتّصالٌ حُذف من network.json", (texts, M.ONLINE_SETTINGS, net_with(
            "post-install-info", id="post-install-info-old", off={"answer": "لا"},
            source={"setting": ["update.mode"], "inherited": True}), _ACCOUNTED), "`update.showPostInstallInfo`"),
    )
    for label, args, frag in cases:
        e = _online_errors(*args)
        assert any(frag in x for x in e), f"_online_errors لا يعضّ على «{label}» ({e[:2]})"
    # ‏والافتراض: المنبعُ يقلب تلميحَ التحديث مفعَّلًا، أو تسقط القشرةُ إطفاءَ npm، أو يصير الإعدادُ التلقائيُّ مطفأً.
    on = re.sub(r"(\t\t'update\.showPostInstallInfo': \{\n\t\t\ttype: 'boolean',\n\t\t\tdefault: )false", r"\1true",
                texts[rel_u], count=1)
    assert on != texts[rel_u], "عيّنةُ الافتراض لم تعد تطابق اللقطة"
    for label, args, frag in (
            ("المنبعُ قلب افتراضَ تلميح التحديث", ({**texts, rel_u: on}, M.ONLINE_SETTINGS, net, shell_defaults),
             "post-install-info (on_request): افتراضُ"),
            ("القشرةُ أسقطت إطفاءَ npm", (texts, M.ONLINE_SETTINGS, net,
                                          {k: v for k, v in shell_defaults.items() if k != "npm.fetchOnlinePackageInfo"}),
             "npm-package-info (on_request): افتراضُ"),
            ("تلقائيٌّ مطفأٌ افتراضًا", (texts, M.ONLINE_SETTINGS, net, {**shell_defaults, "json.schemaDownload.enable": False}),
             "json-schemas (automatic): افتراضُ"),
            ("القشرةُ تضبط إعدادًا بنطاق التطبيق", (texts, M.ONLINE_SETTINGS, net,
                                                    {**shell_defaults, "update.showReleaseNotes": False}), "يتجاهله VS Code")):
        e = _default_errors(*args)
        assert any(frag in x for x in e), f"_default_errors لا يعضّ على «{label}» ({e[:2]})"
    assert owner_default("  'a': {\n    default: false,\n    policy: {\n      default: 1\n    }\n  }\n", "'a'") == (False, "window"), (
        "owner_default يأخذ افتراضَ خاصّيّةٍ أعمق")
    assert owner_default("  'a': {\n    default: isWeb ? 1 : 2,\n    scope: ConfigurationScope.APPLICATION,\n  }\n", "'a'") == (
        None, "application"), "owner_default يقرأ تعبيرًا افتراضًا، أو يخطئ النطاق"
    # ‏ختمُ الجرد وفحصُ هوائه.
    good = {"vscodium_commit": "a", "vscode_commit": "b"}
    assert not _stamp_errors(good, "a", "b"), "_stamp_errors يرفض ختمًا سليمًا"
    for label, inv_x in (("VSCodium آخر", {**good, "vscodium_commit": "x"}), ("VS Code آخر", {**good, "vscode_commit": "x"}),
                         ("بلا ختم", {})):
        assert _stamp_errors(inv_x, "a", "b"), f"_stamp_errors لا يعضّ على «{label}»"
    tree_x = {"x.ts": "  'a': {\n    tags: ['usesOnlineServices']\n  },\n"}
    assert _vscodium_air_errors(tree_x, {"x.ts": ""}, {"vscodium_added": {}}), "_vscodium_air_errors لا يعضّ على جردٍ أعمى"
    assert not _vscodium_air_errors(tree_x, {"x.ts": ""}, {"vscodium_added": {"x.ts": ["p"]}}), (
        "_vscodium_air_errors يرفض جردًا يرى الرقعة")
