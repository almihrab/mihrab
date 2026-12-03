// L3 حيّ: ورقةُ الزجاج تُرسَم فعلًا كما يقيسها L0 — ولا تحبس ما يطفو.
//
// ## لماذا هذا الملفّ موجود
// القسمُ الأوّل من الزجاج أنتج عيبَين وقتَ التشغيل لم يرَهما أيُّ حارسٍ ساكن، واكتُشف كلاهما
// بقياسٍ يدويّ (مراجعةُ مراد):
//   ‏(١) ‏`isolation: isolate` على البطاقات جعل كلَّ بطاقةٍ سياقَ تكديسٍ يحبس ما يطفو منها (قائمةُ
//       الإكمال في صندوق الالتزام) فيظهر **خلف** المحرّر.
//   ‏(٢) ولمّا أُزيل، سقطت طبقةُ الزجاج (‏`::before` بـ`z-index: -1`) إلى سياق الشبكة، وهناك لا يموّه
//       Chromium ما خلفها — فصارت الزخرفةُ حادّةً خلف البطاقات والحارسُ أخضر.
// وحرّاسُ L0 تحفظ **الإصلاح** (نصَّ الورقة) لا **السلوك**. هذا الملفُّ يقيس السلوكَ على المشحون.
//
// ## ما يقيسه
//   ‏١. الزجاجُ مُفعَّل: القشرةُ تحمل صنفَ البوّابة وصنفَ سمةِ محراب، وكثافةُ البطاقات من الورقة.
//   ‏٢. لكلّ بطاقة (الشريطُ الجانبيّ · اللوحة · شريطُ الأنشطة): طبقتُها تموِّه (‏backdrop-filter محسوب)،
//      وترتيبُ رسمها تحت المحتوى بلا z-index (‏auto)، والبطاقةُ وأبناؤها المباشرون ليسوا سياقَ تكديس.
//   ‏٣. **السلوك**: عنصرٌ مموضَعٌ ثابتًا داخل محتوى الشريط الجانبيّ بـz-index عالٍ، فوق المحرّر — كما تفعل
//      قائمةُ الإكمال (‏fixedOverflowWidgets) — يُرجعه `elementFromPoint` لا المحرّر. لو حُبِس لأُرجع المحرّر.
//   ‏٤. شريطُ التقدّم في البطاقة يبقى عند حدّ العنوان: كتلةُ احتوائه البطاقةُ لا المحتوى (مراجعةُ أميليا).
//
// ## العزل
// ملفُّ تعريفٍ مؤقّت ومجلّدُ عملٍ مؤقّت؛ لا يُكتَب شيءٌ في محرّر.
//
// الاستعمال: node tests/runtime/glass.live.mjs [--exe <Mihrab.exe>] [--keep]
//   (أو MIHRAB_EXE). الافتراضيُّ الحزمةُ المشحونة في .upstream/VSCode-win32-x64.
// خرج 0 = نجاح · 1 = توكيدٌ فشل · 2 = خطأ تشغيليّ.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { CDP, sleep } from "./harness.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..", "..");
const argv = process.argv.slice(2);
const argVal = (f) => { const i = argv.indexOf(f); return i >= 0 ? argv[i + 1] : undefined; };
const EXE = argVal("--exe") || process.env.MIHRAB_EXE || join(ROOT, ".upstream", "VSCode-win32-x64", "Mihrab.exe");
const PORT = 9336;
const KEEP = argv.includes("--keep");

if (!existsSync(EXE)) { console.error(`❌ لا حزمة: ${EXE}`); process.exit(2); }

const tmp = mkdtempSync(join(tmpdir(), "mihrab-glass-"));
const userData = join(tmp, "user-data");
const ws = join(tmp, "مجلّد");
mkdirSync(join(userData, "User"), { recursive: true });
mkdirSync(ws, { recursive: true });
writeFileSync(join(ws, "مثال.txt"), "دالة رئيسية()\n  اطبع(\"زجاج\")\n", "utf8");
writeFileSync(join(userData, "User", "settings.json"), JSON.stringify({
  "workbench.experimental.modernUI": true,
  "workbench.experimental.modernUIEditorTabStyle": "pill",
  "workbench.colorTheme": "محراب الداكنة",
  "workbench.startupEditor": "none",
  "window.restoreWindows": "none",
  "telemetry.telemetryLevel": "off",
  "update.mode": "none",
}, null, 1), "utf8");

