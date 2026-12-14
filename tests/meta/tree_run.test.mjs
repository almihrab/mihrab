// ‏[TST-09] الوسيطُ يقتل شجرةَ الحارس كلَّها عند المهلة، ويُمرّر غيرَها كما هو، ويقول اليتيم.
//   node --test tests/meta/tree_run.test.mjs
//
// البرهانُ برقم العمليّة لا بالتوقيت (مراجعةُ الاختبارات): الحفيدُ يكتب رقمَه أوّلَ ما يبدأ (شاهدٌ أنّه بدأ)،
// ثمّ يُسأل النظامُ عنه بعد خروج الوسيط. وشاهدٌ مقابل: الطريقةُ القديمة (‏spawnSync بمهلته) تتركه حيًّا.
import test from "node:test";
import assert from "node:assert";
import { spawnSync } from "node:child_process";
import { mkdtempSync, writeFileSync, readFileSync, existsSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { killPlan, readTreeRun, spawnOpts, MARK } from "./tree_run.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const RUN = join(HERE, "tree_run.mjs");
const dir = mkdtempSync(join(tmpdir(), "mihrab-tst09-"));
const FIX = join(dir, "fixture.mjs");
// ‏hold: حفيدٌ يرث الأنابيب · ‏ignore: حفيدٌ بلا أنابيب · ‏orphan: حفيدٌ منفصلٌ يرثها والأبُ يخرج فورًا · ‏sleep: الحفيد.
writeFileSync(FIX, `
import { spawn } from "node:child_process";
import { writeFileSync } from "node:fs";
const [mode, pidFile] = process.argv.slice(2);
if (mode === "sleep") { writeFileSync(pidFile, String(process.pid)); setTimeout(() => {}, 120000); }
else {
  writeFileSync(pidFile + ".parent", String(process.pid));
  const opts = mode === "ignore" ? { stdio: "ignore" } : mode === "orphan" ? { stdio: "inherit", detached: true } : { stdio: "inherit" };
  const c = spawn(process.execPath, [process.argv[1], "sleep", pidFile], opts);
  if (mode === "orphan") { c.unref(); setTimeout(() => process.exit(0), 300); } else setTimeout(() => {}, 120000);
}
`);
const q = (s) => `"${s}"`;
const cmdOf = (mode, pidFile) => `${q(process.execPath)} ${q(FIX)} ${mode} ${q(pidFile)}`;
// بلا أنابيب: الأبُ والحفيدُ مخرجُهما ملفّ (‏> و‏2>&1 في cmd وsh) — فلا يحمل الأنابيبَ إلّا الغلاف، وقتلُه وحده يُغلقها:
// الحالةُ الصامتة (يقول الوسيطُ «مهلة» والشجرةُ حيّة) — مراجعةُ الاختبارات.
const quietOf = (pidFile) => `${cmdOf("ignore", pidFile)} > ${q(pidFile + ".out")} 2>&1`;
const alive = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === "EPERM"; } };
const sleep = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
const waitFor = (fn, ms) => { const end = Date.now() + ms; while (Date.now() < end) { if (fn()) return true; sleep(100); } return fn(); };
const pidIn = (f) => (existsSync(f) ? Number(readFileSync(f, "utf8")) : 0);
const kill = (...pids) => { for (const pid of pids) if (pid && alive(pid)) { try { process.kill(pid, "SIGKILL"); } catch {} } };
// المهلةُ تتّسع لتشغيل غلافٍ ثمّ node ثمّ node على مشغّلٍ محمَّل (‏Defender) — ثمانُ ثوانٍ لا ثلاث (مراجعةُ الاختبارات).
const SLOW = 8;
const runVia = (secs, cmd, env = {}) => spawnSync(process.execPath, [RUN, String(secs), cmd],
  { encoding: "utf8", maxBuffer: 64 * 1024 * 1024, timeout: 120_000, env: { ...process.env, ...env } });

test.after(() => rmSync(dir, { recursive: true, force: true }));

test("[TST-09] خطّةُ القتل: ويندوز ‏taskkill بالشجرة والقوّة، وغيرُه المجموعةُ كلُّها بإشارةٍ لا تُصَدّ", () => {
  assert.deepStrictEqual(killPlan("win32", 4242), { cmd: "taskkill", args: ["/F", "/T", "/PID", "4242"] }, "ويندوز لا يقتل الشجرة");
  for (const p of ["linux", "darwin"]) assert.deepStrictEqual(killPlan(p, 4242), { group: -4242, signal: "SIGKILL" }, `${p} لا يقتل المجموعة`);
  // والمجموعةُ تُنشأ للأمر على غير ويندوز (‏detached)، وإلّا قتلت الإشارةُ مجموعةَ الوسيط نفسِه أو لا شيء.
  assert.strictEqual(spawnOpts("linux").detached, true, "لينكس بلا مجموعةٍ خاصّة");
  assert.strictEqual(spawnOpts("win32").detached, false, "ويندوز بنافذةٍ منفصلة");
  assert.deepStrictEqual([spawnOpts("linux").shell, spawnOpts("linux").stdio], [true, ["ignore", "pipe", "pipe"]], "الأنابيبُ أو الغلافُ تغيّرت");
});

