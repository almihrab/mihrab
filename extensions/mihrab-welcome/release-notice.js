"use strict";
/**
 * إخبارٌ بالإصدارات حيث لا محدِّث [ON-04] — وحدةٌ نقيّةُ المنطق.
 *
 * ‏[UPD-02b] المحدِّثُ يعمل اليومَ في نسخة ويندوز المكتبيّة وحدها (تغذيةُ محرابٍ وشروطُ رقعة 038)،
 * ويبقى معطَّلًا في ماك ولينكس؛ فما يلي تاريخُ القرار وحالُ المنصّتين.
 *
 * ‏[UPD-03] **وحيث يعمل المحدِّث يتنحّى الإشعار**: لا سؤالَ إذنٍ ولا فحصَ دوريّ، فلا يرى المستخدمُ
 * خبرَين لإصدارٍ واحد؛ ويُخفى أمرُ الفحص من لوحة الأوامر لصالح «التحقّق من التحديثات» في VS Code.
 * ويعود الإشعارُ إن عطّل المستخدمُ المحدِّثَ (‏`update.mode` = ‏`none`)، كما في ماك ولينكس. أمّا
 * `manual` فيُسكت الاثنين معًا: لا جديدَ إلّا بطلبٍ من المستخدم، وهو ما اختاره.
 * والنافذةُ البعيدة (‏SSH وWSL) لا تفحص دوريًّا: الامتدادُ فيها يجري على الخادم، والمحدِّثُ
 * والنوافذُ المحلّيّةُ على جهاز المستخدم تتولّى الخبر.
 *
 * ## لماذا
 * `updateUrl: null` تعطيلٌ **مقصودٌ ومبرَّر**: المحدِّثُ المورَّثُ كان يستبدل محرابًا بـVSCodium
 * صامتًا (عطبٌ حقيقيٌّ أبلغه مستخدم). لكنّ التعطيلَ ترك المستخدمَ **بلا أيّ إشعارٍ بإصدارٍ
 * جديد**: لا يعرف أنّ إصلاحًا لعطبٍ يواجهه صدر أمس. وأثرُ ذلك أقسى في مرحلةٍ يتغيّر فيها
 * دعمُ العربيّةِ سريعًا — فمن ثبّت بناءً قديمًا **يحكم على محرابٍ بحالةٍ تجاوزها بشهور**.
 *
 * ‏**غيابُ التحديث قرارٌ سليم؛ غيابُ الخبر ليس كذلك.**
 *
 * ## حدودٌ مقصودة
 *   ‏(١) **بإذنٍ صريحٍ أوّلَ مرّة** — انسجامًا مع موقف محرابٍ من التتبّع. الفحصُ اتّصالُ شبكةٍ،
 *       ولا يقع بلا سؤال.
 *   ‏(٢) **لا محدِّثَ ولا تنزيلَ تلقائيّ**: خبرٌ وزرُّ «افتح صفحة التنزيل» — لا أكثر.
 *   ‏(٣) **لا يُرسَل شيءٌ عنك**: طلبُ `GET` لملفٍّ ثابتٍ بلا معرّفٍ ولا بصمة.
 */

const { plain } = require("./plain-text.js");

/** مفاتيحُ الحالة: الإذنُ (‏`true`/`false`/غير مسؤول) وآخرُ إصدارٍ أُخبِر عنه. */
const CONSENT_KEY = "mihrab.release.checkConsent";
const LAST_NOTIFIED_KEY = "mihrab.release.lastNotified";
/** أقلُّ فاصلٍ بين فحصَين — الأخبارُ لا تتغيّر كلَّ ساعة، والشبكةُ ليست مجّانيّةً للمستخدم. */
const MIN_INTERVAL_MS = 24 * 60 * 60 * 1000;
const LAST_CHECK_KEY = "mihrab.release.lastCheck";
/** أمرُ المحدِّث المدمج: يفحص ويعرض نتيجتَه بنفسه [UPD-03]. */
const UPDATER_CHECK_CMD = "update.checkForUpdate";
/** مفتاحُ سياقٍ يُخفي أمرَ الفحص من لوحة الأوامر حيث يعمل المحدِّث (‏package.json) [UPD-03]. */
const UPDATER_CONTEXT_KEY = "mihrab.updaterActive";
/**
 * حالُ المحدِّث المدمج كما يعرفه هو [UPD-08]: أمرُ المنبع الداخليّ يعيد `{type, …}`، و`type` ‏"disabled"
 * حين عطّل نفسَه — بصلاحيّات المدير مع مثبِّت المستخدم، أو ‎--disable-updates‎، أو بناءٌ بلا `commit`، أو
 * ‏`update.mode` ‏none. ومفتاحُ السياق `updateState` يحمل القيمةَ نفسَها للوحة الأوامر (‏package.json).
 */
