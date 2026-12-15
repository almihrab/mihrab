// L3 حيّ [UPD-05]: محدِّثُ ويندوز في نسخةٍ مثبَّتةٍ بالمثبِّت الحقيقيّ، من الفحص إلى الإقلاع على الرقم الجديد.
//
// ## لماذا لا يكفي ما قبله
// اختباراتُ الوحدة تقيس الحارسَ (038) والتغذيةَ (UPD-01) والإشعارَ (UPD-03) كلًّا وحدَه. أمّا السلسلةُ — نسخةٌ
// مثبَّتةٌ تسأل التغذية، فتنزّل من GitHub، فتطابق البصمة، فتُظهر زرَّ «تحديث»، فتعيد التشغيل وتثبّت — فلا
// تُرى إلّا في نسخةٍ مثبَّتة. وأوّلُ قياسٍ لها كان يدويًّا على جهاز تطوير (14 ديسمبر 2026)؛ هذا المجسُّ يعيده
// على أيّ عدّاءٍ ويندوزيّ، ومنه arm64 الذي لا جهازَ له عندنا.
//
// ## المِسطرة
// 1. **التثبيت:** المثبِّتُ يُشغَّل بصمتٍ في مجلّدٍ مؤقّت، بلا ربط ملفّاتٍ ولا PATH ولا إطلاق.
// 2. **لوحة الأوامر — ذراعان:** حيث يعمل المحدِّث يغيب «محراب: افحص وجود إصدار أحدث» [UPD-03] ويحضر «البحث عن
//    تحديثات...» من المنبع؛ وفي ذراعٍ ضابطةٍ بـ`update.mode: none` ينقلب الاثنان. وفي الذراعين يُقرّ المجسُّ أنّ اللوحة
//    فُتحت وأنّ في حقلها ما كتبه بعينه، ويُنتظَر الانقلابُ حتّى 60 ث (المفتاحُ يُكتب بعد `onStartupFinished`).
// 3. **التحديث:** ‏`updateUrl` في product.json النسخةِ المثبَّتة يُوجَّه إلى تغذيةٍ محلّيّة (‏N+1). التغذيةُ تعلن رقمًا
//    أعلى (‏‎.99999‎) وتشير إلى مثبِّتٍ **حقيقيٍّ منشور** تحت `updateDownloadPrefix` (‏‎--to-url‎ ببصمته). فالتنزيلُ
//    من GitHub والبصمةُ والتثبيتُ حقيقيّة؛ والمحلّيُّ هو التغذيةُ وحدها. المحدِّثُ يرفض الأدنى رقمًا
//    (‏isLatestVersion)، ولهذا الرقمُ المعلَن أعلى من رقم المثبِّت المشار إليه — والحارسُ لا يربط الملفَّ بالرقم (معلَنٌ في 038).
//    - **ذراعُ البصمة الخاطئة أوّلًا:** التغذيةُ نفسُها ببصمةٍ قُلبت خانتُها الأولى: يُنزَّل الملفّ ثمّ يُرفض (‏Hash mismatch)
//      ولا يبرز الزرّ. بلاها لا يشهد شيءٌ أنّ البصمة تُطابَق أصلًا. والرفضُ يترك ‎.tmp‎ لا الملفَّ النهائيّ.
//    - **ثمّ الصحيحة:** الزرُّ المقبول ‏`.update-indicator.prominent` بلا `update-disabled` (المنبعُ يكتب «تحديث» أيضًا
//      على المعطَّل وعلى الخامل بعد خطأ). والتنزيلُ يشهد به الملفُّ لا السجلّ: المحدِّثُ يكتب `setState downloading`
//      قبل أن يرى مثبِّتًا محفوظًا فيستعمله بلا تنزيلٍ ولا بصمة؛ فيُمحى ما يحمل معرّفَنا ويُتحقَّق أنّه مُحي، ثمّ يُطلب
//      الملفُّ بعد البروز مكتوبًا في هذه التشغيلة.
//    - عودةُ الحالة إلى `idle` بعد `downloading` فشلٌ يُسمّى بسطر `[error]` الذي سبقها، لا انتظارُ 15 دقيقة.
// 4. **الختام:** ‏product.json صار برقم ‎--expect-version‎، وجلسةُ سجلٍّ جديدةٌ كُتبت بعد النقر، ونسخةٌ من مجلّد التثبيت
//    حيّةٌ بعد 15 ث من ظهورها.
//
// ## الصلاحيّة المرفوعة
// المنبعُ يعطّل محدِّثَ مثبِّتِ المستخدم في عمليّةٍ مرفوعة (‏RunningAsAdmin)، وعدّاءاتُ GitHub تعمل مرفوعة. فإن كان
// المجسُّ مرفوعًا أُطلق محرابُ بصلاحيّة مستخدمٍ عاديّ (‏`runas /trustlevel:0x20000`). وسطرُ التعطيل يُكتب بعد فتح
// النافذة، فيُقرأ السجلّ في كلّ دورة انتظار: محدِّثٌ عطّل نفسَه لذلك خطأٌ تشغيليٌّ (2) يُسمّى باسمه، لا «لم يظهر الزرّ».
//
// ## على جهاز مطوّر
// المثبِّتُ يكتب مدخلَ إزالةٍ باسم المنتج ويشارك نسخةً مثبَّتةً حقيقيّةً مجلّدَ تنزيل المحدِّث؛ فإن وُجدت نسخةٌ
// مثبَّتةٌ رفض المجسُّ أن يعمل (2). نسخةُ zip المفتوحةُ لا تُمسّ: الإيقافُ لعمليّات مجلّد التثبيت المؤقّت وحدها.
// والتنظيفُ متزامن: كلُّ خروجٍ — ومنه خروجُ `assertPortFree` — يوقف ويُزيل ويمحو قبل أن ينتهي، ولا يقطعه خطأٌ ثانٍ.
//
// الاستعمال:
//   node tests/runtime/update.live.mjs --setup D:/…/Mihrab-X-win-x64-setup.exe \
//        --to-url <updateDownloadPrefix>vA/Mihrab-A-win-x64-setup.exe \
//        --to-sha <64 hex> --expect-version A [--port N] [--shots DIR]
// خرج 0 = تمّ (ولو بفجواتٍ معلَنة) · 1 = تأكيدٌ فشل · 2 = خطأٌ تشغيليّ (وسيطٌ ناقص، منفذٌ مشغول، تثبيتٌ فشل،
// لا نافذة، محدِّثٌ معطَّلٌ بالصلاحيّة، نسخةٌ مثبَّتةٌ على الجهاز، معماريّةُ node غيرُ معماريّة المثبِّت).

