# -*- coding: utf-8 -*-
"""فحوصُ `build/patch_glass_window_controls.py`، بترتيبها: ‏getWindowControlsStyle المرقَّعةُ تُشغَّل بجدول حالات
(‏custom ما لم يضبطها المستخدم، بقرارٍ واحدٍ في العمليّة الرئيسيّة والمحرّر، وطلبُ إعادة التشغيل يتبع النمطَ
الفعليّ)؛ وأسماءُ أزرار النافذة تلميحًا ولقارئ الشاشة في نافذتَي المحرّر والوكلاء، تتبع التكبيرَ وعربيّتُها في حزمة
اللغة.

منقولةٌ من card.py كما هي [TST-04]؛ يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.patch_glass_window_controls` (ثانية)،
و`--where build/patch_glass_window_controls.py` يسردها.
"""
import json
import os
import re
import subprocess
import sys

from lint_checks._patchers import _load_build_module
from lint_checks._framework import ROOT, _read, check


def _window_controls_patched():
    """يُطبَّق مُرقِّعُ أزرار النافذة على نسخةٍ من اللقطة، ويعاد (الوحدة، {المسار: النصّ المرقَّع})."""
    import shutil
    import tempfile
    wc = _load_build_module("patch_glass_window_controls.py", "_mihrab_window_controls")
    want = sorted([wc.WINDOW_REL, wc.RELAUNCHER_REL, wc.DESKTOP_REL, wc.TITLEBAR_REL, wc.SESSIONS_TITLEBAR_REL])
    have = sorted(rel for rel, _m, _e in wc.FILES)
    assert have == want, (f"مُرقِّعُ أزرار النافذة يمسّ {have} لا {want} — نافذةُ الوكلاء تبني الأزرارَ نفسَها، "
                          "والافتراضُ المعلَن والقرارُ وطلبُ إعادة التشغيل ملفّاتٌ لا تفترق")
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    tmp = tempfile.mkdtemp(prefix="mihrab-wco-")
    try:
        for rel, _m, _e in wc.FILES:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_glass_window_controls.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ أزرار النافذة خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        return wc, {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel, _m, _e in wc.FILES}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("أزرارُ النافذة: ‏getWindowControlsStyle المرقَّعةُ تُشغَّل بجدول حالات — custom ما لم يضبطها المستخدم، بقرارٍ واحدٍ في العمليّة الرئيسيّة والمحرّر، وطلبُ إعادة التشغيل يتبع النمطَ الفعليّ",
       subject="build/patch_glass_window_controls.py", reads=["tests/apply/snapshot", "site/content/interface.md"])