const UPDATER_STATE_CMD = "_update.state";
/**
 * حالُ المحدِّث قبل أن يقرّر (‏`uninitialized`) تُعاد قراءتُه هذا العددَ بهذا الفاصل، ثمّ يُعمَل بلا حاله:
 * ‏7.5 ثانيةً في الأكثر — تغطّي فحصَ المدير في أوّل الإقلاع على ويندوز، والفحصُ الدوريّ لا يحجب شيئًا.
 * والطلبُ اليدويّ يقرأ مرّةً واحدة (‏`tries: 1`): لا ينتظر من نقر.
 */
const UPDATER_STATE_TRIES = 4;
const UPDATER_STATE_DELAY_MS = 2500;

const COPY = {
  ask:
    "أتأذن لمحراب بفحصِ وجود إصدارٍ أحدث؟ يقرأ ملفَّ إصداراتٍ واحدًا على موقع محراب، ولا يُرسِل" +
    " عنك شيئًا ولا يُنزِّل شيئًا تلقائيًّا.",
  askYes: "نعم، افحص",
  askNo: "لا، شكرًا",
  available: (v, cur) => `صدر محرابٌ ${v} (عندك ${cur}).`,
  open: "افتح صفحة التنزيل",
  later: "لاحقًا",
  upToDate: (v) => `محرابُك محدَّث (${v}).`,
  unknownVersion: "تعذّرت معرفةُ إصدار محرابٍ المثبَّت، فلم نفحص هل صدر أحدثُ منه. تجد آخرَ إصدارٍ في صفحة التنزيل.",
  failed: "تعذّر فحصُ الإصدارات — لا شبكةَ أو الملفُّ غيرُ متاح.",
};

/**
 * يقارن رقمَي إصدارٍ رقميًّا لا نصّيًّا. `"1.121.5141"` أحدثُ من `"1.121.999"`.
 * يعيد `1` إن كان `a` أحدث، `-1` إن كان أقدم، `0` إن تساويا.
 */
function compareVersions(a, b) {
  const pa = String(a || "").split(".").map((n) => parseInt(n, 10) || 0);
  const pb = String(b || "").split(".").map((n) => parseInt(n, 10) || 0);
  const len = Math.max(pa.length, pb.length);
  for (let i = 0; i < len; i++) {
    const x = pa[i] || 0, y = pb[i] || 0;
    if (x !== y) return x > y ? 1 : -1;
  }
  return 0;
}

/**
 * هل ثمّة إصدارٌ أحدث؟ **دالّةٌ نقيّة** — تُختبَر بمانيفستٍ مصنوع.
 * @param {{version?:string}} manifest ما قُرئ من `releases.json`.
 * @param {string} current إصدارُ محرابٍ الجاري.
 * @returns {{newer:boolean, version:string|null}}
 */
function evaluateManifest(manifest, current) {
  const v = manifest && typeof manifest.version === "string" ? manifest.version : null;
  if (!v) return { newer: false, version: null };
  return { newer: compareVersions(v, current) > 0, version: v };
}