import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { copyFileSync, cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import { CDP, sleep, key, MOD, insertText, escape, click, portArgOrExit, assertPortFree, flagOrExit } from "./harness.mjs";

const argv = process.argv.slice(2);
const PORT = portArgOrExit(argv, 9347, 65534);
const SETUP = flagOrExit(argv, "--setup", "", "D:/…/Mihrab-X-win-x64-setup.exe");
const TO_URL = flagOrExit(argv, "--to-url", "", "<updateDownloadPrefix>vA/Mihrab-A-win-x64-setup.exe");
const TO_SHA = flagOrExit(argv, "--to-sha", "", "<64 hex>");
const EXPECT = flagOrExit(argv, "--expect-version", "", "1.143.18259");
const SHOTS = flagOrExit(argv, "--shots", join(tmpdir(), "mihrab-update-shots"), "D:/…/shots");
for (const [n, v] of [["--setup", SETUP], ["--to-url", TO_URL], ["--to-sha", TO_SHA], ["--expect-version", EXPECT]])
  if (!v) { console.error(`❌ ${n} مطلوب`); process.exit(2); }
if (!existsSync(SETUP)) { console.error(`❌ المثبِّت غيرُ موجود: ${SETUP}`); process.exit(2); }
if (!/^[0-9a-f]{64}$/.test(TO_SHA)) { console.error("❌ ‎--to-sha‎ ليس 64 خانةً ستّ عشريّةً صغيرة"); process.exit(2); }
if (process.platform !== "win32") { console.error("❌ مجسُّ محدِّث ويندوز يعمل على ويندوز وحده"); process.exit(2); }
// التغذيةُ تجيب مسارَ معماريّة node وحدها؛ ونسخةٌ arm64 تسأل مسارَ arm64. فإن اختلفتا (‏node x64 مُحاكًى على عدّاء arm)
// كان «لم تُسأل التغذية» كذبًا على المحدِّث: خطأٌ تشغيليّ.
const ARCH = process.arch === "arm64" ? "arm64" : "x64";
const setupArch = (basename(SETUP).match(/-win-(x64|arm64)-/) || [])[1];
const envArch = /^(x64|arm64)$/.test(process.env.ARCH || "") ? process.env.ARCH : undefined; // ‏ARCH=amd64 في صدفة مطوّرٍ ليس قولَ سير العمل
for (const [what, a] of [["المثبِّت", setupArch], ["ARCH في البيئة", envArch]])
  if (a && a !== ARCH) { console.error(`❌ معماريّةُ ${what} ${a} وnode ‏${process.arch}: التغذيةُ ستجيب مسارًا لا تسأله النسخة`); process.exit(2); }

let failed = 0, passed = 0, gaps = 0;
const ok = (c, n, d = "") => { if (c) { passed++; console.log(`  ✅ ${n}${d ? " — " + d : ""}`); } else { failed++; console.log(`  ❌ ${n}${d ? "\n       " + d : ""}`); } };
const gap = (n, d = "") => { gaps++; console.log(`  ⚠️  فجوةٌ معلَنة: ${n}${d ? " — " + d : ""}`); };
const summary = () => console.log(`\n${passed} نجح · ${gaps} فجوة معلَنة · ${failed} فشل`);
const step = s => console.log(`\n── ${s}`);
const ps = cmd => (spawnSync("powershell", ["-NoProfile", "-Command", cmd], { encoding: "utf8" }).stdout || "").trim();
const sleepSync = ms => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
const T_START = Date.now();
mkdirSync(SHOTS, { recursive: true });

// ── قبل أن يُلمَس شيء: نسخةٌ مثبَّتةٌ على الجهاز، والمنفذان ──
const installed = ps(`Get-ChildItem HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall, HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall -ErrorAction SilentlyContinue | Get-ItemProperty | ? { $_.DisplayName -match 'Mihrab|محراب' } | % { $_.InstallLocation }`);
if (installed) { console.error(`❌ نسخةٌ مثبَّتةٌ على هذا الجهاز (${installed.split(/\r?\n/).join("، ")}): المثبِّتُ يكتب فوق مدخل إزالتها ويشاركها مجلّدَ تنزيل المحدِّث. شغّل المجسَّ على عدّاءٍ أو جهازٍ بلا نسخةٍ مثبَّتة.`); process.exit(2); }
await assertPortFree(PORT, () => {}, "تنقيح");
await assertPortFree(PORT + 1, () => {}, "التغذية المحلّيّة");
const ELEVATED = ps("([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)") === "True";
// ‏runas يبني بيئةَ محراب من ملفّ المستخدم، فـ`os.tmpdir()` فيه مؤقّتُ الملفّ الافتراضيّ. فإن غيّرت صدفةُ المجسّ TEMP
// (إلى D: مثلًا) نظر المجسُّ في مجلّد تنزيلٍ غيرِ الذي يكتب فيه محراب: يُرفض قبل أن يُلمس شيء. عدّاءاتُ GitHub على الافتراضيّ.
if (ELEVATED) {
  const profileTemp = ps("[Environment]::GetEnvironmentVariable('TEMP', 'User')").replace(/%([^%]+)%/g, (_, v) => process.env[v] ?? `%${v}%`);
  const real = p => { try { return realpathSync.native(p).toLowerCase(); } catch { return p.toLowerCase(); } };
  if (profileTemp && real(profileTemp) !== real(tmpdir())) { console.error(`❌ مرفوعٌ وTEMP ‏(${tmpdir()}) غيرُ مؤقّت ملفّ المستخدم (${profileTemp}) الذي يراه محرابُ بعد runas: شغّله بـTEMP الافتراضيّ`); process.exit(2); }
}

// المسارُ الطويل: على العدّاء `TEMP` بصيغة 8.3 (‏RUNNER~1)، و`Get-Process` يعيد الطويلة، فتفوت المطابقة.
const TEMP = realpathSync.native(tmpdir());
const WORK = realpathSync.native(mkdtempSync(join(TEMP, "mihrab-upd-")));
const APP = join(WORK, "app");
const PRODUCT = join(APP, "resources", "app", "product.json");
const EXE = join(APP, "Mihrab.exe");
const readProduct = () => JSON.parse(readFileSync(PRODUCT, "utf8"));
let server = null;

// ما أطلقه المجسُّ وحده. ‏appProcesses: محرابُ من مجلّد التثبيت — وبه يُقاس الإقلاع. ‏ownProcesses: ومعه مثبِّتُ تحديثٍ
// يشغّله محدِّثُ محراب في الخلفيّة منذ بدء المجسّ، وبه يُوقَف قبل الإزالة. والنسخةُ المحدَّثة تسأل تغذيتَها **الحقيقيّة**
// (‏product.json المنشور)، فمثبِّتُها لا يحمل معرّفَنا: لهذا الحكمُ بمجلّد تنزيل محراب نفسِه وساعة البدء، لا بالمعرّف.
// ومجلّدُ التنزيل ‏<applicationName>-<quality>-user-<arch>، والحزمةُ ‏<nameShort بلا مسافات>-<quality>-<version>.exe، ونسختُها
// المفكوكةُ ‎%TEMP%\is-*.tmp\‎ بالاسم نفسه ‎.tmp‎ — كلُّها من product.json المثبَّت (‏getUpdatePackagePath في المنبع).
// فمحدِّثُ VS Code أو غيرُه ومثبِّتاتُ المستخدم الأخرى لا تُمسّ، ولا نسخةَ محراب مثبَّتةً على الجهاز (رُفض قبلُ).
let announcedId = "", OUR_DIR = "", PKG = "";
const q = s => s.replace(/'/g, "''");
const appPrefix = `$_.Path.StartsWith('${q(APP)}\\', 'OrdinalIgnoreCase')`;
const pids = filter => ps(`Get-Process -ErrorAction SilentlyContinue | ? { $_.Path -and (${filter}) } | % { $_.Id }`).split(/\s+/).filter(Boolean).map(Number);
// ‏Mihrab.exe بدأ بعد `since` وحده: ‏inno_updater.exe في مجلّد التثبيت نفسه، والنسخةُ القديمةُ التي لم تخرج Mihrab.exe —
// وكلاهما عُدّ «نسخةً حيّة» على arm64 في ‏#197 وinno_updater ينتظر خروجها.
const appProcesses = (since = 0) => pids(`$_.Name -eq 'Mihrab' -and ${appPrefix}${since ? ` -and $_.StartTime -ge [DateTimeOffset]::FromUnixTimeMilliseconds(${since}).LocalDateTime` : ""}`);
// ما قد يمنع inno_updater من تبديل الملفّات: عمليّاتٌ من مجلّد التثبيت، وعمليّاتٌ من خارجه حمّلت منه وحدة (‏dllhost
// لقائمة السياق، ‏explorer — ‏KillContextMenuComSurrogate في code.iss). بالأب ووقت البدء. وفشلُ الاستعلام يُكتب لا يُبتلع.
function describeOwn() {
  const a = `'${q(APP)}\\'`;
  const r = spawnSync("powershell", ["-NoProfile", "-Command", `try {
    $m = @(Get-Process -ErrorAction SilentlyContinue | ? { try { @($_.Modules | ? { $_.FileName -and $_.FileName.StartsWith(${a}, 'OrdinalIgnoreCase') }).Count -gt 0 } catch { $false } } | % { $_.Id })
    Get-CimInstance Win32_Process | ? { ($_.ExecutablePath -and $_.ExecutablePath.StartsWith(${a}, 'OrdinalIgnoreCase')) -or ($m -contains $_.ProcessId) } |
      % { "$($_.ProcessId) أبوه $($_.ParentProcessId) $($_.Name) $($_.CreationDate.ToString('HH:mm:ss')) $($_.CommandLine)" }
  } catch { "خطأ في الاستعلام: $_" }`], { encoding: "utf8" });
  return [(r.stdout || "").trim(), r.status ? `(خرج powershell ${r.status}) ${(r.stderr || "").trim()}` : ""].filter(Boolean).join("\n");
}
function snapshotOwn(file, title) {
  const left = describeOwn();
  writeFileSync(join(SHOTS, file), left + "\n");
  console.log(`  ${title}:\n${left ? left.split(/\r?\n/).map(l => "    " + l.slice(0, 300)).join("\n") : "    (لا شيء)"}`);
}
const ownProcesses = () => pids(!OUR_DIR ? appPrefix : `${appPrefix} -or ($_.StartTime -ge [DateTimeOffset]::FromUnixTimeMilliseconds(${T_START}).LocalDateTime -and (` +
  `$_.Path.StartsWith('${q(OUR_DIR)}\\', 'OrdinalIgnoreCase') -or ($_.Path -match '\\\\is-[^\\\\]+\\.tmp\\\\[^\\\\]+$' -and [IO.Path]::GetFileName($_.Path).StartsWith('${q(PKG)}', 'OrdinalIgnoreCase'))))`);
function stopOwn() {
  for (let i = 0; i < 20; i++) {
    const pids = ownProcesses();
    if (!pids.length) return true;
    for (const pid of pids) spawnSync("taskkill", ["/PID", String(pid), "/T", "/F"], { stdio: "ignore" });
    sleepSync(1000);
  }
  return !ownProcesses().length;
}
// مجلّدُ تنزيل محدِّث محراب وحدَه (‏OUR_DIR يُعرف بعد التثبيت).
const updaterDirs = () => OUR_DIR && existsSync(OUR_DIR) ? [OUR_DIR] : [];
// السجلّاتُ قبل المحو: رسالةُ فشلٍ تشير إلى مجلّدٍ حُذف لا تُقرأ. ومنها سجلُّ المثبِّت الذي يشغّله المحدِّث
// (‏`/log` ⇒ ‏%TEMP%\Setup Log *.txt) — فيه سببُ رقمٍ لم يتغيّر — وقائمةُ مجلّد التنزيل.
function keepLogs() {
  try { if (existsSync(join(WORK, "install.log"))) copyFileSync(join(WORK, "install.log"), join(SHOTS, "install.log")); } catch { /* */ }
  for (const d of existsSync(WORK) ? readdirSync(WORK).filter(d => d.startsWith("ud-")) : [])
    try { if (existsSync(join(WORK, d, "logs"))) cpSync(join(WORK, d, "logs"), join(SHOTS, "logs", d), { recursive: true }); } catch { /* */ }
  try {
    // ‏inno_updater يكتب سجلَّه ‎vscode-inno-updater-<وقت>.log‎ (الاسمُ من المنبع لا من product.json): فيه ما انتظره. نسخٌ لا محو.
    for (const f of readdirSync(TEMP).filter(f => /^(Setup Log .*\.txt|vscode-inno-updater-.*\.log)$/.test(f)))
      if (statSync(join(TEMP, f)).mtimeMs >= T_START) copyFileSync(join(TEMP, f), join(SHOTS, f));
    writeFileSync(join(SHOTS, "updater-cache.txt"), updaterDirs().map(d => `${d}\n${readdirSync(d).map(f => `  ${f}  ${statSync(join(d, f)).size}`).join("\n")}`).join("\n"));
  } catch { /* */ }
}
// المحدِّثُ لا ينزّل ولا يطابق البصمةَ إن وجد المثبِّتَ باسم المعرّف المعلَن في مجلّده: تشغيلةٌ سابقةٌ كانت تمرّ
// بملفّها. فيُمحى ما يحمل معرّفَنا. والمعرّفُ من رقمٍ مصطنَع (‏‎.99999‎) فلا يطابق ملفًّا لنسخةٍ حقيقيّة.
const cached = () => updaterDirs().flatMap(d => { try { return readdirSync(d).filter(f => f.includes(announcedId)).map(f => join(d, f)); } catch { return []; } });
function dropUpdaterCache() {
  if (!announcedId) return [];
  // وما كتبه المحدِّثُ منذ بدء المجسّ ولو بمعرّفٍ آخر (تنزيلُ النسخة المحدَّثة من تغذيتها الحقيقيّة).
  const fresh = f => { try { return statSync(f).mtimeMs >= T_START; } catch { return false; } };
  const found = [...new Set([...cached(), ...updaterDirs().flatMap(d => { try { return readdirSync(d).map(f => join(d, f)).filter(fresh); } catch { return []; } })])];
  for (const f of found) try { rmSync(f, { recursive: true, force: true }); } catch { /* يُرى في cached() بعده */ }
  return found;
}
let cleaned = false;
function cleanup() {
  if (cleaned) return; cleaned = true;
  try { server?.close(); } catch { /* */ }
  if (!stopOwn()) console.error(`⚠️  عمليّاتٌ لم تتوقّف قبل الإزالة: ${ownProcesses().join("، ")}`);
  keepLogs(); // بعد الإيقاف: ‏cpSync يقف عند أوّل ملفٍّ مقفول
  const unins = join(APP, "unins000.exe");
  if (existsSync(unins)) spawnSync(unins, ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], { stdio: "ignore", timeout: 180_000 });
  dropUpdaterCache();
  try { rmSync(WORK, { recursive: true, force: true }); } catch { /* ملفّاتٌ ما زالت مقفلة: تبقى في المؤقّت */ }
}
function bail(msg, code = 2) {
  console.error(`❌ ${msg}`);
  cleanup();
  if (passed + failed + gaps) summary();
  process.exit(code);
}
process.on("SIGINT", () => bail("أُوقف", 2));
// استثناءٌ هارب خطأٌ تشغيليّ (2) لا «تأكيدٌ فشل»، ولا يترك نسخةً مثبَّتةً تعمل.
process.on("uncaughtException", e => bail(`استثناءٌ غيرُ متوقَّع: ${e?.stack || e}`));
process.on("unhandledRejection", e => bail(`وعدٌ مرفوضٌ غيرُ متوقَّع: ${e?.stack || e}`));

console.log("╔══ [UPD-05] محدِّثُ ويندوز في نسخةٍ مثبَّتة ══╗");
console.log(`  المعماريّة ${ARCH} · ${ELEVATED ? "مرفوع ⇒ محرابُ يُطلَق بصلاحيّة مستخدمٍ عاديّ" : "غيرُ مرفوع"}`);

// ── 1. التثبيت ──
step("التثبيت بصمت");
const inst = spawnSync(SETUP, ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", `/DIR=${APP}`,
  "/MERGETASKS=!runcode,!associatewithfiles,!addtopath,!desktopicon", `/LOG=${join(WORK, "install.log")}`],
  { stdio: "ignore", timeout: 600_000 });
