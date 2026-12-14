// [UPD-02a] شروطُ أمان المحدِّث في رقعة 038 — **تُشغَّل وتُقاس على الشجرة التي تُبنى**، لا على نصّ الرقعة.
//
// L1 يقول إنّ الرقعةَ تنطبق على شجرة VSCodium؛ ولا يقول إنّ ما تضيفه يرفض ما يجب رفضُه، ولا إنّ الفحصَ
// في موضعٍ يجري فعلًا. فهذا الاختبار:
//   ١. يبني من لقطة L1 الملفّاتِ التي تمسّها الرقعة كما يبنيها البناء: VS Code النقيّ ⇐ رُقَعُ VSCodium
//      لويندوز (‏snapshot/vscodium/windows.patch) ⇐ رقعةُ 038؛ بـ`git apply` في مستودعٍ مؤقّت.
//   ٢. يشغّل `updatePackageGuard.ts` الناتجَ بـnode (‏24 ينزع الأنواعَ بلا أداة؛ و22 بعلامة
//      ‎--experimental-strip-types‎) ويقابله بجدول حالات. والملفُّ بلا استيرادٍ عمدًا ليُشغَّل هنا وحدَه.
//   ٣. يقرأ المحدِّثَ الناتج: الفحصُ كتلةٌ بنصّها في `_isLatestVersion` (‏abstractUpdateService.ts) قبل
//      مقارنة الإصدار، وهي الدالّةُ التي يمرّ بها الفحصُ والتنزيلُ واستبدالُ تحديثٍ معلَّق؛ وويندوز يختار فاحصَه
//      بنوع التحديث؛ والرابطُ لا يُطلَب ولا يُفتَح في غير الموضعين. فلو غيّرت ترقيةٌ لـVSCodium المحدِّثَ فأضافت
//      مسارَ تنزيلٍ لا يمرّ بها، احمرّ هنا.
//   ٤. ويقرأ ما لا يُشغَّل خارج المحرّر: المفتاحُ في product.ts، وافتراضُ المهلة 24، ودالّةُ نوع التحديث
//      بسطرها الواحد (لا msi)، ونصُّ الرفض بالعربيّة في حزمة اللغة.
//
// الاستعمال: node --experimental-strip-types tests/apply/update_guard.test.mjs

import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const PATCH = join(ROOT, 'patches', 'core', '038-update-download-guard.patch');
const SNAPSHOT = join(ROOT, 'tests', 'apply', 'snapshot');
const GUARD = 'src/vs/platform/update/common/updatePackageGuard.ts';
const WIN32 = 'src/vs/platform/update/electron-main/updateService.win32.ts';
const TYPE = 'src/vs/platform/update/electron-main/win32UpdateType.ts';
const CONFIG = 'src/vs/platform/update/common/update.config.contribution.ts';
const PRODUCT = 'src/vs/base/common/product.ts';
const ABSTRACT = 'src/vs/platform/update/electron-main/abstractUpdateService.ts';
const TOUCHED = [PRODUCT, CONFIG, ABSTRACT, WIN32, TYPE];

let failed = 0;
function ok(cond, what) {
  if (cond) { console.log(`  ✅ ${what}`); } else { failed++; console.log(`  ❌ ${what}`); }
}
function die(what) {
  console.log(`  ❌ ${what}`);
  process.exit(1);
}

