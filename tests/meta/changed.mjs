// اختيارُ المُصابات من التغيير لـ`mutation.mjs --changed <أساس>` [TST-07] — دوالُّ نقيّة، وgit يُمرَّر إليها.
//
// **تغذيةٌ سريعة لا إثبات.** نتيجةُ المُصاب تتغيّر غالبًا بتغيّر ملفّه أو حارسه، لا دائمًا: حارسٌ
// يقارن بجدولٍ يقرؤه بمساره (لا بـ`import`) يتغيّر الجدولُ فينجو المُصابُ وملفُّه وحارسُه كما هما.
// فالاختيارُ يقول ما ترك، ولا يطبع لافتةَ «كلُّ حارسٍ مُغطًّى». والإثباتُ: تشغيلٌ كامل.
//
// منفصلةٌ عن `mutation.mjs` لتُختبَر وحدَها (`changed.test.mjs`): حارسُ الحرّاس لا يحرس نفسَه.

// الحقولُ التي تغيّر ما يزرعه المُصابُ أو ما يُحكَم عليه به. ‏`why` وحدَه نصٌّ لا يُقاس.
export const FIELDS = ["old", "new", "expect", "guard", "guardFile", "file", "sec", "requires", "platform"];

// ⇒ مساراتُ `git diff -z --name-status -M` كلُّها، وللنقل والنسخ **الطرفان**: ملفٌّ نُقل تغيّر
// مسارُه، فمُصابُه (بمساره الجديد) ومن يقرأ القديمَ كلاهما معنيّ. ‏`-z` لا الأسطر: بلاه يقتبس git
// المسارَ العربيّ بترميزٍ ثمانيّ (‏`"docs/\330\247…"`) فلا يطابق `file` أبدًا.
// وحالةٌ مجهولةٌ ترمي: قراءةٌ تنحرف بحقلٍ واحد تجعل كلَّ مسارٍ بعدها حالةً وكلَّ حالةٍ مسارًا.
export function parseNameStatusZ(text) {
  const t = text.split("\0");
  const out = new Set();
  for (let i = 0; i < t.length;) {
    const s = t[i++];
    if (!s) continue;
    if (!/^[ACDMRTUX]\d*$/.test(s)) throw new Error(`git diff --name-status: حالةٌ مجهولة «${s}»`);
    const n = /^[RC]/.test(s) ? 2 : 1;
    for (let k = 0; k < n; k++) {
      if (i >= t.length || !t[i]) throw new Error(`git diff --name-status: «${s}» بلا مسار`);
      out.add(t[i++]);
    }
  }
  return out;
}

// ⇒ { mb, changed }: نقطةُ التفرّع عن `base`، وكلُّ ما تغيّر منذها في الشجرة العاملة.
//   git(args) ⇒ stdout (يرمي أو يخرج عند الفشل). **من نقطة التفرّع لا من `base`**: ‏`base` تقدّم بعد
//   تفرّعك فيصير ما دُمج فيه «تغييرًا» لك. و`git diff <mb>` بلا طرفٍ ثانٍ = الشجرةُ العاملة (المودَعُ
//   وغيرُه)؛ وغيرُ المتتبَّع لا يراه `diff`، فيُضاف وحده — ملفٌّ جديدٌ لم يُضَف بعد هو تغييرٌ أيضًا.
export function changedPaths(git, base) {
  const mb = git(["merge-base", "HEAD", base]).trim();
  const changed = parseNameStatusZ(git(["diff", "-z", "--name-status", "-M", mb]));
  for (const f of git(["ls-files", "-z", "--others", "--exclude-standard"]).split("\0")) if (f) changed.add(f);
  return { mb, changed };
}

