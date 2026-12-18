// L3 حيّ: ورقةُ الزجاج تُرسَم فعلًا كما يقيسها L0 — ولا تحبس ما يطفو.
//
// ## لماذا هذا الملفّ موجود
// القسمُ الأوّل من الزجاج أنتج عيبَين وقتَ التشغيل لم يرَهما أيُّ حارسٍ ساكن، واكتُشف كلاهما
// بقياسٍ يدويّ (مراجعةُ الاختبارات):
//   ‏(١) ‏`isolation: isolate` على البطاقات جعل كلَّ بطاقةٍ سياقَ تكديسٍ يحبس ما يطفو منها (قائمةُ
//       الإكمال في صندوق الالتزام) فيظهر **خلف** المحرّر.
//   ‏(٢) ولمّا أُزيل، سقطت طبقةُ الزجاج (‏`::before` بـ`z-index: -1`) إلى سياق الشبكة، وهناك لا يموّه
//       Chromium ما خلفها — فصارت الزخرفةُ حادّةً خلف البطاقات والحارسُ أخضر.
// وحرّاسُ L0 تحفظ **الإصلاح** (نصَّ الورقة) لا **السلوك**. وحتّى الأنماطُ المحسوبةُ قد «تصحّ» والرسمُ خطأ:
// ‏`backdrop-filter` يبقى محسوبًا على طبقةٍ مخفيّة (مراجعةُ الاختبارات، الجولة التالية). فالمعيارُ هنا **البكسل**.
//
// ## ما يقيسه — في السمتين (لكلٍّ منهما تشبيعٌ ولمعةٌ تخصّانها، فتُطلَق النافذةُ مرّةً لكلّ سمة)
//   ‏١. الزجاجُ مُفعَّل: صنفُ البوّابة وصنفُ السمة على القشرة.
//   ‏٢. لكلّ بطاقة (الشريطُ الجانبيّ · اللوحة · شريطُ الأنشطة): الطبقةُ **مرسومة** (ظاهرةٌ وبمقاس البطاقة)،
//      وتموِّه (‏backdrop-filter)، وترتيبُها تحت المحتوى بلا z-index، والبطاقةُ وأبناؤها ليسوا سياقَ تكديس.
//   ‏٣. **البكسل**: تُرسَم على القشرة خطوطٌ مائلةٌ حادّةٌ للاختبار (أسودُ وأبيض)، وتُصوَّر منطقةٌ فارغةٌ من الشريط
//      الجانبيّ واللوحة فتكون **ناعمة** — الخطوطُ ممحوّةٌ بالتمويه — وتُصوَّر الفجوةُ بين المحرّر واللوحة فتكون
//      **حادّة** (شاهدٌ أنّ الخطوطَ رُسمت فعلًا). كانت الزخرفةُ النجميّةُ مادّةَ القياس، ثمّ حُذفت من القشرة
//      (القسم 2)، فصارت خطوطُ الاختبار مادّتَه — ومنطقةٌ بلا شيءٍ حادٍّ خلفها ناعمةٌ بزجاجٍ أو بلا زجاج.
//   ‏٤. **السلوك**: عنصرٌ مموضَعٌ ثابتًا بـz-index عالٍ يُلحَق بأعمق عنصرٍ في صفّ الشجرة (فيمرّ بكلّ أسلافه)
//      ويوضَع فوق المحرّر — كما تفعل قائمةُ الإكمال — فيُرجعه `elementFromPoint` لا المحرّر.
//   ‏٥. شريطُ التقدّم في البطاقة كتلةُ احتوائه البطاقةُ (يبقى عند حدّ العنوان — مراجعةُ الشيفرة).
//   ‏٦. شريطُ التبويبات بلون المحرّر (افتراضُ حارس الحبّات في L0 — مراجعةُ الاختبارات).
//   ‏٧. **فجوةُ البطاقات** (‏build/patch_floating_gap.py): المسافةُ بين كلّ بطاقةٍ وجارتها الأقرب (أفقيًّا ورأسيًّا،
//      وشريطُ الأنشطة وشريطُ الحالة منها) والهامشان الخارجيّان = ‏GAP_PX، ومحتوى كلّ بطاقةٍ داخلَ حدودها. الشيفرةُ
//      تُنقص المحتوى بالهامش والورقةُ ترسمه — ولو اختلفتا لاختلفت الفجوةُ أو فاض المحتوى، فيُقاس هنا (مراجعةُ
//      الشيفرة). **والفجوةُ تتبع السمة** (القسم 2ب): بسمة محراب ‎GAP_PX‎، ثمّ «Default Dark Modern» بلا إعادة
//      تشغيل ‎UPSTREAM_GAP_PX‎ (‏4، المنبع)، ثمّ بالعودة ‎GAP_PX‎. وشاشةُ البدء تختفي قبل أن يقيس هذا الملفّ،
//      فشاهدُها L2 (‏check_injected.py). والهامشُ العلويّ تحت شريط العنوان لا يُقاس: ‎7px‎ اليومَ، ويُعالَج مع
//      بطاقة العنوان.
//
// ## العزل
// ملفُّ تعريفٍ مؤقّت ومجلّدُ عملٍ مؤقّت لكلّ سمة؛ لا يُكتَب شيءٌ في محرّر.
//
// الاستعمال: node tests/runtime/glass.live.mjs [--exe <Mihrab.exe>] [--keep] [--port N] [--only <themes|boot|accent|firstrun|window>] [--foreground]
//   (أو MIHRAB_EXE). الافتراضيُّ الحزمةُ المشحونة في .upstream/VSCode-win32-x64.
// خرج 0 = نجاح · 1 = توكيدٌ فشل · 2 = خطأ تشغيليّ.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { inflateSync } from "node:zlib";
import { CDP, sleep, key, insertText, activateTab, listTargets, portArgOrExit, assertPortFree } from "./harness.mjs";
import { parsePortArg } from "./ports.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
const argv = process.argv.slice(2);
const argVal = (f) => { const i = argv.indexOf(f); return i >= 0 ? argv[i + 1] : undefined; };
const ONLY = argVal("--only"); // جولةٌ واحدة (للتشخيص) — والفحصُ الكاملُ بلاه
const EXE = argVal("--exe") || process.env.MIHRAB_EXE || join(ROOT, ".upstream", "VSCode-win32-x64", "Mihrab.exe");
// المنفذُ قابلٌ للتجاوز (‏--port، ثمّ MIHRAB_L3_PORT)، ويُرفَض إن كان مشغولًا: نافذةٌ أخرى عليه تجعل الفحصَ يقيسها ويرسل إليها
// مفاتيح، والنافذةُ الجديدةُ تفشل في حجزه صامتةً (مراجعةُ الاختبارات: قِيس — تشغيلٌ متزامنٌ أفسد آخرَ بـ21 إخفاقًا زائفًا).
const ENV_PORT = process.env.MIHRAB_L3_PORT;
// قيمةٌ فاسدةٌ في المتغيّر (و`--port` غائبٌ يغلبه) تُسمّيه هو: لو مُرِّرت افتراضًا لـportArgOrExit لَلامت الرسالةُ `--port`.
if (ENV_PORT && !argv.includes("--port") && parsePortArg(["--port", ENV_PORT], 0).error) {
  console.error(`❌ MIHRAB_L3_PORT=«${ENV_PORT}» ليس رقمَ منفذٍ بين 1 و65535`); process.exit(2);
}
const PORT = portArgOrExit(argv, Number(ENV_PORT) || 9336);
const KEEP = argv.includes("--keep");
// [AC-05] الشفافيّةُ المركَّبةُ بالبكسل تُظهر محرابَ فوق نوافذ المستخدم ثوانيَ: لا تُقاس إلّا بطلبه.
const FOREGROUND = argv.includes("--foreground");
const THEMES = ["محراب الداكنة", "محراب الفاتحة"];
// متوسّطُ الفرق المطلق في الإضاءة (‎0–255‎) بين البكسلات المتجاورة في منطقةٍ فارغة. قِيس على تطبيق المراجعة فوق
// خطوط الاختبار (القسم 2): خلف بطاقةٍ تموِّه ‎0.11–0.13‎ في السمتين؛ وبلا تمويه (‏z-index سالب، أو طبقةٌ مخفيّة، أو
// ‏blur(0)، أو الفاتحةُ بلا backdrop-filter) ‎38–72‎؛ والشاهدُ الحادُّ في الفجوة ‎51–72‎ ويُشترط ‎≥3×الحدّ‎. فالحدُّ
// ‎0.45‎ بهامشٍ واسعٍ من الطرفين. (وعلى الزخرفة النجميّة قبل القسم 2 كانت ‎0.13–0.14‎ مقابل ‎0.67–1.41‎.)
const SMOOTH_MAX = Number(process.env.MIHRAB_GLASS_SMOOTH_MAX) || 0.45;
// الفجوةُ من المُرقِّع نفسِه لا مكتوبةً هنا (‏GAP_PX في build/patch_floating_gap.py): يشهد هذا الملفُّ أنّ ما يكتبه
// المرقِّعُ هو ما يُرسَم، لا أنّ الرقمَ صحيح — صحّتُه يحرسها L0 (‏FLOATING_GAP_DESIGN_PX).
const GAP_PX = Number(/^GAP_PX\s*=\s*(\d+)\s*$/m.exec(readFileSync(join(ROOT, "build", "patch_floating_gap.py"), "utf8"))?.[1]);
// تقريبُ المواضع إلى بكسل الجهاز (‏DPR كسريّ) يحرّك الحافّةَ نصفَ بكسل.
const GAP_TOL = 0.75;
// فجوةُ المنبع في السمات الأخرى، وسمةٌ مضمَّنةٌ غيرُ محراب يُبدَّل إليها (القسم 2ب).
const UPSTREAM_GAP_PX = Number(/^UPSTREAM_GAP_PX\s*=\s*(\d+)\s*$/m.exec(readFileSync(join(ROOT, "build", "patch_floating_gap.py"), "utf8"))?.[1]);
const OTHER_THEME = "Default Dark Modern";
// ‏Ctrl على ويندوز ولينكس، و⌘ على ماك — اختصاراتُ المنضدة (‏Ctrl+B · Ctrl+Alt+B · Ctrl+Shift+M) تتبع المنصّة (مراجعةُ الشيفرة).
const MOD_CMD = process.platform === "darwin" ? 4 : 2;

if (!existsSync(EXE)) { console.error(`❌ لا حزمة: ${EXE}`); process.exit(2); }

function cleanEnv() {
  const env = { ...process.env };
  delete env.ELECTRON_RUN_AS_NODE;
  for (const k of Object.keys(env)) if (k.startsWith("VSCODE_")) delete env[k];
  return env;
}

let failed = 0;
const ok = (name, detail = "") => console.log(`  ✅ ${name}${detail ? " — " + detail : ""}`);
const bad = (name, detail) => { failed++; console.log(`  ❌ ${name} — ${detail}`); };

async function attach(timeoutMs = 120000) {
  const t0 = Date.now();
  for (;;) {
    try { return await CDP.attach(PORT); } catch (e) {
      if (Date.now() - t0 > timeoutMs) throw new Error(`تعذّر الاتّصال بـCDP: ${e.message}`);
      await sleep(1500);
    }
  }
}

async function waitFor(cdp, expr, timeoutMs = 60000) {
  const t0 = Date.now();
  for (;;) {
    if (await cdp.evaluate(expr)) return true;
    if (Date.now() - t0 > timeoutMs) return false;
    await sleep(500);
  }
}

/** يفكّ PNG (‏8 بت، RGB/RGBA، بلا تشابك — ما يُخرجه Chromium) إلى إضاءةٍ لكلّ بكسل. */
function pngLuma(buf) {
  let p = 8, w = 0, h = 0, ct = 0;
  const idat = [];
  while (p < buf.length) {
    const len = buf.readUInt32BE(p), type = buf.toString("ascii", p + 4, p + 8), data = buf.subarray(p + 8, p + 8 + len);
    if (type === "IHDR") { w = data.readUInt32BE(0); h = data.readUInt32BE(4); ct = data[9]; if (data[8] !== 8 || data[12] !== 0) throw new Error("PNG غيرُ مدعوم"); }
    else if (type === "IDAT") idat.push(data);
    else if (type === "IEND") break;
    p += 12 + len;
  }
  const bpp = ct === 6 ? 4 : ct === 2 ? 3 : (() => { throw new Error("نوعُ لونٍ غيرُ مدعوم"); })();
  const raw = inflateSync(Buffer.concat(idat)), stride = w * bpp, out = new Uint8Array(w * h * bpp);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], src = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1));
    for (let x = 0; x < stride; x++) {
      const a = x >= bpp ? out[y * stride + x - bpp] : 0, b = y ? out[(y - 1) * stride + x] : 0;
      const c = x >= bpp && y ? out[(y - 1) * stride + x - bpp] : 0;
      let v = src[x];
      if (f === 1) v += a; else if (f === 2) v += b; else if (f === 3) v += (a + b) >> 1;
      else if (f === 4) { const pp = a + b - c, pa = Math.abs(pp - a), pb = Math.abs(pp - b), pc = Math.abs(pp - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      out[y * stride + x] = v & 255;
    }
  }
  const luma = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) luma[i] = 0.2126 * out[i * bpp] + 0.7152 * out[i * bpp + 1] + 0.0722 * out[i * bpp + 2];
  return { w, h, luma };
}

/** متوسّطُ الفرق المطلق في الإضاءة بين المتجاورات أفقيًّا وعموديًّا: الحادُّ يرتفع، والمموَّهُ يقارب الصفر. */
function roughness({ w, h, luma }) {
  let s = 0, n = 0;
  for (let y = 0; y < h - 1; y++) for (let x = 0; x < w - 1; x++) {
    const v = luma[y * w + x];
    s += Math.abs(v - luma[y * w + x + 1]) + Math.abs(v - luma[(y + 1) * w + x]); n += 2;
  }
  return s / n;
}

// ٧. فجوةُ البطاقات ومحتواها داخلَها — تُقاس مرّاتٍ في الجلسة الواحدة (السمةُ تتبدّل بلا إعادة تشغيل).
function measureCards(cdp) {
  return cdp.evaluate(`(() => {
    // شريطُ الأنشطة وشريطُ الحالة بطاقتان في الفجوات، لا في فحص المحتوى: محتوى شريط الأنشطة يفيض ‎2.2px‎ في
    // RTL بقاعدةٍ فيزيائيّةٍ في المنبع مستقلّةٍ عن الفجوة (مراجعةُ الاختبارات، مسجّلةٌ للمتابعة).
    const parts = ["activitybar", "sidebar", "editor", "panel", "auxiliarybar", "statusbar"].map(n => document.querySelector(".part." + n))
      .filter(p => p && p.offsetParent).map(p => {
        const r = p.getBoundingClientRect(), c = p.querySelector(":scope > .content");
        const q = c && c.getBoundingClientRect(), n = p.className.split(" ")[1];
        const cs = getComputedStyle(p);
        const square = ["borderTopLeftRadius", "borderTopRightRadius", "borderBottomLeftRadius", "borderBottomRightRadius"]
          .filter(k => parseFloat(cs[k]) === 0).length;
        return { n, l: r.left, r: r.right, t: r.top, b: r.bottom, cell: p.parentElement.getBoundingClientRect().width, square,
                 c: q && !["activitybar", "statusbar"].includes(n) && { l: q.left, r: q.right, t: q.top, b: q.bottom } };
      });
    // لكلّ بطاقةٍ جارتُها **الأقرب** يمينًا وتحتًا بين ما يشاركها المحورَ الآخر — لا تصفيةَ بالمسافة: فجوةٌ خاطئةٌ
    // كبيرةٌ كانت تُسقَط صامتةً بحدّ ‎40px‎ (مراجعةُ الشيفرة).
    const gaps = [];
    for (const a of parts) {
      const right = parts.filter(b => b !== a && Math.min(a.b, b.b) - Math.max(a.t, b.t) > 20 && b.l >= a.r - 1)
        .sort((x, y) => x.l - y.l)[0];
      const below = parts.filter(b => b !== a && Math.min(a.r, b.r) - Math.max(a.l, b.l) > 20 && b.t >= a.b - 1)
        .sort((x, y) => x.t - y.t)[0];
      if (right) gaps.push({ pair: a.n + "|" + right.n, gap: right.l - a.r });
      if (below) gaps.push({ pair: a.n + "/" + below.n, gap: below.t - a.b });
    }
    // الهامشُ الخارجيّ: من حافّة المنضدة إلى أقرب بطاقة (‏outer-margin، يغيّره المرقِّعُ أيضًا). شريطُ الحالة
    // يمتدّ من حافّةٍ إلى حافّةٍ ملتصقًا بالأسفل (قِيس: 0px)، فلا يدخل هنا؛ وهامشُه (‏statusbar-margin) هو
    // الفجوةُ فوقه، مقيسةً أعلاه (‏…/statusbar).
    const wb = document.querySelector(".monaco-workbench").getBoundingClientRect();
    const cardsOnly = parts.filter(r => r.n !== "statusbar");
    gaps.push({ pair: "حافّة←يسار", gap: Math.min(...cardsOnly.map(r => r.l)) - wb.left },
              { pair: "يمين→حافّة", gap: wb.right - Math.max(...cardsOnly.map(r => r.r)) });
    return { parts, gaps };
  })()`);
}

// بعد تبديلٍ حيٍّ للهوامش يبقى محتوى الشريطين الجانبيّين أضيقَ من بطاقته ببكسلٍ واحدٍ زيادةً على الحدّ — **في المنبع نفسه**:
// قِيس بتبديل الكثافة (مضغوطة ثمّ افتراضيّة) على سمةٍ غيرِ محراب بلا أيّ شيفرةٍ لنا: المحتوى ‎293.4‎ بدل ‎294.4‎ والحافّةُ
// ‎1.8px‎ (أي ‎0.8‎ الحدّ + بكسل). وعطبُ القسم 2ب الذي أمسكه هذا الفحص كان ‎6.8px‎.
// وهو **على الحافّة اليسرى للشريطين الجانبيّين وحدهما، وفي ساق التقلّص (‎10→4‎) وحدها** — كذا قِيس في المنبع وعندنا
// (مراجعةُ الاختبارات). فلا يُقبَل إلّا هناك، وبهامش ‎0.1‎ لا ‎0.75‎ (مراجعةُ الشيفرة: كان الحدُّ يقبل ‎2.55‎).
const UNDERFILL_FRESH = 0.8, UNDERFILL_SWITCHED_LEFT = 1.8, SIDEBARS = ["sidebar", "auxiliarybar"];

async function checkGaps(cdp, want, tag, shrinkLeg = false, need = []) {
  const cards = await measureCards(cdp);
  // بطاقةٌ مطلوبةٌ غائبة تُعلَن لا تُتخطّى: جولةٌ بلا لوحةٍ كانت تُنقص الفحوصَ صامتةً (قِيس: ‎306‎ بدل ‎311‎).
  for (const n of need) if (!cards.parts.some(x => x.n === n)) bad(`${tag}${n}: ظاهرةٌ لتُقاس`, "غائبة — لا يُقاس ما حولها");
  if (!cards.gaps.length) bad(`${tag}فجوةُ البطاقات`, "لا بطاقتين متجاورتين تُقاس بينهما الفجوة");
  for (const g of cards.gaps) {
    // الشريطُ الجانبيّ وشريطُ الأنشطة: بطاقتان بينهما الفجوةُ نفسُها مع سمتَي محراب (‏build/patch_activitybar_card.py،
    // القسم 3)، وسكّةٌ واحدةٌ بلا فجوةٍ كالمنبع مع غيرهما وفي المضغوطة (‏FLOATING_PANEL_INNER_MARGIN، ‏meetsActivityBarRail).
    // ‏`want === GAP_PX` يعني سمةَ محراب خارج المضغوطة.
    const rail = /^(sidebar\|activitybar|activitybar\|sidebar)$/.test(g.pair);
    const w = rail && want !== GAP_PX ? 0 : want;
    if (Math.abs(g.gap - w) <= GAP_TOL) ok(`${tag}فجوةُ ${g.pair} = ${w}px`, g.gap.toFixed(2));
    else bad(`${tag}فجوةُ ${g.pair} = ${w}px`, `${g.gap.toFixed(2)}px — الشيفرةُ والورقةُ مختلفتان على الهامش، أو لم تتبع السمة؟`);
  }
  for (const p of cards.parts) {
    if (!p.c) continue;
    const over = Math.max(p.l - p.c.l, p.c.r - p.r, p.t - p.c.t, p.c.b - p.b);
    // ويملأ عرضَها (لا يقصر عنها إلّا بالحدّ ‎0.8px‎ — قِيس): شيفرةٌ تُنقص ‎10‎ وورقةٌ ترسم ‎4‎ تُبقي المحتوى
    // داخلَ البطاقة أضيقَ منها بستّة بكسلات، فلا يراه فحصُ الفيضان وحده. (رأسيًّا لا: العنوانُ فوق المحتوى.)
    const insetL = p.c.l - p.l, insetR = p.r - p.c.r;
    const limitL = shrinkLeg && SIDEBARS.includes(p.n) ? UNDERFILL_SWITCHED_LEFT + 0.1 : UNDERFILL_FRESH + GAP_TOL;
    if (over <= GAP_TOL && insetR <= UNDERFILL_FRESH + GAP_TOL && insetL <= limitL) ok(`${tag}${p.n}: المحتوى يملأ بطاقته ولا يفيض`, `حافّة ${insetL.toFixed(2)}/${insetR.toFixed(2)}px`);
    else bad(`${tag}${p.n}: المحتوى يملأ بطاقته ولا يفيض`, `يفيض ${over.toFixed(1)}px · يقصر ${insetL.toFixed(1)}/${insetR.toFixed(1)}px (يسار/يمين) — الشيفرةُ تُنقص هامشًا غيرَ الذي ترسمه الورقة`);
  }
  // زوايا الشريطين (القسم 3): مع سمة محراب خارج المضغوطة بطاقتان مستديرتا الزوايا الأربع؛ ومع غيرها سكّةٌ واحدةٌ
  // يتنازل فيها الشريطُ الجانبيّ عن زاويتيه المواجهتين لشريط الأنشطة (كالمنبع).
  const side = cards.parts.find(x => x.n === "sidebar"), bar = cards.parts.find(x => x.n === "activitybar");
  if (side && bar && want !== 0) {
    const card = want === GAP_PX;
    for (const [p, need] of [[side, card ? 0 : 2], [bar, card ? 0 : null]]) {
      if (need === null) continue;
      if (p.square === need) ok(`${tag}${p.n}: ${card ? "بطاقةٌ مستديرةُ الزوايا الأربع" : "سكّةٌ مع شريط الأنشطة (زاويتان قائمتان)"}`);
      else bad(`${tag}${p.n}: ${card ? "بطاقةٌ مستديرةُ الزوايا الأربع" : "سكّةٌ مع شريط الأنشطة"}`, `زوايا قائمة: ${p.square} لا ${need}`);
    }
  }
  return cards;
}

// ٨. القوائمُ (القسم 3): قائمةُ السياق في المحرّر تُرسَم في shadow DOM؛ ورقةُ الزجاج تضبط متغيّراتِها على المضيف.
//    مع سمة محراب: بندٌ ‎30px‎، وزوايا ‎14px‎، وتمويهُ البطاقات (‏28px)؛ ومع غيرها قيمُ المنبع (‏24px · ‎12px‎) — رقعةُ
//    ‏patch_menu_tokens.py لا تغيّر بكسلًا بلا الورقة.
// درجاتُ النافذة القصيرة في الورقة (‏@media max-height): ارتفاعُ بند القائمة في سمتَي محراب بحسب ارتفاع النافذة.
// جدولٌ واحدٌ يقرؤه الموضعان (مراجعتا الشيفرة والاختبارات)؛ ويحرس L0 أنّ الورقة تطابقه.
const MENU_TIERS = [[756, 24], [804, 26], [848, 28]];
const glassItemH = vh => (MENU_TIERS.find(([max]) => vh <= max) || [0, 30])[1];

