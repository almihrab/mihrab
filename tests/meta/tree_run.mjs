// ‏[TST-09] يشغّل أمرَ حارسٍ بمهلةٍ تقتل **شجرتَه كلَّها**، لا غلافَه وحده.
//
//   node tests/meta/tree_run.mjs <ثوانٍ> <أمر>
//
// لماذا: ‏`spawnSync(cmd, { shell: true, timeout })` يقتل عند المهلة الغلافَ (cmd.exe أو sh) وحده، وما تحته
// (bash ← python ← node) يبقى حيًّا يقرأ الشجرة أو يعدّلها، والأداةُ قد أعادت الملفَّ وانتقلت إلى المُصاب التالي.
// وقع مرّة: حارسٌ يتيمٌ ترك ‏`if false;` في ‏build/prepare.sh.
//
// ‏mutation.mjs يشغّل هذا الوسيطَ بـspawnSync فيبقى متزامنًا، والوسيطُ وحده غيرُ متزامن:
// - الأمرُ في مجموعة عمليّاتٍ خاصّة على غير ويندوز (‏`detached`)، ويُقتل بها كلِّها؛ وعلى ويندوز ‏`taskkill /F /T`.
//   والقتلُ **والغلافُ حيٌّ** وحده: بعد خروجه يتحرّر رقمُه وقد يُعطى لغيره، و‏`/T` لا يجد يتيمًا مات أبوه.
// - المخرجاتُ بايتاتٌ تُمرَّر كما هي (لا يُفكّ ترميزُها هنا، فلا ينقسم حرفٌ عربيٌّ عند حدّ قطعة).
// - ما يقوله الوسيطُ نفسُه سطرٌ في stderr بعلامةٍ لا يكتبها حارس (‏`MARK`)، لا رمزُ خروج: كلُّ رمزٍ قد يُرجعه حارسٌ حقًّا.
// - خرج الغلافُ وبقي من يحمل أنابيبَه بعد مهلةٍ قصيرة: يتيمٌ لا يُرى — يُقال (‏orphan)، وmutation.mjs يوقف الجولةَ كلَّها.
//
// الحدودُ (تُقال): ما يستدعي ‏setsid على لينكس يفلت من المجموعة؛ وعلى ويندوز حفيدٌ مات أبوه الوسيطُ قبل المهلة لا يصله
// ‏`/T`. كلاهما يُكشف «يتيمًا» إن حمل الأنابيب. والأصلبُ (Job Object، أو لقطةُ الأبناء بتاريخ إنشائهم) مؤجَّل.
// وعلى ماك (ليس في CI) أنابيبُ stdio غيرُ متزامنة: ‏process.exit بعد الكتابة قد يُسقط ذيلَها — لم يُقَس.
import { spawn, spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { realpathSync } from "node:fs";

export const MARK = "‹mihrab-tree-run›";

// إشاراتٌ تقتل node إن أُعيدت عليه: غيرُها (‏SIGPIPE يُهمَل، و‏SIGUSR1 يفتح المنقّح) كان يُفرغ الحلقةَ فيخرج الوسيطُ ‏0 —
// غلافٌ مات بإشارةٍ يُقرأ أخضرَ (مراجعةُ الشيفرة). فلا تُعاد إلّا هذه، وبعدها خروجٌ أحمرُ احتياطًا.
export const FATAL = ["SIGKILL", "SIGTERM", "SIGINT", "SIGHUP", "SIGQUIT", "SIGABRT", "SIGSEGV"];

// ⇒ كيف تُقتل شجرةُ ‏pid على ‏platform: أمرٌ يُشغَّل (ويندوز) أو إشارةٌ إلى المجموعة (غيرُه). نقيّةٌ: يحرسها
// اختبارُها على المنصّتين، فطفرةٌ في فرع لينكس تُقتل على ويندوز أيضًا (مراجعةُ الاختبارات).
export const killPlan = (platform, pid) => platform === "win32"
  ? { cmd: "taskkill", args: ["/F", "/T", "/PID", String(pid)] }
  : { group: -pid, signal: "SIGKILL" };

// ⇒ خياراتُ تشغيل الأمر على ‏platform: مجموعةٌ خاصّةٌ (‏detached) على غير ويندوز كي تُقتل كلُّها. نقيّةٌ كخطّة القتل.
export const spawnOpts = (platform) => ({ shell: true, detached: platform !== "win32", stdio: ["ignore", "pipe", "pipe"], windowsHide: true });

// ⇒ ما قاله الوسيطُ في stderr: ‏"timeout" | "orphan" | null. سطرٌ كاملٌ يبدأ بالعلامة، آخرَ ما يُقال منه.
export const readTreeRun = (stderr) => {
  let said = null;
  for (const line of String(stderr || "").split(/\r?\n/)) {
    const m = line.startsWith(MARK + " ") ? line.slice(MARK.length + 1).split(" ")[0] : null;
    if (m === "timeout" || m === "orphan") said = m;
  }
  return said;
};

const main = (argv) => {
  const [secs, cmd] = argv;
  if (!/^[1-9][0-9]*$/.test(secs || "") || !cmd) {
    process.stderr.write("الاستعمال: node tests/meta/tree_run.mjs <ثوانٍ> <أمر>\n");
    process.exit(2);
  }
  const GRACE = Number(process.env.MIHRAB_TREE_RUN_GRACE_MS) || 5000;
  const win = process.platform === "win32";
  const child = spawn(cmd, spawnOpts(process.platform));
  child.stdout.on("data", (b) => process.stdout.write(b));
  child.stderr.on("data", (b) => process.stderr.write(b));
  let timedOut = false, graceTimer = null;
  const say = (what, more) => process.stderr.write(`\n${MARK} ${what}${more ? " " + more : ""}\n`);
  const killTree = () => {
    const plan = killPlan(process.platform, child.pid);
    if (plan.cmd) {
      // والغلافُ حيٌّ وحده (مراجعةُ الشيفرة): بعد خروجه قد يكون رقمُه لغيره.
      if (child.exitCode === null && child.signalCode === null) spawnSync(plan.cmd, plan.args, { stdio: "ignore", windowsHide: true });
    } else {
      // رقمُ المجموعة لا يُعاد ما دام فيها عضوٌ حيّ — فالقتلُ بها آمنٌ بعد خروج الغلاف أيضًا.
      try { process.kill(plan.group, plan.signal); } catch {}
    }
  };
  const orphan = () => {
    if (!win) killTree();
    say("orphan", `خرج الغلافُ وبقي بعد ${GRACE}ms من يحمل أنابيبَه — الشجرةُ قد عُدِّلت`);
    process.exit(1);
  };
  const timer = setTimeout(() => {
    timedOut = true;
    killTree();
    // قُتل والأنابيبُ لم تُغلق: ننتظرها مهلةً قصيرة، ثمّ يُقال يتيمًا.
    if (!graceTimer) graceTimer = setTimeout(orphan, GRACE);
  }, Number(secs) * 1000);
  child.on("exit", () => {
    if (!graceTimer) graceTimer = setTimeout(orphan, GRACE);
  });
  child.on("error", (e) => { clearTimeout(timer); say("error", e.message); process.exit(1); });
  child.on("close", (code, signal) => {
    clearTimeout(timer);
    if (graceTimer) clearTimeout(graceTimer);
    if (timedOut) { say("timeout", `بعد ${secs} ثانية`); process.exit(1); }
    if (signal) {
      // تُعاد الإشارةُ نفسُها فيقرؤها spawnSync كما كان يقرأ الحارس (‏r.signal).
      if (!win && FATAL.includes(signal)) { process.removeAllListeners(signal); process.kill(process.pid, signal); }
      setImmediate(() => process.exit(1));
      return;
    }
    process.exit(code ?? 1);
  });
  // ‏Ctrl-C: المجموعةُ الخاصّةُ لا تصلها إشاراتُ الطرفيّة، فتُقتل هنا (مراجعةُ الشيفرة).
  if (!win) for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => { killTree(); process.exit(130); });
};

// مشغَّلًا لا مستورَدًا — بالمسار الحقيقيّ: رابطٌ أو junction في الطريق كان يجعله لا يعمل فيخرج ‏0 بلا شيء (مراجعةُ الشيفرة).
const real = (f) => { try { return realpathSync(f); } catch { return f; } };
if (process.argv[1] && real(fileURLToPath(import.meta.url)) === real(process.argv[1])) main(process.argv.slice(2));