// ── ١. الشجرة: النقيّ ⇐ VSCodium لويندوز ⇐ 038 ──
const dir = mkdtempSync(join(tmpdir(), 'mihrab-upd-guard-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
try {
  git('init', '-q');
  for (const f of TOUCHED) {
    mkdirSync(join(dir, dirname(f)), { recursive: true });
    copyFileSync(join(SNAPSHOT, f), join(dir, f));
  }
  git('add', '-A');
  git('apply', ...TOUCHED.map(f => `--include=${f}`), join(SNAPSHOT, 'vscodium', 'windows.patch'));
  // ‏`--include` لا يفشل إن لم يطابق شيئًا: فلو سقطت من اللقطة رُقَعُ VSCodium على ملفٍّ لقِسنا النقيَّ صامتين.
  const unchanged = TOUCHED.filter(f => { try { git('diff', '--quiet', '--', f); return true; } catch { return false; } });
  if (unchanged.length) { die(`رُقَعُ VSCodium في اللقطة لا تمسّ: ${unchanged.join('، ')} — حدِّثها: python tests/apply/refresh_snapshot.py`); }
} catch (e) {
  die(`تعذّر بناءُ شجرة VSCodium من اللقطة (${TOUCHED.length} ملفّات): ${e.stderr || e.message}`);
}
try {
  git('apply', PATCH);
} catch (e) {
  die(`رقعةُ 038 لا تنطبق على شجرة VSCodium من اللقطة: ${e.stderr || e.message}`);
}
const read = f => readFileSync(join(dir, f), 'utf8').replace(/\r\n/g, '\n');

// ── ٢. الفاحصُ يُشغَّل ──
let guard;
try {
  const source = read(GUARD);
  if (/^\s*import\s/m.test(source)) { die(`${GUARD} يستورد: لا يُشغَّل هنا وحدَه`); }
  writeFileSync(join(dir, 'package.json'), '{"type":"module"}');
  guard = await import(pathToFileURL(join(dir, GUARD)).href);
} catch (e) {
  die(`تعذّر تشغيلُ ${GUARD} (‏node ‏24، أو 22 بـ‎--experimental-strip-types‎): ${e.message}`);
}

// البادئتان ما يضعه [UPD-02b] في product.json لنسخة ويندوز (‏product.win32.json و`downloadUrl` المشترك): ‏`downloads` و`download_page` من urls.json، لا نطاقٌ يُكتَب هنا [URL-01].
const urls = key => {
  try {
    return execFileSync(process.env.PYTHON || 'python', [join(ROOT, 'build', 'lib', 'urls.py'), 'get', key], { encoding: 'utf8' }).trim();
  } catch (e) {
    return die(`تعذّر قراءةُ ${key} من urls.json (‏PYTHON=${process.env.PYTHON || 'python'}): ${e.message}`);
  }
};
const PREFIX = urls('downloads');
const PAGE = urls('download_page');
const HOST = new URL(PREFIX).host;
const HASH = 'ab'.repeat(32);
const COMMIT = 'cd'.repeat(20);
const FILE = `${PREFIX}v1.143.18259/MihrabUserSetup-x64-1.143.18259.exe`;
const GOOD = { url: FILE, version: COMMIT, productVersion: '1.143.18259', sha256hash: HASH };

// [الوصف، update، البادئة، الشرطُ الرافض أو null للقبول]. وسببُ الرفض يُسمّي شرطَه: حالةٌ تُرفض بشرطٍ
// غيرِ الذي كُتبت له لا تشهد لشرطها، فلو حُذف لبقيت خضراء.
const REASON = {
  prefix: /^updateDownloadPrefix /, page: /^downloadUrl /, hash: /^sha256hash /, version: /^version /,
  parse: /^url is not a URL/, product: /^productVersion /, release: /^url is not a release tag and file /, canonical: /^url is not in canonical form/, outside: /^url is outside /,
};
const PACKAGE_CASES = [
  ['مثبِّتٌ تحت البادئة ببصمةٍ ومعرّفٍ سليمين', GOOD, PREFIX, null],
  // البادئة
  ['بلا بادئة (المفتاحُ غائبٌ عن product.json): لا تنزيل', GOOD, undefined, 'prefix'],
  ['بادئةٌ فارغة', GOOD, '', 'prefix'],
  ['بادئةٌ بلا شرطةٍ أخيرة: ‎…/download-evil/‎ يبدأ بها', { ...GOOD, url: `${PREFIX.slice(0, -1)}-evil/x.exe` }, PREFIX.slice(0, -1), 'prefix'],
  ['بادئةُ http', { ...GOOD, url: FILE.replace('https:', 'http:') }, PREFIX.replace('https:', 'http:'), 'prefix'],
  ['بادئةٌ غيرُ مطبَّعة (فيها ..)', GOOD, `${PREFIX}../download/`, 'prefix'],
  ['بادئةٌ باستعلام', { ...GOOD, url: `${PREFIX}?x=/a.exe` }, `${PREFIX}?x=/`, 'prefix'],
  ['بادئةٌ بشظيّة (#)', { ...GOOD, url: `${PREFIX}#/a.exe` }, `${PREFIX}#/`, 'prefix'],
  ['بادئةٌ باسم مستخدم', { ...GOOD, url: FILE.replace('https://', 'https://u@') }, PREFIX.replace('https://', 'https://u@'), 'prefix'],
  ['بادئةٌ بكلمة سرّ', { ...GOOD, url: FILE.replace('https://', 'https://:p@') }, PREFIX.replace('https://', 'https://:p@'), 'prefix'],
  // البصمة
  ['بلا بصمة', { ...GOOD, sha256hash: undefined }, PREFIX, 'hash'],
  ['بصمةٌ فارغة', { ...GOOD, sha256hash: '' }, PREFIX, 'hash'],
  ['بصمةٌ بحروفٍ كبيرة: checksum يقارن بست عشريٍّ صغير', { ...GOOD, sha256hash: HASH.toUpperCase() }, PREFIX, 'hash'],
  ['بصمةٌ من 63 خانة', { ...GOOD, sha256hash: HASH.slice(1) }, PREFIX, 'hash'],
  ['بصمةٌ يسبقها حرف', { ...GOOD, sha256hash: 'x' + HASH }, PREFIX, 'hash'],
  ['بصمةٌ من 65 خانة', { ...GOOD, sha256hash: HASH + 'a' }, PREFIX, 'hash'],
  ['بصمةٌ بسطرٍ أخير', { ...GOOD, sha256hash: HASH + '\n' }, PREFIX, 'hash'],
  ['بصمةٌ ليست نصًّا', { ...GOOD, sha256hash: 12345 }, PREFIX, 'hash'],
  // المعرّف: جزءٌ من اسم الملفّ المخزَّن، وملفٌّ موجودٌ بذلك الاسم يُشغَّل بلا تنزيلٍ ولا بصمة
  ['معرّفٌ يخرج من مجلّد التخزين (../)', { ...GOOD, version: '/../../../../Users/Public/evil' }, PREFIX, 'version'],
  ['معرّفٌ بشرطةٍ مائلة عكسيّة', { ...GOOD, version: '..\\..\\evil' }, PREFIX, 'version'],
  ['معرّفٌ بمسارٍ مطلق', { ...GOOD, version: 'C:/Users/Public/evil' }, PREFIX, 'version'],
  ['معرّفٌ فيه نمطٌ نظاميّ (.*): يدخل RegExp في cleanup', { ...GOOD, version: '.*' }, PREFIX, 'version'],
  ['معرّفٌ بعلامة اقتباس', { ...GOOD, version: `${COMMIT.slice(1)}"` }, PREFIX, 'version'],
  ['مسارٌ يسبق معرّفًا سليمًا', { ...GOOD, version: `../../../evil/${COMMIT}` }, PREFIX, 'version'],
  ['معرّفٌ سليمٌ يتبعه مسار', { ...GOOD, version: `${COMMIT}/../../evil` }, PREFIX, 'version'],
  ['معرّفٌ من 39 خانة', { ...GOOD, version: COMMIT.slice(1) }, PREFIX, 'version'],
  ['معرّفٌ بحروفٍ كبيرة', { ...GOOD, version: COMMIT.toUpperCase() }, PREFIX, 'version'],
  ['بلا معرّف', { ...GOOD, version: undefined }, PREFIX, 'version'],
  // رقمُ الإصدار: يُقارَن بـsemver، وما سوى الرقم يرمي خطأً ينقل نصَّ التغذية إلى المستخدم
  ['رقمُ إصدارٍ نصٌّ حرّ', { ...GOOD, productVersion: 'انقر هنا لتحديث محراب' }, PREFIX, 'product'],
  ['رقمُ إصدارٍ من جزأين', { ...GOOD, productVersion: '1.143' }, PREFIX, 'product'],
  ['رقمُ إصدارٍ يتبعه نصّ', { ...GOOD, productVersion: '1.143.18259 x' }, PREFIX, 'product'],
  ['رقمُ إصدارٍ يسبقه نصّ', { ...GOOD, productVersion: 'v1.143.18259' }, PREFIX, 'product'],
  ['رقمُ إصدارٍ ليس نصًّا', { ...GOOD, productVersion: 1143 }, PREFIX, 'product'],
  ['بلا رقم إصدار', { ...GOOD, productVersion: undefined }, PREFIX, 'product'],
  ['رقمُ إصدارِ insider يُقبَل', { ...GOOD, productVersion: '1.143.18259-insider' }, PREFIX, null],
  // الرابط
  ['بلا رابط', { ...GOOD, url: undefined }, PREFIX, 'parse'],
  ['رابطٌ ليس عنوانًا', { ...GOOD, url: 'MihrabUserSetup.exe' }, PREFIX, 'parse'],
  ['المخطّطُ والمضيفُ بحروفٍ كبيرة: صورةٌ غيرُ قانونيّة', { ...GOOD, url: FILE.replace(`https://${HOST}`, `HTTPS://${HOST.toUpperCase()}`) }, PREFIX, 'canonical'],
  ['نقطةٌ مرمَّزة في المضيف (%2e): url.parse يقرأ مضيفًا آخر', { ...GOOD, url: FILE.replace(HOST, HOST.replace('.', '%2e')) }, PREFIX, 'canonical'],
  ['مضيفٌ بحروفٍ كاملة العرض', { ...GOOD, url: FILE.replace(HOST, [...HOST].map(ch => /[a-z]/.test(ch) ? String.fromCharCode(ch.charCodeAt(0) + 0xfee0) : ch).join('')) }, PREFIX, 'canonical'],
  ['https: بلا شرطتين', { ...GOOD, url: FILE.replace('https://', 'https:') }, PREFIX, 'canonical'],
  ['https:/ بشرطةٍ واحدة', { ...GOOD, url: FILE.replace('https://', 'https:/') }, PREFIX, 'canonical'],
  ['سطرٌ جديد في المضيف', { ...GOOD, url: FILE.replace(HOST, `${HOST.slice(0, 3)}\n${HOST.slice(3)}`) }, PREFIX, 'canonical'],
  ['مسافةٌ في أوّل الرابط', { ...GOOD, url: ` ${FILE}` }, PREFIX, 'canonical'],
  ['المنفذُ :443 صراحةً', { ...GOOD, url: FILE.replace(HOST, `${HOST}:443`) }, PREFIX, 'canonical'],
  ['مقاطعُ نقطيّة تخرج من البادئة', { ...GOOD, url: `${PREFIX}../../../../evil/releases/download/x.exe` }, PREFIX, 'canonical'],
  ['مقاطعُ نقطيّة مرمَّزة (%2e%2e)', { ...GOOD, url: `${PREFIX}%2e%2e/%2e%2e/%2e%2e/%2e%2e/evil/x.exe` }, PREFIX, 'canonical'],
  ['شرطةٌ مائلة عكسيّة', { ...GOOD, url: `${PREFIX}..\\..\\..\\..\\evil\\x.exe` }, PREFIX, 'canonical'],
  // تحت البادئة: وسمٌ ثمّ ملفّ، لا غير
  ['شرطةٌ مرمَّزة بعد البادئة (..%2F)', { ...GOOD, url: `${PREFIX}..%2F..%2Fx/y.exe` }, PREFIX, 'release'],
  ['استعلامٌ بعد الملفّ', { ...GOOD, url: `${FILE}?x=1` }, PREFIX, 'release'],
  ['شظيّةٌ بعد الملفّ', { ...GOOD, url: `${FILE}#x` }, PREFIX, 'release'],
  ['مسارٌ أعمقُ من وسمٍ وملفّ', { ...GOOD, url: `${PREFIX}v1/a/b.exe` }, PREFIX, 'release'],
  ['البادئةُ وحدَها', { ...GOOD, url: PREFIX }, PREFIX, 'release'],
  ['مستودعٌ آخر على المضيف نفسه', { ...GOOD, url: `https://${HOST}/elsewhere/releases/download/v1/x.exe` }, PREFIX, 'outside'],
  ['مضيفٌ يبدأ باسم المضيف', { ...GOOD, url: FILE.replace(HOST, `${HOST}.evil.example`) }, PREFIX, 'outside'],
  ['البادئةُ داخلَ مسارِ مضيفٍ آخر', { ...GOOD, url: `https://evil.example/${PREFIX}x.exe` }, PREFIX, 'outside'],
  ['http للرابط والبادئةُ https', { ...GOOD, url: FILE.replace('https:', 'http:') }, PREFIX, 'outside'],
];
// فرعُ الأرشيف يفتح الرابطَ بـshell.openExternal: ‏file: أو UNC أو معالجُ بروتوكولٍ يشغّل ملفًّا بنقرة.
const PAGE_CASES = [
  ['صفحةُ التنزيل نفسُها', { url: PAGE, productVersion: '1.143.18259' }, PAGE, null],
  ['صفحةٌ برقم إصدارٍ نصٍّ حرّ', { url: PAGE, productVersion: 'انقر هنا' }, PAGE, 'product'],
  ['صفحةٌ تحت صفحة التنزيل', { url: `${PAGE}windows`, productVersion: '1.143.18259' }, PAGE, null],
  ['بلا downloadUrl في product.json: لا يُفتَح شيء', { url: PAGE, productVersion: '1.143.18259' }, undefined, 'page'],
  ['downloadUrl بلا شرطةٍ أخيرة', { url: PAGE, productVersion: '1.143.18259' }, PAGE.slice(0, -1), 'page'],
  ['file:// لملفٍّ محلّيّ', { url: 'file:///C:/Users/Public/evil.exe', productVersion: '1.143.18259' }, PAGE, 'outside'],
  ['UNC بشرطتين عكسيّتين', { url: '\\\\evil.example\\share\\x.exe', productVersion: '1.143.18259' }, PAGE, 'parse'],
  ['search-ms:', { url: 'search-ms:query=x&crumb=location:\\\\evil.example\\share', productVersion: '1.143.18259' }, PAGE, 'outside'],
  ['javascript:', { url: 'javascript:alert(1)', productVersion: '1.143.18259' }, PAGE, 'outside'],
  ['http لصفحة التنزيل', { url: PAGE.replace('https:', 'http:'), productVersion: '1.143.18259' }, PAGE, 'outside'],
  ['صفحةٌ خارج صفحة التنزيل', { url: new URL('/elsewhere', PAGE).href, productVersion: '1.143.18259' }, PAGE, 'outside'],
  ['صفحةُ التنزيل بصورةٍ غيرِ قانونيّة', { url: PAGE.replace('https://', 'HTTPS://'), productVersion: '1.143.18259' }, PAGE, 'canonical'],
];

console.log(`═══ [UPD-02a] شروطُ المحدِّث (رقعة 038 على شجرة VSCodium من اللقطة) ═══`);
function table(fn, cases) {
  for (const [what, update, prefix, by] of cases) {
    let got;
    try { got = fn(update, prefix); } catch (e) { got = `رمى: ${e.message}`; }
    const good = by === null ? got === undefined : typeof got === 'string' && REASON[by].test(got);
    ok(good, `${what} ⇐ ${by === null ? 'يُقبَل' : `يرفضه شرطُ ${by}`}${good ? '' : ` (والناتج: ${JSON.stringify(got)})`}`);
  }
}
table(guard.rejectUpdatePackage, PACKAGE_CASES);
table(guard.rejectUpdatePage, PAGE_CASES);
{
  const long = 'x'.repeat(5000);
  const got = guard.rejectUpdatePackage({ ...GOOD, url: long }, PREFIX);
  ok(typeof got === 'string' && got.length < 400, 'قيمةٌ طويلة من التغذية تُقتطَع في سبب الرفض (للسجلّ وحدَه)');
  const forged = guard.rejectUpdatePackage({ ...GOOD, url: `x\n[error] forged log line` }, PREFIX);
  ok(typeof forged === 'string' && !/[\r\n]/.test(forged), 'سطرٌ جديدٌ من التغذية لا يصل السجلَّ سطرًا مزيَّفًا');
}

// ── ٣. موضعُ الفحص في المحدِّث الناتج ──
const lines = f => read(f).split('\n').map(l => l.trim());
// كتلةٌ بنصّها تبدأ بسطرها الأوّل الفريد؛ والفشلُ يقول أوّلَ سطرٍ يختلف.
function block(file, want, what) {
  const t = lines(file);
  const starts = t.flatMap((l, i) => l === want[0] ? [i] : []);
  if (starts.length !== 1) { ok(false, `${file}: ${what} — سطرُها الأوّل ورد ${starts.length} مرّةً: ${want[0]}`); return -1; }
  const k = want.findIndex((l, i) => t[starts[0] + i] !== l);
  ok(k < 0, `${file}: ${what}${k < 0 ? '' : ` — السطرُ ${k + 1} منها: المتوقَّع «${want[k]}» والموجود «${t[starts[0] + k]}»`}`);
  return starts[0];
}

const a = lines(ABSTRACT);
block(ABSTRACT, [
  'if (!update || !update.url || !update.version || !update.productVersion || token.isCancellationRequested) {',
  'this.setState(State.Idle(UpdateType.Setup, undefined, explicit || undefined));',
  '',
  'return Promise.resolve(undefined);',
  '}',
  '',
  "// A feed that fails the platform's checks is never compared, so it can neither replace a",
  '// pending update nor be downloaded or opened. The user sees a fixed message; the reason,',
  '// which quotes the feed, goes to the log only.',
  'const rejection = this.rejectUpdate(update);',
  'if (rejection) {',
  'this.logService.error(`update#isLatestVersion() - update rejected: ${rejection}`);',
  `return Promise.reject(new Error(localize('updateRejected', "The update was rejected because it did not pass a safety check.")));`,
  '}',
  '',
  'const fetchedVersion = normalizeVersion(update.productVersion);',
], 'الفحصُ في _isLatestVersion قبل مقارنة الإصدار، بلا شرطٍ ولا فرع، والمستخدمُ يرى نصًّا ثابتًا مترجَمًا (في الفحص اليدويّ) والسببُ في السجلّ وحدَه');
ok(a.filter(l => l.includes('normalizeVersion(update.')).length === 1,
  `${ABSTRACT}: رقمُ إصدار التغذية لا يُقارَن في غير موضعٍ واحدٍ بعد الفحص`);
ok(a.filter(l => l.includes('this._isLatestVersion(url, false, pendingVersion, token)')).length === 1,
  `${ABSTRACT}: مقارنةُ استبدال التحديث المعلَّق (doIsLatestVersion) تمرّ بـ_isLatestVersion فبالفحص`);
block(ABSTRACT, [
  'protected rejectUpdate(_update: IUpdate): string | undefined {',
  'return undefined;',
  '}',
], 'rejectUpdate في الأصل لا يرفض شيئًا: تُعرِّفه كلُّ منصّةٍ تنزّل');

const w = lines(WIN32);
block(WIN32, [
  'protected override rejectUpdate(update: IUpdate): string | undefined {',
  '// The archive update only opens `url` in the browser; the others download and run it.',
  'return this.getUpdateType() === UpdateType.Archive',
  '? rejectUpdatePage(update, this.productService.downloadUrl)',
  ': rejectUpdatePackage(update, this.productService.updateDownloadPrefix);',
  '}',
], 'ويندوز يفحص صفحةَ الأرشيف بـdownloadUrl، وكلَّ ما سواها مثبِّتًا بـupdateDownloadPrefix');
ok(w.includes("import { rejectUpdatePackage, rejectUpdatePage } from '../common/updatePackageGuard.js';"),
  `${WIN32}: يستورد الفاحصَين من الملفّ المختبَر هنا لا من نسخةٍ أخرى`);
const all = pred => w.flatMap((l, i) => pred(l) ? [i] : []);
const SOURCE = all(l => l === 'const promise = this._isLatestVersion(url, explicit, pendingVersion)');
const DOWNLOADING = all(l => l === 'this.setState(State.Downloading(update, explicit, this._overwrite, 0, undefined, startTime));');
const REQUEST = all(l => l.includes('requestService.request({ url: update.url'));
ok(SOURCE.length === 1 && DOWNLOADING.length === 1 && REQUEST.length === 1 && SOURCE[0] < DOWNLOADING[0] && DOWNLOADING[0] < REQUEST[0],
  `${WIN32}: التحديثُ يأتي من _isLatestVersion، والرابطُ يُطلَب في موضعٍ واحدٍ بعد State.Downloading`);
ok(all(l => l.includes('checksum(downloadPath, update.sha256hash)')).length === 1,
  `${WIN32}: البصمةُ تُقابَل بالمنزَّل (checksum) قبل أن يصير الملفُّ ملفَّ التحديث`);
const URL_USES = all(l => /\bupdate\.url\b/.test(l));
const ALLOWED = new Set([REQUEST[0], w.indexOf('if (state.update.url) {'), w.indexOf('this.nativeHostMainService.openExternal(undefined, state.update.url);')]);
ok(URL_USES.length === 3 && URL_USES.every(i => ALLOWED.has(i)),
  `${WIN32}: لا يُستعمَل update.url إلّا في الطلب وفي فتح صفحة الأرشيف (${URL_USES.length} موضعًا)`);

// ── ٤. ما لا يُشغَّل هنا ──
ok(read(PRODUCT).split('\n').some(l => l.trim() === 'readonly updateDownloadPrefix?: string;'),
  `${PRODUCT}: المفتاحُ updateDownloadPrefix في IProductConfiguration`);
{
  const c = read(CONFIG).split('\n').map(l => l.trim());
  const key = c.indexOf("'update.minReleaseAge': {");
  const end = c.indexOf('},', key);
  ok(key >= 0 && c.slice(key, end).includes('default: 24,'),
    `${CONFIG}: افتراضُ update.minReleaseAge ‏24 ساعةً`);
}
{
  const t = read(TYPE).split('\n').map(l => l.trim());
  const fn = t.indexOf('export function getWin32UpdateType(target: string | undefined): UpdateType {');
  const body = t.slice(fn + 1, t.indexOf('}', fn)).filter(l => l && !l.startsWith('//'));
  ok(fn >= 0 && body.length === 1 && body[0] === 'return isInnoSetupInstall(target) ? UpdateType.Setup : UpdateType.Archive;',
    `${TYPE}: ‏Inno Setup ⇐ Setup، وكلُّ ما سواه ⇐ Archive (لا msi)`);
}
{
  // العربيّةُ لنصٍّ تضيفه رقعة: في الملحق بمفتاحٍ هو الإنجليزيّةُ حرفًا (‏build/bake_nls_arabic.py) [NLS-01].
  const supplement = JSON.parse(readFileSync(join(ROOT, 'build', 'mihrab_ar_supplement.json'), 'utf8'));
  const ar = supplement['The update was rejected because it did not pass a safety check.'];
  ok(typeof ar === 'string' && /[\u0600-\u06ff]/.test(ar),
    'الملحقُ العربيّ: نصُّ الرفض بالعربيّة (build/mihrab_ar_supplement.json)');
}

console.log(`─── ${failed ? `${failed} فشل` : 'كلُّها نجحت'} ───`);
process.exit(failed ? 1 : 0);