async function checkMenus(cdp, tag, glass, opener = "context", kbOpacity = 0.7) {
  // ‏"context": قائمةُ السياق على صفٍّ في المستكشف (المحرّرُ قد يعرض صفحةَ الترحيب فلا قائمةَ له).
  // ‏"menubar": أوّلُ قائمةٍ في شريط القوائم (ملف) — حاويتُها ‏.menubar-menu-items-holder، في الصفحة (قِيس).
  // ‏"editor": قائمةُ السياق في المحرّر — **في shadow DOM** (‏editor.useShadowDOM)، بخلاف قائمة المستكشف التي في الصفحة.
  //    ‏`.shadow-root-host:has(...)` لا يراها، وسقطت بها كلُّها إلى قيم المنبع ولم يُمسَك (مراجعتا الشيفرة والاختبارات).
  const what = opener === "menubar" ? "قائمةُ شريط القوائم" : opener === "editor" ? "قائمةُ سياق المحرّر" : "قائمةُ السياق";
  if (opener === "editor" && !await activateTab(cdp, "مثال")) { bad(`${tag}${what}`, "لا تبويبَ للملفّ"); return; }
  const target = opener === "menubar" ? ".menubar .menubar-menu-button" : opener === "editor" ? ".part.editor .monaco-editor .view-line" : ".part.sidebar .monaco-list-row";
  const at = await cdp.evaluate(`(() => { const r = document.querySelector(${JSON.stringify(target)})?.getBoundingClientRect();
    return r ? { x: r.left + Math.min(40, r.width / 2), y: r.top + r.height / 2 } : null; })()`);
  if (!at) { bad(`${tag}${what}`, "لا موضعَ يُنقر لفتحها"); return; }
  const open = async () => {
    await cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: at.x, y: at.y });
    for (const type of ["mousePressed", "mouseReleased"]) {
      await cdp.cmd("Input.dispatchMouseEvent", { type, x: at.x, y: at.y, button: opener === "menubar" ? "left" : "right", clickCount: 1 });
    }
  };
  await open();
  // القائمةُ في الصفحة (‏.context-view.monaco-menu-container، وزجاجُها في ::before — قِيس على 1.143) أو في shadow DOM.
  const probe = `(() => {
      // ‏ref(css): لونٌ محسوبٌ داخل الحاوية نفسِها (فيرث متغيّراتِها) — للمقارنة لا للرسم.
      const ref = (cont, css) => { const d = document.createElement("div"); d.style.background = css; cont.appendChild(d);
        const c = getComputedStyle(d).backgroundColor; d.remove(); return c; };
      const measure = (cont) => { const item = cont.querySelector(".action-menu-item"); if (!item) return null;
        const ib = item.getBoundingClientRect(); if (!ib.height) return null; const b = getComputedStyle(cont, "::before");
        const ic = getComputedStyle(item);
        return { h: parseFloat(ic.height), radius: parseFloat(b.borderTopLeftRadius), itemRadius: parseFloat(ic.borderTopLeftRadius),
                 blur: b.content === "none" ? "none" : b.backdropFilter, bg: b.backgroundColor,
                 // الخلفيّةُ نفسُها **بلا صبغة**: إن ساوتها خلفيّةُ القائمة فالصبغةُ (‏--mihrab-glass-menu-tint) غائبة.
                 untinted: ref(cont, "color-mix(in srgb, var(--modern-ui-solid-menu-background) calc(var(--modern-ui-glass-opacity, 80%) - 10%), transparent)"),
                 // ما يجب أن يكونه البندُ المحدَّد (تجاوزُ ‏list.hoverBackground في القائمة).
                 selRef: ref(cont, "color-mix(in srgb, var(--vscode-focusBorder) var(--mihrab-glass-menu-selection), transparent)"),
                 edgeRef: ref(cont, "var(--vscode-menu-selectionBorder)"),
                 kb: (() => { const k = cont.querySelector(".action-item:not(.disabled) .keybinding:not([hidden])"); return k ? parseFloat(getComputedStyle(k).opacity) : null; })(),
                 shadow: cont.getRootNode() instanceof ShadowRoot, dpr: devicePixelRatio, vh: innerHeight,
                 first: { x: ib.left + ib.width / 2, y: ib.top + ib.height / 2 } }; };
      for (const cv of document.querySelectorAll(".context-view.monaco-menu-container, .menubar-menu-items-holder.monaco-menu-container")) { const m = measure(cv); if (m) return m; }
      for (const h of document.querySelectorAll(".shadow-root-host")) { const c = h.shadowRoot?.querySelector(".monaco-menu-container"); const n = c && measure(c); if (n) return n; }
      return null; })()`;
  let m = null, edge = null;
  for (let attempt = 0; attempt < 2 && !m; attempt++) {
    // ‏**محاولةٌ ثانية**: بعد سلسلةٍ طويلةٍ من التبديل قد يلتقط النقرةَ الأولى ما بقي مفتوحًا (قِيس متقطّعًا).
    if (attempt) { await key(cdp, 27, "Escape", 0); await sleep(500); await open(); }
    for (let i = 0; i < 20 && !m; i++) { m = await cdp.evaluate(probe); if (!m) await sleep(250); }
  }
  let hover = null;
  if (m && glass === true) {
    // المرورُ بالفأرة على أوّل بند: خلفيّتُه صبغةُ التمييز التي تضبطها الورقة (مراجعةُ الاختبارات: حذفُ التجاوز كان يمرّ).
    // ‏**محاولاتٌ ثلاث**: قِيس مرّةً في الجولة الأولى لا بندَ مركَّزَ بعد المرور ولا بعد ‏↓ — فالقائمةُ لم تملك التركيز أو
    // أُغلقت، والسببُ غيرُ مُثبَت (مراجعةُ الاختبارات). قبل كلّ إعادةٍ يُتحقَّق أنّها ما زالت مفتوحة (وإلّا تُفتح ثانيةً)،
    // ويُخرَج المؤشّرُ ثمّ يُعاد فيُطلَق ‏mouseover من جديد؛ وتُطبَع الإعادةُ كي لا يختفي تكرارُها.
    const menuOpen = `!!(document.querySelector(".context-view.monaco-menu-container .monaco-menu, .menubar-menu-items-holder .monaco-menu")
      || [...document.querySelectorAll(".shadow-root-host")].some(h => h.shadowRoot?.querySelector(".monaco-menu")))`;
    let retries = 0;
    for (let t = 0; t < 3 && !hover; t++) {
      if (t) {
        retries++;
        if (!await cdp.evaluate(menuOpen)) {
          await open(); await sleep(1000);
          const again = await cdp.evaluate(probe); if (again) m.first = again.first;   // القائمةُ الجديدة قد تقع في موضعٍ آخر
        }
        // خارجَ البند إلى منتصف المحرّر (لا ‏(2,2) — في الواجهة اليمنى-يسرى قد يقع على أزرار النافذة أو زرّ قائمةٍ آخر — مراجعةُ الشيفرة).
        const away = await cdp.evaluate(`(() => { const r = document.querySelector(".part.editor")?.getBoundingClientRect(); return r ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : { x: 400, y: 400 }; })()`);
        await cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: away.x, y: away.y }); await sleep(150);
      }
      await cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: m.first.x, y: m.first.y });
      await sleep(400);
      hover = await cdp.evaluate(`(() => { const roots = [document, ...[...document.querySelectorAll(".shadow-root-host")].map(h => h.shadowRoot).filter(Boolean)];
        // البندُ المركَّز **تحت المؤشّر** — لا أيُّ مركَّز (مراجعةُ الشيفرة): بندٌ مركَّزٌ مسبقًا كان يُقاس مكانَه.
        for (const r of roots) { const f = r.querySelector(".monaco-menu .action-item.focused:hover > .action-menu-item"); if (!f) continue;
          const c = getComputedStyle(f); return { bg: c.backgroundColor, outline: c.outlineStyle }; } return null; })()`);
    }
    if (retries) console.log(`    ⚠ [أُعيد ×${retries}] لا بندَ مركَّزَ تحت المؤشّر في ${tag}${what} — إن تكرّر فهو عيبُ تركيزٍ لا توقيت (مراجعةُ الاختبارات)`);
    // تنقُّلُ لوحة المفاتيح (‏↓): البندُ المحدَّد بحافّةٍ بلون نصّ القائمة (‏menu.selectionBorder، ‏:focus-visible) — مؤشّرُ حالةٍ
    // ‎≥3:1‎ حيث الصبغةُ وحدها ‎1.6:1‎ (مراجعةُ التجربة).
    await key(cdp, 40, "ArrowDown", 0);
    await sleep(400);
    edge = await cdp.evaluate(`(() => { const roots = [document, ...[...document.querySelectorAll(".shadow-root-host")].map(h => h.shadowRoot).filter(Boolean)];
      for (const r of roots) { const f = r.querySelector(".monaco-menu .action-item.focused > .action-menu-item"); if (!f) continue;
        const c = getComputedStyle(f); return { style: c.outlineStyle, width: parseFloat(c.outlineWidth), color: c.outlineColor }; } return null; })()`);
  }
  await key(cdp, 27, "Escape", 0);
  await sleep(400);
  if (!m) { bad(`${tag}${what}`, "لم تظهر"); return; }
  // موضعُ القائمة: قائمةُ المحرّر في الظلّ، والباقيتان في الصفحة — وإلّا نجح فرعُ "editor" دون أن يمسّ مسارَ الظلّ
  // الذي سقط به ‏:has() (مراجعةُ الاختبارات).
  const wantShadow = opener === "editor";
  if (m.shadow === wantShadow) ok(`${tag}${what}: ${wantShadow ? "في shadow DOM" : "في الصفحة"}`, String(m.shadow));
  else bad(`${tag}${what}: ${wantShadow ? "في shadow DOM" : "في الصفحة"}`, `shadow = ${m.shadow} — تغيّر موضعُها فلا يُختبر المسارُ المقصود`);
  // ‏glass: سمةُ محراب؛ false: سمةٌ أخرى بزجاج المنبع (‏12px)؛ "hc": التباينُ العالي بلا زجاجٍ أصلًا (لا تمويه).
  // ارتفاعُ البند في سمتَي محراب يتبع ارتفاعَ النافذة (درجاتُ النافذة القصيرة في الورقة، ‏MENU_TIERS): ‎30px‎ فوق ‎844px‎،
  // ثمّ ‎28‎ و‎26‎ و‎24px‎ حتّى ‎752px‎ — فنافذةُ القياس نفسُها قد تكون قصيرة (حاسوبٌ بتحجيم ‎125%‎).
  const glassH = glassItemH(m.vh);
  const [h, r, b] = glass === true ? [glassH, 14, "28px"] : glass === "hc" ? [24, null, null] : [24, null, "12px"];
  // الارتفاعُ من النمط المحسوب لا من المستطيل: ‏DPR كسريٌّ كان يقرّب ‎24‎ إلى ‎23‎ فلا يتميّز المنبعُ عن جاره (مراجعةُ الاختبارات).
  if (Math.abs(m.h - h) <= 0.5) ok(`${tag}${what}: ارتفاعُ البند ${h}px`, `${m.h}px`);
  else bad(`${tag}${what}: ارتفاعُ البند ${h}px`, `${m.h}px — ${glass ? "متغيّرُ القوائم لا يبلغها أو الرقعةُ غائبة" : "الرقعةُ غيّرت ما لا تمسّه بلا الورقة"}`);
  if (r !== null) {
    if (Math.abs(m.radius - r) <= 0.5) ok(`${tag}${what}: زوايا ${r}px`, `${m.radius}px`);
    else bad(`${tag}${what}: زوايا ${r}px`, `${m.radius}px`);
  }
  if (glass === true) {
    // زوايا البند ‎8px‎ (‏--vscode-cornerRadius-medium في القائمة)، والصبغةُ حاضرة، والتحديدُ صبغةُ التمييز — قيمٌ لا يحرسها غيرُ هذا.
    if (Math.abs(m.itemRadius - 8) <= 0.5) ok(`${tag}${what}: زوايا البند 8px`, `${m.itemRadius}px`);
    else bad(`${tag}${what}: زوايا البند 8px`, `${m.itemRadius}px`);
    if (m.bg !== m.untinted) ok(`${tag}${what}: الخلفيّةُ مصبوغةٌ بلون التمييز`, m.bg);
    else bad(`${tag}${what}: الخلفيّةُ مصبوغةٌ بلون التمييز`, `${m.bg} = بلا صبغة`);
    if (hover?.bg === m.selRef) ok(`${tag}${what}: البندُ المحدَّد صبغةُ التمييز`, hover.bg);
    else bad(`${tag}${what}: البندُ المحدَّد صبغةُ التمييز`, `${hover?.bg} لا ${m.selRef}`);
    // المرورُ بالفأرة **بلا حافّة** — الصبغةُ وحدها؛ الحافّةُ للوحة المفاتيح (‏:focus-visible في المنبع) (مراجعةُ التجربة).
    if (hover && hover.outline === "none") ok(`${tag}${what}: المرورُ بالفأرة بلا حافّة`, hover.outline);
    else bad(`${tag}${what}: المرورُ بالفأرة بلا حافّة`, `${hover?.outline} — الحافّةُ تظهر للفأرة أيضًا`);
    // الحافّةُ مرسومةٌ (نمطٌ لا ‏none)، وعرضُها ‏1px، **ولونُها لونُ menu.selectionBorder** (مراجعتا الشيفرة والاختبارات: كان أيُّ لونٍ يمرّ).
    // العرضُ ‎1px‎ مقرَّبًا إلى بكسلات الجهاز بالأرضيّة كما يفعل Chromium: ‎0.8‎ عند ‎125%‎، و‎0.667‎ عند ‎150%‎ (مراجعةُ الشيفرة).
    const e = edge || {}, wantW = Math.max(1, Math.floor(m.dpr)) / m.dpr;
    if (e.style === "solid" && Math.abs(e.width - wantW) <= 0.02 && e.color === m.edgeRef) ok(`${tag}${what}: حافّةُ البند المحدَّد بلوحة المفاتيح`, `${e.style} ${e.width}px ${e.color}`);
    else bad(`${tag}${what}: حافّةُ البند المحدَّد بلوحة المفاتيح`, `${JSON.stringify(edge)} لا solid ${wantW.toFixed(3)}px ${m.edgeRef} — بلا menu.selectionBorder يُعرف البندُ بصبغةٍ ‎1.6:1‎ وحدها`);
    // شفافيّةُ الاختصار: ‏0.7 (المنبع) في الداكنة، و‏0.85 في الفاتحة (مراجعةُ التجربة، قرارُ المالك).
    if (m.kb === null) bad(`${tag}${what}: شفافيّةُ الاختصار ${kbOpacity}`, "لا اختصارَ في القائمة يُقاس");
    else if (Math.abs(m.kb - kbOpacity) <= 0.01) ok(`${tag}${what}: شفافيّةُ الاختصار ${kbOpacity}`, String(m.kb));
    else bad(`${tag}${what}: شفافيّةُ الاختصار ${kbOpacity}`, `${m.kb} — متغيّرُ الشفافيّة لا يبلغها أو الرقعةُ غائبة`);
  }
  if (b === null) {
    if (!/blur\(/.test(m.blur)) ok(`${tag}${what}: بلا زجاج (التباينُ العالي)`, m.blur);
    else bad(`${tag}${what}: بلا زجاج (التباينُ العالي)`, m.blur);
  } else if (m.blur.includes(`blur(${b})`)) ok(`${tag}${what}: تمويه ${b}`, m.blur);
  else bad(`${tag}${what}: تمويه ${b}`, m.blur);
}

// النافذةُ القصيرة: قائمةُ «ملف» كلُّها في النافذة بلا تمرير **وبهامشِ بندٍ** (مراجعةُ الاختبارات؛ ومراجعة التجربة: كان «خروج» يختفي) —
// بحسب ‏MENU_TIERS؛ والنافذةُ المكبَّرة على شاشة ‎1366×768‎ يقتطع منها شريطُ المهامّ (مراجعةُ الشيفرة).
// والحدُّ هو ‏maxHeight الذي يضعه المنبعُ على ‏.monaco-menu — لا ارتفاعُ إطار التمرير، الذي يساوي القائمةَ متى اتّسعت فلا هامشَ يُرى.
async function checkShortWindow(cdp, height, tag = "", glass = true) {
  const what = `${tag}قائمةُ «ملف» في نافذةٍ ‎${height}px‎`;
  // الارتفاعاتُ هنا من مضاعفات ‎4‎: بتحجيم ‎125%‎ تأتي بخطواتِ ‎0.8px‎ فلا تُبلَغ ‎841‎ ولا ‎795‎ بعينها (قِيس: ‎842‎ و‎795.2‎) —
  // ويفحص ما بعده أنّها بُلغت. وحدودُ الدرجات متّصلة، فالارتفاعُ الكسريُّ عند المستخدم يقع في درجةٍ تتّسع له.
  await cdp.cmd("Emulation.setDeviceMetricsOverride", { width: 1366, height, deviceScaleFactor: 0, mobile: false });
  try {
    await sleep(800);
    const at = await cdp.evaluate(`(() => { const r = document.querySelector(".menubar .menubar-menu-button")?.getBoundingClientRect(); return r ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : null; })()`);
    if (!at) { bad(what, "لا زرَّ «ملف»"); return; }
    await cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: at.x, y: at.y });
    for (const type of ["mousePressed", "mouseReleased"]) await cdp.cmd("Input.dispatchMouseEvent", { type, x: at.x, y: at.y, button: "left", clickCount: 1 });
    let r = null;
    for (let i = 0; i < 20 && !r; i++) {
      r = await cdp.evaluate(`(() => { const h = document.querySelector(".menubar-menu-items-holder.monaco-menu-container"); const a = h?.querySelector(".actions-container");
        const menu = h?.querySelector(".monaco-menu"); const bar = h?.querySelector(".monaco-action-bar"); const i = h?.querySelector(".action-menu-item");
        const cap = menu && parseFloat(menu.style.maxHeight);
        return a && bar && i && cap ? { vh: innerHeight, h: parseFloat(getComputedStyle(i).height), content: bar.scrollHeight, visible: cap } : null; })()`);
      if (!r) await sleep(250);
    }
    await key(cdp, 27, "Escape", 0); await sleep(300);
    if (!r) { bad(what, "لم تظهر"); return; }
    // سمةٌ أخرى: البندُ على المنبع (‎24px‎) — قاعدةُ النافذة القصيرة خلفَ البوّابة (مراجعةُ الاختبارات). ولا شرطَ عليها في التمرير.
    // المحاكاةُ بلغت الارتفاعَ المطلوب — وإلّا قِيس غيرُه وقد يعطي القيمةَ نفسَها (مراجعةُ الشيفرة).
    if (Math.abs(r.vh - height) > 0.5) { bad(what, `النافذةُ ${r.vh}px لا ${height}px — لم تبلغها المحاكاة`); return; }
    const want = glass ? glassItemH(height) : 24;
    if (Math.abs(r.h - want) <= 0.5) ok(`${what}: ارتفاعُ البند ${want}px`, `${r.h}px (النافذة ${r.vh}px)`);
    else bad(`${what}: ارتفاعُ البند ${want}px`, `${r.h}px — ${glass ? "قاعدةُ ‏max-height غائبة" : "قاعدةُ النافذة القصيرة تبلغ ما خارج سمتَي محراب"}`);
    // كلُّها ظاهرةٌ **وبهامشِ بندٍ**: بندٌ شرطيٌّ في «ملف» (مشاركة، إغلاقُ مساحة العمل) لا يُسقط «خروج» (مراجعةُ الاختبارات).
    if (glass) {
      if (r.content + r.h <= r.visible) ok(`${what}: كلُّها ظاهرةٌ بلا تمرير وبهامشِ بند`, `${r.content} + ${r.h} ≤ ${r.visible}`);
      else bad(`${what}: كلُّها ظاهرةٌ بلا تمرير وبهامشِ بند`, `${r.content} + ${r.h} > ${r.visible} (حدُّ القائمة) — بندٌ زائدٌ يُخفي آخرَ البنود`);
    }
  } finally {
    await cdp.cmd("Emulation.clearDeviceMetricsOverride"); await sleep(600);
  }
}

// يبدّل الإعدادات (السمةَ أو الكثافة) بكتابة الملفّ (المحرّرُ يراقبه) وينتظر الشرطَ على القشرة ثمّ استقرارَ الرسم.
// والشرطُ يجب أن **يثبت** ثانيةً لا أن يلمع لحظة، ويُعاد الكتابةُ مرّةً إن لم يتحقّق: سمةٌ من إضافةٍ لم يعرفها سجلُّ السمات
// بعد (بُعيد الإقلاع) لا تُطبَّق، فتبقى السمةُ القديمةُ أو حالٌ مختلطة (قِيس: فشلٌ متقطّعٌ في إقلاع Dark Modern).
// ٩. شريطُ العنوان وشريطُ الحالة حبّتان (القسم 4، ‏build/patch_titlebar_card.py · م-٣٩): مع سمة محراب خارج المضغوطة الشريطُ
//    ‏`2 × فجوة + الحبّة` والحبّةُ بحوافّ البطاقات — الفجوةُ فوقها وتحتها، والهامشُ الخارجيّ يمينًا، وتنتهي قبل أزرار النافذة
//    بفجوة؛ ومركزُ الأوامر في وسطها؛ والبطاقاتُ تبدأ عند حافّة الشريط؛ وقائمةُ «ملف» فوق البطاقات (الحاويةُ غيرُ معزولة).
//    ومع غيرها (وفي المضغوطة) ارتفاعُ المنبع بلا حبّة. وحبّةُ شريط الحالة بحوافّ البطاقات أفقيًّا، بارتفاع حبّة العنوان،
//    وتحتها فجوةُ البطاقات إلى حافّة النافذة. والصنفان اللذان تضعهما الشيفرة. ومحتوى الشريط داخل الحبّة لا على طرفها
//    المقوَّس. ويُقاس بتكبيرٍ ‎±1‎ (الوحدةُ: ‎1‎ إلّا في «مضادّة التكبير» — بالتصغير يمنع المنبعُ تكبيرَ الشريط فيبقى ‎48px‎
//    فعليًّا وارتفاعُه في الصفحة ‎48 ÷ التكبير‎، والفجواتُ كالبطاقات)، وفي الشاشة الكاملة (لا حجزَ لأزرارٍ مخفيّة).
const TITLEBAR_CARD_PX = Number(/^CARD_PX\s*=\s*(\d+)\s*$/m.exec(readFileSync(join(ROOT, "build", "patch_titlebar_card.py"), "utf8"))?.[1]);
const UPSTREAM_TITLEBAR_PX = 35; // ‏DEFAULT_CUSTOM_TITLEBAR_HEIGHT (window.ts)

