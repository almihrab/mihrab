#!/usr/bin/env node
// حارسُ الحرّاس — عطبٌ مزروعٌ لكلّ حارس [PF-03].
//
// ## لماذا
// من خمسةَ عشرَ عطبًا كشفتها المراجعةُ العدائيّة، **سبعةٌ كانت في الحرّاس أنفسهم**، وواحدٌ
// في حارسِ حارس. والقاعدةُ المستخلَصة: **نجاحُ الحارس معلومةٌ عديمةُ القيمة ما لم يُعرَف
// أنّه كان قادرًا على الفشل.** فالأخضرُ لا يُقرأ حتّى يُشاهَد الأحمر.
//
// ## ولماذا لا يُعمَّم «فحصُ الفحص» شكلًا
// في `print-export.test.js` تأكيدٌ يبني الخرجَ بتعليمٍ معطَّلٍ ويشترط أن يحمرّ الأساسيّ.
// شكلٌ جميلٌ — وإلزامُه **يُنتج طقسًا**: يكتب المطوّرُ `assert.ok(true)` باسمٍ فيه «فحصُ
// الفحص» ويمضي. فلا يُفرَض الشكل، يُفرَض **الأثر**: عطبٌ يُزرَع في الملفّ الذي يحرسه
// الحارسُ فعلًا، ويجب أن يحمرّ **وللسبب الصحيح**.
//
// ## شرطُ النجاح ثلاثيّ — وكلُّ فرعٍ يمنع نوعًا من الخداع
//   (١) **الأساسُ أخضر**: يُشغَّل الحارسُ على الشجرة السليمة أوّلًا. حارسٌ أحمرُ دائمًا
//       كان «سينجح» في كلّ مُصاب. مرّةً لكلّ حارس، ويُعاد بعد كلّ ما ليس قتلًا نظيفًا وكلّما
//       تغيّرت بصمةُ الشجرة (‏`baseline_plan.mjs`، [TST-08])؛ و`--baseline-each` قبل كلّ مُصاب.
//   (٢) **المُصابُ أحمر**: رمزُ خروجٍ غيرُ صفر.
//   (٣) **وللسببِ الصحيح**: **سطورُ فشلِ** الحارس تحوي `expect`. هذا ما يقتل الطقس —
//       لا يُرضيك خطأُ صياغةٍ ولا انهيارٌ ولا رسالةٌ عن شيءٍ آخر.
//       و«سطورُ الفشل» **تُختار** (‏`failureText`): الحارسُ يطبع اسمَ كلِّ فحصٍ ناجحٍ ومعه
//       وسمُه، فـ`expect` بصيغة وسمٍ كان يوجد في الخرج **وإن لم يحمرّ ذلك الفحص**.
//
// ## وقاعدةُ التغطية
// كلُّ حارسٍ في `tests/run.sh` إمّا له مُصابٌ، وإمّا **مُعلَنٌ في `uncovered` بسببٍ مكتوب**.
// وحارسٌ غيرُ مغطًّى وغيرُ مُعلَنٍ يُفشِل. العقدُ نفسُه المستعمَل في `known_absent` و
// `richness-waivers`: القائمةُ تُقصَر ولا تطول إلّا بالتزامٍ مرئيّ.
//
// ## أينَ يُشغَّل
// **لا في المسار السريع**: تشغيلُ كلّ حارسٍ مرّةً لكلّ مُصاب يحوّل `run.sh` من ثوانٍ إلى ساعات،
// وحارسٌ بطيءٌ يُعطَّل — والمعطَّلُ أسوأُ من الغائب.
//   node tests/meta/mutation.mjs            # كلّ المُصابات
//   node tests/meta/mutation.mjs --only <id>
//   node tests/meta/mutation.mjs --only <id> --timeout 1800   # مهلةُ الحارس بالثواني (الافتراضُ 600)
//   node tests/meta/mutation.mjs --guard check_site --dump-failures <مجلّد>
//   node tests/meta/mutation.mjs --changed origin/main   # ما يمسّه التغييرُ منذ نقطة التفرّع — تغذيةٌ لا إثبات [TST-07]
//   node tests/meta/mutation.mjs --guard check_site --baseline-each   # أساسٌ قبل كلّ مُصاب (تشخيصُ أثرٍ متسرّب) [TST-08]
//   node tests/meta/mutation.mjs --platform-only   # مُصاباتُ منصّة العدّاء بالاسم وحدَها (‏"platform") — خطوةُ CI على لينكس [T196]
//   node tests/meta/mutation_shards.mjs 3 --platform-only   # المختارُ نفسُه موزَّعًا على 3 نسخٍ متوازيةٍ من الشجرة [T901]
//   MIHRAB_REQUIRE_UPSTREAM=1 node tests/meta/mutation.mjs --guard --require-upstream   # طفراتُ المنبع بعد البناء، وغيابُ ملفّها فشل [UP-01]
//   node tests/meta/mutation.mjs --guard check_site --dry-run   # معرّفاتُ المختار بلا زرعٍ ولا قفل (آمنٌ داخل تشغيلٍ آخر) [T196]
// خرج 0 = كلُّ حارسٍ يستطيع أن يحمرّ · 1 = حارسٌ لا يفشل، أو تغطيةٌ ناقصة · 2 = خطأٌ تشغيليّ، أو مرشِّحٌ
// لا يطابق شيئًا (ومنه ‎--platform-only‎ بلا مُصابٍ لهذه المنصّة)، أو `--changed` توقّف قبل كلِّ مُصابات حارسٍ
// تغيّر (يحتاج `--allow-full-guard`).

import { spawnSync } from "node:child_process";
import { readTreeRun } from "./tree_run.mjs";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, posix, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { dumpText, failureText, makeNorm, parseTimeout, tail } from "./dump_norm.mjs";
import { DIR as SPEC_DIR, LEGACY, META, coveredGuards, elsewhere, loadSpec, onlyHere } from "./mutants_spec.mjs";
import { byGuardFilter, changedPaths, jsImports, parseShard, planChanged, shardOf, specAt } from "./changed.mjs";
import { classify, entryHash, fingerprintOf, groupByGuard, runBlocks } from "./baseline_plan.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات

