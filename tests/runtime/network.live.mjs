// مِجَسُّ الشبكة الحيّ [NET-PROBE]: يُطلق حزمةَ محراب المبنيّة بملفّ تعريفٍ جديد، ويقارن ما تتّصل به بما في network.json.
// على حزمةٍ مبنيّةٍ لويندوز: يدويًّا، وفي CI على بناء ويندوز x64 بسيناريوهَي default وoff (‏build-matrix.yml).
//
// السيناريوهات (‏tests/runtime/net/verdict.mjs):
//   default          كما يُشحن ⇐ أصولُ automatic وحدها، والشاهدُ json-schemas يُرى من أصلٍ لا يملكه غيرُه من المسموح فيه.
//   off              كلُّ اتّصالٍ يقع بلا طلبٍ مطفأٌ بإعداده ⇐ لا اتّصالَ إطلاقًا. هذا اختبارُ «اختيارُ المستخدم يغلب».
//   on_request:<id>  شُغِّلت ميزةٌ واحدة (‏ON_REQUEST_PROBED: معلوماتُ حزم npm، وتنزيلُ الأنواع) ⇐ يُرى أصلُها، ولا يُقبل
//                    غيرُ أصولها وأصولِ automatic.
//   solo:<id>        المفاتيحُ كلُّها مطفأةٌ إلّا مفتاحَ اتّصالٍ واحد ⇐ يُرى أصلُه وحدَه: مفتاحُه يتحكّم فيه والبقيّةُ مطفأة
//                    (ومعه off في التشغيلة نفسِها دائمًا).
// وdefault يُشغَّل في كلّ تشغيلة: هو شاهدُ القياس، وما سواه لا يُقرأ إلّا بعده سليمًا.
// في كلٍّ منها يُثبَّت مِجَسٌّ (امتدادٌ عاديٌّ من tests/runtime/net/probe) يفتح schema.json وindex.js وpackage.json في
// مشروعٍ زائل، ويطلب إكمالًا ومرورًا. لا نقرَ على الشاشة.
//
// القياس: كلُّ اتّصالٍ يمرّ بوكيلٍ يسجّل وجهتَه (Chromium بـ‎--proxy-server‎، ومضيفُ الامتدادات بـhttp.proxy، وأبناؤه
// كـnpm بـHTTPS_PROXY)، ومراقبُ شجرة العمليّات (‏net/tcpwatch.ps1) يُحمِّر كلَّ اتّصالِ TCP رآه في عيّناته ولم يمرّ
// بالوكيل. وما يقول إنّ القياسَ نفسَه سليم يُفحص قبل الحكم: المِجَسّ أكمل، والإعداداتُ طُبِّقت ومفاتيحُها مسجَّلة، والشاهدُ
// (‏net/verdict.mjs: CANARY_HOST) مرّ بالوكيل، والمراقبُ رأى.
// ملفُّ التعريف والبيتُ وAPPDATA معزولةٌ في مجلّدٍ مؤقّت، فلا يكتب npm ولا tsserver في جهازك؛ ويُمحى بعد تشغيلةٍ خضراء،
// ويبقى للتحقيق إن فشل شيء أو مع --keep.
//
// الاستعمال (ويندوز وحده الآن؛ دقيقتان تقريبًا لكلّ سيناريو):
//   node tests/runtime/network.live.mjs [--exe D:/…/Mihrab.exe] [--only default,off] [--wait 20] [--keep]
//   ‏--exe افتراضُه حزمةُ .upstream/VSCode-win32-x64، و--wait ثوانٍ بين الملفّات التي يفتحها المِجَسّ، و--only أسماءٌ
//   بفاصلة (و«on_request» أو «solo» وحدَها تعني كلَّ سيناريوهاتها؛ وdefault يُضاف دائمًا، وoff مع أيّ solo).
// المجلّدُ المؤقّت تحت tmpdir()، فإن ضاق قرصُه فاضبط TEMP قبله (‏TEMP=D:/tmp node …).
// خرج 0 = كلُّ سيناريو نجح · 1 = حكمٌ فشل (أصلٌ غيرُ مسموح، أو اتّصالٌ تجاوز الوكيل، أو ميزةٌ شُغِّلت ولم يُرَ أصلُها — ولو اختلّ القياسُ معه أو في سيناريو آخر) · 2 = لم يُقَس (حزمةٌ غائبة، مِجَسٌّ لم يكمل،
// قياسٌ أعمى، شاهدٌ غائب، نظامٌ غيرُ مدعوم) ولا حكمَ فاشل.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { flagValue } from "./ports.mjs";
import { startProxy } from "./net/proxy.mjs";
import { canaryProblems, CANARY_HOST, dependsOnDefault, offCoverage, parseTcp, scenarios, selectScenarios, settingsProblems,
         MAX_CYCLE_MS, STORAGE_SEED, switchProofs, verdict, watcherProblems } from "./net/verdict.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const argv = process.argv.slice(2);