async function checkTitlebar(cdp, tag, mihrab, glass = true) {
  const m = await cdp.evaluate(`(() => {
    const r = e => { if (!e) return null; const b = e.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom }; };
    const tb = document.querySelector(".part.titlebar"), tc = tb && tb.querySelector(":scope > .titlebar-container");
    if (!tc) return null;
    // «مضادّةُ التكبير» (‏zoom: 1/التكبير على الحاوية): مستطيلاتُ ما داخلها وأطوالُها المحسوبة بإحداثيّاتها هي (قِيس: الحاويةُ
    // ‎1444‎ عرضًا في صفحةٍ ‎1733‎ بتصغيرٍ واحد) — فتُقسَم على التكبير لتصير بإحداثيّات الصفحة كسائر المنضدة.
    const zf = parseFloat(getComputedStyle(tc).getPropertyValue("--zoom-factor")) || 1, k = tc.classList.contains("counter-zoom") ? zf : 1;
    const ri = e => { const x = r(e); return x && { l: x.l / k, t: x.t / k, r: x.r / k, b: x.b / k }; };
    const ci = r(tc), cs = getComputedStyle(tc, "::before"), px = v => parseFloat(v);
    const pill = cs.content === "none" || cs.content === "normal" ? null
      : { l: (ci.l + px(cs.left)) / k, t: (ci.t + px(cs.top)) / k, r: (ci.r - px(cs.right)) / k, b: (ci.b - px(cs.bottom)) / k, radius: cs.borderTopLeftRadius,
          radiusPx: px(cs.borderTopLeftRadius) / k };
    const cards = [...document.querySelectorAll(".part:is(.sidebar, .editor, .activitybar, .auxiliarybar)")].filter(p => p.offsetParent).map(r);
    const wb = r(document.querySelector(".monaco-workbench"));
    const sb = document.querySelector(".part.statusbar"), sbs = sb && getComputedStyle(sb);
    const sbPad = sb && { l: r(sb).l + px(sbs.borderLeftWidth), r: r(sb).r - px(sbs.borderRightWidth), clip: sbs.backgroundClip,
      t: r(sb).t + px(sbs.borderTopWidth), b: r(sb).b - px(sbs.borderBottomWidth), h: r(sb).b - r(sb).t, w: r(sb).r - r(sb).l,
      // نصفُ القطر الخارجيّ لكلّ زاوية (أفقيّ، رأسيّ) وعرضُ الحدود — ليُحسب ما يُرسم فعلًا داخل الحدّ (مراجعةُ الاختبارات).
      radii: ["TopLeft", "TopRight", "BottomRight", "BottomLeft"].map(c => { const v = sbs["border" + c + "Radius"].split(" ").map(px); return [v[0], v[1] ?? v[0]]; }),
      bw: [sbs.borderTopWidth, sbs.borderRightWidth, sbs.borderBottomWidth, sbs.borderLeftWidth].map(px), shadow: sbs.boxShadow,
      // البنودُ المرئيّةُ نفسُها: الحاويةُ ممدودةٌ بارتفاعٍ ثابت فلا يُزيحها هامشٌ على بندٍ (مراجعةُ الاختبارات).
      items: [...sb.querySelectorAll(":scope > .items-container > .statusbar-item")].filter(e => e.getBoundingClientRect().height > 0 && e.offsetParent).map(r),
      bc: [sbs.borderLeftColor, sbs.borderRightColor, sbs.borderBottomColor],
      cls: sb.classList.contains("mihrab-statusbar-card") };
    const wco = navigator.windowControlsOverlay;
    // ما يُرى من محتوى الشريط (أيقونةُ التطبيق، وشريطُ القوائم، وشريطُ الأدوات) — يجب أن يقع داخل الحبّة.
    const content = [".window-appicon", ".menubar", ".titlebar-right > .action-toolbar-container"]
      .map(q => [q, tb.querySelector(q)]).filter(([, e]) => e && e.getBoundingClientRect().width > 0).map(([q, e]) => ({ q, ...ri(e) }));
    return { bar: r(tb), pill, cc: ri(document.querySelector(".part.titlebar .command-center .action-item.command-center-center")),
      ccRadius: (() => { const e = document.querySelector(".part.titlebar .command-center .action-item.command-center-center"); return e ? px(getComputedStyle(e).borderTopLeftRadius) : null; })(),
      cls: tb.classList.contains("mihrab-titlebar-card"), counterZoom: tc.classList.contains("counter-zoom"),
      fullscreen: document.querySelector(".monaco-workbench").classList.contains("fullscreen"), content, vh: innerHeight,
      controls: ri(document.querySelector(".part.titlebar .window-controls-container")),
      // ‏٧أ: الأزرارُ المرسومة (الافتراضُ على ويندوز ولينكس) — حبّتُها وأزرارُها، ومَن تحت زاوية الشاشة في المكبَّرة (القاعدة 47).
      // حالُ المكبَّرة من زرّ هذه النافذة (‏.codicon-chrome-restore) يُبدَّل لحظةً ويعود — تكبيرُ النافذة حقًّا يغيّر حجمَها تحت
      // القياس (وتكبيرُها الحقيقيّ يُسأل عنه نظامُ التشغيل في قسم النافذة). والزرُّ يُلغى عنه تكبيرُ الصفحة خارج «مضادّة التكبير»
      // فمستطيلُه بإحداثيّاته هو (قِيس: ‎36×24‎ بتكبيرٍ ‎+1‎) — فيُضرب في ‏zoom المحسوب ليصير بإحداثيّات الصفحة، وحجمُه من ‏offset.
      drawn: (() => {
        const wc = tb.querySelector(".window-controls-container"), icons = wc ? [...wc.querySelectorAll(":scope > .window-icon")] : [];
        if (!icons.length) return null;
        const b = getComputedStyle(wc, "::before"), mx = wc.querySelector(".window-max-restore");
        if (!mx) return { missingMax: true };
        const hit = (x, y) => { const e = document.elementFromPoint(x, y); return e ? (e.closest(".window-icon")?.classList.contains("window-close") ? "close" : e.className.toString().split(" ")[0]) : null; };
        const was = mx.classList.contains("codicon-chrome-restore"), at = {};
        mx.classList.remove("codicon-chrome-restore"); at.normal = hit(0.5, 0.5);
        mx.classList.add("codicon-chrome-restore"); at.max = hit(0.5, 0.5); at.maxSide = hit(0.5, tb.getBoundingClientRect().height / 2);
        if (!was) mx.classList.remove("codicon-chrome-restore");
        const page = e => { const x = ri(e), z = parseFloat(getComputedStyle(e).zoom) || 1; return { l: x.l * z, t: x.t * z, r: x.r * z, b: x.b * z }; };
        return { pill: ri(wc), glass: b.content !== "none" && b.backdropFilter !== "none", radius: parseFloat(b.borderTopLeftRadius) / k,
          icons: icons.map(e => ({ close: e.classList.contains("window-close"), w: e.offsetWidth, h: e.offsetHeight, ...page(e) })), at };
      })(),
      cardsTop: cards.length ? Math.min(...cards.map(x => x.t)) : null,
      cardsL: cards.length ? Math.min(...cards.map(x => x.l)) : null, cardsR: cards.length ? Math.max(...cards.map(x => x.r)) : null,
      wb, sbPad, wco: wco && wco.visible ? wco.getTitlebarAreaRect().height : null, zoom: zf };
  })()`);
  if (!m) { bad(`${tag}شريطُ العنوان`, "لا شريطَ عنوانٍ مخصَّص"); return; }
  const h = m.bar.b - m.bar.t, near = (a, b, tol = 0.75) => Math.abs(a - b) <= tol;
  // «مضادّةُ التكبير» حقًّا حيث يُنتظر (التصغير وحده): بغيابها يمرّ الفحصُ ولا يمسّ فرعَها (مراجعةُ الاختبارات).
  if (m.zoom !== 1) {
    if (m.counterZoom === m.zoom < 1) ok(`${tag}«مضادّةُ التكبير» ${m.counterZoom ? "على" : "ليست على"} الحاوية`, `التكبير ${m.zoom.toFixed(2)}`);
    else bad(`${tag}«مضادّةُ التكبير» ${m.zoom < 1 ? "على" : "ليست على"} الحاوية`, `${m.counterZoom} بتكبيرٍ ${m.zoom.toFixed(2)}`);
  }
  // «مضادّةُ التكبير» (التصغير): الشريطُ بحجمه الفعليّ، فارتفاعُه في الصفحة مقسومٌ على التكبير (‏minimumHeight في المنبع).
  const wantH = (mihrab ? 2 * GAP_PX + TITLEBAR_CARD_PX : UPSTREAM_TITLEBAR_PX) / (m.counterZoom ? m.zoom : 1);
  if (near(h, wantH)) ok(`${tag}شريطُ العنوان ${wantH.toFixed(1)}px`, `${h.toFixed(1)}px`);
  else bad(`${tag}شريطُ العنوان ${wantH.toFixed(1)}px`, `${h.toFixed(1)}px — ${mihrab ? "الرقعةُ لم تُطِله أو لم تُبلَّغ الشبكة" : "الشريطُ الأطولُ يبلغ غيرَ سمتَي محراب أو لم يعد"}`);
  // الصنفان اللذان تتعلّق بهما الورقة: من الشيفرة، مع الارتفاع نفسِه.
  for (const [what, got] of [["شريطُ العنوان", m.cls], ["شريطُ الحالة", m.sbPad && m.sbPad.cls]]) {
    if (got === mihrab) ok(`${tag}صنفُ حبّة ${what} ${mihrab ? "موضوع" : "غائب"}`);
    else bad(`${tag}صنفُ حبّة ${what} ${mihrab ? "موضوع" : "غائب"}`, `${got} — الشيفرةُ لا تضعه مع الارتفاع (الورقةُ تتعلّق به)`);
  }
  if (m.cardsTop !== null) {
    if (near(m.cardsTop, m.bar.b)) ok(`${tag}البطاقاتُ تبدأ عند حافّة الشريط`, `${m.cardsTop.toFixed(1)} = ${m.bar.b.toFixed(1)}`);
    else bad(`${tag}البطاقاتُ تبدأ عند حافّة الشريط`, `${m.cardsTop.toFixed(1)} ≠ ${m.bar.b.toFixed(1)} — الشبكةُ لم تُعِد التوزيع`);
  }
  // أزرارُ النافذة الأصليّة تتبع الارتفاع (العمليّةُ الرئيسيّة تطرح بكسلًا للإطار: ‏`height - 1`، ‏windowImpl.ts).
  // وعلى ويندوز بشريطٍ مخصَّص تُرسَم دائمًا (‏WCO) — غيابُها هنا فشلٌ لا تخطٍّ (مراجعةُ الاختبارات)، إلّا في الشاشة الكاملة.
  // ‏[WCO-01]: الافتراضُ أزرارٌ يرسمها المحرّر — لا طبقةُ النظام. فعلى ويندوز غيابُها فشل: عودةُ أزرار النظام افتراضًا كانت
  // تمرّ صامتةً لأنّ فحوصَ الحبّة مشروطةٌ بها (مراجعةُ الاختبارات).
  if (process.platform === "win32" && !m.fullscreen) {
    if (m.drawn && m.wco === null) ok(`${tag}أزرارُ النافذة يرسمها المحرّر (الافتراض)`);
    else bad(`${tag}أزرارُ النافذة يرسمها المحرّر (الافتراض)`, m.drawn ? "وطبقةُ النظام مرئيّةٌ أيضًا — زوجان من الأزرار" : "لا أزرارَ مرسومة — عاد افتراضُ أزرار النظام");
  }
  if (m.wco !== null) {
    // ‏getTitlebarAreaRect بنقاط الصفحة المكبَّرة (قِيس: ‎48‎ بتكبيرٍ واحدٍ لأزرارٍ ‎57px‎ فعليًّا) — فتُقارَن بالبكسلات الفعليّة.
    const want = Math.round(wantH * m.zoom) - 1, got = m.wco * m.zoom;
    if (near(got, want, 1)) ok(`${tag}أزرارُ النافذة بارتفاع الشريط`, `${got.toFixed(1)}px فعليًّا`);
    else bad(`${tag}أزرارُ النافذة بارتفاع الشريط`, `${got.toFixed(1)}px فعليًّا لا ${want} — طبقةُ الأزرار لم تتبع الشريط`);
  }
  if (!mihrab) {
    if (!m.pill) ok(`${tag}لا حبّةَ في شريط العنوان`);
    else bad(`${tag}لا حبّةَ في شريط العنوان`, "الطبقةُ مرسومةٌ خارج سمتَي محراب أو في المضغوطة");
    if (m.sbPad && m.sbPad.clip !== "padding-box") ok(`${tag}لا حبّةَ لشريط الحالة`);
    else if (m.sbPad) bad(`${tag}لا حبّةَ لشريط الحالة`, "خلفيّتُه مقصوصةٌ خارج سمتَي محراب أو في المضغوطة");
    return;
  }
  if (!glass) {
    // بلا زجاج: الارتفاعُ من الشيفرة باقٍ (‎48‎)، وطبقةُ الحبّة زجاجٌ فهي خلف بوّابته (حدٌّ موثَّق) — والحالةُ حبّةٌ أدناه.
    if (!m.pill) ok(`${tag}بلا زجاج: لا طبقةَ حبّةٍ في شريط العنوان`);
    else bad(`${tag}بلا زجاج: لا طبقةَ حبّةٍ في شريط العنوان`, "الطبقةُ مرسومةٌ خارج بوّابة الزجاج");
  } else if (!m.pill) { bad(`${tag}حبّةُ شريط العنوان`, "غيرُ مرسومة"); return; } else {
  const p = m.pill, ctrlR = m.controls && m.controls.r > m.controls.l ? m.controls.r : m.wb.l;
  for (const [what, got, want] of [
    ["الفجوةُ فوقها", p.t - m.bar.t, GAP_PX],
    ["الفجوةُ تحتها إلى البطاقات", (m.cardsTop ?? m.bar.b) - p.b, GAP_PX],
    ["ارتفاعُها", p.b - p.t, wantH - 2 * GAP_PX],
    ["الهامشُ الخارجيّ يمينًا كالبطاقات", m.wb.r - p.r, m.wb.r - m.cardsR],
    ["تنتهي قبل أزرار النافذة بفجوة", p.l - ctrlR, GAP_PX],
  ]) {
    if (near(got, want)) ok(`${tag}حبّةُ شريط العنوان: ${what}`, `${got.toFixed(1)}px`);
    else bad(`${tag}حبّةُ شريط العنوان: ${what}`, `${got.toFixed(1)}px لا ${want.toFixed(1)}`);
  }
  // كبسولةٌ: نصفُ قطرها نصفُ ارتفاعها على الأقلّ (مراجعةُ الاختبارات: كانت تُقرأ ولا تُفحص).
  if (p.radiusPx >= (p.b - p.t) / 2) ok(`${tag}حبّةُ شريط العنوان كبسولة`, p.radius);
  else bad(`${tag}حبّةُ شريط العنوان كبسولة`, `نصفُ القطر ${p.radius} دون نصف الارتفاع`);
  // المحتوى داخل الحبّة بعيدًا عن طرفيها المقوَّسين (مراجعةُ الشيفرة: أيقونةُ التطبيق كانت على الطرف).
  for (const c of m.content) {
    const inL = c.l - p.l, inR = p.r - c.r;
    if (inL >= 4 - 0.75 && inR >= 4 - 0.75) ok(`${tag}${c.q} داخل الحبّة`, `${inL.toFixed(1)} / ${inR.toFixed(1)}px`);
    else bad(`${tag}${c.q} داخل الحبّة`, `يبعد ${inL.toFixed(1)}px عن طرفها الأيسر و${inR.toFixed(1)}px عن الأيمن — على الطرف المقوَّس أو خارجه`);
  }
  // شريطُ أدوات التخطيط عند طرف الحبّة الأيسر (بعد أزرار النافذة بهامشها، أو بحشوتها في الشاشة الكاملة) — كانت الهوامشُ
  // التلقائيّة الفيزيائيّة تدفعه نحو المركز فيبقى طرفُ الحبّة زجاجًا فارغًا ‎145px‎ (مراجعةُ التجربة؛ القاعدتان 42 و43).
  const tbar = m.content.find(c => c.q.includes("action-toolbar-container"));
  if (tbar) {
    if (near(tbar.l - p.l, 6, 1)) ok(`${tag}شريطُ الأدوات عند طرف الحبّة`, `${(tbar.l - p.l).toFixed(1)}px`);
    else bad(`${tag}شريطُ الأدوات عند طرف الحبّة`, `يبعد ${(tbar.l - p.l).toFixed(1)}px لا ‎6‎ — فراغٌ في طرف الحبّة أو خارجها`);
  } else bad(`${tag}شريطُ الأدوات عند طرف الحبّة`, "غائب");
  if (m.cc) {
    const mid = (m.cc.t + m.cc.b) / 2, pmid = (p.t + p.b) / 2;
    if (near(mid, pmid, 0.5)) ok(`${tag}مركزُ الأوامر في وسط الحبّة`, `${mid.toFixed(1)} / ${pmid.toFixed(1)}`);
    else bad(`${tag}مركزُ الأوامر في وسط الحبّة`, `${mid.toFixed(1)} لا ${pmid.toFixed(1)}`);
    if (m.ccRadius >= (m.cc.b - m.cc.t) / 2 - 0.5) ok(`${tag}مركزُ الأوامر كبسولة`, `${m.ccRadius}px`);
    else bad(`${tag}مركزُ الأوامر كبسولة`, `نصفُ القطر ${m.ccRadius}px`);
  } else bad(`${tag}مركزُ الأوامر`, "غائب");
  // ‏٧أ: الأزرارُ المرسومة حبّةٌ ثانية بحوافّ الأولى: فوقها وتحتها مثلُها، وعن حافّة النافذة الهامشُ الخارجيّ كالبطاقات،
  // وعرضُها ‎112px‎ فعليًّا (أزرارٌ ‎36×24‎ لا يكبُرها تكبيرُ الصفحة وحشوةٌ ‎2px‎)، والإغلاقُ أقربُها إلى الحافّة؛ وفي المكبَّرة
  // زاويةُ الشاشة له (القاعدة 47) وفي العائمة لا.
  if (m.drawn && m.drawn.missingMax) bad(`${tag}زرُّ التكبير بين الأزرار المرسومة`, "غائب — لا تُعرف حالُ المكبَّرة");
  else if (m.drawn && !m.fullscreen) {
    const d = m.drawn, q = d.pill, z = m.zoom;
    for (const [what, got, want] of [
      ["فوقها كالحبّة", q.t, p.t], ["تحتها كالحبّة", q.b, p.b],
      ["الهامشُ الخارجيّ عن حافّة النافذة كالبطاقات", q.l - m.wb.l, m.wb.r - m.cardsR],
      ["عرضُها ‎112px‎ فعليًّا", (q.r - q.l) * z, 112],
    ]) {
      if (near(got, want)) ok(`${tag}حبّةُ الأزرار المرسومة: ${what}`, `${got.toFixed(1)}px`);
      else bad(`${tag}حبّةُ الأزرار المرسومة: ${what}`, `${got.toFixed(1)}px لا ${want.toFixed(1)}`);
    }
    if (d.glass && d.radius >= (q.b - q.t) / 2 - 0.5) ok(`${tag}حبّةُ الأزرار المرسومة كبسولةٌ زجاجيّة`, `${d.radius.toFixed(1)}px`);
    else bad(`${tag}حبّةُ الأزرار المرسومة كبسولةٌ زجاجيّة`, `زجاج ${d.glass}، نصفُ القطر ${d.radius}`);
    const sz = d.icons.map(i => `${i.w}×${i.h}`);
    if (d.icons.length === 3 && d.icons.every(i => i.w === 36 && i.h === 24 && near((i.t + i.b) / 2, (q.t + q.b) / 2, 0.75)))
      ok(`${tag}الأزرارُ الثلاثة كبسولاتٌ ‎36×24‎ في وسط حبّتها`, sz.join(" "));
    else bad(`${tag}الأزرارُ الثلاثة كبسولاتٌ ‎36×24‎ في وسط حبّتها`, sz.join(" "));
    const close = d.icons.find(i => i.close), edge = Math.min(...d.icons.map(i => i.l));
    if (close && near(close.l, edge, 0.5)) ok(`${tag}الإغلاقُ أقربُ الأزرار إلى حافّة النافذة`);
    else bad(`${tag}الإغلاقُ أقربُ الأزرار إلى حافّة النافذة`, `${close && close.l.toFixed(1)} لا ${edge.toFixed(1)}`);
    if (d.at.max === "close" && d.at.maxSide === "close" && d.at.normal !== "close")
      ok(`${tag}زاويةُ الشاشة للإغلاق في المكبَّرة وحدها`, `مكبَّرة: ${d.at.max}/${d.at.maxSide} · عائمة: ${d.at.normal}`);
    else bad(`${tag}زاويةُ الشاشة للإغلاق في المكبَّرة وحدها`, `مكبَّرة: ${d.at.max}/${d.at.maxSide} · عائمة: ${d.at.normal}`);
  }
  }
  // وحبّةُ شريط الحالة: ما يُرسَم منها (داخل الحدّ الشفّاف) بحوافّ البطاقات، بارتفاع حبّة العنوان، كبسولةٌ، وتحتها فجوةُ
  // البطاقات إلى حافّة النافذة (مراجعةُ التجربة: كانت ‎1px‎).
  if (m.sbPad) {
    if (m.sbPad.clip === "padding-box" && near(m.sbPad.l, m.cardsL) && near(m.sbPad.r, m.cardsR))
      ok(`${tag}حبّةُ شريط الحالة بحوافّ البطاقات`, `${m.sbPad.l.toFixed(1)}–${m.sbPad.r.toFixed(1)}`);
    else bad(`${tag}حبّةُ شريط الحالة بحوافّ البطاقات`, `${m.sbPad.l.toFixed(1)}–${m.sbPad.r.toFixed(1)} (${m.sbPad.clip}) لا ${m.cardsL.toFixed(1)}–${m.cardsR.toFixed(1)}`);
    for (const [what, got, want] of [
      ["ارتفاعُها كحبّة العنوان", m.sbPad.b - m.sbPad.t, TITLEBAR_CARD_PX],
      ["الفجوةُ تحتها إلى حافّة النافذة", m.vh - m.sbPad.b, GAP_PX],
    ]) {
      if (near(got, want)) ok(`${tag}حبّةُ شريط الحالة: ${what}`, `${got.toFixed(1)}px`);
      else bad(`${tag}حبّةُ شريط الحالة: ${what}`, `${got.toFixed(1)}px لا ${want}`);
    }
    // كبسولةٌ **كما تُرسم**: الخلفيّةُ مقصوصةٌ إلى حافّة الحشوة، ونصفُ قطرها لكلّ محور الخارجيُّ (بعد تقييد المتصفّح حين يزيد
    // المجموعُ على الضلع) ناقصًا الحدّ — فقراءةُ ‏999px وحدها كانت تمرّ وزواياها ‎9×19‎ أعلى و‎9×9‎ أسفل (مراجعةُ الاختبارات).
    const S = m.sbPad, [tl, tr, br, bl] = S.radii, [bt, brw, bb, blw] = S.bw;
    const f = Math.min(1, S.w / (tl[0] + tr[0]), S.w / (bl[0] + br[0]), S.h / (tl[1] + bl[1]), S.h / (tr[1] + br[1]));
    const inner = [[tl, blw, bt], [tr, brw, bt], [br, brw, bb], [bl, blw, bb]].map(([c, x, y]) => [Math.max(0, c[0] * f - x), Math.max(0, c[1] * f - y)]);
    const half = (S.b - S.t) / 2;
    if (inner.every(([x, y]) => near(x, half, 0.5) && near(y, half, 0.5)))
      ok(`${tag}حبّةُ شريط الحالة كبسولةٌ متماثلة`, `${inner.map(([x, y]) => `${x.toFixed(1)}×${y.toFixed(1)}`).join(" ")}`);
    else bad(`${tag}حبّةُ شريط الحالة كبسولةٌ متماثلة`, `زواياها المرسومة ${inner.map(([x, y]) => `${x.toFixed(1)}×${y.toFixed(1)}`).join(" ")} لا ${half.toFixed(1)}`);
    // بلا ظلّ المنبع (قوسٌ بلون الحالة خارج الحبّة عند زاويتي النافذة — مراجعةُ التجربة).
    // والحدُّ شفّافٌ حقًّا (لونُ حدٍّ يرسم إطارًا ملوَّنًا ‎10px‎ حول الحبّة — مراجعةُ الاختبارات).
    if (S.bc.every(c => c === "rgba(0, 0, 0, 0)" || c === "transparent")) ok(`${tag}حدُّ حبّة الحالة شفّاف`);
    else bad(`${tag}حدُّ حبّة الحالة شفّاف`, S.bc.join(" · "));
    if (S.shadow === "none") ok(`${tag}حبّةُ شريط الحالة بلا ظلّ المنبع`);
    else bad(`${tag}حبّةُ شريط الحالة بلا ظلّ المنبع`, S.shadow);
    // البنودُ في وسطها (حشوةٌ زائدةٌ من جهةٍ تُزيحها ولا يراها غيرُ هذا — مراجعةُ الاختبارات).
    const mid = (S.t + S.b) / 2;
    if (S.items.length && S.items.every(x => near((x.t + x.b) / 2, mid, 0.5))) ok(`${tag}بنودُ شريط الحالة في وسط الحبّة`, mid.toFixed(1));
    else bad(`${tag}بنودُ شريط الحالة في وسط الحبّة`, `${S.items.map(x => ((x.t + x.b) / 2).toFixed(1)).join(", ") || "لا بنود"} لا ${mid.toFixed(1)}`);
  } else bad(`${tag}شريطُ الحالة`, "غائب");
}

