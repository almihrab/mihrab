# -*- coding: utf-8 -*-
"""فحوصُ ورقة الزجاج `patches/mihrab-glass.css`: بوّابتُها وحدودُها الاتّجاهيّة، وقشرتُها بلا بلاط، ومضيفو القوائم
وتباينُها وتباينُ النوافذ المنبثقة والبطاقات فوق السمتين وفوق النافذة الشفّافة، وحلقةُ البطاقة وسياقُ التكديس
وترتيبُ رسم الطبقات، وحبّتا شريطَي العنوان والحالة، وزجاجُ شريط الأنشطة والصفوف ولوحة الأوامر والإشعارات.

منقولٌ من css_layer.py وcard.py كما هو [TST-04]، إلّا أنّ دورةَ النافذة الشفّافة لم تعد تنادي حارسَ مقروئيّة التبويبات:
لا يقرأ شيئًا ممّا تبدّله الدورة، ويعمل فحصًا في gen_themes.py. ومساعداتُ الورقة تُختبر على ورقةٍ مزروعة في آخر الملفّ.
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module patches.mihrab_glass_css` (ثوانٍ)،
و`--where patches/mihrab-glass.css` يسردها.
"""
import json
import os
import re
import subprocess

from lint_checks._contrast import AA_MIN, AA_NON_TEXT, _contrast, _mix_hex, _parse_hex, colors_of
from lint_checks._css import (
    BACKDROP_QUERY, _SHAPE_GATE, _SHAPE_TAILS, _css_decls, _css_rules_any_depth, _css_rules_in_context,
    _glass_backdrop_split, _glass_body, _glass_theme_classes, _has_class, _is_shape_rule, _split_selector_list,
    _strip_css_comments, _strip_not)
from lint_checks._glass import _GLASS_GATE, _INACTIVE_BUTTON_HOVER_TC, _MENU_FG_DEFAULT, _glass_values, _glow_inactive
from lint_checks._framework import M, ROOT, _read, check, patched


def _backdrop_patch_texts():
    """ما تكتبه ‏build/patch_window_backdrop.py في كلّ ملفّ (نصوصُها الجديدة موصولة) — من الوحدة نفسِها لا من مصدرها نصًّا."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_patch_window_backdrop", os.path.join(ROOT, "build", "patch_window_backdrop.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {rel.rsplit("/", 1)[1]: "\n".join(new for _old, new, _n in edits) for rel, _mark, edits in mod.FILES}


BACKDROP_RELEASES = ("10.0.19045", "10.0.22000", "10.0.22621", "10.0.26300", "24.6.0")


BACKDROP_VALUES = ("none", "clear", "blur", None, "acrylic")


def _backdrop_expected(os_, native, value, rel):
    """النوعُ الذي يجب أن تعيده ‏mihrabWindowBackdrop: ويندوز وماك بشريطٍ مخصَّص وحده؛ ‏none مُصمَتة؛ ‏clear بطلبه؛ وما سواهما
    (الغيابُ وقيمةٌ غريبة) زجاجُ النظام على ويندوز ١١ ‏22H2 (البناء ‎22621‎) فأحدث، وقبله مُصمَتة؛
    و‏[MAC-02] على ماك بلا شرط إصدار (رقمُ نواته ‏24.6.0 لا يُقاس ببناء ويندوز)."""
    if os_ not in ("win", "mac") or native or value == "none":
        return None
    if value == "clear":
        return "clear"
    return "blur" if os_ == "mac" or int(rel.split(".")[2]) >= 22621 else None


_BACKDROP_TABLE = []


def _backdrop_table():
    """يُشغِّل ‏mihrabWindowBackdrop كما تكتبها الرقعةُ (بلا أنواعها) بـnode على كلّ (النظام، أصليّ، القيمة، الإصدار) — مرّةً واحدة."""
    if _BACKDROP_TABLE:
        return _BACKDROP_TABLE[0]
    wt = _backdrop_patch_texts()["windows.ts"]
    i = wt.index("export function mihrabWindowBackdrop(")
    fn = wt[i:wt.index("\n}\n", i) + 2]
    js = re.sub(r"^export function mihrabWindowBackdrop\(configurationService: IConfigurationService\): [^{]+\{",
                "function mihrabWindowBackdrop(configurationService) {", fn)
    js = js.replace("getValue<unknown>(", "getValue(")
    assert js.startswith("function mihrabWindowBackdrop(configurationService) {") and "<" not in js, (
        f"توقيعُ mihrabWindowBackdrop تغيّر فلا يُشغَّل: {fn[:120]}")
    cases = [[w, n, v, r] for w in ("win", "mac", "linux") for n in (False, True) for v in BACKDROP_VALUES for r in BACKDROP_RELEASES]
    script = ("const C=JSON.parse(process.argv[1]);const out={};for(const [w,n,v,r] of C){"
              "const isWindows=w==='win',isMacintosh=w==='mac';const hasNativeTitlebar=()=>n;const release=()=>r;"
              "const configurationService={getValue:k=>k==='mihrab.appearance.windowBackdrop'?(v??undefined):undefined};"
              "const f=eval('('+process.argv[2]+')');const x=f(configurationService);"
              "out[JSON.stringify([w,n,v,r])]=x===undefined?null:x;}console.log(JSON.stringify(out));")
    try:
        res = subprocess.run(["node", "-e", script, json.dumps(cases), js], capture_output=True, text=True, encoding="utf-8", timeout=120)
    except FileNotFoundError:
        raise AssertionError("لا node — جدولُ mihrabWindowBackdrop لا يُشغَّل")
    assert res.returncode == 0, f"تعذّر تشغيلُ mihrabWindowBackdrop: {res.stderr[-300:]}"
    _BACKDROP_TABLE.append(json.loads(res.stdout))
    return _BACKDROP_TABLE[0]


def _overlay_l2_table():
    """‏[GP-04] فحصُ L2 لطبقة أزرار النظام (‏overlay_update وsessions_registered في check_injected.py) على أشكالٍ مصغَّرةٍ مكتوبةٍ
    باليد قبل أيّ بناء (مراجعةُ الاختبارات): ما يجب قبولُه يُقبل، وما يجب رفضُه يُرفض."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    inj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inj)
    clear = r'(?:"#[0-9A-Fa-f]{6}00"|[\w$]+)'
    named = 'function Q(w){return W.has(w)||X&&!O.has(w)}'
    ok = {
        "الدالّةُ باسمها": named + ';e.setTitleBarOverlay({color:Q(e)?"#00000000":k,symbolColor:s})',
        "مدموجةً بقوسين": 'e.setTitleBarOverlay({color:(W.has(e)||X&&!O.has(e))?"#00000000":k})',
        "مدموجةً بلا قوسين": 'e.setTitleBarOverlay({color:W.has(e)||X&&!O.has(e)?C:k})',
    }
    bad = {
        "مجموعةُ الزجاج وحدها": 'e.setTitleBarOverlay({color:W.has(e)?"#00000000":k})',
        "المجموعتان مبدَّلتان": 'function Q(w){return O.has(w)||X&&!W.has(w)}e.setTitleBarOverlay({color:Q(e)?"#00000000":k})',
        "بلا شرط ويندوز": 'function Q(w){return W.has(w)||!O.has(w)}e.setTitleBarOverlay({color:Q(e)?"#00000000":k})',
        "على نافذةٍ أخرى": named + ';e.setTitleBarOverlay({color:Q(t)?"#00000000":k})',
        "بشرط نظامٍ آخر": 'function Q(w){return W.has(w)||Y&&!O.has(w)}e.setTitleBarOverlay({color:Q(e)?"#00000000":k})',
        "بلا الوكلاء": 'function Q(w){return W.has(w)||X}e.setTitleBarOverlay({color:Q(e)?"#00000000":k})',
    }
    wrong = [k for k, v in ok.items() if not (inj.overlay_update(v, "W", clear, "X") or (None, None))[1] == "O"]
    wrong += [k for k, v in bad.items() if inj.overlay_update(v, "W", clear, "X")]
    reg_ok = ['n.isSessionsWindow&&O.add(this._win)', 'if(n.isSessionsWindow)O.add(this._win)', 'if(n.isSessionsWindow){O.add(this._win)']
    reg_bad = ['n.isSessionsWindow&&W.add(this._win)', 'O.add(this._win)', 'n.isSessionsWindow||O.add(this._win)']
    wrong += [f"تسجيلُ الوكلاء: {v}" for v in reg_ok if not inj.sessions_registered(v, "O")]
    wrong += [f"تسجيلُ الوكلاء مقبولٌ خطأً: {v}" for v in reg_bad if inj.sessions_registered(v, "O")]
    assert not wrong, "فحصُ L2 لطبقة أزرار النظام يخطئ على الأشكال المكتوبة باليد: " + "؛ ".join(wrong)
    # والفحصُ نفسُه يستدعيهما — وإلّا مرّ الجدولُ وفحصُ الحزمة لا يقيس شيئًا.
    src = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    for call in ("upd = overlay_update(mj, wset, clear, win_os)", "sessions_registered(mj, upd[1])"):
        assert call in src, f"فحصُ الحزمة لا يستدعي {call.split('(')[0].split('= ')[-1]} — overlay_update مختبَرةٌ ولا يستعملها"


# ما يخرجه المُصغِّر من الرقعة (‏F ويندوز، ‏V ماك، ‏L لينكس) — مأخوذٌ من حزمة المنبع المرقَّع بعد ‏esbuild --minify لا مكتوبٌ
# باليد، ومعه ما يجاوره.
BACKDROP_MAIN_MIN = (
    'var O="#00000000";'
    'a.s=new S("window.systemColorTheme",F||V?"auto":"default");'
    'function Y(i){if(!(F||V)||M(i))return;let n=i.getValue("mihrab.appearance.windowBackdrop");if(n!=="none")return n==="clear"?"clear":V||Number(u().split(".")[2])>=22621?"blur":void 0}'
    'function J(i){return`:root { --mihrab-window-backdrop: ${i}; } html, body { background: transparent !important; }`}'
    'function Q(w){return k.has(w)||F&&!p.has(w)}'
    'let K=!e.isSessionsWindow&&(V||W.frame===!1)?Y(c):void 0;K==="blur"&&V?W.vibrancy="fullscreen-ui":K==="blur"?W.backgroundMaterial="acrylic":K==="clear"&&(W.transparent=!0),'
    'K&&typeof W.titleBarOverlay=="object"&&(W.titleBarOverlay.color=O);'
    'let y=e.isSessionsWindow&&F?N(r,"resources/win32/sessions.ico"):void 0;if(this._win=new E.BrowserWindow(W),s("code/didCreateCodeBrowserWindow"),K){let G=this._win;k.add(G),'
    'K==="clear"&&F&&(this.mihrabEmulatedFullScreen=!1,G.on("enter-full-screen",()=>{this.mihrabEmulatedFullScreen=!0}),G.on("leave-full-screen",()=>{this.mihrabEmulatedFullScreen=!1})),'
    'G.webContents.on("dom-ready",()=>{G.webContents.insertCSS(J(K))});'
    'let H=z=>{G.isDestroyed()||G.setBackgroundColor(z)},B=0,R=()=>{B++,K==="blur"&&V&&!G.isDestroyed()&&G.setVibrancy(null),H(this.themeMainService.getBackgroundColor())};R(),G.webContents.on("did-navigate",R),'
    'G.webContents.on("render-process-gone",R),'
    'this._register(this.onDidSignalReady(()=>{let z=B;G.webContents.executeJavaScript("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(0))))")'
    '.then(()=>{z===B&&(K==="blur"&&V&&!G.isDestroyed()&&G.setVibrancy("fullscreen-ui"),H("#00000000"))},()=>{})}))}e.isSessionsWindow&&p.add(this._win);'
    't.setTitleBarOverlay({color:Q(t)?O:b});V&&e.height!==void 0&&t.setWindowButtonPosition(h(e.height));'
    'setFullScreen(e,t){typeof this.mihrabEmulatedFullScreen=="boolean"&&(this.mihrabEmulatedFullScreen=e),f()}'
    'get isFullScreen(){if(typeof this.mihrabEmulatedFullScreen=="boolean")return this.mihrabEmulatedFullScreen;}'
    'updateBackgroundColor(e,t){for(let r of X())if(r.id===e){k.has(r)||r.setBackgroundColor(t.c);break}}'
    'setBrowserColor(e){this._view.setBackgroundColor(e)}')
BACKDROP_WB_MIN = (
    '{"window.systemColorTheme":{type:"string",default:F||V?"auto":"default",included:!L,scope:1}};["window.controlsStyle","mihrab.appearance.windowBackdrop"];'
    'i(!L&&this.mihrabWindowBackdrop.handleChange(this.configurationService.getValue("mihrab.appearance.windowBackdrop")??"blur"))')