// قبل المجلّد المؤقّت يُخرج die مباشرةً (لا شيءَ يُمحى)؛ وبعده يُرمى OpError فيمرّ بالتنظيف ويخرج بـ2.
class OpError extends Error {}
// في GitHub Actions: كلُّ ❌ (حكمًا أو خطأً تشغيليًّا) تعليقُ ‎::error‎ وكلُّ ⛔ في سيناريو ‎::warning‎ يُرى في صفحة التشغيلة، لا في سجلٍّ طويلٍ وحدَه.
const GHA = !!process.env.GITHUB_ACTIONS;
const ghaData = (s) => String(s).replace(/%/g, "%25").replace(/\r/g, "%0D").replace(/\n/g, "%0A");
const ghaProp = (s) => ghaData(s).replace(/:/g, "%3A").replace(/,/g, "%2C");
const annotate = (kind, sc, msg) => { if (GHA) console.log(`::${kind} title=${ghaProp(`مِجَسُّ الشبكة — ${sc}`)}::${ghaData(msg)}`); };

const die = (msg) => { console.error(`❌ ${msg}`); annotate("error", "تشغيل", msg); process.exit(2); };
const flag = (name, fallback, example) => { const r = flagValue(argv, name, fallback, example); if (r.error) die(r.error); return r.value; };

if (process.platform !== "win32") die("المِجَسّ على ويندوز وحده الآن: مراقبُ الاتّصالات (‏net/tcpwatch.ps1) لا نظيرَ له بعدُ على ماك ولينكس");
const EXE = flag("--exe", join(ROOT, ".upstream", "VSCode-win32-x64", "Mihrab.exe"), "D:/…/Mihrab.exe");
const ONLY = flag("--only", "", "default,off");
const WAIT = Number(flag("--wait", "20", "20"));
const KEEP = argv.includes("--keep");
if (!existsSync(EXE)) die(`الحزمةُ غيرُ موجودة: ${EXE}\n   مرِّر حزمةً مبنيّة: --exe D:/…/Mihrab.exe`);
if (!Number.isFinite(WAIT) || WAIT < 5) die(`--wait ثوانٍ بين الملفّات، 5 فأكثر (مثال: --wait 20)`);
const APP_DIR = dirname(EXE);
// سطرُ أوامر الامتدادات بلا cmd: ما يفعله bin/<اسم>.cmd نفسُه (‏ELECTRON_RUN_AS_NODE وcli.js). و‎cmd /c‎ يُفسد سطرًا فيه
// أكثرُ من علامتَي اقتباس حين يكون في المسارات فراغ.
const CLI_JS = join(APP_DIR, "resources", "app", "out", "cli.js");
if (!existsSync(CLI_JS)) die(`لا ‎cli.js‎ في ${CLI_JS} يثبّت المِجَسّ — هل يشير --exe إلى حزمةٍ مغلَّفة؟`);

const PY = process.platform === "win32" ? "python" : "python3";
const py = (args) => {
  const r = spawnSync(PY, args, { cwd: ROOT, encoding: "utf8", env: { ...process.env, PYTHONIOENCODING: "utf-8" } });
  if (r.error) throw new OpError(r.error.code === "ENOENT" ? `${PY} غير موجود في PATH` : `${PY}: ${r.error.message}`);
  if (r.status !== 0) throw new OpError(`${PY} ${args.join(" ")}:\n${r.stderr}`);
  return r.stdout;
};
let NET, ALL;
try { NET = JSON.parse(py(["tests/runtime/net/helpers.py", "network"])); ALL = scenarios(NET, "win"); }
catch (e) { die(e.message); }
const SEL = selectScenarios(ALL, ONLY);
if (SEL.error) die(`--only: ${SEL.error}`);
const RUN = SEL.run;