// ── الأعلام: كلُّها ذاتُ قيمة إلّا `--allow-full-guard`، والمجهولُ يُرفَض ──
// علمٌ مكتوبٌ خطأً (`--dump-failure`) أو بلا قيمة كان يُتجاهَل بصمت: لا يُكتب تفريغٌ،
// أو يُشغَّل كلُّ المُصابات، أو يصير العلمُ التالي قيمةً (`--guard --dump-failures d`).
// ‏حارسُ وحدةِ فحوص يشغّل وحدةً واحدة: قاتلُ مُصابٍ نجا أو حمِر لسببٍ آخر قد يكون في غيرها (‏tests/README.md:
// «مُصابٌ يقتله فحصُ وحدة»). والوصفةُ تغيّر الحقلين معًا: حارسٌ كاملٌ وملفُّه وحدةٌ يُحمِّر فحصَ L0 على الشجرة السليمة.
const moduleHint = m => {
  if (/\s--module[\s=]/.test(m.guard)) console.log(`       الحارسُ يشغّل وحدةً واحدة (${m.guard}) — قد يقتله فحصٌ في وحدةٍ أخرى أو في نقطة الدخول. لتجده انقله مؤقّتًا إلى L0 كلِّه (‏guardFile ‏tests/static/lint_patchers.py والحارسُ بلا --module، ثمّ python tests/meta/mutants_spec.py --fix) وشغّله بـ--only ${m.id} --dump-failures <مجلّد فارغ>: في السطر تحت ❌ موضعُ قاتله`);
};
const usage = msg => { console.error(`❌ ${msg}\n   node tests/meta/mutation.mjs [--only <id>] [--guard <جزء من الأمر>] [--dump-failures <مجلّد فارغ>] [--timeout <ثوانٍ>] [--changed <أساس> [--allow-full-guard]] [--baseline-each] [--platform-only] [--shard <i/n>] [--dry-run]`); process.exit(2); };
const FLAGS = ["--only", "--guard", "--dump-failures", "--timeout", "--changed", "--shard"];
const BOOL_FLAGS = ["--allow-full-guard", "--baseline-each", "--platform-only", "--dry-run"];
const opt = {};
{
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length;) {
    if (BOOL_FLAGS.includes(argv[i])) {
      if (argv[i] in opt) usage(`${argv[i]} مكرَّر`);
      opt[argv[i]] = true;
      i += 1;
      continue;
    }
    if (!FLAGS.includes(argv[i])) usage(`علمٌ مجهول: ${argv[i]}`);
    // القيمةُ قد تبدأ بـ`--` (‏`--guard --snapshot` مقصود) ما لم تكن علمًا من هذه الأعلام.
    if (!argv[i + 1] || FLAGS.includes(argv[i + 1]) || BOOL_FLAGS.includes(argv[i + 1])) usage(`${argv[i]} بلا قيمة`);
    if (argv[i] in opt) usage(`${argv[i]} مكرَّر`);
    opt[argv[i]] = argv[i + 1];
    i += 2;
  }
}
const ONLY = opt["--only"] ?? null;
// ‏`--changed <أساس>`: المُصاباتُ التي يمسّها التغييرُ منذ `git merge-base HEAD <أساس>` — الإيداعاتُ
// وما لم يُودَع وما لم يُتتبَّع [TST-07]. ولماذا هي تغذيةٌ لا إثبات: رأسُ `changed.mjs`.
// و`--allow-full-guard` يسمح باختيار **كلِّ** مُصابات حارسٍ تغيّر هو أو ما يستورده: بلاه يُطبَع العددُ ويُتوقَّف.
const CHANGED = opt["--changed"] ?? null;
const ALLOW_FULL = !!opt["--allow-full-guard"];
if (ALLOW_FULL && !CHANGED) usage("--allow-full-guard بلا --changed");
// ‏`--baseline-each`: الأساسُ (الحارسُ على الشجرة السليمة) قبل **كلّ** مُصاب كما كان — للتشخيص؛ وبلاه
// مرّةً لكلّ حارسٍ ويُعاد عند الشذوذ أو تغيّر الشجرة (القاعدةُ في رأس `baseline_plan.mjs`) [TST-08].
const BASELINE_EACH = !!opt["--baseline-each"];
if (CHANGED && ONLY) usage("--changed مع --only: مُصابٌ مسمًّى لا يُختار من التغيير — اختر أحدهما");
// ‏`--platform-only` [T196]: مُصاباتُ هذه المنصّة وحدَها (‏`"platform"` يساوي `process.platform`) — خطوةُ CI على لينكس
// تقيس ما لا يُقاس على ويندوز بلا أن تعيد البقيّة. ولا يقول «كلُّ حارسٍ مُغطًّى»: قاس جزءًا، ويقول أيَّه.
const PLATFORM_ONLY = !!opt["--platform-only"];
if (PLATFORM_ONLY && ONLY) usage("--platform-only مع --only: مُصابٌ مسمًّى لا يُختار بمنصّته — اختر أحدهما");
// ‏`--shard i/n` [T901]: الحصّةُ i من n ممّا اختارته المرشِّحات (‏`shardOf` في `changed.mjs`)، ليُقاس متوازيًا في n نسخةً من
// الشجرة (القفلُ يمنع تشغيلين في واحدة). ويطلقها معًا `mutation_shards.mjs`. ومع --only لا معنى لها.
const SHARD = opt["--shard"] ? parseShard(opt["--shard"]) : null;
if (SHARD?.error) usage(SHARD.error);
if (SHARD && ONLY) usage("--shard مع --only: مُصابٌ واحدٌ لا يُقسَم — اختر أحدهما");
// ‏`--dry-run`: يطبع معرّفاتِ المختار سطرًا سطرًا ويخرج قبل أن يزرع شيئًا — لترى ما ستقيسه المرشِّحات، ويقيس به
// ‏changed.test.mjs الاختيارَ بلا زرع.
const DRY_RUN = !!opt["--dry-run"];
// ‏`--timeout <ثوانٍ>`: مهلةُ كلِّ تشغيلٍ للحارس — لماذا ولماذا عددٌ صحيحٌ موجبٌ وحده: ‏`parseTimeout` في `dump_norm.mjs`.
const TIMEOUT = parseTimeout(opt["--timeout"]);
if (TIMEOUT.error) usage(TIMEOUT.error);
// ‏`--guard <جزء من الأمر>`: مُصاباتُ حارسٍ واحد (كـ`check_site`) بلا بقيّة الحرّاس.
// مطابقةٌ نصّيّةٌ جزئيّة: ‏`check_anchors` يطابق الأمرين (بـ`--snapshot` وبلاه) — مقصود.
const GUARD = opt["--guard"] ?? null;
// ‏`--dump-failures <مجلّد>`: سطورُ فشلِ كلِّ مُصابٍ في `<id>.txt` — فيُقارَن **سببُ** الاحمرار
// قبل تغييرٍ «لا يغيّر السلوك» وبعده (`diff -r`)، لا الاحمرارُ وحده: إعادةُ تنظيمٍ تُبدّل
// رسالةً أو تُخفي فحصًا خلف `need` يبقى مُصابُها أحمرَ ويتغيّر ما يقوله.
// **والمجلّدُ فارغٌ أو غائب**: ملفُّ تشغيلٍ سابقٍ يبقى لمُصابٍ لم يُكتب له شيءٌ الآن، فيقول
// ‏`diff -r` «متطابق» كذبًا. والمسحُ التلقائيّ أخطرُ من الرفض (مسارٌ خاطئٌ يُمحى).
const DUMP = opt["--dump-failures"] ?? null;
if (DUMP && existsSync(DUMP)) {
  if (!statSync(DUMP).isDirectory()) usage(`--dump-failures: ${DUMP} ملفٌّ لا مجلّد`);
  if (readdirSync(DUMP).length) usage(`--dump-failures: ${DUMP} غيرُ فارغ`);
}
// و**التشغيلُ نفسُه له ملفّ** (‏`_run.txt`) يُكتب عند كلّ خروج — حتّى المبكّرِ قبل حلقة المُصابات
// (قفلٌ محجوز، سجلُّ استعادةٍ مرفوض، مرشِّحٌ فارغ): بلاه يتطابق تفريغان فارغان في `diff -r`.
let selectedIds = null;
if (DUMP) {
  process.on("exit", code => {
    try {
      mkdirSync(DUMP, { recursive: true });
      writeFileSync(join(DUMP, "_run.txt"), `‹خرج ${code}›\n` + (selectedIds ? (selectedIds.length ? selectedIds.join("\n") : "‹لا مُصاب›") + "\n" : "‹قبل الاختيار›\n"), "utf8");
    } catch {}
  });
}

