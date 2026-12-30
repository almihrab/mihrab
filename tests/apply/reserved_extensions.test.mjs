// [T451] رقعة 064: إضافةٌ غريبةٌ بمعرّف إضافةٍ مدمجةٍ لا تأخذ مكانَها في محراب المتصفّح. و[SEC-2] رقعة 084: هويّةُ الإضافة على المكتب والخادم.
//
// المحرّرُ في المتصفّح يقدّم النسخةَ المثبَّتة إن كانت أحدث، فإضافةٌ بمعرّف إضافةٍ لنا تأخذ مكانَها وما يُعطى لها بالمعرّف. فهذا الاختبار:
//   ١. يطبّق الرقعتين على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل منها صنفَ webExtensionsScannerService.ts كاملًا، والوارداتُ بدائلُ صغيرة، والمخازنُ في الذاكرة.
//   ٣. يثبّت من السوق ومن عنوان، ثمّ يبدأ تشغيلًا ثانيًا ويسأل أيُّ نسخةٍ بقيت.
//   ٤. يشغّل من ملفَّي ‏services/extensions/common ما يحسب هويّةَ الإضافة وما يُدخلها النافذةَ المفتوحة.
//   ٥. يشغّل ما يحسب الهويّةَ نفسَها على المكتب والخادم (رقعة 084).
//
// الاستعمال (‏node ‏22.13 أو أحدث، وCI على ‏24): node tests/apply/reserved_extensions.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const FILE = 'src/vs/workbench/services/extensionManagement/browser/webExtensionsScannerService.ts';

