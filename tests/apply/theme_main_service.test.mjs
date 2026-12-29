// اختبارُ ‏build/patch_hc_system_theme.py [T171 · T336 · T337] و‏build/patch_first_launch_look.py [T187 · T756] سلوكًا: خدمةُ السمة في
// العمليّة الرئيسيّة كما في اللقطة، قبل الترقيعين وبعدهما،
// مع نموذجٍ لـ‏nativeTheme على ماك (الداكنُ المقروء تابعٌ لـ‏themeSource، وتغيّرُه حدثٌ لاحق) ونموذجٍ للواجهة: السمةُ التي يختارها
// ‏workbenchThemeService من الإعداد المناسب للوضع، ثمّ حفظُها. لا يقيس رسمَ ماك نفسِه: ذاك في القياس الحيّ.
//   node tests/apply/theme_main_service.test.mjs        (وPYTHON=… لمفسّرٍ غير python)
import { stripTypeScriptTypes } from "node:module";
import { readFileSync, mkdtempSync, mkdirSync, rmSync, copyFileSync, statSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const MAIN = "src/vs/platform/theme/electron-main/themeMainServiceImpl.ts";
const FILES = [MAIN, "src/vs/workbench/services/themes/common/workbenchThemeService.ts", "src/vs/workbench/services/themes/browser/workbenchThemeService.ts",
  "src/vs/workbench/services/configuration/browser/configuration.ts"];
const SRC = join(ROOT, "tests/apply/snapshot", MAIN);
const tmp = mkdtempSync(join(tmpdir(), "mihrab-theme-main-"));
process.on("exit", () => rmSync(tmp, { recursive: true, force: true }));

// المنبعُ لا يُستورد: استيرادُه يجرّ Electron والنوافذ. فتُحذف أسطرُ الاستيراد والمزخرفات، ويُمرَّر ما يستعمله الصنفُ معاملاتٍ.
function load(file) {
  let ts = readFileSync(file, "utf8").replace(/\r\n/g, "\n").replace(/^import .*\n/gm, "").replace(/@I[A-Z]\w+ /g, "").replace(/^export class/m, "class");
  const js = stripTypeScriptTypes(ts, { mode: "transform" });
  return new Function("electron", "Emitter", "Event", "Disposable", "isLinux", "isMacintosh", "isWindows", "ThemeTypeSelector", "coalesce", "getAllWindowsExcludingOffscreen", "LogLevel",
    js + "\nreturn ThemeMainService;");
}
for (const f of FILES) { mkdirSync(dirname(join(tmp, f)), { recursive: true }); copyFileSync(join(ROOT, "tests/apply/snapshot", f), join(tmp, f)); }
for (const [patcher, target] of [["patch_hc_system_theme.py", join(tmp, MAIN)], ["patch_first_launch_look.py", tmp]]) {
  const run = spawnSync(process.env.PYTHON || "python", [join(ROOT, "build", patcher), target], { encoding: "utf8", env: { ...process.env, PYTHONUTF8: "1" } });
  assert.equal(run.status, 0, run.stderr);
}
const IMPL = { before: load(SRC), after: load(join(tmp, MAIN)) };
const background = kind => JSON.parse(readFileSync(join(ROOT, `extensions/mihrab-themes/themes/mihrab-${kind}-color-theme.json`), "utf8")).colors["editor.background"];

const T = { VS: "vs", VS_DARK: "vs-dark", HC_BLACK: "hc-black", HC_LIGHT: "hc-light" };
const settle = () => new Promise(r => setTimeout(r, 5));

// جلسةٌ واحدة: ‏state يبقى بين الجلسات كملفّ الحالة، و‏settings كإعدادات المستخدم.
function session(which, { os, state, settings, platform = "mac", hc = false }) {
  const listeners = [], onSetting = [];
  let source = "system";
  const native = {
    get themeSource() { return source; },
    set themeSource(v) { const d = this.shouldUseDarkColors; source = v; if (d !== this.shouldUseDarkColors) queueMicrotask(emit); },
    get shouldUseDarkColors() { return source === "system" ? os.dark : source === "dark"; },
    shouldUseHighContrastColors: hc,
    get shouldUseInvertedColorScheme() { return platform === "win" && hc && os.dark; },
  };
  let fired = 0;
  const emit = () => { if (++fired < 50) listeners.forEach(l => l()); }; // سمةٌ تتبدّل بلا نهاية تُحمِّر الاختبارَ ولا تعلّقه
  class Emitter { ls = []; event = l => { this.ls.push(l); }; fire(v) { this.ls.forEach(l => l(v)); } }
  class Disposable { _register(x) { return x; } }
  const Impl = IMPL[which]({ nativeTheme: native }, Emitter, { fromNodeEventEmitter: () => l => listeners.push(l) }, Disposable,
    false, platform === "mac", platform === "win", T, a => a.filter(Boolean), () => [], { Debug: 1 });
  const service = new Impl(
    { getItem: (k, d) => state[k] ?? d, setItems: items => items.forEach(({ key, data }) => { if (data == null) delete state[key]; else state[key] = data; }) },
    { getValue: k => ({ "window.systemColorTheme": "auto", "window.autoDetectHighContrast": true, ...settings.window })[k], onDidChangeConfiguration(l) { onSetting.push(l); } },
    { getLevel: () => 9, debug() {} });
  const log = [];
  let scheme = service.getColorScheme();
  const slot = () => scheme.highContrast && settings.window?.["window.autoDetectHighContrast"] !== false ? (scheme.dark ? "hcDark" : "hcLight") : settings.window?.["window.autoDetectColorScheme"] ? (scheme.dark ? "dark" : "light") : "theme";
  const apply = () => {
    const theme = settings[slot()];
    if (log.at(-1) === theme) return;
    log.push(theme);
    service.saveWindowSplash(undefined, undefined, { baseTheme: theme, colorInfo: { background: "#" + theme } });
  };
  service.onDidChangeColorScheme(s => { const was = JSON.stringify(scheme); scheme = s; if (was !== JSON.stringify(s)) apply(); });
  return {
    log, native, service,
    start: async () => { apply(); await settle(); },
    contrast: async on => { native.shouldUseHighContrastColors = on; hc = on; emit(); await settle(); },
    configure: async window => {
      const was = settings.window ?? {}; settings.window = window;
      const changed = k => was[k] !== window[k];
      onSetting.forEach(l => l({ affectsConfiguration: changed })); await settle();
    },
    pick: async theme => { settings[slot()] = theme; apply(); await settle(); },
    osDark: async d => { const was = native.shouldUseDarkColors; os.dark = d; if (was !== native.shouldUseDarkColors) emit(); await settle(); },
  };
}
const fresh = (theme, window) => ({ theme, dark: T.VS_DARK, light: T.VS, hcDark: T.HC_BLACK, hcLight: T.HC_LIGHT, window });

const tests = {
  "تفعيلُ الخيار: عاليةٌ من عائلة السمة، مرّةً واحدة [T171]": async w => {
    for (const [theme, dark, want] of [[T.VS_DARK, false, T.HC_BLACK], [T.VS_DARK, true, T.HC_BLACK], [T.VS, true, T.HC_LIGHT], [T.VS, false, T.HC_LIGHT]]) {
      const s = session(w, { os: { dark }, state: {}, settings: fresh(theme) });
      await s.start(); await s.contrast(true);
      assert.deepEqual(s.log, [theme, want]);
      await s.contrast(false);
      assert.deepEqual(s.log, [theme, want, theme]);
    }
  },
  "سمةٌ عاديّةٌ من العائلة الأخرى والخيارُ مفعَّل: أدواتُ النظام بلونها، والاختيارُ باقٍ [T337]": async w => {
    const s = session(w, { os: { dark: false }, state: {}, settings: fresh(T.VS_DARK) });
    await s.start(); await s.contrast(true); await s.pick(T.VS);
    assert.equal(s.native.themeSource, "light");
    assert.deepEqual(s.log, [T.VS_DARK, T.HC_BLACK, T.VS]);
  },
  "وبعد إعادة التشغيل السمةُ نفسُها، لا العالية [T337]": async w => {
    const state = {}, settings = fresh(T.VS_DARK), os = { dark: false };
    const a = session(w, { os, state, settings });
    await a.start(); await a.contrast(true); await a.pick(T.VS);
    const b = session(w, { os, state, settings, hc: true });
    await b.start();
    assert.deepEqual(b.log, [T.VS]);
    assert.equal(b.native.themeSource, "light");
  },
  "الإقلاعُ والخيارُ مفعَّل: عاليةٌ من عائلة السمة السابقة لا من مظهر النظام [T336]": async w => {
    for (const [theme, dark, want] of [[T.VS_DARK, false, T.HC_BLACK], [T.VS, true, T.HC_LIGHT]]) {
      const state = {}, settings = fresh(theme), os = { dark };
      await session(w, { os, state, settings }).start();
      const s = session(w, { os, state, settings, hc: true });
      await s.start();
      assert.deepEqual(s.log, [want]);
      assert.equal(s.native.themeSource, want === T.HC_BLACK ? "dark" : "light");
    }
  },
  "‏default إلى auto في الجلسة والخيارُ مفعَّل: اختيارُ سمةٍ عاديّةٍ بعده باقٍ [T337]": async w => {
    const s = session(w, { os: { dark: true }, state: {}, settings: fresh(T.VS_DARK, { "window.systemColorTheme": "default" }) });
    await s.start(); await s.contrast(true); await s.configure({ "window.systemColorTheme": "auto" }); await s.pick(T.VS);
    assert.deepEqual(s.log, [T.VS_DARK, T.HC_BLACK, T.VS]);
    assert.equal(s.native.themeSource, "light");
  },
  "اكتشافُ التباين مطفأٌ ثمّ شُغِّل في الجلسة: العاليةُ من السمة الظاهرة حينها لا ممّا قبلها [T337]": async w => {
    const s = session(w, { os: { dark: true }, state: {}, settings: fresh(T.VS_DARK, { "window.autoDetectHighContrast": false }), hc: true });
    await s.start(); await s.pick(T.VS);
    assert.equal(s.native.themeSource, "light");
    await s.configure({ "window.autoDetectHighContrast": true });
    assert.deepEqual(s.service.getColorScheme(), { dark: false, highContrast: true });
    await s.pick(T.VS_DARK);
    assert.equal(s.native.themeSource, "dark");
    assert.deepEqual(s.service.getColorScheme(), { dark: false, highContrast: true });
  },
  "سمةٌ عاليةٌ من العائلة الأخرى اختيرت باليد: باقيةٌ في الجلسة وبعد إعادة التشغيل، وأدواتُ النظام بلونها [T337]": async w => {
    const state = {}, settings = fresh(T.VS), os = { dark: false };
    const a = session(w, { os, state, settings });
    await a.start(); await a.contrast(true); await a.pick(T.HC_BLACK);
    assert.deepEqual(a.log, [T.VS, T.HC_LIGHT, T.HC_BLACK]);
    const b = session(w, { os, state, settings, hc: true });
    await b.start();
    assert.deepEqual(b.log, [T.HC_BLACK]);
    assert.equal(b.native.themeSource, "dark");
  },
  "أُطفئ الخيارُ ومحرابُ مغلق: لا أثرَ للعائلة المحفوظة": async w => {
    const state = {}, settings = fresh(T.VS_DARK), os = { dark: false };
    const a = session(w, { os, state, settings });
    await a.start(); await a.contrast(true);
    const b = session(w, { os, state, settings });
    await b.start(); await b.pick(T.VS); await b.contrast(true);
    assert.deepEqual(b.log, [T.VS_DARK, T.VS, T.HC_LIGHT]);
  },
  "أوّلُ تشغيلٍ على الإطلاق: لونُ النافذة قبل الواجهة خلفيّةُ سمة محراب، والفاتحةُ لمن كتبها في إعداداته [T187 · T756]": async w => {
    for (const [configured, kind] of [[undefined, "dark"], ["محراب الداكنة", "dark"], ["Dark 2026", "dark"], ["محراب الفاتحة", "light"], ["Light 2026", "light"], ["Default Light Modern", "light"], ["Quiet Light", "light"], ["Solarized Light", "light"], ["Solarized Dark", "dark"]]) {
      const s = session(w, { os: { dark: true }, state: {}, settings: fresh(T.VS_DARK, { "workbench.colorTheme": configured }) });
      assert.equal(s.service.getBackgroundColor(), background(kind), String(configured));
      assert.equal(s.native.themeSource, kind, String(configured));
    }
  },
};
// ما لا يتغيّر عن المنبع: يُجرى على الاثنين معًا.
const same = {
  "سمةٌ محفوظة: لونُ النافذة لونُها، أيًّا كان المكتوبُ في الإعداد": async w => {
    const s = session(w, { os: { dark: false }, state: { theme: T.VS_DARK, themeBackground: "#123456" }, settings: fresh(T.VS_DARK, { "workbench.colorTheme": "محراب الفاتحة" }) });
    assert.equal(s.service.getBackgroundColor(), "#123456");
    assert.equal(s.native.themeSource, "dark");
  },
  "أوّلُ تشغيلٍ والخيارُ مفعَّل: مظهرُ النظام": async w => {
    for (const dark of [true, false]) {
      const s = session(w, { os: { dark }, state: {}, settings: fresh(T.VS_DARK), hc: true });
      await s.start();
      assert.deepEqual(s.log, [dark ? T.HC_BLACK : T.HC_LIGHT]);
    }
  },
  "‏default واكتشافُ الوضع: العاليةُ تتبع مظهرَ النظام": async w => {
    for (const window of [{ "window.systemColorTheme": "default" }, { "window.autoDetectColorScheme": true }]) {
      const s = session(w, { os: { dark: false }, state: {}, settings: fresh(T.VS_DARK, window) });
      await s.start(); await s.contrast(true); await s.osDark(true);
      assert.deepEqual(s.log.slice(-2), [T.HC_LIGHT, T.HC_BLACK]);
    }
  },
  "‏auto إلى default أو اكتشاف الوضع في الجلسة: العاليةُ تعود إلى مظهر النظام": async w => {
    for (const window of [{ "window.systemColorTheme": "default" }, { "window.autoDetectColorScheme": true }]) {
      const s = session(w, { os: { dark: true }, state: {}, settings: fresh(T.VS_DARK) });
      await s.start(); await s.contrast(true); await s.configure(window); await s.osDark(false); await s.osDark(true);
      assert.deepEqual(s.log.slice(-3), [T.HC_BLACK, T.HC_LIGHT, T.HC_BLACK]);
    }
  },
  "ويندوز: العائلةُ من سمة النظام العالية، مرّةً واحدة": async w => {
    const s = session(w, { os: { dark: true }, state: {}, settings: fresh(T.VS), platform: "win" });
    await s.start(); await s.contrast(true);
    assert.deepEqual(s.log, [T.VS, T.HC_BLACK]);
  },
};

let failed = 0;
const attempt = async (f, w) => { try { await f(w); return null; } catch (e) { return e; } };
for (const [name, f] of Object.entries(tests)) {
  const e = await attempt(f, "after");
  // ولولا الرقعةُ لفشل: وإلّا فالاختبارُ لا يقيس شيئًا.
  const upstream = name.startsWith("أُطفئ") || await attempt(f, "before");
  const ok = !e && upstream;
  if (!ok) failed++;
  console.log(`${ok ? "✅" : "❌"} ${name}${e ? "\n   " + e.message.replace(/\n/g, "\n   ") : ""}${upstream ? "" : "\n   ينجح على المنبع بلا رقعة: لم يعد يقيسها"}`);
}
for (const [name, f] of Object.entries(same)) for (const w of ["before", "after"]) {
  const e = await attempt(f, w);
  if (e) failed++;
  console.log(`${e ? "❌" : "✅"} ${name} (${w === "after" ? "بالرقعة" : "المنبع"})${e ? "\n   " + e.message.replace(/\n/g, "\n   ") : ""}`);
}
console.log(failed ? `❌ ${failed} فشلت` : "✅ كلُّها نجحت");
process.exitCode = failed ? 1 : 0;
