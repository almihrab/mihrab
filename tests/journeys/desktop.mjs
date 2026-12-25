// سطحُ المكتب خارج نافذة محراب [UXJ-01]: شاشاتُ المثبّت، ونوافذُ الحفظ، وقوائمُ ماك، وتشغيلُ التطبيق. وجهٌ واحدٌ لثلاثة أنظمة.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, readdirSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { BUSY_REASON, portBusy, sleep } from "./harness.mjs";
import { PORT, until } from "./app.mjs";

const OS = { win32: "win", darwin: "mac", linux: "linux" }[process.platform];
const script = f => fileURLToPath(new URL(`os/${f}`, import.meta.url));
const MAC_TOOL = join(tmpdir(), "mihrab-ux-desktop");

export function run(cmd, args, { timeout = 60000, ok = [0] } = {}) {
  const r = spawnSync(cmd, args.map(String), { encoding: "utf8", timeout, maxBuffer: 1 << 26 });
  const out = `${r.stdout || ""}${r.stderr || ""}`.trim();
  if (r.error || !ok.includes(r.status)) throw new Error(`${cmd} ${args.slice(0, 4).join(" ")} ⇒ ${r.error?.message || r.status}: ${out.slice(-500)}`);
  return out;
}
/** ينهار PowerShell نفسُه أحيانًا على عدّاء arm64 (‏Internal CLR error)، فتسقط الرحلةُ بلا ذنبٍ لمحراب. تُعاد مرّةً أوامرُ القراءة وحدَها، ويُقال
    ذلك في السجلّ: نقرةٌ أو كتابةٌ تُعاد قد تقع مرّتين. */
const READS = ["shot", "windows", "controls", "running"];
export function retryCrash(verb, call, say = console.log) {
  try { return call(); } catch (e) {
    if (!READS.includes(verb) || !/Internal CLR error/.test(e.message)) throw e;
    say(`⚠️  انهار PowerShell في «${verb}»، فأُعيد مرّةً`);
    return call();
  }
}
function ctl(...a) {
  if (OS === "win") return retryCrash(a[0], () => run("pwsh", ["-NoProfile", "-File", script("windows.ps1"), ...a]));
  if (OS === "linux") return run("bash", [script("linux.sh"), ...a]);
  if (!existsSync(MAC_TOOL)) run("swiftc", ["-suppress-warnings", script("mac.swift"), "-o", MAC_TOOL], { timeout: 240000 });
  return run(MAC_TOOL, a);
}

/** رموزُ مفاتيح X للوحة العربيّة 101. */
const ARABIC_KEYS = Object.fromEntries([["ضصثقفغعهخحجد", 24], ["شسيبلاتنمكط", 38], ["ئءؤر", 52], ["ىةوزظ", 57]]
  .flatMap(([row, first]) => [...row].map((c, i) => [c, first + i])).concat([[" ", 65], ["ذ", 49]]));
/** ⇒ رموزُ المفاتيح، أو خطأٌ باسم الحرف الذي لا مفتاحَ مفردًا له. */
export function arabicKeycodes(text) {
  return [...text].map(c => { if (!ARABIC_KEYS[c]) throw new Error(`لا مفتاحَ مفردًا للحرف «${c}»`); return ARABIC_KEYS[c]; });
}

/** عمليّاتُ محراب بمسارها: اسمُ العمليّة على لينكس ليس اسمَ الأمر. وعلى لينكس من الحزمة (‏/usr/share/mihrab) أو من الأرشيف. */
const PROCESS = OS === "mac" ? "\\.app/Contents/MacOS/Mihrab" : "^/[^ ]*/mihrab(-linux-[a-z0-9]+)?/mihrab( |$)";
/** عناصرُ نوافذ ويندوز كما يراها المستخدم. وعلامةُ & في النصّ حرفُ الاختصار، لا تظهر. */
export function parseControls(tsv) {
  return tsv.split(/\r?\n/).map(l => l.split("\t")).filter(p => p.length >= 5)
    .map(([cls, text, x, y, on]) => ({ cls, text: text.replace(/&/g, "").trim(), x, y, on: on === "1" }));
}

const USER_HOME = OS === "win" ? "C:\\Users\\uxuser" : homedir();
/** حيث يُفكّ الأرشيف: مجلّدٌ باسم الملفّ في التنزيلات، كما يقترح «استخراج الكلّ» على ويندوز. وعلى لينكس المجلّدُ الذي في الأرشيف نفسِه [T153]، واسمُه جزءٌ من PROCESS أعلاه. */
export const UNZIPPED = { win: `${USER_HOME}\\Downloads\\Mihrab`, linux: join(homedir(), "Downloads", "mihrab-linux-x64") };