/**
 * هل يتولّى المحدِّثُ المدمجُ أمرَ الإصدارات هنا؟ [UPD-03] **دالّةٌ نقيّة** — الحقائقُ تُجمَع في
 * نقطة الدخول وتُمرَّر.
 *
 * نعم إن اجتمعت كلُّها: ويندوز، ونسخةٌ مكتبيّةٌ محلّيّة (امتدادٌ يجري على خادمٍ بعيدٍ يرى منصّةَ
 * الخادم ومنتجَه، لا جهازَ المستخدم الذي يجري عليه المحدِّث)، و`updateUrl` في product.json،
 * و`update.mode` غيرُ `none`. و`manual` و`start` محدِّثٌ أيضًا: المستخدمُ اختار متى يُسأل.
 *
 * ولا إن قال المحدِّثُ نفسُه إنّه معطَّل (‏`updaterState` ‏"disabled") [UPD-08]: يعطّل نفسَه بلا `update.mode`
 * — محرابٌ «يعمل كمسؤول» مع مثبِّت المستخدم، أو ‎--disable-updates‎ — وكان الإشعارُ يتنحّى له فلا محدِّثَ
 * ولا خبر. وحالٌ غيرُ معروفة (‏`undefined`، أو `uninitialized` لم يقرّر بعد) لا تغيّر الحكم.
 *
 * @param {{platform?:string, desktop?:boolean, remote?:boolean, updateUrl?:unknown, updateMode?:unknown,
 *   updaterState?:string|null}} f
 * @returns {boolean}
 */
function updaterHandles(f) {
  if (!f || f.platform !== "win32" || f.desktop !== true || f.remote) return false;
  if (typeof f.updateUrl !== "string" || f.updateUrl === "") return false;
  if (f.updaterState === "disabled") return false;
  return f.updateMode !== "none";
}

/**
 * يقرأ حالَ المحدِّث (‏`type`) من أمر المنبع [UPD-08]. **لا يرمي**: أمرٌ غيرُ مسجَّلٍ (نسخةٌ بلا المحدِّث،
 * أو ترقيةُ منبعٍ أسقطته) أو جوابٌ بلا `type` ⇒ `null`. وحالُ `uninitialized` — المحدِّثُ لم يقرّر بعد في
 * أوّل الإقلاع — تُقرأ ثانيةً بعد مهلة، `tries` مرّاتٍ في الأكثر، فإن بقيت أُعيدت كما هي.
 *
 * @param {*} vscode
 * @param {{sleep:(ms:number)=>Promise<void>, tries?:number}} opts ‏`tries` افتراضُه `UPDATER_STATE_TRIES`.
 * @returns {Promise<string|null>}
 */
async function readUpdaterState(vscode, opts) {
  const tries = Math.max(1, opts.tries ?? UPDATER_STATE_TRIES);
  let type = null;
  for (let i = 0; i < tries; i++) {
    if (i > 0) await opts.sleep(UPDATER_STATE_DELAY_MS);
    let s = null;
    try {
      s = await vscode.commands.executeCommand(UPDATER_STATE_CMD);
    } catch {
      return null;
    }
    type = s && typeof s.type === "string" ? s.type : null;
    if (type !== "uninitialized") return type;
  }
  return type;
}

/**
 * حقائقُ `updaterHandles` من بيئة التشغيل [UPD-03]. القراءةُ هنا لا في نقطة الدخول كي تُختبَر
 * بـ`vscode` مزيّف: مفتاحُ إعدادٍ مكتوبٌ خطأً يُقرأ `undefined` فيُحسب «افتراضيًّا»، فيصمت الإشعارُ
 * عند من عطّل المحدِّث. وتُقرأ عند كلّ فحص: تغييرُ `update.mode` لا ينتظر إعادةَ تشغيل.
 *
 * @param {*} vscode
 * @param {(appRoot:string) => any} readProduct يقرأ product.json من مجلّد التطبيق. يرمي إن تعذّر،
 *   فلا محدِّثَ يُعرَف ويعمل الإشعار (خبران خيرٌ من لا خبر).
 * @param {string} platform ‏`process.platform`.
 * @param {string|null} [updaterState] حالُ المحدِّث (‏`readUpdaterState`)؛ يُترك حيث لا تُنتظَر [UPD-08].
 * @returns {boolean}
 */