// ── القفلُ وسجلُّ الاستعادة ──────────────────────────────────────────────────────────
// تشغيلان متوازيان يُتلفان الشجرةَ بلا إنذار (قِيس 2026-11-24): (أ) يقرأ «الأصلَ» وهو
// مُصابُ (ب)، (ب) يستعيد الأصلَ الحقيقيّ، (أ) «يستعيد» مُصابَ (ب) — وفحصُ الاستعادة في
// (أ) ينجح لأنّه يقارن بقراءته الأولى. فالقفلُ حصريٌّ (`wx`) ويحمل رقمَ العمليّة.
const LOCK = join(HERE, ".mutation.lock");
const JOURNAL = join(HERE, ".mutation-journal.json");
const alive = pid => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === "EPERM"; } };
const sha = b => createHash("sha256").update(b).digest("hex");
const held = pid => {
  console.error(`❌ حارسُ الحرّاس يعمل في عمليّةٍ أخرى (${pid}) — تشغيلان معًا يُتلفان الشجرة`
    + `\n   (إن لم يكن يعمل شيءٌ فعلًا فاحذف ${LOCK})`);
  process.exit(2);
};
// ‏`wx` يُنشئ الملفَّ ثمّ يكتب الرقم: بينهما قفلٌ **فارغ**. وكان الفارغُ يُقرأ «بائتًا»
// فيُكتب فوقه ويعمل التشغيلان معًا — السباقُ نفسُه الذي وُضع القفلُ لمنعه. فالفارغُ الحديثُ
// محجوز. والبائتُ **يُحذف ثمّ يُؤخَذ بـ`wx` من جديد** لا يُكتب فوقه: آخذان معًا يكتبان
// فوقه كلاهما وينجحان كلاهما، وبالحذف لا يفوز بـ`wx` إلّا واحد. (يبقى سباقٌ أضيق: آخذٌ
// يحذف قفلًا أنشأه الآخرُ للتوّ — يشترط موتَ تشغيلٍ ثمّ بدءَ اثنين في اللحظة نفسها.)
const takeLock = () => {
  for (let attempt = 0; attempt < 3; attempt++) {
    try { writeFileSync(LOCK, String(process.pid), { flag: "wx" }); return; }
    catch (e) { if (e.code !== "EEXIST") throw e; }
    let text, age;
    try { text = readFileSync(LOCK, "utf8").trim(); age = Date.now() - statSync(LOCK).mtimeMs; }
    catch { continue; }                                   // حُرِّر بين المحاولة والقراءة
    const pid = Number(text);
    if (!text && age < 10_000) held("؟ قفلٌ يُكتب الآن");
    if (pid > 0 && alive(pid)) held(pid);
    rmSync(LOCK, { force: true });                        // بائتٌ من عمليّةٍ ماتت، أو تالف
  }
  held("؟");
};
// ‏`--dry-run` لا يزرع ولا يكتب: فلا قفلَ ولا استعادةَ من السجلّ. ويُشغَّل داخلَ تشغيلٍ آخر (‏changed.test.mjs حارسًا
// تحت هذا المشغِّل): لو أخذ القفلَ لوقف، ولو قرأ السجلَّ لـ«استعاد» مُصابَ التشغيل الأب وهو يقيسه.
if (!DRY_RUN) takeLock();
process.on("exit", () => {
  try { if (readFileSync(LOCK, "utf8").trim() === String(process.pid)) rmSync(LOCK); } catch {}
});
// سجلٌّ باقٍ = تشغيلٌ سابقٌ قُتل. والقفلُ في يدنا، فلا أحدَ يزرع الآن. **ولا يُكتب فوق
// الملفّ عميانًا**: بين القتل وهذا التشغيل قد يكون المالكُ حرّره (أو أعاده بـgit) — فيُستعاد
// فقط إن كان ما على القرص **هو المُصابَ نفسَه** بالبايت، وإلّا يُرفَض التشغيلُ ويُسمّى الملفّ.
if (DRY_RUN && existsSync(JOURNAL)) {
  // لا يُستعاد ولا يُحذف (قد يكون لتشغيلٍ حيٍّ يقيس الآن)، لكن يُقال: الشجرةُ قد تحمل مُصابًا، فالاختيارُ منها.
  console.log(`  ⚠️  سجلُّ استعادةٍ باقٍ (${JOURNAL}): تشغيلٌ يعمل أو قُتل — ما يُختار هنا قد يُقرأ من شجرةٍ فيها مُصاب`);
}
if (!DRY_RUN && existsSync(JOURNAL)) {
  let j = null;
  try { j = JSON.parse(readFileSync(JOURNAL, "utf8")); } catch {}
  if (!j || typeof j.file !== "string" || typeof j.data !== "string") {
    // السجلُّ يُكتب كاملًا **قبل** الزرع: سجلٌّ مبتورٌ = قُتل التشغيلُ قبل أن يزرع شيئًا.
    rmSync(JOURNAL);
    console.log("  ↺ سجلُّ استعادةٍ مبتور (قُتل التشغيلُ قبل الزرع) — حُذف");
  } else {
    const target = join(ROOT, j.file);
    const orig = Buffer.from(j.data, "base64");
    const cur = existsSync(target) ? readFileSync(target) : null;
    if (cur && cur.equals(orig)) {
      rmSync(JOURNAL);
    } else if (cur && j.planted && sha(cur) === j.planted) {
      writeFileSync(target, orig);
      rmSync(JOURNAL);
      console.log(`  ↺ استُعيد ${j.file} من مُصاب «${j.id}» الذي بقي مزروعًا من تشغيلٍ قُتل`);
      // ‏`import` يُرفَع فوق هذا كلِّه: وحدةٌ يستوردها المشغِّلُ نفسُه حُمِّلت **مُصابةً** قبل الاستعادة، فهذا
      // التشغيلُ يحكم بالمُصاب (‏`classify`/`runBlocks` في baseline_plan.mjs مثلًا) ويطبع أخضر [TST-08].
      if (j.file.startsWith("tests/meta/") && j.file.endsWith(".mjs") && !j.file.endsWith(".test.mjs")) {
        console.error(`❌ ${j.file} وحدةٌ يستوردها هذا المشغِّل وحُمِّلت مُصابةً قبل استعادتها — استُعيدت الآن، فأعِد التشغيل`);
        process.exit(2);
      }
    } else {
      console.error(`❌ سجلُّ استعادةٍ لمُصاب «${j.id}» في ${j.file}، والملفُّ ${cur ? "تغيّر بعده" : "محذوف"}`
        + ` — لا يُكتب فوقه عميانًا.\n   افحصه يدويًّا (الأصلُ base64 في ${JOURNAL}) ثمّ احذف السجلّ.`);
      process.exit(2);
    }
  }
}

// السجلُّ يُقرأ **بعد** الاستعادة: مُصابٌ في ‏tests/meta/mutants/ (‏`_meta.json` مثلًا) بقي مزروعًا من تشغيلٍ قُتل
// كان يُقرأ قبلها فيُرفَض كلُّ تشغيلٍ بعده ولا يُستعاد، أو يُختار به ما يُقاس.
let spec;
try { spec = loadSpec(ROOT); } catch (e) { console.error(`❌ ${e.message}`); process.exit(2); }

console.log("╔══ [PF-03] حارسُ الحرّاس: عطبٌ مزروعٌ لكلّ حارس ══╗");

// ── قاعدةُ التغطية ───────────────────────────────────────────────────────────────
// تُستخرَج أوامرُ الحرّاس من `tests/run.sh` نفسِه لا من قائمةٍ ثانيةٍ تنجرف.
const runSh = readFileSync(join(ROOT, "tests", "run.sh"), "utf8");
const guardsInRun = new Set();
// المسارُ في `run.sh` مكتوبٌ بمتغيّرَي صدفة، فيُحلَّان هنا. و**تُستثنى الطبقةُ الحيّة**
// (`*.live.mjs` و`launch.mjs` و`run.mjs`): تشترط نسخةً مشحونةً وإطلاقَ تطبيق، فزرعُ عطبٍ
// لها يعني بناءً كاملًا لكلّ مُصاب — والمُصابُ الذي لا يُشغَّل ليس تغطية.
const RESOLVE = { "$HERE": "tests" };
for (const m of runSh.matchAll(/"(\$HERE)\/([\w./-]+\.(?:py|mjs|cjs|js))"/g)) {
  const rel = `${RESOLVE[m[1]]}/${m[2]}`;
  if (/\.live\.mjs$|\/(launch|run)\.mjs$/.test(rel)) continue;
  if (rel.includes("/..")) continue;
  guardsInRun.add(rel);
}
// **وحلقةُ اختبارات الامتدادات ليست في هذا الشكل** (`run.sh`: `cd "$_ext" && node --test`)،
// فكانت تسقط من العدّ كلَّها: أيُّ اختبارِ وحدةٍ يُكتَب في `extensions/*` يقع **خارج** حارس
// الحرّاس ولا يشتكي أحد. والحارسُ هنا **الأمرُ لا الملفّ**: `node --test` واحدٌ لكلّ امتداد،
// فالتغطيةُ أن يحمل الامتدادُ مُصابًا واحدًا على الأقلّ يُثبِت أنّ سويّتَه تُشغَّل وترى —
// لا مُصابًا لكلّ ملفِّ اختبارٍ من الأربعة والعشرين (ذاك عدٌّ لا قياس).
const extDirs = [];
for (const m of runSh.matchAll(/for _ext in (.+); do/g)) {
  for (const tok of m[1].matchAll(/"([^"]+)"/g)) {
    const rel = tok[1]
      .replace("$HERE/../", "")
      .replace("$HERE/", "tests/");
    if (rel.startsWith("extensions/")) extDirs.push(rel);
  }
}
for (const d of extDirs) guardsInRun.add(d);