// ‏[HC-01] رقعةُ ‎037‎: إطارُ المرور المنقَّط على أزرار النافذة المرسومة — بلون ‏toolbar.hoverOutline في التباين العالي، ولا
// إطارَ في غيره (المتغيّرُ غيرُ معرَّفٍ فيبطل التصريح). المرورُ مفروضٌ بـ‏CSS.forcePseudoState: الزرُّ يُلغى عنه تكبيرُ الصفحة
// فإحداثيّاتُ الفأرة إليه تتعقّد، والقياسُ هنا لترتيب القواعد الفعليّ لا لحركة الفأرة. لا أزرارَ مرسومةً على macOS.
// والإزاحةُ سالبةٌ لا ‏-1px حرفيًّا: الأطوالُ تُقرَّب إلى بكسلٍ فعليّ (قِيس: ‏-0.8px بكثافة ‎1.25‎).
async function checkHoverOutline(cdp, tag, hc) {
  const what = `${tag}إطارُ المرور على أزرار النافذة ${hc ? "منقَّطٌ بلون حدّ التباين" : "غائب"}`;
  await cdp.cmd("DOM.enable"); await cdp.cmd("CSS.enable");
  const { root } = await cdp.cmd("DOM.getDocument", { depth: 0 });
  const { nodeId } = await cdp.cmd("DOM.querySelector", { nodeId: root.nodeId, selector: ".part.titlebar .window-controls-container > .window-icon.window-minimize" });
  if (!nodeId) { if (process.platform !== "darwin") bad(what, "لا زرَّ تصغيرٍ مرسوم"); return; }
  await cdp.cmd("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: ["hover"] });
  try {
    const m = await cdp.evaluate(`(() => {
      const e = document.querySelector(".part.titlebar .window-controls-container > .window-icon.window-minimize"), c = getComputedStyle(e);
      const probe = document.createElement("div"); probe.style.color = "var(--vscode-toolbar-hoverOutline)"; e.parentElement.append(probe);
      const want = getComputedStyle(probe).color; probe.remove();
      return { style: c.outlineStyle, color: c.outlineColor, offset: c.outlineOffset, want };
    })()`);
    const good = hc ? m.style === "dashed" && m.color === m.want && parseFloat(m.offset) < 0 : m.style === "none";
    if (good) ok(what, `${m.style} ${hc ? m.color : ""}`.trim());
    else bad(what, JSON.stringify(m));
  } finally {
    await cdp.cmd("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: [] });
  }
}

// الزرُّ تحت المؤشّر كاملٌ في النافذة غير النشطة (القسم ٧أ): المنبعُ يعتّم حاويةَ الشريط ‏0.6، وما دام المؤشّرُ على زرٍّ
// ينتقل التعتيمُ إلى ما فيها غيرَه. يُعلَّم الشريطُ ‏.inactive لحظةً ويعود (تبديلُ التركيز إلى نافذةٍ أخرى لا يُقاد من هنا)،
// والمرورُ مفروضٌ كما في فحص الإطار — على الإغلاق ثمّ على التصغير. ثلاثةُ قياسات:
//  ‏(١) التعتيمُ الفعليّ (حاصلُ ضرب ‏opacity إلى الجذر): الزرُّ ‏1، وكلُّ عنصرٍ مرئيٍّ بلا أبناء في الحاوية غيرُه بالمرور كما بلا
//      مرور — والمقارنةُ بالحالين لا بـ‏0.6: لبعض عناصر المنبع تعتيمٌ خاصّ (أيقونةُ البحث ‏0.8).
//  ‏(٢) تمويهُ طبقتي الزجاج مطفأٌ تلك اللحظة (الحاويةُ المعتَّمة جذرُ خلفيّة، فلو بقي لبدأ يموّه لحظةَ المرور).
//  ‏(٣) البكسل: الشريطُ خارج الزرّ بالمرور كما بلا مرور — متوسّطُ فرق الإضاءة، حدٌّ خشنٌ لما يغيب عن ‏(١): جزءٌ يسطع أو
//      يُرسَم من جديد. أمّا تغيّرُ لون الزجاج بالتمويه فصغيرٌ في متوسّط الإضاءة (قِيس هنا: ‎0.27‎ بلا إطفاء و‎0.16‎ به، ويتغيّر
//      بالتوهّج خلف الشريط) فيحرسه ‏(٢) بالقيمة لا هذا. والباقي بعد الإطفاء على الحروف وحدها (مراجعتا الشيفرة والتجربة).
const INACTIVE_SHIFT_MAX = 0.8;
async function checkInactiveButtons(cdp, tag) {
  await cdp.cmd("DOM.enable"); await cdp.cmd("CSS.enable");
  const measure = (sel) => `(() => {
    const eff = (e, pseudo) => { let o = pseudo ? parseFloat(getComputedStyle(e, pseudo).opacity) : 1;
      for (; e; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return Math.round(o * 100) / 100; };
    const tc = document.querySelector(".part.titlebar > .titlebar-container"), btn = document.querySelector(${JSON.stringify(sel)});
    const pill = btn.parentElement, other = pill.querySelector(${JSON.stringify(sel)}.includes("close") ? ".window-icon.window-minimize" : ".window-icon.window-close");
    const leaves = [...tc.querySelectorAll("*")].filter(e => !e.children.length && !btn.contains(e) && e.getClientRects().length
      && e.getBoundingClientRect().width > 0 && getComputedStyle(e).visibility !== "hidden");
    const r = btn.getBoundingClientRect(), t = tc.getBoundingClientRect();
    return { btn: eff(btn), bg: getComputedStyle(btn).backgroundColor, other: eff(other), card: eff(tc, "::before"), pill: eff(pill, "::before"),
      blur: [getComputedStyle(tc, "::before").backdropFilter, getComputedStyle(pill, "::before").backdropFilter],
      rect: [r.left - t.left, r.top - t.top, r.width, r.height], clip: { x: t.left, y: t.top, width: t.width, height: t.height },
      leaves: leaves.map(e => [(e.className.toString() || e.tagName).split(" ")[0], eff(e)]) };
  })()`;
  const shot = async (clip) => { await sleep(400); return pngLuma(Buffer.from((await cdp.cmd("Page.captureScreenshot", { format: "png", clip: { ...clip, scale: 1 } }, 20000)).data, "base64")); };
  const was = await cdp.evaluate(`(() => { const t = document.querySelector(".part.titlebar"), w = t.classList.contains("inactive"); t.classList.add("inactive"); return w; })()`);
  try {
    for (const [name, sel, red] of [["الإغلاق", ".part.titlebar .window-controls-container > .window-icon.window-close", true],
                                    ["التصغير", ".part.titlebar .window-controls-container > .window-icon.window-minimize", false]]) {
      const what = `${tag}${name} تحت المؤشّر كاملٌ في النافذة غير النشطة، وما سواه كما كان`;
      const { root } = await cdp.cmd("DOM.getDocument", { depth: 0 });
      const { nodeId } = await cdp.cmd("DOM.querySelector", { nodeId: root.nodeId, selector: sel });
      if (!nodeId) { if (process.platform !== "darwin") bad(what, `لا زرَّ ${name} مرسوم`); continue; }
      const idle = await cdp.evaluate(measure(sel)), idleShot = await shot(idle.clip);
      await cdp.cmd("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: ["hover"] });
      let m, hoverShot;
      try { m = await cdp.evaluate(measure(sel)); hoverShot = await shot(idle.clip); }
      finally { await cdp.cmd("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: [] }); }
      const off = m.leaves.map((x, i) => [...x, idle.leaves[i]?.[1]]).filter(([, a, b]) => a !== b).slice(0, 4);
      // الإضاءةُ خارج الزرّ (بهامش ‎3px‎ لحافّته المنعَّمة)، بمقياس اللقطة (بكسلاتُ الجهاز لا CSS).
      const k = idleShot.w / idle.clip.width, [bx, by, bw, bh] = m.rect.map(v => v * k), pad = 3 * k;
      let sum = 0, n = 0;
      for (let y = 0; y < idleShot.h; y++) for (let x = 0; x < idleShot.w; x++) {
        if (x >= bx - pad && x <= bx + bw + pad && y >= by - pad && y <= by + bh + pad) continue;
        sum += Math.abs(idleShot.luma[y * idleShot.w + x] - hoverShot.luma[y * idleShot.w + x]); n++;
      }
      const shift = n ? sum / n : Infinity;
      const good = idle.btn === 0.6 && [idle.other, idle.card, idle.pill, m.other, m.card, m.pill].every(x => x === 0.6)
        && m.btn === 1 && (!red || m.bg === "rgb(196, 43, 28)") && m.blur.every(b => b === "none") && idle.blur.every(b => b !== "none")
        && m.leaves.length > 0 && m.leaves.length === idle.leaves.length && !off.length && shift <= INACTIVE_SHIFT_MAX;
      if (good) ok(what, `${m.leaves.length} عنصرًا بتعتيمه، وفرقُ الإضاءة خارجه ${shift.toFixed(2)}`);
      else bad(what, JSON.stringify({ idle: { btn: idle.btn, other: idle.other, card: idle.card, pill: idle.pill, blur: idle.blur },
        hover: { btn: m.btn, bg: m.bg, other: m.other, card: m.card, pill: m.pill, blur: m.blur, leaves: m.leaves.length },
        off, shift: +shift.toFixed(2), max: INACTIVE_SHIFT_MAX }));
    }
  } finally {
    if (!was) await cdp.evaluate(`document.querySelector(".part.titlebar").classList.remove("inactive")`);
  }
}

// زجاجُ الإشعارات بلون (مراجعتا الشيفرة والاختبارات): المنبعُ يُصفّر لونَ الإشعارات على العنصر، فمتغيّرُ زجاجها يُحسم على
// القشرة — وإلّا رُسم الإشعارُ تمويهًا بلا لون. يُفتح مركزُ الإشعارات وتُقرأ شفافيّةُ طبقته.
const near2 = (a, b, tol = 0.75) => Math.abs(a - b) <= tol;
async function checkNotificationsGlass(cdp, tag) {
  // محاولتان: بعد قائمة «ملف» قد يبتلع ما بقي من تركيزها أوّلَ أمرٍ من لوحة الأوامر (قِيس: فشلٌ في جولةٍ من اثنتين).
  const isShown = `(() => { const c = document.querySelector(".notifications-center"); return !!c && c.classList.contains("visible"); })()`;
  let shown = false;
  for (let attempt = 0; attempt < 2 && !shown; attempt++) {
    if (attempt) { console.log(`  ↻ ${tag}مركزُ الإشعارات: محاولةٌ ثانية`); await key(cdp, 27, "Escape", 0); await sleep(500); }
    await runCommand(cdp, "Notifications: Show Notifications");
    shown = await waitFor(cdp, isShown, 5000);
  }
  if (!shown) { bad(`${tag}زجاجُ مركز الإشعارات بلون`, "لم يُفتح مركزُ الإشعارات"); return; }
  await sleep(500);
  const a = await cdp.evaluate(`(() => { const c = document.querySelector(".notifications-center"), bg = getComputedStyle(c, "::before").backgroundColor;
    const m = /rgba?\(([^)]*)\)/.exec(bg); if (!m) return { bg, alpha: bg === "transparent" ? 0 : null };
    const p = m[1].split(/[ ,/]+/).filter(Boolean); return { bg, alpha: p.length > 3 ? parseFloat(p[3]) : 1 }; })()`);
  if (a.alpha !== null && a.alpha >= 0.5) ok(`${tag}زجاجُ مركز الإشعارات بلون`, a.bg);
  else bad(`${tag}زجاجُ مركز الإشعارات بلون`, `${a.bg} — شفّافٌ: النصُّ فوق التمويه بلا لون`);
  // عنوانُ المركز يبدأ بقدر زاويته (‎14px‎، القاعدة 46): بحشوة المنبع الفيزيائيّة كان على ‎4–5px‎ يلامس الانحناء (مراجعةُ التجربة).
  const h = await cdp.evaluate(`(() => { const c = document.querySelector(".notifications-center"), t = c && c.querySelector(".notifications-center-header-title");
    if (!t) return null; const cr = c.getBoundingClientRect();
    const btn = [...c.querySelectorAll(".notifications-center-header-toolbar .action-item")].filter(x => x.offsetParent).map(x => x.getBoundingClientRect().left - cr.left);
    return { rtl: getComputedStyle(c).direction === "rtl", gap: cr.right - t.getBoundingClientRect().right, btn: btn.length ? Math.min(...btn) : null }; })()`);
  // ولا منقارَ فوق بند الحالة الذي فتح المركز: المركزُ فوق الحبّة بفجوة فيبقى نتوءًا معلَّقًا (مراجعةُ التجربة).
  const beak = await cdp.evaluate(`(() => { const b = [...document.querySelectorAll(".part.statusbar .statusbar-item.has-beak > .status-bar-item-beak-container")];
    return b.map(x => { const r = x.getBoundingClientRect(); return r.width * r.height; }); })()`);
  if (beak.length && beak.every(a => a === 0)) ok(`${tag}لا منقارَ فوق حبّة الحالة`, `${beak.length} بند`);
  else bad(`${tag}لا منقارَ فوق حبّة الحالة`, beak.length ? `مساحتُه ${beak.join("/")}` : "لا بندَ بمنقار والمركزُ مفتوح — تغيّر المنبع");
  // وأزرارُ الرأس بهوامش معكوسة: آخرُها يسارًا كان على ‎2.8px‎ تحت انحناء الزاوية (مراجعةُ الشيفرة) — ‎6.8‎ كالمنبع.
  if (h && h.rtl) {
    if (h.btn !== null && h.btn >= 6) ok(`${tag}أزرارُ رأس مركز الإشعارات بعيدةٌ عن الحافّة`, `${h.btn.toFixed(1)}px`);
    else bad(`${tag}أزرارُ رأس مركز الإشعارات بعيدةٌ عن الحافّة`, `${h.btn === null ? "لا أزرار" : h.btn.toFixed(1) + "px"} لا ‎≥6‎ — تحت انحناء الزاوية`);
  }
  if (!h) bad(`${tag}عنوانُ مركز الإشعارات بعيدٌ عن الحافّة`, "لا عنوان");
  else if (!h.rtl) ok(`${tag}عنوانُ مركز الإشعارات: واجهةٌ يساريّة — حشوةُ المنبع (حدٌّ موثَّق)`);
  else if (h.gap >= 13.5) ok(`${tag}عنوانُ مركز الإشعارات بعيدٌ عن الحافّة`, `${h.gap.toFixed(1)}px`);
  else bad(`${tag}عنوانُ مركز الإشعارات بعيدٌ عن الحافّة`, `${h.gap.toFixed(1)}px لا ‎≥14‎ — يلامس انحناءَ الزاوية`);
  // فوق حبّة شريط الحالة بفجوة البطاقات: المركزُ مرئيًّا، وحاويةُ المنبثقات بموضعها المحسوب (أدنى بـ‎4‎ لحشوتها) — كانت
  // بإزاحة المنبع لشريطٍ ‎22px‎ فتغطّي الحبّة (مراجعةُ الشيفرة).
  const pos = await cdp.evaluate(`(() => { const sb = document.querySelector(".part.statusbar"); if (!sb || !sb.classList.contains("mihrab-statusbar-card")) return null;
    const s = getComputedStyle(sb), top = sb.getBoundingClientRect().top + parseFloat(s.borderTopWidth);
    // حاويةُ المنبثقات لا تُنشأ قبل أوّل إشعار: تُقاس قاعدتُها على حاويةٍ مؤقّتةٍ بصنفها في موضعها (ابنةُ المنضدة).
    const wb = document.querySelector(".monaco-workbench");
    // وبصنف ‏visible كالمنبثقة الظاهرة: قاعدةٌ على ‏.visible وحدها كانت تمرّ (مراجعةُ الاختبارات). يُقاس ما تقرّره الأوراقُ
    // للحاوية، لا منبثقةٌ مرسومة (حدٌّ موثَّق).
    const tmp = wb.querySelector(":scope > .notifications-toasts") ? null : wb.appendChild(Object.assign(document.createElement("div"), { className: "notifications-toasts visible" }));
    const t = wb.querySelector(":scope > .notifications-toasts"), had = t.classList.contains("visible");
    t.classList.add("visible");
    const ts = getComputedStyle(t), toasts = innerHeight - parseFloat(ts.bottom), toastsL = parseFloat(ts.left);
    if (tmp) tmp.remove(); else if (!had) t.classList.remove("visible");
    const cards = [...document.querySelectorAll(".part:is(.sidebar, .editor, .activitybar, .auxiliarybar)")].filter(p => p.offsetParent);
    return { top, center: document.querySelector(".notifications-center").getBoundingClientRect().bottom, toasts, toastsL,
      centerL: document.querySelector(".notifications-center").getBoundingClientRect().left,
      cardsL: Math.min(...cards.map(c => c.getBoundingClientRect().left)) }; })()`);
  if (pos) {
    if (near2(pos.top - pos.center, GAP_PX)) ok(`${tag}مركزُ الإشعارات فوق حبّة الحالة بفجوة`, `${(pos.top - pos.center).toFixed(1)}px`);
    else bad(`${tag}مركزُ الإشعارات فوق حبّة الحالة بفجوة`, `${(pos.top - pos.center).toFixed(1)}px لا ${GAP_PX} — يغطّيها أو بعيدٌ عنها`);
    if (pos.toasts !== null && near2(pos.top - pos.toasts, GAP_PX - 4)) ok(`${tag}المنبثقاتُ فوق حبّة الحالة`, `${(pos.top - pos.toasts).toFixed(1)}px`);
    else bad(`${tag}المنبثقاتُ فوق حبّة الحالة`, `${pos.toasts === null ? "لا حاوية" : (pos.top - pos.toasts).toFixed(1) + "px"} لا ${GAP_PX - 4}`);
    // وبحافّة البطاقات (القاعدة 45): المركزُ عندها، والمنبثقاتُ أدنى بـ‎4‎ لحشوة حاويتها — كان يبرز ‎3px‎.
    if (near2(pos.centerL, pos.cardsL) && near2(pos.toastsL + 4, pos.cardsL)) ok(`${tag}الإشعاراتُ بحافّة البطاقات`, `${pos.centerL.toFixed(1)} / ${(pos.toastsL + 4).toFixed(1)}`);
    else bad(`${tag}الإشعاراتُ بحافّة البطاقات`, `المركز ${pos.centerL.toFixed(1)}، المنبثقات ${(pos.toastsL + 4).toFixed(1)} لا ${pos.cardsL.toFixed(1)}`);
  }
  await runCommand(cdp, "Notifications: Hide Notifications");
  await sleep(400);
}

// قائمةُ «ملف» فوق البطاقات: نقطةٌ في بندٍ منها يقع فوق بطاقةٍ تُرجع البندَ لا البطاقة (حاويةُ الشريط بلا سياق تكديس).
// إطارُ التركيز من لوحة المفاتيح على زرّ شريط الأنشطة داخلَ البطاقة: خارجَ الزرّ كانت حافّةُ البطاقة تقصّه فتنكسر الحلقة
// (مراجعةُ التجربة). صندوقُ الحلقة = الزرُّ موسَّعًا بالإزاحة والعرض، ويجب أن يقع داخل شريط الأنشطة.
async function checkActivityFocusRing(cdp, tag) {
  for (const which of ["", ".checked"]) {
    const what = which ? "على الزرّ النشط" : "";
    await key(cdp, 16, "Shift", 0);   // تفاعلٌ من لوحة المفاتيح: التركيزُ البرمجيُّ بعده ‏:focus-visible
    const f = await cdp.evaluate(`(() => { const ab = document.querySelector(".part.activitybar"), it = ab && ab.querySelector(".action-item${which || ":not(.checked)"}");
      if (!it) return null; it.focus(); const l = it.querySelector(".action-label"), cs = getComputedStyle(l);
      const r = e => { const b = e.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom }; };
      // لونُ التركيز محلولًا بالطريقة نفسِها (عنصرٌ مؤقّتٌ بلونه): الإطارُ بلونه لا شفّاف (مراجعةُ الاختبارات).
      const probe = ab.appendChild(document.createElement("div")); probe.style.color = "var(--vscode-focusBorder)";
      const fb = getComputedStyle(probe).color; probe.remove();
      const ind = it.querySelector(".active-item-indicator");
      return { dpr: devicePixelRatio, fv: it.matches(":focus-visible"), style: cs.outlineStyle, color: cs.outlineColor, fb, w: parseFloat(cs.outlineWidth),
        e: parseFloat(cs.outlineOffset) + parseFloat(cs.outlineWidth), label: r(l), ab: r(ab), ind: ind ? getComputedStyle(ind).boxShadow : null }; })()`);
    const name = `${tag}إطارُ التركيز ${what}`.trim();
    if (!f) { bad(name, "لا زرّ"); continue; }
    // ‎2px‎ في الورقة، والمتصفّحُ يقرّبها إلى بكسلات الجهاز (تحجيمُ ‎125%‎: ‎2.5 → 2‎ = ‎1.6px‎) — فالحدُّ بكسلاتُ الجهاز لا ‎2px‎.
    // حدٌّ موثَّق: تحت ‏dpr < 1‎ (تصغيرٌ على شاشة ‎100%‎) يتساوى ‎1px‎ و‎2px‎ بعد التقريب — والفحصُ يجري على التكبير ‎0‎ وحده.
    const minW = Math.max(1, Math.floor(2 * f.dpr)) / f.dpr - 0.01;
    if (!f.fv || f.style !== "solid" || f.w < minW) { bad(name, `‏:focus-visible ${f.fv}، الإطار ${f.style} ${f.w}px لا ‎≥${minW.toFixed(2)}‎`); continue; }
    ok(`${name}: عرضُه`, `${f.w}px ‎≥ ${minW.toFixed(2)}‎ (dpr ${f.dpr})`);
    if (f.color === f.fb && f.color !== "rgba(0, 0, 0, 0)") ok(`${name} بلون التركيز`, f.color);
    else bad(`${name} بلون التركيز`, `${f.color} لا ${f.fb} — إطارٌ غيرُ مرئيّ أو بغير لونه`);
    const ring = { l: f.label.l - f.e, t: f.label.t - f.e, r: f.label.r + f.e, b: f.label.b + f.e };
    if (ring.l >= f.ab.l - 0.5 && ring.r <= f.ab.r + 0.5 && ring.t >= f.ab.t - 0.5 && ring.b <= f.ab.b + 0.5)
      ok(`${name} داخل شريط الأنشطة`, `${ring.l.toFixed(1)}–${ring.r.toFixed(1)} في ${f.ab.l.toFixed(1)}–${f.ab.r.toFixed(1)}`);
    else bad(`${name} داخل شريط الأنشطة`, `${ring.l.toFixed(1)}–${ring.r.toFixed(1)} يتجاوز ${f.ab.l.toFixed(1)}–${f.ab.r.toFixed(1)} — تقصّه حافّةُ البطاقة`);
    // النشطُ تحت التركيز: حافّتُه بلون التركيز تسقط فيبقى الإطارُ وحده (مراجعتا الشيفرة والتجربة).
    if (which) {
      if (f.ind === "none") ok(`${name}: الإطارُ وحده بلا حافّة النشط`);
      else bad(`${name}: الإطارُ وحده بلا حافّة النشط`, `حافّةُ النشط ${f.ind} تحت الإطار بلونه — حلقتان لا تُميَّزان`);
    }
    await cdp.evaluate(`document.activeElement && document.activeElement.blur(); true`);
  }
}

async function checkTitlebarMenuOnTop(cdp, tag) {
  const btn = await cdp.evaluate(`(() => { const b = document.querySelector(".menubar .menubar-menu-button"); if (!b) return null;
    const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  if (!btn) { bad(`${tag}قائمةُ «ملف» فوق البطاقات`, "لا زرَّ قائمة"); return; }
  for (const type of ["mousePressed", "mouseReleased"]) await cdp.cmd("Input.dispatchMouseEvent", { type, x: btn.x, y: btn.y, button: "left", clickCount: 1 });
  await sleep(900);
  const hit = await cdp.evaluate(`(() => {
    const items = [...document.querySelectorAll(".menubar-menu-items-holder .monaco-menu .action-item")];
    const cards = [...document.querySelectorAll(".part:is(.sidebar, .editor, .activitybar, .auxiliarybar)")].filter(p => p.offsetParent);
    for (const it of items) { const r = it.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      if (!cards.some(c => { const q = c.getBoundingClientRect(); return x > q.left && x < q.right && y > q.top && y < q.bottom; })) continue;
      const e = document.elementFromPoint(x, y); return { over: true, inMenu: !!(e && e.closest(".menubar-menu-items-holder")), what: e && e.className }; }
    return { over: false, n: items.length }; })()`);
  if (hit.over && hit.inMenu) ok(`${tag}قائمةُ «ملف» فوق البطاقات`);
  else if (!hit.over) bad(`${tag}قائمةُ «ملف» فوق البطاقات`, `لا بندَ فوق بطاقةٍ يُقاس (${hit.n} بندًا) — أُغلقت القائمة؟`);
  else bad(`${tag}قائمةُ «ملف» فوق البطاقات`, `النقطةُ تُرجع «${hit.what}» — القائمةُ محبوسةٌ تحت البطاقات`);
  // انتظارُ إغلاقها فعلًا لا نومٌ ثابت: ما بقي منها مفتوحًا كان يبتلع الأمرَ التالي من لوحة الأوامر (مراجعةُ الاختبارات).
  await key(cdp, 27, "Escape");
  if (!await waitFor(cdp, `![...document.querySelectorAll(".menubar-menu-items-holder")].some(e => e.offsetParent)`, 4000))
    bad(`${tag}إغلاقُ قائمة «ملف»`, "بقيت مفتوحةً بعد Escape");
  await sleep(200);
}

async function switchSettings(cdp, settingsPath, settings, extra, classTest) {
  const cond = `(() => { const c = [...document.querySelector(".monaco-workbench").classList]; return ${classTest}; })()`;
  for (let attempt = 0; attempt < 2; attempt++) {
    writeFileSync(settingsPath, JSON.stringify({ ...settings, ...extra }, null, 1), "utf8");
    if (await waitFor(cdp, cond, 20000)) {
      await sleep(1000);
      if (await cdp.evaluate(cond)) { await sleep(500); return true; }
    }
    // كتابةٌ وسيطةٌ مختلفة تضمن أن يرى المراقبُ تغييرًا في المحاولة الثانية.
    writeFileSync(settingsPath, JSON.stringify(settings, null, 1), "utf8");
    await sleep(1500);
  }
  return false;
}

// أمرٌ من لوحة الأوامر باسمه الإنجليزيّ (يطابق في الواجهة العربيّة)؛ النصُّ يُدخَل بإقرار وصوله (‏insertText).
async function runCommand(cdp, name) {
  await key(cdp, 80, "KeyP", MOD_CMD | 8);
  if (!await waitFor(cdp, `(() => { const q = document.querySelector(".quick-input-widget"); return !!q && getComputedStyle(q).display !== "none"; })()`, 5000)) return false;
  await sleep(300);
  await insertText(cdp, name);
  await sleep(700);
  await key(cdp, 13, "Enter", 0);
  await sleep(1200);
  return true;
}

async function measureTheme(theme) {
  console.log(`── ${theme} ──`);
  const tmp = mkdtempSync(join(tmpdir(), "mihrab-glass-"));
  const userData = join(tmp, "user-data"), ws = join(tmp, "مجلّد");
  mkdirSync(join(userData, "User"), { recursive: true });
  mkdirSync(ws, { recursive: true });
  writeFileSync(join(ws, "مثال.txt"), "دالة رئيسية()\n  اطبع(\"زجاج\")\n", "utf8");
  const settingsPath = join(userData, "User", "settings.json");
  const settings = {
    "workbench.experimental.modernUI": true,
    "workbench.experimental.modernUIEditorTabStyle": "pill",
    "workbench.colorTheme": theme,
    "workbench.startupEditor": "none",
    "window.restoreWindows": "none",
    "telemetry.telemetryLevel": "off",
    "update.mode": "none",
    // نوعُ النافذة مثبَّتٌ «بلا شفافيّة»: وإلّا قاست الجولةُ «مموَّهة» على ويندوز ١١ ‏22H2 ومُصمَتةً على غيره — والنوعُ تقيسه جولةُ ‏window.
    "mihrab.appearance.windowBackdrop": "none",
  };
  writeFileSync(settingsPath, JSON.stringify(settings, null, 1), "utf8");
  const proc = spawn(EXE, [
    `--user-data-dir=${userData}`, "--skip-release-notes", "--disable-updates", "--disable-workspace-trust",
    `--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", ws, join(ws, "مثال.txt"),
  ], { detached: false, stdio: "ignore", env: cleanEnv() });
  try {
    const cdp = await attach();
    if (!await waitFor(cdp, `!!document.querySelector(".part.sidebar .monaco-list-row") && !!document.querySelector(".part.editor > .content")`)) {
      throw new Error("لم تكتمل المنضدة");
    }
    // المنبعُ يضع صنفَ البوّابة بعد أن يتأكّد من التركيب بالمعالج الرسوميّ (‏frostedGlass.contribution.ts).
    await waitFor(cdp, `document.querySelector(".monaco-workbench").classList.contains("modern-ui-frosted-glass")`, 30000);
    // وصنفُ السمة: سمةُ إضافةٍ تُطبَّق بعد أن يسجّلها سجلُّ السمات، فقد يتأخّر عن البوّابة بُعيد الإقلاع (قِيس متقطّعًا:
    // ‏{gate:true, theme:false} ثمّ نجح ما بعده في الجولة نفسها). ووميضُ أوّل تشغيلٍ تقيسه جولتُه هو لا هذه.
    await waitFor(cdp, `[...document.querySelector(".monaco-workbench").classList].some(c => /^mihrab-mihrab-themes-themes-mihrab-(dark|light)-color-theme-json$/.test(c))`, 30000);
    // اللوحةُ السفليّة مخفيّةٌ افتراضًا: تُفتح كي تُقاس طبقتُها (مراجعةُ الاختبارات).
    // و«المشاكل» تحديدًا (‏Ctrl+Shift+M): ‏Ctrl+J يفتح آخرَ عرضٍ في اللوحة، والطرفيّةُ سطحٌ مُصمَتٌ يُرسَم على
    // ‏canvas فتُفسد قياسَ البكسل (قِيس: فشلٌ متقطّع بخشونة ‎1.66‎ كانت الطرفيّة).
    await key(cdp, 77, "KeyM", 2 | 8);
    await waitFor(cdp, `(() => { const p = document.querySelector(".part.panel"); return !!p && !!p.offsetParent; })()`, 10000);
    await sleep(1500);

    // ١. الزجاجُ مُفعَّل
    const gate = await cdp.evaluate(`(() => { const w = document.querySelector(".monaco-workbench");
      return { gate: w.classList.contains("modern-ui-frosted-glass"),
               theme: [...w.classList].some(c => /^mihrab-mihrab-themes-themes-mihrab-(dark|light)-color-theme-json$/.test(c)) }; })()`);
    if (gate.gate && gate.theme) ok("الزجاجُ مُفعَّل على القشرة");
    else bad("الزجاجُ مُفعَّل على القشرة", JSON.stringify(gate) + " — بلا صنف البوّابة لا يُقاس شيء (معالجٌ رسوميّ؟ تقليلُ شفافيّة؟)");

    // ٢. الطبقةُ مرسومةٌ وتموِّه، وترتيبُ رسمها، ولا سياقَ تكديس
    const layers = await cdp.evaluate(`(() => {
      const stacking = (cs) => cs.isolation === "isolate" || cs.zIndex !== "auto" && cs.position !== "static"
        || cs.transform !== "none" || cs.filter !== "none" || cs.backdropFilter !== "none" || Number(cs.opacity) < 1
        || cs.scale !== "none" || cs.translate !== "none" || cs.rotate !== "none" || /paint|strict|content/.test(cs.contain)
        || cs.clipPath !== "none" || cs.mixBlendMode !== "normal" || cs.willChange !== "auto" || cs.contentVisibility === "auto";
      return ["sidebar", "panel", "activitybar"].map(n => document.querySelector(".part." + n)).filter(p => p && p.offsetParent).map(p => {
        const b = getComputedStyle(p, "::before"), r = p.getBoundingClientRect();
        return { part: p.className.split(" ").slice(0, 2).join("."), blur: b.backdropFilter, z: b.zIndex,
                 drawn: b.display !== "none" && b.content !== "none" && b.visibility !== "hidden"
                   && Math.abs(parseFloat(b.width) - r.width) < 2 && Math.abs(parseFloat(b.height) - r.height) < 2,
                 size: b.width + "×" + b.height + " / " + r.width + "×" + r.height,
                 partStacking: stacking(getComputedStyle(p)),
                 kids: [...p.children].filter(k => stacking(getComputedStyle(k))).map(k => k.className.split(" ")[0]) };
      }); })()`);
    for (const l of layers) {
      if (!l.drawn) bad(`${l.part}: الطبقةُ مرسومة`, `مخفيّةٌ أو بغير مقاس البطاقة (${l.size})`);
      else if (!l.blur.includes("blur(")) bad(`${l.part}: الطبقةُ تموِّه`, `backdrop-filter = ${l.blur}`);
      else if (l.z !== "auto") bad(`${l.part}: الطبقةُ تحت المحتوى بترتيب الرسم`, `z-index = ${l.z} — سالبٌ لا يموِّه بلا سياق، وموجبٌ يغطّي النصّ`);
      else if (l.partStacking || l.kids.length) bad(`${l.part}: لا سياقَ تكديس`, `البطاقة ${l.partStacking} · الأبناء ${l.kids.join(",")}`);
      else ok(`${l.part}: مرسومةٌ وتموِّه بلا سياق تكديس`, l.blur);
    }
    if (layers.length < 3) bad("البطاقات الثلاث", `ظاهرٌ منها ${layers.length} فقط`);

    // ٣. البكسل: منطقةٌ فارغةٌ من كلّ بطاقةٍ كبيرة ناعمة — الشريطُ الجانبيُّ (تحت آخر صفٍّ في الشجرة)، واللوحةُ
    //    السفليّة (تحت آخر سطرٍ من محتواها). تمويهٌ معطَّلٌ في واحدةٍ وحدَها يظهر فيها (مراجعةُ الاختبارات).
    const areas = await cdp.evaluate(`(() => {
      // أكبرُ فراغٍ عموديٍّ بين ما يُرسَم في البطاقة: نصوصُها ورموزُها وحدودُ عناصرها الظاهرة (لا الحاويات الممتدّة).
      const empty = (sel) => {
        const part = document.querySelector(sel), box = part.getBoundingClientRect(), spans = [];
        const walker = document.createTreeWalker(part, NodeFilter.SHOW_TEXT);
        for (let n; (n = walker.nextNode());) {
          if (!n.textContent.trim()) continue;
          const r = document.createRange(); r.selectNodeContents(n);
          for (const q of r.getClientRects()) if (q.height) spans.push([q.top, q.bottom]);
        }
        for (const e of part.querySelectorAll(".codicon, img, input, canvas, .monaco-inputbox, .actions-container .action-item")) {
          const q = e.getBoundingClientRect(); if (q.height && e.offsetParent) spans.push([q.top, q.bottom]);
        }
        spans.push([box.top, box.top + 40], [box.bottom, box.bottom]);
        spans.sort((x, y) => x[0] - y[0]);
        let best = [0, 0], reach = spans[0][1];
        for (const [t, b] of spans) { if (t - reach > best[1] - best[0]) best = [reach, t]; reach = Math.max(reach, b); }
        // ‏‎20px‎ عن كلّ حافّة: إطارُ التركيز حول اللوحة (يُفتح عرضُ «المشاكل» فيأخذ التركيز) خطٌّ فيروزيٌّ حادٌّ
        // على حدّها كان يرفع الخشونة إلى ‎0.41‎ والزجاجُ سليم (قِيس باللقطة المحفوظة).
        const y = best[0] + 20, h = Math.min(best[1] - best[0] - 40, 400);
        return { x: Math.round(box.left + 40), y: Math.round(y), width: Math.round(box.width - 80), height: Math.round(h) };
      };
      // الشاهدُ الحادّ: الفجوةُ الأفقيّةُ بين المحرّر واللوحة، بلا حافّتيها (حدُّ البطاقة وظلُّها).
      const ed = document.querySelector(".part.editor").getBoundingClientRect(), pn = document.querySelector(".part.panel").getBoundingClientRect();
      const control = { x: Math.round(pn.left + 40), y: Math.round(ed.bottom + 2), width: Math.round(pn.width - 80), height: Math.round(pn.top - ed.bottom - 4) };
      return { areas: { "الشريطُ الجانبيّ": empty(".part.sidebar"), "اللوحةُ السفليّة": empty(".part.panel") }, control };
    })()`);
    // الإشعاراتُ تطفو فوق اللوحة السفليّة في توقيتٍ لا يُضبَط (ومنها في نسخ التجربة «التثبيتُ تالف»):
    // تُخفى أثناء التصوير وتُعاد — قِيس فشلٌ متقطّعٌ بخشونة ‎0.67‎ كان سببُه إشعارًا لا الزجاج. **والتلميحاتُ** كذلك:
    // مؤشّرُ الفأرة فوق النافذة حين تُفتح يُظهر تلميحَ شريط الأنشطة فوق الشريط الجانبيّ (قِيس: ‎0.69‎، «تشغيل وتصحيح»).
    await cdp.evaluate(`document.querySelectorAll(".notifications-toasts, .notifications-center, .workbench-hover-container, .monaco-hover").forEach(e => e.style.visibility = "hidden")`);
    // مادّةُ القياس: خطوطٌ حادّةٌ على القشرة بأسلوبٍ مُضمَّنٍ يُزال بعد التصوير (لا تمسّ الورقة).
    await cdp.evaluate(`document.querySelector(".monaco-workbench > .monaco-grid-view").style.setProperty("background-image",
      "repeating-linear-gradient(45deg, #000 0 2px, #fff 2px 4px)", "important")`);
    await sleep(600);
    const shoot = async (area) => {
      // ثلاثُ لقطاتٍ بفاصلٍ والأنعمُ منها: ما يطفو لحظةً (تلميحٌ أو إشعار) يخشّن لقطةً لا كلَّها، وزجاجٌ لا يموِّه
      // يخشّنها كلَّها — قِيس ارتفاعٌ عابرٌ إلى ‎0.41‎ لم يتكرّر.
      let shot, r = Infinity;
      for (let i = 0; i < 3; i++) {
        const s1 = await cdp.cmd("Page.captureScreenshot", { format: "png", clip: { ...area, scale: 1 } }, 20000);
        const r1 = roughness(pngLuma(Buffer.from(s1.data, "base64")));
        if (r1 < r) { r = r1; shot = s1; }
        await sleep(400);
      }
      return { r, shot };
    };
    try {
      const ctl = areas.control.height >= 4 ? (await shoot(areas.control)).r : 0;
      if (ctl >= 3 * SMOOTH_MAX) ok("البكسل: خطوطُ الاختبار حادّةٌ في الفجوة (لا زجاجَ فوقها)", `خشونة ${ctl.toFixed(2)}`);
      else bad("البكسل: خطوطُ الاختبار حادّةٌ في الفجوة", `خشونة ${ctl.toFixed(2)} < ${(3 * SMOOTH_MAX).toFixed(2)} — لم تُرسَم، فنعومةُ ما خلف البطاقات لا تشهد بشيء (${JSON.stringify(areas.control)})`);
      for (const [where, area] of Object.entries(areas.areas)) {
        if (area.height < 30 || area.width < 60) { bad(`البكسل: منطقةٌ فارغةٌ في ${where}`, JSON.stringify(area)); continue; }
        const { r, shot } = await shoot(area);
        if (r <= SMOOTH_MAX) ok(`البكسل: ما خلف ${where} مموَّه`, `خشونة ${r.toFixed(2)} ≤ ${SMOOTH_MAX}`);
        else {
          // تُحفَظ اللقطةُ لمن يحقّق: الخشونةُ رقمٌ، والسببُ يُرى.
          const saved = join(tmpdir(), `mihrab-glass-${theme === THEMES[0] ? "dark" : "light"}-${where === "اللوحةُ السفليّة" ? "panel" : "sidebar"}.png`);
          writeFileSync(saved, Buffer.from(shot.data, "base64"));
          bad(`البكسل: ما خلف ${where} مموَّه`, `خشونة ${r.toFixed(2)} > ${SMOOTH_MAX} — خطوطُ الاختبار حادّةٌ خلفها: الزجاجُ لا يموِّه أو غائب (اللقطة: ${saved})`);
        }
      }
    } finally {
      await cdp.evaluate(`document.querySelector(".monaco-workbench > .monaco-grid-view").style.removeProperty("background-image")`);
    }

    await cdp.evaluate(`document.querySelectorAll(".notifications-toasts, .notifications-center, .workbench-hover-container, .monaco-hover").forEach(e => e.style.visibility = "")`);

    // ٤. السلوك: ما يطفو من أعمق عنصرٍ في الشجرة فوق المحرّر يبقى فوقه
    const escape = await cdp.evaluate(`(() => { try {
      // أعمقُ موضعٍ **خارج** طبقة الصفوف: ‏.monaco-list-rows في المنبع نفسِه سياقُ تكديس (‏transform وcontain:
      // strict) — لا من ورقتنا — فما يُلحَق داخلها يُحبَس في كلّ حال. ومن أبيها يمرّ المِجَسُّ بكلّ سلفٍ حتى البطاقة.
      const host = document.querySelector(".part.sidebar .monaco-list-rows").parentElement;
      const ed = document.querySelector(".part.editor > .content").getBoundingClientRect();
      const probe = document.createElement("div");
      Object.assign(probe.style, { position: "fixed", left: ed.left + 40 + "px", top: ed.top + 40 + "px",
        width: "120px", height: "60px", zIndex: "9999", background: "rgb(255, 0, 255)" });
      host.appendChild(probe);
      const hit = document.elementFromPoint(ed.left + 100, ed.top + 70);
      const what = hit ? (hit.className || hit.tagName).toString().slice(0, 60) : "null";
      probe.remove();
      // و**كلُّ سلفٍ** بين المِجَسّ والبطاقة ليس سياقَ تكديس: ‏elementFromPoint وحده قد يُخدَع بترتيب المستند
      // (الشريطُ الجانبيُّ بعد المحرّر في الشجرة، فما يُحبَس فيه يُرسَم فوقه مع ذلك) — مراجعةُ الاختبارات.
      const stacking = (cs) => cs.isolation === "isolate" || cs.zIndex !== "auto" && cs.position !== "static"
        || cs.transform !== "none" || cs.filter !== "none" || cs.backdropFilter !== "none" || Number(cs.opacity) < 1
        || cs.scale !== "none" || cs.translate !== "none" || cs.rotate !== "none" || /paint|strict|content/.test(cs.contain)
        || cs.clipPath !== "none" || cs.mixBlendMode !== "normal" || cs.willChange !== "auto" || cs.contentVisibility === "auto";
      const part = host.closest(".part"), trapped = [];
      for (let a = host; a && a !== part.parentElement; a = a.parentElement) if (stacking(getComputedStyle(a))) trapped.push(String(a.className).split(" ")[0]);
      return { ok: hit === probe && !trapped.length, what: trapped.length ? "سلفٌ سياقُ تكديس: " + trapped.join(" ← ") : what };
    } catch (e) { return { ok: false, what: "خطأ في المِجَسّ: " + e.message }; } })()`);
    if (escape.ok) ok("ما يطفو من الشجرة يظهر فوق المحرّر", "كقائمة الإكمال في صندوق الالتزام");
    else bad("ما يطفو من الشجرة يظهر فوق المحرّر", `أُرجع «${escape.what}» — محبوسٌ في سياق تكديس`);

    // ٥. شريطُ التقدّم: كتلةُ احتوائه البطاقة
    const progress = await cdp.evaluate(`(() => [...document.querySelectorAll(".part:is(.sidebar, .panel, .auxiliarybar) > .content > .monaco-progress-container")].map(pc => {
      let a = pc.parentElement; while (a && getComputedStyle(a).position === "static") a = a.parentElement;
      const part = pc.closest(".part");
      return { part: part.className.split(" ").slice(0, 2).join("."), anchoredToPart: a === part };
    }))()`);
    for (const p of progress) {
      if (p.anchoredToPart) ok(`${p.part}: شريطُ التقدّم عند حدّ العنوان`);
      else bad(`${p.part}: شريطُ التقدّم عند حدّ العنوان`, "كتلةُ احتوائه ليست البطاقة — ينزل داخل المحتوى");
    }
    if (!progress.length) bad("شريطُ التقدّم", "لا شريطَ تقدّمٍ في البطاقات");

    // ٦. شريطُ التبويبات بلون المحرّر
    const strip = await cdp.evaluate(`(() => {
      const t = document.querySelector(".part.editor .editor-group-container > .title.tabs");
      const probe = document.createElement("div"); probe.style.color = "var(--vscode-editor-background)";
      document.querySelector(".monaco-workbench").appendChild(probe);
      const editor = getComputedStyle(probe).color; probe.remove();
      return { strip: t ? getComputedStyle(t).backgroundColor : "none", editor };
    })()`);
    if (strip.strip === strip.editor) ok("شريطُ التبويبات بلون المحرّر", strip.strip);
    else bad("شريطُ التبويبات بلون المحرّر", `${strip.strip} ≠ ${strip.editor} — حارسُ الحبّات في L0 يقيس فوق لونٍ غيرِ هذا`);

    // ٧. فجوةُ البطاقات بسمة محراب، ثمّ بسمةٍ غيرِها **بلا إعادة تشغيل** (‏4px، المنبع)، ثمّ بالعودة (القسم 2ب).
    //    والمحتوى يملأ بطاقته في كلّ حال، والبكسلاتُ المحرَّرةُ تذهب إلى المحرّر لا إلى الشريطين الجانبيّين.
    const before = await checkGaps(cdp, GAP_PX, "");
    await checkTitlebar(cdp, "", true);
    await checkTitlebarMenuOnTop(cdp, "");
    await checkNotificationsGlass(cdp, "");
    await checkActivityFocusRing(cdp, "");
    const kb = theme === THEMES[1] ? 0.85 : 0.7;
    await checkMenus(cdp, "", true, "context", kb);
    await checkMenus(cdp, "", true, "menubar", kb);
    await checkMenus(cdp, "", true, "editor", kb);
    // حدّا كلّ درجة (مراجعةُ الاختبارات: نقاطٌ في وسطها لا تمسك حدًّا منزاحًا) بأقربِ ما يُمثَّل بدقّة (مضاعفاتُ ‎4‎): ‎852‎ أضيقُ
    // ‎30px‎ (‎8px‎ فوق هامش البند بشريط العنوان ‎48px‎)؛ و‎720‎ النافذةُ المكبَّرة الحقيقيّة على ‎1366×768‎. و‎30px‎ لا تبلغه نافذةُ
    // القياس إن قصُرت إلّا هنا.
    for (const height of [852, 848, 808, 804, 760, 756, 720]) await checkShortWindow(cdp, height);
    const mihrabClass = `c.some(x => /^mihrab-mihrab-themes-themes-mihrab-(dark|light)-color-theme-json$/.test(x))`;
    const notMihrab = `!(${mihrabClass})`;
    const toTheme = t => switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": t }, t === theme ? mihrabClass : notMihrab);
    if (await toTheme(OTHER_THEME)) {
      const after = await checkGaps(cdp, UPSTREAM_GAP_PX, `[${OTHER_THEME}] `, true);
      await checkTitlebar(cdp, `[${OTHER_THEME}] `, false);
      await checkMenus(cdp, `[${OTHER_THEME}] `, false);
      await checkMenus(cdp, `[${OTHER_THEME}] `, false, "menubar");
      await checkShortWindow(cdp, 768, `[${OTHER_THEME}] `, false);
      // شريطُ الأنشطة يُبلغ الشبكةَ بعرضه الجديد (‏_onDidChange) فتُعطى البكسلاتُ المحرَّرةُ للمحرّر كما في تبديل الكثافة
      // في المنبع؛ وبلا ذلك تذهب إلى الشريط الثانويّ (مراجعةُ الاختبارات: طفرةٌ كانت لا تُمسَك).
      for (const n of SIDEBARS) {
        const a = before.parts.find(x => x.n === n), b = after.parts.find(x => x.n === n);
        if (!a || !b) continue;
        if (Math.abs(a.cell - b.cell) <= GAP_TOL) ok(`[${OTHER_THEME}] ${n}: خليّتُه بعرضها بعد التبديل`, `${b.cell.toFixed(1)}px`);
        else bad(`[${OTHER_THEME}] ${n}: خليّتُه بعرضها بعد التبديل`, `${a.cell.toFixed(1)} → ${b.cell.toFixed(1)}px — البكسلاتُ المحرَّرةُ ذهبت إليه لا إلى المحرّر (شريطُ الأنشطة لم يُبلغ الشبكة؟)`);
      }
    } else bad(`تبديلُ السمة إلى ${OTHER_THEME}`, "لم يتبدّل صنفُ السمة على القشرة خلال ‎20s‎");
    if (await toTheme(theme)) {
      // وفي العودة (‏4→10) تؤخذ البكسلاتُ من المحرّر لا من الشريطين (مراجعةُ الشيفرة): الخليّتان كما كانتا قبل الذهاب.
      const back = await checkGaps(cdp, GAP_PX, "[العودة] ");
      await checkTitlebar(cdp, "[العودة] ", true);
      for (const n of SIDEBARS) {
        const a = before.parts.find(x => x.n === n), b = back.parts.find(x => x.n === n);
        if (!a || !b) continue;
        if (Math.abs(a.cell - b.cell) <= GAP_TOL) ok(`[العودة] ${n}: خليّتُه بعرضها`, `${b.cell.toFixed(1)}px`);
        else bad(`[العودة] ${n}: خليّتُه بعرضها`, `${a.cell.toFixed(1)} → ${b.cell.toFixed(1)}px — البكسلاتُ أُخذت منه لا من المحرّر`);
      }
    } else bad(`العودةُ إلى ${theme}`, "لم يعد صنفُ سمة محراب إلى القشرة خلال ‎20s‎");

    // بطاقةٌ مخفيّةٌ عند التبديل (مراجعةُ الشيفرة): خبيئتُها في الشبكة 0، فتُرسَم بهوامش السمة الجديدة حين تظهر.
    //   (والشريطُ الجانبيّ المخفيّ يُقاس في إقلاع Default Dark Modern أدناه.)
    const shown = n => `(() => { const p = document.querySelector(".part.${n}"); return !!p && !!p.offsetParent; })()`;
    const setShown = async (n, want, vk, mods) => {
      if ((await cdp.evaluate(shown(n))) !== want) {
        await key(cdp, vk, "KeyB", mods);
        await waitFor(cdp, `${shown(n)} === ${want}`, 5000);
        await sleep(800);
      }
      return (await cdp.evaluate(shown(n))) === want;
    };
    if (await setShown("auxiliarybar", false, 66, 1 | MOD_CMD) && await toTheme(OTHER_THEME) && await setShown("auxiliarybar", true, 66, 1 | MOD_CMD)) {
      await checkGaps(cdp, UPSTREAM_GAP_PX, `[ثانويٌّ مخفيٌّ ثمّ ${OTHER_THEME}] `, true);
    } else bad("الشريطُ الثانويّ مخفيٌّ عند التبديل ثمّ يظهر", "تعذّر إخفاؤه أو التبديلُ أو إظهارُه");
    if (!await toTheme(theme)) bad(`العودةُ إلى ${theme}`, "لم يعد صنفُ سمة محراب");
    else { await checkHoverOutline(cdp, `[${theme}] `, false); await checkInactiveButtons(cdp, `[${theme}] `); }

    // سمةُ التباين العالي من محراب: الزجاجُ مطفأٌ فيها والفجوةُ فجوةُ المنبع (مراجعةُ التجربة: كانت قرارًا بلا شاهد).
    const hcTheme = theme === THEMES[0] ? "محراب الداكنة عالية التباين" : "محراب الفاتحة عالية التباين";
    if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": hcTheme }, `c.some(x => /^mihrab-mihrab-themes-themes-mihrab-hc-(dark|light)-color-theme-json$/.test(x))`)) {
      await checkGaps(cdp, UPSTREAM_GAP_PX, `[${hcTheme}] `, true);
      await checkMenus(cdp, `[${hcTheme}] `, "hc");
      await checkHoverOutline(cdp, `[${hcTheme}] `, true);
    } else bad(`تبديلُ السمة إلى ${hcTheme}`, "لم يظهر صنفُها على القشرة خلال ‎20s‎");
    if (!await toTheme(theme)) bad(`العودةُ إلى ${theme}`, "لم يعد صنفُ سمة محراب");

    // الكثافةُ المضغوطةُ مع سمة محراب: ‎0‎ — الرقعةُ لا تمسّها (مراجعةُ الاختبارات).
    if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": theme, "window.density.layout": "compact" }, `c.includes("modern-ui-compact")`)) {
      await checkGaps(cdp, 0, "[مضغوطة] ", true);
      await checkTitlebar(cdp, "[مضغوطة] ", false);
    } else bad("الكثافةُ المضغوطة", "لم يظهر صنفُها على القشرة خلال ‎20s‎");
    if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": theme }, `!c.includes("modern-ui-compact")`)) {
      await checkGaps(cdp, GAP_PX, "[بعد المضغوطة] ");
      await checkTitlebar(cdp, "[بعد المضغوطة] ", true);
    } else bad("العودةُ من الكثافة المضغوطة", "لم يزل صنفُها");

    // بلا زجاج (مراجعتا الشيفرة والاختبارات): ارتفاعُ الشيفرة باقٍ، فشريطُ الحالة حبّةٌ لا كتلةٌ ‎38px‎ بنودُها في أعلاها.
    if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": theme, "workbench.modernUIFrostedGlass": false }, `!c.includes("modern-ui-frosted-glass")`)) {
      await checkTitlebar(cdp, "[بلا زجاج] ", true, false);
    } else bad("بلا زجاج", "بقي صنفُ الزجاج على القشرة");
    if (!await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": theme }, `c.includes("modern-ui-frosted-glass")`)) bad("العودةُ إلى الزجاج", "لم يعد صنفُه");

    // التكبيرُ والتصغير (مراجعتا الشيفرة والاختبارات: الوحدةُ كانت تكبيرَ الصفحة دائمًا فتضاعف — حبّةٌ ‎24px‎ بتكبيرٍ واحد).
    const zoomIs = cmp => `(() => { const t = document.querySelector(".part.titlebar > .titlebar-container"); return !!t && parseFloat(getComputedStyle(t).getPropertyValue("--zoom-factor")) ${cmp}; })()`;
    for (const [level, cmp] of [[1, "> 1.1"], [-1, "< 0.9"]]) {
      if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": theme, "window.zoomLevel": level }, zoomIs(cmp))) {
        await sleep(800);
        await checkTitlebar(cdp, `[تكبير ${level > 0 ? "+" : ""}${level}] `, true);
      } else bad(`التكبير ${level}`, "لم يتغيّر ‏--zoom-factor خلال ‎20s‎");
    }
    if (!await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": theme }, zoomIs("=== 1"))) bad("العودةُ من التكبير", "لم يعد ‏--zoom-factor إلى ‎1‎");

    // الشاشةُ الكاملة (مراجعةُ الشيفرة): المنبعُ يخفي أزرارَ النافذة، فالحبّةُ تمتدّ إلى الهامش الخارجيّ لا قبل حجزٍ فارغ.
    const fsIs = on => `${on ? "" : "!"}document.querySelector(".monaco-workbench").classList.contains("fullscreen")`;
    await key(cdp, 122, "F11", 0);
    if (await waitFor(cdp, fsIs(true), 8000)) {
      await sleep(1500);
      await checkTitlebar(cdp, "[شاشةٌ كاملة] ", true);
    } else bad("الشاشةُ الكاملة", "لم يظهر صنفُها خلال ‎8s‎ (‏F11)");
    await key(cdp, 122, "F11", 0);
    if (!await waitFor(cdp, fsIs(false), 8000)) bad("الخروجُ من الشاشة الكاملة", "بقي صنفُها");
    await sleep(1500);

    // مواضعُ البطاقة التي لا يبلغها التخطيطُ الافتراضيّ (مراجعةُ الشيفرة): الشريطُ الجانبيّ يسارًا (‏meetsActivityBarRail
    // وقاعدةُ ‏.sidebar.left)، واللوحةُ ممتدّةٌ تحت الشريط الجانبيّ إلى شريط الأنشطة (‏panelMeetsRightActivityBar وقاعدتُها).
    // مع سمة محراب ثمّ مع Dark Modern، ثمّ يُعاد الإعداد.
    for (const [label, extra, ready] of [
      ["الشريطُ يسارًا", { "workbench.sideBar.location": "left" }, `!!document.querySelector(".part.sidebar.left")`],
      ["لوحةٌ ممتدّة", null, `document.querySelector(".monaco-workbench").classList.contains("panel-alignment-justify")`],
    ]) {
      // محاذاةُ اللوحة حالُ تخطيطٍ (‏panel.alignment) لا إعداد: تُضبَط بأمرها من لوحة الأوامر (الاسمُ الإنجليزيّ يطابق
      // في الواجهة العربيّة)، وتُعاد «وسطًا» بعد القياس.
      if (extra) writeFileSync(settingsPath, JSON.stringify({ ...settings, "workbench.colorTheme": theme, ...extra }, null, 1), "utf8");
      else await runCommand(cdp, "Set Panel Alignment to Justify");
      if (!await waitFor(cdp, ready, 20000)) { bad(`[${label}] الإعداد`, "لم يُطبَّق خلال ‎20s‎"); continue; }
      await sleep(1500);
      await checkGaps(cdp, GAP_PX, `[${label}] `, false, ["sidebar", "activitybar", "editor", "panel"]);
      if (await switchSettings(cdp, settingsPath, { ...settings, ...(extra || {}) }, { "workbench.colorTheme": OTHER_THEME }, notMihrab)) {
        await checkGaps(cdp, UPSTREAM_GAP_PX, `[${label} · ${OTHER_THEME}] `, true, ["sidebar", "activitybar", "editor", "panel"]);
      } else bad(`[${label}] تبديلُ السمة`, "لم يتبدّل");
      writeFileSync(settingsPath, JSON.stringify({ ...settings, "workbench.colorTheme": theme }, null, 1), "utf8");
      if (!extra) await runCommand(cdp, "Set Panel Alignment to Center");
      await waitFor(cdp, `!(${ready}) && [...document.querySelector(".monaco-workbench").classList].some(x => /^mihrab-mihrab-themes-themes-mihrab-(dark|light)-color-theme-json$/.test(x))`, 20000);
      await sleep(1500);
    }
    cdp.close();
  } finally {
    // ‏Electron على ويندوز: قتلُ العمليّة الرئيسة وحدَها يُبقي أبناءها ومنفذَ التنقيح محجوزًا للسمة التالية.
    if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
    else try { proc.kill(); } catch { /* */ }
    await sleep(2500);
    if (!KEEP) try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ }
  }
}