function updaterActive(vscode, readProduct, platform, updaterState) {
  let product = null;
  try {
    product = readProduct(vscode.env.appRoot);
  } catch {
    product = null;
  }
  return updaterHandles({
    platform,
    desktop: vscode.env.uiKind === vscode.UIKind.Desktop,
    remote: Boolean(vscode.env.remoteName),
    updateUrl: product && product.updateUrl,
    updateMode: vscode.workspace.getConfiguration("update").get("mode"),
    updaterState,
  });
}

/**
 * إصدارُ محرابٍ المثبَّت، من `package.json` في مجلّد التطبيق [UPD-07]. وهو وحدَه الذي يُقارَن بـ`releases.json`:
 * إصدارُ هذا الامتداد ثابتٌ (‏0.1.0)، فكان كلُّ إصدارٍ يُعرَض «جديدًا» على من عنده الأحدث. و`vscode.version`
 * يقصّ VSCodium جزأه الثالث إلى خانةٍ واحدة (‏1.143.1 بدل 1.143.18387)، فيضيع ختمُ البناء.
 *
 * @param {*} vscode
 * @param {(appRoot:string) => any} readPackage يرمي إن تعذّرت القراءة.
 * @returns {string} أو "" إن لم يُعرف، فلا يُفحَص: لا خبرَ خيرٌ من خبرٍ كاذب.
 */
function installedVersion(vscode, readPackage) {
  try {
    const v = readPackage(vscode.env.appRoot).version;
    return /^\d+\.\d+\.\d+$/.test(v) ? v : "";
  } catch {
    return "";
  }
}

/** هل حان وقتُ فحصٍ جديد؟ (فاصلٌ أدنى — لا فحصَ في كلّ إقلاع). */
function isDue(lastCheckMs, nowMs) {
  return !lastCheckMs || nowMs - lastCheckMs >= MIN_INTERVAL_MS;
}

/**
 * المسارُ الكامل: إذنٌ ⇐ فحصٌ ⇐ خبر. مُحقَّنُ التبعيّات بالكامل (لا `fetch` ولا `Date` هنا).
 *
 * @param {*} vscode
 * @param {*} memento
 * @param {object} deps
 * @param {() => Promise<object|null>} deps.fetchManifest يجلب `releases.json` (أو `null`).
 * @param {string} deps.currentVersion
 * @param {string} deps.downloadUrl
 * @param {number} deps.now طابعُ الوقت (يُمرَّر ولا يُقرأ هنا — فتُختبَر الدالّةُ حتميًّا).
 * @param {boolean} [deps.force] تجاوزُ الفاصل الزمنيّ (استدعاءٌ يدويّ من لوحة الأوامر).
 * @param {boolean} [deps.updater] المحدِّثُ المدمجُ يتولّى الأمرَ هنا (‏`updaterActive`) [UPD-03].
 * @param {boolean} [deps.remote] نافذةٌ بعيدة: لا فحصَ دوريّ منها [UPD-03].
 * @returns {Promise<{checked:boolean, newer:boolean, version:string|null, delegated?:boolean}>}
 */