// مُصابٌ على ملفٍّ داخل امتدادٍ يُغطّي أمرَ `node --test` الخاصَّ به، ومُصابُ منصّةٍ لا يُغطّي (‏coveredGuards [T196]).
const covered = coveredGuards(spec.mutants, extDirs);
const declaredUncovered = new Map((spec.uncovered || []).map(u => [u.guardFile, u.why]));
let rc = 0;

const missing = [...guardsInRun].filter(g => !covered.has(g) && !declaredUncovered.has(g)).sort();
if (missing.length) {
  rc = 1;
  console.log(`\n  ❌ حرّاسٌ بلا مُصابٍ وبلا إعلان (${missing.length}):`);
  for (const g of missing) console.log(`     ${g}`);
  console.log(`     أضِف مُصابًا في ${SPEC_DIR}/<guardFile>.json (ثمّ python tests/meta/mutants_spec.py --fix يضعه في موضعه)، أو أعلِنه في \`uncovered\` (في ${SPEC_DIR}/_meta.json) بسببٍ مكتوب.`);
}
// وإعلانٌ صار باطلًا (الحارسُ غُطِّي، أو زال من run.sh) يُفشِل كذلك.
for (const [g] of declaredUncovered) {
  if (covered.has(g)) { rc = 1; console.log(`  ❌ ${g}: مُعلَنٌ «بلا مُصاب» وله مُصابٌ — احذف سطرَ الإعلان.`); }
  else if (!guardsInRun.has(g)) { rc = 1; console.log(`  ❌ ${g}: مُعلَنٌ وليس في run.sh — إعلانٌ عن حارسٍ زائل.`); }
}
// ‏`requires`: مُصابٌ يزرع في `.upstream` — أو يحتاجها ليخضرّ حارسُه على الشجرة السليمة — يُعلن
// ذلك، فيُعرَض حيث تغيب «لم يُزرَع (مُعلَن)» لا ❌ كاذبًا يُعوِّد القارئَ تجاهلَ الأحمر. ولا
// يُقبَل إلّا مسارٌ تحت `.upstream`: ملفٌّ مودَعٌ غائبٌ عطبٌ لا ظرف، فلا يُعفى بإعلان.
// ولا يُعفي مُصابًا على ملفٍّ مودَعٍ إلّا وحارسُه يطلب المنبعَ صراحةً (`--require-upstream`):
// وإلّا كفى سطرُ `"requires": ".upstream"` ليُدفَن مُصابٌ ينجو منه حارسُه — والمنبعُ غائبٌ
// حيث يُشغَّل الحزامُ عادةً — فيصير التخطّي الصامتُ نفسُه في طبقة الحرّاس.
const isUp = p => p === ".upstream" || p.startsWith(".upstream/");
const reqList = m => (m.requires === undefined ? [] : Array.isArray(m.requires) ? m.requires : [m.requires]);
for (const m of spec.mutants) {
  const req = reqList(m);
  for (const r of req) {
    const ok = typeof r === "string" && r === posix.normalize(r) && !r.split("/").includes("..") && isUp(r);
    if (!ok) { rc = 1; console.log(`  ❌ ${m.id}: \`requires\` = ${JSON.stringify(r)} — لا يُقبَل إلّا مسارٌ مطبَّعٌ تحت .upstream/`); }
  }
  if (isUp(m.file)) {
    if (!req.length) { rc = 1; console.log(`  ❌ ${m.id}: يزرع في ${m.file} بلا \`requires\` — يُرى ❌ كاذبًا حيث تغيب .upstream`); }
    else if (!req.some(r => typeof r === "string" && (m.file === r || m.file.startsWith(r + "/")))) { rc = 1; console.log(`  ❌ ${m.id}: يزرع في ${m.file} و\`requires\` لا يسمّي ما يحويه`); }
  } else if (req.length && !m.guard.includes("--require-upstream")) {
    rc = 1; console.log(`  ❌ ${m.id}: \`requires\` على ملفٍّ مودَع (${m.file}) وحارسُه لا يطلب المنبع (--require-upstream) — إعفاءٌ بلا سبب`);
  }
}
console.log(`\n  تغطية: ${covered.size} مُغطًّى · ${declaredUncovered.size} مُعلَن · من ${guardsInRun.size} حارسًا في run.sh`);

// ── أقسامُ حارس الموقع: لكلّ قسمٍ مُصابٌ يبلغ مسارَ فشله، أو إعلانٌ بسببٍ مكتوب ──
// الحارسُ واحدٌ في run.sh وأقسامُه أربعون ونيّف: مُصابٌ واحدٌ يكفي لـ«الحارسُ مُغطًّى»
// وأكثرُ الأقسام لم يمرّ أحدٌ بمسار فشلها (قِيس: 21 من 44). فكلُّ مُصابٍ يحمل `sec`،
// اسمَ القسم الذي يُحمِّره، ويُشترط هنا ساكنًا — قبل أيّ زرع — ألّا يبقى قسمٌ بلا أحدهما.
// وأنّ المُصابَ يُحمِّر قسمَه فعلًا يُقاس وقتَ زرعه: حارسُه يُشغَّل مُتتبَّعًا (‏`runTraced` أدناه).
const SITE_GUARD = "tests/docs/check_site.py";
{
  const src = readFileSync(join(ROOT, SITE_GUARD), "utf8");
  const i = src.indexOf("SECTIONS = [");
  const sections = i < 0 ? [] : [...src.slice(i, src.indexOf("\n]", i)).matchAll(/\.(s\d\d_\w+)/g)].map(m => m[1]);
  if (!sections.length) { rc = 1; console.log(`  ❌ لم أقرأ SECTIONS من ${SITE_GUARD} — تغيّرت صيغتُها؛ يُحدَّث هذا الفحص.`); }
  const known = new Set(sections);
  const bySec = new Map();
  for (const m of spec.mutants.filter(m => m.sec)) {
    if (!m.guard.includes("check_site")) { rc = 1; console.log(`  ❌ ${m.id}: \`sec\` على مُصابٍ لا يحرسه ${SITE_GUARD}.`); }
    else if (!known.has(m.sec)) { rc = 1; console.log(`  ❌ ${m.id}: \`sec\` = ${m.sec} ليس قسمًا في SECTIONS.`); }
    bySec.set(m.sec, (bySec.get(m.sec) || 0) + 1);
  }
  const declaredSec = new Map();
  for (const u of spec.uncoveredSections || []) {
    if (declaredSec.has(u.section)) { rc = 1; console.log(`  ❌ ${u.section}: مُعلَنٌ «بلا مُصاب» مرّتين.`); }
    if (!(u.why || "").trim()) { rc = 1; console.log(`  ❌ ${u.section}: إعلانٌ بلا سببٍ مكتوب.`); }
    declaredSec.set(u.section, u.why);
  }
  const bare = sections.filter(s => !bySec.has(s) && !declaredSec.has(s));
  if (bare.length) {
    rc = 1;
    console.log(`\n  ❌ أقسامٌ في حارس الموقع بلا مُصابٍ وبلا إعلان (${bare.length}):`);
    for (const s of bare) console.log(`     ${s}`);
    console.log(`     أضِف مُصابًا يحمل \`sec\`، أو أعلِنه في \`uncoveredSections\` (في ${SPEC_DIR}/_meta.json) بسببٍ مكتوب.`);
  }
  for (const [s] of declaredSec) {
    if (bySec.has(s)) { rc = 1; console.log(`  ❌ ${s}: مُعلَنٌ «بلا مُصاب» وله مُصاب — احذف سطرَ الإعلان.`); }
    else if (!known.has(s)) { rc = 1; console.log(`  ❌ ${s}: مُعلَنٌ وليس في SECTIONS — إعلانٌ عن قسمٍ زائل.`); }
  }
  // والفروعُ المتروكة بلا مُصاب (‏`uncoveredBranches`) تُسجَّل بنصّ رسالتها لا برقم سطرها، فلا
  // يُعاد الجدالُ فيها عند كلّ قسمٍ جديد. وإعلانٌ زال نصُّه من الحارس أو قسمُه من SECTIONS يحمرّ.
  const gdir = join(ROOT, "tests", "docs", "site_guard");
  const gsrc = readdirSync(gdir).filter(f => f.endsWith(".py") && f !== "catalog.py").sort().map(f => readFileSync(join(gdir, f), "utf8")).join("\n");
  for (const b of spec.uncoveredBranches || []) {
    if (!known.has(b.section)) { rc = 1; console.log(`  ❌ فرعٌ مُعلَن في قسمٍ ليس في SECTIONS: ${b.section}`); }
    if (!(b.why || "").trim()) { rc = 1; console.log(`  ❌ فرعٌ مُعلَن بلا سبب: ${b.section} «${b.expect}»`); }
    if (!b.expect || !gsrc.includes(b.expect)) { rc = 1; console.log(`  ❌ فرعٌ مُعلَن زال نصُّه من الحارس: ${b.section} «${b.expect}»`); }
  }
  console.log(`  أقسامُ الموقع: ${bySec.size} مُغطًّى · ${declaredSec.size} مُعلَن · من ${sections.length}` +
              ` · ${(spec.uncoveredBranches || []).length} فرعًا متروكًا بسببه`);
}