// الإقلاعُ على سمةٍ غيرِ محراب (مراجعةُ الاختبارات): ‎4px‎ من أوّل رسم، ثمّ ‎10‎ بالتبديل إلى محراب، ثمّ ‎4‎ بالعودة.
async function measureBootOther() {
  console.log(`── الإقلاعُ على ${OTHER_THEME} ──`);
  const tmp = mkdtempSync(join(tmpdir(), "mihrab-glass-"));
  const userData = join(tmp, "user-data"), ws = join(tmp, "مجلّد");
  mkdirSync(join(userData, "User"), { recursive: true });
  mkdirSync(ws, { recursive: true });
  writeFileSync(join(ws, "مثال.txt"), "x\n", "utf8");
  const settingsPath = join(userData, "User", "settings.json");
  const settings = { "workbench.experimental.modernUI": true, "workbench.colorTheme": OTHER_THEME, "workbench.startupEditor": "none",
    "window.restoreWindows": "none", "telemetry.telemetryLevel": "off", "update.mode": "none", "mihrab.appearance.windowBackdrop": "none" };
  writeFileSync(settingsPath, JSON.stringify(settings, null, 1), "utf8");
  const proc = spawn(EXE, [`--user-data-dir=${userData}`, "--skip-release-notes", "--disable-updates", "--disable-workspace-trust",
    `--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", ws, join(ws, "مثال.txt")], { detached: false, stdio: "ignore", env: cleanEnv() });
  try {
    const cdp = await attach();
    if (!await waitFor(cdp, `!!document.querySelector(".part.sidebar .monaco-list-row") && !!document.querySelector(".part.editor > .content")`)) {
      throw new Error("لم تكتمل المنضدة");
    }
    const mihrabClass = `c.some(x => /^mihrab-mihrab-themes-themes-mihrab-(dark|light)-color-theme-json$/.test(x))`;
    // الشريطُ الجانبيّ مخفيّ (مراجعةُ الاختبارات): شريطُ الأنشطة يحمل الفجوةَ إلى المحرّر بنفسه — المسارُ الوحيدُ الذي يغيّر فيه
    // فجوتَه الأماميّة. ‏Ctrl+B فورَ الإقلاع والتركيزُ في المنضدة (بعد إشعارٍ أو لوحةٍ مفتوحةٍ لا يصل — قِيس).
    const sidebarShown = `(() => { const p = document.querySelector(".part.sidebar"); return !!p && !!p.offsetParent; })()`;
    await sleep(5000); // سجلُّ سمات الإضافات يكتمل بُعيد الإقلاع؛ تبديلٌ قبله لا يجد سمةَ محراب
    await key(cdp, 66, "KeyB", MOD_CMD);
    if (await waitFor(cdp, `${sidebarShown} === false`, 5000)) {
      await sleep(800);
      await checkGaps(cdp, UPSTREAM_GAP_PX, `[بلا شريطٍ جانبيّ · ${OTHER_THEME}] `);
      if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": THEMES[0] }, mihrabClass)) {
        await checkGaps(cdp, GAP_PX, `[بلا شريطٍ جانبيّ · ${THEMES[0]}] `);
      } else bad(`تبديلُ السمة إلى ${THEMES[0]}`, "لم يظهر صنفُها");
      if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": OTHER_THEME }, `!(${mihrabClass})`)) {
        await checkGaps(cdp, UPSTREAM_GAP_PX, `[بلا شريطٍ جانبيّ · العودة] `, true);
      } else bad(`العودةُ إلى ${OTHER_THEME}`, "لم يزل صنفُ محراب");
      await key(cdp, 66, "KeyB", MOD_CMD);
      if (!await waitFor(cdp, `${sidebarShown} === true`, 5000)) bad("إظهارُ الشريط الجانبيّ", "تعذّر");
      await sleep(800);
    } else bad("إخفاءُ الشريط الجانبيّ (‏Ctrl+B)", "لم يُطوَ خلال ‎5s‎");
    // لوحةُ «المشاكل» (‏Ctrl+Shift+M) لتُقاس فجواتُ اللوحة السفليّة أيضًا. الاختصارُ **يبدّل** — يغلقها إن كانت مفتوحة —
    // فلا يُضغط إلّا إن كانت مغلقة، ويُشترط ظهورُها (قِيس: جولةٌ بلا لوحةٍ أنقصت الفحوصَ صامتةً).
    const panelShown = `(() => { const p = document.querySelector(".part.panel"); return !!p && !!p.offsetParent; })()`;
    if (!await cdp.evaluate(panelShown)) { await key(cdp, 77, "KeyM", MOD_CMD | 8); await waitFor(cdp, panelShown, 5000); }
    if (!await cdp.evaluate(panelShown)) bad("فتحُ اللوحة السفليّة (‏Ctrl+Shift+M)", "لم تظهر خلال ‎5s‎");
    await sleep(1500);
    // بعد جولة الشريط المخفيّ صار هذا ساقَ تقلّصٍ (‏10→4) لا إقلاعًا نظيفًا: حدُّ ما بعد التبديل. والإقلاعُ النظيفُ
    // نفسُه قِيس أعلاه (‏[بلا شريطٍ جانبيّ · …] بحدّ الإقلاع).
    await checkGaps(cdp, UPSTREAM_GAP_PX, `[${OTHER_THEME} · الشريطُ واللوحةُ ظاهران] `, true, ["sidebar", "editor", "panel"]);
    if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": THEMES[0] }, mihrabClass)) {
      await checkGaps(cdp, GAP_PX, `[${OTHER_THEME} ← ${THEMES[0]}] `, false, ["sidebar", "editor", "panel"]);
    } else bad(`تبديلُ السمة إلى ${THEMES[0]}`, "لم يظهر صنفُها");
    if (await switchSettings(cdp, settingsPath, settings, { "workbench.colorTheme": OTHER_THEME }, `!(${mihrabClass})`)) {
      await checkGaps(cdp, UPSTREAM_GAP_PX, `[العودةُ إلى ${OTHER_THEME}] `, true);
    } else bad(`العودةُ إلى ${OTHER_THEME}`, "لم يزل صنفُ محراب");
    cdp.close();
  } finally {
    if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
    else try { proc.kill(); } catch { /* */ }
    await sleep(2500);
    if (!KEEP) try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ }
  }
}

// أوّلُ تشغيلٍ بملفّ تعريفٍ فارغ (مراجعةُ التجربة): يُرسَم بسمةٍ مؤقّتة ‎4px‎ ثمّ تُطبَّق سمةُ المنتج (محراب الداكنة).
// المطلوب أن تكون قفزةً **واحدة**: صنفُ محراب والفجوةُ ‎10‎ في الإطار نفسه — لا إطارَ بصنف محراب وفجوة ‎4‎ ولا العكس.
// ‏requestAnimationFrame يسجّل كلَّ إطارٍ مختلف؛ والاتّصالُ يُحاوَل كلَّ ‎50ms‎ ليسبق رسمَ المنضدة (قِيس: ‎~850ms‎، والمنضدةُ ‎~2.5s‎).
async function measureFirstRun() {
  console.log("── أوّلُ تشغيلٍ بملفّ تعريفٍ فارغ ──");
  const tmp = mkdtempSync(join(tmpdir(), "mihrab-glass-"));
  const userData = join(tmp, "user-data"), ws = join(tmp, "مجلّد");
  mkdirSync(join(userData, "User"), { recursive: true });
  mkdirSync(ws, { recursive: true });
  writeFileSync(join(ws, "مثال.txt"), "x\n", "utf8");
  // بلا workbench.colorTheme: سمةُ المنتج الافتراضيّة (‏configurationDefaults في mihrab-themes).
  writeFileSync(join(userData, "User", "settings.json"), JSON.stringify({ "workbench.experimental.modernUI": true,
    "workbench.startupEditor": "none", "telemetry.telemetryLevel": "off", "update.mode": "none", "mihrab.appearance.windowBackdrop": "none" }, null, 1), "utf8");
  const proc = spawn(EXE, [`--user-data-dir=${userData}`, "--skip-release-notes", "--disable-updates", "--disable-workspace-trust",
    `--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", ws], { detached: false, stdio: "ignore", env: cleanEnv() });
  try {
    let cdp;
    const t0 = Date.now();
    while (!cdp && Date.now() - t0 < 60000) { try { cdp = await CDP.attach(PORT); } catch { await sleep(50); } }
    if (!cdp) throw new Error("تعذّر الاتّصال بـCDP في أوّل تشغيل");
    const state = await cdp.evaluate(`(() => { window.__mf = []; const t0 = performance.now(); let last = "";
      const tick = () => { const w = document.querySelector(".monaco-workbench");
        const ed = document.querySelector(".part.editor"), sb = document.querySelector(".part.sidebar");
        if (w && ed && sb && sb.offsetParent) {
          const m = [...w.classList].some(c => /^mihrab-mihrab-themes-themes-mihrab-dark-color-theme-json$/.test(c));
          const gap = Math.round(sb.getBoundingClientRect().left - ed.getBoundingClientRect().right);
          const s = m + "|" + gap;
          if (s !== last) { window.__mf.push({ t: Math.round(performance.now() - t0), m, gap }); last = s; }
        }
        if (performance.now() - t0 < 20000) requestAnimationFrame(tick); };
      requestAnimationFrame(tick); return document.querySelector(".part.sidebar") ? "late" : "early"; })()`);
    await sleep(21000);
    const frames = await cdp.evaluate("window.__mf");
    // أُعيد تحميلُ الصفحة بعد تركيب الراصد (قِيس متقطّعًا في أوّل تشغيل) فضاع سجلُّه: يُعاد التشغيلُ كلُّه مرّةً.
    if (!Array.isArray(frames)) { cdp.close(); throw new Error("MIHRAB_FIRSTRUN_LOST"); }
    console.log("    [قياس] " + frames.map(f => `${f.t}ms ${f.m ? "محراب" : "مؤقّتة"} ${f.gap}`).join(" · "));
    if (state === "late") bad("أوّلُ تشغيل: الرصدُ سبق رسمَ المنضدة", "اتّصل CDP بعد ظهور الشريط الجانبيّ — لا يُقاس التزامن");
    else if (!frames.length || !frames[frames.length - 1].m) bad("أوّلُ تشغيل: تُطبَّق سمةُ المنتج", JSON.stringify(frames));
    else {
      const mixed = frames.filter(f => (f.m && Math.abs(f.gap - GAP_PX) > 1) || (!f.m && Math.abs(f.gap - GAP_PX) <= 1));
      if (!mixed.length) ok("أوّلُ تشغيل: صنفُ محراب والفجوةُ ‎10‎ في الإطار نفسه — قفزةٌ واحدة", `${frames.length} حالات`);
      else bad("أوّلُ تشغيل: صنفُ محراب والفجوةُ ‎10‎ في الإطار نفسه", "إطارٌ مختلط: " + JSON.stringify(mixed));
    }
    cdp.close();
  } finally {
    if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
    else try { proc.kill(); } catch { /* */ }
    await sleep(2500);
    if (!KEEP) try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ }
  }
}

// لونُ التطبيق [AC-01] (القسم 5): الإعدادُ وحدَه يكفي — الامتدادُ يكتب تخصيصاتِه في نطاق سِمتَي محراب، فيتبعه لونُ التمييز
// وحبّةُ التبويب وشريطُ الحالة في السمتين، واللونُ المخصَّص يُقرَّب، والعودةُ إلى الفيروزيّ تُرجع ألوانَ السمة. والمستخدمُ
// كتب مسبقًا خلفيّةَ شريط الحالة في الداكنة: تبقى، ولا يُكتب نصُّها (زوجٌ). الألوانُ المنتظرة من الوحدة نفسِها.
// (التوهّجُ نفسُه لا يُقرأ هنا: ‏L0 يربط كلَّ توهّجٍ بـ‏var(--vscode-focusBorder) — وهو ما يُقاس.)
/**
 * [AC-02] أداةُ الالتقاط في التطبيق نفسِه (السمةُ الفاتحة، والفيروزيُّ معتمَد): الأمرُ يفتحها يمينيّةً من اللون الحاليّ؛
 * واللونُ الجاهزُ يعاين اللونَ نفسَه؛ والكودُ يعاين لونًا مخصَّصًا مقرَّبًا وتعرض الأداةُ قيمتيه؛ و‏Enter على «إلغاء» لا
 * يعتمد؛ و‏Escape يعيد كلَّ شيء؛ والاعتمادُ يكتب. الصفحةُ في إطارٍ داخل هدف ‏`vscode-webview:` — هدفٌ آخرُ لا يبلغه
 * عارضُ القشرة (كما في ‏releaseNotesRendering)، والأحداثُ تُرسَل إلى عناصرها مباشرةً.
 */
async function measurePicker(cdp, A, settingsPath, expectState) {
  const teal = A.ACCENTS.find(a => a.id === "teal"), lapis = A.ACCENTS.find(a => a.id === "lapis");
  const settings = () => JSON.parse(readFileSync(settingsPath, "utf8"));
  // (القطّارةُ نفسُها — التقاطُ بكسلٍ من الشاشة — لا تُؤتمت: نافذةُ النظام خارج ‏CDP؛ يُقاس ظهورُ زرّها وحدَه.)
  // اللونُ المخصَّصُ من الخطوة السابقة يُحذف: الإلغاءُ يُقاس بعودة «لا قيمة».
  const { ["mihrab.appearance.customAccentColor"]: _, ...rest } = settings();
  writeFileSync(settingsPath, JSON.stringify(rest, null, 1), "utf8");
  await sleep(1500);
  // أغلقت؟ بتبويبها في المنضدة لا بهدف ‏webview: الهدفُ يبقى قليلًا بعد إغلاق اللوحة (قِيس).
  const tabOpen = () => cdp.evaluate(`[...document.querySelectorAll(".part.editor .tab")].some(t => (t.getAttribute("aria-label") || "").includes(${JSON.stringify("ألوانُ محراب")}))`);
  const inFrame = async (body) => {
    const open = await tabOpen();
    for (const wv of (await listTargets(PORT)).filter(t => /vscode-webview:/.test(t.url || ""))) {
      const inner = new CDP(wv.webSocketDebuggerUrl);
      try {
        await new Promise((res, rej) => { inner.ws.onopen = res; inner.ws.onerror = () => rej(new Error("WS فشل (webview)")); });
        inner.ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && inner._pend[m.id]) { inner._pend[m.id](m); delete inner._pend[m.id]; } };
        const r = await inner.evaluate(`(() => { const f = document.querySelector('iframe');
          const d = f && (f.contentDocument || (f.contentWindow && f.contentWindow.document));
          if (!d || !d.getElementById('area')) return null;
          const w = d.defaultView, $ = (id) => d.getElementById(id);
          return { ready: true, ...((${body})(d, w, $) || {}) }; })()`);
        if (r) return { open, ...r };
      } catch { /* هدفٌ يُغلَق الآن */ } finally { inner.close(); }
    }
    return { open, ready: false };
  };
  const waitFrame = async (want, ms = 20000) => {
    const t0 = Date.now();
    for (;;) { const r = await inFrame("() => ({})"); if (want(r)) return r; if (Date.now() - t0 > ms) return r; await sleep(500); }
  };
  // كلُّ فعلٍ في الصفحة يُقرّ ببلوغها: فعلٌ لم يبلغ إطارًا يُقال هنا لا في قياسٍ تالٍ يفشل بلا سبب.
  const act = async (tag, body) => {
    const r = await inFrame(body);
    if (!r.ready) bad(`${tag}: لم يبلغ الأداة`, JSON.stringify(r));
    return r;
  };
  const settingOf = async (k, want, ms = 10000) => {
    const t0 = Date.now();
    for (;;) { const v = settings()[k]; if (v === want || Date.now() - t0 > ms) return v; await sleep(300); }
  };
  const readChips = () => inFrame(`(d, w, $) => ({ darkHex: $('darkHex').textContent, lightHex: $('lightHex').textContent,
    note: $('note').textContent, lightNow: $('lightNow').textContent, darkNow: $('darkNow').textContent, result: $('resultLabel').textContent })`);
  const chipsFor = async (fit) => {
    let c = await readChips();
    for (let i = 0; i < 20 && c.lightHex !== fit.light; i++) { await sleep(500); c = await readChips(); }
    return c;
  };
  const open = async (tag) => {
    // أداةٌ أُغلقت للتوّ يبقى هدفُها قليلًا: يُنتظر زوالُه كي لا يُحسب «جاهزًا» ما سيُغلق.
    await waitFrame(x => !x.ready, 10000);
    // الأمرُ بعنوانه العربيّ: لا اسمَ إنجليزيًّا لأوامر محراب.
    if (!await runCommand(cdp, "لونٌ مخصَّصٌ للتطبيق")) { bad(`${tag}: لوحةُ الأوامر`, "لم تُفتح"); return false; }
    const r = await waitFrame(x => x.ready && x.open);
    if (!r.ready) { bad(`${tag}: الأداةُ تُفتح بالأمر`, JSON.stringify(r)); return false; }
    await sleep(800); // القياسُ الأوّلُ بلا تطبيق
    return true;
  };

  const raw0 = readFileSync(settingsPath, "utf8");
  if (!await open("[الأداة]")) return;
  const first = await inFrame(`(d, w, $) => ({ dir: d.documentElement.dir, lang: d.documentElement.lang,
    swatches: d.querySelectorAll('.swatch').length,
    pressed: [...d.querySelectorAll('.swatch[aria-checked="true"]')].map(b => b.getAttribute('aria-label')),
    hex: $('hex').value, light: d.body.classList.contains('vscode-light'), dropper: 'EyeDropper' in w, dropHidden: $('drop').hidden })`);
  if (first.dir === "rtl" && first.lang === "ar") ok("[الأداة] صفحةٌ عربيّةٌ يمينيّة"); else bad("[الأداة] الاتّجاه", JSON.stringify(first));
  if (first.swatches === A.ACCENTS.length && first.pressed.join() === teal.label && first.hex === teal.light) {
    ok("[الأداة] تبدأ من اللون الحاليّ بقيمة السمة المفتوحة", `${first.pressed} ${first.hex}`);
  } else bad("[الأداة] تبدأ من اللون الحاليّ", JSON.stringify(first));
  if (first.dropHidden === !first.dropper) ok("[الأداة] زرُّ القطّارة يظهر حيث يدعمها المضيفُ وحدَه", `EyeDropper=${first.dropper}`);
  else bad("[الأداة] زرُّ القطّارة", JSON.stringify(first));
  // الملفُّ نفسُه حرفًا بحرف: لا كتابةَ بقيمةٍ مساوية (ترتيبٌ أو مسافاتٌ تتغيّر).
  if (readFileSync(settingsPath, "utf8") === raw0) ok("[الأداة] فتحُها وحده لا يكتب شيئًا");
  else bad("[الأداة] فتحُها وحده لا يكتب شيئًا", readFileSync(settingsPath, "utf8").slice(0, 300));

  // اللونُ الجاهز: يعاين اللونَ نفسَه بقيمته المقيسة — لا كودَه لونًا مخصَّصًا يُقرَّب.
  await act("[الأداة · لازورديٌّ جاهز]", `(d) => { [...d.querySelectorAll('.swatch')].find(b => b.getAttribute('aria-label') === ${JSON.stringify(lapis.label)}).click(); }`);
  await expectState("[الأداة · لازورديٌّ جاهز]", lapis.light, A.THEMES.light);
  const s1 = settings();
  if (s1["mihrab.appearance.accentColor"] === "lapis" && !s1["mihrab.appearance.customAccentColor"]) ok("[الأداة] اللونُ الجاهزُ يُكتب معرّفُه لا كودُه");
  else bad("[الأداة] اللونُ الجاهزُ يُكتب معرّفُه", JSON.stringify(s1).slice(0, 300));

  // الكود: لونٌ مخصَّصٌ يُقرَّب، والأداةُ تعرض قيمتيه.
  await act("[الأداة · ‎#FF0000‎]", `(d, w, $) => { $('hex').value = '#FF0000'; $('hex').dispatchEvent(new w.Event('input')); }`);
  const red = A.resolveAccent("custom", "#FF0000");
  await expectState("[الأداة · ‎#FF0000‎ مكتوبًا]", red.light, A.THEMES.light);
  const chips = await chipsFor(red);
  if (chips.darkHex === red.dark && chips.lightHex === red.light && /^عُدِّل /.test(chips.note) && chips.result === "سيظهر هكذا"
      && chips.lightNow === "(الحاليّة)" && chips.darkNow === "") {
    ok("[الأداة] تعرض اللونَ في السمتين بعد تقريبه، والفاتحةُ الحاليّة", `${chips.darkHex} · ${chips.lightHex} — ${chips.note}`);
  } else bad("[الأداة] تعرض اللونَ في السمتين", JSON.stringify(chips));

  // ‏Enter على «إلغاء» لا يعتمد (والزرُّ لا يُضغط بحدثٍ مصطنع — فالأداةُ تبقى مفتوحة)، ثمّ ‏Escape يعيد كلَّ شيء.
  await act("[الأداة · ‏Enter على «إلغاء»]", `(d, w, $) => { $('cancel').focus(); $('cancel').dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); }`);
  await sleep(1500);
  const still = await inFrame("() => ({})"), sE = settings();
  if (still.ready && still.open && sE["mihrab.appearance.accentColor"] === "custom" && sE["mihrab.appearance.customAccentColor"] === "#FF0000") {
    ok("[الأداة] ‏Enter على «إلغاء» لا يعتمد ولا يُلغي");
  } else bad("[الأداة] ‏Enter على «إلغاء» لا يعتمد ولا يُلغي", JSON.stringify({ still, s: sE }).slice(0, 300));
  await act("[الأداة · ‏Escape]", `(d, w) => { d.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); }`);
  await expectState("[الأداة · ‏Escape]", teal.light, A.THEMES.light);
  // المعرّفُ يُعاد أوّلًا ثمّ تُمحى القيمةُ المخصَّصة: تُنتظر الثانية.
  await settingOf("mihrab.appearance.customAccentColor", undefined);
  const s2 = settings(), gone = await waitFrame(r => !r.open, 10000);
  if (!gone.open && s2["mihrab.appearance.accentColor"] === "teal" && !("mihrab.appearance.customAccentColor" in s2)) {
    ok("[الأداة] الإلغاءُ يغلقها ويعيد اللونَ السابقَ وقيمتَه المخصَّصة");
  } else bad("[الأداة] الإلغاءُ يعيد ما كان", JSON.stringify({ open: gone.open, s: s2 }).slice(0, 300));

  // الاعتماد: يبدأ من لونٍ مخصَّصٍ مكتوبٍ بحروفٍ صغيرة (يُعرض موحَّدًا ولا يُعاد كتابتُه)، ثمّ كودٌ آخرُ و«اعتماد».
  writeFileSync(settingsPath, JSON.stringify({ ...settings(), "mihrab.appearance.accentColor": "custom",
    "mihrab.appearance.customAccentColor": "#3a7bd5" }, null, 1), "utf8");
  const blue = A.resolveAccent("custom", "#3A7BD5");
  await expectState("[الأداة · ‎#3a7bd5‎ في الإعدادات]", blue.light, A.THEMES.light);
  const raw1 = readFileSync(settingsPath, "utf8");
  if (!await open("[الأداة · اعتماد]")) return;
  const start = await act("[الأداة · البداية المخصَّصة]", `(d, w, $) => ({ hex: $('hex').value,
    pressed: [...d.querySelectorAll('.swatch[aria-checked="true"]')].length })`);
  await sleep(1500);
  if (start.hex === "#3A7BD5" && start.pressed === 0 && readFileSync(settingsPath, "utf8") === raw1) {
    ok("[الأداة] تبدأ من اللون المخصَّص موحَّدًا ولا تكتب شيئًا", start.hex);
  } else bad("[الأداة] تبدأ من اللون المخصَّص", JSON.stringify({ start, raw: readFileSync(settingsPath, "utf8").slice(0, 300) }));
  await act("[الأداة · ‎C04080‎]", `(d, w, $) => { $('hex').value = 'C04080'; $('hex').dispatchEvent(new w.Event('input')); }`);
  const pink = A.resolveAccent("custom", "#C04080");
  const pc = await chipsFor(pink); // الاعتمادُ ينتظر التقريب: قبله الزرُّ معطَّل
  if (pc.lightHex !== pink.light) bad("[الأداة · ‎C04080‎] التقريبُ لم يصل", JSON.stringify(pc));
  await act("[الأداة · اعتماد]", `(d, w, $) => { $('accept').click(); }`);
  await expectState("[الأداة · اعتمادُ ‎#C04080‎]", pink.light, A.THEMES.light);
  await settingOf("mihrab.appearance.customAccentColor", "#C04080");
  const s3 = settings(), closed = await waitFrame(r => !r.open, 10000);
  if (!closed.open && s3["mihrab.appearance.accentColor"] === "custom" && s3["mihrab.appearance.customAccentColor"] === "#C04080") {
    ok("[الأداة] الاعتمادُ يكتب اللونَ ويغلقها");
  } else bad("[الأداة] الاعتمادُ يكتب اللون", JSON.stringify({ open: closed.open, s: s3 }).slice(0, 300));

  // [AC-03/04] المظهرُ في الأداة (القسم 6ب-2): الشفافيّةُ ‏85 تكتب الكثافةَ ‏50 فتصير البطاقةُ ‎15%‎، وتقول الأداةُ ما يُخفَّف من
  // التوهّج في كلّ سمة، و«مُصمَت» يُطفئ الزجاج، و‏Escape يعيد المظهرَ كلَّه؛ والاعتمادُ يكتب القوّةَ واللونَ معًا.
  await measurePickerLook(cdp, settingsPath, { inFrame, act, open, waitFrame, settingOf, settings });
  // ‏[9b] لونُ المحرّر في الأداة: أمرُه يفتحها عليه، وتعديلُ السمة الحاليّة يكتب المفتاحين صريحَين ويمحو القديم، و‏Escape يعيده.
  await measurePickerEditor(cdp, A, settingsPath, { inFrame, act, waitFrame, settingOf, settings });
  // ‏[AC-09] ما يكتبه المستخدمُ أعلى ‏workbench.colorCustomizations يظهر، والأداةُ تقوله، وحذفُه يعيد لونَ التطبيق.
  await measurePickerTop(cdp, A, settingsPath, { inFrame, act, open, settings });
}

