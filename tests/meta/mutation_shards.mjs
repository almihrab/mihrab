#!/usr/bin/env node
// مُصاباتٌ موزَّعةٌ على نسخٍ متوازيةٍ من الشجرة [T901].
//
//   node tests/meta/mutation_shards.mjs <n> [أعلام mutation.mjs…]     # مثل: 3 --platform-only
//
// ‏`mutation.mjs` يزرع في الشجرة نفسِها، فقفلُه يمنع تشغيلين فيها. فهنا n نسخةً مؤقّتةً منها، في كلٍّ منها
// ‏`mutation.mjs --shard i/n` بالأعلام المعطاة، وسطورُها تُطبع ومعها رقمُ الحصّة. وتُحذف النسخُ في النهاية.
// والشجرةُ الأصلُ لا يُزرع فيها شيء. و`.upstream` لا تُنسخ: مُصابٌ يطلبها يُتخطّى «لم يُزرَع (مُعلَن)»، فقِسه بـ`mutation.mjs`.
//
// خرج 0 = الحصصُ كلُّها خضراء · 2 = خطأُ استعمالٍ أو تشغيلٍ في حصّة · 1 = ما سوى ذلك.
//
// ‏وليست سطرَ ‎`&`‎ في الصدفة: ما يُطلق بها في صدفةٍ غير تفاعليّة يتجاهل SIGINT، فتسقط اختباراتُ ‎Ctrl+C‎ في
// ‏test_tar_sandbox_fix.py (قيس: 196 من 200).
import { spawn } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, relative, sep } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات

const [count, ...flags] = process.argv.slice(2);
if (!/^[2-8]$/.test(count || "") || flags.includes("--shard") || flags.includes("--dump-failures")) {
  console.error("❌ node tests/meta/mutation_shards.mjs <2 إلى 8> [أعلام mutation.mjs، إلّا --shard و--dump-failures]");
  process.exit(2);
}
const n = Number(count);

// ‏--dry-run يقرأ ولا يزرع، فيُشغَّل في الأصل بلا نسخ. وفي غيره سجلٌّ باقٍ في الأصل = فيه مُصابٌ مزروع: نسخُه يقيس شجرةً معطوبة.
const DRY = flags.includes("--dry-run");
if (!DRY && existsSync(join(HERE, ".mutation-journal.json"))) {
  console.error("❌ في الشجرة سجلُّ استعادة: تشغيلٌ يعمل أو قُتل، وقد يكون فيها مُصابٌ مزروع — شغّل mutation.mjs ليستعيدها أوّلًا");
  process.exit(2);
}

// ما لا يلزم حارسًا وحجمُه كبير، وحالةُ تشغيلٍ آخر.
const SKIP = /^(\.upstream|node_modules|VSCode-[^/]*|build\/\.toolchain|tests\/meta\/\.mutation(\.lock|-journal\.json))$/;
const base = mkdtempSync(join(tmpdir(), "mihrab-shards-"));
const clean = () => { try { rmSync(base, { recursive: true, force: true, maxRetries: 5 }); } catch {} };
process.on("exit", clean);
// إشارةٌ للأب تُبلَّغ الحصصَ ومجموعاتِها (وفيها tree_run.mjs، وهو يقتل حارسَه)، فلا يعمل شيءٌ في نسخٍ تُحذف.
const WIN = process.platform === "win32";
const kids = new Set();
let stopped = false;
for (const s of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(s, () => {
  stopped = true;
  for (const k of kids) { try { WIN ? k.kill() : process.kill(-k.pid, "SIGTERM"); } catch {} }
  if (!kids.size) process.exit(2);
  setTimeout(() => process.exit(2), 10_000).unref();
});

const run = i => new Promise(done => {
  const tree = DRY ? ROOT : join(base, String(i));
  if (!DRY) cpSync(ROOT, tree, { recursive: true, verbatimSymlinks: true, filter: p => !SKIP.test(relative(ROOT, p).split(sep).join("/")) });
  const child = spawn(process.execPath, [join(tree, "tests", "meta", "mutation.mjs"), ...flags, "--shard", `${i}/${n}`],
    { cwd: tree, stdio: ["ignore", "pipe", "pipe"], windowsHide: true, detached: !WIN });
  kids.add(child);
  for (const [from, to] of [[child.stdout, process.stdout], [child.stderr, process.stderr]])
    createInterface({ input: from }).on("line", l => to.write(`[${i}/${n}] ${l}\n`));
  child.on("error", e => { console.error(`[${i}/${n}] ❌ ${e.message}`); done(2); });
  // إشارةٌ قتلت الحصّةَ ⇒ code فارغ: لا تُقرأ خضراء.
  child.on("close", code => { kids.delete(child); done(code ?? 2); });
});
const codes = await Promise.all(Array.from({ length: n }, (_, k) => run(k + 1)));
const rc = stopped ? 2 : codes.every(c => c === 0) ? 0 : codes.includes(2) ? 2 : 1;
console.log(rc ? `\n╚══ ❌ حصصٌ لم تنجح: ${codes.flatMap((c, k) => c ? [`${k + 1}/${n} (خرج ${c})`] : []).join("، ")} ══╝`
  : `\n╚══ ✅ الحصصُ الـ${n} كلُّها خضراء ══╝`);
process.exitCode = rc;
