// قواعدُ الحكم الصافية لمجسّ منتقي الأيقونات (‏icon_picker.live.mjs) [BR-15 · T55]: بلا تطبيقٍ ولا CDP، فتُختبر في
// ‏icon_picker_rules.test.mjs حيث يُختبر ports.test.mjs. كلُّ ما يقرّر «نجح» أو «فشل» أو «فجوة» هنا، والمجسُّ يقيس ويسأل.

/** محارفُ الاتّجاه التي يلفّ بها محراب النصوص (‏LRM/RLM والعزل): تُنزع قبل المقارنة. */
export const stripBidi = (s) => String(s ?? "").replace(/[‎‏⁦-⁩]/g, "").trim();

// ═════════════════ شواهدُ الحزمة ═════════════════
// الأنماطُ على حزمةٍ مصغَّرة: أسماءُ المتغيّرات بحروفٍ و`$`، والعربيّةُ مهرَّبةٌ \uXXXX بحروفٍ كبيرةٍ أو صغيرة، والمسافاتُ
// بين المرساة والخاصّيّة محدودةٌ بجسم الدالّة لا بعددٍ ثابتٍ قصير. قِيست على حزمة CI ‏1.143.18514.
export const WITNESS_PATTERNS = {
  // ‏[RTL-4] القسمُ 49 من mihrab-rtl.css في ورقة المنضدة: الشبكةُ تتبع اتّجاهَ الواجهة.
  grid: { file: "css", re: /icon-select-icons-container[^{]*\{[^}]*unicode-bidi:\s*normal/ },
  // ‏[RTL-4] دالّةُ الاتّجاه التي يسألها السهمان: اتّجاهُ domNode المحسوب، بعد مفاتيح سياق المنتقي.
  keys: { file: "js", re: /"iconSelectBoxInputEmpty"[^]{0,2000}?\.domNode\)\.direction\s*===\s*"rtl"/ },
  // ‏[RTL-5] الهامشُ المنطقيّ في layout(): بعد رسالة الخطأ «Insufficient width» في الدالّة نفسِها.
  layout: { file: "js", re: /"Insufficient width"[^]{0,2000}?\.style\.marginInlineEnd\s*=/ },
  // ‏[BR-11] ثوابتُ اسم القوس وبدائله متجاورة: "vscode" ثمّ "mihrab" ثمّ ["vscode","محراب"]. الثوابتُ من
  // ‏BRANDING_ICON_SELECT_ID و_LABEL و_ALIASES في assets/branding/manifest.py: تغييرُ قيمها أو ترتيبِ البدائل هناك يُحدِّث
  // هذا النمط، وإلّا حُكمت الحزمةُ «missing» (فشلٌ صاخبٌ لا صامت).
  label: { file: "js", re: /=\s*"vscode"\s*,\s*[\w$]+\s*=\s*"mihrab"\s*,\s*[\w$]+\s*=\s*\[\s*"vscode"\s*,\s*"(?:\\u0645\\u062d\\u0631\\u0627\\u0628|محراب)"\s*\]/i },
  // ‏[5a] قوسُ محراب قناعٌ على رمز VS Code في أيقونات الملفّات (‏mihrab-identity.css): ما يرسمه تبويبُ ملاحظات الإصدار.
  arch: { file: "css", re: /\.predefined-file-icon\.codicon-vscode:{1,2}before[^{]*\{[^}]*mask/ },
  // ‏[RTL-5] معجمُ العناوين يعرف العبارة (المفتاحُ إنجليزيّ فلا يمسّه تهريبُ العربيّة).
  lexicon: { file: "js", re: /["']persistent progress["']\s*:/ },
};

/**
 * من أين دخلت كلُّ رقعةٍ المستودع: ‏[المسارُ من الجذر، النصُّ الذي يُبحث عن أوّل إيداعٍ أضافه] — أو null فأوّلُ إيداعٍ أضاف
 * الملفَّ نفسَه (المرقِّعات). يقرؤه المجسُّ بـgit log، ويتحقّق اختبارُ الوحدة أنّ كلَّ مسارٍ موجودٌ وفيه نصُّه: ملفٌّ نُقل
 * ولم يُحدَّث هنا يُحمِّر الاختبارَ لا المجسَّ.
 */
export const INTRODUCED_BY = {
  grid: ["patches/mihrab-rtl.css", "icon-select-icons-container"],
  keys: ["build/patch_icon_select_rtl_keys.py", null],
  layout: ["build/patch_icon_select_rtl_layout.py", null],
  label: ["build/patch_icon_select_label.py", null],
  arch: ["patches/mihrab-identity.css", ".predefined-file-icon.codicon-vscode"],
  lexicon: ["patches/core/mihrabSettingsLexicon.ts", "'persistent progress'"],
};

/** ‏{grid, keys, …}: ‏true تحمل الرقعة · false لا تحملها · null لا ملفَّ يُقرأ. */
export function witnesses(js, css) {
  const out = {};
  for (const [k, { file, re }] of Object.entries(WITNESS_PATTERNS)) {
    const text = file === "css" ? css : js;
    out[k] = text == null ? null : re.test(text);
  }
  return out;
}

// ═════════════════ عمرُ الحزمة ═════════════════

/**
 * ساعةُ إيداع محراب الذي بُنيت منه الحزمة، من رقم إصدارها [VER-01]: ‏build.sh يلصق بوسم المنبع (آخرُ خاناته 0–5)
 * ‏`yday*24+hour` بأربع خانات (‏UTC، ‏yday من 1). فالخانةُ الثالثة خمسةُ أرقام: الأوّلُ من الوسم والأربعةُ الساعة.
 * والسنةُ غيرُ مكتوبة: أقربُ سنةٍ لا تجعل الساعةَ بعد ‏`now` بأكثرَ من يوم. ‏null إن لم يُقرأ (وسمٌ آخر، أو ختمُ ساعة البناء).
 */
export function commitHourFromVersion(version, now = Date.now()) {
  const m = /^\d+\.\d+\.([0-5])(\d{4})$/.exec(String(version ?? ""));
  if (!m) return null;
  const h = Number(m[2]), yday = Math.floor(h / 24), hour = h % 24;
  if (yday < 1 || yday > 366) return null;
  const year = new Date(now).getUTCFullYear();
  for (const y of [year, year - 1]) {
    const t = Date.UTC(y, 0, yday, hour);
    if (t <= now + 86400000) return t;
  }
  return null;
}

/**
 * حكمُ الشاهد على حزمةٍ عمرُها معروفٌ أو لا: ‏"carries" تقاس · ‏"stale" أقدمُ من الرقعة (فجوةٌ معلَنة) · ‏"missing"
 * أحدثُ منها ولا تحملها (فشل: سقطت خطوةٌ أو تعفّن الشاهد) · ‏"unknown" لا يُعرف (فجوة، وفي الوضع الصارم فشل).
 *
 * ساعةُ البناء تقريبٌ إلى الساعة: إيداعٌ أقدمُ من الرقعة في ساعة دخولها نفسِها يُحكم «missing» — فشلٌ كاذبٌ نادرٌ
 * مقبولٌ دون نجاحٍ كاذب.
 */
export function freshness(witness, buildHour, introducedAt) {
  if (witness === true) return "carries";
  if (witness == null || buildHour == null || introducedAt == null) return "unknown";
  const introHour = Math.floor(introducedAt / 3600000) * 3600000;
  return buildHour < introHour ? "stale" : "missing";
}

// ═════════════════ هندسةُ الشبكة ═════════════════

/**
 * الصفُّ الأوّل في شبكةٍ من اليمين: ‏row مستطيلاتُ رموزه بترتيبها، و`edge` حافّةُ المحتوى اليمنى (الحاويةُ ناقصَ حشوتِها
 * المنطقيّة الأولى). ‏discriminating: الفراغُ بين الرموز أكبرُ من التسامح، وإلّا فالهامشُ الفيزيائيُّ والمنطقيُّ لا يتفرّقان
 * في الصندوق (يبقى فحصُ الخصائص المضمَّنة وحده).
 */
export function rowVerdict(row, edge, tol = 1) {
  if (!Array.isArray(row) || row.length < 2) return { ok: false, discriminating: false, why: "أقلُّ من رمزين في الصفّ" };
  const before = edge - row[0].r;
  const inner = row.slice(1).map((x, i) => row[i].l - x.r);
  const step = Math.max(...inner);
  const uniform = inner.every(v => Math.abs(v - step) <= 0.5);
  return { before, inner, step, discriminating: step > tol, ok: Math.abs(before) <= tol && uniform };
}

/** الخصائصُ المضمَّنة: كلُّ رمزٍ بهامشٍ منطقيّ، والحاويةُ بحشوةٍ منطقيّة، ولا فيزيائيّ في أيّها. */
export function inlineStylesVerdict(iconStyles, containerStyle) {
  const physical = /\bmargin-(?:left|right)\s*:|\bpadding-(?:left|right)\s*:/;
  const bad = [containerStyle, ...iconStyles].filter(s => physical.test(s || ""));
  const iconsLogical = iconStyles.length > 0 && iconStyles.every(s => /margin-inline-end\s*:/.test(s || ""));
  const containerLogical = /padding-inline(?:-start)?\s*:/.test(containerStyle || "");
  return { ok: iconsLogical && containerLogical && bad.length === 0, bad, iconsLogical, containerLogical };
}

// ═════════════════ حبرُ القوس ═════════════════

/**
 * حكمُ حبر القوس من مقطع شريطٍ بارتفاع التبويب: ‏ink ‏{top,bottom} داخل المقطع أو null، ‏clipTop/clipH بإحداثيّات
 * الصفحة، و`hiddenInk` قراءةُ المقطع نفسه والقوسُ مخفيّ (يجب أن تكون null: الحبرُ القوسُ لا غيرُه).
 */
export function inkVerdict({ ink, clipTop, clipH, hiddenInk, labelCentre, tol = 1 }) {
  if (!ink) return { ok: false, why: "لا حبرَ في المقطع" };
  if (hiddenInk) return { ok: false, why: "الحبرُ باقٍ والقوسُ مخفيّ: المقطعُ يقرأ غيرَ القوس" };
  if (ink.top <= 0 || ink.bottom >= clipH - 1) return { ok: false, why: "الحبرُ يلمس حدَّ المقطع: لعلّه مقصوص" };
  const centre = clipTop + (ink.top + ink.bottom + 1) / 2;
  const off = centre - labelCentre;
  return { ok: Math.abs(off) <= tol, centre, off, height: ink.bottom - ink.top + 1 };
}