/**
 * ‏[AC-09] ما كتبه المستخدمُ أعلى ‏workbench.colorCustomizations (السمةُ الفاتحة، ولونُ التطبيق ممّا قبلها، لا الفيروزيّ). الأداةُ
 * مفتوحةٌ أوّلًا بلا سطر؛ ثمّ شريطُ حالةٍ يُكتب بيده في الملفّ: يظهر الآن (بلا إعادة تشغيلٍ ولا تغييرِ لون)، ويُمحى لونُنا ونصُّه من
 * كتلة السمة، ويظهر السطرُ في الأداة المفتوحة. وحذفُه يعيد لونَ التطبيق ويُخفي السطر. والإغلاقُ والمحوُ في ‏finally، ويُنتظر
 * عودةُ لوننا: ما بعده لا يرث أداةً مفتوحةً ولا مفتاحًا (مراجعةُ الاختبارات).
 */
async function measurePickerTop(cdp, A, settingsPath, { inFrame, act, open, settings }) {
  const P = createRequire(import.meta.url)(join(ROOT, "extensions", "mihrab-welcome", "accent-picker.js"));
  const TOP = "#2E6B1F", CC = "workbench.colorCustomizations", LB = `[${THEMES[1]}]`, SB = "statusBar.background";
  const rgb = h => `rgb(${[1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(", ")})`;
  const block = () => (settings()[CC] || {})[LB] || {};
  const status = () => cdp.evaluate(`(() => { const s = document.querySelector(".part.statusbar"); return s && getComputedStyle(s).backgroundColor; })()`);
  const writeCC = (f) => { const s = settings(); writeFileSync(settingsPath, JSON.stringify({ ...s, [CC]: f(s[CC] || {}) }, null, 1), "utf8"); };
  const dropTop = (cc) => { const { [SB]: _, ...rest } = cc; return rest; };
  const until = async (f, ms = 15000) => { const t0 = Date.now(); for (;;) { const v = await f(); if (v || Date.now() - t0 > ms) return v; await sleep(500); } };
  const line = async () => { const x = await inFrame(`(d, w, $) => ({ text: $('accInfo').textContent, hidden: $('accInfo').hidden })`); return x.ready ? x : null; };
  let opened = false;
  try {
    if (!(SB in block())) { bad("[أعلى الملفّ] البداية", "لونُ التطبيق لا يكتب شريطَ الحالة: " + JSON.stringify(block()).slice(0, 200)); return; }
    if (!(opened = await open("[أعلى الملفّ · الأداة]"))) return;
    const l0 = await line();
    if (!(l0 && l0.hidden)) { bad("[أعلى الملفّ] الأداةُ بلا مفتاحٍ لا تقول شيئًا", JSON.stringify(l0)); return; }
    writeCC((cc) => ({ ...cc, [SB]: TOP }));
    const gone = await until(() => !(SB in block()) && !("statusBar.foreground" in block()));
    const st = await until(async () => ((await status()) === rgb(TOP) ? rgb(TOP) : null));
    if (gone && st) ok("[أعلى الملفّ] شريطُ حالةٍ كتبه المستخدمُ يظهر الآن، ولونُنا ونصُّه يُمحيان من كتلة السمة", st);
    else bad("[أعلى الملفّ] شريطُ حالةٍ كتبه المستخدم", JSON.stringify({ status: await status(), block: block() }).slice(0, 300));
    // ‏[AC-10] والجملةُ تليها ما تُرك للسمة من زوجه باسمه: نصُّه (‏statusBar.foreground) على الأقلّ.
    const want = P.COPY.accBlocked1.replace("{key}", SB) + " ";
    const shown = await until(async () => {
      const x = await line();
      return x && !x.hidden && x.text.startsWith(want) && x.text.includes("‎statusBar.foreground‎") ? x : null;
    });
    if (shown) ok("[أعلى الملفّ] الأداةُ المفتوحةُ تقول المفتاحَ حين يُكتب", shown.text);
    else { bad("[أعلى الملفّ] الأداةُ المفتوحةُ تقول المفتاح", JSON.stringify(await line())); return; }
    writeCC(dropTop);
    const hid = await until(async () => { const x = await line(); return x && x.hidden; });
    const back = await until(() => block()[SB]);
    const st2 = back && await until(async () => ((await status()) === rgb(back) ? rgb(back) : null));
    if (hid && st2) ok("[أعلى الملفّ] حذفُه والأداةُ مفتوحةٌ يعيد لونَ التطبيق ويُخفي السطر", st2);
    else bad("[أعلى الملفّ] حذفُه يعيد لونَ التطبيق", JSON.stringify({ hid, back, status: await status() }));
  } finally {
    if (opened) {
      await inFrame(`(d, w) => { d.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); }`);
      if (!await until(async () => !(await inFrame("() => ({})")).open, 10000)) bad("[أعلى الملفّ] ‏Escape يغلق الأداة", "بقيت مفتوحة");
    }
    if (SB in (settings()[CC] || {})) writeCC(dropTop);
    if (!await until(() => SB in block())) bad("[أعلى الملفّ] بعد المحو", "لم يَعُد لونُ التطبيق إلى شريط الحالة");
  }
}

