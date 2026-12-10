// سجلُّ المُصابات لقرّاء node: ملفٌّ لكلّ حارس تحت `tests/meta/mutants/` [TST-05].
// العقدُ كاملًا ولماذا: `mutants_spec.py`. وهنا ما يحتاجه `mutation.mjs` كي لا يزرع خطأً:
// معرّفٌ مكرَّر، أو مُصابٌ في ملفّ حارسٍ غيرِ حارسه. **والترتيبُ لا يُقاس هنا**: مالكُه
// المحمِّلُ الآخر (‏L0 و`mutant_anchors.py` يحمّلانه)، ومقارنةُ النصوص في JS بوحدات UTF-16 لا بنقاط
// الترميز — فلو قيس هنا أيضًا لاختلفت القاعدتان يومًا على نصٍّ خارج BMP. وتطابقُ المحمِّلَين قبولًا
// ورفضًا تقيسه حالةٌ في tests/static/test_lint_framework.py.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";

export const DIR = "tests/meta/mutants";
export const META = "_meta.json";
export const LEGACY = "tests/meta/mutants.json";   // الشكلُ القديم: يُرفَض وجودُه (لماذا: mutants_spec.py)
export const FIXING_PLAN = "tests/meta/.mutants-fixing/plan.json";  // ‏`--fix` انقطع وهو ينقل
export const pathFor = guardFile => `${DIR}/${guardFile}.json`;

function readJson(root, rel) {
  try { return JSON.parse(readFileSync(join(root, ...rel.split("/")), "utf8")); }
  catch (e) { throw new Error(`${rel}: لا يُقرأ JSON — ${e.message}`); }
}

function walk(dir) {
  const out = [];
  for (const n of readdirSync(dir)) {
    const full = join(dir, n);
    if (statSync(full).isDirectory()) out.push(...walk(full));
    else out.push(full);
  }
  return out;
}

// ⇒ السجلُّ بشكله القديم: `_meta.json` ومعه `mutants`. يرمي على أيّ مخالفة.
export function loadSpec(root) {
  if (existsSync(join(root, ...LEGACY.split("/"))))
    throw new Error(`${LEGACY} موجود — السجلُّ صار ملفًّا لكلّ حارس تحت ${DIR}/، وما فيه لا يقرؤه أحد. فرعٌ قديمٌ بعد إعادة الأساس أو الدمج: python tests/meta/migrate_mutants.py --branch <رأسُ الفرع قبلها: ORIG_HEAD بعدها مباشرةً، أو من git reflog> — الوصفةُ في tests/README.md (سجلُّ المُصابات)`);
  if (existsSync(join(root, ...FIXING_PLAN.split("/"))))
    throw new Error(`‏\`--fix\` انقطع وهو ينقل (خطّتُه في ${FIXING_PLAN}) — أعِد \`python tests/meta/mutants_spec.py --fix\` فيُتمّه`);
  const base = join(root, ...DIR.split("/"));
  if (!statSync(base, { throwIfNoEntry: false })?.isDirectory()) throw new Error(`لا مجلّد ${DIR}`);
  if (!existsSync(join(base, META))) throw new Error(`لا ${DIR}/${META}`);
  const spec = readJson(root, `${DIR}/${META}`);
  if (!spec || typeof spec !== "object" || Array.isArray(spec) || "mutants" in spec)
    throw new Error(`${DIR}/${META} يجب أن يكون كائنًا بلا \`mutants\` — المُصاباتُ في ملفّات حرّاسها`);
  const mutants = [], owner = new Map(), bad = [];
  const files = walk(base).map(f => relative(root, f).split(sep).join("/")).filter(r => r !== `${DIR}/${META}`).sort();
  for (const rel of files) {
    if (!rel.endsWith(".json")) { bad.push(`${rel}: ليس ‎.json‎ — لا يقرؤه أحد (بقايا تعارض؟ احذفه)`); continue; }
    const arr = readJson(root, rel);
    if (!Array.isArray(arr) || !arr.length || !arr.every(m => m && typeof m === "object" && !Array.isArray(m))) { bad.push(`${rel}: ليس مصفوفةَ مُصاباتٍ غيرَ فارغة`); continue; }
    for (const m of arr) {
      if (typeof m?.id !== "string" || typeof m?.guardFile !== "string" || typeof m?.file !== "string") { bad.push(`${rel}: مُصابٌ بلا \`id\`/\`guardFile\`/\`file\` نصّيّة`); continue; }
      if (pathFor(m.guardFile) !== rel) bad.push(`${rel}: \`${m.id}\` حارسُه ${m.guardFile} — مكانُه ${pathFor(m.guardFile)}`);
      if (owner.has(m.id)) bad.push(`معرّفٌ مكرَّر \`${m.id}\`: في ${owner.get(m.id)} و${rel}`);
      else owner.set(m.id, rel);
    }
    mutants.push(...arr);
  }
  if (bad.length) throw new Error(`سجلُّ المُصابات مخالفٌ لعقده [TST-05]:\n  ${bad.join("\n  ")}`);
  return { ...spec, mutants };
}
