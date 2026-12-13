// تشغيلُ الأساس (الحارسُ على الشجرة السليمة) مرّةً لكلّ أمر حارس لا لكلّ مُصاب [TST-08] — دوالُّ نقيّة،
// والتشغيلُ الفعليّ يُمرَّر إليها (‏`io`)، فتُختبَر وحدَها (‏`baseline_plan.test.mjs`): ‏`mutation.mjs` لا
// يُشغَّل من داخل اختبار مُصاباته (القفل).
//
// ## لماذا
// كان كلُّ مُصابٍ يُشغِّل حارسَه مرّتين: على السليمة ثمّ مزروعًا. والسليمةُ واحدةٌ لمُصابات الحارس كلِّها،
// فنصفُ الزمن تكرار (‏L0 وحده: ‏~870 مُصابًا، و186 ث للتشغيل الواحد). وكان الأساسُ لكلّ مُصاب يكشف شيئًا واحدًا: **أثرًا
// يتركه مُصابٌ سابق** فيحمرّ به الحارسُ بعده. وهذا يُكشف هنا بأرخص منه:
//
// ## القاعدة
// - المُصاباتُ تُجمَع بأمر الحارس **نصًّا** (ترتيبُ أوّل ظهور، ثابت) — ترتيبُ السجلّ يقطع الحارسَ الواحد كُتلًا،
//   والحارسُ نفسُه بعلمٍ آخر (‏`--snapshot`) كتلةٌ أخرى.
// - الأساسُ يُشغَّل **عند الحاجة**: قبل أوّل مُصابٍ يُزرَع من الكتلة (كتلةٌ كلُّها مُتخطّاةٌ لا تُشغِّله).
// - ويُوثَق به للمُصاب التالي **فقط** بعد قتلٍ نظيف (‏"killed") وبصمةِ شجرةٍ لم تتغيّر منذ الأساس. وكلُّ ما
//   سوى ذلك — نجا، أو انقطع، أو احمرّ لسببٍ آخر، أو لم يُحمِّر قسمَه، أو تغيّرت البصمة — يُعيده قبل التالي.
// - خانةٌ واحدةٌ لا جدولٌ بالأمر: حارسٌ آخرُ بينهما قد يترك أثرًا، فتبدُّلُ الأمر يُعيد الأساس.
// - ‏`each` (‏`--baseline-each`) = السلوكُ القديم: أساسٌ قبل كلِّ مُصاب، للتشخيص.
//
// ## ما لا يُرى
// البصمةُ: ‏`git status` (كلُّ ملفٍّ غيرِ متتبَّعٍ أو متجاهَلٍ بمفرده) **ومعها بصمةُ محتوى** كلِّ ملفٍّ
// معدَّلٍ أو غيرِ متتبَّع — فتعديلٌ ثانٍ لملفٍّ معدَّلٍ أصلًا (فرعُ عملٍ لم يُودَع) يُرى، لا حالتُه وحدها.
// والمتجاهَلُ الجديدُ أو المحذوفُ يُرى، ولا يُرى **محتوى** متجاهَلٍ تغيّر، ولا حالةٌ خارج الشجرة (‏tmp، الشبكة). وأثرٌ يُصلحه
// الحارسُ في تشغيله نفسِه لا يبقى ليُرى — ولا كان الأساسُ لكلّ مُصابٍ يراه.

import { createHash } from "node:crypto";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { failureText } from "./dump_norm.mjs";

// ⇒ [{ cmd, mutants }] بترتيب أوّل ظهورٍ لكلّ أمر، والمُصاباتُ داخل الكتلة بترتيبها.
export function groupByGuard(mutants) {
  const groups = new Map();
  for (const m of mutants) {
    if (!groups.has(m.guard)) groups.set(m.guard, []);
    groups.get(m.guard).push(m);
  }
  return [...groups].map(([cmd, ms]) => ({ cmd, mutants: ms }));
}

// ⇒ سببُ الإخفاق نصًّا، أو "" إن احمرّ القسمُ المعلَن **بنصّ `expect`** — لا أن يحمرّ القسمُ عرَضًا
// ويأتي النصُّ من قسمٍ آخر. وقسمٌ أنهى الحارسَ بلا `bad` (‏return) يُقبَل ونصُّه في الخرج المطبوع.
export const secMiss = (trace, sec, expect) => {
  if (!trace) return "لم يُكتب ملفُّ التتبّع (الحارسُ لا يقرأ MIHRAB_GUARD_TRACE؟)";
  const crash = trace.filter(t => t.kind === "crash");
  if (crash.length) return `انهار الحارسُ في ${crash.map(t => `${t.sec} (${t.at})`).join("، ")}`;
  const mine = trace.filter(t => t.sec === sec);
  if (mine.some(t => t.kind === "return" || (t.msg || "").includes(expect))) return "";
  const hit = [...new Set(trace.map(t => t.sec))];
  if (mine.length) return `احمرّ، لكن «${expect}» ليس في رسائله (جاء من ${trace.filter(t => (t.msg || "").includes(expect)).map(t => t.sec).join("، ") || "خارج التتبّع"})`;
  return `احمرّ في ${hit.join("، ") || "لا قسم"}`;
};

// ⇒ { outcome, miss }: الحكمُ على تشغيلٍ مزروع. ‏outcome ∈ timeout | survived | other | secmiss | killed.
//   ‏res = { code, out, trace? } (‏code === null: لم ينتهِ — مهلةٌ أو إشارة، لا يُقرأ أحمر).
export function classify(res, m) {
  if (res.code === null) return { outcome: "timeout" };
  if (res.code === 0) return { outcome: "survived" };
  if (!(m.expect && failureText(res.out).includes(m.expect))) return { outcome: "other" };
  const miss = m.sec ? secMiss(res.trace, m.sec, m.expect) : "";
  return miss ? { outcome: "secmiss", miss } : { outcome: "killed" };
}