// بيئةٌ نظيفة: لا ELECTRON_RUN_AS_NODE موروث (يجعل Mihrab.exe ‏Node)، ولا VSCODE_* من محرّرٍ يُشغِّل هذا، ولا وكيلٌ
// موروث (‏NO_PROXY=* يُخرج npm إلى الشبكة مباشرةً) — بأيّ حالةِ أحرف.
function cleanEnv(extra) {
  const env = { ...process.env };
  for (const k of Object.keys(env))
    if (/^(ELECTRON_|VSCODE_|NODE_OPTIONS$|npm_)/i.test(k) || /^(https?|all|no)_proxy$/i.test(k)) delete env[k];
  return { ...env, ...extra };
}

function makeProject(dir) {
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, "schema.json"), JSON.stringify({ $schema: "https://json.schemastore.org/prettierrc", semi: false }, null, 2));
  writeFileSync(join(dir, "index.js"), 'import express from "express";\nexpress();\n');
  writeFileSync(join(dir, "package.json"), JSON.stringify({ name: "probe", version: "1.0.0", dependencies: { expr: "", lodash: "^4.0.0" } }, null, 2));
}

const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const killTree = (pid) => pid && spawnSync("taskkill", ["/T", "/F", "/PID", String(pid)], { stdio: "ignore" });
const readOr = (p) => (existsSync(p) ? readFileSync(p, "utf8") : "");
// تخزينُ التطبيق (‏User/globalStorage/state.vscdb، جدولُ ItemTable كما ينشئه storage.ts) مزروعًا بـSTORAGE_SEED.
// ‏node:sqlite بلا علَمٍ من Node 22.13؛ وتحذيرُه «experimental» يُسكَت وحدَه، فلا يقع وسطَ مخرج السيناريو كأنّه عطب.
const emitWarning = process.emitWarning;
process.emitWarning = (w, ...rest) => (/SQLite/.test(String((w && w.message) || w)) ? undefined : emitWarning.call(process, w, ...rest));
async function seedStorage(dataDir) {
  let DatabaseSync;
  try { ({ DatabaseSync } = await import("node:sqlite")); }
  catch (e) { throw new OpError(`node:sqlite غيرُ متاح (${process.version}؛ يلزم Node 22.13 فأحدث): لا يُزرع تخزينُ التطبيق — ${e.message}`); }
  const dir = join(dataDir, "User", "globalStorage");
  mkdirSync(dir, { recursive: true });
  const db = new DatabaseSync(join(dir, "state.vscdb"));
  try {
    db.exec("CREATE TABLE IF NOT EXISTS ItemTable (key TEXT UNIQUE ON CONFLICT REPLACE, value BLOB)");
    const put = db.prepare("INSERT INTO ItemTable (key, value) VALUES (?, ?)");
    for (const [k, v] of Object.entries(STORAGE_SEED)) put.run(k, v);
  } finally { db.close(); }
}
async function waitFor(pred, ms) { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (pred()) return true; await sleep(500); } return pred(); }

const WORK = mkdtempSync(join(tmpdir(), "mihrab-net-"));
const VSIX = join(WORK, "net-probe.vsix");
// ما يجري الآن، كي يُغلَق إن انفجر شيءٌ خارج المسار (‏uncaughtException).
const LIVE = { app: null, watch: null, stop: "" };
process.on("uncaughtException", (e) => {
  console.error(`\n❌ خطأٌ تشغيليّ غيرُ متوقَّع: ${(e && e.stack) || e}`);
  annotate("error", "تشغيل", `خطأٌ تشغيليّ غيرُ متوقَّع: ${(e && e.message) || e}`);
  killTree(LIVE.app && LIVE.app.pid);
  if (LIVE.stop) try { writeFileSync(LIVE.stop, ""); } catch { /* */ }
  console.error(`   بقي ${WORK} للتحقيق`);
  process.exit(2);
});