// ── المُصابات ────────────────────────────────────────────────────────────────────
// اختيارُ سطور الفشل (`failureText`) وتطبيعُ التفريغ في `dump_norm.mjs` — دوالُّ نقيّةٌ
// يحرسها اختبارُ وحدتها، لأنّ هذا الملفّ لا يُشغَّل من داخل نفسه (القفل).
// ‏`r.status ?? 1` كان يقرأ انقضاءَ المهلة والقتلَ بإشارةٍ **أحمرَ** — فمُصابٌ علِق حارسُه
// يُحسَب «أمسكه الحارس». فالمهلةُ والإشارةُ خطأٌ تشغيليٌّ صريح.
const NO_PYC = join(tmpdir(), `mihrab-no-pyc-${process.pid}`);
// ‏[TST-09] الحارسُ يُشغَّل عبر ‏tree_run.mjs: مهلتُه تقتل شجرتَه كلَّها لا غلافَه وحده (يتيمٌ كان يعدّل الشجرة بعد
// أن نعيدها وننتقل). ومهلةُ spawnSync هنا احتياطٌ أكبرُ منها، و‏maxBuffer كبيرٌ: تجاوزُ الافتراض (ميغابايت) كان
// يقتل الغلافَ وحده هو الآخر (‏ENOBUFS — مراجعةُ الشيفرة).
const TREE_RUN = join(HERE, "tree_run.mjs");
// (النتيجةُ ‏`g` لا ‏`r`: تُسنَد من ‏TREE_RUN المأخوذِ من ‏HERE، وفحصُ [TST-02] يتتبّع الاسمَ في الملفّ كلِّه.)
const runGuard = (cmd, env) => {
  const g = spawnSync(process.execPath, [TREE_RUN, String(TIMEOUT.seconds), cmd], { cwd: ROOT, encoding: "utf8",
    timeout: (TIMEOUT.seconds + 120) * 1000, maxBuffer: 64 * 1024 * 1024, windowsHide: true,
    // ‏PYTHONDONTWRITEBYTECODE: مُصابٌ بطولِ الأصل نفسِه (`_fail(e)`↔`continue`) يُرَدّ في الثانية
    // نفسِها، فيطابق `.pyc` المُصابِ الأصلَ مَوعدًا وحجمًا ويُحمَّل بدلَه — قِيس: حارسٌ أحمرُ على السليم.
    // ‏PYTHONPYCACHEPREFIX: وذاك يمنع الكتابةَ لا القراءة — `.pyc` مسمومٌ في `__pycache__` تركه حزامٌ
    // قبل هذا أو تشغيلٌ يدويٌّ أثناءه يُحمَّل بعدُ (قِيس: 8/9 على السليم حتّى يُحذَف). فالبايتكودُ
    // يُطلَب في مجلّدٍ لا يوجد، فلا يُقرأ ما في الشجرة ولا يُكتَب شيء.
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1", PYTHONPYCACHEPREFIX: NO_PYC, ...(env || {}) } });
  const out = (g.stdout || "") + (g.stderr || "");
  const said = readTreeRun(g.stderr);
  // يتيمٌ يحمل الأنابيبَ بعد خروج الغلاف: لا يُرى ولا يُقتل، وقد عدّل الشجرة — لا يُنتقَل إلى المُصاب التالي.
  // الرميُ يمرّ بـ`finally` الزرع (يُعاد الملفّ ويُتحقَّق منه) ثمّ يُسقط الجولة.
  if (said === "orphan") {
    throw new Error(`حارسٌ ترك عمليّةً حيّةً بعد خروجه (${cmd}) — أُوقفت الجولة: الشجرةُ قد عُدِّلت، فقارنها (git status) قبل أيّ تشغيل`);
  }
  // الانقطاعُ يُسمّي المهلةَ وعلمَها: ‏`ETIMEDOUT` وحده لا يقول إنّ الحارس بطيءٌ لا عالق، ولا كيف يُعاد.
  if (said === "timeout" || g.error?.code === "ETIMEDOUT") return { code: null, out, why: `ETIMEDOUT بعد ${TIMEOUT.seconds} ثانية — ارفعها بـ--timeout <ثوانٍ>` };
  if (g.error || g.signal) return { code: null, out, why: g.error ? g.error.code || g.error.message : `إشارة ${g.signal}` };
  return { code: g.status, out };
};

// مُصابٌ يحمل `sec` يُشغَّل حارسُه مُتتبَّعًا (‏`MIHRAB_GUARD_TRACE`، انظر `site_guard/core.py`):
// يُكتب لكلّ فشلٍ قسمُه ونوعُه، فيُشترط أن يكون القسمُ المعلَن بينها، عطبًا أو إيقافًا لا انهيارًا.
const TRACE = join(tmpdir(), `mihrab-guard-trace-${process.pid}.json`);
const runTraced = (cmd) => {
  rmSync(TRACE, { force: true });
  const r = runGuard(cmd, { MIHRAB_GUARD_TRACE: TRACE });
  try { r.trace = JSON.parse(readFileSync(TRACE, "utf8")); } catch { r.trace = null; }
  rmSync(TRACE, { force: true });
  return r;
};
// ‏`secMiss` (حكمُ القسم المعلَن) و`classify` (الحكمُ على تشغيلٍ مزروع) في `baseline_plan.mjs` [TST-08].

// ── ‏`--changed`: ما يمسّه التغيير [TST-07] ──
const BIG = 64 * 1024 * 1024;
// ‏(أسماءُ نتائج spawnSync هنا ليست `r`: فحصُ [TST-02] يتتبّع اسمًا أُسنِد من `HERE` في الملفّ كلِّه، فـ`r`
//  من `join(HERE, …)` كان يجعل `r.split("/")` في فحص `requires` صعودًا.)
const git = (args, what) => {
  const out = spawnSync("git", args, { cwd: ROOT, encoding: "utf8", maxBuffer: BIG });
  if (out.status !== 0) { console.error(`❌ --changed: ${what} — git ${args.join(" ")}: ${(out.stderr || out.error?.message || "").trim()}`); process.exit(2); }
  return out.stdout;
};
const gitShow = obj => {
  const out = spawnSync("git", ["show", obj], { cwd: ROOT, encoding: "utf8", maxBuffer: BIG });
  return out.status === 0 ? out.stdout : null;
};
// ما يستورده الحارسُ محلّيًّا: Python بـ`guard_deps.py` (دفعةً واحدة، وفقط إن تغيّر ملفُّ ‎.py‎ أصلًا)،
// وJS بتتبّع `import`/`require` النسبيّ. وما يُقرأ بمساره لا يُرى — ولذا التغذيةُ لا الإثبات.
const depsResolver = (changed, guardFiles) => {
  const anyPy = [...changed].some(p => p.endsWith(".py"));
  let py = null;
  const pyDeps = gf => {
    if (!anyPy) return [];
    if (!py) {
      const want = [...new Set(guardFiles.filter(g => g.endsWith(".py") && existsSync(join(ROOT, g))))];
      const dep = spawnSync(process.platform === "win32" ? "python" : "python3", [join(HERE, "guard_deps.py"), ...want],
        { cwd: ROOT, encoding: "utf8", maxBuffer: BIG, env: { ...process.env, PYTHONIOENCODING: "utf-8" } });
      if (dep.status !== 0) { console.error(`❌ --changed: guard_deps.py خرج ${dep.status} (خطأُ صياغةٍ في حارس؟): ${(dep.stderr || "").trim().split("\n").slice(-3).join(" | ")}`); process.exit(2); }
      py = JSON.parse(dep.stdout);
    }
    return py[gf] || [];
  };
  const jsDeps = gf => {
    const seen = new Set(), todo = [gf];
    while (todo.length) {
      const f = todo.pop();
      let src;
      try { src = readFileSync(join(ROOT, f), "utf8"); } catch { continue; }
      for (const s of jsImports(src)) {
        const b = posix.normalize(posix.join(posix.dirname(f), s));
        const hit = [b, b + ".mjs", b + ".js", b + ".cjs"].find(c => statSync(join(ROOT, c), { throwIfNoEntry: false })?.isFile());
        if (hit && hit !== gf && !seen.has(hit)) { seen.add(hit); todo.push(hit); }
      }
    }
    return [...seen];
  };
  // وحارسُ الصدفة (‏`.sh`) لا تُتبَع مستورداتُه: يُختار حين يتغيّر هو وحده.
  return gf => /\.[mc]?js$/.test(gf) ? jsDeps(gf) : gf.endsWith(".py") ? pyDeps(gf) : [];
};
// ‏`--guard` قبل `--changed` وتوقّفِه: الترتيبُ في `planChanged` (‏changed.mjs) ويُختبَر هناك.
const byGuard = byGuardFilter(spec.mutants, GUARD);
let changedSel = null;
if (CHANGED) {
  const { mb, changed } = changedPaths(a => git(a, `التغييرُ منذ ${CHANGED}`), CHANGED);
  // أساسٌ قديم يُخفي ما دُمج بعده فيُختار ما ليس من تغييرك: آخرُ جلبٍ (لأيّ بعيد) أقدمُ من يوم ⇒ تنبيهٌ تقريبيّ.
  const gdir = git(["rev-parse", "--git-common-dir"], "مجلّد git").trim();
  const st = statSync(join(posix.isAbsolute(gdir) || /^[A-Za-z]:/.test(gdir) ? "" : ROOT, gdir, "FETCH_HEAD"), { throwIfNoEntry: false });
  if (!st || Date.now() - st.mtimeMs > 24 * 3600 * 1000)
    console.log(`  ⚠️  آخرُ git fetch ${st ? "قبل أكثرَ من يوم" : "غيرُ معروف"} — ${CHANGED} قد لا يكون حاليًّا (تقريبيّ)`);
  let baseMuts;
  try { baseMuts = specAt(a => git(a, "سجلُّ المُصابات عند الأساس"), gitShow, mb, { dir: SPEC_DIR, meta: META, legacy: LEGACY }); }
  catch (e) { console.error(`❌ --changed: ${e.message}`); process.exit(2); }
  const base = new Map(baseMuts.map(m => [m.id, m]));
  const plan = planChanged({ mutants: spec.mutants, guard: GUARD, base, changed, allowFull: ALLOW_FULL,
    depsFor: gfs => depsResolver(changed, gfs) });
  if (plan.noMatch) {
    console.log(`\n  ❌ لا مُصابَ يطابق المرشِّح (--guard ${GUARD})`);
    process.exit(2);
  }
  const { picked, stop } = plan;
  console.log(`\n  ‏--changed ${CHANGED} (منذ ${mb.slice(0, 7)}، ${changed.size} ملفًّا تغيّر): ${picked.length} من ${plan.scoped.length} مُصابًا${GUARD ? " (بعد --guard " + GUARD + ")" : ""}`);
  const reasons = new Map();
  for (const p of picked) { const k = p.why.split(" ")[0]; reasons.set(k, (reasons.get(k) || 0) + 1); }
  for (const [k, n] of reasons) console.log(`     ${k}: ${n}`);
  if (stop) {
    console.log("\n  ⏸️  حارسٌ تغيّر هو أو ما يستورده، فيُختار كلُّ مُصاباته:");
    for (const [g, n] of stop) console.log(`     ${g}: ${n} مُصابًا`);
    console.log("     شغّلها بـ--allow-full-guard (ومُصابُ حارس L0 ‏~3 د)، أو ضيّق بـ--guard.");
    process.exit(2);
  }
  changedSel = new Set(picked.map(p => p.m.id));
}

const inScope = byGuard.filter(m => (!ONLY || m.id === ONLY) && (!changedSel || changedSel.has(m.id))
  && (!PLATFORM_ONLY || onlyHere(m, process.platform)));
const selected = SHARD ? shardOf(inScope, SHARD) : inScope;
selectedIds = selected.map(m => m.id);
if (SHARD && inScope.length && !selected.length) {
  console.log(`\n╚══ ❌ الحصّةُ ${SHARD.i}/${SHARD.n} فارغة: اختير ${inScope.length} مُصابًا وحدَها — قلّل الحصص ══╝`);
  process.exit(2);
}
if (CHANGED && !selected.length) {
  // لا مُصابَ يمسّه التغيير: ليس خطأً، ولا أخضرَ أيضًا — لم يُقَس شيء.
  console.log(`\n╚══ ⏭️  لا مُصابَ يمسّه التغيير${GUARD ? " مع --guard " + GUARD : ""}${PLATFORM_ONLY ? " و--platform-only على " + process.platform : ""} — لم يُقَس شيء${rc ? "، وتغطيةٌ ناقصةٌ أعلاه" : ""} ══╝`);
  process.exit(rc);
}
if ((ONLY || GUARD || PLATFORM_ONLY) && !selected.length) {
  // مرشِّحٌ لا يطابق شيئًا كان يطبع اللافتةَ الخضراء ويخرج بـ0 — أخضرُ لم يقِس شيئًا.
  const f = [ONLY && "--only " + ONLY, GUARD && "--guard " + GUARD,
    PLATFORM_ONLY && "--platform-only على " + process.platform].filter(Boolean).join(" و");
  console.log(`\n  ❌ لا مُصابَ يطابق المرشِّح (${f})`);
  process.exit(2);
}
if (DRY_RUN) {
  for (const id of selectedIds) console.log(`  · ${id}`);
  console.log(`\n╚══ ⏭️  ‏--dry-run: ${selected.length} مُصابًا مختارًا — لم يُزرَع شيءٌ ولم يُقَس${rc ? "، وتغطيةٌ ناقصةٌ أعلاه" : ""} ══╝`);
  process.exit(rc);
}
// المساراتُ تُطبَّع ليُقارَن ما يُكتب بين مجلّدَي عملٍ مختلفين (انظر `dump_norm.mjs`).
const norm = makeNorm(ROOT, tmpdir());
const dump = (m, text) => {
  if (!DUMP) { return; }
  mkdirSync(DUMP, { recursive: true });
  writeFileSync(join(DUMP, m.id + ".txt"), norm(text).trimEnd() + "\n", "utf8");
};
// ولكلّ فرعٍ يتخطّى المُصابَ ملفُّه أيضًا: لا يُزرَع اليومَ ما زُرع أمس (وسمٌ صار يتكرّر بعد
// تغييرٍ ما) والتفريغان «متطابقان» لأنّ أحدهما لم يُكتب.
const skip = (m, why) => dump(m, `‹لم يُزرَع: ${why}›`);

// وتحت `MIHRAB_REQUIRE_UPSTREAM=1` — حيث المنبعُ مفروضٌ حاضرًا — غيابُه فشلٌ لا تخطٍّ.
const REQUIRE_UP = (process.env.MIHRAB_REQUIRE_UPSTREAM || "").trim() === "1";
const needs = [];
const otherOs = [];  // ‏`platform` غيرُ هذه المنصّة [T196]: يُقاس حيث هي
// بصمةُ الشجرة بين التشغيلات [TST-08]: ما يتركه تشغيلٌ في الشجرة (ملفٌّ جديد، أو محتوًى تغيّر في ملفٍّ معدَّلٍ
// أو غيرِ متتبَّع، أو ملفٌّ متجاهَلٌ جديدٌ أو محذوف) يُعيد الأساسَ قبل المُصاب التالي. ‏`--no-optional-locks`: ‏`git
// status` لا يكتب الفهرس. و`--untracked-files=all`: الملفُّ الجديدُ داخل مجلّدٍ غيرِ متتبَّعٍ أو متجاهَلٍ يُرى بمفرده
// (كلفتُه: ‏0.16 ث في مجلّد عمل، و0.7 في نسخةٍ فيها build/.toolchain — دون الحارس الواحد). ومجلّدُ
// التفريغ — إن كان في الشجرة — يُستثنى: ملفُّ كلِّ مُصابٍ فيه جديد، بلا أثرٍ من الحارس.
// (داخلَ الجذر أم لا بالبادئة لا بمسارٍ نسبيٍّ يبدأ بالصعود: فحصُ [TST-02] يمنع الصعودَ نصًّا.)
const dumpAbs = DUMP ? resolve(DUMP) : null;
const dumpRel = dumpAbs && dumpAbs.toLowerCase().startsWith((ROOT + sep).toLowerCase())
  ? relative(ROOT, dumpAbs).split(sep).join("/") : null;
const SITE_MARK = join(ROOT, "site", "public", ".mihrab-site-build");
const fingerprint = () => {
  const st = spawnSync("git", ["--no-optional-locks", "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignored=traditional"],
    { cwd: ROOT, encoding: "utf8", maxBuffer: BIG });
  if (st.status !== 0) { console.log(`  ❌ بصمةُ الشجرة: git status خرج ${st.status}: ${(st.stderr || "").trim()}`); process.exit(2); }
  return fingerprintOf(st.stdout, { ignore: dumpRel ? [dumpRel] : [],
    extra: existsSync(SITE_MARK) ? "site-mark" : "",
    hash: rel => entryHash(join(ROOT, rel)), fold: process.platform === "win32" });
};
const ctx = new Map();  // ‏id ⇒ { file, origBuf, original }: ما قرأه prepare ليزرع فيه plant
const io = {
  note: text => console.log(`\n  ${text}`),
  prepare: m => {
    if (elsewhere(m, process.platform)) {
      otherOs.push(m.id);
      console.log(`  ⏭️  ${m.id}: يُقاس على ${m.platform} وحدَه، فلم يُزرَع هنا (مُعلَن)`);
      skip(m, `يُقاس على ${m.platform}`);
      return false;
    }
    const absent = reqList(m).filter(r => typeof r !== "string" || !existsSync(join(ROOT, r)));
    if (absent.length) {
      if (REQUIRE_UP) { rc = 1; console.log(`  ❌ ${m.id}: يحتاج ${absent.join("، ")} والمنبعُ مطلوب (MIHRAB_REQUIRE_UPSTREAM=1)`); skip(m, "منبعٌ مطلوبٌ غائب"); return false; }
      needs.push(m.id);
      console.log(`  ⏭️  ${m.id}: يحتاج ${absent.join("، ")} — غائبٌ هنا، فلم يُزرَع (مُعلَن)`);
      skip(m, `يحتاج ${absent.join("، ")}`);
      return false;
    }
    const file = join(ROOT, m.file);
    if (!existsSync(file)) { console.log(`  ❌ ${m.id}: لا ملفَّ ${m.file}`); skip(m, "لا ملفّ"); rc = 1; return false; }

    // **المقارنةُ بالبايت لا بالنصّ المفكوك**: ملفٌّ ليس UTF-8 صالحًا يُتلَف بالفكّ ثمّ الكتابة
    // (‏U+FFFD) وتتطابق بصمتا النصّين المفكوكين فيمرّ الإتلافُ صامتًا.
    const origBuf = readFileSync(file);
    const original = origBuf.toString("utf8");
    if (!Buffer.from(original, "utf8").equals(origBuf)) {
      console.log(`  ❌ ${m.id}: ${m.file} ليس UTF-8 صالحًا — لا يُزرَع فيه`); skip(m, "ليس UTF-8"); rc = 1; return false;
    }

    // **الوسمُ يجب أن يكون فريدًا**: وسمٌ متكرّرٌ يُصيب موضعًا لم يُقصَد، فيحمرّ الحارسُ
    // لسببٍ آخرَ ويُقرَأ ذلك نجاحًا للمُصاب — أخضرُ كاذبٌ داخل حارس الحرّاس نفسِه.
    const n = original.split(m.old).length - 1;
    if (n !== 1) { console.log(`  ❌ ${m.id}: الوسمُ ورد ${n} مرّةً لا مرّةً واحدة — مُصابٌ لا يُوثَق به`); skip(m, `الوسمُ ورد ${n} مرّة`); rc = 1; return false; }
    ctx.set(m.id, { file, origBuf, original });
    return true;
  },
  baseline: cmd => runGuard(cmd),
  baseRed: (m, base) => {
    // (١) حارسٌ أحمرُ أصلًا «ينجح» في كلّ مُصاب: القياسُ لا يقع.
    console.log(`  ❌ ${m.id}: الحارسُ أحمرُ على الشجرة السليمة (${base.code === null ? base.why : "خرج " + base.code}) — لا يُقرأ مُصابٌ بعده`);
    // **ولماذا احمرّ**: بلا هذا السطر تكون الرسالةُ بلاغًا لا تشخيصًا — والقارئُ يُشغّل
    // الحارسَ يدويًّا فيجده أخضرَ (وقعنا فيه) فيظنّه شبحًا، وهو غالبًا حالةٌ عابرةٌ خلّفها
    // مُصابٌ سابق (وسطرُ «↻ الأساسُ يُعاد بعد …» قبله يسمّيه). سببُ الاحمرار يُقال هنا حيث وقع.
    // وحارسٌ يحمرّ بلا علامةِ فشلٍ (‏`sys.exit("…")` مثلًا) لا يُترك سطرُه فارغًا: الذيلُ بديلًا.
    const bfl = failureText(base.out).split("\n").filter(l => l.trim());
    console.log("       " + (bfl.length ? bfl.slice(0, 3) : tail(base.out)).join("\n       "));
    skip(m, "الأساسُ أحمر\n" + dumpText(base)); rc = 1;
  },
  plant: m => {
    const { file, origBuf, original } = ctx.get(m.id);
    ctx.delete(m.id);
    // سجلُّ الاستعادة يُكتب **قبل** الزرع: قتلٌ قسريٌّ أو Ctrl-C (الحلقةُ متزامنةٌ فلا يعمل
    // معالجُ إشارة) يترك المُصابَ مزروعًا، والتشغيلُ التالي يستعيده من هنا قبل أيّ شيء.
    // و`planted` بصمةُ المُصاب: الاستعادةُ لا تقع إلّا إن كان ما على القرص هو المُصابَ نفسَه.
    // ⚠️ **البديلُ دالّةٌ لا سلسلة.** `String.replace` يفسّر `$&` و`` $` `` و`$'`
    //    و`$1` في سلسلة البديل. ومُصابٌ ينتهي بـ`$'` — وهو شائعٌ في تعابيرَ نمطيّةٍ
    //    مثل `\r?$'` — كان يُحقَن معه **كلُّ ما بعد الموضع من الملفّ** مكرَّرًا.
    //    فلا يحمرّ الحارسُ المقصود بل غيرُه، ويُقرَأ ذلك «حمِر لسببٍ آخر»: تشخيصٌ
    //    يوجّه الاتّهامَ إلى المُصاب وإلى الحارس، والعطبُ في أداة الزرع.
    //    والدالّةُ تُعطِّل هذا التفسير كلَّه.
    const mutated = original.replace(m.old, () => m.new);
    writeFileSync(JOURNAL, JSON.stringify({ id: m.id, file: m.file, data: origBuf.toString("base64"),
      planted: sha(Buffer.from(mutated, "utf8")) }));
    try {
      writeFileSync(file, mutated, "utf8");
      return m.sec ? runTraced(m.guard) : runGuard(m.guard);
    } finally {
      writeFileSync(file, origBuf);
      if (!readFileSync(file).equals(origBuf)) {
        console.log(`  ❌ ${m.id}: **لم تُستعَد الشجرة** (${m.file}) — النسخةُ السليمةُ في ${JOURNAL}`);
        process.exit(2);
      }
      rmSync(JOURNAL, { force: true });
    }
  },
  judge: (m, res) => {
    dump(m, dumpText(res));
    const { outcome, miss } = classify(res, m);
    if (outcome === "timeout") {
      console.log(`  ❌ ${m.id}: الحارسُ لم ينتهِ (${res.why}) — لا يُقرأ أحمرَ`);
    } else if (outcome === "survived") {
      console.log(`  ❌ ${m.id}: العطبُ مزروعٌ والحارسُ **أخضر** — لا يحرس ما يدّعي (${m.file})`);
      moduleHint(m);
    } else if (outcome === "other") {
      console.log(`  ❌ ${m.id}: حمِر لكن **لسببٍ آخر** — لم يُذكَر «${m.expect}» في سطور الفشل`);
      const fl = failureText(res.out).split("\n").filter(l => l.trim());
      console.log("       " + (fl.length ? fl.slice(0, 3) : tail(res.out)).join("\n       "));
      moduleHint(m);
    } else if (outcome === "secmiss") {
      // أحمرُ بنصّه، لكن لا في القسم الذي يُعلنه `sec` — أو انهار الحارسُ في الطريق.
      console.log(`  ❌ ${m.id}: لا يُحمِّر قسمَه ${m.sec} — ${miss}`);
    } else {
      console.log(`  ✅ ${m.id.padEnd(26)} ${m.guardFile} يحمرّ على «${m.expect}»${m.sec ? " في " + m.sec.slice(0, 3) : ""}`);
    }
    if (outcome !== "killed") rc = 1;
    return outcome;
  },
  fingerprint,
};
const { runs, baselines, planted, baseReds } = runBlocks(groupByGuard(selected), io, { each: BASELINE_EACH });
// والطريقةُ القديمة: أساسٌ لكلّ مُصابٍ زُرع، ولكلّ مُصابٍ احمرّ أساسُه فلم يُزرَع.
console.log(`\n  ⏱️  ${runs} تشغيلًا للحرّاس (${baselines} منها على الشجرة السليمة، ${planted} مزروعًا)` +
  (BASELINE_EACH ? " — ‏--baseline-each" : ` — وأساسٌ لكلّ مُصابٍ كان ${2 * planted + baseReds}`) + ` · ${selected.length} مُصابًا مختارًا`);

// ── وتُعاد الشجرةُ المبنيّةُ لا المصدرُ وحدَه ──
// المصدرُ يُستعاد بعد كلّ مُصاب، لكنّ `check_site.py` يبني `site/public/` **من المُصاب**
// فيبقى المخرَجُ في حالة آخرِ عطبٍ مزروع (قِيس: صفحةُ التنزيل تقول ‎194‎ بعد مُصاب
// `site-size-binary-mb`). ومن نشر بعدها بلا بناءٍ — أو قاس بالعين — قاس العطب.
// فيُعاد البناءُ مرّةً في النهاية إن شُغِّل مُصابٌ حارسُه حارسُ الموقع.
const touchedSite = selected.some(m => m.guard.includes("check_site.py"));
if (touchedSite) {
  const py = process.platform === "win32" ? "python" : "python3";
  const b = spawnSync(py, ["site/build.py"], { cwd: ROOT, encoding: "utf8", timeout: 600_000,
    env: { ...process.env, PYTHONIOENCODING: "utf-8" } });
  if (b.status === 0) console.log("\n  ↻ أُعيد بناءُ site/public/ من المصدر السليم");
  else { console.log(`\n  ❌ تعذّرت إعادةُ بناء site/public/ (خرج ${b.status}) — المخرَجُ في حالة آخرِ مُصاب`); rc = rc || 1; }
}

if (otherOs.length) console.log(`\n  ⏭️  لم يُزرَع لأنّه لمنصّةٍ أخرى: ${otherOs.length} — ${otherOs.join("، ")}`);
if (needs.length) console.log(`\n  ⏭️  لم يُزرَع لغياب \`.upstream\`: ${needs.length} — يُقاس حيث المنبعُ حاضر: ${needs.join("، ")}`);
// مُتخطًّى لغياب المنبع أو لأنّه لمنصّةٍ أخرى: لم يُقَس، ويُعدّ كذلك في كلّ خلاصة.
const unplanted = needs.length + otherOs.length;
if (unplanted) {
  // مرشِّحٌ كلُّ ما اختاره مُتخطًّى أخضرُ لم يقِس شيئًا — كالمرشِّح الذي لا يطابق شيئًا.
  if (unplanted === selected.length) {
    const where = [...new Set(spec.mutants.filter(m => otherOs.includes(m.id)).map(m => m.platform))];
    console.log(`\n╚══ ⏭️  لم يُزرَع مُصابٌ واحد — لا يُقرأ أخضرَ${where.length ? ` (يُقاس على ${where.join("، ")})` : ""} ══╝`);
    process.exit(2);
  }
}
// ‏`--changed` لا يطبع «كلُّ حارسٍ مُغطًّى»: قاس ما اختار وحده، ويقول كم ترك.
if (CHANGED) {
  const left = spec.mutants.length - selected.length;
  const ran = selected.length - unplanted;
  console.log(rc === 0
    ? `\n╚══ ✅ ${ran} مُصابًا يمسّه التغييرُ شوهد يحمرّ — ولم يُقَس ${left}${unplanted ? ` (${[needs.length && `${needs.length} لغياب المنبع`, otherOs.length && `${otherOs.length} لمنصّةٍ أخرى`].filter(Boolean).join(" و")} لم يُزرَع)` : ""}: تغذيةٌ لا إثبات ══╝`
    : "\n╚══ ❌ حارسٌ لا يفشل، أو تغطيةٌ ناقصة ══╝");
  process.exit(rc);
}
if (SHARD) {
  // حصّةٌ لا تقول «كلُّ حارسٍ مُغطًّى»: قاست جزءًا، والبقيّةُ في الحصص الأخرى.
  console.log(rc === 0
    ? `\n╚══ ✅ الحصّةُ ${SHARD.i}/${SHARD.n}: ${selected.length - unplanted} من ${inScope.length} مُصابًا شوهد يحمرّ${unplanted ? `، و${unplanted} لم يُزرَع (مُعلَن)` : ""} — والبقيّةُ في الحصص الأخرى ══╝`
    : `\n╚══ ❌ الحصّةُ ${SHARD.i}/${SHARD.n}: حارسٌ لا يفشل، أو تغطيةٌ ناقصة ══╝`);
  process.exit(rc);
}
if (PLATFORM_ONLY) {
  const left = spec.mutants.length - selected.length;
  console.log(rc === 0
    ? `\n╚══ ✅ ${selected.length - unplanted} مُصابًا لـ${process.platform} شوهد يحمرّ${unplanted ? `، و${unplanted} لم يُزرَع (مُعلَن)` : ""} — ولم يُقَس هنا ${left}: يقيسها التشغيلُ بلا --platform-only ══╝`
    : `\n  لإعادته على غير ${process.platform}: وصفةُ docker في tests/README.md («مُصابٌ لا يُقاس إلّا على لينكس»)، ولمُصابٍ واحد --only <id> مكانَ --platform-only`
      + "\n╚══ ❌ حارسٌ لا يفشل، أو تغطيةٌ ناقصة ══╝");
  process.exit(rc);
}
if (rc === 0 && unplanted) {
  console.log(`\n╚══ ✅ ${selected.length - unplanted} مُصابًا زُرع فشوهد يحمرّ، و${unplanted} لم يُزرَع (مُعلَن) ══╝`);
  process.exit(0);
}
console.log(rc === 0 ? "\n╚══ ✅ كلُّ حارسٍ مُغطًّى شوهد وهو يحمرّ ══╝" : "\n╚══ ❌ حارسٌ لا يفشل، أو تغطيةٌ ناقصة ══╝");
process.exit(rc);