def _glass_window_controls_output():
    """يُشغَّل المُرقِّعُ على نسخةٍ من اللقطة، ثمّ **تُنفَّذ** الدالّةُ المرقَّعة نفسُها في node (بعد نزع أنواعها) بإعداداتٍ
    مزيّفةٍ بطبقاتٍ (افتراض/تطبيق/مستخدم) يُشتقّ منها ‏`getValue` و‏`inspect` معًا: فالحارسُ يقيس السلوكَ لا نصًّا يُقرأ.

    والقرارُ يُقرأ في طرفين يجب ألّا يفترقا (وإلّا رُسمت الأزرارُ مرّتين أو لم تُرسم): العمليّةُ الرئيسيّة ترى
    ‏`settings.json` الافتراضيَّ طبقةَ مستخدم، والمحرّرُ في ملفٍّ شخصيٍّ غيرِ افتراضيّ يرى الملفَّ نفسَه طبقةَ تطبيق
    (‏`window.controlsStyle` بنطاق APPLICATION). فكلُّ قيمةٍ في الملفّ تُجرَّب بالرؤيتين وتُطلب منهما نتيجةٌ واحدة — وبقيمٍ
    مختلفةٍ لـ‏`workbench.experimental.modernUI` التي لا تراها العمليّةُ الرئيسيّة (افتراضُها في المحرّر وحده)."""
    import shutil
    wc, patched = _window_controls_patched()
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    win, rel_src = patched[wc.WINDOW_REL], patched[wc.RELAUNCHER_REL]
    for rel, text in patched.items():
        before = set(_read(os.path.join(snap, *rel.split("/"))).splitlines())
        added = [ln for ln in text.splitlines() if ln not in before]  # كلُّ سطرٍ مُضاف، لا ما فيه الوسمُ وحده
        assert added, f"{rel}: لم يُضِف المُرقِّعُ سطرًا"
        bad = [ln for ln in added if not ln.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
    # القرارُ يقرأ طبقتين من ‏IConfigurationValue: اسمٌ يتغيّر في المنبع لا يُصرَّف — يُكتشَف هنا لا بعد ساعاتٍ من البناء.
    cfg = _read(os.path.join(snap, "src", "vs", "platform", "configuration", "common", "configuration.ts"))
    iface = re.search(r"export interface IConfigurationValue<T> \{(.*?)\n\}", cfg.replace("\r\n", "\n"), re.S)
    assert iface, "IConfigurationValue غيرُ موجودةٍ في configuration.ts (اللقطة)"
    for field in ("userValue", "applicationValue"):
        assert re.search(rf"\breadonly {field}\?: T;", iface.group(1)), (
            f"IConfigurationValue بلا {field}: الرقعةُ تقرؤها ولا تُصرَّف")

    m = re.search(r"export function getWindowControlsStyle\(configurationService: IConfigurationService\): WindowControlsStyle \{\n(.*?)\n\}\n",
                  win.replace("\r\n", "\n"), re.S)
    assert m, "لم تُعثَر getWindowControlsStyle في window.ts المرقَّع"
    assert wc.MARK in m.group(1), "getWindowControlsStyle المستخرَجةُ بلا وسم الرقعة — يُختبَر جسمُ المنبع لا المرقَّع"
    body = re.sub(r"\b(getValue|inspect)<[^>()]*>\(", r"\1(", m.group(1))
    assert "<" not in re.sub(r"//.*", "", body), f"بقي نوعٌ لم يُنزَع من الدالّة: {body[:200]}"
    script = r"""
const [body, cases, defExpr] = [process.argv[1], JSON.parse(process.argv[2]), process.argv[3]];
const WindowControlsStyle = { NATIVE: 'native', CUSTOM: 'custom', HIDDEN: 'hidden' };
const TitlebarStyle = { NATIVE: 'native', CUSTOM: 'custom' };
const KEY = 'window.controlsStyle';
// the registered default (desktop.contribution) exists in the workbench only: the main process has no registry entry
const registered = mac => new Function('isMacintosh', 'return (' + defExpr + ');')(mac);
const out = cases.map(c => {
  // layers of window.controlsStyle: application (non-default profile), user; default only in the workbench
  const dflt = c.renderer ? registered(!!c.mac) : (c.mainDefault ?? undefined);  // main: no registry, or a default it may gain
  const layers = { defaultValue: dflt, applicationValue: c.application ?? undefined, userValue: c.user ?? undefined };  // JSON null = not set
  const value = c.user ?? c.application ?? dflt;
  const svc = {
    getValue: k => k === 'window' ? { controlsStyle: value } : k === KEY ? value : (k in c.settings ? c.settings[k] : undefined),
    inspect: k => k === KEY ? { ...layers, value } : { value: k in c.settings ? c.settings[k] : undefined },
  };
  const f = new Function('configurationService', 'isWeb', 'isMacintosh', 'getTitleBarStyle', 'WindowControlsStyle', 'TitlebarStyle', body);
  return f(svc, !!c.web, !!c.mac, () => c.titleBar ?? TitlebarStyle.CUSTOM, WindowControlsStyle, TitlebarStyle);
});
console.log(JSON.stringify({ out, declared: [registered(false), registered(true)] }));
"""
    # الافتراضُ المعلَن في محرّر الإعدادات (‏desktop.contribution) — يراه المحرّرُ وحده.
    desk = patched[wc.DESKTOP_REL].replace("\r\n", "\n")
    blk = re.search(r"'window\.controlsStyle': \{\n(.*?)\n\t\t\t\},", desk, re.S)
    assert blk, "لم تُعثَر كتلةُ window.controlsStyle في desktop.contribution المرقَّع"
    dm = re.search(r"^\t+'default': (.+?),(?:\s*//.*)?$", blk.group(1), re.M)
    assert dm, "كتلةُ window.controlsStyle بلا 'default'"
    MUI = "workbench.experimental.modernUI"
    cases = []  # (الوصف، الحالة، المتوقَّع)
    for in_file, want in ((None, "custom"), ("native", "native"), ("custom", "custom"), ("hidden", "hidden")):
        for mui in (None, True, False):  # الرئيسيّةُ لا ترى افتراضَ المحرّر؛ والتجاربُ تغيّره فيه
            st = {} if mui is None else {MUI: mui}
            label = f"الملفّ {in_file or 'بلا قيمة'}، الواجهةُ الحديثة {mui}"
            cases.append((f"{label} — كما تراه العمليّةُ الرئيسيّة", {"settings": st, "user": in_file}, want))
            # ولا يرتبط الحارسُ بأنّ الرئيسيّة بلا افتراض: لو عرفت افتراضَ المنبع ‏native لبقي القرارُ واحدًا.
            cases.append((f"{label} — كما تراها الرئيسيّةُ بافتراض native", {"settings": st, "user": in_file, "mainDefault": "native"}, want))
            cases.append((f"{label} — كما يراه المحرّر", {"settings": st, "user": in_file, "renderer": True}, want))
            cases.append((f"{label} — كما يراه محرّرُ ملفٍّ شخصيٍّ آخر",
                          {"settings": st, "application": in_file, "renderer": True}, want))
    cases += [
        ("macOS بلا قيمة", {"settings": {}, "mac": True}, "native"),
        ("macOS بلا قيمة في المحرّر", {"settings": {}, "mac": True, "renderer": True}, "native"),
        ("الويب بلا قيمة", {"settings": {}, "web": True}, "native"),
        ("شريطُ عنوان النظام بلا قيمة", {"settings": {}, "titleBar": "native"}, "native"),
    ]
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُنفِّذ الدالّةَ المرقَّعة ولا يكتفي بقراءتها"
    res = subprocess.run([node, "-e", script, body, json.dumps([c for _d, c, _w in cases]), dm.group(1)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert res.returncode == 0, f"تنفيذُ getWindowControlsStyle فشل: {res.stderr.strip()[:300]}"
    result = json.loads(res.stdout)
    wrong = [f"{d}: {g} لا {w}" for (d, _c, w), g in zip(cases, result["out"]) if g != w]
    assert not wrong, "getWindowControlsStyle المرقَّعة: " + " · ".join(wrong[:4])
    # الافتراضُ المعلَن = ما تعيده الدالّةُ بلا قيمة. وإلّا فاختيارُ native في محرّر الإعدادات «يُعاد إلى الافتراض»
    # (‏settingsEditor2: القيمةُ المساوية للافتراض تُحذف) فلا يُكتب، وتبقى الأزرارُ مرسومةً والواجهةُ تقول native.
    assert result["declared"] == ["custom", "native"], (
        f"الافتراضُ المعلَن لـwindow.controlsStyle ‏{dm.group(1)} يعطي {result['declared']} (ويندوز/لينكس، macOS) "
        "لا [custom, native]: محرّرُ الإعدادات يكذب، واختيارُ native منه لا يُكتب")
    # والرجوعُ موثَّقٌ حيث يقرؤه المستخدم ما دام الافتراضُ custom: ملاحظاتُ الإصدار تُكتب يومَ صدوره، فقسمُ الموقع هو
    # ما يبقى قابلًا للفحص (مراجعةُ التجربة).
    ui = _read(os.path.join(ROOT, "site", "content", "interface.md"))
    sec = re.search(r"^## أزرار النافذة[^\n]*\n(.*?)(?=^## |\Z)", ui, re.M | re.S)
    assert sec and "`window.controlsStyle`" in sec.group(1) and "`native`" in sec.group(1), (
        "site/content/interface.md بلا قسم «أزرار النافذة» يقول كيف يعود المستخدمُ إلى أزرار النظام (‏window.controlsStyle ← native)")

    rl = rel_src.replace("\r\n", "\n")
    imp = re.search(r"import \{([^}]*)\} from '\.\./\.\./\.\./\.\./platform/window/common/window\.js';", rl)
    assert imp and re.search(r"\bgetWindowControlsStyle\b", imp.group(1)), (
        "relauncher يستدعي getWindowControlsStyle ولا يستوردها — لا يُصرَّف (يُكتشَف بعد ساعاتٍ من البناء)")
    settings = re.search(r"private static SETTINGS = \[(.*?)\];", rl, re.S)
    assert settings and "'window.controlsStyle'" in settings.group(1), "لم تُعثَر SETTINGS في relauncher"
    assert "modernUI" not in settings.group(1), (
        "طلبُ إعادة التشغيل يُصغي إلى الواجهة الحديثة: تبديلُها يسأل عن إعادة تشغيلٍ لا تغيّر الأزرار")
    obs = re.findall(r"this\.controlsStyle\.handleChange\(([^;]*)\)\);", rl)
    assert obs == ["getWindowControlsStyle(this.configurationService)"], (
        f"طلبُ إعادة التشغيل يراقب {obs} لا النمطَ الفعليّ (‏getWindowControlsStyle): كتابةُ custom وهو الفعليُّ تسأل بلا داعٍ")


@check("أسماءُ أزرار النافذة: تلميحٌ واسمٌ لقارئ الشاشة لكلّ زرٍّ في نافذتَي المحرّر والوكلاء، يتبع التكبيرَ، وعربيّتُه في حزمة اللغة",
       subject="build/patch_glass_window_controls.py", reads=["tests/apply/snapshot", "build/mihrab_ar_supplement.json", "extensions/language-pack-ar/translations/main.i18n.json"])
def _window_controls_labels():
    """الأزرارُ المرسومة يبنيها المنبعُ ‏`div` بلا اسم، وأزرارُ النظام كانت مسمّاة: فقدُ الاسم تراجعٌ في الإتاحة لكلّ
    مستخدم. يُقاس في الملفّين المرقَّعين: كلُّ زرٍّ له ‏title و‏role و‏aria-label مترجَمة، و‏onDidChangeWindowMaximized
    **تُنفَّذ** فيُطلب «استعادة» مكبَّرةً و«تكبير» غيرَ مكبَّرة. والعربيّةُ في الملفّ التكميليّ بنصّ الإنجليزيّة، ومفاتيحُنا
    غائبةٌ عن حزمة اللغة (المفتاحُ يفوز على النصّ)، ووصفُ الإعداد العربيّ يذكر الافتراضَ وطريقَ الرجوع."""
    import shutil
    wc, patched = _window_controls_patched()
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُنفِّذ onDidChangeWindowMaximized المرقَّعة"
    script = r"""
const body = process.argv[1];
const el = () => { const a = {}; return { classList: { add() {}, remove() {} }, title: '', setAttribute(k, v) { a[k] = v; }, attrs: a }; };
const ThemeIcon = { asClassNameArray: () => [] };
const Codicon = { chromeMaximize: 1, chromeRestore: 2 };
const localize = (key, msg) => key + '|' + msg;
const run = (self, maximized, calls) => new Function('maximized', 'ThemeIcon', 'Codicon', 'localize', 'hide', 'show', body)
  .call(self, maximized, ThemeIcon, Codicon, localize, () => calls.push('hide'), () => calls.push('show'));
// one element through the real sequence: restored, maximized, restored again
const self = { maxRestoreControl: el(), resizer: undefined };
const seq = [false, true, false].map(m => { run(self, m, []); return { title: self.maxRestoreControl.title, aria: self.maxRestoreControl.attrs['aria-label'] }; });
// a window whose controls are not drawn (native title bar, macOS): no control, a resizer may still exist
const calls = []; let threw = null;
try { run({ maxRestoreControl: undefined, resizer: {} }, true, calls); } catch (e) { threw = String(e); }
console.log(JSON.stringify({ seq, threw, calls }));
"""
    line = lambda t, text: re.search(r"^\t+" + re.escape(text), t, re.M)  # سطرٌ حيّ، لا داخل تعليق
    lab = lambda key: f"{key}|{wc.LABELS[key][0]}"
    for rel in (wc.TITLEBAR_REL, wc.SESSIONS_TITLEBAR_REL):
        t = patched[rel].replace("\r\n", "\n")
        assert re.search(r"^import \{[^}]*\blocalize\b[^}]*\} from '[./]+nls\.js';", t, re.M), (
            f"{rel}: يستدعي localize ولا يستوردها — لا يُصرَّف (يُكتشَف بعد ساعاتٍ من البناء)")
        for var, key in (("minimizeIcon", wc.KEY_MINIMIZE), ("closeIcon", wc.KEY_CLOSE), ("this.maxRestoreControl", wc.KEY_MAXIMIZE)):
            named = (f"{var}.title = localize('{key}', \"{wc.LABELS[key][0]}\"); {var}.setAttribute('role', 'button'); "
                     f"{var}.setAttribute('aria-label', {var}.title);")
            # وزرُّ التكبير اسمُه الابتدائيّ عند الإنشاء: لا يتّكل على أنّ المنبعَ يستدعي المعالجَ أوّلَ مرّة.
            assert line(t, named), f"{rel}: الزرُّ {var} بلا اسمٍ كامل عند إنشائه (title وrole وaria-label بـ{key})، أو السطرُ معطَّلٌ بتعليق"
        m = re.search(r"\n\tprivate onDidChangeWindowMaximized\(maximized: boolean\): void \{\n(.*?)\n\t\}\n", t, re.S)
        assert m, f"{rel}: لم تُعثَر onDidChangeWindowMaximized"
        r = subprocess.run([node, "-e", script, m.group(1)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"{rel}: تنفيذُ onDidChangeWindowMaximized فشل: {r.stderr.strip()[:300]}"
        got = json.loads(r.stdout)
        mx, rs = lab(wc.KEY_MAXIMIZE), lab(wc.KEY_RESTORE)
        want = [{"title": mx, "aria": mx}, {"title": rs, "aria": rs}, {"title": mx, "aria": mx}]
        assert got["seq"] == want, f"{rel}: اسمُ زرّ التكبير لا يتبع الحال: {got['seq']} لا {want} (مستعادةً ثمّ مكبَّرةً ثمّ مستعادة)"
        # الاسمُ داخل حارس الزرّ: نافذةٌ أزرارُها من النظام بلا maxRestoreControl، والمعالجُ يجري لها أيضًا (والمقبضُ معه).
        assert got["threw"] is None and got["calls"] == ["hide"], (
            f"{rel}: onDidChangeWindowMaximized بلا زرٍّ مرسوم {got['threw'] or got['calls']} — الاسمُ خارج حارس maxRestoreControl "
            "يرمي في كلّ نافذةٍ بأزرار النظام ويُسقط معه المقبض")
    # العربيّة: مفاتيحُنا ليست في حزمة اللغة، فالخَبزُ يأخذها من الملفّ التكميليّ بنصّ الإنجليزيّة حرفًا [NLS-01].
    supplement = json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
    pack = json.loads(_read(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")))["contents"]
    pack_keys = {k for d in pack.values() if isinstance(d, dict) for k in d}
    strings = [(key, en, ar) for key, (en, ar) in wc.LABELS.items()]
    strings.append((wc.KEY_CONTROLS_STYLE, wc.CONTROLS_STYLE_TEXT, wc.CONTROLS_STYLE_AR))
    strings += list(wc.CONTROLS_STYLE_ENUM)
    desk = patched[wc.DESKTOP_REL].replace("\r\n", "\n")
    blk = re.search(r"'window\.controlsStyle': \{\n(.*?)\n\t\t\t\},", desk, re.S)
    assert blk, "لم تُعثَر كتلةُ window.controlsStyle في desktop.contribution المرقَّع"
    assert line(blk.group(1), f"'description': localize('{wc.KEY_CONTROLS_STYLE}', \"{wc.CONTROLS_STYLE_TEXT}\")"), (
        "وصفُ window.controlsStyle المرقَّع ليس النصَّ ذا المفتاح الجديد")
    enum = re.search(r"^\t+'enum': \[(.*?)\],", blk.group(1), re.M)
    descs = re.search(r"^\t+'enumDescriptions': \[[^\n]*\n(.*?)\n\t+\],", blk.group(1), re.M | re.S)
    assert enum and descs, "كتلةُ window.controlsStyle بلا enum أو enumDescriptions حيّة"
    # مفتاحُ شروحٍ واحد: لو أضافها المنبعُ يومًا لألحقت رقعتُنا ثانيًا باسمه — خطأُ تصريف (TS1117) لا يراه regex الأوّل.
    dup = re.findall(r"'(?:markdownE|e)numDescriptions':", blk.group(1))
    assert len(dup) == 1, f"كتلةُ window.controlsStyle فيها {len(dup)} مفتاحَ شروح — المنبعُ أضاف شروحَه فتكرّر المفتاح"
    values = re.findall(r"'([a-z]+)'", enum.group(1))
    got_desc = re.findall(r"^\t+localize\('([^']+)', \"([^\"]+)\"\),$", descs.group(1), re.M)
    want_desc = [(k, en) for k, en, _ar in wc.CONTROLS_STYLE_ENUM]
    assert got_desc == want_desc and [k.rsplit(".", 1)[1] for k, _en in got_desc] == values, (
        f"شروحُ القيم {[k for k, _ in got_desc]} لا تقابل enum {values} بترتيبه — يُشرح native بشرح custom")
    for key, en, ar in strings:
        # مفتاحٌ موجودٌ في الحزمة يفوز على النصّ (‏bake_nls_arabic): فيورّث ترجمةً لمعنًى آخر.
        assert key not in pack_keys, f"المفتاحُ {key} في حزمة اللغة: يفوز على الملفّ التكميليّ فيُترجَم بغير «{ar}»"
        assert supplement.get(en) == ar, (
            f"build/mihrab_ar_supplement.json: «{en[:50]}» ← {supplement.get(en)!r} لا «{ar[:40]}» — يظهر بالإنجليزيّة أو بمعنًى آخر")
    for must in ("«native»", "لتعود", "افتراضيًّا", "ويندوز 11"):
        assert must in wc.CONTROLS_STYLE_AR, f"وصفُ window.controlsStyle العربيّ لا يذكر «{must}» — لا يعرف المستخدمُ الافتراضَ ولا طريقَ الرجوع"