/**
 * ‏[9b] لونُ المحرّر في أداة الالتقاط (السمةُ الفاتحة). القديمُ ‎#3A7BD5‎ مكتوب: الأمرُ يفتحها على المحرّر وسمةِ الفاتحة،
 * ويقول إنّ اللونَ من الإعداد القديم، ولا يكتب شيئًا. كودٌ للفاتحة يكتب الداكنةَ بالقديم (لا يتغيّر ما تراه) والفاتحةَ بالجديد
 * ويمحو القديم، وكتلةُ الفاتحة تحمل لونَه مقرَّبًا. و‏Escape يعيد القديمَ ويمحو المفتاحين. لا يُقاس المحرّرُ على الشاشة هنا:
 * تبويبُ الأداة أمامه (يقيسه measureEditorColor).
 */
async function measurePickerEditor(cdp, A, settingsPath, { inFrame, act, waitFrame, settingOf, settings }) {
  const ED = "mihrab.appearance.editorColor", D = ED + "Dark", L = ED + "Light", OLD = "#3A7BD5", NEW = "#EEF3E8";
  try {
    writeFileSync(settingsPath, JSON.stringify({ ...settings(), [ED]: OLD }, null, 1), "utf8");
    await sleep(2000);
    await waitFrame(x => !x.ready, 10000);
    // الملفُّ قبل الأمر: كتابةٌ عند الفتح نفسِه تُرى (قراءتُه بعد الفتح كانت تجعلها الأساس — مراجعةُ الاختبارات).
    const raw0 = readFileSync(settingsPath, "utf8");
    if (!await runCommand(cdp, "خلفيّة المحرّر لكلّ سمة")) { bad("[أداةُ المحرّر] لوحةُ الأوامر", "لم تُفتح"); return; }
    const r = await waitFrame(x => x.ready && x.open);
    if (!r.ready) { bad("[أداةُ المحرّر] الأمرُ يفتحها", JSON.stringify(r)); return; }
    await sleep(1500);
    const st = await act("[أداةُ المحرّر · البداية]", `(d, w, $) => ({ ed: !$('edBox').hidden, look: $('lookBox').hidden,
      presets: $('presetsBox').hidden, target: $('tgtEditor').getAttribute('aria-checked'), side: $('edLight').getAttribute('aria-checked'),
      hex: $('hex').value, lightHex: $('lightHex').textContent, lightTag: $('lightTag').textContent, title: $('title').textContent })`);
    if (st.ed && st.look && st.presets && st.target === "true" && st.side === "true" && st.hex === OLD && st.lightHex === A.fitEditor(OLD, A.THEMES.light) && st.lightTag === "(من الإعداد القديم)"
        && st.title === "اختر لونَ المحرّر") {
      ok("[أداةُ المحرّر] الأمرُ يفتحها على المحرّر والسمةِ الحاليّة، من الإعداد القديم", `${st.hex} · ${st.lightHex} ${st.lightTag}`);
    } else bad("[أداةُ المحرّر] البداية", JSON.stringify(st));
    await sleep(1000);
    if (readFileSync(settingsPath, "utf8") === raw0) ok("[أداةُ المحرّر] فتحُها وحده لا يكتب شيئًا");
    else bad("[أداةُ المحرّر] فتحُها وحده لا يكتب شيئًا", readFileSync(settingsPath, "utf8").slice(0, 300));
    await act("[أداةُ المحرّر · ‎#EEF3E8‎]", `(d, w, $) => { $('hex').value = '${NEW}'; $('hex').dispatchEvent(new w.Event('input')); }`);
    await settingOf(ED, undefined);
    const fitted = A.fitEditor(NEW, A.THEMES.light);
    let s1;
    for (let i = 0; i < 30; i++) { s1 = settings(); if (((s1["workbench.colorCustomizations"] || {})["[محراب الفاتحة]"] || {})["editor.background"] === fitted) break; await sleep(500); }
    const lb = ((s1["workbench.colorCustomizations"] || {})["[محراب الفاتحة]"] || {})["editor.background"];
    if (s1[D] === OLD && s1[L] === NEW && !(ED in s1) && lb === fitted) {
      ok("[أداةُ المحرّر] كودُ الفاتحة: المفتاحان صريحان (الداكنةُ بالقديم) والقديمُ يُمحى، وكتلتُها بلونه", `${s1[D]} · ${s1[L]} ⇐ ${lb}`);
    } else bad("[أداةُ المحرّر] كودُ الفاتحة", JSON.stringify({ d: s1[D], l: s1[L], legacy: s1[ED], lb, fitted }));
    await act("[أداةُ المحرّر · ‏Escape]", `(d, w) => { d.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); }`);
    await settingOf(L, undefined);
    const s2 = settings(), gone = await waitFrame(x => !x.open, 10000);
    if (!gone.open && s2[ED] === OLD && !(D in s2) && !(L in s2)) ok("[أداةُ المحرّر] ‏Escape يعيد القديمَ ويمحو المفتاحين");
    else bad("[أداةُ المحرّر] ‏Escape يعيد ما كان", JSON.stringify({ open: gone.open, legacy: s2[ED], d: s2[D], l: s2[L] }));
  } finally {
    const { [ED]: _a, [D]: _b, [L]: _c, ...rest } = settings();
    writeFileSync(settingsPath, JSON.stringify(rest, null, 1), "utf8");
    await sleep(1500);
  }
}

/**
 * [AC-03/04] المظهرُ في أداة الالتقاط (يبدأ بعد اعتماد ‎#C04080‎ في الفاتحة). القيمُ المنتظرةُ حرفيّة: ‏glowOf لـ‎#C04080‎ بكثافة ‏50
 * ‏‎62‎ في الفاتحة و‏‎84‎ في الداكنة (مقيسةٌ مرّةً وتُثبَّت — الحَكَمُ مستقلٌّ عن الشيفرة)، والبطاقةُ ‎15%‎ ثمّ ‎45%‎.
 * والمفاتيحُ تُمحى في ‏finally: ‏measureLook يبدأ من الافتراض ولو أخفق ما هنا.
 */
async function measurePickerLook(cdp, settingsPath, { inFrame, act, open, waitFrame, settingOf, settings }) {
  const OPACITY = "workbench.modernUIFrostedGlassOpacity", FROSTED = "workbench.modernUIFrostedGlass", GLOW = "mihrab.appearance.glowStrength";
  const SOLID_HINT = "بطاقاتٌ مُصمَتةٌ بلا شفافيّةٍ ولا توهّج — ولونُ التطبيق باقٍ في الحوافّ والأزرار وشريط الحالة.";
  const SOFT_85 = "يُخفَّف التوهّجُ ليبقى النصُّ مقروءًا: في الفاتحة 62٪، في الداكنة 84٪.";
  const card = `(() => { const sb = document.querySelector(".part.sidebar"), w = document.querySelector(".monaco-workbench");
    const c = sb ? getComputedStyle(sb, "::before").backgroundColor : ""; const inner = c.slice(c.indexOf("(") + 1, c.lastIndexOf(")"));
    return { alpha: inner.includes("/") ? +parseFloat(inner.split("/").pop()).toFixed(3) : c.startsWith("rgba") ? +parseFloat(inner.split(",").pop()).toFixed(3) : 1,
      frosted: w.classList.contains("modern-ui-frosted-glass") }; })()`;
  const cardIs = async (alpha, frosted) => {
    const t0 = Date.now();
    for (;;) {
      const g = await cdp.evaluate(card);
      if ((g.frosted === frosted && (alpha == null || Math.abs(g.alpha - alpha) < 0.006)) || Date.now() - t0 > 20000) return g;
      await sleep(400);
    }
  };
  const noteIs = async (want) => {
    let t;
    for (let i = 0; i < 20; i++) { t = (await inFrame(`(d, w, $) => ({ t: $('lookNote').textContent })`)).t; if (t === want) break; await sleep(500); }
    return t;
  };
  const slide = (id, v) => `(d, w, $) => { $('${id}').value = '${v}'; $('${id}').dispatchEvent(new w.Event('input')); }`;
  try {
    if (!await open("[الأداة · المظهر]")) return;
    const lk = await act("[الأداة · المظهر يبدأ]", `(d, w, $) => ({ glow: $('glow').value, clarity: $('clarity').value,
      glass: $('lookGlass').getAttribute('aria-checked'), dir: w.getComputedStyle($('clarity')).direction,
      reset: $('lookReset').hidden, info: $('lookInfo').textContent, link: !$('windowLink').hidden })`);
    if (lk.glow === "100" && lk.clarity === "55" && lk.glass === "true" && lk.dir === "rtl" && lk.reset && lk.info === ""
        && lk.link === ["win32", "darwin"].includes(process.platform)) {
      ok("[الأداة · المظهر] يبدأ من الإعدادات: زجاجٌ، وتوهّجٌ ‏100، وشفافيّةٌ ‏55 (‏135 − 80)، ورابطُ النافذة على ويندوز وماك");
    } else bad("[الأداة · المظهر] يبدأ من الإعدادات", JSON.stringify(lk));
    await act("[الأداة · الشفافيّة ‏85]", slide("clarity", 85));
    const op = await settingOf(OPACITY, 50), c85 = await cardIs(0.15, true);
    if (op === 50 && Math.abs(c85.alpha - 0.15) < 0.006) ok("[الأداة · المظهر] الشفافيّةُ ‏85 تكتب الكثافةَ ‏50 والبطاقةُ ‎15%‎", JSON.stringify(c85));
    else bad("[الأداة · المظهر] الشفافيّةُ ‏85", JSON.stringify({ op, c85 }));
    const note = await noteIs(SOFT_85);
    if (note === SOFT_85) ok("[الأداة · المظهر] تقول ما يُخفَّف من التوهّج في كلّ سمة — الحاليّةُ أوّلًا", note);
    else bad("[الأداة · المظهر] ما يُخفَّف من التوهّج", JSON.stringify({ note, want: SOFT_85 }));
    await act("[الأداة · مُصمَت]", `(d, w, $) => { $('lookSolid').click(); }`);
    const fr = await settingOf(FROSTED, false), solid = await cardIs(null, false), hint = await noteIs(SOLID_HINT);
    const dis = await inFrame(`(d, w, $) => ({ glow: $('glow').disabled, clarity: $('clarity').disabled })`);
    if (fr === false && solid.frosted === false && dis.glow && dis.clarity && hint === SOLID_HINT) ok("[الأداة · المظهر] «مُصمَت» يُطفئ الزجاجَ والمنزلقين ويقول ذلك");
    else bad("[الأداة · المظهر] «مُصمَت»", JSON.stringify({ fr, solid, dis, hint }));
    await act("[الأداة · المظهر · ‏Escape]", `(d, w) => { d.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); }`);
    await settingOf(OPACITY, undefined);
    await settingOf(FROSTED, undefined);
    const back = await cardIs(0.45, true), s4 = settings();
    if (!(OPACITY in s4) && !(FROSTED in s4) && back.frosted && Math.abs(back.alpha - 0.45) < 0.006) {
      ok("[الأداة · المظهر] الإلغاءُ يعيد المظهرَ كلَّه: لا مفتاحَ يبقى، والبطاقةُ ‎45%‎");
    } else bad("[الأداة · المظهر] الإلغاءُ يعيد المظهر", JSON.stringify({ back, s: s4 }).slice(0, 300));
    // الاعتماد: قوّةٌ ‏40 ولونٌ آخر معًا — الإلغاءُ كان يمحو الاثنين، فبقاؤهما بعد الإغلاق يميّز الاعتماد.
    if (!await open("[الأداة · المظهر · اعتماد]")) return;
    await act("[الأداة · قوّةُ ‏40]", slide("glow", 40));
    await act("[الأداة · ‎#3A7BD5‎]", `(d, w, $) => { $('hex').value = '#3A7BD5'; $('hex').dispatchEvent(new w.Event('input')); }`);
    await settingOf("mihrab.appearance.customAccentColor", "#3A7BD5");
    await act("[الأداة · المظهر · اعتماد]", `(d, w, $) => { $('accept').click(); }`);
    const shut = await waitFrame(r => !r.open, 10000);
    await sleep(1500);
    const s5 = settings();
    if (!shut.open && s5[GLOW] === 40 && !(OPACITY in s5) && s5["mihrab.appearance.customAccentColor"] === "#3A7BD5") {
      ok("[الأداة · المظهر] الاعتمادُ يُبقي القوّةَ ‏40 واللونَ بعد الإغلاق، ولا يمسّ ما لم يتغيّر");
    } else bad("[الأداة · المظهر] الاعتمادُ يكتب القوّةَ واللون", JSON.stringify({ open: shut.open, s: s5 }).slice(0, 300));
  } finally {
    // ‏measureLook يبدأ من الافتراض، واللونُ الذي يقيسه ‎#C04080‎.
    const { [GLOW]: _g, [OPACITY]: _o, [FROSTED]: _f, ...rest } = settings();
    writeFileSync(settingsPath, JSON.stringify({ ...rest, "mihrab.appearance.accentColor": "custom", "mihrab.appearance.customAccentColor": "#C04080" }, null, 1), "utf8");
    await sleep(1500);
  }
}

/**
 * [AC-03/04] مظهرُ الزجاج في التطبيق نفسِه، باللون المخصَّص من الأداة: كثافةٌ ‏50 تجعل البطاقاتِ ‎15%‎ ويكتب الامتدادُ
 * توهّجًا مخفَّفًا **يُرسَم في ركن القشرة** (شفافيّةُ أوّل توقّفٍ في التدرّج = ‎0.55‎ × شفافيّةِ اللون المكتوب)، في الفاتحة
 * ثمّ في الداكنة؛ وقوّةٌ يختارها المستخدمُ تُكتب كما هي؛ وبلا زجاجٍ لا توهّج؛ والعودةُ إلى الافتراض تمحو ما كتبه.
 * القيمُ المنتظرة من الوحدة نفسِها (وحارسُ L0 ‏_accent_look حَكَمُها المستقلّ). (توهّجُ النافذة غير النشطة لا يُقاس هنا:
 * المنبعُ يعلّمها من حدث ‏blur في النافذة نفسِها، وCDP لا يُطلقه — ومعادلتُه في الورقة والنموذج يحرسهما L0.)
 */
async function measureLook(cdp, A, settingsPath, setKey, accentId, hex) {
  const settings = () => JSON.parse(readFileSync(settingsPath, "utf8"));
  const blockOf = (t) => ((settings()["workbench.colorCustomizations"] || {})[`[${A.THEMES[t].label}]`] || {});
  const del = (k) => { const { [k]: _, ...rest } = settings(); writeFileSync(settingsPath, JSON.stringify(rest, null, 1), "utf8"); };
  const want = (t, op, g, frosted = true) => A.desiredBlocks(accentId, hex, A.lookOf(frosted, op, g))[`[${A.THEMES[t].label}]`]?.["mihrab.glassGlow"];
  // ما تراه الورقة: لونُ التوهّج المحسوب، وأوّلُ توقّفٍ في توهّج الركن العلويّ (المرسوم)، وكثافةُ بطاقة الشريط، والبوّابة.
  // (بلا تعابيرَ نمطيّة: القالبُ يأكل خطوطَها المائلة.) والشفافيّةُ كما يكتبها المتصفّح: ‏color(srgb r g b / a) أو ‏rgba(…, a).
  const read = `(() => { const w = document.querySelector(".monaco-workbench"), sb = document.querySelector(".part.sidebar");
    const grid = document.querySelector(".monaco-workbench > .monaco-grid-view");
    const alphaOf = (c) => { if (!c) return null; const inner = c.slice(c.indexOf("(") + 1, c.lastIndexOf(")"));
      return inner.includes("/") ? parseFloat(inner.split("/").pop()) : c.startsWith("rgba") ? parseFloat(inner.split(",").pop()) : 1; };
    const bg = sb ? getComputedStyle(sb, "::before").backgroundColor : "";
    const img = grid ? getComputedStyle(grid).backgroundImage : "";
    const i = img.indexOf("color("), j = i < 0 ? -1 : img.indexOf(")", i);
    const stop = i < 0 ? (img.startsWith("radial") ? img.slice(img.indexOf("rgba("), img.indexOf(")", img.indexOf("rgba(")) + 1) : "") : img.slice(i, j + 1);
    const r = (x) => x == null ? null : +x.toFixed(3);
    const shadows = sb ? getComputedStyle(sb, "::before").boxShadow.split(" inset") : [];
    return { glow: getComputedStyle(w).getPropertyValue("--vscode-mihrab-glassGlow").trim().toUpperCase(),
      alpha: r(alphaOf(bg)), stop: r(alphaOf(stop)), ring: shadows.length > 2 ? r(alphaOf(shadows[1])) : null,
      frosted: w.classList.contains("modern-ui-frosted-glass"), inactive: !!document.querySelector(".part.titlebar.inactive") }; })()`;
  // [AC-03] إطارُ البطاقة مرسومٌ فعلًا على طبقتها (الظلُّ الداخليّ الثاني) بشفافيّة الورقة لكلّ سمة؛ وحَكَمُ تباينه L0.
  const RING = { light: 0.3, dark: 0.2 };
  // المتغيّرُ يكتبه المنبع ‏rgba(r, g, b, a) بشفافيّةٍ مقرَّبةٍ إلى منزلتين، أو ‏#RRGGBB معتمًا: يُقارَن باللون المكتوب قناةً قناة.
  const channels = (css) => {
    if (css.startsWith("#")) return [1, 3, 5].map(i => parseInt(css.slice(i, i + 2), 16)).concat(css.length > 7 ? parseInt(css.slice(7, 9), 16) / 255 : 1);
    const n = css.slice(css.indexOf("(") + 1, css.lastIndexOf(")")).split(",").map(parseFloat);
    return n.length >= 3 ? [n[0], n[1], n[2], n[3] ?? 1] : null;
  };
  const same = (css, hexA) => {
    const g = channels(css), w = channels(hexA);
    return !!g && g.slice(0, 3).every((x, i) => x === w[i]) && Math.abs(g[3] - w[3]) < 0.006;
  };
  const step = async (tag, t, glow, alpha, frosted = true) => {
    // ذروةُ الركن العلويّ: ‏teal في النافذة النشطة و‏tealInactive في غيرها (الورقةُ تُخفت توهّجَ النافذة الخلفيّة) — والمسبارُ
    // لا يُظهر النافذةَ فوق عمل المستخدم، فقد لا تكون نشطة (قِيس: ‏0.186 = 0.341 × 0.3/0.55 حين لم تُعطَ التركيز).
    const peakOf = (got) => glow ? (got.inactive ? A.MODEL.glass.tealInactive : A.MODEL.glass.teal) * +(channels(glow)[3]).toFixed(2) : null;
    const good = (got) => (blockOf(t)["mihrab.glassGlow"] || undefined) === glow && got.frosted === frosted
      && (!glow || (same(got.glow, glow) && Math.abs(got.stop - peakOf(got)) < 0.006))
      && (alpha == null || Math.abs(got.alpha - alpha) < 0.006)
      && (!frosted || Math.abs(got.ring - RING[t]) < 0.006);
    const t0 = Date.now();
    let got;
    for (;;) {
      got = await cdp.evaluate(read);
      if (good(got) || Date.now() - t0 > 30000) break;
      await sleep(500);
    }
    if (good(got)) ok(tag, `${glow || "بلا توهّجٍ مكتوب"} · ركنٌ ${got.stop}${got.inactive ? " (نافذةٌ غيرُ نشطة)" : ""} · كثافة ${got.alpha} · إطار ${got.ring}`);
    else bad(tag, JSON.stringify({ fileGlow: blockOf(t)["mihrab.glassGlow"], want: glow, peak: got && peakOf(got), got }));
  };
  try {
    await step("[المظهر] الافتراض: لا توهّجَ مكتوب، والبطاقةُ ‎45%‎", "light", undefined, 0.45);
    setKey("workbench.modernUIFrostedGlassOpacity", 50);
    await step("[المظهر · الفاتحة] كثافةٌ ‏50: البطاقةُ ‎15%‎ والتوهّجُ المخفَّفُ يُكتب ويُرسَم في الركن", "light", want("light", 50, 100), 0.15);
    setKey("mihrab.appearance.glowStrength", 40);
    await step("[المظهر] قوّةُ ‏40: تُكتب كما هي (أخفُّ من الحدّ)", "light", want("light", 50, 40), 0.15);
    del("mihrab.appearance.glowStrength");
    setKey("workbench.colorTheme", THEMES[0]);
    await step("[المظهر · الداكنة] كثافةٌ ‏50: التوهّجُ المخفَّفُ بقدر الداكنة يُكتب ويُرسَم", "dark", want("dark", 50, 100), 0.15);
    setKey("workbench.modernUIFrostedGlass", false);
    await step("[المظهر] بلا زجاج: لا توهّجَ يُكتب، والبوّابةُ مطفأة", "dark", undefined, null, false);
  } finally {
    del("workbench.modernUIFrostedGlass");
    del("mihrab.appearance.glowStrength");
    del("workbench.modernUIFrostedGlassOpacity");
  }
  await step("[المظهر] العودةُ إلى الافتراض تمحو ما كتبه", "dark", undefined, 0.45);
}

/**
 * [AC-06] لونُ المحرّر: يُقرَّب لكلّ سمةٍ (‏fitEditor) ويُرسَم على المحرّر نفسِه وعلى سطره الحاليّ، ويبقى المحرّرُ مُصمَتًا،
 * وإفراغُه يعيد لونَ السمة في السمتين. يُقرأ ما يرسمه Monaco: خلفيّةُ ‏.monaco-editor وطبقةُ السطر الحاليّ (‏.current-line) — لا
 * المتغيّرات. والسطرُ الحاليُّ المتوقَّعُ يُحسب هنا بفرق السمة قناةً قناة، لا بدالّة الامتداد (مراجعةُ الاختبارات).
 * ‏[9b] ولكلّ سمةٍ لونُها: إعدادُ الداكنة يغلب القديمَ فيها والفاتحةُ تبقى عليه، ثمّ لونان مختلفان كلٌّ في سمته.
 */
async function measureEditorColor(cdp, A, settingsPath, setKey) {
  const PICK = "#3A7BD5", OWN_DARK = "#1A1430", OWN_LIGHT = "#EEF3E8";
  const del = (k) => { const { [k]: _, ...rest } = JSON.parse(readFileSync(settingsPath, "utf8")); writeFileSync(settingsPath, JSON.stringify(rest, null, 1), "utf8"); };
  const ch = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const rgb = h => `rgb(${ch(h).join(", ")})`;
  const lineOf = (editor, theme) => { const e0 = ch(theme.editor), h0 = ch(theme.lineHighlight);
    return `rgb(${ch(editor).map((v, i) => Math.min(255, Math.max(0, v + h0[i] - e0[i]))).join(", ")})`; };
  const read = `(() => { const ed = document.querySelector(".part.editor .editor-group-container.active .monaco-editor");
    const line = ed && [...ed.querySelectorAll(".view-overlays .current-line")].map(e => getComputedStyle(e).backgroundColor)
      .find(c => c && c !== "rgba(0, 0, 0, 0)" && c !== "transparent");
    return { bg: ed && getComputedStyle(ed).backgroundColor, line: line || null }; })()`;
  const expect = async (tag, theme, editor) => {
    const want = { bg: rgb(editor), line: lineOf(editor, theme) };
    const good = (g) => g.bg === want.bg && g.line === want.line;
    let got;
    for (const t0 = Date.now(); ; await sleep(500)) {
      got = await cdp.evaluate(read);
      if (good(got) || Date.now() - t0 > 30000) break;
    }
    if (good(got)) ok(tag, `${got.bg} · السطرُ الحاليّ ${got.line}`);
    else bad(tag, JSON.stringify({ got, want }));
  };
  // الملفُّ في المقدّمة: تبويبُ «مثال.txt» إن لم يكن نشطًا.
  // بأحداث الفأرة في الصفحة لا ‏activateTab: ذاك يُظهر النافذةَ فوق عمل المستخدم. والتبويبُ يُفتح على ‏mousedown (‏tabsTitleControl).
  await cdp.evaluate(`(() => { const t = [...document.querySelectorAll(".part.editor .tab")].find(x => (x.getAttribute("aria-label") || "").includes("مثال"));
    if (!t) return false; for (const type of ["pointerdown", "mousedown", "pointerup", "mouseup", "click"]) t.dispatchEvent(new (type.startsWith("pointer") ? PointerEvent : MouseEvent)(type, { bubbles: true, button: 0 }));
    return true; })()`);
  await waitFor(cdp, `!!document.querySelector(".part.editor .editor-group-container.active .monaco-editor")`, 15000);
  try {
    setKey("workbench.colorTheme", THEMES[0]);
    setKey("mihrab.appearance.editorColor", PICK);
    const dark = A.fitEditor(PICK, A.THEMES.dark), light = A.fitEditor(PICK, A.THEMES.light);
    await expect(`[المحرّر · الداكنة] ‏${PICK} يُقرَّب إلى ${dark} مُصمَتًا، والسطرُ الحاليُّ يتبعه`, A.THEMES.dark, dark);
    setKey("workbench.colorTheme", THEMES[1]);
    await expect(`[المحرّر · الفاتحة] ‏${PICK} يُقرَّب إلى ${light}`, A.THEMES.light, light);
    // ‏[9b] كلُّ خطوةٍ تنتظر لونًا غيرَ الظاهر قبلها (مراجعتا الشيفرة والاختبارات): ما يُقاس بلا تغييرٍ ينجح قبل أن يُطبَّق شيء.
    // إعدادُ الداكنة وحده: يغلب القديمَ في الداكنة (يثبت أنّ التطبيقَ جرى)، ثمّ الفاتحةُ ما زالت على القديم.
    const ownDark = A.fitEditor(OWN_DARK, A.THEMES.dark), ownLight = A.fitEditor(OWN_LIGHT, A.THEMES.light);
    setKey("mihrab.appearance.editorColorDark", OWN_DARK);
    setKey("workbench.colorTheme", THEMES[0]);
    await expect(`[المحرّر · الداكنة] إعدادُ الداكنة ${OWN_DARK} يغلب القديم: ${ownDark}`, A.THEMES.dark, ownDark);
    setKey("workbench.colorTheme", THEMES[1]);
    await expect(`[المحرّر · الفاتحة] إعدادُ الداكنة وحده: الفاتحةُ تبقى على القديم ${light}`, A.THEMES.light, light);
    // ولونان مختلفان بلا القديم: الفاتحةُ بلونها (يثبت التطبيق)، ثمّ الداكنةُ ما زالت بلونها بعد حذف القديم.
    del("mihrab.appearance.editorColor");
    setKey("mihrab.appearance.editorColorLight", OWN_LIGHT);
    await expect(`[المحرّر · الفاتحة] لونُ الفاتحة ${OWN_LIGHT} في سمته: ${ownLight}`, A.THEMES.light, ownLight);
    setKey("workbench.colorTheme", THEMES[0]);
    await expect(`[المحرّر · الداكنة] لونُ الداكنة ${ownDark} بعد حذف القديم`, A.THEMES.dark, ownDark);
  } finally {
    for (const k of ["editorColor", "editorColorDark", "editorColorLight"]) del("mihrab.appearance." + k);
  }
  setKey("workbench.colorTheme", THEMES[0]);
  await expect("[المحرّر · الداكنة] إفراغُ اللون يعيد محرّرَ السمة", A.THEMES.dark, A.THEMES.dark.editor);
  setKey("workbench.colorTheme", THEMES[1]);
  await expect("[المحرّر · الفاتحة] إفراغُ اللون يعيد محرّرَ السمة", A.THEMES.light, A.THEMES.light.editor);
  setKey("workbench.colorTheme", THEMES[0]);
}