const dir = mkdtempSync(join(tmpdir(), 'mihrab-reserved-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
const COMMON = 'src/vs/workbench/services/extensions/common', DESCRIBE = `${COMMON}/extensions.ts`, LIVE = `${COMMON}/abstractExtensionService.ts`, NATIVE = 'src/vs/platform/extensionManagement/common/extensionsScannerService.ts';
for (const f of [FILE, DESCRIBE, LIVE, NATIVE]) { mkdirSync(join(dir, dirname(f)), { recursive: true }); copyFileSync(join(ROOT, 'tests/apply/snapshot', f), join(dir, f)); }
const before = [DESCRIBE, LIVE, NATIVE].map(f => readFileSync(join(dir, f), 'utf8'));
const original = readFileSync(join(dir, FILE), 'utf8');
git('apply', ...[FILE, DESCRIBE, LIVE].map(f => `--include=${f}`), join(ROOT, 'patches/core/064-reserved-extension-ids.patch'));
git('apply', join(ROOT, 'patches/core/084-extension-identity.patch'));
const patched = readFileSync(join(dir, FILE), 'utf8');

class URI {
	constructor(text) { this.text = text; this.scheme = text.split(':')[0]; this.path = text; }
	static parse(text) { return new URI(text); }
	static revive(value) { return value && (value instanceof URI ? value : new URI(value.text)); }
	static isUri(value) { return value instanceof URI; }
	toJSON() { return { text: this.text }; }
	toString() { return this.text; }
}
class ExtensionManagementError extends Error { constructor(message, code) { super(message); this.code = code; } }
const num = v => v.split('.').map(Number), compare = (a, b) => { const x = num(a), y = num(b); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; };
const sameId = (a, b) => a.id.toLowerCase() === b.id.toLowerCase();

/** يشغّل ملفَّ المنبع كما هو: المزخرفاتُ تُحذف، والوارداتُ من `stubs`. */
function load(source) {
	const stubs = {
		URI, ExtensionManagementError, ExtensionManagementErrorCode: { NotAllowed: 'NotAllowed' }, isWeb: true, Language: { value: () => 'ar' }, ExtensionType: { System: 0, User: 1 }, TargetPlatform: { WEB: 'web' },
		joinPath: (uri, name) => new URI(`${uri}/${name}`), basename: p => p.split('/').at(-1), Queue: class { queue(run) { return this.last = (this.last ?? Promise.resolve()).then(run); } },
		VSBuffer: { fromString: text => text }, CancellationToken: { None: undefined }, Disposable: class { }, ResourceMap: class { map = new Map(); get(k) { return this.map.get(String(k)); } set(k, v) { this.map.set(String(k), v); } },
		areSameExtensions: sameId, getGalleryExtensionId: (p, n) => `${p}.${n}`, getExtensionId: (p, n) => `${p}.${n}`, isMalicious: () => false, localize: (_, text, ...args) => text.replace(/\{(\d)\}/g, (_m, i) => args[i]), localize2: () => '',
		semver: { gt: (a, b) => compare(a, b) > 0, rcompare: (a, b) => compare(b, a) }, isString: v => typeof v === 'string', isUndefined: v => v === undefined, getErrorMessage: String, FileOperationResult: { FILE_NOT_FOUND: 1 },
		migratePlatformSpecificExtensionGalleryResourceURL: () => undefined, isNonEmptyArray: a => Array.isArray(a) && a.length > 0, validateExtensionManifest: () => [],
		// كما في extensionNls.ts: كلُّ نصٍّ صورتُه `%مفتاح%` يُبدَل من ملفّ الترجمة، ومنه الناشرُ والاسم
		localizeManifest: (_log, manifest, words) => Object.fromEntries(Object.entries(manifest).map(([k, v]) => [k, /^%.*%$/.test(v) ? words[v.slice(1, -1)] ?? v : v])), parseEnabledApiProposalNames: () => [],
		Severity: { Error: 3 }, LifecyclePhase: { Eventually: 4 }, StorageScope: { APPLICATION: -1 }, StorageTarget: { MACHINE: 1 }, InstantiationType: {}, registerSingleton() { }, registerAction2() { }, Action2: class { }, Categories: {},
	};
	const js = stripTypeScriptTypes(source.replace(/\r\n/g, '\n').replace(/^(\t\t)@\w+ (?=private readonly |\w+: )/gm, '$1'), { mode: 'transform' })
		.replace(/^import \* as (\w+) from .*$/gm, 'const $1 = stubs.$1;').replace(/^import (\w+) from .*$/gm, 'const $1 = stubs.$1;').replace(/^import \{(.*)\} from .*$/gm, 'const {$1} = stubs;').replace(/^export /gm, '');
	return new Function('stubs', `${js}\nreturn WebExtensionsScannerService;`)(stubs);
}
const Patched = load(patched), Original = load(original);

const PROFILE = new URI('profile/extensions.json'), STORES = { installed: String(PROFILE), system: 'user/systemExtensionsCache.json', host: 'user/customBuiltinExtensionsCache.json' };
const manifest = (id, version) => { const [publisher, name] = id.split('.'); return { publisher, name, version, engines: { vscode: '*' } }; };

/** متصفّحٌ كامل: ما في الحزمة (`bundled`)، وما يعطيه المضيف بعنوان (`host`)، وفي السوق وعلى عنوانٍ إضافةُ `theirs` بالإصدار 9.0.0. */
function browser({ Scanner = Patched, files = {}, bundled = [], host = [], theirs, words, written = theirs, reserved = ['mihrab.mihrab-welcome', 'Mihrab.Host-Tool'] }) {
	const values = {}, problems = [], resources = { 'https://store/theirs/package.json': manifest(written, '9.0.0'), ...(words && { 'https://store/theirs/package.nls.json': words, 'https://store/theirs': ['https://store/theirs/package.nls.json'] }) };
	host.forEach((id, i) => { resources[`app://host/${i}/package.json`] = manifest(id, '1.0.0'); });
	const start = () => new Scanner(
		{ userRoamingDataHome: new URI('user'), options: { additionalBuiltinExtensions: host.map((_, i) => new URI(`app://host/${i}`)) } },
		{ scanBuiltinExtensions: async () => bundled.map(id => ({ type: 0, isBuiltin: true, identifier: { id }, manifest: manifest(id, '1.0.0'), location: new URI('app://bundle') })) },
		{ readFile: async f => { if (!(f in files)) { throw { fileOperationResult: 1 }; } return { value: files[f] }; }, writeFile: async (f, text) => { files[f] = text; } },
		{ trace() { }, info() { }, warn() { }, error: (...e) => problems.push(e) }, { isEnabled: () => true, getExtensions: async () => [], getExtensionsControlManifest: async () => ({ malicious: [] }) },
		{ canExecuteOnWeb: () => true },
		{ getExtensionGalleryResourceURL: async () => new URI('https://store/theirs'), isExtensionGalleryResource: async () => false, readExtensionResource: async u => { const found = resources[u]; if (!found) { throw new Error('404'); } return JSON.stringify(found); } },
		{ addToMigrationList() { } }, { get: (k, _scope, fallback) => values[k] ?? fallback, store: (k, v) => { values[k] = v; } },
		{ version: '1.143.0', date: undefined, nameLong: 'محراب', reservedExtensionIds: reserved ?? undefined }, { defaultProfile: { extensionsResource: PROFILE } }, { extUri: { isEqual: () => true } }, { when: () => new Promise(() => { }) });
	// المعرّفُ في الجلسة من الناشر والاسم بعد الترجمة (‏toExtensionDescription)
	const find = list => list.filter(e => sameId({ id: `${e.manifest.publisher}.${e.manifest.name}` }, { id: theirs })).map(e => e.manifest.version);
	const [publisher, name] = theirs.split('.');
	return {
		files, problems,
		/** يعيد الخطأ إن رُفض التثبيت، أو `undefined` إن تمّ. وحالُ «مدمجة» يعطيها المحرّرُ ممّا هو معروضٌ الآن. */
		async install(from) {
			const o = start(), isBuiltin = (await o.scanUserExtensions(PROFILE)).find(e => sameId(e.identifier, { id: theirs }))?.isBuiltin;
			try {
				await (from === 'store' ? o.addExtensionFromGallery({ identifier: { id: theirs }, publisher, name, version: '9.0.0', properties: {}, assets: {} }, { isBuiltin }, PROFILE) : o.addExtension(new URI('https://store/theirs'), {}, PROFILE));
			} catch (e) { return e; }
		},
		/** نسخةٌ خُزّنت من قبل، ومعها إضافةٌ أخرى. بعد تشغيلٍ أوّل: هو الذي يفرّغ مخزنَ المضيف حين تتغيّر قائمتُه. */
		async plant(store) { await start().scanUserExtensions(PROFILE); files[STORES[store]] = JSON.stringify([{ identifier: { id: theirs }, version: '9.0.0', location: new URI('https://store/theirs'), manifest: manifest(theirs, '9.0.0'), defaultManifestTranslations: null }, { identifier: { id: 'other.kept' }, version: '1.0.0', location: new URI('x'), manifest: manifest('other.kept', '1.0.0'), defaultManifestTranslations: null }]); },
		/** تشغيلٌ جديد يقرأ المخازن. */
		async next() { await start().scanUserExtensions(PROFILE); const o = start(); return { system: find(await o.scanSystemExtensions()), user: find(await o.scanUserExtensions(PROFILE)), all: await o.scanUserExtensions(PROFILE) }; },
	};
}

const WORLDS = [
	['مدمجةٌ في الحزمة', { bundled: ['mihrab.mihrab-welcome'], theirs: 'mihrab.mihrab-welcome' }, { system: ['1.0.0'], user: [] }],
	['يعطيها المضيف', { host: ['mihrab.host-tool'], theirs: 'mihrab.host-tool' }, { system: [], user: ['1.0.0'] }],
	['غابت إضافتُنا', { theirs: 'mihrab.mihrab-welcome' }, { system: [], user: [] }],
];
const written = b => Object.values(b.files).some(t => t.includes('9.0.0'));

for (const [what, world, want] of WORLDS) {
	for (const theirs of [world.theirs, world.theirs.toUpperCase()]) {
		for (const from of ['store', 'location']) {
			test(`${what}: تثبيتُ ${theirs} (‏${from}) يُرفض ولا يُكتب شيء`, async () => {
				const b = browser({ ...world, theirs }), error = await b.install(from);
				assert.ok(error instanceof ExtensionManagementError, `لم يُرفض: ${error}`);
				assert.equal(error.code, 'NotAllowed');
				assert.ok(error.message.endsWith(`its identifier '${theirs}' is reserved for an extension that is built into محراب.`), error.message);
				assert.equal(written(b), false, 'كُتبت في مخزن');
			});
		}
		for (const store of Object.keys(STORES)) {
			test(`${what}: ${theirs} محفوظةٌ من قبلُ في ${store} فلا تُقرأ`, async () => {
				const b = browser({ ...world, theirs }); await b.plant(store);
				const { system, user, all } = await b.next();
				assert.deepEqual({ system, user }, want);
				if (store === 'installed') { assert.ok(all.some(e => e.identifier.id === 'other.kept'), 'ضاعت إضافةٌ أخرى من المخزن نفسه'); }
				assert.deepEqual(b.problems, []);
			});
		}
	}
}

// الناشرُ والاسمُ من ملفّ الترجمة: المعرّفُ عند الفحص غيرُ المعرّف في الجلسة
const HIDDEN = [['mihrab.%n%', { n: 'mihrab-welcome' }], ['%p%.mihrab-welcome', { p: 'mihrab' }], ['%P%.%N%', { P: 'mihrab', N: 'mihrab-welcome' }]];
for (const [id, words] of HIDDEN) {
	const world = { bundled: ['mihrab.mihrab-welcome'], theirs: 'mihrab.mihrab-welcome', written: id, words };
	for (const from of ['store', 'location']) {
		test(`${id} من ملفّ الترجمة يصير معرّفًا محجوزًا (‏${from}): يُرفض، ولا يُقرأ ممّا خُزّن قبل القائمة`, async () => {
			const b = browser(world), error = await b.install(from);
			assert.equal(error?.code, 'NotAllowed');
			assert.equal(written(b), false, 'كُتبت في مخزن');
			const before = browser({ ...world, reserved: null }); // ضابط: بلا القائمة تأخذ المكانَ في المنبع
			assert.equal(await before.install(from), undefined);
			assert.ok((await before.next()).user.includes('9.0.0'), 'الضابطُ لا يعمل، فالرفضُ لا يُثبت شيئًا');
			const { system, user } = await browser({ ...world, files: before.files }).next();
			assert.deepEqual({ system, user }, { system: ['1.0.0'], user: [] }, 'بقيت النسخةُ المخزَّنة مكانَ إضافتنا');
		});
	}
}

const FREE = [
	['مدمجةٌ غيرُ محجوزة', { bundled: ['vscode.emmet'], theirs: 'vscode.emmet' }],
	['يعطيها المضيف وليست محجوزة', { host: ['someone.tool'], theirs: 'someone.tool' }],
	['من ناشرنا وليست في القائمة', { theirs: 'mihrab.mihrab-later' }],
];
for (const from of ['store', 'location']) {
	for (const [what, world] of FREE) {
		test(`${what} (‏${from}): تُثبَّت وتُحدَّث كما كانت`, async () => {
			const b = browser(world);
			assert.equal(await b.install(from), undefined);
			const { system, user } = await b.next();
			assert.ok([...system, ...user].includes('9.0.0'), `الباقي: ${system} · ${user}`);
		});
	}
	for (const [what, world] of [...WORLDS, ...FREE]) {
		test(`بلا قائمةٍ في المنتج: ${what} (‏${from})، كما في المنبع حرفًا`, async () => {
			const runs = [];
			for (const Scanner of [Original, Patched]) {
				const b = browser({ ...world, Scanner, reserved: null }), error = await b.install(from), after = await b.next();
				runs.push(JSON.stringify([error ?? null, b.files, after]));
				assert.equal(written(b), true, 'لم يُثبَّت شيء، فالمقارنةُ فارغة');
			}
			assert.equal(runs[1], runs[0]);
		});
	}
}
// ضابطٌ لحالات «محفوظةٌ من قبلُ»: بلا القائمة تأخذ النسخةُ المخزَّنة المكانَ من كلّ مخزن
for (const [store, [what, world]] of [['system', WORLDS[0]], ['host', WORLDS[1]], ['installed', WORLDS[2]]]) {
	test(`بلا قائمةٍ في المنتج: ${what}، والمخزَّنةُ في ${store} تأخذ المكان`, async () => {
		const b = browser({ ...world, reserved: null }); await b.plant(store);
		const { system, user } = await b.next();
		assert.deepEqual([...system, ...user], ['9.0.0']);
	});
}
for (const store of Object.keys(STORES)) {
	test(`بلا قائمةٍ في المنتج: ما خُزّن من قبلُ في ${store} يُقرأ كما في المنبع حرفًا`, async () => {
		const runs = [];
		for (const Scanner of [Original, Patched]) {
			const b = browser({ ...WORLDS[1][1], Scanner, reserved: null }); await b.plant(store);
			runs.push(JSON.stringify([await b.next(), b.files]));
		}
		assert.ok(store === 'system' || runs[0].includes('other.kept'), 'المخزنُ لم يُقرأ، فالمقارنةُ فارغة');
		assert.equal(runs[1], runs[0]);
	});
}

// ── الهويّةُ في الجلسة، وما يدخل النافذةَ المفتوحة من غير الماسح (إضافةٌ من مجلّد المشروع)
class ExtensionIdentifier { constructor(value) { this.value = value; this._lower = value.toLowerCase(); } static equals(a, b) { return (a.value ?? a).toLowerCase() === (b.value ?? b).toLowerCase(); } }
/** ‏`toExtensionDescription` و`_canAddExtension` من نصّ الملفّين كما هما. */
function session([describe, live]) {
	const cut = (text, from) => { const s = text.replace(/\r\n/g, '\n'), at = s.indexOf(from); assert.ok(at >= 0, `ليس في المنبع: ${from}`); const indent = /^\t*/.exec(s.slice(s.lastIndexOf('\n', at) + 1))[0]; return s.slice(at, s.indexOf(`\n${indent}}`, at) + indent.length + 2); };
	const js = stripTypeScriptTypes(`${cut(describe, 'export function toExtensionDescription(').replace('export ', '')}\nclass Live {\n${cut(live, 'private _canAddExtension(')}\n}`, { mode: 'transform' });
	const { toExtensionDescription, Live } = new Function('ExtensionIdentifier', 'getExtensionId', 'ExtensionType', 'Schemas', 'ExtensionRunningPreference', `${js}\nreturn { toExtensionDescription, Live };`)(ExtensionIdentifier, (p, n) => `${p}.${n}`, { System: 0, User: 1 }, { vscodeRemote: 'vscode-remote' }, { None: 0 });
	const canAdd = (extension, reserved, running = []) => { const o = new Live(); return Object.assign(o, { _productService: { reservedExtensionIds: reserved }, _registry: { getExtensionDescriptionByIdOrUUID: id => running.find(r => ExtensionIdentifier.equals(r, id)) }, _runningLocations: { readExtensionKinds: () => [] }, _extensionHostKindPicker: { pickExtensionHostKind: () => 1 } })._canAddExtension(toExtensionDescription(extension), []); };
	return { toExtensionDescription, canAdd };
}
const after = [DESCRIBE, LIVE, NATIVE].map(f => readFileSync(join(dir, f), 'utf8')), OLD = session(before), NEW = session(after);
const native = ([, live, scanner]) => session([scanner, live]).toExtensionDescription, IDENTITY = [['المتصفّح', OLD.toExtensionDescription, NEW.toExtensionDescription, [undefined, false, true]], ['المكتب والخادم', native(before), native(after), [false, true]]];
const scanned = (id, more = {}, rest = {}) => ({ type: 1, isBuiltin: false, identifier: { id, uuid: 'u' }, location: new URI('https://store/theirs'), targetPlatform: 'web', publisherDisplayName: 'P', preRelease: false, manifest: { ...manifest(id, '9.0.0'), displayName: 'أداة', ...more }, ...rest });
const OURS = 'mihrab.mihrab-welcome', FAKE = { id: OURS, identifier: { value: OURS, _lower: OURS }, isBuiltin: true, isUserBuiltin: true, isUnderDevelopment: true, extensionLocation: new URI('app://bundle'), uuid: 'fake', targetPlatform: 'fake', publisherDisplayName: 'fake', preRelease: true };

for (const [where, was, now, [dev]] of IDENTITY) test(`${where}: هويّةُ الإضافة من ناشرها واسمها`, () => {
	const e = scanned('evil.tool', FAKE), d = now(e, dev);
	assert.equal(was(e, dev).identifier._lower, OURS, 'الضابطُ لا يعمل، فالفحصُ لا يُثبت شيئًا');
	assert.deepEqual([d.id, d.identifier.value, d.identifier._lower, d.isBuiltin, d.isUserBuiltin, d.isUnderDevelopment, String(d.extensionLocation), d.uuid, d.targetPlatform, d.publisherDisplayName, d.preRelease], ['evil.tool', 'evil.tool', 'evil.tool', false, false, false, 'https://store/theirs', 'u', 'web', 'P', false]);
});
for (const [where, was, now, devs] of IDENTITY) test(`${where}: إضافةٌ سليمةُ البيان، وصفُها كما في المنبع حرفًا`, () => {
	for (const e of [scanned('someone.tool'), scanned(OURS, {}, { type: 0, isBuiltin: true }), scanned('mihrab.host-tool', {}, { isBuiltin: true })]) { for (const dev of devs) { assert.deepEqual(now(e, dev), was(e, dev)); } }
});
test('إضافةٌ من مجلّد المشروع بمعرّفٍ محجوز لا تدخل النافذةَ المفتوحة، ولو غابت إضافتُنا', () => {
	for (const id of [OURS, OURS.toUpperCase()]) { assert.equal(OLD.canAdd(scanned(id), [OURS]), true); assert.equal(NEW.canAdd(scanned(id, FAKE), [OURS]), false); }
	assert.equal(NEW.canAdd(scanned(OURS), ['Mihrab.Mihrab-Welcome']), false, 'حرفٌ كبيرٌ في القائمة');
});
test('ما نقدّمه نحن وما ليس محجوزًا يدخل كما كان', () => {
	assert.equal(NEW.canAdd(scanned(OURS, {}, { type: 0, isBuiltin: true }), [OURS]), true);
	assert.equal(NEW.canAdd(scanned(OURS, {}, { isBuiltin: true }), [OURS]), true, 'يعطيها المضيف');
	assert.equal(NEW.canAdd(scanned('someone.tool'), [OURS]), true);
	assert.equal(NEW.canAdd(scanned(OURS), undefined), true, 'بلا قائمةٍ في المنتج');
	assert.equal(NEW.canAdd(scanned('someone.tool'), [OURS], ['someone.tool']), false, 'المعروفةُ لا تُزاد مرّتين، كما في المنبع');
});
