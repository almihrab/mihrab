# -*- coding: utf-8 -*-
"""L0-npm: إعدادُ npm.fetchOnlinePackageInfo يوقف كلَّ ما يتّصل بسجلّ npm من package.json، وافتراضُه false [NPM-01].

في المنبع يبقى البحثُ في السجلّ و‏`npm view` متى وُجد npm على الجهاز أيًّا كان الإعداد (قِيس على محراب 1.143.18337).
فالمرقِّعُ يُشغَّل هنا على اللقطة، وتُشغَّل الدالّتان المرقَّعتان بحالاتهما في node؛ وافتراضُ القشرة يُقابَل بتعريف المفتاح
في امتداد npm وبسطره في network.json.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks.core import ROOT, _read, check
from lint_checks.network import _SCOPE_NAMES, _net, _ts_properties

_REL = "extensions/npm/src/features/packageJSONContribution.ts"
_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")
_KEY = "npm.fetchOnlinePackageInfo"
_PKG_REL = "extensions/npm/package.json"
# المنبعُ يحمي ما في restrictedConfigurations من مساحة عملٍ غيرِ موثوقة بهذا السطر وحدَه: لو غيّره لصارت الحمايةُ بلا أثر.
_RESTRICTED_READ = ("configuration.restrictedProperties = extension.description.capabilities?.untrustedWorkspaces?.supported === "
                    "'limited' ? extension.description.capabilities?.untrustedWorkspaces.restrictedConfigurations : undefined;")

# يُشغِّل ‏isEnabled() وfetchPackageInfo() بجسمَيهما من الملفّ، ويعدّ ما يتّصل بالسجلّ: ‏npm view والطلبُ المباشر
# (‏npmjsView). و‏npm ls يُعَدّ كذلك: npm قد يسأل سجلَّه عن إصدارٍ أحدثَ منه وهو يشغّل أمرًا محلّيًّا.
_RUN = r"""
const [enabledBody, fetchBody, cases] = [process.argv[1], process.argv[2], JSON.parse(process.argv[3])];
const AsyncFunction = (async () => { }).constructor;
const isEnabled = new Function(enabledBody), fetchInfo = new AsyncFunction('pack', 'resource', fetchBody);
(async () => {
  const out = [];
  for (const c of cases) {
    const calls = [];
    const self = {
      npmCommandPath: c.npm ? 'npm' : undefined,
      onlineEnabled: () => c.online,
      isValidNPMName: () => true,
      npmView: async () => { calls.push('view'); return c.viewEmpty ? undefined : { description: 'd', version: '1.0.0' }; },
      npmListInstalledVersion: async () => { calls.push('ls'); return '1.0.0'; },
      npmjsView: async () => { calls.push('registry'); return { description: 'd', version: '1.0.0' }; },
    };
    const info = await fetchInfo.call(self, 'express', undefined);
    out.push([!!isEnabled.call(self), calls.sort().join(), info !== undefined]);
  }
  console.log(JSON.stringify(out));
})().catch(e => { console.error(String(e && e.stack || e)); process.exit(1); });
"""

# (الوصف، الحالة، [isEnabled، ما يتّصل بالسجلّ، وصفٌ يُعرَض]). الإعدادُ مطفأً: لا شيء، npm مثبَّتًا أو لا.
_CASES = (
    ("npm مثبَّتٌ والإعدادُ مطفأ", {"npm": True, "online": False}, [False, "", False]),
    ("npm غيرُ مثبَّتٍ والإعدادُ مطفأ", {"npm": False, "online": False}, [False, "", False]),
    ("npm مثبَّتٌ والإعدادُ مفعَّل", {"npm": True, "online": True}, [True, "ls,view", True]),
    ("npm غيرُ مثبَّتٍ والإعدادُ مفعَّل", {"npm": False, "online": True}, [True, "registry", True]),
    ("npm مثبَّتٌ لا يعرف الحزمةَ والإعدادُ مفعَّل", {"npm": True, "online": True, "viewEmpty": True},
     [True, "ls,registry,view", True]),
)
# المنبعُ بلا رقعة يخطئ في الحالة الأولى وحدَها: فالتوقّعاتُ الأخرى سلوكُه الحقيقيّ لا ما كُتب باليد.
_UPSTREAM_WRONG = {_CASES[0][0]}

# ‏onlineEnabled() تُستبدَل في التشغيل، فيُقرأ جسمُها هنا: لو قرأ المنبعُ مفتاحًا آخر لصار افتراضُ القشرة بلا أثرٍ وكلُّ شيءٍ أخضر.
_ONLINE_BODY = "\n\tprivate onlineEnabled() {\n\t\treturn !!workspace.getConfiguration('npm').get('fetchOnlinePackageInfo');\n\t}\n"
# ما يتّصل بنفسه: طلبٌ (‏xhr) أو تشغيلُ npm. وحدُّه: نداءٌ بغير هذين (‏cp.execFile أو fetch مباشرةً، أو xhr في متغيّر) لا يُرى هنا؛
# تمسكه المراسي أو الحالاتُ الخمس إن مسّ الدالّتين. ودالّةٌ «محروسة» فيها شرطُ الإعداد قبل أوّلِ نداءٍ يبلغ الشبكة.
_SINKS = ("this.xhr(", "this.runNpmCommand(")
_GATES = ("\t\tif (!this.isEnabled()) {\n\t\t\treturn null;\n\t\t}\n",
          "\t\tif (!this.onlineEnabled()) {\n\t\t\treturn undefined;")


def _bodies(src):
    """⇒ (جسمُ isEnabled، جسمُ fetchPackageInfo) جافاسكربتَ بلا أنواع، أو يرمي إن تغيّر شكلُهما في المنبع."""
    src = src.replace("\r\n", "\n")
    en = re.search(r"\n\tprivate isEnabled\(\) \{\n(.*?)\n\t\}\n", src, re.S)
    fe = re.search(r"\n\tprivate async fetchPackageInfo\(pack: string, resource: Uri \| undefined\)"
                   r": Promise<ViewPackageInfo \| undefined> \{\n(.*?)\n\t\}\n", src, re.S)
    assert en and fe, "لم يُعثَر على isEnabled أو fetchPackageInfo في packageJSONContribution.ts — تغيّر المنبع"
    body = re.sub(r"\b(let \w+): [\w |]+;", r"\1;", fe.group(1))
    assert not re.search(r"\blet \w+:", body), "fetchPackageInfo فيها تعريفٌ بنوعٍ لا يُنزَع — تغيّر المنبع"
    return en.group(1), body


def _methods(src):
    """⇒ ({اسمُ الدالّة: جسمُها}، أسماءُ العامّة منها) لدوالّ الصنف (بادئةٌ بمسافةٍ جدوليّةٍ واحدة، والجسمُ إلى ‏`\\t}` التالي)."""
    src = src.replace("\r\n", "\n")
    heads = list(re.finditer(r"^\t(?:public |private )?(?:async )?(\w+)\(", src, re.M))
    out = {}
    public = {h.group(1) for h in heads if src[h.start():h.end()].startswith("\tpublic ")}
    for h in heads:
        end = src.find("\n\t}\n", h.end())
        out[h.group(1)] = src[src.find("{\n", h.end()) + 2:end + 1]
    return out, public


def _unguarded(src):
    """⇒ مساراتٌ من دالّةٍ يناديها المحرّر إلى ما يتّصل بالشبكة لا تمرّ بشرط الإعداد. طريقٌ جديدٌ يأتي به المنبعُ يحمرّ هنا."""
    ms, public = _methods(src)
    calls = {m: {c for c in ms if c != m and f"this.{c}(" in b} for m, b in ms.items()}

    # ما يبلغ الشبكةَ ولو بوسيط: الشرطُ يُطلب قبل أوّلِ نداءٍ إليه، لا قبل نداءٍ لا يتّصل (‏isValidNPMName).
    reach = {m for m, b in ms.items() if any(sk in b for sk in _SINKS)}
    while True:
        more = {m for m, cs in calls.items() if cs & reach} - reach
        if not more:
            break
        reach |= more

    def gated(b):
        i = min((b.find(g) for g in _GATES if g in b), default=-1)
        first_call = min([b.find(sk) for sk in _SINKS if sk in b]
                         + [b.find(f"this.{c}(") for c in reach if f"this.{c}(" in b], default=len(b))
        return 0 <= i <= first_call
    # ما يناديه المحرّرُ: دالّةٌ عامّةٌ (يناديها jsonContributions.ts) وإن ناداها الصنفُ أيضًا، وما لا يناديه الصنف.
    entries = [m for m in ms if m in public or not any(m in cs for cs in calls.values())]
    bad = []

    def walk(m, path):
        if gated(ms[m]) or m in path:
            return
        path = path + [m]
        if any(sk in ms[m] for sk in _SINKS):
            bad.append(" ← ".join(reversed(path)))
            return
        for c in sorted(calls[m]):
            walk(c, path)
    for e in sorted(entries):
        walk(e, [])
    return bad


def _run_cases(src):
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُشغِّل الشيفرةَ المرقَّعة ولا يكتفي بقراءتها"
    en, fe = _bodies(src)
    res = subprocess.run([node, "-e", _RUN, en, fe, json.dumps([c for _d, c, _w in _CASES])],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert res.returncode == 0, (f"تشغيلُ الدالّتين فشل (لعلّ المنبعَ أدخل صياغةَ أنواعٍ لا ينزعها _bodies): "
                                 f"{res.stderr.strip()[:300]}")
    return [f"{d}: {g} لا {w}" for (d, _c, w), g in zip(_CASES, json.loads(res.stdout)) if g != w]


def _patcher_run(root):
    return subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_npm_online_info.py"), root],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def _write_tree(root, files):
    for rel, text in files.items():
        path = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)


def _read_tree(root, rels):
    return {rel: open(os.path.join(root, *rel.split("/")), encoding="utf-8", newline="").read() for rel in rels}


@check("npm.fetchOnlinePackageInfo مطفأً لا يتّصل بسجلّ npm وإن كان npm مثبَّتًا، ولا يعيده مجلّدٌ غيرُ موثوق، "
       "ومفعَّلًا يبقى كالمنبع [NPM-01]",
       subject="build/patch_npm_online_info.py",
       reads=["tests/apply/snapshot/" + _REL, "tests/apply/snapshot/" + _PKG_REL])
def _npm_online_patcher():
    snap = os.path.join(_SNAP, *_REL.split("/"))
    upstream = _read(snap).replace("\r\n", "\n")
    pkg_up = _read(os.path.join(_SNAP, *_PKG_REL.split("/"))).replace("\r\n", "\n")
    assert _ONLINE_BODY in upstream, ("onlineEnabled() لم تعد تقرأ npm.fetchOnlinePackageInfo وحدَه — افتراضُ القشرة قد لا يبلغ "
                                      "ما يُتّصل به؛ اقرأها في المنبع وحدِّث القشرةَ والحارس")
    base = {_REL: upstream, _PKG_REL: pkg_up}
    tmp = tempfile.mkdtemp(prefix="mihrab-npm-online-")
    try:
        # ‏LF كاللقطة، وCRLF كشجرة ويندوز التي يرقّعها بناؤها [CRLF-01].
        for nl in ("\n", "\r\n"):
            root = os.path.join(tmp, "lf" if nl == "\n" else "crlf")
            _write_tree(root, {k: v.replace("\n", nl) for k, v in base.items()})
            for run in ("الأولى", "الثانية"):
                r = _patcher_run(root)
                assert r.returncode == 0, (f"مُرقِّعُ npm خرج {r.returncode} في المرّة {run} ({nl!r}): "
                                           f"{(r.stderr or r.stdout).strip()[:300]}")
                if run == "الأولى":
                    once = _read_tree(root, base)
            out = _read_tree(root, base)
            assert out == once, "مُرقِّعُ npm غيّر ملفًّا في المرّة الثانية — المُرقَّعُ سلفًا لا يُتخطّى"
            if nl == "\r\n":
                for rel, src in out.items():
                    assert src.count("\n") == src.count("\r\n"), f"مُرقِّعُ npm خلط ‏LF بـCRLF في {rel} بنهايات ويندوز"
            else:
                patched, pkg = out[_REL], out[_PKG_REL]
        # نصفُ ترقيع (التعديلُ الأوّلُ وحدَه) يُفشل ولا يُتخطّى.
        import importlib.util as ilu
        spec = ilu.spec_from_file_location("_mihrab_npm_patcher", os.path.join(ROOT, "build", "patch_npm_online_info.py"))
        mod = ilu.module_from_spec(spec)
        keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # لا ‏__pycache__ في build/
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.dont_write_bytecode = keep
        first = mod.PLAN[_REL][2][0]
        root = os.path.join(tmp, "half")
        _write_tree(root, {**base, _REL: upstream.replace(first[0], first[1])})
        r = _patcher_run(root)
        assert r.returncode != 0 and "نصفُ ترقيع" in r.stderr, (
            f"مُرقِّعُ npm تخطّى ملفًّا مرقَّعًا نصفَه (خرج {r.returncode}): {(r.stderr or r.stdout).strip()[:200]}")
        # منبعٌ يحمي إعداداتٍ له بلا إعدادنا: لا يُعَدّ مرقَّعًا سلفًا.
        root = os.path.join(tmp, "theirs")
        _write_tree(root, {**base, _PKG_REL: pkg_up.replace('"description": "%workspaceTrust%"\n',
                                                            '"description": "%workspaceTrust%",\n      "restrictedConfigurations": ["npm.other"]\n', 1)})
        r = _patcher_run(root)
        assert r.returncode != 0, "مُرقِّعُ npm عدّ قائمةَ حمايةٍ بلا npm.fetchOnlinePackageInfo مرقَّعةً سلفًا"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # مجلّدٌ غيرُ موثوقٍ لا يعيده: المنبعُ لا يقرأ restrictedConfigurations إلّا مع supported = "limited".
    trust = json.loads(pkg).get("capabilities", {}).get("untrustedWorkspaces", {})
    assert trust.get("supported") == "limited" and _KEY in (trust.get("restrictedConfigurations") or []), (
        f"امتدادُ npm المرقَّع لا يحمي {_KEY} في المجلّد غير الموثوق ({trust}) — مستودعٌ لم تثق به يعيد البحثَ في السجلّ")
    added = set(patched.splitlines()) - set(upstream.splitlines())
    bad = [x for x in added if not x.isascii()]
    assert not bad, f"سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
    wrong = _run_cases(patched)
    assert not wrong, "npm.fetchOnlinePackageInfo: " + " · ".join(wrong)
    leaks = _unguarded(patched)
    assert not leaks, ("طريقٌ إلى سجلّ npm لا يمرّ بشرط الإعداد — المنبعُ أضاف طريقًا أو أسقط شرطًا؛ اقرأه ووسِّع الرقعة: "
                       + " · ".join(leaks))
    # اختبارٌ ذاتيّ: المنبعُ بلا رقعة يخطئ في الحالة الأولى وحدَها، والجردُ يرى طريقًا أُسقط شرطُه أو أُضيف.
    got = {w.split(":")[0] for w in _run_cases(upstream)}
    assert got == _UPSTREAM_WRONG, f"تشغيلُ الدالّتين على المنبع بلا رقعة يخطئ في {sorted(got)} لا {sorted(_UPSTREAM_WRONG)} — الحارسُ لا يقيس"
    # البحثُ في السجلّ (‏collectPropertySuggestions) أوّلُ شرطٍ في الملفّ، ولا حارسَ بعده: إسقاطُه طريقٌ مكشوف.
    gate = "\t\tif (!this.isEnabled()) {\n\t\t\treturn null;\n\t\t}\n"
    ungated = patched.replace(gate, "", 1)
    assert ungated != patched and any(x.startswith("collectPropertySuggestions") for x in _unguarded(ungated)), (
        "جردُ الطرق لا يرى دالّةً أُسقط شرطُها")
    added_path = patched.replace("\tprivate processPackage(", "\tpublic peek(u: string) {\n\t\treturn this.xhr({ url: u });\n\t}\n\n"
                                 "\tprivate processPackage(", 1)
    assert any(x.startswith("peek") for x in _unguarded(added_path)), "جردُ الطرق لا يرى طريقًا جديدًا إلى الشبكة"
    early = patched.replace("\tprivate processPackage(", "\tpublic peek(u: string) {\n\t\tthis.xhr({ url: u });\n"
                            "\t\tif (!this.isEnabled()) {\n\t\t\treturn null;\n\t\t}\n\t\treturn null;\n\t}\n\n"
                            "\tprivate processPackage(", 1)
    assert any(x.startswith("peek") for x in _unguarded(early)), "جردُ الطرق لا يرى طلبًا قبل شرط الإعداد في الدالّة نفسِها"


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