async function measureAccent() {
  console.log("── لونُ التطبيق ──");
  const A = createRequire(import.meta.url)(join(ROOT, "extensions", "mihrab-welcome", "accent-color.js"));
  const amber = A.ACCENTS.find(a => a.id === "amber"), teal = A.ACCENTS.find(a => a.id === "teal");
  const USER_STATUS = "#7A2E8C";
  const tmp = mkdtempSync(join(tmpdir(), "mihrab-glass-"));
  const userData = join(tmp, "user-data"), ws = join(tmp, "مجلّد");
  mkdirSync(join(userData, "User"), { recursive: true });
  mkdirSync(ws, { recursive: true });
  writeFileSync(join(ws, "مثال.txt"), "x\n", "utf8");
  const settingsPath = join(userData, "User", "settings.json");
  writeFileSync(settingsPath, JSON.stringify({ "workbench.experimental.modernUI": true, "workbench.experimental.modernUIEditorTabStyle": "pill",
    "workbench.colorTheme": THEMES[0], "workbench.startupEditor": "none", "window.restoreWindows": "none",
    "telemetry.telemetryLevel": "off", "update.mode": "none", "mihrab.appearance.accentColor": "amber",
    // نموذجُ المظهر (‏measureLook) نموذجُ النافذة المُصمَتة: كثافةُ البطاقات تتبع «كثافةَ الزجاج» ‎15–65%‎. وفي النافذة التي يُرى ما
    // خلفها ترفعها أرضيّةٌ إلى ‎75%‎ — تقيسها جولةُ ‏window [AC-05].
    "mihrab.appearance.windowBackdrop": "none",
    "workbench.colorCustomizations": { [`[${THEMES[0]}]`]: { "statusBar.background": USER_STATUS } } }, null, 1), "utf8");
  // الامتدادُ يكتب في الملفّ نفسِه: كلُّ تعديلٍ هنا يقرؤه أوّلًا فلا يدهس ما كتبه.
  const setKey = (k, v) => writeFileSync(settingsPath, JSON.stringify({ ...JSON.parse(readFileSync(settingsPath, "utf8")), [k]: v }, null, 1), "utf8");
  const proc = spawn(EXE, [`--user-data-dir=${userData}`, "--skip-release-notes", "--disable-updates", "--disable-workspace-trust",
    `--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", ws, join(ws, "مثال.txt")], { detached: false, stdio: "ignore", env: cleanEnv() });
  const rgb = h => `rgb(${[1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(", ")})`;
  // الحبّةُ يرسمها ‏.tab-fill: خلفيّةُ ‏.tab نفسِها شفّافةٌ بـ‏!important في المنبع (‏modernUI/browser/media/tabs.css).
  const read = `(() => { const w = document.querySelector(".monaco-workbench");
    const fill = document.querySelector(".part.editor .editor-group-container.active .tabs-container > .tab.active > .tab-fill");
    const sb = document.querySelector(".part.statusbar");
    // وحافّةُ الحبّة العليا: المنبعُ يرسم ‏tab.activeBorderTop خطًّا فوق الحبّة **إن كان تخصيصًا** لا لونَ سمة
    // (‏modernTabColorCustomizations.ts) — والفيروزيُّ لونُ سمةٍ بلا خطّ؛ فلونٌ آخرُ يجب ألّا يضيف خطًّا.
    const tab = fill && fill.parentElement, ts = tab && getComputedStyle(tab);
    const top = ts && (parseFloat(ts.borderTopWidth) > 0 && ts.borderTopStyle !== "none" && !/rgba\\(.*, 0\\)$|transparent/.test(ts.borderTopColor) ? ts.borderTopColor : "none");
    return { focus: getComputedStyle(w).getPropertyValue("--vscode-focusBorder").trim().toUpperCase(),
      tab: fill && getComputedStyle(fill).backgroundColor, status: sb && getComputedStyle(sb).backgroundColor, top }; })()`;
  const expectState = async (tag, accent, theme, status = accent) => {
    const want = { focus: accent.toUpperCase(), tab: rgb(A.tabPillOf(accent, theme)), status: rgb(status), top: "none" };
    await waitFor(cdp, `(${read}).focus === ${JSON.stringify(want.focus)}`, 30000);
    await sleep(1000);
    const got = await cdp.evaluate(read);
    for (const k of Object.keys(want)) {
      if (got[k] === want[k]) ok(`${tag}: ${k}`, got[k]);
      else bad(`${tag}: ${k}`, `${got[k]} ≠ ${want[k]}`);
    }
  };
  let cdp;
  try {
    cdp = await attach();
    if (!await waitFor(cdp, `!!document.querySelector(".part.editor .tab.active")`)) throw new Error("لم تكتمل المنضدة");
    await expectState(`[كهرمانيّ · ${THEMES[0]}]`, amber.dark, A.THEMES.dark, USER_STATUS);
    const darkBlock = () => (JSON.parse(readFileSync(settingsPath, "utf8"))["workbench.colorCustomizations"] || {})[`[${THEMES[0]}]`] || {};
    if (!("statusBar.foreground" in darkBlock()) && darkBlock()["statusBar.background"] === USER_STATUS) {
      ok("خلفيّةُ شريط الحالة التي كتبها المستخدمُ باقية، ونصُّها لا يُكتب فوقها");
    } else bad("خلفيّةُ شريط الحالة التي كتبها المستخدم", JSON.stringify(darkBlock()).slice(0, 200));
    setKey("workbench.colorTheme", THEMES[1]);
    await expectState(`[كهرمانيّ · ${THEMES[1]}]`, amber.light, A.THEMES.light);
    setKey("mihrab.appearance.customAccentColor", "#FF0000");
    setKey("mihrab.appearance.accentColor", "custom");
    await expectState(`[مخصَّص ‎#FF0000‎ مقرَّبًا · ${THEMES[1]}]`, A.fitAccent("#FF0000", A.THEMES.light), A.THEMES.light);
    setKey("mihrab.appearance.accentColor", "teal");
    await expectState(`[الفيروزيّ · ${THEMES[1]}]`, teal.light, A.THEMES.light);
    const left = JSON.parse(readFileSync(settingsPath, "utf8"))["workbench.colorCustomizations"];
    const userOnly = { [`[${THEMES[0]}]`]: { "statusBar.background": USER_STATUS } };
    if (JSON.stringify(left) === JSON.stringify(userOnly)) ok("العودةُ إلى الفيروزيّ لا تُبقي إلّا ما كتبه المستخدم");
    else bad("العودةُ إلى الفيروزيّ لا تُبقي إلّا ما كتبه المستخدم", JSON.stringify(left).slice(0, 200));
    await measurePicker(cdp, A, settingsPath, expectState);
    await measureLook(cdp, A, settingsPath, setKey, "custom", "#C04080");
    await measureEditorColor(cdp, A, settingsPath, setKey);
    cdp.close();
  } finally {
    if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
    else try { proc.kill(); } catch { /* */ }
    await sleep(2500);
    if (!KEEP) try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ }
  }
}

/**
 * [AC-05] نافذةٌ يُرى ما خلفها (القسم 8) — يُقاس على ويندوز وحده (وعلى ماك لا مِجَسَّ حيًّا بعد ‏[MAC-02]): الرقعةُ تُنشئ النافذةَ بزجاج النظام (‏blur، الافتراض) أو شفّافةً
 * (‏clear، اختيار)، والورقةُ تُشفّ القشرةَ وحدها وتحمي البطاقات. وما لا تراه الصفحةُ عن نافذتها يُسأل عنه مديرُ النوافذ
 * (‏tests/runtime/window_probe.ps1) بلا إظهارها فوق نوافذ المستخدم: إطارُها (‏thickFrame) وحوافُّها (‏WM_NCHITTEST)، وتكبيرُها
 * وإرجاعُها، والشاشةُ الكاملةُ تدخل **وتخرج** (كانت «صافية» تحبس فيها — Electron يحاكيها فلا يعرفها)، والشفافيّةُ تبقى بعد
 * تبديل السمة (يحفظ المنبعُ الألوانَ فكان يعيدها مُصمَتة). و«صافية» بلا إطارٍ يُسحَب — قيدُ Electron الموثَّق يُقال ولا يُخفى.
 * والشفافيّةُ المركَّبةُ نفسُها بالبكسل في «صافية» (‏--foreground وحده: محرابُ فوق عمل المستخدم ثوانيَ، ولونان خلفه): الفجوةُ ‎20%‎
 * (قِيس ‎19.2%‎)، وبطاقةُ الشريط ≤ ‎5%‎، والمحرّرُ ‎0‎. و«مموَّهة» يُسأل مديرُ النوافذ عن مادّتها (‏Acrylic) — بلا إظهارها.
 */
async function measureWindow() {
  console.log("── نافذةٌ يُرى ما خلفها ──");
  if (process.platform !== "win32") { console.log("    ⏭️  ويندوز وحده"); return; }
  const PS = join(ROOT, "tests", "runtime", "window_probe.ps1");
  const cases = [
    { tag: "الافتراض (مموَّهة)", theme: THEMES[1], extra: {}, mode: "blur", frame: true, switchTo: THEMES[0] },
    { tag: "صافية", theme: THEMES[0], extra: { "mihrab.appearance.windowBackdrop": "clear" }, mode: "clear", frame: false, switchTo: THEMES[1] },
    { tag: "بلا شفافيّة", theme: THEMES[0], extra: { "mihrab.appearance.windowBackdrop": "none" }, mode: "", frame: true },
  ];
  for (const c of cases) {
    const tmp = mkdtempSync(join(tmpdir(), "mihrab-window-"));
    const userData = join(tmp, "user-data"), ws = join(tmp, "مجلّد");
    mkdirSync(join(userData, "User"), { recursive: true });
    mkdirSync(ws, { recursive: true });
    writeFileSync(join(ws, "مثال.txt"), "x\n", "utf8");
    const settingsPath = join(userData, "User", "settings.json");
    writeFileSync(settingsPath, JSON.stringify({ "workbench.experimental.modernUI": true, "workbench.colorTheme": c.theme,
      "workbench.startupEditor": "none", "window.restoreWindows": "none", "telemetry.telemetryLevel": "off", "update.mode": "none", ...c.extra }, null, 1), "utf8");
    const proc = spawn(EXE, [`--user-data-dir=${userData}`, "--skip-release-notes", "--disable-updates", "--disable-workspace-trust",
      `--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", ws, join(ws, "مثال.txt")], { detached: false, stdio: "ignore", env: cleanEnv() });
    const probe = (op, more = []) => {
      const r = spawnSync("powershell", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS, "-ProcessId", String(proc.pid), "-Op", op, ...more], { encoding: "utf8", timeout: 60000 });
      if (r.status !== 0) throw new Error(`مِجَسُّ النافذة (${op}): ${(r.stderr || r.stdout || "").slice(0, 300)}`);
      return JSON.parse(r.stdout.trim());
    };
    const want = c.mode ? { shell: 0.8, card: 0.75, gap: 0.2, side: 0.05 } : { shell: 1, card: 0.45, gap: 0, side: 0 };
    const near = (x, y, tol = 0.006) => x != null && Math.abs(x - y) <= tol;
    const read = `(() => { const alphaOf = (c) => { if (!c) return null; const inner = c.slice(c.indexOf("(") + 1, c.lastIndexOf(")"));
        return inner.includes("/") ? parseFloat(inner.split("/").pop()) : c.startsWith("rgba") ? parseFloat(inner.split(",").pop()) : 1; };
      const w = document.querySelector(".monaco-workbench"), sb = document.querySelector(".part.sidebar"), ed = document.querySelector(".part.editor");
      const grid = document.querySelector(".monaco-workbench > .monaco-grid-view");
      const r = (e) => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
      return { mode: getComputedStyle(document.documentElement).getPropertyValue("--mihrab-window-backdrop").trim(),
        shell: alphaOf(getComputedStyle(w).backgroundColor), grid: alphaOf(getComputedStyle(grid).backgroundColor),
        card: alphaOf(getComputedStyle(sb, "::before").backgroundColor), fs: w.classList.contains("fullscreen"),
        page: Math.max(alphaOf(getComputedStyle(document.documentElement).backgroundColor), alphaOf(getComputedStyle(document.body).backgroundColor)),
        dpr: devicePixelRatio, side: r(sb), editor: r(ed) }; })()`;
    let cdp;
    const pageCheck = async (tag) => {
      // و‏html وbody شفّافان حيث يُرى ما خلف النافذة (يحقنهما ‏mihrabBackdropCss) — وإلّا غطّى لونُ الصفحة ما خلف القشرة.
      const good = (p) => p.mode === c.mode && near(p.shell, want.shell) && near(p.card, want.card) && (!c.mode || (p.grid === 0 && p.page === 0));
      // تحت الحِمل تُقرأ الصفحةُ قبل أن تسري ورقةُ الزجاج (قِيس: القشرةُ ‎1‎ والنوعُ مُعلَمٌ بعد ‎3‎ ثوانٍ) — فتُنتظَر حتّى ‎10‎ ثوانٍ، والحكمُ لآخر قراءة.
      let page = await cdp.evaluate(read);
      for (let t = Date.now(); !good(page) && Date.now() - t < 10000; page = await cdp.evaluate(read)) await sleep(500);
      if (good(page))
        ok(`${tag} الصفحة: النوعُ «${c.mode || "بلا"}»، والقشرةُ ${page.shell}، والبطاقةُ ${page.card}${c.mode ? "، وhtml وbody شفّافان" : ""}`);
      else bad(`${tag} الصفحة`, JSON.stringify({ got: page, want: { mode: c.mode, ...want } }));
      return page;
    };
    // الشفافيّةُ المركَّبةُ بالبكسل: لونان خلف النافذة، والفرقُ بين اللقطتين ÷ فرقِهما. النقاط: الفجوةُ بين الشريط والمحرّر عند ثلث
    // الارتفاع (لا منتصفِه: هناك نقاطُ مقبض التحجيم — قِيس ‎8%‎ بدل ‎20%‎؛ وبعيدًا عن التوهّجات في الأركان)، ووسطُ قائمة الشريط الفارغ
    // (لا رؤوسَ الأقسام المطويّة في أسفله: أكثفُ — قِيس ‎0‎)، ووسطُ المحرّر.
    const composite = async (tag) => {
      // ‏blur: زجاجُ النظام يموّه ما خلفه ويصبغه ويخبّئه — فرقُ لونين خلفه لا يقيسه (قِيس: ‎0‎ ومادّتُه ظاهرة)؛ فيُسأل مديرُ النوافذ عن مادّتها.
      if (c.mode === "blur") {
        const b = probe("info").backdrop;
        if (b === 3) ok(tag.replace("بالبكسل", "مادّةُ النظام"), "Acrylic (‏DWMWA_SYSTEMBACKDROP_TYPE = 3)");
        else bad(tag.replace("بالبكسل", "مادّةُ النظام"), `${b} لا 3 (Acrylic)`);
        return;
      }
      // وما ليس ‏blur لا مادّةَ نظامٍ له: ‏clear صافيةٌ لا مموَّهة، و‏none مُصمَتة.
      const b = probe("info").backdrop;
      if (b !== 3) ok(tag.replace("بالبكسل", "بلا مادّة نظام"), `DWMWA_SYSTEMBACKDROP_TYPE = ${b}`);
      else bad(tag.replace("بالبكسل", "بلا مادّة نظام"), "Acrylic في نوعٍ ليس blur");
      if (!FOREGROUND) return;
      const p = await cdp.evaluate(read);
      const [sl, st, sr, sb] = p.side, [el, et, er, eb] = p.editor, d = p.dpr;
      const gapX = sl > er ? (er + sl) / 2 : (sr + el) / 2;
      const pts = [[gapX, st + (sb - st) / 3], [(sl + sr) / 2, (st + sb) / 2], [(el + er) / 2, (et + eb) / 2]]
        .map(([x, y]) => `${Math.round(x * d)},${Math.round(y * d)}`).join(";");
      const m = probe("behind", ["-Color", "#FF00FF", "-Points", pts]), g = probe("behind", ["-Color", "#00FF00", "-Points", pts]);
      const t = m.pixels.map((pm, i) => +(((pm[0] - g.pixels[i][0]) + (g.pixels[i][1] - pm[1]) + (pm[2] - g.pixels[i][2])) / 765).toFixed(3));
      const okGap = near(t[0], want.gap, 0.03);
      if (okGap && t[1] <= want.side + 0.03 && t[2] <= 0.01) ok(tag, `يُرى ما خلفها: الفجوة ${t[0]} · البطاقة ${t[1]} · المحرّر ${t[2]}`);
      else bad(tag, JSON.stringify({ got: t, want, m: m.pixels, g: g.pixels }));
    };
    try {
      cdp = await attach();
      if (!await waitFor(cdp, `!!document.querySelector(".part.sidebar .monaco-list-row") && !!document.querySelector(".part.editor .view-line")`)) throw new Error("لم تكتمل المنضدة");
      await sleep(3000);
      await pageCheck(`[${c.tag}]`);
      await composite(`[${c.tag}] بالبكسل`);
      const info = probe("info"), hit = probe("hittest");
      // ‏HTLEFT 10 · HTRIGHT 11 · HTBOTTOM 15 · HTBOTTOMRIGHT 17. و«صافية» بلا إطارٍ يُسحَب — قيدُ Electron (‏thickFrame: false).
      if (c.frame) {
        if (info.thickFrame && hit.left === 10 && hit.right === 11 && hit.bottom === 15 && hit.corner === 17) ok(`[${c.tag}] بإطارٍ يُحجَّم من حوافّه`, JSON.stringify(hit));
        else bad(`[${c.tag}] بإطارٍ يُحجَّم من حوافّه`, JSON.stringify({ thickFrame: info.thickFrame, hit }));
      } else if (!info.thickFrame) ok(`[${c.tag}] بلا إطارٍ يُسحَب — قيدُ Electron الموثَّق في وصف الإعداد`);
      else bad(`[${c.tag}] بلا إطارٍ يُسحَب`, "صار لها إطار — حدِّث وصفَ الإعداد وهذا الفحص");
      const max = probe("maximize");
      if (max.zoomed && max.rect[0] <= max.work[0] && max.rect[1] <= max.work[1] && max.rect[2] >= max.work[2] && max.rect[3] >= max.work[3])
        ok(`[${c.tag}] التكبيرُ يملأ مساحةَ العمل`, JSON.stringify(max.rect));
      else bad(`[${c.tag}] التكبيرُ يملأ مساحةَ العمل`, JSON.stringify({ max, before: info.rect }));
      await sleep(1500);
      await pageCheck(`[${c.tag}] مكبَّرةً:`);
      // ‏٧أ والقاعدة 47: زاويةُ الشاشة للإغلاق كما يراها **نظامُ التشغيل** (‏WM_NCHITTEST): منطقةُ عميلٍ ‏HTCLIENT 1 لا شريطُ عنوانٍ
      // يُسحَب ‏HTCAPTION 2 — ‏elementFromPoint لا يرى مناطقَ السحب، وطبقةٌ بلا رسمٍ قد لا يحترم Electron فيها ‏no-drag (مراجعتا
      // الشيفرة والاختبارات). ونقطةُ ضبطٍ أعلى منتصف الشريط شريطُ عنوان — فيُعرف أنّ المِجَسّ يفرّق بينهما.
      if (await cdp.evaluate(`!!document.querySelector(".part.titlebar .window-controls-container > .window-icon")`)) {
        // المكبَّرةُ تفيض عن الشاشة بإطارها المخفيّ (قِيس: ‏[-9, -9]‎ ومساحةُ العمل من ‎0‎) — فالنقاطُ من ركن مساحة العمل لا النافذة.
        const ox = max.work[0] - max.rect[0], oy = max.work[1] - max.rect[1], W = max.work[2] - max.work[0];
        // ونقطةٌ ثالثةٌ على الحافّة العليا فوق زرّ التصغير: الأزرارُ كلُّها تبلغ أعلى الشاشة لا الإغلاقُ وحده (مراجعةُ الاختبارات).
        const minX = Math.round(await cdp.evaluate(`(() => { const e = document.querySelector(".part.titlebar .window-icon.window-minimize"), b = e.getBoundingClientRect(), z = parseFloat(getComputedStyle(e).zoom) || 1; return (b.left + b.right) / 2 * z * devicePixelRatio; })()`));
        const h = probe("hittest", ["-Points", `${ox},${oy};${ox + Math.round(W / 2)},${oy + 1};${ox + minX},${oy}`]);
        if (h.points && h.points[0] === 1 && h.points[1] === 2 && h.points[2] === 1) ok(`[${c.tag}] مكبَّرةً: زاويةُ الشاشة وأعلى الأزرار للنقر لا للسحب`, JSON.stringify(h.points)); // قِيس: ‎[1, 2, 1]‎
        else bad(`[${c.tag}] مكبَّرةً: زاويةُ الشاشة وأعلى الأزرار للنقر لا للسحب`, `${JSON.stringify(h.points)} لا [1, 2, 1] (‏HTCLIENT · HTCAPTION · HTCLIENT)`);
      }
      const back = probe("restore");
      if (!back.zoomed && back.rect.every((v, i) => Math.abs(v - info.rect[i]) <= 2)) ok(`[${c.tag}] الإرجاعُ يعيد المستطيل`, JSON.stringify(back.rect));
      else bad(`[${c.tag}] الإرجاعُ يعيد المستطيل`, JSON.stringify({ back: back.rect, before: info.rect, zoomed: back.zoomed }));
      // الشاشةُ الكاملة تدخل وتخرج (‏F11 مرّتين) — وتعود النافذةُ إلى مستطيلها.
      const fs = (on) => `document.querySelector(".monaco-workbench").classList.contains("fullscreen") === ${on}`;
      await key(cdp, 122, "F11", 0);
      const entered = await waitFor(cdp, fs(true), 8000);
      await sleep(1500);
      await key(cdp, 122, "F11", 0);
      const left = await waitFor(cdp, fs(false), 8000);
      await sleep(1500);
      const after = probe("info");
      if (entered && left && after.rect.every((v, i) => Math.abs(v - info.rect[i]) <= 2)) ok(`[${c.tag}] الشاشةُ الكاملةُ تدخل وتخرج إلى المستطيل نفسِه`);
      else bad(`[${c.tag}] الشاشةُ الكاملةُ تدخل وتخرج`, JSON.stringify({ entered, left, rect: after.rect, before: info.rect }));
      if (c.switchTo) {
        writeFileSync(settingsPath, JSON.stringify({ ...JSON.parse(readFileSync(settingsPath, "utf8")), "workbench.colorTheme": c.switchTo }, null, 1), "utf8");
        const cls = c.switchTo === THEMES[0] ? "mihrab-dark" : "mihrab-light";
        if (!await waitFor(cdp, `document.querySelector(".monaco-workbench").className.includes(${JSON.stringify(cls)})`, 20000)) bad(`[${c.tag}] تبديلُ السمة`, "لم تتبدّل");
        await sleep(3000);
        await pageCheck(`[${c.tag} ← ${c.switchTo}] بعد حفظ الألوان:`);
        await composite(`[${c.tag} ← ${c.switchTo}] بعد حفظ الألوان بالبكسل`);
      }
      // إعادةُ التحميل: الصفحةُ الجديدةُ تُعلَم ثانيةً (‏dom-ready) — وإلّا عادت مُصمَتةً في نافذةٍ شفّافة.
      await cdp.evaluate("setTimeout(() => location.reload(), 50), true");
      cdp.close();
      await sleep(2500);
      cdp = await attach();
      // بعد التحميل لم يظهر ‏.view-line في ‎60‎ ثانيةً في جولتين (الملفُّ المفتوحُ من سطر الأوامر لا يُعاد) — فالمنضدةُ تُعرَف بقائمة الشريط،
      // والحكمُ لفحص الصفحة بعدها.
      if (!await waitFor(cdp, `!!document.querySelector(".part.sidebar .monaco-list-row")`, 30000)) bad(`[${c.tag}] بعد إعادة التحميل`, "لم تكتمل المنضدة");
      await sleep(2000);
      await pageCheck(`[${c.tag}] بعد إعادة التحميل:`);
      cdp.close();
    } finally {
      spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
      await sleep(2500);
      if (!KEEP) try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ }
    }
  }
  if (!FOREGROUND) console.log("    ⏭️  الشفافيّةُ المركَّبةُ بالبكسل: ‏--foreground (يُظهر محرابَ فوق عملك ثوانيَ، بإذنك)");
}

try {
  console.log("═══ L3: الزجاجُ يُرسَم ويموِّه ولا يحبس ما يطفو ═══");
  // أوّلَ المجسّ لا قبيلَ كلِّ إطلاق: الإطلاقاتُ الأربعةُ تعيد المنفذَ نفسَه بعد إغلاق سابقتها.
  // وبالحجز لا بسؤال ‏/json/version: خادمٌ ليس CDP يشغله كذلك.
  await assertPortFree(PORT);
  console.log(`  الحزمة: ${EXE}`);
  const run = (name) => !ONLY || ONLY === name;
  if (ONLY && !["themes", "boot", "accent", "firstrun", "window"].includes(ONLY)) { console.error(`❌ --only ${ONLY}: جولةٌ مجهولة`); process.exit(2); }
  if (run("themes")) for (const t of THEMES) await measureTheme(t);
  if (run("boot")) await measureBootOther();
  if (run("accent")) await measureAccent();
  if (run("window")) await measureWindow();
  if (run("firstrun")) try { await measureFirstRun(); }
  catch (e) { if (e.message !== "MIHRAB_FIRSTRUN_LOST") throw e; console.log("    ⚠ [أُعيد] ضاع سجلُّ الإطارات بإعادة تحميل الصفحة — إن تكرّر فقد تكون إعادةُ التحميل هي الوميضَ نفسَه (مراجعةُ الشيفرة)"); await measureFirstRun(); }
  console.log(`─── ${failed ? "❌ " + failed + " فشل" : "✅ نجح كلُّه"} ───`);
} catch (e) {
  console.error(`❌ خطأ تشغيليّ: ${e.message}`);
  process.exit(2);
}
process.exit(failed ? 1 : 0);