// ⇒ بصمةُ محتوى مدخلٍ في `git status` (‏16 حرفًا): الملفُّ بمحتواه. ومدخلٌ غيرُ متتبَّعٍ قد يكون **مجلّدًا** (مستودعٌ
//   متداخل، وحدةٌ فرعيّة: ‏git لا ينزل فيه) فبصمتُه أسماءُ ما تحته وأحجامُه وأوقاتُ تعديله — وإلّا ثابتةٌ «غائب»
//   (‏EISDIR) فلا يُرى ما يتغيّر داخله. والغائبُ (محذوف) «غائب».
export function entryHash(abs) {
  const sha = s => createHash("sha256").update(s).digest("hex").slice(0, 16);
  try {
    if (!statSync(abs).isDirectory()) return sha(readFileSync(abs));
    const list = readdirSync(abs, { recursive: true }).map(String).sort()
      .map(e => { const s = statSync(join(abs, e)); return `${e}\0${s.size}\0${s.mtimeMs}`; });
    return "d" + sha(list.join("\n")).slice(1);
  } catch { return "غائب"; }
}

// ⇒ بصمةُ الشجرة من `git status --porcelain=v1 -z`: مدخلٌ لكلّ مسار، مرتَّبةً، بلا ما تحت `ignore` (مجلّدُ
//   التفريغ إن كان في الشجرة). والنقلُ والنسخُ في `-z` مساران (‏`R  جديد\0قديم\0`) فيُقرآن معًا. و`hash(path)`
//   ⇒ بصمةُ محتوى غيرِ المتجاهَل (‏!!): الحالةُ وحدها لا تتغيّر بتعديلٍ ثانٍ لملفٍّ معدَّلٍ أصلًا. ‏`extra` ما لا
//   يراه git ويُضاف نصًّا (علامةُ بناء الموقع). و`fold`: ‏`ignore` بلا حالة أحرف (ويندوز: ‏`--dump-failures Dump`
//   ومجلّدُه على القرص `dump` — وإلّا لا يُستثنى، فيُعاد الأساسُ بعد كلّ مُصاب).
export function fingerprintOf(porcelainZ, { ignore = [], extra = "", hash = null, fold = false } = {}) {
  const low = s => (fold ? s.toLowerCase() : s);
  const skip = ignore.map(p => low(p.endsWith("/") ? p.slice(0, -1) : p));
  const t = porcelainZ.split("\0");
  const entries = [];
  for (let i = 0; i < t.length; i++) {
    const e = t[i];
    if (!e) continue;
    const xy = e.slice(0, 2), path = e.slice(3);
    const orig = /[RC]/.test(xy) ? t[++i] || "" : "";
    const P = low(path);
    if (skip.some(p => P === p || P.startsWith(p + "/"))) continue;
    const h = hash && xy !== "!!" ? hash(path) : "";
    entries.push(`${xy} ${path}${orig ? " ← " + orig : ""}${h ? " #" + h : ""}`);
  }
  return entries.sort().join("\n") + "\n" + extra;
}

// يُشغِّل الكتلَ بالقاعدة أعلاه ويُرجع { runs, baselines, planted, baseReds }. ‏io (كلُّها متزامنة):
//   prepare(m)        ⇒ true إن صلح المُصابُ للزرع (وإلّا أبلغ هو وتخطّاه)
//   baseline(cmd)     ⇒ { code, out, why? } على الشجرة السليمة
//   baseRed(m, base)  أبلِغ: الأساسُ أحمرُ فلا يُقرأ هذا المُصاب
//   plant(m)          ⇒ نتيجةُ التشغيل المزروع (يزرع ويُشغِّل ويستعيد)
//   judge(m, res)     ⇒ outcome (يُبلغ ويُفرغ)
//   fingerprint()     ⇒ نصٌّ يُقارَن (لا يُنادى مع `each`: لا يُستعمَل)
//   note(text)        سطرٌ للقارئ (رأسُ الكتلة، سببُ إعادة الأساس)
export function runBlocks(groups, io, { each = false } = {}) {
  let slot = null;  // { cmd, fp }: آخرُ أساسٍ أخضرَ يُوثَق به
  let runs = 0, baselines = 0, planted = 0, baseReds = 0;
  for (const { cmd, mutants } of groups) {
    io.note(`▶ ${cmd} — ${mutants.length} مُصابًا`);
    for (const m of mutants) {
      if (!io.prepare(m)) continue;
      // ‏each: الخانةُ لا تُملأ أبدًا (أدناه)، فيُعاد الأساسُ قبل كلّ مُصاب.
      if (!slot || slot.cmd !== cmd) {
        const base = io.baseline(cmd);
        runs++; baselines++;
        if (base.code !== 0) { io.baseRed(m, base); baseReds++; continue; }
        slot = each ? null : { cmd, fp: io.fingerprint() };
      }
      const res = io.plant(m);
      runs++; planted++;
      const outcome = io.judge(m, res);
      if (each) continue;
      if (outcome !== "killed") {
        io.note(`↻ الأساسُ يُعاد بعد ${m.id} (${outcome})`);
        slot = null;
      } else if (io.fingerprint() !== slot.fp) {
        io.note(`↻ الأساسُ يُعاد: الشجرةُ تغيّرت بعد ${m.id}`);
        slot = null;
      }
    }
  }
  return { runs, baselines, planted, baseReds };
}