/** ‏[T237] خطُّ طرفيّات الرحلات على لينكس: خطُّ xterm النقطيُّ الافتراضيّ بلا حروفٍ عربيّة، فكانت رسائلُ محراب العربيّة
 * في الصور مربّعاتٍ فارغة (‏#279). ‏DejaVu Sans Mono فيه العربيّة (‏`fc-list :lang=ar:spacing=mono`)، ويُعطى بالوسائط لا
 * بموارد X: ‏`xrdb` لم يُثبت موردًا في جلسة xvfb-run (قيس في حاوية docker ubuntu:24.04، لا على العدّاء). وxterm لا يصل الحروفَ ولا يعكس
 * الاتّجاه، فالصورةُ أسوأُ ما يُرى لا ما تعرضه طرفيّةُ أوبنتو؛ لكنّ الحروفَ تُقرأ. ‏os/linux-session.sh يتحقّق أنّ الخطَّ
 * حاضرٌ، وux-journeys.yml يثبّته (‏fonts-dejavu-core). */
export const XTERM_FONT = ["-fa", "DejaVu Sans Mono", "-fs", "10"];
/** وسائطُ xterm بالخطّ قبل ‎-e‎ (ما بعده أمرٌ لا وسائطُ xterm)، فيبقى أوّلُها كما كتبته الرحلة: ‏`pgrep -f "^xterm -T …"`
 * يجد الطرفيّةَ بعنوانها. وغيرُ xterm كما هو. */
export const xtermArgs = (cmd, args) => {
  if (cmd !== "xterm") return args;
  const e = args.indexOf("-e");
  return e < 0 ? [...args, ...XTERM_FONT] : [...args.slice(0, e), ...XTERM_FONT, ...args.slice(e)];
};