test("[TST-09] ما يقوله الوسيط: سطرٌ كاملٌ بعلامته، آخرُه — لا كلمةٌ في مخرجات الحارس", () => {
  assert.strictEqual(readTreeRun(`x\n${MARK} timeout بعد 3 ثانية\n`), "timeout");
  assert.strictEqual(readTreeRun(`${MARK} orphan خرج الغلاف\r\n`), "orphan");
  assert.strictEqual(readTreeRun("timeout\norphan\n"), null, "كلمةٌ بلا علامة قُرئت");
  assert.strictEqual(readTreeRun(`قال الحارس: ${MARK} timeout\n`), null, "العلامةُ في وسط سطرٍ قُرئت");
  assert.strictEqual(readTreeRun(`${MARK} other\n`), null, "كلمةٌ مجهولةٌ بعد العلامة قُرئت");
  assert.strictEqual(readTreeRun(undefined), null);
});

test("[TST-09] المهلةُ تقتل الشجرةَ لا الغلافَ وحده — بلا أنابيبَ (الحالةُ الصامتة) ومعها، والطريقةُ القديمةُ تتركها حيّة", () => {
  // بلا أنابيب: الوسيطُ يقول «مهلة» في الحالين، فالبرهانُ رقمُ العمليّة وحده.
  const f = join(dir, "quiet.pid");
  const r = runVia(SLOW, quietOf(f));
  const pid = pidIn(f), parent = pidIn(f + ".parent");
  try {
    assert.ok(pid > 0 && parent > 0, "الحفيدُ أو أبوه لم يبدأ — الاختبارُ لا يقيس شيئًا: " + r.stderr);
    // الموتُ أوّلًا: على ويندوز يرث الأبناءُ مقابضَ الأنابيب ولو حُوِّل مخرجُهم، فقتلُ الغلاف وحده يُقال «يتيمًا» —
    // والعيبُ نفسُه (الشجرةُ حيّة) يُسمّى قبل ما يقوله الوسيط.
    assert.ok(waitFor(() => !alive(pid) && !alive(parent), 10_000), `الحفيدُ ${pid} أو أبوه ${parent} حيٌّ بعد المهلة — قُتل الغلافُ وحده`);
    assert.strictEqual(readTreeRun(r.stderr), "timeout", "الوسيطُ لم يقل المهلة: " + r.stderr);
  } finally { kill(pid, parent); }
  // ومع الأنابيب: من يحملها يُقتل كذلك، فتُغلق ويُقال «مهلة» لا «يتيم».
  const h = join(dir, "hold.pid");
  const rh = runVia(SLOW, cmdOf("hold", h));
  const hp = pidIn(h), hpp = pidIn(h + ".parent");
  try {
    assert.ok(hp > 0, "الحفيدُ لم يبدأ — الاختبارُ لا يقيس شيئًا: " + rh.stderr);
    assert.strictEqual(readTreeRun(rh.stderr), "timeout", "الوسيطُ لم يقل المهلة: " + rh.stderr);
    assert.ok(waitFor(() => !alive(hp) && !alive(hpp), 10_000), `الحفيدُ ${hp} حيٌّ بعد المهلة — قُتل الغلافُ وحده`);
  } finally { kill(hp, hpp); }
  // الشاهدُ المقابل: ‏spawnSync بمهلته (ما كان runGuard يفعله) يقتل الغلاف ويبقى الحفيد.
  const g = join(dir, "old.pid");
  spawnSync(cmdOf("ignore", g), { shell: true, timeout: SLOW * 1000, encoding: "utf8" });
  const old = pidIn(g), oldp = pidIn(g + ".parent");
  try {
    assert.ok(old > 0, "الحفيدُ لم يبدأ في الطريقة القديمة");
    assert.ok(alive(old), "الطريقةُ القديمةُ قتلت الحفيدَ أيضًا — الشاهدُ لا يشهد");
  } finally { kill(old, oldp); }
});

test("[TST-09] غيرُ المهلة يمرّ كما هو: رمزُ الخروج، والعربيّةُ بايتًا بايتًا، ومخرجاتٌ فوق الميغابايت", () => {
  const code = runVia(30, `${q(process.execPath)} -e "process.stdout.write('مرحبا'); process.exit(3)"`);
  assert.deepStrictEqual([code.status, code.stdout, readTreeRun(code.stderr)], [3, "مرحبا", null], "رمزُ الخروج أو المخرجاتُ تغيّرت");
  const big = runVia(30, `${q(process.execPath)} -e "process.stdout.write('ب'.repeat(1500000))"`);
  assert.strictEqual(big.status, 0, "مخرجاتٌ كبيرةٌ أسقطته: " + (big.error && big.error.code));
  assert.strictEqual(big.stdout, "ب".repeat(1500000), "المخرجاتُ الكبيرةُ لم تمرّ كاملة");
});

test("[TST-09] خرج الغلافُ وبقي من يحمل أنابيبَه: يُقال يتيمًا بعد المهلة القصيرة، ولا يُعلِّق", () => {
  const f = join(dir, "orphan.pid");
  const t0 = Date.now();
  const r = runVia(60, cmdOf("orphan", f), { MIHRAB_TREE_RUN_GRACE_MS: "1500" });
  waitFor(() => pidIn(f) > 0, 10_000);
  const pid = pidIn(f);
  try {
    assert.ok(pid > 0, "الحفيدُ لم يبدأ");
    // والحفيدُ حيٌّ بعدُ: اليتيمُ يُقال لا يُقتل (منفصلٌ — ‏setsid على لينكس — يفلت من المجموعة): حدٌّ مذكور.
    assert.ok(alive(pid), "اليتيمُ مات — الاختبارُ لا يشهد على حدّه");
    assert.strictEqual(readTreeRun(r.stderr), "orphan", "اليتيمُ لم يُقَل: " + r.stderr);
    assert.ok(Date.now() - t0 < 30_000, "انتظر المهلةَ الكبيرة لا القصيرة");
    assert.notStrictEqual(r.status, 0, "يتيمٌ بنجاح");
  } finally { kill(pid); }
});