def _backdrop_l2_table():
    """‏[MAC-02] فحصا الحزمة للنافذة (‏backdrop_main و‏backdrop_workbench) على ما يخرجه المُصغِّر وعلى عيّناتٍ معطوبة: كلُّ عطبٍ هنا
    تعديلٌ واحدٌ يجب أن يُرفَض — فلو ضَعُف تعبيرٌ احمرّ هنا قبل أيّ بناء (مراجعةُ الاختبارات)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    inj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inj)

    def passes(fn, text):
        try:
            fn(text)
        except AssertionError:
            return False
        return True

    def swap(s):  # الاسمان وحدَهما لا حرفاهما: في ‏mihrabEmulatedFullScreen حرفُ ‏F
        return re.sub(r"(?<![\w$])[FV](?![\w$])", lambda m: {"F": "V", "V": "F"}[m.group(0)], s)
    main_bad = {
        "الإعلامُ على ويندوز وحده": ('G.webContents.on("dom-ready"', 'F&&G.webContents.on("dom-ready"'),
        "مراقِبا الشاشة الكاملة خارج شرط ويندوز": ('F&&(this.mihrabEmulatedFullScreen=!1,G.on', 'F&&(this.mihrabEmulatedFullScreen=!1),(G.on'),
        "حالُ الشاشة الكاملة على ماك": ('K==="clear"&&F&&', 'K==="clear"&&'),
        "مادّةٌ أخرى": ('setVibrancy("fullscreen-ui")', 'setVibrancy("under-window")'),
        "مادّةٌ أخرى عند الإنشاء": ('W.vibrancy="fullscreen-ui"', 'W.vibrancy="under-window"'),
        "بلا مادّةٍ عند الإنشاء فيصير الزجاجُ مُصمَتًا": ('K==="blur"&&V?W.vibrancy="fullscreen-ui":K==="blur"?W', 'K==="blur"&&!V?W'),
        "مادّةُ الإنشاء لا تُنزَع قبل العرض": ('};R(),G.webContents', '};G.webContents'),
        "الغطاءُ الأوّلُ يُرجأ إلى الجاهزيّة": ('};R(),G.webContents', '};this.onDidSignalReady(R),G.webContents'),
        "شفّافةٌ قبل الرسم [T845]": ('K&&typeof W.titleBarOverlay', 'K&&(W.backgroundColor="#00000000"),K&&typeof W.titleBarOverlay'),
        "الغطاءُ على ماك وحده [T845]": ("};R(),G.webContents", "};V&&R(),G.webContents"),
        "مادّةُ ماك تُنزَع على ويندوز": ('B++,K==="blur"&&V&&', 'B++,K==="blur"&&'),
        "مادّةُ ماك تُضاف على ويندوز": ('(K==="blur"&&V&&!G', '(K==="blur"&&!G'),
        "النافذةُ لا تشفّ بعد الرسم": (',H("#00000000"))', ')'),
        "تشفّ وتحميلٌ آخرُ جارٍ": ('z===B&&(', '('),
        "تشفّ بجاهزيّة صفحةٍ مضت": ('z===B&&(', 'this.isReady&&('),
        "المادّةُ لا تُضاف مع الكشف": ('K==="blur"&&V&&!G.isDestroyed()&&G.setVibrancy("fullscreen-ui"),', ''),
        "المادّةُ تُضاف في «صافية» أيضًا": ('(K==="blur"&&V&&!G.isDestroyed()', '(V&&!G.isDestroyed()'),
        "المادّةُ تُضاف بلا حارس الهدم": ('(K==="blur"&&V&&!G.isDestroyed()&&', '(K==="blur"&&V&&'),
        "التحميلُ لا يُعدّ": ('R=()=>{B++,', 'R=()=>{'),
        "العدُّ لا يُقرأ عند الجاهزيّة": ('let z=B;G.webContents', 'let z=0;G.webContents'),
        "إعادةُ التحميل تكشف ما خلفها": ('G.webContents.on("did-navigate",R),', ''),
        "نقرةٌ تُلغى تُطفئ الزجاج": ('"did-navigate"', '"did-start-navigation"'),
        "الانهيارُ يكشف ما خلفها": ('G.webContents.on("render-process-gone",R),', ''),
        "الغطاءُ لا يلوّنها": (',H(this.themeMainService.getBackgroundColor())', ''),
        "المادّةُ تبقى فوق لون الغطاء": ('K==="blur"&&V&&!G.isDestroyed()&&G.setVibrancy(null),', ''),
        "المادّةُ تُنزَع في «صافية» أيضًا": ('B++,K==="blur"&&V&&!G.isDestroyed()', 'B++,V&&!G.isDestroyed()'),
        "الغطاءُ يكتب مادّةً لا ينزعها": ('G.setVibrancy(null)', 'G.setVibrancy("fullscreen-ui")'),
        "المادّةُ تُنزَع في «صافية» وحدَها": ('B++,K==="blur"&&V&&!G', 'B++,K==="clear"&&V&&!G'),
        "المادّةُ تُنزَع في غير «مموَّهة»": ('B++,K==="blur"&&V&&!G', 'B++,K!=="blur"&&V&&!G'),
        "شرطُ النزع على غير النوع": ('B++,K==="blur"&&V&&!G', 'B++,y==="blur"&&V&&!G'),
        "النزعُ بلا حارس الهدم": ('B++,K==="blur"&&V&&!G.isDestroyed()&&', 'B++,K==="blur"&&V&&'),
        "الانهيارُ يستدعي غيرَ الغطاء": ('"render-process-gone",R)', '"render-process-gone",f)'),
        "اللونُ قبل نزع المادّة": ('K==="blur"&&V&&!G.isDestroyed()&&G.setVibrancy(null),H(this.themeMainService.getBackgroundColor())', 'H(this.themeMainService.getBackgroundColor()),K==="blur"&&V&&!G.isDestroyed()&&G.setVibrancy(null)'),
        "لونٌ غيرُ لون السمة": ("this.themeMainService.getBackgroundColor()", "this.themeMainService.getColorScheme()"),
        "إطارٌ واحدٌ لا إطاران": ("requestAnimationFrame(() => requestAnimationFrame(() => r(0)))", "requestAnimationFrame(() => r(0))"),
        "شفّافةٌ فورَ إنشائها": ("p.add(this._win);", 'p.add(this._win);this._win.setBackgroundColor("#00000000");'),
        "مُصمَتةٌ بعد أن شفّت": ("p.add(this._win);", 'p.add(this._win);this._register(this.onDidSignalReady(()=>this._win.setBackgroundColor("#111111")));'),
        "لونٌ بعد الكتلة بـ?.": ("p.add(this._win);", 'p.add(this._win);this._win?.setBackgroundColor("#111111");'),
        "لونٌ بعد الكتلة لنافذةٍ من قائمة": ("p.add(this._win);", 'p.add(this._win);X()[0].setBackgroundColor("#111111");'),
        "لونٌ بعد الكتلة مكانَ لون المتصفّح المدمج": ("this._view.setBackgroundColor(e)", "this._win.setBackgroundColor(e)"),
        "مادّةُ ماك تُلغى بعد الإنشاء": ("p.add(this._win);", "p.add(this._win);this._win.setVibrancy(null);"),
        "مادّةٌ تُلغى بعد الإنشاء": ("p.add(this._win);", 'p.add(this._win);this._win.setBackgroundMaterial("none");'),
        "مادّةٌ تُحذَف قبل الإنشاء": ("let y=e.isSessionsWindow", "delete W.vibrancy;let y=e.isSessionsWindow"),
        "مادّةٌ تُلغى قبل الإنشاء": ("let y=e.isSessionsWindow", "W.vibrancy=void 0;let y=e.isSessionsWindow"),
        "خياراتٌ تُكتَب فوقها قبل الإنشاء": ("let y=e.isSessionsWindow", "Object.assign(W,{vibrancy:void 0});let y=e.isSessionsWindow"),
        "الصفحةُ مُصمَتة": ("html, body { background: transparent !important; }", "html, body { background: white; }"),
        "طبقةُ الأزرار مُصمَتةٌ عند الإنشاء": ('K&&typeof W.titleBarOverlay=="object"&&(W.titleBarOverlay.color=O)', "0"),
        "لونُ طبقة الأزرار مُصمَت": ('O="#00000000"', 'O="#1e1e1eff"'),
        "حالُ الشاشة الكاملة لا تُحفَظ": ("(this.mihrabEmulatedFullScreen=e)", "0"),
        "حالُ الشاشة الكاملة لا تُقرأ": ("return this.mihrabEmulatedFullScreen;", "return!1;"),
        "بشرط إصدار ويندوز على ماك": ("V||Number(", "Number("),
        "ماك خارج النوع": ("if(!(F||V)||M(i))", "if(!F||M(i))"),
        "بشرط frame على ماك": ("(V||W.frame===!1)", "W.frame===!1"),
        "المادّتان مبدَّلتان": ('K==="blur"&&V?W', 'K==="blur"&&F?W'),
        "وضعُ النظام على ويندوز وحده": ('F||V?"auto"', 'F?"auto"'),
        "وضعُ النظام على لينكس": ('F||V?"auto"', 'F||L?"auto"'),
        "لونٌ لاحقٌ يغطّي": ("let y=e.isSessionsWindow", 'W.backgroundColor="#1e1e1e";let y=e.isSessionsWindow'),
        "مادّةٌ تُنزَع بعد الإنشاء": ("k.add(G),", "k.add(G),G.setVibrancy(null),"),
        "حفظُ الألوان يعيدها مُصمَتة": ("k.has(r)||r.setBackgroundColor", "r.setBackgroundColor"),
    }
    # وما يجاور الكتلةَ ولا يمسّ الخلفيّة يُقبل: فحصٌ يحمرّ لسطرٍ سليمٍ في المنبع يُعطّل الترقيةَ بلا عطب.
    main_ok = {
        "حذفُ خيارٍ آخر": "delete W.icon;",
        "قراءةُ الخيار": "if(W.transparent===!0)f();",
        "حذفُ خيارٍ يبدأ اسمُه باسمها": "delete W.transparentTitle;",
    }
    wb_bad = {
        "وضعُ النظام بشرطٍ مكرَّر": ("default:F||V?", "default:F||F?"),
        "وضعُ النظام على لينكس": ("default:F||V?", "default:F||L?"),
        "وضعُ النظام على ويندوز وحده": ("default:F||V?", "default:F?"),
        "إعادةُ التشغيل بلا ماك": ("i(!L&&this", "i(!V&&!L&&this"),
        "إعادةُ التشغيل على لينكس وحده": ("i(!L&&this", "i(L&&this"),
    }
    wrong = [f"الصحيحُ مرفوض ({n})" for n, fn, s in (("الرئيسة", inj.backdrop_main, BACKDROP_MAIN_MIN), ("الواجهة", inj.backdrop_workbench, BACKDROP_WB_MIN))
             if not passes(fn, s)]
    for fn, sample, bad in ((inj.backdrop_main, BACKDROP_MAIN_MIN, main_bad), (inj.backdrop_workbench, BACKDROP_WB_MIN, wb_bad)):
        for name, (old, new) in bad.items():
            assert sample.count(old) == 1, f"عيّنةُ «{name}»: الوسمُ وقع {sample.count(old)} مرّة"
            if passes(fn, sample.replace(old, new)):
                wrong.append(f"مقبولٌ خطأً: {name}")
    anchor = "let y=e.isSessionsWindow"
    wrong += [f"مرفوضٌ خطأً: {name}" for name, extra in main_ok.items()
              if not passes(inj.backdrop_main, BACKDROP_MAIN_MIN.replace(anchor, extra + anchor))]
    # ويندوز وماك مبدَّلان في الرقعة كلِّها (والمنبعُ كما هو): لا يكشفه إلّا ربطُ الاسمين بشيفرة المنبع.
    up = ('F?N(r,"resources/win32/sessions.ico")', "V&&e.height!==void 0")
    swapped = swap(BACKDROP_MAIN_MIN).replace(swap(up[0]), up[0]).replace(swap(up[1]), up[1])
    if passes(inj.backdrop_main, swapped):
        wrong.append("مقبولٌ خطأً: ويندوز وماك مبدَّلان")
    # ولكلّ اسمٍ رابطُه وحدَه: أحدُهما لينكس في الرقعة كلِّها، والمنبعُ كما هو.
    for name, os_name, anchor in (("لينكس مكانَ ويندوز", "F", up[0]), ("لينكس مكانَ ماك", "V", up[1])):
        one = re.sub(rf"(?<![\w$]){os_name}(?![\w$])", "L", BACKDROP_MAIN_MIN.replace(anchor, "@@")).replace("@@", anchor)
        if passes(inj.backdrop_main, one):
            wrong.append(f"مقبولٌ خطأً: {name}")
    assert not wrong, "فحصُ L2 للنافذة التي يُرى ما خلفها يخطئ على عيّنات المُصغِّر: " + "؛ ".join(wrong)
    src = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    for call in ("    backdrop_main(mj)\n", "    backdrop_workbench(wb)\n"):
        assert call in src, f"فحصُ الحزمة لا يستدعي {call.strip()} — مختبَرةٌ ولا يستعملها"


def _clear_overlay_table(wt):
    """يُشغِّل ‏mihrabClearOverlay كما تكتبها الرقعةُ (بلا أنواعها) بـnode على كلّ (ويندوز، في مجموعة الزجاج، في مجموعة الوكلاء)."""
    i = wt.index("export function mihrabClearOverlay(")
    fn = wt[i:wt.index("\n}\n", i) + 2]
    js = fn.replace("export function mihrabClearOverlay(win: electron.BrowserWindow): boolean {", "function mihrabClearOverlay(win) {")
    assert js.startswith("function mihrabClearOverlay(win) {") and "<" not in js, f"توقيعُ mihrabClearOverlay تغيّر فلا يُشغَّل: {fn[:120]}"
    cases = [[w, b, o] for w in (True, False) for b in (False, True) for o in (False, True)]
    script = ("const C=JSON.parse(process.argv[1]);const out={};for(const [w,b,o] of C){const isWindows=w;"
              "const mihrabBackdropWindows={has:()=>b};const mihrabOpaqueOverlayWindows={has:()=>o};"
              "const f=eval('('+process.argv[2]+')');out[JSON.stringify([w,b,o])]=f({})===true;}console.log(JSON.stringify(out));")
    try:
        res = subprocess.run(["node", "-e", script, json.dumps(cases), js], capture_output=True, text=True, encoding="utf-8", timeout=120)
    except FileNotFoundError:
        raise AssertionError("لا node — جدولُ mihrabClearOverlay لا يُشغَّل")
    assert res.returncode == 0, f"تعذّر تشغيلُ mihrabClearOverlay: {res.stderr[-300:]}"
    return json.loads(res.stdout)


# ‏الخصائصُ الاتّجاهيّة: أسماءٌ بعينها، وكلُّ خاصّيّةٍ ينتهي اسمُها أو مقطعٌ منه بجهةٍ فيزيائيّة أو منطقيّة.
_DIRECTIONAL_PROPS = ("direction", "text-align", "float", "clear", "unicode-bidi", "writing-mode",
                      "text-indent", "flex-direction", "order", "transform", "translate", "left", "right")


_DIRECTIONAL_RE = re.compile(r"-(left|right)(-|$)|-inline(-|$)|(^|-)(start|end)-(start|end)")


def _split_css_values(value):
    """يقسم قيمةَ CSS على المسافات **خارج** الأقواس: ‏`calc(a + b) 0` قيمتان لا أربع."""
    out, depth, cur = [], 0, ""
    for ch in value:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == " " and depth == 0:
            if cur:
                out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def _css_calls(text, name):
    """متونُ كلِّ استدعاءٍ `name(…)` في النصّ بأقواسٍ متوازنة (‏`radial-gradient(… color-mix(…) …)` كاملًا)."""
    out, i = [], 0
    while True:
        i = text.find(name + "(", i)
        if i < 0:
            return out
        j, depth = i + len(name) + 1, 1
        while j < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[j], 0)
            j += 1
        out.append(text[i + len(name) + 1:j - 1])
        i = j


def _horizontally_centred(value):
    """‏`background-position` متماثلٌ حول المحور العموديّ: المحورُ الأفقيُّ ‏center/50% وحده — ‏`0` أو `10%`
    أوّلَ القيمة جهةٌ (يسار)، وكلمةٌ عموديّةٌ أوّلًا (‏`top 10%`) تجعل الثانيةَ هي الأفقيّة (مراجعةُ الاختبارات)."""
    centre = ("center", "50%")
    vals = _split_css_values(value)
    if len(vals) == 1:
        return vals[0] in centre + ("top", "bottom")
    if len(vals) == 2:
        first, second = vals
        if first in ("top", "bottom"):
            return second in centre
        return first in centre
    return False


def _directional_violation(prop, value):
    """سببٌ نصّيٌّ إن كانت الخاصّيّةُ أو قيمتُها تعرف الاتّجاه، وإلّا None."""
    if prop in _DIRECTIONAL_PROPS or _DIRECTIONAL_RE.search(prop):
        return prop
    if prop == "scale":
        # تكبيرٌ متساوٍ موجبٌ متماثلٌ حول المحور؛ قيمةٌ سالبةٌ أو محوران مختلفان يقلبان أو يميلان جهة.
        vals = _split_css_values(value)
        if not (all(re.fullmatch(r"[\d.]+%?", v) for v in vals) and len(set(vals)) == 1):
            return "scale: " + value
    if prop == "background":
        # موضعٌ قبل الصورة أو بعدها (‏`0 0 url(x)` · `url(x) 0 0`) — مراجعةُ الاختبارات S11. ما عدا الصورَ والتكرارَ
        # والألوانَ والدوالَّ من الكلمات قيمةُ موضعٍ (وما بعد `/` حجم).
        for layer in _split_selector_list(value):
            words = [w for w in _split_css_values(layer.strip())
                     if "(" not in w and not w.startswith("#") and w not in (
                         "no-repeat", "repeat", "repeat-x", "repeat-y", "round", "space", "transparent",
                         "fixed", "scroll", "local", "border-box", "padding-box", "content-box", "text")]
            if "/" in words:
                words = words[:words.index("/")]
            pos = [w for w in words if re.match(r"^(-?[\d.]+(%|px|em|rem)?|left|right|center|top|bottom)$", w)]
            if pos and not _horizontally_centred(" ".join(pos[:2])):
                return "background بموضعٍ أفقيّ: " + layer.strip()[:60]
    if prop.startswith("background-position") and not _horizontally_centred(value):
        return prop + ": " + value
    if prop == "box-shadow":
        for layer in _split_selector_list(value):  # الفاصلةُ في المستوى الأعلى وحده
            vals = [v for v in _split_css_values(layer.strip()) if v != "inset"]
            if not vals:
                continue
            x = vals[0]
            num = re.match(r"^-?[\d.]+", x)
            if (num and float(num.group()) != 0) or x.startswith(("var(", "calc(")):
                return "box-shadow بإزاحةٍ أفقيّةٍ أو غيرِ معروفة: " + layer.strip()
    if prop == "inset":
        vals = _split_css_values(value)
        if not (len(vals) in (1, 2, 3) or (len(vals) == 4 and vals[1] == vals[3])):
            return "inset غيرُ متماثل: " + value
    return None


@check("mihrab-glass.css: كلُّ قاعدةٍ خلف بوّابة الزجاج المنبعيّة وسمتَي محراب، وبلا اتّجاه",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/package.json", "extensions/mihrab-welcome/package.json", "patches/manifest.py"])
def _glass_css_lint():
    """يحرس ما يجعل الزجاجَ آمنًا: أنّه **لا يظهر إلّا حيث قرّر المنبعُ أنّ الزجاجَ ممكن**.

    ‏(١) كلُّ محدّدٍ يحمل صنفَ البوّابة `modern-ui-frosted-glass` **شرطًا** — لا داخل `:not()` ولا بادئةً
        لصنفٍ آخر (مراجعةُ الاختبارات: كانت مطابقةَ سلسلةٍ جزئيّة فمرّ `:not(.modern-ui-frosted-glass)`).
    ‏(٢) وكلُّ محدّدٍ يحمل صنفَ سمةِ زجاجٍ واحدًا على الأقلّ مشتقًّا من package.json (قاعدةٌ تخصّ
        الداكنةَ وحدها مشروعة)، ولا صنفَ سمةٍ غيرُها في الورقة.
    ‏(٣) لا خاصّيّةَ اتّجاهيّة: كلُّ ما يسمّي جهةً فيزيائيّةً أو منطقيّة (‏`-left/-right` و`-inline`
        و`start-start`…)، و`translate`، و`background-position` بجهة، وظلٌّ بإزاحةٍ أفقيّة، و`inset`
        غيرُ متماثل حول المحور العموديّ.
    ‏(٤) القيمُ التي يقرؤها حارسُ التباين معرَّفةٌ **مرّةً واحدة** ومستعملةٌ فعلًا: الأسطحُ الثلاثة من
        `var(--mihrab-glass-tint)` والتوهّجان من لونَي السمة — وإلّا قاس الحارسُ شيئًا لا يُرسَم.
    """
    text = _read(os.path.join(ROOT, M.GLASS_CSS))
    assert text.count("{") == text.count("}"), "أقواس CSS غير متوازنة في ورقة الزجاج"
    body = _strip_css_comments(text)
    rules = _css_rules_any_depth(body)
    assert len(rules) >= 5, f"{len(rules)} قاعدةً فقط حُلِّلت من {M.GLASS_CSS} — المِسطرةُ لا ترى الورقة"
    classes = _glass_theme_classes()
    # ‏[T243] خارج البوّابة متغيّرٌ واحد: شفافيّةُ الاختصار في الفاتحة، فالقائمةُ تُقرأ بلا زجاجٍ أيضًا. بنصّها وحدها.
    # التطبيعُ هنا لا في _css_decls وحدَه: عطبُها يبقى يقع على فحصها أدناه.
    flat_rule = lambda sel, d: (" ".join(sel.split()), [(k, " ".join(v.split())) for k, v in _css_decls(d)])
    bare = [flat_rule(sel, d) for sel, d in rules if "--mihrab-menu-keybinding-opacity" in d]
    light = (f".monaco-workbench.{classes['mihrab-light-color-theme.json']}", [("--mihrab-menu-keybinding-opacity", "0.85")])
    assert bare == [light], f"شفافيّةُ الاختصار ليست قاعدةً واحدةً للسمة الفاتحة خارج بوّابة الزجاج: {bare} [T243]"
    for sel, _decls in rules:
        if flat_rule(sel, _decls) == light:
            continue
        for part in _split_selector_list(sel):
            positive = _strip_not(part)
            if _is_shape_rule(part):
                assert any(_has_class(positive, c) for c in classes.values()), part[:70]
                continue
            assert _has_class(positive, M.GLASS_GATE_CLASS), (
                f"محدّدٌ في {M.GLASS_CSS} خارج بوّابة الزجاج: «{part[:70]}» — يرسم زجاجًا مع "
                "التباين العالي أو تقليل الشفافيّة أو بلا معالجٍ رسوميّ")
            assert any(_has_class(positive, c) for c in classes.values()), (
                f"محدّدٌ في {M.GLASS_CSS} لا يحمل صنفَ سمةٍ من سمتَي محراب: «{part[:70]}»")
    found = set(re.findall(r"mihrab-mihrab-themes-[A-Za-z0-9_-]+", body))
    stray = found - set(classes.values())
    assert not stray, (
        f"صنفُ سمةٍ في {M.GLASS_CSS} لا تشتقّه package.json: {sorted(stray)} — "
        "إمّا انجرف عن اسم ملفّ السمة (فلا يطابق شيئًا) وإمّا سمةٌ خارج الزجاج")
    for sel, decls in rules:
        for prop, value in _css_decls(decls):
            if prop.startswith("--"):
                continue
            why = _directional_violation(prop, value)
            assert why is None, (
                f"خاصّيّةٌ اتّجاهيّةٌ «{why}» في {M.GLASS_CSS} («{sel[:50]}») — "
                f"الزجاجُ متماثلٌ حول المحور؛ ما يخصّ الاتّجاه مكانُه {M.CSS_PATCH}")
    # (٤) التعريفُ الواحد والاستعمالُ الفعليّ.
    # التوهّجان يُعرَّفان مرّتين عن قصد: القيمةُ المقيسة، وخفوتُها في النافذة غير النشطة — بشرط أن يكون الخفوتُ
    # أدنى (والحارسُ يقيس الأعلى). وما سواهما مرّةً واحدة.
    for var in ("--mihrab-glow-teal", "--mihrab-glow-bottom"):
        vals = [float(x) for x in re.findall(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body)]
        assert len(vals) == 2 and vals[1] < vals[0], (
            f"{var}: المتوقَّعُ تعريفٌ مقيسٌ ثمّ خفوتٌ أدنى للنافذة غير النشطة، والموجود {vals}")
        inactive = [d for s_, d in _css_rules_any_depth(body) if ".part.titlebar.inactive" in s_ and var in d]
        assert len(inactive) == 1, f"{var}: خفوتُه ليس في قاعدة النافذة غير النشطة وحدَها"
    # التعريفُ الواحد في النافذة المُصمَتة؛ وكتلةُ النافذة الشفّافة تعيد تعريفَ الكثافة بأرضيّتها ويقيسها حارسُها.
    body = _glass_body()
    defs = re.findall(r"(--mihrab-[\w-]+)\s*:", body)
    for var in ("--mihrab-glass-tint-base", "--mihrab-glass-tint",
                "--mihrab-glass-header-tint", "--mihrab-glass-sidebar", "--mihrab-glass-panel",
                "--mihrab-glass-activitybar", "--mihrab-glass-header"):
        assert defs.count(var) == 1, (
            f"{var} معرَّفٌ {defs.count(var)} مرّة في {M.GLASS_CSS} — حارسُ التباين يقرأ تعريفًا واحدًا")
    for var in ("--mihrab-glass-sidebar", "--mihrab-glass-panel", "--mihrab-glass-activitybar"):
        val = re.search(re.escape(var) + r"\s*:\s*([^;]+);", body).group(1)
        assert "var(--mihrab-glass-tint)" in val, (
            f"{var} لا يستعمل var(--mihrab-glass-tint) — كثافةٌ حرفيّةٌ لا يقيسها حارسُ التباين: {val}")
    assert "var(--mihrab-glass-header-tint)" in re.search(r"--mihrab-glass-header\s*:\s*([^;]+);", body).group(1)
    # ‏(٤ب) التوهّجاتُ متناظرةٌ حول المحور العموديّ (الورقةُ تعلّل ذلك: شريطٌ جانبيٌّ يمينًا في RTL ويسارًا
    #     لمن قلب الاتّجاه): لكلّ توهّجٍ في ‎100%‎ نظيرُه في ‎0%‎ بالحجم واللون نفسَيهما. ورأسُ القسم يُرسَم
    #     من متغيّره المقيس (مراجعةُ الاختبارات، الجولة 3).
    # المتنُ كلُّه يُقارَن (الحجمُ واللونُ ونقاطُ الإيقاف) بعد حذف الموضع — لا ما قبل أوّل قوس (مراجعةُ الاختبارات R5)؛
    # وكلُّ ‏radial-gradient توهّجٌ مقيسٌ من ‏color-mix بمتغيّرَي التوهّج — لا لونٌ حرفيٌّ يفلت من التناظر
    # ومن نموذج التباين معًا (R6).
    by_pos = {}
    for g in _css_calls(body, "radial-gradient"):
        m = re.match(r"\s*([^,]*?)\s+at\s+(\d+%)\s+(\d+%)\s*,(.*)$", g, re.S)
        assert m, f"توهّجٌ بلا موضعٍ صريح في {M.GLASS_CSS}: {g[:60]}"
        size, x, y, rest = m.groups()
        assert re.match(r"\s*color-mix\(in srgb, var\(--mihrab-glow-color\) "
                        r"var\(--mihrab-glow-(teal|bottom)\), transparent\)", rest), (
            f"توهّجٌ ليس من لون التمييز بنسبتَي التوهّج المقيستين: {g[:80]} — يُرسَم ما لا يُقاس")
        by_pos[(x, y)] = " ".join((size + "|" + rest).split())
    assert by_pos, f"لا توهّجاتٍ في {M.GLASS_CSS}"
    for (x, y), val in by_pos.items():
        mirror = ({"0%": "100%", "100%": "0%"}.get(x, x), y)
        assert by_pos.get(mirror) == val, f"التوهّجُ عند {x} {y} بلا نظيرٍ متماثلٍ عند {mirror[0]} {y}: {val} ≠ {by_pos.get(mirror)}"
    # ولا تدرّجٌ مخروطيٌّ أو متكرّر: لا يمرّ بفحص التناظر ولا بنموذج التباين (مراجعةُ الاختبارات S10).
    for kind in ("conic-gradient", "repeating-linear-gradient", "repeating-radial-gradient", "repeating-conic-gradient"):
        assert kind + "(" not in body, f"‏{kind} في {M.GLASS_CSS} — خارجَ فحص التناظر والتباين"
    # والتدرّجاتُ الخطّيّةُ رأسيّةٌ (‏0/180deg أو to top/bottom): ‏160deg كان ضوءًا من اليسار في الاتّجاهين
    # يناقض توهّجَ الجهة الأخرى (مراجعةُ التجربة).
    for g in _css_calls(body, "linear-gradient"):
        first = g.split(",", 1)[0].strip()
        if re.match(r"(-?[\d.]+(deg|turn|rad)|to\s)", first):
            assert re.fullmatch(r"(0|180)deg|0turn|0\.5turn|to (top|bottom)", first), (
                f"تدرّجٌ خطّيٌّ مائل «{first}» في {M.GLASS_CSS} — يعرف جهةً فلا يتماثل حول المحور")
    assert re.search(r"--vscode-sideBarSectionHeader-background\s*:\s*var\(--mihrab-glass-header\)", body), (
        "رأسُ القسم لا يُرسَم من --mihrab-glass-header — الحارسُ يقيس كثافةً غيرَ المرسومة")
    # ‏(٥) والمقيسُ هو المرسوم (مراجعةُ الاختبارات، الجولة الثانية): معادلةُ الكثافة بنصّها (‏`min` أو إشارةٌ مقلوبة
    #     كانا ينزلان بها إلى ‎15%‎ والحارسُ يقرأ الأساسَ وحده)، واللمعةُ من متغيّرَيها لا أبيضَ حرفيًّا، وكلُّ
    #     طبقةٍ زخرفيّةٍ على بطاقةٍ ترسم متغيّرَ سطحها لا كثافةً مكتوبة.
    # [AC-04] الكثافةُ تتبع إعدادَ المنبع نقطةً بنقطة، وتنزل عن الأساس حتّى ‎15%‎ — فيقيسها حارسُ «المظهر» عند كلّ
    # كثافةٍ بتوهّجٍ يخفّفه الامتداد (‏_accent_look)، بهذه المعادلة نفسِها (‏glassFor).
    tint = " ".join(re.search(r"--mihrab-glass-tint\s*:\s*([^;]+);", body).group(1).split())
    assert tint == "calc(var(--mihrab-glass-tint-base) + var(--modern-ui-glass-opacity, 80%) - 80%)", (
        f"معادلةُ --mihrab-glass-tint تغيّرت: «{tint}» — حارسُ المظهر يقيس الكثافةَ بهذه المعادلة وحدَها")
    # ولونُ التوهّج: اللونُ الذي يكتبه الامتداد (شفافيّتُه قوّةُ التوهّج)، وإلّا لونُ التمييز كاملًا — كافتراض
    # المساهَم في ‏package.json، فالامتدادُ الغائبُ والامتدادُ الذي لم يكتب شيئًا يرسمان الشيءَ نفسَه.
    # واحتياطُه لمن عطّل الامتداد: لونُ التمييز يخفّ نقطتين لكلّ نقطةٍ تشفّ تحت الافتراض — يقيسه ‏_accent_look عند كلّ كثافة.
    gc = " ".join(re.search(r"--mihrab-glow-color\s*:\s*([^;]+);", body).group(1).split())
    assert gc == ("var(--vscode-mihrab-glassGlow, color-mix(in srgb, var(--vscode-focusBorder) calc(100% - max(0%, 80% - "
                  "var(--modern-ui-glass-opacity, 80%)) * 2), transparent))"), f"--mihrab-glow-color ليس بالصيغة المقيسة: «{gc}»"
    # ولا تضبط الورقةُ لونَ التوهّج نفسَه: قيمةٌ فيها تغلب ما يكتبه الامتدادُ فيُرسَم ما لم يُقَس (مراجعةُ الاختبارات).
    assert not re.search(r"--vscode-mihrab-glassGlow\s*:", body), "الورقةُ تضبط ‏--vscode-mihrab-glassGlow — تغلب ما يكتبه الامتداد"
    assert defs.count("--mihrab-glow-color") == 1, "--mihrab-glow-color معرَّفٌ أكثرَ من مرّة"
    pkg = json.load(open(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json"), encoding="utf-8"))
    glow_c = [c for c in pkg.get("contributes", {}).get("colors", []) if c.get("id") == "mihrab.glassGlow"]
    assert len(glow_c) == 1 and set(glow_c[0]["defaults"].values()) == {"focusBorder"} and len(glow_c[0]["defaults"]) == 4, (
        f"‏mihrab.glassGlow غيرُ مساهَمٍ بافتراض ‏focusBorder في الأنواع الأربعة: {glow_c}")
    sheen_val = re.search(r"--mihrab-glass-sheen\s*:\s*([^;]+);", body).group(1)
    assert "var(--mihrab-glass-sheen-top)" in sheen_val and "var(--mihrab-glass-sheen-bottom)" in sheen_val, (
        "اللمعةُ لا تُرسَم من --mihrab-glass-sheen-top/-bottom — الحارسُ يقيس غيرَ ما يُرسَم")
    assert not re.search(r"white\s+\d", sheen_val), f"نسبةُ أبيضَ حرفيّةٌ في اللمعة: {sheen_val}"
    for sel, decls in rules:
        if "::before" not in sel or ".part" not in sel:
            continue
        for prop, value in _css_decls(decls):
            if prop == "background":
                assert re.fullmatch(r"var\(--mihrab-glass-sheen\),\s*var\(--mihrab-glass-(sidebar|panel|activitybar|titlebar)\)", value), (
                    f"طبقةُ بطاقةٍ ترسم غيرَ متغيّرَي اللمعة والسطح: «{sel[-60:]}» ← {value}")
    for var, color in (("--mihrab-glow-teal", "--mihrab-glow-color"), ("--mihrab-glow-bottom", "--mihrab-glow-color")):
        # **كلُّ** استعمالٍ للنسبة من اللون نفسِه — لا أحدُها: توهّجٌ واحدٌ بلونٍ آخر يكفي ليُرسَم ما لا يُقاس.
        uses = re.findall(r"color-mix\(\s*in\s+srgb\s*,\s*([^,]+?)\s+var\(" + re.escape(var) + r"\)", body)
        assert uses and all(u.strip() == f"var({color})" for u in uses), (
            f"التوهّجُ {var} يُمزَج بغير {color}: {uses} — الحارسُ يقيس لونًا لا يُرسَم")


def _saturate(hexc, amount, linear):
    """‏`saturate()` بمصفوفة Filter Effects، في sRGB أو في الخطّيّ (‏color-interpolation-filters).
    لا نعرف أيَّ الفضاءين يطبّقه Chromium على ‏backdrop-filter دون قياسٍ حيّ — فيُحسَب الاثنان ويغلب الأسوأ."""
    s = amount
    m = ((0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s),
         (0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s),
         (0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s))
    c = [x / 255 for x in _parse_hex(hexc)]
    if linear:
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    out = [min(1.0, max(0.0, sum(m[i][j] * c[j] for j in range(3)))) for i in range(3)]
    if linear:
        out = [12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in out]
    return "#" + "".join(f"{round(x * 255):02X}" for x in out)


def _split_top_commas(value):
    """يقسم قائمةَ طبقاتٍ على الفواصل **خارج** الأقواس."""
    out, depth, cur = [], 0, ""
    for ch in value:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return out + [cur.strip()] if cur.strip() else out


@check("mihrab-glass.css: القشرةُ توهّجاتٌ وحدَها — لا بلاطةَ زخرفةٍ تقطعها الفجواتُ أسهمًا",
       subject="patches/mihrab-glass.css")
def _glass_shell_no_tile():
    """فجوةُ ‎10px‎ (القسم 2) أضيقُ من أيّ بلاطةٍ تُرسَم على القشرة: لا يظهر منها في الفجوة إلّا طرفٌ مقصوص.
    كانت زخرفةٌ نجميّةٌ ‎48px‎ تبدو أسهمًا ومقابضَ سحب، ثمّ حُصرت في إطار النافذة فانتقلت الأسهمُ إلى حافّتَيها
    (مراجعتا التجربة والشيفرة)؛ فحُذفت بقرار المالك. وهذا الحارسُ يمنع عودتَها أو بلاطةً غيرَها إلى القشرة:
    كلُّ طبقاتها تدرّجاتٌ بمقاس النافذة، بلا صورةٍ ولا مقاسِ بلاطة.
    """
    body = _glass_body()
    rules = [d for sel, d in _css_rules_any_depth(body) if sel.rstrip().endswith("> .monaco-grid-view")]
    assert len(rules) == 1, f"قاعدةُ القشرة وُجدت {len(rules)} مرّة"
    decls = dict(_css_decls(rules[0]))
    image = decls.get("background-image")
    assert image, "لا background-image في قاعدة القشرة — أين التوهّجات؟"
    layers = _split_top_commas(image)
    tiles = [x[:60] for x in layers if not x.startswith(("radial-gradient(", "linear-gradient("))]
    assert not tiles, f"طبقةٌ غيرُ تدرّجٍ على القشرة (بلاطة؟): {tiles}"
    # وما يُدخل بلاطةً من بابٍ آخر في الورقة كلِّها: الاختصارُ `background:` على القشرة، ومقاسُ خلفيّةٍ في أيّ قاعدةٍ
    # تستهدف القشرة، وطبقةٌ زائفةٌ عليها (مراجعةُ الشيفرة م-٤).
    for sel, d in _css_rules_any_depth(body):
        if ".monaco-grid-view" not in sel or ".monaco-grid-view " in sel:
            continue
        dd = dict(_css_decls(d))
        assert "background" not in dd, f"الاختصارُ background على القشرة («{sel[:60]}») يتجاوز هذا الحارس"
        # ‏`::before` والصيغةُ القديمةُ `:before`/`:after` سواء (مراجعةُ الاختبارات T7).
        assert not re.search(r"::?(before|after)\b", sel), (
            f"طبقةٌ زائفةٌ على القشرة («{sel[:60]}») — بلاطةٌ لا يراها الحارس")
        # وكلُّ قاعدةٍ على القشرة — لا الرئيسةُ وحدَها — تدرّجاتٌ فقط (نسخةُ حالةٍ كـ`:not(.x)` — T8).
        extra = [x[:60] for x in _split_top_commas(dd.get("background-image", ""))
                 if x and not x.startswith(("radial-gradient(", "linear-gradient("))]
        assert not extra, f"طبقةٌ غيرُ تدرّجٍ على القشرة في «{sel[:60]}» (بلاطة؟): {extra}"
        size = dd.get("background-size")
        assert size is None or all(v == "100% 100%" for v in _split_top_commas(size)), (
            f"background-size = {size} — مقاسُ بلاطةٍ على القشرة تقطعه الفجواتُ")


@check("mihrab-glass.css: قاعدةُ القوائم على حاوياتها الأربع، ومضيفُ الظلّ مجرّدًا بلا :has() ولا :host",
       subject="patches/mihrab-glass.css")
def _glass_menu_hosts():
    """متغيّراتُ القوائم تعبر حدَّ الظلّ بالوراثة من المضيف — فالمضيفُ يُطابَق **مجرّدًا**: القائمةُ داخل ظلّه لا في
    ذرّيّته، و`:has(.monaco-menu-container)` لا يرى داخل الظلّ فلا يطابق أبدًا (سقط بها زجاجُ قائمة سياق المحرّر
    كلُّه، ولم يمسكه إلّا L3 — مراجعتا الشيفرة والاختبارات). ويُمسَك هنا ثابتًا بلا بناء."""
    body = _glass_body()
    m = re.search(r"([^{}]+)\{[^{}]*--mihrab-menu-item-height\s*:\s*var\(--mihrab-glass-menu-item-height\)", body)
    assert m, "لا قاعدةَ تضبط --mihrab-menu-item-height من --mihrab-glass-menu-item-height"
    sels = [" ".join(s.split()) for s in _split_top_commas(m.group(1).strip())]
    host = [s for s in sels if ".shadow-root-host" in s]
    assert all(not re.search(r":has\(|:host", s) for s in host), (
        f"مضيفُ الظلّ بشرطٍ لا يرى داخل الظلّ: {host} — ‏:has()/:host لا يبلغان القائمة فيسقط زجاجُ قائمة المحرّر")
    tails = [s.rsplit(") ", 1)[-1] for s in sels]
    want = [".context-view.monaco-menu-container", ".shadow-root-host", ".menubar-menu-items-holder", ".action-widget"]
    assert sorted(tails) == sorted(want), f"حاوياتُ القائمة {tails} لا {want}"
    # بنودُ ‏.action-widget صفوفُ قائمةٍ تأخذ ‏cornerRadius-small من قاعدة ‏.modern-ui في المنبع (‎4px‎) لا ‏medium:
    # فيأخذ الصفُّ نفسُه زاويةَ البند (قِيس على البناء: ‎4px‎ ⇐ ‎8px‎ — مراجعةُ التجربة)، لا ‏small كلُّه في القائمة (مراجعةُ الشيفرة).
    aw = [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
          if [" ".join(s.split()).rsplit(") ", 1)[-1] for s in _split_top_commas(x.group(1).strip())]
          == [".action-widget .monaco-list .monaco-list-row:not(.separator)"]
          and re.search(r"(?<![-\w])border-radius\s*:\s*var\(--mihrab-glass-menu-item-radius\)", x.group(2))]
    # ‏cornerRadius-small على أيّ قاعدةٍ في ‏.action-widget لا على ‏`.action-widget {` وحدها (مراجعةُ الاختبارات).
    assert not [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
                if ".action-widget" in x.group(1) and re.search(r"--vscode-cornerRadius-small\s*:", x.group(2))], (
        "‏cornerRadius-small مضبوطٌ على ‏.action-widget كلِّها — يبلغ منزلقَ التمرير وحقلَ البحث وأزرارَ الرأس")
    assert aw, "بنودُ القوائم الحديثة (‏.action-widget) بزاوية ‏cornerRadius-small المنبع (‎4px‎) لا زاويةِ بند القائمة"
    # الحافّةُ للوحة المفاتيح لا للفأرة: البندُ المركَّزُ **تحت المؤشّر** وحده بلا حافّة، في القائمتين اللتين في الصفحة
    # (قِيس: ‏:focus-visible يطابق عند المرور فلا تعمل قاعدةُ المنبع — مراجعةُ التجربة). بلا ‏:hover تسقط حافّةُ لوحة المفاتيح كلُّها.
    # درجاتُ النافذة القصيرة (مراجعتا الشيفرة والاختبارات): ‏‎≤848/804/756px‎ ⇐ ‏‎28/26/24px‎ **بهذا الترتيب** في المصدر — الأضيقُ
    # بعد الأوسع فيغلبه لتساوي الخصوصيّة — وكلٌّ خلف بوّابة السمتين. البندُ ‏h يحتاج نافذةً ‏‎≥ 23h + 154‎ (حدُّ القائمة ‏vh − 70
    # مقيسًا، و«ملف» بندًا ‏22 وهامشُ بند): فكلُّ درجةٍ يجب أن تبدأ فوق حدّ ما بعدها **بهامش ‎3px‎ على الأقلّ** — الحدُّ مقيسٌ
    # تقريبًا (‏~70)، وبهامش ‎1px‎ يكفي بكسلٌ ليختفي «خروج» (مراجعتا التجربة والاختبارات).
    tiers = re.findall(r"@media\s*\(max-height:\s*(\d+)px\)\s*\{\s*([^{}]+?)\s*\{\s*--mihrab-glass-menu-item-height\s*:\s*(\d+)px\s*;\s*\}\s*\}", body)
    got = [(int(h), int(v)) for h, _s, v in tiers]
    assert got == [(848, 28), (804, 26), (756, 24)], (
        f"درجاتُ النافذة القصيرة {got} لا [(848, 28), (804, 26), (756, 24)] بهذا الترتيب — الأضيقُ يجب أن يأتي بعد الأوسع")
    for _h, sel, _v in tiers:
        assert re.search(r"floating-panels\.modern-ui-frosted-glass:is\(\.mihrab-[^)]*dark[^)]*,\s*\.mihrab-[^)]*light[^)]*\)\s*$", " ".join(sel.split())), (
            f"درجةُ النافذة القصيرة ليست خلف بوّابة سمتَي محراب: {sel[:90]}")
    base_h = float(re.search(r"--mihrab-glass-menu-item-height\s*:\s*(\d+)px", body).group(1))
    bounds = [(10**9, base_h)] + [(h, v) for h, v in got]
    # الدرجةُ الصغرى تمتدّ إلى ما دون حدّها، فلا شرطَ عليها (‏‎125%‎ على ‎1366×768‎ حدٌّ معروف).
    for (upper, v), (lower, _v2) in zip(bounds, bounds[1:]):
        need = 23 * v + 154
        assert lower + 1 - need >= 3, (
            f"البندُ {v:g}px يبدأ من نافذةٍ {lower + 1}px وهو يحتاج {need}px لتتّسع «ملف» بهامشِ بند — والهامشُ دون ‎3px‎")
    hv = [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
          if re.search(r"outline\s*:\s*none\s*!important", x.group(2))
          and ".action-menu-item" in x.group(1)]
    hv_tails = sorted(" ".join(s.split()).rsplit(") ", 1)[-1] for x in hv for s in _split_top_commas(x.group(1).strip()))
    assert hv_tails == sorted([".context-view.monaco-menu-container .monaco-menu .action-item.focused:hover > .action-menu-item",
                               ".menubar-menu-items-holder .monaco-menu .action-item.focused:hover > .action-menu-item"]), (
        f"حافّةُ البند تحت الفأرة: {hv_tails} — يجب أن تُخفى عن البند الذي تحت المؤشّر وحده (‏.focused:hover) في القائمتين")


@check("mihrab-glass.css: نصُّ القوائم الزجاجيّة واختصاراتُها ‎≥4.5:1‎، وحافّةُ التحديد ‎≥3:1‎، فوق المحرّر والقشرة والتوهّج حتّى أدنى شفافيّة",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "build/patch_menu_tokens.py", "patches/manifest.py"])
def _glass_menu_contrast(over=None, floor=None):
    """القائمةُ (القسم ٦) زجاجٌ مصبوغٌ بلون التمييز بكثافة «إعدادِ المستخدم ناقصَ عشر نقاط» — فوق ما يقع خلفها:
    المحرّرُ غالبًا، والقشرةُ وذروةُ توهّجها أحيانًا (قائمةُ شريط القوائم، وقائمةُ السياق قرب الحافّة). والإعدادُ
    ينزل إلى ‎50%‎ (‏ModernUIFrostedGlassOpacity.Minimum)، فالقائمةُ إلى ‎40%‎: يُقاس النصُّ عند الافتراضيّ وعند الأدنى،
    على خلفيّة القائمة وعلى البند المحدَّد (‏list.hoverBackground بلون التمييز). والتمويهُ لا يُحسَب (متشائم).
    """
    body = _glass_body()
    num = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body).group(1)) / 100
    tint, selection = num("--mihrab-glass-menu-tint"), num("--mihrab-glass-menu-selection")
    m = re.search(r"--modern-ui-glass-menu-background:\s*color-mix\(in srgb,\s*color-mix\(in srgb,\s*var\(--vscode-focusBorder\)\s*"
                  r"var\(--mihrab-glass-menu-tint\),\s*var\(--modern-ui-solid-menu-background\)\)\s*"
                  r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\),\s*transparent\)", body)
    assert m, "صيغةُ خلفيّة القائمة ليست المقيسة: مزجُ لون التمييز بلون القائمة، بكثافة الإعداد ناقصَ نسبة"
    off = float(m.group(1)) / 100
    v = _glass_values()
    theme_cls = _glass_theme_classes()

    # افتراضُ شفافيّة الاختصار من المُرقِّع نفسِه (قيمةُ المنبع) لا منسوخًا (مراجعةُ الشيفرة).
    kb_default = re.search(r'KB_OPACITY = "var\(--mihrab-menu-keybinding-opacity, ([\d.]+)\)"',
                           _read(os.path.join(ROOT, "build", "patch_menu_tokens.py")))
    assert kb_default, "KB_OPACITY في patch_menu_tokens.py ليس بالصيغة المقيسة"
    kb_default = float(kb_default.group(1))
    kb_rules = {fn: re.search(r"\." + re.escape(theme_cls[fn]) + r"\s*\{[^}]*--mihrab-menu-keybinding-opacity\s*:\s*([\d.]+)\s*;", body)
                for fn in M.GLASS_THEME_FILES}
    # كلُّ ضبطٍ للمتغيّر في الورقة يجب أن يُنسَب إلى قاعدة سمةٍ بعينها هنا — وإلّا قِيس الافتراضُ وهو غيرُ ما يُرسَم
    # (قاعدةٌ عامّةٌ للسمتين، أو ‏:is()، أو قيمةُ ‏var()) — فيفشل الحارسُ لا يتفاءل (مراجعةُ الشيفرة).
    seen = len(re.findall(r"--mihrab-menu-keybinding-opacity\s*:", body))
    assert seen == sum(1 for x in kb_rules.values() if x), (
        f"--mihrab-menu-keybinding-opacity يُضبط {seen} مرّةً ولا يُنسب منها إلى قاعدة سمةٍ إلّا "
        f"{sum(1 for x in kb_rules.values() if x)} — لا يدري الحارسُ أيَّ شفافيّةٍ يقيس")

    def kb_opacity(fn):
        """شفافيّةُ الاختصار: افتراضُ المُرقِّع، أو ما تضبطه الورقةُ في قاعدةٍ تخصّ هذه السمةَ وحدها."""
        return float(kb_rules[fn].group(1)) if kb_rules[fn] else kb_default
    edges = []
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    worst = []
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        kind = td.get("type", "dark")
        menu_bg = c.get("menu.background") or c.get("dropdown.background")
        assert menu_bg, f"[{fn}] لا menu.background ولا dropdown.background"
        fg = c.get("menu.foreground") or c.get("dropdown.foreground") or _MENU_FG_DEFAULT.get(
            "vs-dark" if kind == "dark" else "vs", None) or c.get("foreground")
        inner = _mix_hex(c["focusBorder"], menu_bg, tint)
        grounds = [("المحرّر", c["editor.background"])]
        for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground"):
            if k in c:
                grounds.append((k, c[k]))
                grounds += [(f"توهّج {name}/{k}", _mix_hex(c[key], c[k], a))
                            for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]), ("السفليّ", "focusBorder", vf["bottom"]))]
        for opacity in (0.80, 0.50):
            alpha = max(floor, opacity - off) if floor is not None else opacity - off
            for where, back in grounds:
                bg = _mix_hex(inner, back, alpha)
                sel = _mix_hex(c["focusBorder"], bg, selection)
                # والاختصارُ (‏.keybinding) بلون النصّ نفسِه وشفافيّة ‏--mihrab-menu-keybinding-opacity (‏0.7 افتراضًا، ‏0.85 في الفاتحة)، تُرفَع على
                # البند المحدَّد (‏opacity: unset) — نصٌّ يُقرأ ليُتعلَّم (مراجعةُ التجربة: ‎4.3:1‎ في الفاتحة).
                for state, ground, text in (("القائمة", bg, fg), ("البند المحدَّد", sel, fg), ("الاختصار", bg, _mix_hex(fg, bg, kb_opacity(fn)))):
                    r = _contrast(text, ground)
                    worst.append((r, f"[{td.get('name', fn)}] {state} فوق {where} بشفافيّة {round(opacity * 100)}%: {text} على {ground} = {r:.2f}"))
                # حافّةُ البند المحدَّد لِتنقُّل لوحة المفاتيح (‏menu.selectionBorder): مؤشّرُ حالةٍ غيرُ نصّيّ ‎≥3:1‎ مع خلفيّة القائمة
                # ومع صبغة التحديد معًا (مراجعةُ التجربة: الصبغةُ وحدها ‎1.6:1‎) — بحدّها هي، ‎3‎ (‏WCAG 1.4.11).
                edge = c.get("menu.selectionBorder")
                assert edge, f"[{fn}] لا menu.selectionBorder — التنقّلُ بلوحة المفاتيح بلا مؤشّرٍ ‎≥3:1‎"
                for ground in (bg, sel):
                    r = _contrast(edge, ground)
                    edges.append((r, f"[{td.get('name', fn)}] حافّةُ التحديد فوق {where} بشفافيّة {round(opacity * 100)}%: {edge} على {ground} = {r:.2f}"))
    worst.sort()
    bad = [w for r, w in worst if r < AA_MIN]
    assert not bad, f"{len(bad)} حالة دون ‎4.5:1‎ — أدناها: " + " · ".join(bad[:3])
    edges.sort()
    bad = [w for r, w in edges if r < AA_NON_TEXT]
    assert not bad, f"{len(bad)} حالة لحافّة التحديد دون ‎3:1‎ — أدناها: " + " · ".join(bad[:3])


@check("mihrab-glass.css: نصُّ لوحة الأوامر والإشعارات ‎≥4.5:1‎ فوق المحرّر والقشرة والتوهّج حتّى أدنى شفافيّة",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "patches/manifest.py"])
def _glass_popup_contrast(over=None, floor=None):
    """لوحةُ الأوامر والإشعاراتُ (القسم ١٠) بكثافة «إعدادِ المستخدم ناقصَ عشر نقاط»: الإعدادُ ينزل إلى ‎50%‎ فهي إلى ‎40%‎
    (مراجعةُ الاختبارات: لم يكن يقيسها حارس). ألوانُها كما يشتقّها المنبع: ‏quickInput.*/notifications.* ← ‏editorWidget.* ← ‏foreground."""
    body = _glass_body()
    offs = [float(x) / 100 for x in re.findall(r"--modern-ui-glass-(?:quick-input|notifications)-background\s*:\s*color-mix\([^;]*?"
                                               r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)", body)]
    assert len(offs) == 2, f"صيغتا زجاج لوحة الأوامر والإشعارات: وُجد {len(offs)}"
    v = _glass_values()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    worst = []
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        widget_bg = c.get("editorWidget.background")
        widget_fg = c.get("editorWidget.foreground") or c["foreground"]
        surfaces = [("لوحة الأوامر", c.get("quickInput.background") or widget_bg, c.get("quickInput.foreground") or widget_fg),
                    ("الإشعار", c.get("notifications.background") or widget_bg, c.get("notifications.foreground") or widget_fg)]
        grounds = [("المحرّر", c["editor.background"])]
        for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground"):
            if k in c:
                grounds.append((k, c[k]))
                grounds += [(f"توهّج {name}/{k}", _mix_hex(c[key], c[k], a))
                            for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]), ("السفليّ", "focusBorder", vf["bottom"]))]
        for (name, bg, fg), off in zip(surfaces, offs):
            assert bg, f"[{fn}] لا لونَ لخلفيّة {name}"
            for opacity in (0.80, 0.50):
                for where, back in grounds:
                    ground = _mix_hex(bg, back, max(floor, opacity - off) if floor is not None else opacity - off)
                    r = _contrast(fg, ground)
                    worst.append((r, f"[{td.get('name', fn)}] {name} فوق {where} بشفافيّة {round(opacity * 100)}%: {fg} على {ground} = {r:.2f}"))
    worst.sort()
    bad = [w for r, w in worst if r < AA_MIN]
    assert not bad, f"{len(bad)} حالة دون ‎4.5:1‎ — أدناها: " + " · ".join(bad[:3])


@check("mihrab-glass.css: تباين AA للنصّ فوق الزجاج عند ذروة التوهّج — لا فوق القشرة الهادئة",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "patches/manifest.py"])
def _glass_contrast(over=None):
    """يحسب ما يراه القارئ فعلًا، طبقةً فوق طبقة كما يرسمها المتصفّح:

      القشرةُ (النشطةُ وغيرُ النشطة) ← التوهّجُ بكامل شدّته عند ذروته ← تعبئةُ البطاقة بكثافتها
      الدنيا ← **اللمعةُ البيضاءُ** بنسبة سمتها ← (رأسُ القسم بكثافته فوق ذلك كلِّه) ← النصّ.

    والنموذجُ متشائمٌ: لا تمويهَ يخفّف التوهّج، واللمعةُ بذروتها (أعلى البطاقة، حيث العنوانُ وذروةُ
    التوهّج معًا) **وبلا لمعةٍ** معًا (فهي في الفاتحة ترفع التباين). وكان يغفل اللمعةَ فأخضرَّ وعنوانُ
    الشريط في الداكنة ‎3.5:1‎ (مراجعتا الشيفرة والاختبارات)، ويغفل سطحَ شريط الأنشطة وأيقوناتِه غيرَ النشطة
    (‎2.2:1‎؛ وحدُّها ‎3:1‎ لأنّها عناصرُ غيرُ نصّيّة — WCAG 1.4.11).
    """
    v = _glass_values()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    TEXT = ("foreground", "sideBar.foreground", "sideBarTitle.foreground",
            "panelTitle.activeForeground", "activityBar.foreground", "sideBarSectionHeader.foreground")
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        label = td.get("name", fn)
        shells = [c[k] for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c]
        assert shells, f"[{label}] لا لونَ قشرة"
        # ما خلف البطاقة يُشبَّع قبل أن تُركَّب عليه التعبئة (‏backdrop-filter): ‏saturate يزيد التوهّجَ حدّةً.
        peaks = [(f"{name}/{shell}/{space}", _saturate(_mix_hex(c[key], shell, a), vf["saturate"][fn], space == "خطّيّ"))
                 for shell in shells
                 for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]),
                                      ("السفليّ", "focusBorder", vf["bottom"]))
                 for space in ("sRGB", "خطّيّ")]
        surfaces = ("sideBar.background", "panel.background",
                    "modernActivityBar.background" if "modernActivityBar.background" in c else "activityBar.background")
        # حبّةُ شريط العنوان (القسم ٧): لونُ الشريط الجانبيّ بكثافة البطاقات ناقصَ نسبتها، ونصُّ الشريط فوقها نشطًا وغيرَ
        # نشط — فوق ذروة التوهّج أعلى النافذة حيث هي.
        # والنافذةُ غيرُ النشطة بقشرتها وتوهّجها الخافت (‏`:has(.part.titlebar.inactive)`)، لا بذروة النشطة.
        states = [("titleBar.activeForeground", "modernUI.shellBackground", vf["teal"], vf["bottom"]),
                  ("titleBar.inactiveForeground", "modernUI.inactiveShellBackground", vf["teal_inactive"], vf["bottom_inactive"])]
        for k, shell_key, teal, bottom in states:
            shell = c.get(shell_key) or c["modernUI.shellBackground"]
            for glow, backdrop in [(f"{name}/{shell}/{space}", _saturate(_mix_hex(c[key], shell, a), vf["saturate"][fn], space == "خطّيّ"))
                                   for name, key, a in (("الفيروزيّ", "focusBorder", teal), ("السفليّ", "focusBorder", bottom))
                                   for space in ("sRGB", "خطّيّ")]:
                for sheen in (0.0, vf["sheen"][fn]):
                    glass = _mix_hex("#FFFFFF", _mix_hex(c["sideBar.background"], backdrop, vf["tint"] - vf["titlebar_off"]), sheen)
                    r = _contrast(c[k], glass)
                    assert r >= AA_MIN, (
                        f"[{label}] {k} = {c[k]} فوق حبّة شريط العنوان عند ذروة التوهّج {glow} ولمعةٍ {sheen:.0%} "
                        f"({glass}) تباينه {r:.2f}:1 < {AA_MIN}:1 — خفّف نقصانَ --mihrab-glass-titlebar-tint في {M.GLASS_CSS}")
        for surface_key in surfaces:
            for glow, backdrop in peaks:
                for sheen in (0.0, vf["sheen"][fn]):
                    glass = _mix_hex("#FFFFFF", _mix_hex(c[surface_key], backdrop, vf["tint"]), sheen)
                    grounds = [("البطاقة", glass)]
                    if surface_key == "sideBar.background" and "sideBarSectionHeader.background" in c:
                        grounds.append(("رأس القسم", _mix_hex(c["sideBarSectionHeader.background"], glass, vf["header"])))
                    for where, ground in grounds:
                        checks = [(k, AA_MIN) for k in TEXT if k in c]
                        if "activityBar" in surface_key:
                            checks.append(("activityBar.inactiveForeground", AA_NON_TEXT))
                        for k, need in checks:
                            if k not in c:
                                continue
                            r = _contrast(c[k], ground)
                            assert r >= need, (
                                f"[{label}] {k} = {c[k]} فوق {where} ({surface_key}) عند ذروة التوهّج {glow} "
                                f"ولمعةٍ {sheen:.0%} ({ground}) تباينه {r:.2f}:1 < {need}:1 — أغمِق/فتِّح اللون في "
                                f"gen_themes.py أو خفّف اللمعةَ أو ارفع --mihrab-glass-tint-base في {M.GLASS_CSS}")


@check("[AC-05] نافذةٌ يُرى ما خلفها: القشرةُ وحدها تشفّ، والبطاقاتُ والقوائمُ ولوحةُ الأوامر تُقرأ ‎≥4.5:1‎ فوق الأسود والأبيض",
       subject="patches/mihrab-glass.css", reads=["build/patch_window_backdrop.py", "extensions/mihrab-welcome/package.json", "tests/bundle/check_injected.py", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "build/patch_menu_tokens.py", "patches/manifest.py"])
def _glass_window_backdrop():
    """على ويندوز وماك تُجعَل النافذةُ شفّافة (‏build/patch_window_backdrop.py) فيقع خلف القشرة ما لا نعرفه: صورةٌ، أو مستندٌ أبيض،
    أو نافذةٌ أخرى. فتشفّ القشرةُ وحدها بقدر ‏--mihrab-window-shell، وتُحمى الأسطحُ بكثافةٍ دنيا. وهنا: ‏(١) الرقعةُ تُعلِم
    الصفحةَ بالنوعين اللذين تسألهما الورقةُ بأعيانهما، ‏(٢) الكتلةُ بصيغها المقيسة — أرضيّاتٌ فوق صيغ النافذة المُصمَتة نفسِها
    لا مكانَها، والقشرةُ على العنصر والشبكةُ شفّافة، ‏(٣) **حرّاسُ التباين الأربعة أنفسُهم** بالقشرة كما تصير فوق الأسود وفوق
    الأبيض (وكلُّ ما خلفها بينهما)، وبكثافة البطاقات الدنيا، وبأرضيّتَي القوائم ولوحة الأوامر — عند كلّ قوّة توهّجٍ من ‏0
    إلى الكاملة (التباينُ ليس رتيبًا فيها). والتمويهُ لا يبلغ ما خلف النافذة فلا يُحسَب."""
    solid, block = _glass_backdrop_split()
    assert block, f"لا كتلةَ نافذةٍ شفّافة في {M.GLASS_CSS} («{BACKDROP_QUERY}»)"
    patcher = _read(os.path.join(ROOT, "build", "patch_window_backdrop.py"))
    assert "--mihrab-window-backdrop: ${mode};" in patcher, "الرقعةُ لا تُعلِم الصفحةَ بـ--mihrab-window-backdrop"
    wrong = {k: v for k, v in _backdrop_table().items() if v != _backdrop_expected(*json.loads(k))}
    assert not wrong, ("‏mihrabWindowBackdrop: خارج ويندوز وماك وبشريط العنوان الأصليّ لا شيء؛ و‏none مُصمَتة، و‏clear بطلبه، وما سواهما "
                       "(والغيابُ) زجاجُ النظام بشرط ويندوز ١١ ‏22H2 (وماك بلا شرط) — خالف الجدولَ في (النظام، أصليّ، القيمة، الإصدار): "
                       + "؛ ".join(f"{k} ⇐ {v}" for k, v in list(wrong.items())[:4]))
    # ما تُعلِم به الرقعةُ يُستنتج من سلوك ‏mihrabWindowBackdrop نفسِها (جدولٌ يُشغَّل بـnode) لا من تعليق النوع.
    sent = {r for r in _backdrop_table().values() if r is not None}
    asked = set(re.findall(r"style\(--mihrab-window-backdrop: (\w+)\)", BACKDROP_QUERY))
    assert sent == asked, f"الرقعةُ تُعلِم بـ{sorted(sent)} والورقةُ تسأل {sorted(asked)} — نوعٌ لا تشفّ معه القشرة أو لا يُحمى"
    # الإعدادُ: قيمُه ما تفهمه الرقعة، وافتراضُه ما تفعله حين يغيب المفتاح — والعمليّةُ الرئيسةُ لا تعرف افتراضاتِ الامتداد،
    # فالغيابُ عندها هو الافتراض (قرارُ المستخدم: ‏blur، و‏clear اختيار).
    pkg = json.load(open(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json"), encoding="utf-8"))
    setting = pkg["contributes"]["configuration"]["properties"]["mihrab.appearance.windowBackdrop"]
    assert set(setting["enum"]) == sent | {"none"} and setting["default"] == "blur", (
        f"الإعداد: القيم {setting['enum']} والافتراض {setting['default']} — والرقعةُ تفهم {sorted(sent | {'none'})} وافتراضُها blur")
    # والنافذةُ تُنشأ بما يقوله النوعُ، وتُسجَّل فيتخطّاها حفظُ الألوان، وتُعلَم صفحتُها بعد كلّ تحميل — والصفحةُ شفّافةُ الخلفيّة.
    texts = _backdrop_patch_texts()
    wi, wt = texts["windowImpl.ts"], texts["windows.ts"]
    shape = {
        "تُسأل للنافذة الرئيسة بشريطٍ مخصَّص وحدها": r"const mihrabBackdrop = !config\.isSessionsWindow && \(isMacintosh \|\| options\.frame === false\) \? "
                                                      r"mihrabWindowBackdrop\(configurationService\) : undefined;",
        # ‏[T292] ومادّةُ ماك هنا أيضًا وإن نُزعت حالًا (أدناه): نافذةٌ أُنشئت بلا مادّةٍ يصير زجاجُها مُصمَتًا بعد ظهوره (قِيس).
        "‏fullscreen-ui لـblur على ماك وacrylic على ويندوز وtransparent لـclear": r"if \(mihrabBackdrop === 'blur' && isMacintosh\) \{\s*options\.vibrancy = 'fullscreen-ui';[^\n]*\n\s*"
                                               r"\} else if \(mihrabBackdrop === 'blur'\) \{\s*options\.backgroundMaterial = 'acrylic';\s*"
                                               r"\} else if \(mihrabBackdrop === 'clear'\) \{\s*"
                                               r"options\.transparent = true;\s*\}",
        "تُضاف النافذةُ إلى mihrabBackdropWindows": r"new electron\.BrowserWindow\(options\);[^}]*?if \(mihrabBackdrop\) \{\s*"
                                                     r"const win = this\._win;\s*mihrabBackdropWindows\.add\(win\);",
        "تُعلَم الصفحةُ بعد كلّ تحميل": r"win\.webContents\.on\('dom-ready', \(\) => \{ void win\.webContents\.insertCSS\("
                                        r"mihrabBackdropCss\(mihrabBackdrop\)\); \}\);",
    }
    missing = [k for k, pat in shape.items() if not re.search(pat, wi)]
    assert not missing, f"إنشاءُ النافذة: ليس {'، ولا '.join(missing)}"
    # أزرارُ النظام (‏controlsStyle: native) على الزجاج: لونُ طبقتها شفّافٌ عند الإنشاء وفي كلّ تحديث — الصفحةُ ترسله مُصمَتًا
    # (‏makeOpaque) ومسارُ التعتيم (‏dimColor) يُسقط الشفافيّة، فكانت كتلةً داكنةً فوق الزجاج (قِيست حيّة).
    assert re.search(r"export const MIHRAB_CLEAR_OVERLAY = '#[0-9A-Fa-f]{6}00';", wt), (
        "‏MIHRAB_CLEAR_OVERLAY ليس لونًا شفّافًا (#RRGGBB00) — أزرارُ النظام كتلةٌ فوق الزجاج")
    overlay = {
        # قبل ‏`new BrowserWindow(options)`: تلي كتلةَ النوع مباشرةً (النصوصُ موصولة، فالموضعُ لا يُعرف إلّا بما يجاوره).
        "شفّافةً عند الإنشاء": r"options\.transparent = true;\s*\}\s*"
                               r"if \(mihrabBackdrop && typeof options\.titleBarOverlay === 'object'\) \{\s*"
                               r"options\.titleBarOverlay\.color = MIHRAB_CLEAR_OVERLAY;",
        "شفّافةً في كلّ تحديث (ومنه التعتيم)": r"color: mihrabClearOverlay\(win\) \? MIHRAB_CLEAR_OVERLAY : ",
    }
    missing = [k for k, pat in overlay.items() if not re.search(pat, wi)]
    assert not missing, f"أزرارُ النظام ليست {'، ولا '.join(missing)} — كتلةٌ داكنةٌ فوق الزجاج"
    # ‏[GP-04] وبلا زجاج على ويندوز أيضًا: ‏mihrabClearOverlay يُشغَّل بـnode على (ويندوز، زجاج، الوكلاء) — زجاجٌ أو ويندوز
    # ليست نافذةَ الوكلاء. وبمجموعتها لا بمجموعة الزجاج (تلك يتخطّاها حفظُ الألوان فتفقد المُعتمةُ خلفيّتَها — مراجعةُ الشيفرة).
    got = _clear_overlay_table(wt)
    wrong = {k: v for k, v in got.items() if v != (json.loads(k)[1] or (json.loads(k)[0] and not json.loads(k)[2]))}
    assert not wrong, ("‏mihrabClearOverlay: الطبقةُ شفّافةٌ للزجاج، ولكلّ نافذةٍ على ويندوز غيرِ نافذة الوكلاء — خالف الجدولَ في "
                       "(ويندوز، زجاج، الوكلاء): " + "؛ ".join(f"{k} ⇐ {v}" for k, v in list(wrong.items())[:4]))
    # بعد كتلة الزجاج مباشرةً وقبل ‏setWin (أوّلِ ‏updateWindowControls) — النصوصُ موصولة، فالموضعُ بما يجاوره.
    assert re.search(r"\}, \(\) => \{[^}\n]*\}\);\s*\}\)\);\s*\}\s*if \(config\.isSessionsWindow\) \{\s*"
                     r"mihrabOpaqueOverlayWindows\.add\(this\._win\);", wi), (
        "نافذةُ الوكلاء لا تُسجَّل في mihrabOpaqueOverlayWindows بعد إنشائها — طبقتُها تصير شفّافةً على ويندوز")
    _overlay_l2_table()
    _backdrop_l2_table()
    assert "mihrabClearOverlay" not in texts["themeMainServiceImpl.ts"] and "mihrabOpaqueOverlayWindows" not in texts["themeMainServiceImpl.ts"], (
        "حفظُ الألوان يقرأ مجموعةَ الطبقة لا مجموعةَ الزجاج — نافذةٌ مُعتمةٌ تفقد لونَ خلفيّتها")
    assert ("return `:root { --mihrab-window-backdrop: ${mode}; } html, body { background: transparent !important; }`;" in wt), (
        "‏mihrabBackdropCss: الصفحةُ تبقى مُصمَتةً (بلا html, body شفّافين) أو لا تُعلَم بالنوع")
    # ما قيس على البناء ويُصلَح في الرقعة نفسِها: (أ) حفظُ الألوان لا يعيد النافذةَ مُصمَتة، (ب) الشاشةُ الكاملةُ في ‏clear —
    # Electron يحاكيها فيقول ‏isFullScreen() ‏false فكان F11 يدخل ولا يخرج: الحالُ تُبدَأ عند الإنشاء، وتُحفَظ عند طلبها، وتُقرأ منها.
    assert "if (!mihrabBackdropWindows.has(window)) {" in patcher, "حفظُ الألوان (updateBackgroundColor) يعيد النافذةَ الشفّافةَ مُصمَتة"
    fs_parts = {"تُبدَأ عند إنشاء نافذة clear على ويندوز وحده (ماك يعرف حالَه)": r"if \(mihrabBackdrop === 'clear' && isWindows\) \{\\n\"\s*\"\t+this\.mihrabEmulatedFullScreen = false;",
                "تُحفَظ عند طلبها": r"if \(typeof this\.mihrabEmulatedFullScreen === 'boolean'\) \{\\n\"\s*\"\t+this\.mihrabEmulatedFullScreen = fullscreen;",
                "تُقرأ منها": r"if \(typeof this\.mihrabEmulatedFullScreen === 'boolean'\) \{\\n\"\s*\"\t+return this\.mihrabEmulatedFullScreen;"}
    missing = [k for k, pat in fs_parts.items() if not re.search(pat, patcher)]
    assert not missing, f"حالُ الشاشة الكاملة لنافذة clear لا {'، ولا '.join(missing)} — F11 يدخل ولا يخرج"
    # وما يدخلها أو يخرجها من غير ‏setFullScreen (فيديو في صفحة، أو النظام) يُحفَظ من حدثَي Electron — وإلّا كذبت الحالُ عكسًا.
    for ev, val in (("enter-full-screen", "true"), ("leave-full-screen", "false")):
        assert re.search(r"win\.on\('" + ev + r"', \(\) => \{ this\.mihrabEmulatedFullScreen = " + val + r"; \}\);", patcher), (
            f"حالُ الشاشة الكاملة لنافذة clear لا تُحفَظ من «{ev}» — شاشةٌ كاملةٌ من غير F11 تُبقيها قديمةً فيحتاج F11 ضغطتين")
    # ‏[MAC-02] والكتلةُ متّصلةٌ بترتيبها: الحالُ ومراقِباها داخل شرط ويندوز (ماك يعرف حالَه)، والإعلامُ خارجه لكلّ نظام —
    # وإلّا بقيت صفحةُ ماك مُصمَتةً كما كانت قبل MAC-02 (مراجعةُ الاختبارات: نجا العطبان).
    assert re.search(r"mihrabBackdropWindows\.add\(win\);\s*if \(mihrabBackdrop === 'clear' && isWindows\) \{\s*this\.mihrabEmulatedFullScreen = false;\s*(?://[^\n]*\s*)*"
                     r"win\.on\('enter-full-screen', [^\n]*\n\s*win\.on\('leave-full-screen', [^\n]*\n\s*\}\s*win\.webContents\.on\('dom-ready', [^\n]*\n\s*(?://[^\n]*\s*)*const mihrabColour", wi), (
        "بعد تسجيل النافذة ليس: حالُ الشاشة الكاملة ومراقِباها على ويندوز وحده، ثمّ إعلامُ الصفحة لكلّ نظام")
    # ولونُها على ويندوز [T845] وماك لونُ السمة حتّى تُرسم الواجهة (الإقلاعُ وكلُّ تحميل)، ثمّ شفّاف — وإلّا ظهرت لوحًا فارغًا فوق سطح المكتب (مراجعةُ التجربة).
    assert re.search(r"const mihrabColour = \(colour: string\) => \{ if \(!win\.isDestroyed\(\)\) \{ win\.setBackgroundColor\(colour\); \} \};\s*"
                     r"let mihrabLoads = 0;[^\n]*\n\s*const mihrabCover = \(\) => \{\s*mihrabLoads\+\+;\s*(?://[^\n]*\s*)?"
                     r"if \(mihrabBackdrop === 'blur' && isMacintosh && !win\.isDestroyed\(\)\) \{ win\.setVibrancy\(null\); \}\s*mihrabColour\(this\.themeMainService\.getBackgroundColor\(\)\);\s*\};\s*mihrabCover\(\);[^\n]*\n\s*"
                     r"win\.webContents\.on\('did-navigate', mihrabCover\);[^\n]*\n\s*win\.webContents\.on\('render-process-gone', mihrabCover\);[^\n]*\n\s*"
                     r"this\._register\(this\.onDidSignalReady\(\(\) => \{\s*const load = mihrabLoads;[^\n]*\n\s*"
                     r"win\.webContents\.executeJavaScript\('new Promise\(r => requestAnimationFrame\(\(\) => requestAnimationFrame\(\(\) => r\(0\)\)\)\)'\)\.then\(\(\) => \{\s*"
                     r"if \(load === mihrabLoads\) \{\s*(?://[^\n]*\s*)?if \(mihrabBackdrop === 'blur' && isMacintosh && !win\.isDestroyed\(\)\) \{ win\.setVibrancy\('fullscreen-ui'\); \}\s*"
                     r"mihrabColour\('#00000000'\);\s*\}\s*\}, \(\) => \{[^}\n]*\}\);\s*\}\)\);\s*\}", wi), (
        "النافذةُ ليست بلون السمة حتّى تُرسم الواجهة ثمّ شفّافة — لوحٌ فارغٌ لحظةَ الإقلاع، أو زجاجٌ لا يظهر؛ "
        "أو ‏[T292] مادّةُ blur (‏fullscreen-ui) لا تُضاف مع الكشف، أو لا تُنزَع قبل اللون بعد الإنشاء حالًا ومع كلّ تحميلٍ وعند الانهيار [MAC-03] — زجاجٌ فارغ")
    # ولا يُبطله سطرٌ آخر: لا لونَ ولا مادّةَ يُكتبان في غير مواضعهما (مراجعةُ الاختبارات: نجا لونٌ يُكتب بعد الكتلة).
    once = {"win.setBackgroundColor(": 1, ".setBackgroundColor(": 1, "mihrabColour(": 2, "mihrabLoads": 4, "options.backgroundColor =": 0, "options.vibrancy": 1, "mihrabCover": 4,
            "options.backgroundMaterial": 1, ".setVibrancy(": 2, ".setBackgroundMaterial(": 0, "delete options": 0, "Object.assign(options": 0}
    extra = {k: wi.count(k) for k, n in once.items() if wi.count(k) != n}
    assert not extra, f"windowImpl.ts: خلفيّةُ النافذة تُكتب في غير موضعها، فيُبطل سطرٌ ما قبله: {extra}"
    # (ج) افتراضُ ‏window.systemColorTheme يتغيّر حيث زجاجُ النظام (ويندوز وماك ‏[MAC-02]) ولينكس كالمنبع، وفي الموضعين معًا:
    # بدونه على ماك تضع المادّةُ الفاتحةُ غشاوةً رماديّةً على السمة الداكنة (قِيس).
    assert patcher.count("isWindows || isMacintosh ? 'auto' : 'default'") == 2 and "'auto'); //" not in patcher and "default: 'auto'," not in patcher, (
        "افتراضُ window.systemColorTheme ليس ‏auto على ويندوز وماك وحدهما، أو في موضعٍ دون الآخر — زجاجُ النظام بغير وضع السمة")
    # (د) مراجعةُ التجربة: تغييرُ النوع يسأل أن يُعاد التشغيل (relauncher)، وغيابُه افتراضُه — وإلّا غيّره المستخدمُ فلم يرَ شيئًا.
    rl = {"في قائمة المراقَبة": "'mihrab.appearance.windowBackdrop', // ",
          "بمراقِبٍ نصّيّ": "private readonly mihrabWindowBackdrop = new ChangeObserver('string');",
          "يُسأل عند تغيّره بافتراضه": "this.mihrabWindowBackdrop.handleChange(this.configurationService.getValue<string>('mihrab.appearance.windowBackdrop') ?? '"
                                     + setting["default"] + "')"}
    rl["على ويندوز وماك"] = "processChanged(!isLinux && this.mihrabWindowBackdrop.handleChange("
    missing = [k for k, s in rl.items() if s not in patcher]
    assert not missing, f"تغييرُ نوع النافذة لا يسأل إعادةَ التشغيل: ليس {'، ولا '.join(missing)}"
    # والإعدادُ يُوجَد بالبحث بلا تشكيل — هو طريقُ العودة من «صافية».
    kws = setting.get("keywords", [])
    assert {"شفافية", "transparent"} <= set(kws), f"الإعدادُ بلا كلماتٍ يُبحَث بها عنه (شفافية، transparent): {kws}"

    G = r"\.monaco-workbench\.floating-panels\.modern-ui-frosted-glass:is\([^)]*\)"
    rules = _css_rules_any_depth(block)
    # الكتلةُ محصورةٌ في قواعدها الأربع وخواصّها بأعيانها: حرّاسُ البنية (سياقُ التكديس، ترتيبُ الطبقات، البلاط) تقرأ الورقةَ بلا
    # الكتلة (‏_glass_body)، فما يُزاد فيها لا يراه غيرُ هذا الحارس (مراجعةُ الاختبارات: ‏z-index وصورةُ خلفيّةٍ نجتا).
    allowed = {"": {"--mihrab-window-shell", "--mihrab-glass-tint", "--modern-ui-glass-notifications-background", "background-color"},
               " > .monaco-grid-view": {"background-color"},
               " .context-view.monaco-menu-container": {"--modern-ui-glass-menu-background"},
               " .shadow-root-host": {"--modern-ui-glass-menu-background"},
               " .menubar-menu-items-holder": {"--modern-ui-glass-menu-background"},
               " .action-widget": {"--modern-ui-glass-menu-background"},
               " .quick-input-widget:not(.quick-input-widget-overlay)": {"--modern-ui-glass-quick-input-background"}}
    seen_tails = []
    for sel, decls in rules:
        props = {k for k, _ in _css_decls(decls)}
        for part in _split_selector_list(sel):
            part = " ".join(part.split())
            m = re.match(G, part)
            tail = part[m.end():] if m else None
            assert tail in allowed, f"قاعدةٌ في كتلة النافذة الشفّافة خارج ما يُقاس: «{part[-80:]}»"
            assert props <= allowed[tail], (
                f"خاصّيّةٌ في كتلة النافذة الشفّافة لا يراها حارسٌ غيرُ هذا: {sorted(props - allowed[tail])} على «{tail or 'القشرة'}»")
            seen_tails.append(tail)
    assert sorted(seen_tails) == sorted(allowed), f"قواعدُ كتلة النافذة الشفّافة: {seen_tails}"
    shell_rule = [d for sel, d in rules if re.fullmatch(G, sel.strip())]
    assert len(shell_rule) == 1, f"قاعدةُ القشرة في كتلة النافذة الشفّافة: {len(shell_rule)}"
    d = shell_rule[0]
    shell = re.search(r"--mihrab-window-shell\s*:\s*(\d+(?:\.\d+)?)%", d)
    assert shell, "لا --mihrab-window-shell بنسبةٍ حرفيّة"
    shell = float(shell.group(1)) / 100
    assert 0 < shell < 1, f"كثافةُ القشرة {shell:.0%} — لا تشفّ أو لا تُرى"
    assert re.search(r"background-color\s*:\s*color-mix\(in srgb, var\(--modern-ui-shell-background\) var\(--mihrab-window-shell\), transparent\)", d), (
        "القشرةُ لا تُرسَم بكثافة --mihrab-window-shell من لونها")
    assert any(re.fullmatch(G + r"\s*>\s*\.monaco-grid-view", sel.strip()) and re.search(r"background-color\s*:\s*transparent", dd)
               for sel, dd in rules), "الشبكةُ ترسم القشرةَ ثانيةً — طبقتان شفّافتان تكثفان"
    OP = r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)"
    tint = re.search(r"--mihrab-glass-tint\s*:\s*max\((\d+)%, calc\(var\(--mihrab-glass-tint-base\) \+ var\(--modern-ui-glass-opacity, 80%\) - 80%\)\)", d)
    assert tint, "كثافةُ البطاقات في النافذة الشفّافة ليست أرضيّةً فوق صيغة المُصمَتة"
    tint = float(tint.group(1)) / 100
    floors = {}
    for name, pat in (("القوائم", r"--modern-ui-glass-menu-background\s*:\s*color-mix\(in srgb, color-mix\(in srgb, var\(--vscode-focusBorder\) "
                                    r"var\(--mihrab-glass-menu-tint\), var\(--modern-ui-solid-menu-background\)\) max\((\d+)%, " + OP + r"\), transparent\)"),
                      ("لوحة الأوامر", r"--modern-ui-glass-quick-input-background\s*:\s*color-mix\(in srgb, var\(--modern-ui-solid-quick-input-background\) "
                                         r"max\((\d+)%, " + OP + r"\), transparent\)"),
                      ("الإشعارات", r"--modern-ui-glass-notifications-background\s*:\s*color-mix\(in srgb, var\(--vscode-notifications-background\) "
                                      r"max\((\d+)%, " + OP + r"\), transparent\)")):
        m = re.search(pat, block)
        assert m, f"كثافةُ {name} في النافذة الشفّافة ليست أرضيّةً فوق صيغة المُصمَتة"
        floors[name] = (float(m.group(1)) / 100, m.group(2))
    # الأرضيّةُ فوق الصيغة **نفسِها**: نقصانُ الإعداد كما في المُصمَتة، وإلّا تباعدتا.
    for name, var in (("القوائم", "--modern-ui-glass-menu-background"), ("لوحة الأوامر", "--modern-ui-glass-quick-input-background"),
                      ("الإشعارات", "--modern-ui-glass-notifications-background")):
        off = re.search(re.escape(var) + r"\s*:\s*color-mix\([^;]*?" + OP, solid)
        assert off and off.group(1) == floors[name][1], f"نقصانُ {name} في النافذة الشفّافة غيرُ نقصانها في المُصمَتة"
    assert floors["لوحة الأوامر"][0] == floors["الإشعارات"][0], "لوحةُ الأوامر والإشعاراتُ بأرضيّتين — حارسُهما يقيس واحدة"

    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    cols = {fn: colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8"))) for fn in M.GLASS_THEME_FILES}
    base = _glass_values()
    for desk, desk_name in (("#000000", "الأسود"), ("#FFFFFF", "الأبيض")):
        over = {fn: {k: _mix_hex(c[k], desk, shell) for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c}
                for fn, c in cols.items()}
        for k10 in range(0, 11):
            k = k10 / 10
            v = {**base, "tint": tint, "teal": base["teal"] * k, "bottom": base["bottom"] * k,
                 "teal_inactive": base["teal_inactive"] * k, "bottom_inactive": base["bottom_inactive"] * k}
            with patched(_glass_values=lambda: v):
                for fn_, kw in ((_glass_contrast, {}),
                                (_glass_menu_contrast, {"floor": floors["القوائم"][0]}),
                                (_glass_popup_contrast, {"floor": floors["لوحة الأوامر"][0]})):
                    try:
                        fn_(over=over, **kw)
                    except AssertionError as e:
                        raise AssertionError(f"نافذةٌ شفّافةٌ ‎{1 - shell:.0%}‎ فوق {desk_name}، توهّجٌ ‎{k:.0%}‎، بطاقاتٌ ‎{tint:.0%}‎، "
                                             f"قوائمُ ‎{floors['القوائم'][0]:.0%}‎، لوحةُ الأوامر ‎{floors['لوحة الأوامر'][0]:.0%}‎: {e}") from None


@check("[AC-03] إطارُ البطاقة يُميّزها ‎≥1.3:1‎ عن القشرة وعن نفسِها في السمتين عند كلّ كثافة — لا تذوب بلا توهّج",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "patches/manifest.py"])
def _glass_card_ring():
    """بلا توهّجٍ (‏glowStrength ‏0) أو بزجاجٍ أشفّ لا يُميّز البطاقةَ عن القشرة إلّا إطارُها: البطاقةُ عن قشرتها ‎1.02–1.07:1‎.
    يُقرأ الإطارُ من الورقة لكلّ سمة (لونُ سمةٍ بنسبة: التعريفُ العامّ، وما تتجاوزه قاعدةُ السمة — آخرُها يغلب كما في
    المتصفّح)، ويُركَّب فوق البطاقة بكثافتها الدنيا والافتراضيّة والعليا (‎15/45/65%‎) فوق القشرتين، ويُقاس ‎≥1.3:1‎ مع
    القشرة خارجه ومع البطاقة داخله."""
    body = _glass_body()
    cls = _glass_theme_classes()
    pat = r"--mihrab-glass-ring\s*:\s*color-mix\(in srgb, var\(--vscode-([\w-]+)\) (\d+(?:\.\d+)?)%, transparent\)"
    assert re.search(r"inset 0 0 0 1px var\(--mihrab-glass-ring\)", body), "الإطارُ معرَّفٌ ولا يُرسَم على طبقة البطاقة"
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    v = _glass_values()
    for fn in M.GLASS_THEME_FILES:
        m = None
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if _has_class(positive, cls[fn]) and not re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()):
                m = re.search(pat, decls) or m
        assert m, f"لا إطارَ للبطاقة في {fn} ({M.GLASS_CSS}): ‏--mihrab-glass-ring بلون سمةٍ بنسبة"
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        key = m.group(1).replace("-", ".", 1)
        shells = [c[k] for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c]
        for shell in shells:
            for tint in (v["tint"] - 0.30, v["tint"], v["tint"] + 0.20):
                card = _mix_hex(c["sideBar.background"], shell, tint)
                ring = _mix_hex(c[key], card, float(m.group(2)) / 100)
                for other, where in ((shell, "القشرة"), (card, "البطاقة")):
                    r = _contrast(ring, other)
                    assert r >= 1.3, (f"[{fn}] إطارُ البطاقة ({c[key]} بـ{m.group(2)}%) عن {where} {other} بكثافة {tint:.2f}: "
                                      f"{r:.2f}:1 < 1.3 — تذوب البطاقةُ بلا توهّج")


@check("mihrab-glass.css: لا سياقَ تكديسٍ على اللوحات ولا فيها — ما يطفو منها لا يُحبَس خلف المحرّر",
       subject="patches/mihrab-glass.css")
def _glass_no_stacking_context():
    """سياقُ تكديسٍ على اللوحة **أو على أيّ سليلٍ لها** يحبس ما يطفو منه (قائمةُ الإكمال في صندوق الالتزام،
    والقوائمُ المنسدلة) فيظهر **خلف** المحرّر — حدث فعلًا مع `isolation: isolate`. فلا خاصّيّةَ تُنشئ سياقًا
    في أيّ قاعدةٍ تمسّ لوحةً أو ما فيها (مراجعةُ الاختبارات: كان يفحص ذيلَ `.part` وحده فمرّ `z-index` على الأبناء
    و`isolation` على المحتوى و`scale` على اللوحة). المستثنى: الطبقاتُ الزخرفيّة (‏`::before` بلا أبناء)،
    والرأسُ اللاصق (‏`.monaco-tree-sticky-container`: يموّه ما يمرّ تحته، ولا يطفو منه شيء)، و‏`opacity: 1` (لا تُنشئ
    سياقًا)، والتعتيمُ داخل حاوية شريط النافذة غير النشطة والمؤشّرُ على زرٍّ (القسم ٧أ): المنبعُ يجعل الحاويةَ نفسَها سياقًا
    بتعتيمها، فينزل السياقُ مستوًى واحدًا تلك اللحظة، ولا قائمةَ مفتوحةً في نافذةٍ غير نشطة."""
    body = _glass_body()
    STACKING = {"isolation", "z-index", "transform", "translate", "rotate", "scale", "filter", "backdrop-filter",
                "opacity", "will-change", "contain", "mix-blend-mode", "perspective", "clip-path", "mask",
                "mask-image", "container-type", "content-visibility"}
    for sel, decls in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            if ".part" not in part or "::" in part:
                continue
            for prop, value in _css_decls(decls):
                if prop == "backdrop-filter" and part.rstrip().endswith(".monaco-tree-sticky-container"):
                    continue
                if prop == "opacity" and value.strip() == "1":
                    continue
                if prop == "opacity" and " ".join(part.split()).startswith(_INACTIVE_BUTTON_HOVER_TC + " >"):
                    continue
                stacking = prop in STACKING or (prop == "position" and value in ("fixed", "sticky"))
                assert not stacking, (
                    f"«{prop}: {value}» في {M.GLASS_CSS} على لوحةٍ أو سليلٍ لها («{part[-60:]}») — "
                    "يُنشئ سياقَ تكديسٍ يحبس ما يطفو منه خلف المحرّر")


@check("mihrab-glass.css: طبقةُ الزجاج تحت المحتوى بترتيب الرسم — تموِّه بلا سياق تكديس",
       subject="patches/mihrab-glass.css")
def _glass_layer_paint_order():
    """بلا سياق تكديسٍ على اللوحة، طبقةٌ بـ`z-index` سالبٍ تسقط إلى سياق الشبكة فلا يموّه Chromium ما خلفها
    (قِيس: الزخرفةُ حادّةٌ خلف اللوحة). فالطبقةُ ‏`z-index: auto` وأبناءُ اللوحة المباشرون مموضَعون نسبيًّا."""
    body = _glass_body()
    for sel, decls in _css_rules_any_depth(body):
        if ".part" in sel and "::before" in sel:
            for prop, value in _css_decls(decls):
                # سالبٌ لا يموِّه بلا سياق تكديس، وموجبٌ يرسم الزجاجَ **فوق** النصّ (مراجعةُ الاختبارات S3).
                assert not (prop == "z-index" and value.strip() != "auto"), (
                    f"طبقةُ زجاجٍ بـz-index {value} («{sel[-50:]}») — تُرسَم تحت المحتوى بترتيب الرسم وحدَه")
    # المُموضَعون: عنوانُ البطاقة وأبناءُ المحتوى — **لا المحتوى نفسُه**: شريطُ التقدّم ابنُه المطلق وكتلةُ
    # احتوائه البطاقةُ في المنبع (‏part.css)، وتموضعُ المحتوى كان ينزل به داخل القائمة (مراجعةُ الشيفرة).
    parts = r"\.part:is\(\.sidebar, \.auxiliarybar, \.panel, \.activitybar\)"
    positioned = [sel for sel, decls in _css_rules_any_depth(body)
                  if ("position", "relative") in _css_decls(decls)]
    flat = " | ".join(" ".join(p.split()) for sel in positioned for p in _split_selector_list(sel))
    assert re.search(parts + r" > :not\(\.content\)", flat) and re.search(
        parts + r" > \.content > :not\(\.monaco-progress-container\)", flat), (
        "عنوانُ البطاقة وأبناءُ المحتوى غيرُ مموضَعين — تُرسَم طبقةُ الزجاج فوق المحتوى")
    for sel in positioned:
        for p in _split_selector_list(sel):
            assert not re.search(parts + r" > (\*|\.content)\s*$", " ".join(p.split())), (
                f"المحتوى نفسُه مموضَعٌ («{p[-60:]}») — ينزل شريطُ التقدّم داخل القائمة")


def _gated_rules(body):
    """قواعدُ الورقة المبوَّبة بالسمتين: ‏[(ذيلُ المحدِّد بعد البوّابة، التصريحات)] لكلّ محدِّدٍ في القائمة."""
    out = []
    for sel, decls in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            part = " ".join(part.split())
            if part.startswith(_GLASS_GATE):
                out.append((part[len(_GLASS_GATE):], dict(_css_decls(decls))))
    return out


@check("حبّتا شريط العنوان وشريط الحالة: بحوافّ البطاقات، خارجَ المضغوطة، وجهةُ أزرار النافذة في ورقة الاتّجاه",
       subject="patches/mihrab-glass.css", reads=["patches/mihrab-rtl.css"])
def _titlebar_statusbar_pills():
    """القسم ٧ و٨، كلُّ قاعدةٍ بمحدِّدها **كاملًا** (مُصابٌ يغيّر صنفًا في المحدِّد فيُميت القاعدة لا يمرّ — مراجعةُ الاختبارات):
    - الحبّةُ متماثلةٌ في ورقة الزجاج (فجوةٌ فوقها وتحتها، والهامشُ الخارجيّ من الجهتين)، كبسولةٌ مموَّهة، لا تلتقط الفأرة.
    - وحدتُها ‎1‎، و‏`--zoom-factor` في الحاوية «مضادّة التكبير» وحدَها — دائمًا كانت تضاعف التكبير (مراجعةُ الشيفرة).
    - عرضُ أزرار النافذة لكلّ منصّةٍ من المنبع (‎138‎ ويندوز، و‏env على لينكس، و‎70‎ macOS)، ولا حجزَ في الشاشة الكاملة؛
      والأزرارُ المرسومة حبّةٌ ‎112‎ (القسم ٧أ) حجزُها عرضُها والهامش، وأزرارُها كبسولات، والإغلاقُ أحمر.
    - المناطقُ الثلاث مموضَعةٌ بلا ‏z-index (عنوانُ النافذة النصّيُّ فوق الطبقة)، ومركزُ الأوامر كبسولة.
    - شريطُ الحالة حدٌّ شفّافٌ على الطرفين **والأسفل** (فجوةُ الحافّة)، كبسولةٌ بحشوةٍ تتوسّط بها البنود، ولا قاعدةَ غيرُها
      تمسّ حدوده.
    - كلُّها بالصنف الذي تضعه الشيفرة (لا النوافذ المساعدة) وخارجَ الكثافة المضغوطة.
    - وفي ورقة الاتّجاه: جهةُ الحبّة قبل الأزرار (القاعدة 40)، وحشوةُ المحتوى عن طرفيها (القاعدة 41)، والإغلاقُ يبلغ زاويةَ
      الشاشة في المكبَّرة (القاعدة 47)، وهامشُ حبّة الأزرار الخارجيّ (القاعدة 48)."""
    body = _glass_body()
    flat = lambda x: " ".join(x.split())
    rules = _gated_rules(body)
    TB = ":not(.modern-ui-compact) .part.titlebar.mihrab-titlebar-card > .titlebar-container"
    SB = ":not(.modern-ui-compact) .part.statusbar.mihrab-statusbar-card"
    has_ctl = ":has(> .titlebar-right > .window-controls-container)"
    has_icons = ":has(> .titlebar-right > .window-controls-container > .window-icon)"
    want_vars = {
        TB: {"--mihrab-titlebar-unit": "1", "--mihrab-titlebar-controls": "0px"},
        TB + ".counter-zoom": {"--mihrab-titlebar-unit": "var(--zoom-factor, 1)"},
        # الأزرارُ المرسومة ‎138‎ على ويندوز ولينكس، وطبقةُ النظام ‏.wco-enabled على لينكس من البيئة — كالمنبع بشروطه؛ كانت
        # ‏env للينكس كلّه فيصير الحجزُ ‎0‎ بأزرارٍ مرسومة (مراجعتا الشيفرة والاختبارات).
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + has_ctl:
            {"--mihrab-titlebar-controls": "calc(138px / var(--zoom-factor, 1))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + ".counter-zoom" + has_ctl:
            {"--mihrab-titlebar-controls": "138px"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen).linux:not(.web)")
        + ":has(> .titlebar-right > .window-controls-container.wco-enabled)":
            {"--mihrab-titlebar-controls": "calc(100vw - env(titlebar-area-width, 100vw) - env(titlebar-area-x, 0px))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen).mac:not(.web)") + ":has(.window-controls-container)":
            {"--mihrab-titlebar-controls": "70px"},
        # ‏macOS 26 [MAC-04]: إشاراتٌ أكبر، فالحجزُ ‎78px‎ كعرض الحاوية في ورقة الاتّجاه (القاعدة 50 و).
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen).mac.macos-tahoe:not(.web)") + ":has(.window-controls-container)":
            {"--mihrab-titlebar-controls": "78px"},
        # ‏٧أ: الأزرارُ المرسومة حبّةٌ ‎112px‎ بهامشٍ خارجيّ — الحجزُ عرضُها والهامش؛ ومع أزرار النظام (الحاويةُ فارغة) ‎138‎ كالمنبع.
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + has_icons:
            {"--mihrab-titlebar-controls": "calc(112px / var(--zoom-factor, 1) + var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + ".counter-zoom" + has_icons:
            {"--mihrab-titlebar-controls": "calc(112px + var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))"},
    }
    got_vars = {}
    for tail, d in rules:
        v = {k: flat(x) for k, x in d.items() if k in ("--mihrab-titlebar-unit", "--mihrab-titlebar-controls")}
        if v:
            got_vars.setdefault(tail, {}).update(v)
    # والجدولُ بسياقه أيضًا [MAC-04]: قاعدةٌ تضع المتغيّرين خارج سياق قاعدة الحبّة الأولى (‏@media ميتة) أو ببادئةٍ قبل البوّابة
    # (‏`html[dir="rtl"]` بخصوصيّةٍ أعلى تغلب الحجزَ، والقشرةُ يمينيّةٌ دائمًا) تُعَدّ زائدةً لا تُطابَق بذيلها.
    ctx = [at for sel, _d, at in _css_rules_in_context(body)
           if any(flat(p) == _GLASS_GATE + TB for p in _split_selector_list(sel))]
    for sel, d, at in _css_rules_in_context(body):
        v = {k: flat(x) for k, x in _css_decls(d) if k in ("--mihrab-titlebar-unit", "--mihrab-titlebar-controls")}
        for part in (map(flat, _split_selector_list(sel)) if v else ()):
            if not part.startswith(_GLASS_GATE) or ctx != [at]:
                got_vars[("خارج البوّابة أو سياقِها", " · ".join(at), part)] = v
    assert got_vars == want_vars, (
        "وحدةُ الحبّة وعرضُ أزرار النافذة (بمحدِّداتها كاملةً): "
        f"زائدٌ {[(k[-70:], got_vars[k]) for k in got_vars if got_vars[k] != want_vars.get(k)][:2]} · "
        f"ناقصٌ {[(k[-70:], want_vars[k]) for k in want_vars if got_vars.get(k) != want_vars[k]][:2]}")
    # كلُّ قاعدةٍ تمسّ الشريطَ أو شريطَ الحالة في الورقة بالصنف وخارجَ المضغوطة — بلا الصنف تُرسم في النوافذ المساعدة.
    for sel, _d in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            part = flat(part)
            if (".part.titlebar" in part and ".titlebar-container" in part and "mihrab-glass" not in part) or ".part.statusbar" in part:
                if ".part.titlebar.inactive" in part or "workbench.parts.statusbar" in part:
                    continue
                assert ":not(.modern-ui-compact)" in part, f"حبّةٌ تبلغ الكثافةَ المضغوطة: «{part[-90:]}»"
                assert ".mihrab-titlebar-card" in part or ".mihrab-statusbar-card" in part, (
                    f"قاعدةُ حبّةٍ بلا الصنف الذي تضعه الشيفرة — تُرسم في النوافذ المساعدة: «{part[-90:]}»")
    layer = [d for tail, d in rules if tail == TB + "::before"]
    assert len(layer) == 1, f"{len(layer)} طبقةً لحبّة شريط العنوان"
    L = {k: flat(x) for k, x in layer[0].items()}
    want = ("calc(var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit)) "
            "calc(var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))")
    assert L.get("inset") == want, f"حبّةُ شريط العنوان ليست بحوافّ البطاقات: inset {L.get('inset')}"
    assert L.get("border-radius") == "999px", "حبّةُ شريط العنوان ليست كبسولة"
    assert L.get("backdrop-filter") == "blur(var(--mihrab-glass-blur)) saturate(var(--mihrab-glass-saturate))", (
        f"حبّةُ شريط العنوان بلا تمويه الزجاج: backdrop-filter {L.get('backdrop-filter')}")
    assert L.get("pointer-events") == "none" and L.get("position") == "absolute" and L.get("content") in ("''", '""'), (
        f"طبقةُ الحبّة ليست زخرفةً مطلقةً لا تلتقط الفأرة: {L}")
    regions = [d for tail, d in rules if tail == TB + " > :is(.titlebar-left, .titlebar-center, .titlebar-right)"]
    assert len(regions) == 1 and flat(regions[0].get("position", "")) == "relative" and "z-index" not in regions[0], (
        "المناطقُ الثلاث ليست مموضَعةً بلا z-index — عنوانُ النافذة النصّيُّ (مركزُ الأوامر مطفأ) يقع تحت طبقة الحبّة")
    # ‏٧أ: حبّةُ الأزرار المرسومة — كلُّ قاعدةٍ بتصريحاتها كلِّها (تصريحٌ زائدٌ كـ‏margin يغلب هامشَ القاعدة 41؛ مراجعةُ الشيفرة).
    WP = TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)")
    WC = WP + " > .titlebar-right > .window-controls-container"
    one = lambda tail: [{k: flat(x) for k, x in d.items()} for t, d in rules if t == tail]
    pill = one(WC + ":has(> .window-icon)")
    want_pill = {"box-sizing": "border-box", "width": "calc(112px / var(--zoom-factor, 1))",
                 "height": "calc(100% - 2 * var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit))",
                 "padding": "0 calc(2px / var(--zoom-factor, 1))",
                 "position": "relative", "align-self": "center", "align-items": "center"}
    assert pill == [want_pill], f"حبّةُ الأزرار المرسومة ليست ‎112‎ بحوافّ حبّة الشريط: {pill}"
    assert one(WC.replace(".titlebar-container >", ".titlebar-container.counter-zoom >", 1)
               + ":has(> .window-icon)") == [{"width": "112px", "padding": "0 2px"}], "حبّةُ الأزرار في الحاوية المضادّة للتكبير ليست ‎112px‎"
    glass = one(WC + ":has(> .window-icon)::before")
    assert len(glass) == 1 and glass[0].get("backdrop-filter") == L.get("backdrop-filter") and glass[0].get("background") == L.get("background") and glass[0].get("inset") == "0" and glass[0].get("border-radius") == "999px" and glass[0].get("pointer-events") == "none", (
        f"حبّةُ الأزرار ليست طبقةَ زجاجٍ كحبّة الشريط: {glass}")
    assert one(WC + " > .window-icon") == [{"position": "relative", "width": "36px", "height": "24px", "border-radius": "999px"}], (
        "الأزرارُ ليست كبسولاتٍ ‎36×24‎ مموضَعةً فوق طبقة الزجاج")
    assert one(WC + " > .window-icon:hover") == [{"background-color": "color-mix(in srgb, currentColor 14%, transparent)"}], (
        "مرورُ الفأرة على زرٍّ لا يتبع لونَ النصّ في السمة")
    assert one(WC + " > .window-icon.window-close:hover") == [{"background-color": "#c42b1c", "color": "#fff"}], (
        "الإغلاقُ ليس أحمرَ ويندوز بعلامةٍ بيضاء عند مرور الفأرة")
    assert one(WC + " > .window-icon:active") == [{"background-color": "color-mix(in srgb, currentColor 22%, transparent)"}] \
        and one(WC + " > .window-icon.window-close:active") == [{"background-color": "color-mix(in srgb, #c42b1c 85%, transparent)"}], (
        "لا حالةَ ضغطٍ للأزرار (‎22%‎، والإغلاقُ أخفُّ حمرة)")
    # في المكبَّرة (حالُ هذه النافذة من زرّها، لا ‏.maximized على القشرة) تبلغ الأزرارُ أعلى الشاشة: ‎200px‎ تُقصّ بلا وحدات تكبير.
    corner = one(WC + ":has(> .window-max-restore.codicon-chrome-restore) > .window-icon::after")
    assert corner == [{"content": "''", "position": "absolute", "-webkit-app-region": "no-drag", "inset": "-200px 0 0"}], (
        f"الأزرارُ في المكبَّرة لا تبلغ أعلى الشاشة (طبقةٌ بلا رسمٍ ‎200px‎ لا تُسحَب، بحال هذه النافذة): {corner}")
    assert not [t for t, _d in rules if ".maximized" in t], "قاعدةٌ بـ‏.maximized على القشرة — يتبع آخرَ نافذةٍ كُبِّرت لا هذه"
    # والزرُّ تحت المؤشّر كاملٌ في النافذة غير النشطة: الحاويةُ ‏1 ما دام المؤشّرُ على زرّ، والتعتيمُ ‏0.6 على كلّ ما فيها غيرَه،
    # وتمويهُ الطبقتين مطفأٌ تلك اللحظة (الحاويةُ المعتَّمة جذرُ خلفيّة، فبلا إطفاءٍ يتغيّر لونُ الزجاج لحظةَ المرور). كلُّ قاعدةٍ
    # بتصريحها وحدَه، **وفي كتلة الزجاج نفسِها** (‏@media أخرى كانت تقصرها على الشاشات القصيرة — مراجعةُ الاختبارات). ولا قاعدةَ
    # أخرى في الورقة كلِّها — مبوَّبةً أو لا، بـ‏.part أو بدونه، على عنصرٍ أو طبقة — تمسّ تعتيمَ شيءٍ في الشريط.
    IN = _INACTIVE_BUTTON_HOVER_TC
    want_op = {(IN, "opacity", "1")} | {(IN + t, "opacity", "0.6") for t in (
        "::before", " > :is(.titlebar-left, .titlebar-center)", " > .titlebar-right > :is(.center-adjacent-toolbar-container, .update-toolbar-container, .action-toolbar-container)",
        " > .titlebar-right > .window-controls-container::before",
        " > .titlebar-right > .window-controls-container > .window-icon:not(:hover)")} | {
        (IN + t, "backdrop-filter", "none") for t in ("::before", " > .titlebar-right > .window-controls-container::before")}
    home = [at for sel, _d, at in _css_rules_in_context(body) if flat(sel).endswith(WC + ":has(> .window-icon)")]
    assert len(home) == 1, f"{len(home)} قاعدةً لحبّة الأزرار المرسومة"
    got_op, where = [], set()
    for sel, d, at in _css_rules_in_context(body):
        for part in _split_selector_list(sel):
            part = flat(part)
            # المحدِّدُ نفسُه لا ما بين الأقواس: ‏:has(.mihrab-titlebar-card) على قاعدةٍ لغير الشريط لا يُحسَب عليه.
            bare = part
            while re.search(r"\([^()]*\)", bare):
                bare = re.sub(r"\([^()]*\)", "", bare)
            if not re.search(r"titlebar|window-controls|window-icon", bare):
                continue
            ds = {k: flat(x) for k, x in _css_decls(d)}
            if "opacity" in ds or (part.startswith(IN) and ds):
                got_op += [(part, k, x) for k, x in ds.items()]
                where.add(tuple(at))
    assert sorted(got_op) == sorted(want_op), (
        "الزرُّ تحت المؤشّر ليس كاملًا في النافذة غير النشطة (الحاويةُ ‏1، والتعتيمُ ‏0.6 على ما فيها غيرَه، وتمويهُ الطبقتين مطفأ): "
        f"زائدٌ {[(t[-70:], k, x) for t, k, x in set(got_op) - want_op][:2]} · ناقصٌ {[(t[-70:], k, x) for t, k, x in want_op - set(got_op)][:2]}")
    assert where == {tuple(home[0])}, f"قواعدُ النافذة غير النشطة في {sorted(where)} لا في كتلة الزجاج {home[0]}"
    cc = [d for tail, d in rules
          if tail == TB + " > .titlebar-center > .window-title > .command-center .action-item.command-center-center"]
    assert len(cc) == 1 and cc[0].get("border-radius") == "999px", "مركزُ الأوامر ليس كبسولةً داخل الكبسولة"
    pick = [d for tail, d in rules if tail.endswith(" .action-item.command-center-quick-pick.compact-mode")]
    assert pick == [{"padding": "0 11px"}], f"تسميةُ مركز الأوامر ليست على ‎11px‎ من طرفي الكبسولة: {pick} [T228]"
    # خارج بوّابة الزجاج (ارتفاعُه من الشيفرة يقوم بلا زجاج — مراجعةُ الشيفرة)، وتحت «لا ألوانَ مفروضة» وحدها.
    # قائمةٌ لا قاموس، وقاعدةٌ واحدةٌ بالضبط لكلّ ذيل: نسخةٌ بالمحدِّد نفسِه **قبل** الأصليّة (لونُ حدٍّ، زوايا ‎0‎) كانت تُطوى
    # فيبقى الأخيرُ وحده (مراجعةُ الاختبارات).
    shape = [(" ".join(part.split())[len(_SHAPE_GATE):], d, at) for sel, d, at in _css_rules_in_context(body)
             for part in _split_selector_list(sel) if " ".join(part.split()).startswith(_SHAPE_GATE)]
    dup = [t for t in set(t for t, _d, _a in shape) if sum(1 for x, _d, _a in shape if x == t) != 1]
    assert not dup, f"قاعدةُ شكلٍ خارج البوّابة مكرَّرةٌ بمحدِّدها: {dup}"
    ctx = {(_SHAPE_GATE, t): (d, at) for t, d, at in shape}
    sbr = ctx.get((_SHAPE_GATE, " .part.statusbar.mihrab-statusbar-card"))
    assert sbr, "حبّةُ شريط الحالة ليست خارج بوّابة الزجاج بمحدِّدها — بلا زجاجٍ تصير كتلةً ‎38px‎ بنودُها في أعلاها"
    assert sbr[1] == ["@media (forced-colors: none)"], (
        f"حبّةُ شريط الحالة داخل {sbr[1]} لا «@media (forced-colors: none)» وحدها — داخل بوّابة الزجاج تسقط بلا زجاج")
    # ولا قاعدةَ داخل البوّابة على الحبّة أو ما فيها (هامشٌ على البنود يُزيحها عن الوسط — مراجعةُ الاختبارات).
    inside = [t[-70:] for t, _d in rules if "mihrab-statusbar-card" in t]
    assert not inside, f"قاعدةٌ لحبّة شريط الحالة أو ما فيها داخل بوّابة الزجاج: {inside[:2]}"
    # ولا ‏bottom على الإشعارات في الورقة إلّا قاعدتا الشكل (‏.visible داخل البوّابة كان يعيدها فوق الحبّة).
    nb = [flat(sel)[-70:] for sel, d in _css_rules_any_depth(body) if "notifications-" in sel and re.search(r"(^|;)\s*bottom\s*:", d)
          and not all(_is_shape_rule(x) for x in _split_selector_list(sel))]
    assert not nb, f"قاعدةٌ أخرى تُزيح الإشعاراتِ رأسيًّا: {nb[:2]}"
    sb = {k: flat(x) for k, x in _css_decls(sbr[0])}
    FS = "var(--vscode-workbench-statusbar-font-size, 12px)"
    RR = "var(--mihrab-statusbar-r)"
    want_sb = {"border-style": "solid", "border-color": "transparent",
               "border-width": "0 var(--modern-ui-floating-card-outer-margin) var(--modern-ui-floating-card-margin)",
               "background-clip": "padding-box",
               # نصفُ قطر الحبّة من ارتفاعها كما في الشيفرة: ‏max(28, HEIGHT) و‏HEIGHT = خطُّ الشريط × ‎22/12‎.
               "--mihrab-statusbar-r": f"calc(max(28px, {FS} * 11 / 6) / 2)",
               # إهليلجيٌّ يعوّض الحدَّ لكلّ محور: ‏999px كان يرسم زوايا ‎9×19‎ أعلى و‎9×9‎ أسفل (مراجعةُ الاختبارات).
               "border-radius": f"calc(var(--modern-ui-floating-card-outer-margin) + {RR}) / {RR} {RR} "
                                f"calc(var(--modern-ui-floating-card-margin) + {RR}) calc(var(--modern-ui-floating-card-margin) + {RR})",
               # البنودُ ‏HEIGHT تتوسّط الحبّة: ‏(حبّة − HEIGHT) / 2 — بخطٍّ أكبر لا تُضغط (مراجعةُ الشيفرة).
               "padding": f"calc({RR} - {FS} * 11 / 12) 10px",
               # ظلُّ المنبع المكتوبُ على العنصر يتبع الحافّةَ المقوَّسة فيُرسم قوسًا خارج الحبّة (مراجعةُ التجربة).
               "box-shadow": "none !important"}
    # المفاتيحُ كلُّها بعينها لا احتواؤها: تصريحٌ زائدٌ (‏border-top-width، ‏padding-bottom) يكسر الحبّة (مراجعةُ الاختبارات).
    assert sb == want_sb, (
        f"حبّةُ شريط الحالة ليست كبسولةً بحدٍّ شفّافٍ على الطرفين والأسفل وحشوةٍ تتوسّط بها البنود: "
        f"{ {k: v for k, v in sb.items() if want_sb.get(k) != v} } · ناقص {[k for k in want_sb if k not in sb]}")
    # الإشعاراتُ فوقها بفجوة البطاقات: ‏38 + 10 للمركز، والمنبثقاتُ أدنى بـ4 كالمنبع — كانت تغطّي الحبّة (مراجعةُ الشيفرة).
    for tail, val in ((_SHAPE_TAILS[1], "44px"), (_SHAPE_TAILS[2], "48px")):
        r = ctx.get((_SHAPE_GATE, tail))
        assert r and r[1] == [] and {k: flat(x) for k, x in _css_decls(r[0])} == {"bottom": val}, (
            f"إزاحةُ «{tail[-40:]}» فوق حبّة شريط الحالة: {r and (r[1], r[0].strip())} لا bottom {val} في أعلى الورقة")
    assert {t for (g, t) in ctx} == set(_SHAPE_TAILS), f"قواعدُ شكلٍ خارج البوّابة غيرُ المكتوبة: {sorted(ctx)}"
    r = ctx.get((_SHAPE_GATE, _SHAPE_TAILS[3]))
    assert r and r[1] == [] and {k: flat(x) for k, x in _css_decls(r[0])} == {"display": "none"}, (
        f"منقارُ بند الحالة فوق الحبّة: {r and (r[1], r[0].strip())} لا display none في أعلى الورقة")
    # ولا قاعدةَ أخرى في الورقة تمسّ حدودَ شريط الحالة أو قصَّ خلفيّته (قاعدةٌ لاحقةٌ تُلغي الحبّة — مراجعةُ الاختبارات).
    others = [(flat(sel)[-60:], k) for sel, d in _css_rules_any_depth(body) for k, _x in _css_decls(d)
              if ".part.statusbar" in sel and not flat(sel).endswith(SB) and re.match(r"border|background-clip|padding", k)]
    assert not others, f"قاعدةٌ أخرى تمسّ حدودَ حبّة شريط الحالة: {others[:2]}"
    rtl = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    pre = 'html[dir="rtl"] .monaco-workbench[dir="rtl"].floating-panels.modern-ui-frosted-glass' + TB
    R47 = (pre.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):not(.web)")
           + " > .titlebar-right > .window-controls-container:has(> .window-max-restore.codicon-chrome-restore)"
           + " > .window-icon.window-close.codicon-chrome-close::after")
    want_rtl = {
        pre + "::before": ("left", "calc(var(--mihrab-titlebar-controls, 0px) + var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit, 1))"),
        pre + " > .titlebar-left": ("padding-right", "calc((var(--modern-ui-floating-card-outer-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        pre + " > .titlebar-right > .window-controls-container": ("margin-right", "calc((var(--modern-ui-floating-card-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        # القاعدة 43: في الشاشة الكاملة لا أزرارَ ولا هامشَها — حشوةٌ بقدره وإلّا وقع شريطُ الأدوات خارج الحبّة.
        pre.replace('[dir="rtl"].floating-panels', '[dir="rtl"].fullscreen.floating-panels') + " > .titlebar-right":
            ("padding-left", "calc((var(--modern-ui-floating-card-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        # القاعدة 47: في المكبَّرة يبلغ الإغلاقُ حافّةَ النافذة (يسارًا في القشرة اليمينيّة)، والقاعدة 48: هامشُ حبّة الأزرار الخارجيّ.
        R47: ("left", "-200px"),
        pre + " > .titlebar-right > .window-controls-container:has(> .window-icon)":
            ("margin-left", "calc(var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit, 1))"),
        # القاعدة 65: على لينكس بأزرار النظام العرضُ ما على يسار المتاح [T192].
        pre.replace('[dir="rtl"].floating-panels', '[dir="rtl"].linux:not(.web):not(.fullscreen).floating-panels')
        + ":has(> .titlebar-right > .window-controls-container.wco-enabled)":
            ("--mihrab-titlebar-controls", "calc(env(titlebar-area-x, 0px) * var(--mihrab-titlebar-unit, 1))"),
    }
    # كلُّ تصريحات المحدِّد لا آخرُها: ‏right:0 قبل ‏left، أو هامشٌ سالبٌ قبل الحشوة، كان ينجو (مراجعةُ الاختبارات).
    rtl_rules = [(flat(sel), [(k, flat(x)) for k, x in _css_decls(decls)]) for sel, decls in re.findall(r"([^{}]*)\{([^{}]*)\}", rtl)]
    # وقاعدةٌ واحدةٌ لكلّ محدِّد: كتلةٌ ثانيةٌ قبلها بالمحدِّد نفسِه (هامشٌ سالب) كانت تُطوى في القاموس (مراجعةُ الاختبارات).
    mine = lambda sel: ".part.titlebar" in sel or sel.endswith(".part.activitybar > .content") or "mihrab-statusbar-card" in sel
    many = [sel[-60:] for sel in set(s for s, _d in rtl_rules if mine(s)) if sum(1 for x, _d in rtl_rules if x == sel) != 1]
    assert not many, f"ورقةُ الاتّجاه: محدِّدٌ في أكثرَ من قاعدة: {many[:2]}"
    r47 = [ds for sel, ds in rtl_rules if sel.endswith(".window-close.codicon-chrome-close::after")]
    assert r47 == [[("left", "-200px")]], (
        f"القاعدة 47: الإغلاقُ في المكبَّرة لا يبلغ حافّةَ النافذة (‏left: -200px بمحدِّدٍ يغلب طبقةَ الزجاج): {r47}")
    got_rtl = {}
    for sel, ds in rtl_rules:
        # قواعدُ ماك (القاعدة 50) بقيمها كلِّها في lint_checks/patches/mihrab_rtl_css.py [MAC-01].
        if all(".mac:not(.web)" in part for part in _split_selector_list(sel)):
            continue
        if ".titlebar-container" in sel and "mihrab-titlebar" in sel:
            got_rtl[sel] = ds[0] if len(ds) == 1 else tuple(ds)
    assert got_rtl == want_rtl, (
        f"ورقةُ الاتّجاه (القواعد 40 و41 و47 و48): جهةُ الحبّة قبل أزرار النافذة وحشوةُ المحتوى عن طرفيها والإغلاقُ إلى الحافّة وهامشُ الحبّة — "
        f"{[(k[-60:], v) for k, v in got_rtl.items() if want_rtl.get(k) != v][:2] or 'ناقصة'}")
    # القاعدة 42: هوامشُ ‏.titlebar-right التلقائيّة معكوسة — وإلّا دُفع شريطُ أدوات التخطيط بعيدًا عن أزرار النافذة (فراغٌ بعرضها).
    tr = ".monaco-workbench[dir=\"rtl\"] .part.titlebar > .titlebar-container > .titlebar-right > "
    want_42 = {tr + ".center-adjacent-toolbar-container": {"margin-right": "0", "margin-left": "auto"},
               tr + ".update-toolbar-container": {"margin-left": "var(--vscode-spacing-size40)", "margin-right": "auto"},
               tr + ".action-toolbar-container": {"margin-left": "0", "margin-right": "auto"},
               # وقاعدتا الأخوّة معكوستين: يظهر شريطُ التحديث فلا يقتسم هامشان تلقائيّان الفراغ (مراجعةُ الشيفرة).
               tr + ".center-adjacent-toolbar-container:not(.has-no-actions):not(.overflowing) + .update-toolbar-container":
                   {"margin-right": "0", "margin-left": "var(--vscode-spacing-size40)"},
               tr + ".update-toolbar-container:not(.has-no-actions):not(.overflowing) + .action-toolbar-container":
                   {"margin-right": "0", "margin-left": "0"}}
    got_42 = {sel: dict(ds) for sel, ds in rtl_rules if sel in want_42}
    assert got_42 == want_42, f"القاعدة 42 (هوامشُ ‏.titlebar-right التلقائيّة معكوسة): {got_42}"
    # القاعدة 44: توسيطُ محتوى شريط الأنشطة معكوس — بإزاحة المنبع اليسرى يخرج من الشريط فتُقصّ الأزرارُ وإطارُ التركيز.
    s44 = '.monaco-workbench[dir="rtl"].floating-panels .part.activitybar > .content'
    # ولا قاعدةَ أخرى تمسّ جهةَ محتوى الشريط (أخصُّ منها تعيد إزاحةَ المنبع — مراجعةُ الاختبارات).
    other44 = [sel[-70:] for sel, ds in rtl_rules if sel.endswith(".part.activitybar > .content") and sel != s44
               and any(re.match(r"left|right|inset|margin", k) for k, _x in ds)]
    assert not other44, f"قاعدةٌ أخرى تمسّ جهةَ محتوى شريط الأنشطة: {other44}"
    got_44 = [dict(ds) for sel, ds in rtl_rules if sel == s44]
    assert got_44 == [{"left": "auto", "right": "calc((var(--modern-ui-activitybar-lane) - 2px) / 2)"}], (
        f"القاعدة 44 (توسيطُ محتوى شريط الأنشطة معكوس): {got_44}")
    # القاعدة 45: الإشعاراتُ فوق الحبّة بحافّة البطاقات (كان المركزُ يبرز ‎3px‎ عنها).
    n45 = '.monaco-workbench[dir="rtl"]:not(.nostatusbar):has(.part.statusbar.mihrab-statusbar-card) > '
    want_45 = {n45 + ".notifications-center:not(.bottom-left):not(.top-right)": {"left": "var(--modern-ui-floating-card-outer-margin)"},
               n45 + ".notifications-toasts:not(.bottom-left):not(.top-right)": {"left": "calc(var(--modern-ui-floating-card-outer-margin) - 4px)"}}
    got_45 = {sel: dict(ds) for sel, ds in rtl_rules if sel in want_45}
    assert got_45 == want_45, f"القاعدة 45 (الإشعاراتُ بحافّة البطاقات): {got_45}"
    # القاعدة 46: حشوةُ رأس المركز معكوسة — وإلّا التصق العنوانُ بانحناء الزاوية (مراجعةُ التجربة).
    h46 = '.monaco-workbench[dir="rtl"] > .notifications-center > .notifications-center-header'
    # وبزجاج محراب بقدر زاوية المركز (متغيّرُه لا يُعرَّف إلّا بسمتَي محراب خلف البوّابة، وإلّا ‎8px‎ المنبع).
    pr = "var(--mihrab-glass-menu-radius, 8px)"
    want_46 = {h46: {"padding-left": "5px", "padding-right": pr},
               ".modern-ui-notifications-dialogs" + h46: {"padding-left": "var(--vscode-spacing-size20)", "padding-right": pr}}
    got_46 = [(sel, dict(ds)) for sel, ds in rtl_rules if sel.endswith(".notifications-center-header")]
    assert sorted(got_46) == sorted(want_46.items()), f"القاعدة 46 (حشوةُ رأس مركز الإشعارات معكوسة): {got_46}"
    # وهوامشُ أزرار الرأس والبنود معكوسة — وإلّا وقع آخرُ زرٍّ على ‎2.8px‎ من الحافّة تحت الانحناء (مراجعةُ الشيفرة).
    t46 = ('.monaco-workbench[dir="rtl"] .notifications-list-container .notification-list-item .notification-list-item-toolbar-container .action-item{0}, '
           '.monaco-workbench[dir="rtl"] > .notifications-center > .notifications-center-header > .notifications-center-header-toolbar .action-item{0}')
    want_46b = [(t46.format(""), {"margin-right": "0", "margin-left": "4px"}),
                (t46.format(":first-child"), {"margin-right": "4px", "margin-left": "4px"})]
    got_46b = [(sel, dict(ds)) for sel, ds in rtl_rules if "toolbar .action-item" in sel and "notifications-center-header" in sel]
    assert got_46b == want_46b, f"القاعدة 46 (هوامشُ أزرار الإشعارات معكوسة): {got_46b}"


@check("أجزاءُ شريط العنوان في المنبع هي التي تسمّيها قاعدةُ التعتيم في النافذة غير النشطة [T612]",
       subject="patches/mihrab-glass.css", reads=["tests/apply/snapshot/src/vs/workbench/browser/parts/titlebar/titlebarPart.ts"])
def _titlebar_parts_named():
    """القاعدةُ تسمّي ما تعتّمه. فإن زاد المنبعُ جزءًا بقي وحدَه كاملًا والمؤشّرُ على زرّ.
    ولا يُقرأ ما يضيفه ملفُّ سطح المكتب (`electron-browser`): ليس فيه اليومَ جزءٌ يُرى."""
    src = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench", "browser", "parts", "titlebar", "titlebarPart.ts"))
    kids = lambda parent: set(re.findall(r"(?:append|prepend)\(this\." + parent + r", \$\('(?:div)?\.([\w-]+)", src))
    regions, right = kids("rootContainer") - {"titlebar-drag-region"}, kids("rightContent") - {"window-controls-container"}  # منطقةُ السحب لا تُرى، والأزرارُ لها قاعدتاها
    body = _glass_body()
    for parent, want in ((" > .titlebar-container > ", regions - {"titlebar-right"}), (" > .titlebar-container > .titlebar-right > ", right)):
        got = re.search(re.escape(".window-icon:hover)" + parent) + r":is\(([^()]*)\)", body)
        assert want and got and {x.strip().lstrip(".") for x in got[1].split(",")} == want, (
            f"ما تعتّمه القاعدةُ تحت «{parent.strip()}»: {got and got[1]} — وفي المنبع {sorted(want)}")


@check("mihrab-glass.css: شريطُ الأنشطة والصفوف ولوحةُ الأوامر والإشعارات (القسمان ٩ و١٠) بقيمها، والإشعاراتُ تُحسم على القشرة",
       subject="patches/mihrab-glass.css")
def _glass_activity_popups():
    """القسمان ٩ و١٠ كانا بلا حارس (مراجعةُ الاختبارات). والإشعاراتُ: المنبعُ يُصفّر ‏`--vscode-notifications-background` على
    العنصر نفسِه، فمتغيّرُ زجاجها يُعرَّف على القشرة **وحدها** — على العنصر كان شفّافًا كلَّه (مراجعتا الشيفرة والاختبارات)."""
    body = _glass_body()
    flat = lambda x: " ".join(x.split())
    for var, val in (("--mihrab-glass-item-radius", "12px"), ("--mihrab-glass-row-radius", "8px"), ("--mihrab-glass-menu-radius", "14px")):
        got = re.findall(re.escape(var) + r"\s*:\s*([^;]+);", body)
        assert [flat(g) for g in got] == [val], f"{var} = {got} لا [{val}]"
    rules, seen = {}, {}
    for tail, d in _gated_rules(body):
        rules.setdefault(tail, {}).update({k: flat(x) for k, x in d.items()})
        seen[tail] = seen.get(tail, 0) + 1
    AB = " .part.activitybar .action-item"
    want = {
        AB + " :is(.action-label, .active-item-indicator)": {"border-radius": "var(--mihrab-glass-item-radius)"},
        AB + ".checked .active-item-indicator": {"box-shadow": "inset 0 0 0 1px var(--mihrab-glass-accent-edge)"},
        # النشطُ تحت التركيز: الإطارُ وحده — حافّتُه بلونه نفسِه تحته (مراجعتا الشيفرة والتجربة).
        AB + ".checked:focus-visible .active-item-indicator": {"box-shadow": "none"},
        AB + ":focus-visible .action-label": {"outline": "2px solid var(--vscode-focusBorder) !important",
                                              "outline-offset": "-2px !important", "border-radius": "var(--mihrab-glass-item-radius)"},
        " .part:is(.sidebar, .auxiliarybar, .panel) .monaco-list-row": {"border-radius": "var(--mihrab-glass-row-radius)"},
        " .quick-input-widget .monaco-list-row": {"border-radius": "var(--mihrab-glass-row-radius)"},
        " .quick-input-widget:not(.quick-input-widget-overlay)": {
            "--modern-ui-glass-quick-input-background": "color-mix(in srgb, var(--modern-ui-solid-quick-input-background) calc(var(--modern-ui-glass-opacity, 80%) - 10%), transparent)",
            "border-radius": "var(--mihrab-glass-menu-radius)",
            "box-shadow": "0 0 0 1px var(--vscode-menu-border, var(--mihrab-glass-accent-edge)), 0 18px 48px var(--vscode-widget-shadow)"},
        " :is(.notification-toast, .notifications-center)": {
            "border-radius": "var(--mihrab-glass-menu-radius)",
            "box-shadow": "0 0 0 1px color-mix(in srgb, var(--vscode-focusBorder) 40%, transparent), 0 18px 48px var(--vscode-widget-shadow)"},
    }
    # بالمساواة الكاملة وقاعدةٍ واحدةٍ لكلّ ذيل: ‏outline-color: transparent في قاعدة التركيز نفسِها كان ينجو فيصير الإطارُ
    # غيرَ مرئيّ (مراجعةُ الاختبارات).
    for tail, decls in want.items():
        got = rules.get(tail, {})
        assert seen.get(tail) == 1 and got == decls, (
            f"«{tail.strip()[:60]}» ({seen.get(tail, 0)} قاعدة): {got} لا {decls}")
    # ولا قاعدةَ أخرى (بذيلٍ غير المكتوب) تمسّ زوايا هذه العناصر أو إطارَها أو متغيّرَ زجاجها — قاعدةٌ لاحقةٌ بذيلٍ آخر كانت
    # تُلغيها ولا تُرى (مراجعةُ الاختبارات).
    stray = [(tail.strip()[-60:], k) for tail, d in _gated_rules(body) if tail not in want and tail != ""
             and re.search(r"\.part\.activitybar \.action-item|\.quick-input-widget|notification", tail)
             for k in d if re.match(r"border-radius|outline|padding|--modern-ui-glass-", k)]
    assert not stray, f"قاعدةٌ أخرى تمسّ قيمَ القسمين ٩ و١٠: {stray[:3]}"
    notif = "color-mix(in srgb, var(--vscode-notifications-background) calc(var(--modern-ui-glass-opacity, 80%) - 10%), transparent)"
    assert rules.get("", {}).get("--modern-ui-glass-notifications-background") == notif, (
        "متغيّرُ زجاج الإشعارات ليس على القشرة بصيغته (لون الإشعارات بكثافة الإعداد ناقصَ عشر)")
    where = [flat(sel)[-60:] for sel, d in _css_rules_any_depth(body)
             if "--modern-ui-glass-notifications-background" in d and re.search(r"notification", sel)]
    assert not where, f"متغيّرُ زجاج الإشعارات معرَّفٌ على العنصر حيث يصفّر المنبعُ لونَه — شفّافٌ كلُّه: {where}"


@check("مساعداتُ ورقة الزجاج على ورقةٍ مزروعة: الصنفُ لا بادئتُه، والنفيُ ليس شرطًا، وتوهّجا النافذة غير النشطة (اختبارٌ ذاتيّ)",
       subject="patches/mihrab-glass.css")
def _glass_helpers_selftest():
    """لا شيءَ في الورقة اليوم يفرّق هذه الحالات، فلا يُرى أنّ المساعدات تفرّقها إلّا هنا."""
    assert _has_class(".a.gate > .b", "gate") and _has_class(".gate:hover", "gate"), "‏`_has_class` لا يرى الصنفَ نفسَه"
    for longer in (".gate-x", ".gate_x", ".gates"):
        assert not _has_class(longer, "gate"), f"‏`_has_class` يقبل «{longer}» صنفًا «gate» — بادئةٌ لا الصنفُ نفسُه"
    got = _strip_not(".x:not(.gate:is(.a, .b)).y")
    assert got == ".x.y", f"‏`_strip_not` لا يحذف النفيَ بما فيه: «{got}» — صنفٌ منفيٌّ يُقرأ شرطًا"
    sheet = ".w:has(.part.titlebar.inactive) { --mihrab-glow-teal: 7%; --mihrab-glow-bottom: 3%; }"
    got = _glow_inactive(sheet)
    assert got == {"teal_inactive": 0.07, "bottom_inactive": 0.03}, (
        f"‏`_glow_inactive` يقرأ من ورقةٍ مزروعة (‎7%‎ و‎3%‎) غيرَ ما فيها: {got}")
