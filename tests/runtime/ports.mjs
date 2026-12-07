// وسائطُ المجسّات الحيّة ومنفذُ CDP — **دوالُّ خالصةٌ تُرجع ولا تُنهي العمليّة**، فتُختبر في
// الوظيفة السريعة بلا تطبيق (‏ports.test.mjs). والأغلفةُ التي تطبع وتخرج بـ2 في harness.mjs.
//
// لماذا يُسأل المنفذُ قبل الإطلاق: متصفّحٌ يُصغي عليه (‏Edge بلا واجهةٍ مثلًا) يجعل CDP يتّصل
// به لا بنسختنا، فيُبلَّغ «لا صفحة workbench» بعد دقيقتين ويُقرأ عطبًا في الحزمة — وقع ذلك على
// المنفذ 9335 في 2026-12-07.
import { createServer, connect } from "node:net";

const EXAMPLE_PORT = 9345;

/**
 * قيمةُ عَلَمٍ من سطر الأوامر ⇒ `{ value }` أو `{ error }`.
 * عَلَمٌ بلا قيمة (آخرَ السطر، أو يليه عَلَمٌ آخر) خطأٌ لا رجوعٌ صامتٌ إلى الافتراض.
 */
export function flagValue(argv, flag, fallback, example) {
  const i = argv.indexOf(flag);
  if (i < 0) return { value: fallback };
  const v = argv[i + 1];
  if (v === undefined || v.startsWith("--"))
    return { error: `\`${flag}\` بلا قيمة — مثال: \`${flag} ${example}\`` };
  return { value: v };
}

/** رقمُ المنفذ من `--port` ⇒ `{ port }` أو `{ error }`. */
export function parsePortArg(argv, fallback) {
  const r = flagValue(argv, "--port", String(fallback), EXAMPLE_PORT);
  if (r.error) return r;
  const port = Number(r.value);
  if (!Number.isInteger(port) || port < 1 || port > 65535)
    return { error: `\`--port\` يحتاج رقمَ منفذٍ بين 1 و65535، لا «${r.value}» — مثال: \`--port ${EXAMPLE_PORT}\`` };
  return { port };
}

/** حجزُ المنفذ على عنوانٍ ثمّ إفلاتُه ⇒ رمزُ الخطأ أو null. */
const tryListen = (port, host) => new Promise(res => {
  const srv = createServer();
  srv.once("error", e => res(e.code || String(e)));
  srv.listen(port, host, () => srv.close(() => res(null)));
});

/** هل يقبل أحدٌ الاتّصالَ على المنفذ؟ ⇒ true/false. */
const accepts = (port, ms = 800) => new Promise(res => {
  const s = connect({ host: "127.0.0.1", port });
  const done = v => { s.destroy(); res(v); };
  s.setTimeout(ms, () => done(false));
  s.once("connect", () => done(true));
  s.once("error", () => done(false));
});

/**
 * هل المنفذُ مشغول؟ ⇒ سببٌ (‏EADDRINUSE · EACCES · LISTENING) أو null.
 * **بالحجز لا بالسؤال**: خادمٌ ليس CDP، أو صامتٌ لا يردّ، يُعَدّ مشغولًا كذلك. ويُحجز على
 * ‏127.0.0.1 **وعلى العنوان الشامل**، ثمّ يُجرَّب الاتّصال: على ويندوز قد ينجح الحجزُ المحدَّد
 * ومقبسٌ آخرُ يُصغي على 0.0.0.0 بلا وضعٍ حصريّ. و`probe` يُحقَن في الاختبار ليُثبَت أنّ الحجزَ
 * وحدَه يكشف المنفذَ المشغول حين لا يردّ المُصغي (جدارٌ ناريّ، أو مقبسٌ لا يقبل).
 */
export async function portBusy(port, { probe = accepts } = {}) {
  if (await probe(port)) return "LISTENING";
  for (const host of ["127.0.0.1", "0.0.0.0"]) {
    const code = await tryListen(port, host);
    if (code) return code;
  }
  return null;
}