// ⇒ مُصاباتُ السجلّ عند `rev`: ملفٌّ لكلّ حارسٍ تحت `dir`، أو `legacy` (‏`{ mutants: [...] }`) لفرعٍ تفرّع
// قبل التقسيم. **ولا سجلَّ = خطأ لا قائمةٌ فارغة**: الفارغةُ تجعل كلَّ مُصابٍ «جديدًا» فيُشغَّل السجلُّ
// كلُّه — وحارسُ L0 بينها — بلا توقّف. ‏git(args) يرمي عند الفشل؛ ‏show(path) ⇒ النصّ أو null إن غاب.
export function specAt(git, show, rev, { dir, meta, legacy }) {
  const files = git(["ls-tree", "-r", "-z", "--name-only", rev, "--", dir]).split("\0")
    .filter(f => f.endsWith(".json") && f !== `${dir}/${meta}`);
  if (files.length) return files.flatMap(f => JSON.parse(show(`${rev}:${f}`)));
  const old = show(`${rev}:${legacy}`);
  if (old === null) throw new Error(`لا سجلَّ مُصاباتٍ عند ${rev.slice(0, 7)} (لا ${dir}/ ولا ${legacy}) — كلُّ مُصابٍ سيُعَدّ جديدًا`);
  return JSON.parse(old).mutants || [];
}

// ⇒ المواصفاتُ المحلّيّةُ (‏`./` أو `../`) التي يستوردها ملفُّ JS: ‏`import … from`، و`import()`،
// و`export … from`، و`require()`. ما سواها (حزمٌ و`node:`) ليس من المستودع. **حدود**: لا يحلّ
// ‏`require("..")` ولا مجلّدًا إلى `index.js` (لا يوجد في حرّاسنا اليوم).
export function jsImports(src) {
  const out = new Set();
  const re = /(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+|\brequire\s*\(\s*)["'](\.{1,2}\/[^"']+)["']/g;
  for (const m of src.matchAll(re)) out.add(m[1]);
  return [...out];
}

const same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);

