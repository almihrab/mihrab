// سجلُّ الرحلات [UXJ-01]: كلُّ خطوةٍ تُصوَّر وتُسجَّل بنتيجتها. لا يعرف منصّةً ولا تطبيقًا، فيُختبر بلا تشغيلهما.
//
// النتائجُ ثلاث: ‏pass، وfail، وna («لا ينطبق» على هذه المنصّة، ولا تُقبل إلّا لخطوةٍ في limits.mjs بسببها).
// خطوةٌ فشلت توقف رحلتَها: ما بعدها يُسجَّل blocked، فلا يُقرأ غيابُه نجاحًا.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const pad = n => String(n).padStart(2, "0");

/**
 * @param {object} o
 * @param {string} o.out مجلّدُ النتائج.
 * @param {string} o.target ملفُّ التثبيت المختبَر (‏win-x64-setup مثلًا).
 * @param {(file: string) => unknown} o.shoot تلتقط الشاشةَ كلَّها في الملفّ، وترمي إن تعذّرت.
 * @param {Record<string, Record<string, string>>} [o.limits] ‏{ هدف: { "r01/step": سبب } }.
 * @param {(s: string) => void} [o.log]
 */
export function createJournal({ out, target, shoot, limits = {}, log = console.log, now = Date.now }) {
  mkdirSync(join(out, "shots"), { recursive: true });
  const steps = [], expected = [];
  let current = null;

  const save = () => {
    writeFileSync(join(out, "journey.json"), JSON.stringify({ target, steps }, null, 1));
    writeFileSync(join(out, "expected.json"), JSON.stringify({ target, steps: expected }, null, 1));
  };
  const picture = async (rec, suffix = "") => {
    const file = `shots/${rec.journey}-${pad(rec.n)}-${rec.id}${suffix}.png`;
    await shoot(join(out, file));
    rec.shots.push(file);
  };

  /**
   * @param {string} id معرّفٌ لاتينيٌّ لا يتكرّر في الرحلة.
   * @param {{ goal: string, expect: string }} text غايةُ المستخدم، وما يُنتظر أن يراه (في ملفٍّ منفصل).
   * @param {(s: { did: Function, shot: Function }) => Promise<unknown>} act ترمي حين تتعذّر الخطوة.
   */
  async function step(id, { goal, expect }, act) {
    if (!current) throw new Error(`خطوةٌ خارج رحلة: ${id}`);
    const key = `${current.id}/${id}`;
    if (steps.some(s => s.journey === current.id && s.id === id)) throw new Error(`معرّفُ خطوةٍ مكرَّر: ${key}`);
    const rec = { journey: current.id, n: ++current.n, id, goal, did: [], ms: 0, result: "pass", shots: [] };
    steps.push(rec);
    expected.push({ journey: rec.journey, n: rec.n, id, expect });
    const reason = limits[target]?.[key];
    if (reason) { rec.result = "na"; rec.reason = reason; }
    else if (current.broken) { rec.result = "blocked"; rec.reason = `لم تُبلَغ: فشلت «${current.broken}» قبلها`; }
    else {
      const t = now();
      let extra = 0;
      try {
        await act({ did: s => rec.did.push(s), shot: () => picture(rec, `-${++extra}`) });
      } catch (e) { rec.result = "fail"; rec.reason = String(e?.message || e); }
      // خطوةٌ بلا صورةٍ لا يراها الوكيل، فتعذُّرُ التصوير فشلٌ لا تحذير.
      try { await picture(rec); } catch (e) { rec.reason = [rec.reason, `تعذّر التصوير: ${e?.message || e}`].filter(Boolean).join(" · "); rec.result = "fail"; }
      rec.ms = now() - t;
      if (rec.result === "fail") current.broken = id;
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
    /** الرحلاتُ التي لم تكتمل: هي ما يوقف الإصدار. */
    broken: () => [...new Set(steps.filter(s => s.result === "fail" || s.result === "blocked").map(s => s.journey))],
  };
}

/** حدٌّ لا خطوةَ له في الرحلات اسمٌ قديم: يُسكت خطوةً لو عاد الاسم. ⇒ المفاتيحُ التي لم تُستعمل. */
export function unusedLimits(limits, target, steps, journeys) {
  const seen = new Set(steps.map(s => `${s.journey}/${s.id}`));
  return Object.keys(limits[target] ?? {}).filter(k => journeys.includes(k.split("/")[0]) && !seen.has(k));
}
