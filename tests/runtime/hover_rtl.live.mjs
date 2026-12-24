// L3 حيّ ‏[RTL-18]: التلميحُ عند الفأرة فوق كلمةٍ في سطرٍ يمينيّ، وغيابُه في الفراغ بعد السطر.
//
// كان المحرّرُ يحسب المسافةَ من الفأرة إلى النصّ من اليسار مهما كان اتّجاهُ السطر: فالكلمةُ في سطرٍ يمينيٍّ قصير «فراغٌ بعيد»
// لا تلميحَ له، وقربَ الحافّة اليسرى يظهر تلميحُ آخر كلمة. والتلميحُ من لوحة المفاتيح سليم، فلا يكشفه غيرُ الفأرة.
// الحالاتُ والقياسُ في hover_rtl_cases.mjs.
//
// الاستعمال: node tests/runtime/hover_rtl.live.mjs [--keep] [--port N] [--exe D:/…/Mihrab.exe]
// خرج 0 = نجح · 1 = تأكيدٌ فشل · 2 = خطأٌ تشغيليّ.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { CDP, sleep, bringToFront, portArgOrExit, assertPortFree, flagOrExit } from "./harness.mjs";
import { ARMS, SETTINGS, measure, openArm } from "./hover_rtl_cases.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
const ARGV = process.argv.slice(2);
const EXE = flagOrExit(ARGV, "--exe", join(ROOT, ".upstream", "VSCode-win32-x64", "Mihrab.exe"), "D:/…/Mihrab.exe");
const PORT = portArgOrExit(ARGV, 9350);
const KEEP = ARGV.includes("--keep");

let failed = 0, passed = 0;
const ok = (cond, name) => { if (cond) passed++; else failed++; console.log(`  ${cond ? "✅" : "❌"} ${name}`); };

if (!existsSync(EXE)) { console.error(`❌ لا حزمة مشحونة: ${EXE}`); process.exit(2); }

function cleanEnv() {
  const env = { ...process.env };
  delete env.ELECTRON_RUN_AS_NODE;
  for (const k of Object.keys(env)) if (k.startsWith("VSCODE_")) delete env[k];
  return env;
}

/** يُنهي شجرةَ العمليّة كلَّها وينتظر خروجَها [TST-09]. */
async function killTree(proc) {
  if (proc.exitCode !== null) return;
  const gone = new Promise((res) => proc.once("exit", res));
  if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
  else try { proc.kill(); } catch { /* */ }
  await Promise.race([gone, sleep(10000)]);
}

async function attach(timeoutMs = 120000) {
  const t0 = Date.now();
  for (;;) {
    try { return await CDP.attach(PORT); } catch (e) {
      if (Date.now() - t0 > timeoutMs) throw new Error(`تعذّر الاتّصال بـCDP: ${e.message}`);
      await sleep(1500);
    }
  }
}

(async () => {
  console.log(`▶ الحزمة: ${EXE}`);
  let bundle = "";
  try { bundle = readFileSync(join(dirname(EXE), "resources", "app", "out", "vs", "workbench", "workbench.desktop.main.js"), "utf8"); } catch { /* */ }
  console.log(`▶ الرقعة 047 ${!bundle ? "لا تُعرف (لا حزمةَ منضدةٍ تُقرأ)" : bundle.includes(".getHorizontalDistanceToText(") ? "في الحزمة" : "ليست في الحزمة: الفشلُ في السطر اليمينيّ متوقَّع"}`);
  const tmp = mkdtempSync(join(tmpdir(), "mihrab-hover-"));
  const wipe = () => rmSync(tmp, { recursive: true, force: true, maxRetries: 10, retryDelay: 500 });
  await assertPortFree(PORT, wipe);
  const userData = join(tmp, "user-data"), ws = join(tmp, "ws");
  mkdirSync(join(userData, "User"), { recursive: true });
  mkdirSync(ws);
  for (const arm of ARMS) writeFileSync(join(ws, arm.file), arm.text, "utf8");
  writeFileSync(join(userData, "User", "settings.json"), JSON.stringify(SETTINGS, null, 2), "utf8");
  const proc = spawn(EXE, [`--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", `--user-data-dir=${userData}`,
    `--extensions-dir=${join(tmp, "extensions")}`,
    "--skip-release-notes", "--disable-updates", "--disable-workspace-trust", "--new-window", ws],
  { detached: false, stdio: "ignore", env: cleanEnv() });
  let cdp = null;
  try {
    cdp = await attach();
    await bringToFront(cdp);
    await cdp.cmd("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
    for (const arm of ARMS) {
      if (!await openArm(cdp, arm)) throw new Error(`لم يُفتح ${arm.file} من المستكشف`);
      const m = await measure(cdp, arm).catch(e => { throw new Error(`${arm.file}: ${e.message}`); });
      ok(m.dir === arm.dir, `${arm.name}: اتّجاهُه من الإعدادات`);
      if (m.dir !== arm.dir) continue;
      ok(m.word, `${arm.name}: التلميحُ يظهر فوق الكلمة`);
      ok(m.edge, `${arm.name}: ويظهر حتّى نهاية النصّ`);
      ok(!m.past, `${arm.name}: لا تلميحَ بعد نهاية النصّ بقليل`);
      ok(!m.blank, `${arm.name}: لا تلميحَ في الفراغ البعيد بعد السطر`);
    }
  } finally {
    try { cdp?.close(); } catch { /* */ }
    await killTree(proc);
    if (KEEP) console.log(`▶ أُبقيت المساحة: ${tmp}`);
    else try { wipe(); } catch (e) { console.log(`▶ تعذّر حذفُ ${tmp}: ${e.code || e.message}`); }
  }
  console.log(`\n${passed} نجح · ${failed} فشل`);
  process.exit(failed ? 1 : 0);
})().catch(e => { console.error(`❌ خطأٌ تشغيليّ: ${e.message}`); process.exit(2); });