// ⇒ أوّلُ ملفِّ شيفرةٍ في أمر الحارس، أو null: ‏`python tests/static/lint_patchers.py --module build.patch_floating_gap` ⇒
// ‏`tests/static/lint_patchers.py`. حارسُ وحدةِ فحوص (‏`guardFile` ملفُّها) يُشغَّل بسكربتٍ غيرِه، وتغيُّرُ
// السكربت يغيّر ما يُحكَم به على المُصاب — فهو من الحارس كملفّه. والشرطةُ العكسيّةُ مائلة، و`./` يُنزع.
// **لا يرى**: سكربتًا بعد `cd`، أو بين علامتَي اقتباس، أو بمتغيّر، أو `.sh`/`.ps1` — لا حارسَ كهذا اليوم
// (قِيس على السجلّ كلِّه 2026-12-13)، و`--changed` تغذيةٌ لا إثبات.
export function guardScript(guard) {
  const m = /(?:^|\s)([^\s"'=]+\.(?:py|mjs|cjs|js))(?=\s|$)/.exec(guard || "");
  return m ? m[1].replace(/\\/g, "/").replace(/^(?:\.\/)+/, "") : null;
}

// ⇒ { picked: [{ m, why }], wholesale: Map(guardFile ⇒ كلُّ ما اختير من مُصاباته) }.
//   mutants: السجلُّ الآن (بعد `--guard` إن وُجد) · base: Map(id ⇒ المُصاب عند نقطة التفرّع)
//   changed: Set المساراتِ المتغيّرة · depsOf: guardFile ⇒ [ما يستورده محلّيًّا]
// سببُ الاختيار الأوّلُ الذي يصدق، بهذا الترتيب:
//   «جديد» / «تغيّر» — المُصابُ نفسُه (معرّفٌ ليس في الأساس، أو حقلٌ من FIELDS تغيّر)؛
//   «ملفّه»          — ‏`file` في التغيير؛
//   «حارسه»          — ‏`guardFile`، أو سكربتُ أمره (‏`guardScript`) إن كان غيرَه، أو ما يستورده ‏`guardFile`، في
//                      التغيير: يُختار **كلُّ** مُصاباته. وwholesale يعدّ للحارس كلَّ ما اختير منه بأيّ سبب —
//                      العددُ الذي سيُشغَّل فعلًا.
export function selectChanged({ mutants, base, changed, depsOf }) {
  const picked = [], hitGuards = new Set();
  const guardHit = new Map();
  const hitOf = (gf, script) => {
    const key = `${gf}\0${script}`;
    const own = script && script !== gf ? [gf, script] : [gf];
    if (!guardHit.has(key)) guardHit.set(key, [...own, ...(depsOf(gf) || [])].find(p => changed.has(p)) || null);
    return guardHit.get(key);
  };
  for (const m of mutants) {
    const b = base.get(m.id);
    let why = null;
    if (!b) why = "جديد";
    else if (FIELDS.some(f => !same(m[f], b[f]))) why = "تغيّر";
    else if (changed.has(m.file)) why = `ملفّه ${m.file}`;
    else {
      const script = guardScript(m.guard);
      const hit = hitOf(m.guardFile, script);
      if (hit) {
        why = hit === m.guardFile ? "حارسه" : hit === script ? `أمرُ حارسه ${hit}` : `حارسه يستورد ${hit}`;
        hitGuards.add(m.guardFile);
      }
    }
    if (why) picked.push({ m, why });
  }
  const wholesale = new Map();
  for (const { m } of picked) if (hitGuards.has(m.guardFile)) wholesale.set(m.guardFile, (wholesale.get(m.guardFile) || 0) + 1);
  return { picked, wholesale };
}

// ⇒ [[guardFile, عدد]] يجب التوقّفُ عندها، أو null. حارسٌ اختيرت كلُّ مُصاباته لأنّه (أو ما يستورده)
// تغيّر لا يُشغَّل بصمت — حارسُ L0 كلِّه ‏~500 مُصاب وثلاثُ دقائق للواحد — إلّا بإذنٍ صريح.
export function mustStop(wholesale, allowFull) {
  return wholesale.size && !allowFull ? [...wholesale] : null;
}

// ‏`--guard` كما يطابقه `mutation.mjs`: جزءٌ من أمر الحارس.
export const byGuardFilter = (mutants, guard) => mutants.filter(m => !guard || m.guard.includes(guard));

// ⇒ { noMatch } أو { scoped, picked, wholesale, stop }: سلسلةُ `--changed` كلُّها بترتيبها، لتُختبَر هنا لا
//   بتشغيل `mutation.mjs` (يحجز قفلَه التشغيلُ الذي يزرع مُصاباتِ هذا الاختبار). **`--guard` أوّلًا**:
//   مرشِّحٌ مكتوبٌ خطأً لا يُقرأ «لا مُصابَ يمسّه التغيير» بخرج 0، ولا يوقفه حارسٌ استبعده
//   (‏`--changed … --guard check_site` وL0 تغيّر). ‏depsFor(guardFiles) ⇒ depsOf.
export function planChanged({ mutants, guard, base, changed, depsFor, allowFull }) {
  const scoped = byGuardFilter(mutants, guard);
  if (guard && !scoped.length) return { noMatch: true };
  const { picked, wholesale } = selectChanged({ mutants: scoped, base, changed, depsOf: depsFor(scoped.map(m => m.guardFile)) });
  return { scoped, picked, wholesale, stop: mustStop(wholesale, allowFull) };
}

// ── الحصص [T901] ──
// ‏`i/n` بعددين صحيحين، و1 ≤ i ≤ n: ما سواه خطأُ استعمالٍ لا «الكلّ» — حصّةٌ مكتوبةٌ خطأً تُنقص ما يُقاس بصمت.
export function parseShard(text) {
  const m = /^([1-9]\d*)\/([1-9]\d*)$/.exec(text);
  if (!m || +m[1] > +m[2]) return { error: `--shard ${text}: المطلوب i/n وفيه ‎1 ≤ i ≤ n‎ (مثل 2/3)` };
  return { i: +m[1], n: +m[2] };
}
// بالتناوب لا بالكتل: مُصاباتُ الحارس متجاورةٌ وزمنُها متقارب، فالكتلُ تعطي حصّةً أبطأَ الحرّاس كلَّها.
export const shardOf = (list, { i, n }) => list.filter((_, k) => k % n === i - 1);