async function runScenario(sc) {
  const dir = join(WORK, sc.name.replace(/[^\w-]/g, "_")); // ‏«:» لا يُقبل في اسم مجلّدٍ على ويندوز
  const dataDir = join(dir, "data"); // متغيّرٌ لا خاصّيّة: حارسُ TST-01 يتتبّع الإسنادَ إلى tmpdir()
  const prof = { data: dataDir, ext: join(dir, "ext"), home: join(dir, "home"), roaming: join(dir, "roaming"), local: join(dir, "local") };
  for (const d of Object.values(prof)) mkdirSync(d, { recursive: true });
  const ws = join(dir, "project");
  makeProject(ws);
  const probeOut = join(dir, "probe.log"), tcpOut = join(dir, "tcp.tsv"), stop = join(dir, "stop");
  const proxy = await startProxy();
  const proxyUrl = `http://127.0.0.1:${proxy.port}`;
  const iso = { USERPROFILE: prof.home, HOME: prof.home, APPDATA: prof.roaming, LOCALAPPDATA: prof.local,
                HTTP_PROXY: proxyUrl, HTTPS_PROXY: proxyUrl, npm_config_cache: join(prof.local, "npm-cache") };
  const budget = (WAIT * 2 + 60) * 1000, quiet = 30000;
  let app = null, watch = null, watchExit = null, watchErr = null, appErr = null, ended = false;
  try {
    // التثبيتُ قبل القياس: ما يفعله سطرُ الأوامر لا يُحسب على التطبيق.
    const inst = spawnSync(EXE, [CLI_JS, "--install-extension", VSIX, "--user-data-dir", dataDir, "--extensions-dir", prof.ext],
      { encoding: "utf8", env: cleanEnv({ ...iso, ELECTRON_RUN_AS_NODE: "1" }) });
    if (inst.error || inst.status !== 0)
      throw new OpError(`تثبيتُ المِجَسّ فشل (${sc.name}): ${inst.error ? inst.error.message : `خرج ${inst.status}`}\n${inst.stdout || ""}${inst.stderr || ""}`);
    proxy.events.length = 0;
    mkdirSync(join(dataDir, "User"), { recursive: true });
    if (sc.seed) await seedStorage(dataDir);
    writeFileSync(join(dataDir, "User", "settings.json"), JSON.stringify({ "http.proxy": proxyUrl, ...sc.settings }, null, 2));
    writeFileSync(probeOut, "");
    // المراقبُ قبل التطبيق، وينتظر المُطلِقُ READY: ثواني الإقلاع لا تفوته.
    watch = spawn("powershell", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", join(HERE, "net", "tcpwatch.ps1"),
      "-AppDir", APP_DIR, "-Out", tcpOut, "-StopFile", stop, "-Seconds", String(Math.ceil((budget + quiet) / 1000) + 120)], { stdio: "ignore" });
    // ‏exit يُطلَق مرّةً واحدة: يُسجَّل الانتظارُ الآن، لا بعد أن يكون المراقبُ قد خرج.
    watchExit = new Promise(r => watch.once("exit", r));
    watch.on("error", (e) => { watchErr = e; });
    LIVE.watch = watch; LIVE.stop = stop;
    if (!(await waitFor(() => watchErr || parseTcp(readOr(tcpOut)).ready, 30000)) || watchErr)
      throw new OpError(`المراقبُ لم يبدأ: ${watchErr ? watchErr.message : "لا READY في 30 ثانية"} (‏powershell وnet/tcpwatch.ps1)`);
    app = spawn(EXE, [`--user-data-dir=${dataDir}`, `--extensions-dir=${prof.ext}`, `--proxy-server=${proxyUrl}`,
      "--disable-workspace-trust", "--new-window", ws],
      { stdio: "ignore", env: cleanEnv({ ...iso, PROBE_OUT: probeOut, PROBE_WAIT: String(WAIT), PROBE_KEYS: Object.keys(sc.settings).join(","), PROBE_CANARY: CANARY_HOST }) });
    app.on("error", (e) => { appErr = e; });
    LIVE.app = app;
    console.log(`  … ينتظر المِجَسّ (حتّى ${Math.round((budget + quiet) / 60000)} د تقريبًا)`);
    // ينتهي المِجَسّ بـPROBE-END، ثمّ هدوءٌ يرى ما يتأخّر (فحصُ التحديثات بعد الإقلاع، تنزيلُ الأنواع).
    ended = await waitFor(() => appErr || readOr(probeOut).includes("PROBE-END"), budget) && !appErr;
    if (appErr) throw new OpError(`التطبيقُ لم يُطلَق: ${appErr.message}`);
    await sleep(quiet);
  } finally {
    killTree(app && app.pid);
    writeFileSync(stop, "");
    if (watchExit) await Promise.race([watchExit, sleep(60000)]);
    if (watch && watch.exitCode === null) killTree(watch.pid);
    LIVE.app = null; LIVE.watch = null; LIVE.stop = "";
    await proxy.close();
    writeFileSync(join(dir, "proxy.json"), JSON.stringify(proxy.events, null, 1));
  }
  const probeLog = readOr(probeOut);
  const tcp = parseTcp(readOr(tcpOut));
  // سلامةُ القياس أوّلًا: ما لم يُقَس لا يُحكم عليه. ويُطبع الحكمُ معها مع ذلك، فتسرُّبٌ حقيقيٌّ لا يختفي خلف خطأٍ تشغيليّ.
  const errLine = (probeLog.match(/^\S+\tERR (.*)$/m) || [])[1];
  const v = verdict({ net: NET, platform: "win", scenario: sc, proxied: proxy.events, tcp, proxyPort: proxy.port });
  const op = [
    ...(!ended ? ["المِجَسّ لم يصل PROBE-END في وقته"] : []),
    ...(errLine ? [`المِجَسّ أخطأ: ${errLine.slice(0, 200)}`] : []),
    ...settingsProblems(probeLog, sc.settings),
    ...canaryProblems(proxy.events),
    ...watcherProblems(tcp, app && app.pid, proxy.port, proxy.events.filter(e => ["connect", "http", "canary"].includes(e.kind)).length),
    ...v.op,
  ];
  return { sc, dir, cycleMs: tcp.end ? tcp.end.cycleMaxMs : 0, ...v, op };
}

