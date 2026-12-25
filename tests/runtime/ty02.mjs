// [TY-02] حكمُ حبر العربيّة داخل سطر المحرّر — **دالّةٌ خالصة** بلا CDP، يختبرها
// ‏`ty02.test.mjs` بجدول حالاتٍ في الوظيفة السريعة، ويستدعيها `rtl.spec.mjs` على القياس الحيّ.
//
// **أرضيّتان لسطحين** (‏`_two_floors` في tests/dx/arabic_ink.measured.json): لغاتُ النثر —
// كتلُ `rtl` في mihrab-shell إلّا `RTL_CODE` — تُقاس بالتشكيل المركَّب، وسائرُ اللغات (الكود) بعربيّةٍ بلا
// تشكيل بهمزاتها. والحكمُ بلغة المحرّر (`data-mode-id`) لا بارتفاع سطره: الاستدلالُ بالارتفاع
// على الأرضيّة يُنجِح كلَّ رقمٍ بتعريفه.

/**
 * ‏MARGIN **بدلُ تفاوتِ المنصّات**: مقدارُ ما نسمح به لتفاوت التنعيم والتقريب بين المنصّات،
 * وهو نفسُه المقسومُ عليه في الاشتقاقَين: ‏`2.683 ÷ 0.961 ⇒ 42px ⇒ 2.8` للنثر و
 * ‏`1.867 ÷ 0.961 ⇒ 30px ⇒ 2.0` للكود.
 */
export const MARGIN = 0.039;

/** لغاتُ كودٍ يمينيّةٌ في القشرة: سطرُها سطرُ كودٍ لا نثر. نسخةُ `RTL_CODE` في حارس [DR-02]، وهو يفرض تطابقَهما. */
const RTL_CODE = new Set(["alif"]);

/** لغاتُ النثر من `configurationDefaults`: كلُّ مفتاحٍ بين أقواسٍ تمنح كتلتُه `rtl`، إلّا لغاتِ الكود اليمينيّة.
 *  والمفتاحُ المدموج (`[markdown][plaintext]`) يُفكّ إلى لغاته كما يفكّه المنبع. */
export function proseModes(defaults) {
  const out = new Set();
  for (const [k, v] of Object.entries(defaults || {})) {
    if (!k.startsWith("[") || !v || v["editor.textDirection"] !== "rtl") continue;
    for (const m of k.matchAll(/\[([^\]]+)\]/g)) if (!RTL_CODE.has(m[1])) out.add(m[1]);
  }
  return out;
}

/**
 * ⇒ `{ status: "pass" | "fail" | "skip", detail }`.
 * @param m   قياسُ `editorInkMetrics`
 * @param prose  مجموعةُ لغات النثر
 * @param ink    محتوى `arabic_ink.measured.json` (‏plainInkEm · composedInkEm)
 * @param expect «code» أو «prose»: السطحُ الذي فُتحت عيّنتُه. تبويبٌ لم يتبدّل أو ملفُّ كودٍ
 *               فُتح بلغة plaintext يُقاس سطحًا آخرَ فيُنجح السطرَ الخطأ باسم الصحيح.
 */
export function ty02Verdict(m, prose, ink, expect) {
  if (!m || !m.present) return { status: "skip", detail: "لا سطرَ محرّرٍ ظاهر" };
  // ‏**لغةٌ مجهولةٌ لا تُحسَب كودًا.** المنبعُ يحذف `data-mode-id` حين يُفصَل النموذج
  // (‏codeEditorWidget.ts:2029)، ولو عُدَّ المحرّرُ كودًا لقِيس سطرُ نثرٍ سقطت كتلتُه
  // بأرضيّة الكود الأرخى فخضرّ — وهو بعينه الانحدارُ الذي يُراد إمساكه.
  if (!m.modeId) return { status: "skip", detail: "لا data-mode-id على حاوية المحرّر — لا يُعرَف السطح" };
  const isProse = prose.has(m.modeId);
  if (expect && expect !== (isProse ? "prose" : "code")) return { status: "fail",
    detail: `قِيس محرّرٌ بلغة «${m.modeId}» (${isProse ? "نثر" : "كود"}) والمطلوبُ سطحُ ${expect === "prose" ? "النثر" : "الكود"} — ` +
      "لم يتبدّل التبويب، أو فُتحت العيّنةُ بلغةٍ غيرِ لغتها" };
  const ratio = isProse ? Math.max(m.extremesRatio, m.tashkeelRatio) : m.plainHamzaRatio;
  const floor = isProse ? `${ink.composedInkEm}em للنثر` : `${ink.plainInkEm}em للكود`;
  const margin = 1 - ratio;
  const d = `لغة «${m.modeId}» (${isProse ? "نثر" : "كود"}) · سطرُ المحرّر ${m.lineHeightPx}px (${m.lineHeightEm}em) · ` +
    `حبرُ العربيّة بلا تشكيل ${m.plainHamza}px` +
    (isProse ? ` · الأطراف ${m.extremes}px والمُشكَّلة ${m.tashkeel}px (كلفة التشكيل +${m.tashkeelExtraPx}px)` : "") +
    ` ⇒ نسبة ${ratio} (هامش ${(margin * 100).toFixed(1)}٪)`;
  if (!Number.isFinite(ratio) || !Number.isFinite(m.lineHeightPx)) return { status: "fail",
    detail: d + " — قياسٌ ليس رقمًا: المِجَسُّ لم يقرأ السطرَ أو الحبر، فلا حكم" };
  if (ratio > 1) return { status: "fail",
    detail: d + ` — يتجاوز السطر ⇒ يتداخل الحبرُ مع السطر المجاور. ارفع editor.lineHeight (الأرضيّة المقيسة ${floor})` };
  if (margin < MARGIN) return { status: "fail",
    detail: d + ` — الهامش دون ${(MARGIN * 100).toFixed(1)}٪: التداخلُ لم يقع بعدُ ويقع بأوّل محرفٍ أطول.` +
      ` ارفع editor.lineHeight في mihrab-shell (الأرضيّة المقيسة ${floor})` };
  // ‏**والقياسُ الحيُّ يطابق الملفّ** — وإلّا فالأرضيّةُ المكتوبةُ لم تعد قياسًا.
  const em = isProse ? m.extremes / m.fontSizePx : m.plainHamza / m.fontSizePx;
  const want = isProse ? ink.composedInkEm : ink.plainInkEm;
  if (!(Math.abs(em - want) <= want * MARGIN)) return { status: "fail",
    detail: d + ` — الحبرُ المقيس ${em.toFixed(3)}em يبتعد عن ${want}em في arabic_ink.measured.json أكثرَ من ` +
      `${(MARGIN * 100).toFixed(1)}٪: أعد القياس وحدّث الملفّ` };
  return { status: "pass", detail: d };
}
