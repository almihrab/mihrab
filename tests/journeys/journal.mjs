// سجلُّ الرحلات [UXJ-01]: كلُّ خطوةٍ تُصوَّر وتُسجَّل بنتيجتها. لا يعرف منصّةً ولا تطبيقًا، فيُختبر بلا تشغيلهما.
//
// النتائجُ أربع: ‏pass، وfail، وblocked (فشل ما قبلها في رحلتها فلم تُبلَغ)، وna («لا ينطبق» على هذه المنصّة، ولا تُقبل إلّا
// لخطوةٍ في limits.mjs بسببها). وما بعد الفشل يُسجَّل blocked كي لا يُقرأ غيابُه نجاحًا.
import { mkdirSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const pad = n => String(n).padStart(2, "0");

/**
 * @param {object} o
 * @param {string} o.out مجلّدُ النتائج.
 * @param {string} o.target ملفُّ التثبيت المختبَر (‏win-x64-setup مثلًا).
 * @param {(file: string) => unknown} o.shoot تلتقط الشاشةَ كلَّها في الملفّ، وترمي إن تعذّرت.
 * @param {() => unknown} [o.check] تُنادى بعد كلّ فعلٍ نجح، وترمي إن ظهر ما يُفسد الخطوةَ أيًّا كانت.
 * @param {Record<string, Record<string, string>>} [o.limits] ‏{ هدف: { "r01/step": سبب } }.
 * @param {(s: string) => void} [o.log]
 */
export function createJournal({ out, target, shoot, check = () => {}, limits = {}, log = console.log, now = Date.now }) {
  mkdirSync(join(out, "shots"), { recursive: true });
  const steps = [], expected = [], measured = [];
  let current = null;

  const save = () => {
    writeFileSync(join(out, "journey.json"), JSON.stringify({ target, steps }, null, 1));
    writeFileSync(join(out, "expected.json"), JSON.stringify({ target, steps: expected }, null, 1));
    writeFileSync(join(out, "measured.json"), JSON.stringify({ target, steps: measured }, null, 1));
  };
  const picture = async (rec, suffix = "") => {
    const file = `shots/${rec.journey}-${pad(rec.n)}-${rec.id}${suffix}.png`;
    await shoot(join(out, file));
    if (!statSync(join(out, file)).size) throw new Error(`صورةٌ فارغة: ${file}`);
    rec.shots.push(file);
  };
  /** لقطاتُ حركةٍ من داخل النافذة، بزمن كلٍّ منها. حركةٌ بلا لقطةٍ لم يرها أحد، فهي خطأ. */
  const film = (rec, name, frames) => {
    if (!frames.length) throw new Error(`لا لقطةَ لحركة «${name}»`);
    rec.films = [...(rec.films ?? []), { name, frames: frames.map(({ ms, data }, i) => {
      const file = `shots/${rec.journey}-${pad(rec.n)}-${rec.id}-${name}-f${pad(i + 1)}.jpg`;
      writeFileSync(join(out, file), data);
      return { file, ms };
    }) }];
  };

  /**
   * @param {string} id معرّفٌ لاتينيٌّ لا يتكرّر في الرحلة.
   * @param {{ goal: string, expect: string }} text غايةُ المستخدم، وما يُنتظر أن يراه (في ملفٍّ منفصل).
   * @param {(s: { did: Function, shot: Function, film: Function, measure: Function }) => Promise<unknown>} act ترمي حين تتعذّر الخطوة.
   *   و`measure(ما يُعرف، كيف يُقاس)` تكتب في measured.json: دليلٌ لمن يراجع. وقياسٌ تعذّر يُكتب سببُه في `error` ولا يُفشل الخطوة.
   */
  async function step(id, { goal, expect }, act) {
    if (!current) throw new Error(`خطوةٌ خارج رحلة: ${id}`);
    const key = `${current.id}/${id}`;
    if (steps.some(s => s.journey === current.id && s.id === id)) throw new Error(`معرّفُ خطوةٍ مكرَّر: ${key}`);
    const rec = { journey: current.id, n: ++current.n, id, goal, did: [], ms: 0, result: "fail", reason: "لم تنتهِ الخطوة", shots: [] };
    steps.push(rec);
    expected.push({ journey: rec.journey, n: rec.n, id, expect });
    const reason = limits[target]?.[key];
    if (reason) { rec.result = "na"; rec.reason = reason; }
    else if (current.broken) { rec.result = "blocked"; rec.reason = `لم تُبلَغ: فشلت «${current.broken}» قبلها`; }
    else {
      const t = now();
      let extra = 0;
      const why = [];
      try {
        await act({
          did: s => rec.did.push(s), shot: () => picture(rec, `-${++extra}`), film: (name, frames) => film(rec, name, frames),
          measure: async (what, read) => {
            const row = { journey: rec.journey, n: rec.n, id, shot: extra, ...what };
            measured.push(row);
            try { Object.assign(row, await read?.()); } catch (e) { row.error = String(e?.message || e); }
          },
        });
        await check();
      } catch (e) { why.push(String(e?.message || e)); }
      // خطوةٌ بلا صورةٍ لا يراها من يراجع الصور، فتعذُّرُ التصوير فشلٌ لا تحذير.
      try { await picture(rec); } catch (e) { why.push(`تعذّر التصوير: ${e?.message || e}`); }
      rec.ms = now() - t;
      if (why.length) { rec.reason = why.join(" · "); current.broken = id; }
      else { rec.result = "pass"; delete rec.reason; }
    }
    save();
    log(`${{ pass: "✅", fail: "❌", na: "➖", blocked: "⛔" }[rec.result]} ${key} ${rec.ms}ms${rec.reason ? `: ${rec.reason}` : ""}`);
    return rec.result === "pass";
  }

  return {
    steps,
    step,
    /** رحلةٌ كاملة. وما يُرمى خارج الخطوات يُسجَّل خطوةً فاشلة، لا يُسقط ما بعدها من الرحلات. */
    async journey(id, run) {
      current = { id, n: 0, broken: null };
      const before = steps.length;
      try { await run(step); } catch (e) {
        current.broken = null;
        await step("crash", { goal: "أن تكتمل الرحلة", expect: "لا خطأ خارج الخطوات" }, () => { throw e; });
      }
      if (steps.length === before) await step("empty", { goal: "أن تكتمل الرحلة", expect: "فيها خطوات" }, () => { throw new Error("رحلةٌ بلا خطوات"); });
      current = null;
    },
    /** الرحلاتُ التي لم تكتمل: هي ما يُفشل التشغيلة. */
    broken: () => [...new Set(steps.filter(s => s.result !== "pass" && s.result !== "na").map(s => s.journey))],
  };
}

/** حدٌّ لا خطوةَ له في الرحلات اسمٌ قديم: يُسكت خطوةً لو عاد الاسم. ⇒ المفاتيحُ التي لم تُستعمل. */
export function unusedLimits(limits, target, steps, journeys) {
  const seen = new Set(steps.map(s => `${s.journey}/${s.id}`));
  return Object.keys(limits[target] ?? {}).filter(k => journeys.includes(k.split("/")[0]) && !seen.has(k));
}

/** حكمُ التشغيلة: ما يُطبع، ورمزُ الخروج. وحدودُ رحلةٍ مكسورةٍ لا تُحسب قديمة: خطواتُها لم تُبلَغ. */
export function verdict({ limits, target, steps, journeys, broken }) {
  const stale = unusedLimits(limits, target, steps, journeys.filter(i => !broken.includes(i)));
  const errors = [];
  if (stale.length) errors.push(`حدودٌ لا خطوةَ باسمها في limits.mjs: ${stale.join("، ")}`);
  if (broken.length) errors.push(`رحلاتٌ لم تكتمل: ${broken.join("، ")}`);
  if (!steps.length) errors.push("لم تُشغَّل خطوةٌ واحدة");
  return { errors, code: errors.length ? 1 : 0 };
}