function cleanEnv() {
  const env = { ...process.env };
  delete env.ELECTRON_RUN_AS_NODE;
  for (const k of Object.keys(env)) if (k.startsWith("VSCODE_")) delete env[k];
  return env;
}

let proc;
const kill = () => { try { proc && proc.kill(); } catch { /* */ } };
let failed = 0;
const ok = (name, detail = "") => console.log(`  ✅ ${name}${detail ? " — " + detail : ""}`);
const bad = (name, detail) => { failed++; console.log(`  ❌ ${name} — ${detail}`); };

async function attach(timeoutMs = 120000) {
  const t0 = Date.now();
  for (;;) {
    try { return await CDP.attach(PORT); } catch (e) {
      if (Date.now() - t0 > timeoutMs) throw new Error(`تعذّر الاتّصال بـCDP: ${e.message}`);
      await sleep(1500);
    }
  }
}

async function waitFor(cdp, expr, timeoutMs = 60000) {
  const t0 = Date.now();
  for (;;) {
    if (await cdp.evaluate(expr)) return true;
    if (Date.now() - t0 > timeoutMs) return false;
    await sleep(500);
  }
}

try {
  console.log("═══ L3: الزجاجُ يُرسَم ويموِّه ولا يحبس ما يطفو ═══");
  console.log(`  الحزمة: ${EXE}`);
  proc = spawn(EXE, [
    `--user-data-dir=${userData}`, "--skip-release-notes", "--disable-updates", "--disable-workspace-trust",
    `--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", ws, join(ws, "مثال.txt"),
  ], { detached: false, stdio: "ignore", env: cleanEnv() });
  const cdp = await attach();
  if (!await waitFor(cdp, `!!document.querySelector(".part.sidebar .monaco-list-row") && !!document.querySelector(".part.editor > .content")`)) {
    throw new Error("لم تكتمل المنضدة");
  }
  // المنبعُ يضع صنفَ البوّابة بعد أن يتأكّد من التركيب بالمعالج الرسوميّ (‏frostedGlass.contribution.ts)،
  // لا مع أوّل رسم — فيُنتظَر ولا يُقاس مبكّرًا.
  await waitFor(cdp, `document.querySelector(".monaco-workbench").classList.contains("modern-ui-frosted-glass")`, 30000);
  await sleep(1500);

  // ١. الزجاجُ مُفعَّل
  const gate = await cdp.evaluate(`(() => { const w = document.querySelector(".monaco-workbench");
    return { gate: w.classList.contains("modern-ui-frosted-glass"),
             theme: [...w.classList].some(c => /^mihrab-mihrab-themes-themes-mihrab-(dark|light)-color-theme-json$/.test(c)),
             tint: getComputedStyle(w).getPropertyValue("--mihrab-glass-tint-base").trim() }; })()`);
  if (gate.gate && gate.theme && gate.tint) ok("الزجاجُ مُفعَّل على القشرة", `الكثافةُ الدنيا ${gate.tint}`);
  else bad("الزجاجُ مُفعَّل على القشرة", JSON.stringify(gate) + " — بلا صنف البوّابة لا يُقاس شيء (معالجٌ رسوميّ؟ تقليلُ شفافيّة؟)");

  // ٢. الطبقةُ تموِّه، وترتيبُ رسمها، ولا سياقَ تكديس
  const layers = await cdp.evaluate(`(() => {
    const stacking = (cs) => cs.isolation === "isolate" || cs.zIndex !== "auto" && cs.position !== "static"
      || cs.transform !== "none" || cs.filter !== "none" || cs.backdropFilter !== "none" || Number(cs.opacity) < 1
      || cs.scale !== "none" || cs.translate !== "none" || cs.rotate !== "none" || cs.contain.includes("paint")
      || cs.clipPath !== "none" || cs.mixBlendMode !== "normal" || cs.willChange !== "auto";
    return [...document.querySelectorAll(".part.sidebar, .part.panel, .part.activitybar")].filter(p => p.offsetParent).map(p => {
      const b = getComputedStyle(p, "::before");
      return { part: p.className.split(" ").slice(0, 2).join("."), blur: b.backdropFilter, z: b.zIndex,
               partStacking: stacking(getComputedStyle(p)),
               kids: [...p.children].filter(k => stacking(getComputedStyle(k))).map(k => k.className.split(" ")[0]) };
    }); })()`);
  for (const l of layers) {
    if (!l.blur.includes("blur(")) bad(`${l.part}: الطبقةُ تموِّه`, `backdrop-filter = ${l.blur}`);
    else if (l.z !== "auto") bad(`${l.part}: الطبقةُ تحت المحتوى بترتيب الرسم`, `z-index = ${l.z} — سالبٌ لا يموِّه بلا سياق، وموجبٌ يغطّي النصّ`);
    else if (l.partStacking || l.kids.length) bad(`${l.part}: لا سياقَ تكديس`, `البطاقة ${l.partStacking} · الأبناء ${l.kids.join(",")}`);
    else ok(`${l.part}: تموِّه بلا سياق تكديس`, l.blur);
  }
  if (!layers.length) bad("البطاقات", "لا بطاقةَ ظاهرة");

  // ٣. السلوك: ما يطفو من الشريط الجانبيّ فوق المحرّر يبقى فوقه
  const escape = await cdp.evaluate(`(() => { try {
    const host = document.querySelector(".part.sidebar > .content .monaco-list") || document.querySelector(".part.sidebar > .content");
    const ed = document.querySelector(".part.editor > .content").getBoundingClientRect();
    const probe = document.createElement("div");
    probe.id = "mihrab-glass-escape-probe";
    Object.assign(probe.style, { position: "fixed", left: ed.left + 40 + "px", top: ed.top + 40 + "px",
      width: "120px", height: "60px", zIndex: "9999", background: "rgb(255, 0, 255)" });
    host.appendChild(probe);
    const hit = document.elementFromPoint(ed.left + 100, ed.top + 70);
    const ok = hit === probe;
    const what = hit ? (hit.className || hit.tagName).toString().slice(0, 60) : "null";
    probe.remove();
    return { ok, what };
  } catch (e) { return { ok: false, what: "خطأ في المِجَسّ: " + e.message }; } })()`);
  if (escape.ok) ok("ما يطفو من الشريط الجانبيّ يظهر فوق المحرّر", "كقائمة الإكمال في صندوق الالتزام");
  else bad("ما يطفو من الشريط الجانبيّ يظهر فوق المحرّر", `أُرجع «${escape.what}» — محبوسٌ في سياق تكديس`);

  // ٤. شريطُ التقدّم عند حدّ العنوان: كتلةُ احتوائه البطاقة
  const progress = await cdp.evaluate(`(() => [...document.querySelectorAll(".part:is(.sidebar, .panel, .auxiliarybar) > .content > .monaco-progress-container")].map(pc => {
    let a = pc.parentElement; while (a && getComputedStyle(a).position === "static") a = a.parentElement;
    const part = pc.closest(".part");
    return { part: part.className.split(" ").slice(0, 2).join("."), anchoredToPart: a === part };
  }))()`);
  for (const p of progress) {
    if (p.anchoredToPart) ok(`${p.part}: شريطُ التقدّم عند حدّ العنوان`);
    else bad(`${p.part}: شريطُ التقدّم عند حدّ العنوان`, "كتلةُ احتوائه ليست البطاقة — ينزل داخل المحتوى");
  }
  if (!progress.length) bad("شريطُ التقدّم", "لا شريطَ تقدّمٍ في البطاقات");

  cdp.close();
  console.log(`─── ${failed ? "❌ " + failed + " فشل" : "✅ نجح كلُّه"} ───`);
} catch (e) {
  console.error(`❌ خطأ تشغيليّ: ${e.message}`);
  kill();
  if (!KEEP) try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ }
  process.exit(2);
}
kill();
await sleep(1000);
if (!KEEP) try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ }
process.exit(failed ? 1 : 0);