export const desktop = {
  os: OS,
  mod: OS === "mac" ? "cmd" : "ctrl",
  home: USER_HOME,
  ctl,
  /** نافذةُ محراب المفتوحة (‏App)، أو null. */
  app: null,
  shot: file => ctl("shot", file),
  click: (x, y) => ctl("click", x, y),
  key: (mod, key) => ctl("key", mod, OS === "linux" ? { escape: "Escape", enter: "Return", f4: "F4" }[key] ?? key : key),
  windows: () => ctl("windows").split(/\r?\n/).map(w => w.trim()).filter(Boolean),
  /** كم نافذةَ حفظٍ أو فتحٍ أصليّةٍ ظاهرة؟ على ماك لا عنوانَ لها، فتُعَدّ نوافذُ محراب معها. */
  dialogs: title => desktop.windows().filter(w => (OS === "mac" ? /^(Mihrab|محراب|.*Save Panel.*):/.test(w) : w.includes(title))).length,
  /** يضع المؤشّرَ في حقل الاسم. على ويندوز لا تنقل نقراتُ CDP تركيزَ النظام إلى محراب، فتذهب المفاتيحُ إلى سطح المكتب بلا هذه النقرة. */
  focusFileName() {
    if (OS !== "win") return;
    const field = parseControls(ctl("controls", "Mihrab")).find(c => c.cls === "Edit" && c.on);
    if (!field) throw new Error("لا حقلَ اسمٍ في نافذة الحفظ");
    ctl("click", field.x, field.y);
  },
  type(text) {
    if (OS !== "linux") return ctl("type", text);
    for (const part of text.match(/[\u0621-\u064A ]+|[^\u0621-\u064A ]+/g)) /[\u0621-\u064A]/.test(part) ? ctl("arabic", ...arabicKeycodes(part)) : ctl("type", part);
  },
  /** موضعُ عنصرٍ ظاهرٍ على ماك بوصفه في System Events، ثمّ نقرُه بالفأرة. */
  async clickElement(process, element) {
    const [x, y, w, h] = await until(element, () => {
      const r = run("osascript", ["-e", `tell application "System Events" to tell ${process} to get {position, size} of ${element}`]).split(",").map(Number);
      return r.length === 4 && r.every(Number.isFinite) && r[2] > 0 && r;
    }, 15000, 500);
    desktop.click(Math.round(x + w / 2), Math.round(y + h / 2));
  },
  /** بندٌ في شريط قوائم ماك بأسمائه الظاهرة، تُفتح قائمتُه بالفأرة وتُصوَّر قبل النقر الأخير. */
  async menu(shot, top, ...path) {
    const front = "(first process whose frontmost is true)";
    const q = s => (s.has ? `(first menu item whose name contains ${JSON.stringify(s.has)})` : `menu item ${JSON.stringify(s)}`);
    const bar = `menu bar item ${JSON.stringify(top)} of menu bar 1`;
    await desktop.clickElement(front, bar); await sleep(800);
    let at = `menu 1 of ${bar}`;
    for (const p of path) {
      if (p === path.at(-1)) await shot();
      await desktop.clickElement(front, `${q(p)} of ${at}`); await sleep(600);
      at = `menu 1 of ${q(p)} of ${at}`;
    }
  },
  /** يفتح محرابًا بملفّ مستخدمٍ اسمُه `name`، جديدٍ أو سابق، ومنفذُ القراءة مفتوح. */
  async launch(app, name) {
    const profile = OS === "win" ? `C:\\ux\\${name}` : join(tmpdir(), `mihrab-profile-${name}`);
    // نسخةٌ باقيةٌ على المنفذ تجعل القراءةَ من نافذةٍ والصورةَ لأخرى.
    const busy = await portBusy(PORT);
    if (busy) throw new Error(`المنفذ ${PORT} ${BUSY_REASON[busy] ?? busy}: بقيت نسخةٌ من محراب مفتوحة`);
    const flags = [`--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, `--extensions-dir=${profile}-ext`];
    if (OS === "win") ctl("run", app, ` ${flags.join(" ")}`);
    else if (OS === "mac") this.start("open", ["-n", app, "--args", ...flags]);
    else this.start(app, flags);
  },
  /** يشغّل ولا ينتظر: ‏`open` على ماك لا يعود حتى يُغلَق التحذيرُ الأمنيّ. وأمرٌ غيرُ موجودٍ يُطبع، وتفشل الخطوةُ التي تنتظر أثرَه. */
  start: (cmd, args) => spawn(cmd, xtermArgs(cmd, args), { detached: true, stdio: "ignore" }).on("error", e => console.error(`❌ ${cmd}: ${e.message}`)).unref(),
  /** نافذةُ محراب كما يعدّدها النظام، لا نافذةُ مثبّته. */
  appWindow: () => desktop.windows().some(w => (OS === "mac" ? /^(Mihrab|محراب):/.test(w) : /محراب/.test(w) && !/تثبيت محراب/.test(w))),
  /** ينتظر نافذةَ محراب، ثمّ يتحقّق بعد مهلةٍ أنّه ما زال يعمل: تطبيقٌ ينهار بعد ظهوره لم يُفتح. */
  async opened() {
    await until("نافذة محراب", desktop.appWindow, 60000, 1500); await sleep(10000);
    if (!desktop.running() || !desktop.appWindow()) throw new Error("ظهرت نافذةُ محراب ثمّ اختفت");
    // العدّاءُ نفسُه مُنع من فتحها (‏prepare في windows.ps1)، فما بقي ثانيتين من محراب.
    const wsl = () => OS === "win" && desktop.windows().some(w => /\\wsl\.exe/i.test(w));
    if (wsl()) { await sleep(2000); if (wsl()) throw new Error("فتح محرابٌ نافذةَ wsl.exe فوقه (‏microsoft/vscode#233618)"); }
  },
  /** يغلقه بمفتاح النظام. وما لم يكن يعمل لا يُحسب إغلاقُه نجاحًا. */
  async close(mod, key) {
    if (!desktop.running()) throw new Error("انتهى محرابٌ قبل أن يُغلَق");
    desktop.key(mod, key); await until("انتهاء محراب", () => !desktop.running(), 30000, 1000);
  },
  running: () => (OS === "win" ? ctl("running", "Mihrab") !== "0" : run("pgrep", ["-f", PROCESS], { ok: [0, 1] }) !== ""),
  /** تنظيفٌ بين الرحلات لا فعلُ مستخدم: رحلةٌ فشلت في وسطها تترك نافذتَها فوق ما بعدها. */
  async cleanup() {
    if (OS === "win") for (const p of ["setup*", "Mihrab"]) ctl("stop", p);
    else run("pkill", ["-9", "-f", PROCESS], { ok: [0, 1] });
    for (let i = 0; i < 20 && await portBusy(PORT); i++) await sleep(500);
  },
  /** مسارُ ملفٍّ باسمه في بيت المستخدم ومجلّداته المألوفة. ويُقارَن بصورة يونيكود واحدة: ماك قد يفكّك الحرف. */
  findFile(name) {
    for (const d of ["", "Documents", "Desktop"]) {
      const dir = join(USER_HOME, d);
      try { const f = readdirSync(dir).find(x => x.normalize("NFC") === name.normalize("NFC")); if (f) return join(dir, f); } catch { /* لا مجلّد */ }
    }
    return null;
  },
};
