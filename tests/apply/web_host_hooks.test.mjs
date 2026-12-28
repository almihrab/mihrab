// [T450] رقعة 065: من يضع محرابَ المتصفّح داخل تطبيقٍ يفتح الروابطَ بنفسه، ويطلب حفظَ الحالة قبل أن يوقف النظامُ الصفحة.
//
// هذا الاختبار:
//   ١. يطبّق الرقعةَ على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل منها window.ts كاملًا، والوارداتُ بدائلُ صغيرةٌ تسجّل ما يُفتح.
//   ٣. يفتح روابطَ بمضيفٍ يأخذها وبمضيفٍ لا يأخذها، ويقارن بملفّ المنبع قبل الرقعة.
//
// الاستعمال (‏node ‏22.13 أو أحدث، وCI على ‏24): node tests/apply/web_host_hooks.test.mjs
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
const WINDOW = 'src/vs/workbench/browser/window.ts', API = 'src/vs/workbench/browser/web.api.ts';

const dir = mkdtempSync(join(tmpdir(), 'mihrab-host-hooks-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
mkdirSync(join(dir, dirname(WINDOW)), { recursive: true });
for (const file of [WINDOW, API]) { copyFileSync(join(ROOT, 'tests/apply/snapshot', file), join(dir, file)); }
const original = readFileSync(join(dir, WINDOW), 'utf8');
git('apply', join(ROOT, 'patches/core/065-web-host-hooks.patch'));
const patched = readFileSync(join(dir, WINDOW), 'utf8');

/** متصفّحٌ كامل: يشغّل ملفَّ المنبع كما هو، ويسجّل في `seen` كلَّ ما يُفتح وما يُعرض. */
function browser(source, { options, safari = false, blocked = false, phone = false } = {}) {
	const seen = [], commands = new Map(), flushes = [];
	let opener, finishFlush;
	const mainWindow = {
		HTMLElement: class { focus() { } }, document: { body: {} }, setTimeout() { }, clearTimeout() { },
		location: { set href(url) { seen.push(['location', url]); }, reload() { } },
	};
	const IStorageService = Symbol('IStorageService');
	const known = {
		mainWindow, isSafari: safari, isIOS: phone, isMacintosh: false, isMobileStandalone: () => phone, getZoomFactor: () => 1, onDidChangeZoomLevel: () => ({}),
		windowOpenWithSuccess: (url, noOpener) => { seen.push(['open', url, noOpener]); return !blocked; }, windowOpenPopup: url => seen.push(['popup', url]), windowOpenNoOpener: url => seen.push(['tab', url]),
		matchesScheme: (url, scheme) => url.startsWith(`${scheme}:`), Schemas: { http: 'http', https: 'https', vscodeUserData: 'vscode-userdata' }, localize: (_key, text) => text, Severity: { Info: 1, Warning: 2 },
		MarkdownString: class { }, Disposable: class { _register(d) { return d; } }, addDisposableListener: () => ({}), EventType: {},
		CommandsRegistry: { registerCommand(id, run) { assert.ok(!commands.has(id), `الأمرُ ${id} مسجَّلٌ مرّتين`); commands.set(id, run); } },
		IStorageService, WillSaveStateReason: { NONE: 0, SHUTDOWN: 1 },
	};
	const names = [...source.matchAll(/^import (?:(\w+) from|\{(.*)\} from) /gm)].flatMap(m => m[1] ?? m[2].split(',').map(n => n.trim()));
	assert.ok(names.includes('IOpenerService') && names.includes('Severity'), 'لم تُقرأ الواردات');
	const js = stripTypeScriptTypes(source.replace(/\r\n/g, '\n').replace(/^(\t\t)@\w+ (?=(?:private|protected) readonly |\w+: )/gm, '$1'), { mode: 'transform' }).replace(/^import .*$/gm, '').replace(/^export /gm, '');
	const BrowserWindow = new Function(...names, `${js}\nreturn BrowserWindow;`)(...names.map(n => n in known ? known[n] : (() => { })));
	const layout = { getContainer: () => ({ style: { setProperty() { } } }), mainContainer: {}, activeContainer: {} }, event = () => ({});
	new BrowserWindow(
		{ setDefaultExternalOpener(o) { opener = o; } },
		{ onWillShutdown: event, withExpectedShutdown: (_reason, run) => { seen.push(['expected shutdown']); run(); } },
		{ prompt: async p => { seen.push(['dialog', p.message]); } },
		{ registerFormatter: () => ({}) }, { nameLong: 'محراب', urlProtocol: 'mihrab' },
		{ options }, layout, {}, { onDidChangeFullScreen: event, withExpectedShutdown: run => run() }, { onDidShowContextMenu: event, onDidHideContextMenu: event });
	const storage = { flush: reason => { flushes.push(reason); return new Promise(done => { finishFlush = done; }); } };
	return {
		seen, commands, flushes, finishFlush: () => finishFlush(),
		open: async url => ({ result: await opener.openExternal(url), seen: seen.splice(0) }),
		run: id => commands.get(id)({ get: service => { assert.equal(service, IStorageService); return storage; } }),
	};
}

const URLS = ['https://example.com/مسار?q=1#x', 'http://localhost:3000/', 'mailto:someone@example.com', 'mihrab://file/x'];
const PLACES = [['كروم', {}], ['سفاري', { safari: true }], ['سفاري والنافذةُ ممنوعة', { safari: true, blocked: true }], ['آيفون', { safari: true, phone: true }]];
const TRUSTED = { openerAllowedExternalUrlPrefixes: ['https://example.com'] };

for (const [where, place] of PLACES) {
	for (const url of URLS) {
		test(`${where}: مضيفٌ يأخذ ${url} فلا يفتح المتصفّحُ شيئًا`, async () => {
			for (const answer of [true, Promise.resolve(true)]) {
				const asked = [], b = browser(patched, { ...place, options: { ...TRUSTED, externalURLOpener: { openExternal: u => { asked.push(u); return answer; } } } });
				assert.deepEqual(await b.open(url), { result: true, seen: [] });
				assert.deepEqual(asked, [url], 'المضيفُ لم يُسأل مرّةً واحدةً بالعنوان كما هو');
			}
		});
		for (const trusted of [undefined, TRUSTED]) {
			test(`${where}: ما لا يأخذه المضيفُ من ${url} يُفتح كما في المنبع${trusted ? '، والعنوانُ موثوق' : ''}`, async () => {
				const want = await browser(original, { ...place, options: trusted }).open(url);
				assert.ok(want.seen.length > 0, 'المنبعُ لم يفتح شيئًا، فالمقارنةُ فارغة');
				const hosts = { 'بلا خيار': {}, 'قال لا': { externalURLOpener: { openExternal: () => false } }, 'لم يقل شيئًا': { externalURLOpener: { openExternal() { } } }, 'قال لا بعد حين': { externalURLOpener: { openExternal: async () => false } } };
				for (const [what, host] of Object.entries(hosts)) {
					assert.deepEqual(await browser(patched, { ...place, options: { ...trusted, ...host } }).open(url), want, what);
				}
				if (!trusted) { assert.deepEqual(await browser(patched, place).open(url), want, 'بلا خياراتٍ أصلًا'); }
			});
		}
	}
}

test('المضيفُ يُسأل قبل أن يُفتح شيء، ويُنتظر جوابُه', async () => {
	let answer;
	const b = browser(patched, { options: { externalURLOpener: { openExternal: () => new Promise(done => { answer = done; }) } } });
	const opening = b.open(URLS[0]);
	await new Promise(setImmediate);
	assert.deepEqual(b.seen, [], 'فُتح قبل الجواب');
	answer(false);
	assert.deepEqual((await opening).seen, [['tab', URLS[0]]]);
});

test('مضيفٌ مكتوبٌ صنفًا يُنادى بـthis', async () => {
	const host = new class { asked = []; openExternal(url) { this.asked.push(url); return true; } };
	assert.deepEqual(await browser(patched, { options: { externalURLOpener: host } }).open(URLS[0]), { result: true, seen: [] });
	assert.deepEqual(host.asked, [URLS[0]]);
});

test('مضيفٌ يرمي خطأً: يصل الخطأُ ولا يُفتح الرابط', async () => {
	const b = browser(patched, { options: { externalURLOpener: { openExternal() { throw new Error('خطأُ المضيف'); } } } });
	await assert.rejects(b.open(URLS[0]), /خطأُ المضيف/, 'خطأُ المضيف ابتُلع');
	assert.deepEqual(b.seen, []);
});

test('الخيارُ معلنٌ في خيارات create', () => {
	assert.match(readFileSync(join(dir, API), 'utf8'), /interface IWorkbenchConstructionOptions \{[^]*?\n\treadonly externalURLOpener\?: IExternalURLOpener;[^]*?\n\}/);
});

test('أمرُ الحفظ يحفظ الحالةَ الآن، ولا ينتهي قبل أن تُكتب', async () => {
	const b = browser(patched);
	assert.deepEqual(b.flushes, [], 'حُفظت بلا طلب');
	let done = false;
	const saving = b.run('_workbench.flushStorage').then(() => { done = true; });
	assert.deepEqual(b.flushes, [1], 'لم يُطلب الحفظُ الفوريّ (‏SHUTDOWN) مرّةً واحدة');
	await new Promise(setImmediate);
	assert.equal(done, false, 'انتهى الأمرُ قبل الكتابة');
	b.finishFlush();
	await saving;
});

test('حفظٌ لم يُكتب: يصل الخطأُ إلى المضيف', async () => {
	const failing = { flush: async () => { throw new Error('القرصُ ممتلئ'); } };
	await assert.rejects(browser(patched).commands.get('_workbench.flushStorage')({ get: () => failing }), /القرصُ ممتلئ/, 'خطأُ الكتابة ابتُلع');
});

test('والرقعةُ لا تزيد من الأوامر غيرَه', () => {
	const before = [...browser(original).commands.keys()], after = [...browser(patched).commands.keys()];
	assert.ok(before.length > 0, 'المنبعُ بلا أوامر، فالمقارنةُ فارغة');
	assert.deepEqual(after.filter(id => id !== '_workbench.flushStorage'), before);
	assert.equal(after.length, before.length + 1);
});
