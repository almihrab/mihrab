// [T450] رقعة 066: من يضع محرابَ المتصفّح داخل تطبيقٍ يخدم موارِدَ صفحات الإضافات من مخطَّطه، ويعرف أيُّ صفحةٍ تطلب وما المسموحُ لها.
//
// هذا الاختبار:
//   ١. يطبّق الرقعتين 065 و066 على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل ملفّاتِ المنبع كاملةً، والوارداتُ بدائلُ صغيرة: العناوينَ، وصفحةَ الإضافة في عاملها، وطرفَها في النافذة، وقارئَ ملفّات الإضافات،
//      ومواضعَ الوصل بينها، وسياساتِ الأمان التي يكتبها المحرّر.
//   ٣. بلا الخيار يقارن العناوينَ وسياسةَ الأمان بملفّات المنبع قبل الرقعة حرفًا. وبالخيار يقيس المعرّفَ والجذور.
//
// الاستعمال (‏node ‏22.13 أو أحدث، وCI على ‏24): node tests/apply/webview_resource_host.test.mjs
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
const PATCHES = ['065-web-host-hooks', '066-webview-resource-host'].map(n => join(ROOT, `patches/core/${n}.patch`));

const dir = mkdtempSync(join(tmpdir(), 'mihrab-webview-host-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
const files = [...new Set(PATCHES.flatMap(p => [...readFileSync(p, 'utf8').matchAll(/^--- a\/(.+?)\r?$/gm)].map(m => m[1])))];
git('init', '-q');
for (const f of files) { mkdirSync(join(dir, dirname(f)), { recursive: true }); copyFileSync(join(ROOT, 'tests/apply/snapshot', f), join(dir, f)); }
const read = () => Object.fromEntries(files.map(f => [f.replace('src/vs/', ''), readFileSync(join(dir, f), 'utf8').replace(/\r\n/g, '\n')]));
const original = read();
for (const p of PATCHES) { git('apply', p); }
const patched = read();

class URI {
	constructor(p) { Object.assign(this, { scheme: '', authority: '', path: '', query: '', fragment: '' }, p); }
	static from(p) { return new URI({ ...p, authority: p.authority ?? '', query: p.query ?? '', fragment: p.fragment ?? '' }); }
	static parse(text) { const m = /^([^:]+):(?:\/\/([^/]*))?([^?#]*)/.exec(text); return new URI({ scheme: m[1], authority: m[2] ?? '', path: m[3] }); }
	static revive(u) { return u; }
	with(p) { return new URI({ ...this, ...p }); }
	/** المضيفُ بحروفٍ صغيرةٍ ومرمَّزٌ كما في المنبع: ‏`+` تخرج `%2B`، إلّا مع `skipEncoding`. */
	toString(skipEncoding) {
		const host = this.authority.toLowerCase();
		return `${this.scheme}://${skipEncoding ? host : encodeURIComponent(host).replaceAll('%3A', ':')}${this.path}${this.query && '?' + this.query}${this.fragment && '#' + this.fragment}`;
	}
}
class Emitter { listeners = new Set(); event = f => { this.listeners.add(f); return { dispose: () => this.listeners.delete(f) }; }; fire(x) { for (const f of [...this.listeners]) { f(x); } } dispose() { this.listeners.clear(); } }
class Disposable { _register(d) { return d; } dispose() { } }
class DisposableStore { list = []; add(d) { this.list.push(d); return d; } dispose() { for (const d of this.list) { d?.dispose(); } } }

/** يشغّل ملفَّ المنبع كما هو: المزخرفاتُ تُحذف، والوارداتُ من `stubs`، وما ليس فيها دالّةٌ فارغة. */
function load(source, exported, stubs) {
	const names = [], body = source.replace(/^import type .*$/gm, '').replace(/^import '[^']+';$/gm, '').replaceAll('import.meta', '({})')
		.replace(/^import (\w+) from .*$/gm, (_, n) => { names.push(n); return ''; }).replace(/^import \* as (\w+) from .*$/gm, (_, n) => { names.push(n); return ''; })
		.replace(/^import (?:type )?\{([^}]*)\} from .*$/gm, (_, list) => { names.push(...list.split(',').map(n => n.trim().replace(/^type /, '').split(' as ').at(-1)).filter(Boolean)); return ''; })
		.replace(/^(\t\t)@\w+(?:<\w+>)?\s+(?=(?:private |protected )?(?:readonly )?\w+: )/gm, '$1');
	const js = stripTypeScriptTypes(body, { mode: 'transform' }).replace(/^export (?=(?:abstract |async )?(?:const|let|function|class|var))/gm, '');
	return new Function(...names, `${js}\nreturn {${exported}};`)(...names.map(n => n in stubs ? stubs[n] : class { }));
}

/** ما لا يهمّ الحالة: كلُّ خاصّيّةٍ منه ونداءٍ عليه يعيد مثلَه، ونصُّه حرف. */
const any = () => new Proxy(function () { }, {
	get: (_, key) => key === Symbol.toPrimitive ? () => 'x' : key === 'then' ? undefined : key === Symbol.iterator ? function* () { } : any(), apply: () => any(), construct: () => any(),
});

/** محرّرٌ كامل: `scheme` ما يعطيه المضيف، وبلاه لا خيار. */
function editor(src, scheme) {
	const network = load(src['base/common/network.ts'], src === original ? 'Schemas, COI' : 'Schemas, COI, WebviewResources', { URI, isWeb: true, isNative: false });
	const { Schemas, WebviewResources } = network;
	if (scheme) { WebviewResources.setScheme(scheme); }
	const CharCode = { a: 97, z: 122, A: 65, Z: 90, Digit0: 48, Digit9: 57 };
	const common = load(src['workbench/contrib/webview/common/webview.ts'], src === original ? 'asWebviewUri, webviewGenericCspSource' : 'asWebviewUri, getWebviewGenericCspSource, getWebviewHostCspSource', { URI, CharCode, Schemas, WebviewResources });
	const shared = { ...common, ...network, WebviewResources, URI, Emitter, Disposable, DisposableStore };

	const { ExtHostWebview } = load(src['workbench/api/common/extHostWebview.ts'], 'ExtHostWebview', {
		...shared, objects: { equals: () => false }, normalizeVersion: v => v, parseVersion: v => { const [majorBase, minorBase] = v.split('.').map(Number); return { majorBase, minorBase }; },
	});
	const { MainThreadWebviews } = load(src['workbench/api/browser/mainThreadWebviews.ts'], 'MainThreadWebviews', { ...shared, extHostProtocol: { ExtHostContext: {} }, serializeWebviewMessage: () => ({}), localize: (_k, t) => t });
	const fetched = [], { ExtensionResourceLoaderService } = load(src['platform/extensionResourceLoader/browser/extensionResourceLoaderService.ts'], 'ExtensionResourceLoaderService', {
		...shared, FileAccess: { uriToBrowserUri: u => u }, registerSingleton() { }, InstantiationType: {},
		AbstractExtensionResourceLoaderService: class { constructor(fileService) { this._fileService = fileService; } async isExtensionGalleryResource() { return false; } },
	});
	return {
		...common, WebviewResources, shared, cspSource: src === original ? common.webviewGenericCspSource : common.getWebviewGenericCspSource(),
		/** صفحةُ إضافةٍ كما تراها الإضافة. */
		page(handle, { location = URI.parse('file:///ext'), engine = '1.90', remote = { isRemote: false, authority: undefined } } = {}) {
			const sent = [], page = new ExtHostWebview(handle, { $setHtml: (_h, html) => sent.push(html) }, {}, remote, undefined, { engines: { vscode: engine }, extensionLocation: location }, { report() { } });
			return { page, sent };
		},
		/** النافذة: تُضاف إليها صفحاتٌ لها جذور. */
		window(options) {
			const main = new MainThreadWebviews({ getProxy: () => ({}) }, {}, {}, { options });
			return (handle, contentOptions) => {
				const closed = new Emitter(), never = () => ({ dispose() { } });
				const webview = { contentOptions, onDidClickLink: never, onMessage: never, onMissingCsp: never, onDidDispose: closed.event };
				main.addWebview(handle, webview, {});
				return { webview, close: () => closed.fire() };
			};
		},
		/** يقرأ ملفَّ إضافة، ويقول من أين. */
		async readExtension(uri) {
			const service = new ExtensionResourceLoaderService({ readFile: async () => ({ value: 'من نظام الملفّات' }) }), old = globalThis.fetch;
			globalThis.fetch = async u => { fetched.push(u); return { status: 200, text: async () => 'بـfetch' }; };
			try { return await service.readExtensionResource(uri); } finally { globalThis.fetch = old; }
		},
	};
}

const ID = '0f8fad5b-d9cb-469f-a165-70867728950e', APP = 'mihrab-app';
const RESOURCES = [
	['ملفٌّ على الجهاز', URI.parse('file:///home/مشروع/a b.png')], ['ملفٌّ بعيد', URI.parse('vscode-remote://ssh-remote%2Bhost/home/a.png')], ['مخطَّطُ إضافة', new URI({ scheme: 'my-files', authority: 'Folder-1.x', path: '/a.js', query: 'v=1', fragment: 'f' })],
	['من التطبيق نفسِه', URI.parse('mihrab-app://app/extensions/x/a.js')], ['رابطُ https', URI.parse('https://cdn.test/a.js')], ['رابطُ http', URI.parse('http://localhost:3000/a.js')],
];
const PLACES = [['إضافةٌ على الجهاز', {}], ['إضافةٌ من CDN', { location: URI.parse('https://cdn.test/ext') }], ['إضافةٌ بعيدة', { location: URI.parse('vscode-remote://host/ext'), remote: { isRemote: true, authority: 'host' } }], ['إضافةٌ قديمة', { engine: '1.50' }]];
const OLD = '<img src="vscode-resource:/home/a.png"><img src=\'vscode-webview-resource://x/my-files/b.png\'>';

for (const [where, place] of PLACES) {
	test(`بلا الخيار: ${where}: العناوينُ وسياسةُ الأمان والصفحةُ كما في المنبع حرفًا`, () => {
		const runs = [original, patched].map(src => {
			const { page, sent } = editor(src).page(ID, place);
			page.html = OLD;
			return [page.cspSource, sent, RESOURCES.map(([, u]) => page.asWebviewUri(u).toString())];
		});
		assert.ok(runs[0][2].every(u => u.length > 10) && runs[0][0].includes("'self' https://*.vscode-cdn.net"), 'المقارنةُ فارغة');
		assert.deepEqual(runs[1], runs[0]);
	});
}

test('بلا الخيار: لا تُسجَّل صفحةٌ عند أحد، وملفّاتُ الإضافات تُقرأ كما كانت', async () => {
	const uris = ['mihrab-app://app/x.json', 'https://cdn.test/x.json', 'http://a.test/x.json', 'data:text/plain,x', 'file:///x.json'].map(URI.parse), runs = [];
	for (const src of [original, patched]) {
		const e = editor(src), open = e.window(undefined);
		open(ID, {}).close(); e.window({})(ID, {}).close();
		runs.push(await Promise.all(uris.map(u => e.readExtension(u))));
	}
	assert.deepEqual(runs[0], ['من نظام الملفّات', 'بـfetch', 'بـfetch', 'بـfetch', 'من نظام الملفّات']);
	assert.deepEqual(runs[1], runs[0]);
});

for (const [what, uri] of RESOURCES) {
	const web = /^https?$/.test(uri.scheme);
	test(`بالخيار: ${what} ${web ? 'يبقى كما هو' : 'يُطلب من المضيف بمعرّف صفحته'}`, () => {
		const theirs = editor(original).page(ID).page.asWebviewUri(uri), ours = editor(patched, APP).page(ID).page.asWebviewUri(uri);
		assert.equal(ours.toString(), web ? uri.toString() : theirs.with({ scheme: APP, authority: `${ID}.${theirs.authority}` }).toString());
	});
}

test('بالخيار: صفحةُ إضافةٍ قديمةٍ يُكتب في عناوينها المعرّفُ والمخطَّط', () => {
	const { page, sent } = editor(patched, APP).page(ID, { engine: '1.50' });
	page.html = OLD;
	assert.equal(sent[0], `<img src="${APP}://${ID}.file%2B.vscode-resource.vscode-cdn.net/home/a.png"><img src='${APP}://${ID}.my-files%2B.vscode-resource.vscode-cdn.net/b.png'>`);
});

test('بالخيار: ما يطلبه المحرّرُ نفسُه بلا صفحةِ إضافةٍ بلا معرّف', () => {
	assert.equal(editor(patched, APP).asWebviewUri(URI.parse('mihrab-app://app/a.png')).toString(), `${APP}://mihrab-app%2Bapp.vscode-resource.vscode-cdn.net/a.png`);
});

test('بالخيار: عنوانٌ حُوِّل من قبلُ يبقى كما هو، كما يبقى https اليوم', () => {
	const { page } = editor(patched, APP).page(ID), once = page.asWebviewUri(URI.parse('file:///a.png'));
	assert.equal(page.asWebviewUri(once).toString(), once.toString());
	for (const own of ['vscode-cdn.net', 'x.vscode-resource.vscode-cdn.net.app']) {
		const uri = new URI({ scheme: APP, authority: own, path: '/a.png' });
		assert.notEqual(page.asWebviewUri(uri).toString(), uri.toString(), `ملفٌّ من التطبيق حُسب محوَّلًا: ${own}`);
	}
});

test('بالخيار: سياسةُ الأمان تسمح بمخطَّط المضيف وحدَه', () => {
	const e = editor(patched, APP);
	assert.equal(e.cspSource, `'self' ${APP}://*.vscode-cdn.net`);
	assert.equal(e.page(ID).page.cspSource, e.cspSource);
});

test('بالخيار: ملفّاتُ إضافةٍ على مخطَّط المضيف تُقرأ بـfetch', async () => {
	assert.equal(await editor(patched, APP).readExtension(URI.parse('mihrab-app://app/x.json')), 'بـfetch');
	assert.equal(await editor(patched, APP).readExtension(URI.parse('file:///x.json')), 'من نظام الملفّات');
});

test('المضيفُ يُسأل عن كلّ صفحةٍ بمعرّفها، وجذورُها ما هي عليه لحظةَ السؤال، وتُنسى حين تُغلق', () => {
	const pages = new Map(), forgotten = [];
	const provider = { scheme: APP, pages, registerWebview(id, roots) { this.pages.set(id, roots); return { dispose() { pages.delete(id); forgotten.push(id); } }; } };
	const open = editor(patched, APP).window({ webviewResourceProvider: provider });
	const first = open(ID, { localResourceRoots: ['أ'] }), second = open('second', {});
	assert.deepEqual([...pages.keys()], [ID, 'second']);
	assert.deepEqual(pages.get(ID)(), ['أ']);
	assert.deepEqual(pages.get('second')(), [], 'صفحةٌ حيّةٌ بلا جذورٍ تقول إنّها بلا جذور');
	first.webview.contentOptions = { localResourceRoots: ['ب'] };
	assert.deepEqual(pages.get(ID)(), ['ب'], 'الجذورُ القديمةُ باقية');
	first.close();
	assert.deepEqual([[...pages.keys()], forgotten], [['second'], [ID]]);
	second.close();
	assert.deepEqual(forgotten, [ID, 'second']);
});

test('مخطَّطٌ لا يصلح يُرفض: يدخل في سياسة الأمان', () => {
	for (const bad of ['http', 'https', 'file', '', 'App', 'a b', "x; script-src *", 'a:', '1a']) {
		assert.throws(() => editor(patched, APP).WebviewResources.setScheme(bad), /cannot be served/, bad);
	}
	const { WebviewResources } = editor(patched);
	assert.equal(WebviewResources.isServedByHost, false);
	WebviewResources.setScheme(APP);
	assert.deepEqual([WebviewResources.scheme, WebviewResources.isServedByHost], [APP, true]);
});

// مواضعُ الوصل وسياساتُ الأمان: كلُّ موضعٍ يُشغَّل من ملفّه، بلا الخيار كما كان، وبالخيار.
const BOTH = [['بلا الخيار، قبل الرقعة', original, undefined], ['بلا الخيار', patched, undefined], ['بالخيار', patched, APP]];
/** يشغّل `run` في الأحوال الثلاثة. و`want` ما يُنتظر بلا الخيار، و`hosted` ما يُنتظر به. */
const place = (what, run, want, hosted) => test(`${what}: بلا الخيار كما كان، وبالخيار كما يلزم المضيف`, async () => {
	for (const [when, src, scheme] of BOTH) { const e = editor(src, scheme); assert.deepEqual(await run(src, e.shared, e), scheme ? hosted : want, when); }
});
const csp = html => /http-equiv="Content-Security-Policy" content="([^"]*)"/.exec(html)[1].replace(/\s+/g, ' ').trim();

place('أنظمةُ الملفّات التي تُقرأ بـfetch', (src, shared) => {
	const { ExtensionService } = load(src['workbench/services/extensions/browser/extensionService.ts'], 'ExtensionService', { ...shared, registerSingleton() { } }), schemes = [];
	ExtensionService.prototype._initFetchFileSystem.call({ _register() { }, _fileService: { registerProvider: s => schemes.push(s) } });
	return schemes;
}, ['http', 'https'], ['http', 'https', APP]);

for (const [what, own] of [['صفحةٍ عاديّة', false], ['صفحةٍ تطلب ألّا يكون', true]]) {
	place(`عاملُ الخدمة في إطار ${what}`, (src, shared) => {
		const { WebviewElement } = load(src['workbench/contrib/webview/browser/webviewElement.ts'], 'WebviewElement', { ...shared, COI: { addSearchParam() { } } });
		let address;
		WebviewElement.prototype._initElement.call({
			id: 'i', origin: 'o', platform: 'p', _options: { disableServiceWorker: own }, _environmentService: {}, perfMark() { }, webviewContentEndpoint: () => 'e', element: { setAttribute: (_, v) => address = v },
		}, 'o', undefined, {}, { vscodeWindowId: 1, origin: 'w' });
		return address.includes('disableServiceWorker=true');
	}, own, true);
}

place('سياسةُ الأمان المرسلةُ إلى إطار الصفحة', (src, shared) => {
	const { WebviewElement } = load(src['workbench/contrib/webview/browser/webviewElement.ts'], 'WebviewElement', shared);
	let sent;
	WebviewElement.prototype.doUpdateContent.call({ _logService: any(), perfMark() { }, _send: (_, message) => sent = message }, { html: '', options: {} });
	return sent.cspSource;
}, "'self' https://*.vscode-cdn.net", `'self' ${APP}://*.vscode-cdn.net`);

place('سياسةُ الأمان لإضافةٍ تضع صفحةً داخل المحرّر', (src, shared) => {
	const { ExtHostEditorInsets } = load(src['workbench/api/common/extHostCodeInsets.ts'], 'ExtHostEditorInsets', { ...shared, DisposableStore });
	const mine = { document: {} }, insets = new ExtHostEditorInsets(any(), { onDidChangeVisibleTextEditors() { }, getVisibleTextEditors: () => [{ id: 'e', value: mine }] }, { isRemote: false });
	return insets.createWebviewEditorInset(mine, 1, 1, {}, {}).webview.cspSource;
}, "'self' https://*.vscode-cdn.net", `'self' ${APP}://*.vscode-cdn.net`);

const NOTEBOOK = (base, more = '') => `default-src 'none'; script-src 'self' ${base} 'unsafe-inline' 'unsafe-eval'; style-src 'self' ${base} 'unsafe-inline'; img-src 'self' ${base} https: http: data:; font-src 'self' ${base} https:; connect-src https:${more}; child-src https: data:;`;
place('سياسةُ الأمان لصفحة الدفتر', (src, shared) => {
	const { BackLayerWebView } = load(src['workbench/contrib/notebook/browser/view/renderers/backLayerWebView.ts'], 'BackLayerWebView', { ...shared, preloadsScriptStr: () => '', TokenizationRegistry: { getColorMap() { } } });
	return csp(BackLayerWebView.prototype.generateContent.call(any(), ''));
}, NOTEBOOK('https://*.vscode-cdn.net'), NOTEBOOK(`${APP}://*.vscode-cdn.net`, ` ${APP}://*.vscode-cdn.net`));

const TOUR = (more = '') => [`default-src 'none'; img-src https: data:${more}; media-src https:${more}; script-src 'nonce-n'; style-src 'nonce-n';`, `default-src 'none'; img-src https:${more}; media-src https:${more}; script-src 'nonce-n'; style-src 'nonce-n';`];
place('جولةُ الترحيب: سياستُها وما يُبقيه المنقّي من صورها وعنوانُ الصورة', async (src, shared) => {
	const old = globalThis.document; globalThis.document = { location: { protocol: 'x:' }, documentElement: { getAttribute() { } } };
	try {
		let kept, text;
		const { GettingStartedDetailsRenderer } = load(src['workbench/contrib/welcomeGettingStarted/browser/gettingStartedDetailsRenderer.ts'], 'GettingStartedDetailsRenderer', {
			...shared, language: 'ar', ResourceMap: Map, generateUuid: () => 'n', TokenizationRegistry: { getColorMap() { } }, joinPath: (base, path) => base.with({ path: `${base.path}/${path}` }), assertReturnsDefined: x => x,
			renderMarkdownDocument: async (markdown, _e, _l, options) => { text = markdown; kept = options.sanitizerConfig.allowedMediaProtocols; return ''; },
		});
		const tour = new GettingStartedDetailsRenderer({ stat: async () => ({ size: 0 }), readFile: async () => ({ value: '![x](a.png)' }) }, {}, {}, {}), at = URI.parse('file:///ext/s.md');
		return [csp(await tour.renderMarkdown(at, URI.parse('file:///ext'))), csp(await tour.renderVideo(at)), kept, text];
	} finally { globalThis.document = old; }
}, [...TOUR(), undefined, '![x](https://file+.vscode-resource.vscode-cdn.net/ext/a.png)'],
[...TOUR(` ${APP}://*.vscode-cdn.net`), { override: ['http', 'https', APP] }, `![x](${APP}://file+.vscode-resource.vscode-cdn.net/ext/a.png)`]);

place('ما يُرسَل إلى عامل الإضافات', async (src, shared) => {
	const { WebWorkerExtensionHost } = load(src['workbench/services/extensions/browser/webWorkerExtensionHost.ts'], 'WebWorkerExtensionHost', { ...shared, FileAccess: any(), platform: any(), WorkbenchState: {}, ExtensionHostStartup: {}, UIKind: {}, isLoggingOnly() { } });
	return (await WebWorkerExtensionHost.prototype._createExtHostInitData.call(any())).webviewResourceScheme;
}, undefined, APP);

test('النافذةُ تأخذ المخطَّطَ قبل خدماتها', async () => {
	for (const [option, want] of [[undefined, 'https'], [{ scheme: APP }, APP]]) {
		const { shared } = editor(patched), { BrowserMain } = load(patched['workbench/browser/web.main.ts'], 'BrowserMain', { ...shared, domContentLoaded() { }, getWindow() { } });
		let seen;
		await assert.rejects(BrowserMain.prototype.open.call({ configuration: { webviewResourceProvider: option }, initServices: async () => { seen = shared.WebviewResources.scheme; throw new Error('كفى'); } }), /كفى/);
		assert.equal(seen, want);
	}
});

test('العاملُ يأخذ المخطَّطَ قبل أن تُنشأ صفحة', () => {
	const source = patched['workbench/api/common/extHost.api.impl.ts'];
	const names = [...source.matchAll(/^import (?:type )?(?:\{([^}]*)\}|\* as (\w+)) from/gm)].flatMap(m => m[2] ?? m[1].split(',').map(n => n.trim().replace(/^type /, '').split(' as ').at(-1)));
	for (const [scheme, want] of [[undefined, 'https'], [APP, APP]]) {
		const { WebviewResources } = editor(patched);
		let seen;
		const { createApiFactoryAndRegisterActors } = load(source, 'createApiFactoryAndRegisterActors', {
			...Object.fromEntries(names.map(n => [n, any()])), WebviewResources, IExtHostInitDataService: 'init', ExtHostWebviews: class { constructor() { seen = WebviewResources.scheme; throw new Error('كفى'); } },
		});
		assert.throws(() => createApiFactoryAndRegisterActors({ get: id => id === 'init' ? { webviewResourceScheme: scheme, remote: {} } : any() }), /كفى/);
		assert.equal(seen, want);
	}
});

test('معرّفُ مخرجات الدردشة عشوائيّ، ولكلّ مخرَجٍ معرّفُه، وهو الذي تُعرف به الصفحة', async () => {
	const added = [], asked = [];
	let renderer, count = 0;
	const { MainThreadChatOutputRenderer } = load(patched['workbench/api/browser/mainThreadChatOutputRenderer.ts'], 'MainThreadChatOutputRenderer', { ExtHostContext: {}, VSBuffer: { wrap: x => x }, URI, generateUuid: () => `uuid-${++count}` });
	const main = new MainThreadChatOutputRenderer({ getProxy: () => ({ $renderChatOutput: (_v, _m, _d, handle) => asked.push(handle) }) }, { addWebview: handle => added.push(handle) }, { registerRenderer: (_, r) => { renderer = r; return { dispose() { } }; } }, {});
	main.$registerChatOutputRenderer('v', 'e', {});
	for (let i = 0; i < 2; i++) { await renderer.renderOutputPart('m', [], {}, undefined, undefined); }
	assert.deepEqual([added, asked], [['uuid-1', 'uuid-2'], ['uuid-1', 'uuid-2']]);
});

// إعلانُ الخيار نوعٌ يزول عند البناء، فلا يُشغَّل ولا يبقى في الحزمة: يُقرأ نصُّه هنا وحدَه.
test('الخيارُ معلن', () => {
	const declared = /interface IWorkbenchConstructionOptions \{[^]*?\n\treadonly webviewResourceProvider\?: IWebviewResourceProvider;[^]*?\n\}/;
	assert.match(patched['workbench/browser/web.api.ts'], declared);
	assert.doesNotMatch(original['workbench/browser/web.api.ts'], declared);
});