async function checkForUpdate(vscode, memento, deps) {
  const { fetchManifest, currentVersion, downloadUrl, now, force, updater, remote } = deps;
  // ‏[UPD-03] النافذةُ البعيدة لا تفحص دوريًّا: الامتدادُ فيها على الخادم، والخبرُ من جهاز المستخدم
  // (محدِّثُ ويندوز أو النافذةُ المحلّيّة)، وإلّا خبران وسؤالُ إذنٍ على كلّ خادم. والطلبُ اليدويُّ يُجاب.
  if (remote && !force) return { checked: false, newer: false, version: null };
  if (updater) {
    // ‏[UPD-03] المحدِّثُ يفحص وينزّل بنفسه: لا سؤالَ ولا شبكةَ من هنا، ولا خبرَ ثانٍ للإصدار نفسِه.
    if (!force) return { checked: false, newer: false, version: null, delegated: true };
    // والأمرُ اليدويّ مُخفًى من لوحة الأوامر هنا (‏UPDATER_CONTEXT_KEY)؛ فإن بلغ أحدًا أحال إلى
    // فحص المحدِّث، ونتيجتُه بلسانه. وفحصُ المحدِّث يصمت إن لم يكن خاملًا (يُنزِّل أو ينتظر
    // إعادةَ التشغيل) — وتلك حالٌ يعرضها هو في شارة الإعدادات. وإن رمى الأمرُ مضى الإشعار.
    try {
      await vscode.commands.executeCommand(UPDATER_CHECK_CMD);
      return { checked: false, newer: false, version: null, delegated: true };
    } catch {
      // يمضي إلى الإشعار.
    }
  }
  // ‏[UPD-07] إصدارٌ مجهولٌ لا يُقارَن، فلا سؤالَ ولا شبكة. ومن طلب الفحصَ بنفسه يُقال له.
  if (!currentVersion) {
    if (force) vscode.window.showWarningMessage(COPY.unknownVersion);
    return { checked: false, newer: false, version: null };
  }
  let consent = memento ? memento.get(CONSENT_KEY) : undefined;
  // من ضغط «نعم، افحص» طلب الفحصَ بنفسه: يُجاب كما يُجاب الطلبُ اليدويّ، ولو لم يكن جديد.
  let answer = !!force;
  if (consent === undefined || (force && !consent)) {
    // **الإذنُ يُطلَب مرّةً، ويُحترَم رفضُه.** ولا يُسأل ثانيةً في كلّ إقلاع. ومن رفض ثمّ طلب الفحصَ
    // بنفسه يُسأل من جديد: وإلّا بقي الأمرُ عنده بلا أثرٍ أبدًا.
    const pick = await vscode.window.showInformationMessage(COPY.ask, COPY.askYes, COPY.askNo);
    if (pick === undefined) return { checked: false, newer: false, version: null }; // أُغلِق ⇒ نسأل لاحقًا
    consent = pick === COPY.askYes;
    answer = answer || consent;
    if (memento) await memento.update(CONSENT_KEY, consent);
  }
  if (!consent) return { checked: false, newer: false, version: null };
  if (!answer && memento && !isDue(memento.get(LAST_CHECK_KEY), now)) {
    return { checked: false, newer: false, version: null };
  }
  if (memento) await memento.update(LAST_CHECK_KEY, now);

  let manifest = null;
  try {
    manifest = await fetchManifest();
  } catch {
    manifest = null;
  }
  const { newer, version } = evaluateManifest(manifest, currentVersion);
  if (!version) {
    // الفشلُ يُقال **لمن طلب الفحصَ** (بالأمر أو بـ«نعم، افحص»): صمتُ الفحص الدوريّ أدبٌ، وصمتُ الطلب إهمال.
    if (answer) vscode.window.showWarningMessage(COPY.failed);
    return { checked: true, newer: false, version: null };
  }
  if (!newer) {
    if (answer) vscode.window.showInformationMessage(plain(COPY.upToDate(currentVersion)));
    return { checked: true, newer: false, version };
  }
  // لا نُكرّر الخبرَ عن الإصدار نفسِه (إلّا لمن طلب الفحص).
  if (!answer && memento && memento.get(LAST_NOTIFIED_KEY) === version) {
    return { checked: true, newer: true, version };
  }
  if (memento) await memento.update(LAST_NOTIFIED_KEY, version);
  const pick = await vscode.window.showInformationMessage(
    plain(COPY.available(version, currentVersion)), COPY.open, COPY.later);
  if (pick === COPY.open) {
    await vscode.env.openExternal(vscode.Uri.parse(downloadUrl));
  }
  return { checked: true, newer: true, version };
}

module.exports = {
  checkForUpdate,
  evaluateManifest,
  updaterHandles,
  updaterActive,
  installedVersion,
  readUpdaterState,
  compareVersions,
  isDue,
  CONSENT_KEY,
  LAST_NOTIFIED_KEY,
  LAST_CHECK_KEY,
  MIN_INTERVAL_MS,
  UPDATER_CHECK_CMD,
  UPDATER_CONTEXT_KEY,
  UPDATER_STATE_CMD,
  UPDATER_STATE_TRIES,
  UPDATER_STATE_DELAY_MS,
  COPY,
};