let passed = 0, failed = 0, unmeasured = 0, defaultOk = null, strictInDefault = new Set();
const results = [];
const limits = new Set();
console.log(`▶ مِجَسّ الشبكة: ${EXE}\n  العمل في ${WORK}`);
if (SEL.added) console.log("ⓘ  أُضيف «default»: هو شاهدُ القياس، وما سواه لا يُقرأ إلّا بعده");
if (SEL.addedOff) console.log("ⓘ  أُضيف «off»: بلا off في التشغيلة نفسِها لا يُنسب ما يعود في «solo:» إلى مفتاحه");
try {
  py(["tests/runtime/net/helpers.py", "vsix", join(HERE, "net", "probe"), VSIX]);
  for (const sc of RUN) {
    console.log(`\n▶ ${sc.name}: ${sc.title}`);
    const r = await runScenario(sc);
    r.op.push(...dependsOnDefault(sc, defaultOk));
    for (const l of r.limits) limits.add(l);
    if (sc.name === "default") { defaultOk = !r.op.length; strictInDefault = r.strictSeen; }
    for (const n of r.notes) console.log(`  ✅ ${n}`);
    // ‏off: «لا اتّصال» أخضرُ إن قِيس وحده؛ وما لم يُقَس لا يُطبع أخضر.
    if (sc.none && !r.fails.length && !r.notes.length) console.log(r.op.length ? "  — لا اتّصال، ولكنّه لا يُقرأ (⛔ أدناه)" : "  ✅ لا اتّصال");
    for (const f of r.fails) { console.log(`  ❌ ${f}`); annotate("error", sc.name, f); }
    for (const o of r.op) { console.log(`  ⛔ ${o}`); annotate("warning", sc.name, o); }
    results.push({ name: sc.name, fails: r.fails, op: r.op, hits: r.hits });
    // فوق الحدّ يقوله سطرُ ⛔ من watcherProblems: لا يُكرَّر.
    if (r.cycleMs <= MAX_CYCLE_MS) console.log(`  ⓘ  أطولُ دورةٍ للمراقب: ${r.cycleMs} م.ث (الحدّ ${MAX_CYCLE_MS})`);
    if (r.op.length || r.fails.length) console.log(`  ⓘ  الأدلّة (‏probe.log وproxy.json وtcp.tsv) في ${r.dir}`);
    // حكمٌ فاشلٌ قاطعٌ ولو اختلّ القياسُ معه: ما رُئي أو تجاوز الوكيلَ أو غاب وقد شُغِّل (1). و2 لما لم يُقَس وحدَه.
    if (r.fails.length) failed++; else if (r.op.length) unmeasured++; else passed++;
  }
  // مفاتيحُ الإيقاف بعد السيناريوهات كلِّها: لا تُطبع إن لم يثبت off سليمًا — تُقرأ كأنّ المفاتيحَ جُرِّبت.
  const alone = switchProofs(results);
  if (alone) {
    const cov = offCoverage(NET, "win", { alone, together: strictInDefault });
    const total = cov.alone.length + cov.together.length + cov.untested.length;
    const soloRan = RUN.some(s => s.name.startsWith("solo:"));
    console.log(`\nⓘ مفاتيحُ الإيقاف — ثبت وحدَه: ${cov.alone.length} من ${total}${soloRan ? "" : " (لم يُشغَّل solo في هذه التشغيلة)"}`);
    for (const a of cov.alone) console.log(`        ${a}`);
    if (cov.alone.length)
      console.log("  ⓘ  لكلٍّ منها ثبت: والبقيّةُ مطفأة، إعادتُه تُعيد أصلَه، وإطفاؤه معها يُسكته. ولم يُقَس: إطفاؤه وحدَه والبقيّةُ على ما تُشحن به.");
    if (cov.together.length) {
      console.log(`  ⓘ  جُرِّبت مع غيرها لا وحدَها (أصلُها رُئي منفردًا في default، وغاب في off) — ${soloRan
        ? "ولم ينجح لها solo (لم يُشغَّل، أو انظر ❌/⛔ أعلاه)" : "‎--only off,solo‎ يجرّبها واحدًا واحدًا (يدويًّا، نحو ربع ساعة)"}:`);
      for (const t of cov.together) console.log(`        ${t}`);
    }
    if (cov.untested.length) {
      console.log("  ⚠️  لم تُجرَّب هذه: لم ينجح لها solo، ولا رُئي اتّصالُها منفردًا في «default»، فغيابُه في off لا يُثبت أنّها توقفه:");
      for (const u of cov.untested) console.log(`        ${u}`);
    }
    if (cov.byUser.length) console.log(`  ⓘ  لا تُطفأ بإعداد (لا تقع بلا جوابٍ أو فعل): ${cov.byUser.join("، ")}`);
  }
  if (limits.size) {
    console.log("\nⓘ حدودُ القياس (أصولٌ مشتركة: يُقبل الأصلُ إن قُبل أحدُ أصحابه، ولا يشهد لأحدهم):");
    for (const l of [...limits].sort()) console.log(`    ${l}`);
  }
} catch (e) {
  // خطأٌ تشغيليّ (2) لا حكمٌ فاشل (1): لم يُقَس هذا السيناريو ولا ما بعده.
  console.error(`\n⛔ خطأٌ تشغيليّ: ${e instanceof OpError ? e.message : (e && e.stack) || e}`);
  annotate("error", "تشغيل", `خطأٌ تشغيليّ: ${(e && e.message) || e}`);
  unmeasured = Math.max(1, RUN.length - passed - failed);
} finally {
  const green = !failed && !unmeasured;
  if (KEEP || !green) console.log(`\n${KEEP ? "(--keep)" : failed ? "(فشل)" : "(لم يُقَس)"} بقي ${WORK} للتحقيق`);
  else try { rmSync(WORK, { recursive: true, force: true, maxRetries: 8, retryDelay: 500 }); }
  catch (e) { console.warn(`⚠️ تعذّر محوُ ${WORK} (${e.code || e.message}) — امحه يدويًّا`); }
}
console.log(`\n─── نجح ${passed} من ${RUN.length} · فشل ${failed} · لم يُقَس ${unmeasured} ───`);
if (GHA && (failed || unmeasured))
  console.log("الأدلّةُ (‏probe.log وproxy.json وtcp.tsv لكلّ سيناريو) في الأثر netprobe-evidence، ومعناها في «عند الفشل» من tests/README.md");
process.exit(failed ? 1 : unmeasured ? 2 : 0);
