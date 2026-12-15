// سطحُ المكتب خارج نافذة محراب [UXJ-01]: شاشاتُ المثبّت، ونوافذُ الحفظ، وقوائمُ ماك، وتشغيلُ التطبيق. وجهٌ واحدٌ لثلاثة أنظمة.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, readdirSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { BUSY_REASON, portBusy, sleep } from "./harness.mjs";
import { PORT } from "./app.mjs";

const OS = { win32: "win", darwin: "mac", linux: "linux" }[process.platform];
const script = f => fileURLToPath(new URL(`os/${f}`, import.meta.url));
const MAC_TOOL = join(tmpdir(), "mihrab-ux-desktop");

export function run(cmd, args, { timeout = 60000, ok = [0] } = {}) {
  const r = spawnSync(cmd, args.map(String), { encoding: "utf8", timeout, maxBuffer: 1 << 26 });
  const out = `${r.stdout || ""}${r.stderr || ""}`.trim();
  if (r.error || !ok.includes(r.status)) throw new Error(`${cmd} ${args.slice(0, 4).join(" ")} ⇒ ${r.error?.message || r.status}: ${out.slice(-500)}`);
  return out;
}
function ctl(...a) {
  if (OS === "win") return run("pwsh", ["-NoProfile", "-File", script("windows.ps1"), ...a]);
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

/** عمليّاتُ محراب بمسارها: اسمُ العمليّة على لينكس ليس اسمَ الأمر. */
const PROCESS = OS === "mac" ? "\\.app/Contents/MacOS/Mihrab" : "^/usr/share/mihrab/mihrab";
/** عناصرُ نوافذ ويندوز كما يراها المستخدم. وعلامةُ & في النصّ حرفُ الاختصار، لا تظهر. */
export function parseControls(tsv) {
  return tsv.split(/\r?\n/).map(l => l.split("\t")).filter(p => p.length >= 5)
    .map(([cls, text, x, y, on]) => ({ cls, text: text.replace(/&/g, "").trim(), x, y, on: on === "1" }));
}

const USER_HOME = OS === "win" ? "C:\\Users\\uxuser" : homedir();

export const desktop = {
  os: OS,
  mod: OS === "mac" ? "cmd" : "ctrl",
  home: USER_HOME,
  ctl,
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
  /** نقرُ بندٍ في شريط قوائم ماك بأسمائه الظاهرة. */
  menu(top, ...path) {
    const q = s => (s.has ? `(first menu item whose name contains ${JSON.stringify(s.has)})` : `menu item ${JSON.stringify(s)}`);
    let at = `menu 1 of menu bar item ${JSON.stringify(top)} of menu bar 1`;
    const last = path.pop();
    for (const p of path) at = `menu 1 of ${q(p)} of ${at}`;
    return run("osascript", ["-e", `tell application "System Events" to tell (first process whose frontmost is true) to click ${q(last)} of ${at}`]);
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
  /** يشغّل ولا ينتظر: ‏`open` على ماك لا يعود حتى يُغلَق التحذيرُ الأمنيّ. */
  start: (cmd, args) => spawn(cmd, args, { detached: true, stdio: "ignore" }).unref(),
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