if (inst.status !== 0 || !existsSync(PRODUCT)) bail(`التثبيت فشل (خرج ${inst.status}) — install.log في ${SHOTS}`);
const before = readProduct();
console.log(`  الرقم المثبَّت ${before.version} · الهدف ${before.target} · التغذية ${before.updateUrl}`);
// مثبِّتُ النظام ليس ما يُقاس هنا، ومجلّدُ تنزيله غيرُ OUR_DIR: خطأٌ تشغيليّ قبل أن يُبنى عليه شيء.
if (before.target !== "user") bail(`المثبِّتُ ليس مثبِّتَ المستخدم (target=${before.target}): هذا المجسُّ يقيس محدِّثَ مثبِّت المستخدم`);
OUR_DIR = join(TEMP, `${before.applicationName}-${before.quality}-user-${ARCH}`);
PKG = `${String(before.nameShort).replace(/\s/g, "")}-${before.quality}-`;
console.log(`  مجلّدُ تنزيل المحدِّث ${OUR_DIR} · الحزمة ${PKG}…`);
if (before.version === EXPECT) bail(`المثبِّتُ والهدفُ بالرقم نفسه ${EXPECT}: لا يُقاس تحديث`);
ok(typeof before.updateUrl === "string" && /^https:\/\//.test(before.updateUrl), "النسخةُ المثبَّتة تعرف تغذيةً (updateUrl)", String(before.updateUrl));

// ── التغذيةُ المحلّيّة ──
const FEEDPORT = PORT + 1;
const [maj, min] = before.version.split(".");
const announced = `${maj}.${min}.99999`;
const feed = {
  name: announced, productVersion: announced,
  version: createHash("sha1").update(`${announced}\n`).digest("hex"),
  timestamp: Date.now() - 1000, url: TO_URL, sha256hash: TO_SHA,
};
announcedId = feed.version;
// يُمحى ثمّ يُعاد النظر: محوٌ فشل بصمتٍ يُمرّر التشغيلةَ بملفٍّ قديم.
function freshCache(when) {
  const was = dropUpdaterCache();
  if (was.length) console.log(`  مُحي ${was.length} ملفًّا من مجلّد تنزيل محراب (بمعرّف ${announcedId} أو كُتب منذ بدء المجسّ) (${when})`);
  const left = cached();
  if (left.length) bail(`ملفّاتٌ بمعرّف ${announcedId} لم تُمحَ (${when}): ${left.join("، ")}`);
}
freshCache("تشغيلةٌ سابقة");
const FEED_PATH = `/stable/win32/${ARCH}/user/latest.json`;
const feedServed = [], feedOther = [];
let served = feed;
server = createServer((req, res) => {
  if (req.url.split("?")[0] === FEED_PATH) { feedServed.push(req.url); res.writeHead(200, { "content-type": "application/json" }); res.end(JSON.stringify(served)); }
  else { feedOther.push(req.url); res.writeHead(404); res.end(); }
});
server.on("error", e => bail(`التغذيةُ المحلّيّة لم تبدأ على ${FEEDPORT}: ${e.message}`));
await new Promise(r => server.listen(FEEDPORT, "127.0.0.1", r));
{
  const p = readProduct(); p.updateUrl = `http://127.0.0.1:${FEEDPORT}`;
  writeFileSync(PRODUCT, JSON.stringify(p, null, "\t"), "utf8");
  if (readProduct().updateUrl !== p.updateUrl) bail("لم يُكتب updateUrl المحلّيّ في product.json");
}

// ── الإطلاق ──
const args = ud => [`--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", `--user-data-dir=${ud}`,
  `--extensions-dir=${join(WORK, "ext")}`, "--new-window"];
function spawnApp(ud) {
  if (!ELEVATED) {
    const env = { ...process.env }; delete env.ELECTRON_RUN_AS_NODE;
    spawn(EXE, args(ud), { env, stdio: "ignore", detached: true }).on("error", e => bail(`لم يُطلَق محراب: ${e.message}`)).unref();
    return;
  }
  // ‏runas لا يورِّث بيئتنا: الملفُّ يمحو ELECTRON_RUN_AS_NODE بنفسه.
  const cmd = join(WORK, "launch.cmd");
  writeFileSync(cmd, `@echo off\r\nset ELECTRON_RUN_AS_NODE=\r\nstart "" "${EXE}" ${args(ud).map(a => `"${a}"`).join(" ")}\r\n`);
  const r = spawnSync("runas", ["/trustlevel:0x20000", `"${cmd}"`], { encoding: "utf8", windowsVerbatimArguments: true });
  if (r.status !== 0) bail(`runas /trustlevel لم يُطلق محراب: ${(r.stdout || "") + (r.stderr || "")}`.trim());
}
const sessions = ud => { try { return readdirSync(join(ud, "logs")).sort(); } catch { return []; } };
const mainLog = ud => { const d = sessions(ud).pop(); try { return readFileSync(join(ud, "logs", d, "main.log"), "utf8"); } catch { return ""; } };
// سطرُ التعطيل يُكتب بعد فتح النافذة (‏initialize ينتظر getWindowsRelease)، فيُسأل عنه في كلّ دورة.
function adminCheck(ud, tag) {
  if (/running as Admin/i.test(mainLog(ud))) bail(`المحدِّثُ عطّل نفسه لأنّ محرابَ يعمل مرفوعَ الصلاحيّة (${tag}) — لا يُقاس هنا`);
}
const states = ud => (mainLog(ud).match(/update#setState [\w ]+/g) || []).map(s => s.slice(16).trim());
// ‏idle بعد downloading = فشلُ تنزيلٍ أو بصمة؛ وسببُه سطرُ ‎[error]‎ الذي كتبه `logService.error` قبله (بلا ‎update#‎).
function downloadFailure(ud) {
  const log = mainLog(ud), d = log.indexOf("update#setState downloading");
  if (d < 0) return null;
  const rest = log.slice(d), i = rest.search(/update#setState idle/);
  if (i < 0) return null;
  return (rest.slice(0, i).match(/^.*\[error\].*$/gm) || ["(بلا سطر ‎[error]‎)"]).pop().trim();
}
async function launch(tag, settings) {
  await assertPortFree(PORT, () => { cleanup(); summary(); }, `تنقيح (${tag})`);
  const ud = join(WORK, `ud-${tag}`);
  mkdirSync(join(ud, "User"), { recursive: true });
  writeFileSync(join(ud, "User", "settings.json"), JSON.stringify(settings));
  spawnApp(ud);
  let cdp = null;
  for (let i = 0; i < 90 && !cdp; i++) { await sleep(1000); try { cdp = await CDP.attach(PORT); } catch { /* */ } }
  if (!cdp) bail(`لا نافذةَ workbench على المنفذ ${PORT} بعد 90 ث (${tag})`);
  for (let i = 0; i < 60; i++) { if (await cdp.evaluate(`!!document.querySelector(".part.titlebar")`).catch(() => false)) break; await sleep(500); }
  adminCheck(ud, tag);
  return { cdp, ud };
}
function close(cdp, tag) {
  cdp.close();
  if (!stopOwn()) bail(`عمليّاتُ محراب لم تتوقّف بعد 20 ث (${tag}): ${ownProcesses().join("، ")}`);
  keepLogs(); // مهلةُ المهمّة تقتل قبل cleanup: ما حُفظ بعد كلّ ذراعٍ يُرفع
}
async function shot(cdp, name) {
  try { const s = await cdp.cmd("Page.captureScreenshot", { format: "png" }, 15000); writeFileSync(join(SHOTS, `${name}.png`), Buffer.from(s.data, "base64")); }
  catch { /* اللقطةُ شاهدٌ لا تأكيد */ }
}
// ⇒ ‏{ typed, rows }: ‏typed أنّ اللوحة فُتحت وحقلُها يحمل «‏>» واستعلامَنا بعينه. بلاه لا يُقرأ الغياب.
async function palette(cdp, query) {
  await key(cdp, 80, "KeyP", MOD.CTRL | MOD.SHIFT); await sleep(800);
  await insertText(cdp, query); await sleep(1500);
  const r = await cdp.evaluate(`(() => {
    const w = document.querySelector(".quick-input-widget"), i = w && w.querySelector(".quick-input-box input");
    if (!w || w.style.display === "none" || !i) return { value: null, rows: [] };
    return { value: i.value, rows: [...w.querySelectorAll(".quick-input-list .monaco-list-row")].map(r => r.getAttribute("aria-label") || "") };
  })()`);
  await escape(cdp); await sleep(300);
  return { typed: r.value === `>${query}`, value: r.value, rows: r.rows };
}
const OUR = "افحص وجود إصدار", UP = "تحديثات", UP_ROW = /البحث عن تحديثات/;
const has = (p, re) => p.rows.some(r => typeof re === "string" ? r.includes(re) : re.test(r));
// يُنتظَر حتّى ينقلب الأمران كما تريد الذراع، ثمّ يُقرأ ما انتهى إليه.
async function paletteArm(tag, settings, ourShown) {
  const { cdp, ud } = await launch(tag, settings);
  let p = null, u = null;
  for (let i = 0; i < 12; i++) {
    await sleep(5000); adminCheck(ud, tag);
    p = await palette(cdp, OUR); u = await palette(cdp, UP);
    if (p.typed && u.typed && has(p, OUR) === ourShown && has(u, UP_ROW) === !ourShown) break;
  }
  ok(p.typed && u.typed, "اللوحةُ فُتحت والاستعلامُ في حقلها", `${JSON.stringify(p.value)} · ${JSON.stringify(u.value)}`);
  ok(p.typed && has(p, OUR) === ourShown, `أمرُنا ${ourShown ? "يظهر حين يُعطَّل المحدِّث" : "غائبٌ حيث يعمل المحدِّث [UPD-03]"}`, JSON.stringify(p.rows));
  ok(u.typed && has(u, UP_ROW) === !ourShown, `أمرُ المنبع «البحث عن تحديثات...» ${ourShown ? "غائب" : "حاضر"}`, JSON.stringify(u.rows));
  await shot(cdp, `palette-${tag}`);
  close(cdp, tag);
}

// ── 2. لوحة الأوامر: ذراعٌ ضابطةٌ ثمّ ذراعُ القياس ──
step("لوحة الأوامر — الذراعُ الضابطة (update.mode: none)");
await paletteArm("control", { "update.mode": "none" }, true);
step("لوحة الأوامر — المحدِّثُ يعمل (update.mode: manual)");
await paletteArm("palette", { "update.mode": "manual" }, false);

const BUTTON = `.part.titlebar .update-indicator.prominent:not(.update-disabled)`;
const findButton = cdp => cdp.evaluate(`(() => {
  const el = document.querySelector(${JSON.stringify(BUTTON)}); if (!el) return { button: null };
  const r = el.getBoundingClientRect();
  const s = document.querySelector(".part.titlebar .command-center")?.getBoundingClientRect();
  const c = document.querySelector(".part.titlebar .window-controls-container")?.getBoundingClientRect();
  return { button: { x: r.x + r.width / 2, y: r.y + r.height / 2, label: el.textContent.trim() }, searchX: s ? s.x : null, ctlX: c ? c.x : null };
})()`).catch(() => null);
// ⇒ ‏{ found, failure, nulls }: ينتهي ببروز الزرّ، أو بفشل تنزيلٍ مسمّى، أو بانقطاع CDP، أو بالمهلة.
async function waitUpdate(cdp, ud, tag, minutes) {
  let found = null, failure = null, nulls = 0;
  const t = Date.now();
  while (!found && !failure && Date.now() - t < minutes * 60_000 && nulls < 12) {
    await sleep(5000);
    adminCheck(ud, tag);
    const st = await findButton(cdp);
    if (st === null) { nulls++; continue; }
    nulls = 0;
    if (st.button) found = st;
    failure = downloadFailure(ud);
  }
  return { found, failure, nulls };
}
const flip = h => (h[0] === "0" ? "1" : "0") + h.slice(1);

// ── 3أ. البصمة الخاطئة ──
step("التحديث ببصمةٍ خاطئة: يُنزَّل ثمّ يُرفض");
{
  served = { ...feed, sha256hash: flip(TO_SHA) };
  const { cdp, ud } = await launch("badhash", { "update.minReleaseAge": 0 });
  const w = await waitUpdate(cdp, ud, "badhash", 15);
  // تنزيلٌ فشل قبل البصمة (شبكة، 404) لا يقول شيئًا عن المطابقة: خطأٌ تشغيليّ لا «تأكيدٌ فشل».
  if (w.failure && !/Hash mismatch/.test(w.failure)) bail(`تنزيلُ ذراع البصمة الخاطئة فشل لسببٍ آخر: ${w.failure}`);
  ok(!w.found, "الزرُّ لا يبرز لمثبِّتٍ لا تطابق بصمتُه", w.found ? `برز «${w.found.button.label}»` : "");
  ok(/Hash mismatch/.test(w.failure || ""), "السجلّ: رُفض الملفُّ لعدم تطابق البصمة",
    w.failure || (w.nulls >= 12 ? "انقطع CDP" : `لا رفضَ في 15 دقيقة · ${states(ud).join(" ⇢ ")}`));
  await shot(cdp, "badhash");
  close(cdp, "badhash");
  freshCache("بعد البصمة الخاطئة");
  served = feed;
}

// ── 3ب. التحديث ──
step(`التحديث: التغذيةُ تعلن ${announced} ← ${TO_URL.split("/").pop()}`);
const served0 = feedServed.length, t0 = Date.now();
const { cdp, ud } = await launch("update", { "update.minReleaseAge": 0 });
const { found, failure, nulls } = await waitUpdate(cdp, ud, "update", 15);
ok(feedServed.length > served0, "النسخةُ سألت التغذيةَ المحلّيّة وأُجيبت", `${feedServed.length - served0} طلبًا${feedOther.length ? ` · ومسارٌ آخر ${feedOther.length}: ${feedOther[0]}` : ""}`);
ok(Boolean(found), "زرُّ «تحديث» البارز ظهر", found ? found.button.label : (failure || (nulls >= 12 ? "انقطع CDP" : "لم يظهر في 15 دقيقة")));
await shot(cdp, "update-button");
// الملفُّ لا السجلّ: مُحي قبل الإطلاق (‏freshCache)، فوجودُه مكتوبًا بعد t0 هو التنزيل.
const pkg = cached().filter(f => f.endsWith(".exe")).map(f => ({ f, m: statSync(f).mtimeMs }));
ok(pkg.some(p => p.m >= t0), "المثبِّتُ نُزِّل في هذه التشغيلة (ملفٌّ بمعرّفنا كُتب بعد الإطلاق)",
  `${pkg.map(p => `${basename(p.f)} ${p.m >= t0 ? "جديد" : "قديم"}`).join("، ") || "لا ملف"} · ${states(ud).join(" ⇢ ")}`);
if (!found) { cdp.close(); bail("لا زرَّ تحديث: لا يُكمَل", 1); }
// ‏RTL: أزرارُ النافذة يسارًا، والزرُّ بينها وبين مركز الأوامر — مرآةُ موضعه في VS Code.
if (found.ctlX !== null && found.searchX !== null)
  ok(found.ctlX < found.button.x && found.button.x < found.searchX, "الزرُّ بين أزرار النافذة (يسارًا) ومركز الأوامر (RTL)",
    `أزرارُ النافذة ${Math.round(found.ctlX)} · الزرّ ${Math.round(found.button.x)} · مركزُ الأوامر ${Math.round(found.searchX)}`);
else gap("موضعُ الزرّ في RTL", `لا ${found.ctlX === null ? "أزرارَ نافذةٍ مرسومة" : "مركزَ أوامر"} في شريط العنوان`);

keepLogs(); // ذراعُ التحديث أطولُها: سجلُّها حتّى البروز يُحفظ قبل النقر، لا في cleanup وحدها
// ‏Downloaded يُثبِّت عند النقر (‏update.install) ولا يعيد التشغيل، ثمّ يصير Ready فيبرز الزرُّ ثانيةً: يُنقر حتّى تُغلَق النسخة.
step("النقر، ثمّ إعادةُ التشغيل والتثبيت");
const sessionsBefore = sessions(ud);
const tClick = Date.now(); // قبل أوّل نقرة: على x64 قد تُقلع النسخةُ المحدَّثة في العشرين ثانيةً التي تليها
for (let n = 0; n < 4; n++) {
  const st = await findButton(cdp);
  if (!st?.button) break;
  await click(cdp, st.button.x, st.button.y);
  console.log(`  نُقر «${st.button.label}» (${n + 1})`);
  await sleep(20_000);
}
cdp.close();
// لقطةٌ مبكّرة: نسخةٌ قديمةٌ ما زالت تخرج، أم عمليّةٌ لا تخرج أبدًا (تُقارَن بالتي بعد مهلة الرقم).
await sleep(30_000);
snapshotOwn("processes-30s-after-click.txt", "ما بقي بعد 30 ث من النقر");
let after = null;
for (let i = 0; i < 72 && after !== EXPECT; i++) { await sleep(5000); try { after = readProduct().version; } catch { /* في منتصف التثبيت */ } }
ok(after === EXPECT, "product.json صار بالرقم المنتظَر", `${after}`);
if (after !== EXPECT) snapshotOwn("processes-after-wait.txt", "ما بقي بعد مهلة الرقم");
// الإقلاعُ: جلسةُ سجلٍّ جديدةٌ في مجلّد المستخدم نفسه (المحدِّثُ يعيد التشغيل بوسائط الأولى) فيها main.log،
// ونسخةٌ من مجلّد التثبيت باقيةٌ 15 ث — لا عمليّةٌ عالقةٌ وحدها.
let fresh = [], first = [];
for (let i = 0; i < 24 && !(fresh.length && first.length); i++) {
  await sleep(5000);
  fresh = sessions(ud).filter(s => !sessionsBefore.includes(s) && existsSync(join(ud, "logs", s, "main.log")));
  first = appProcesses(tClick);
}
ok(fresh.length > 0, "جلسةُ سجلٍّ جديدةٌ بعد النقر (أقلعت النسخةُ المحدَّثة)", fresh.join("، ") || `الجلسات: ${sessions(ud).join("، ")}`);
await sleep(15_000);
const still = appProcesses(tClick).filter(p => first.includes(p));
ok(first.length > 0 && still.length > 0, "النسخةُ من مجلّد التثبيت بقيت حيّةً 15 ث", `${first.length} عمليّة ثمّ ${still.length} منها`);

cleanup();
summary();
process.exit(failed ? 1 : 0);
