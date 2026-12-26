// [RTL-15 · T439] أمرُ «تغيير اتّجاه نصّ المحرِّر» في رقعة 010: كلُّ ضغطةٍ تقلب ما يراه المستخدم، من أوّل ضغطة.
//
// كان الأمرُ يبدأ دائمًا بـ«من اليمين»، فلا أثرَ لأوّل ضغطةٍ في ملفٍّ يمينيٍّ أصلًا (ألف، Markdown). فهذا الاختبار:
//   ١. يطبّق الرقعةَ على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل منها ملفَّ الأمر كلَّه، ومنطقةَ effectiveTextDirection من editorOptions.ts؛ ووارداتُهما بدائلُ صغيرة.
//   ٣. يضغط الأمرَ على محرّرٍ وهميٍّ يحسب اتّجاهَه بشيفرة الرقعة نفسِها.
//
// الاستعمال (‏node ‏22.13 أو أحدث، وCI على ‏24): node tests/apply/text_direction.test.mjs
// ‏stripTypeScriptTypes تجريبيّةٌ في node (تطبع تحذيرًا لا يضرّ)، ووضعُ transform لازمٌ لأنّ المنشئَ يعرّف خصائصَه في وسائطه.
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
const OPTIONS = 'src/vs/editor/common/config/editorOptions.ts';
const COMMAND = 'src/vs/workbench/contrib/codeEditor/browser/changeTextDirection.ts';

const dir = mkdtempSync(join(tmpdir(), 'mihrab-text-direction-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
mkdirSync(join(dir, dirname(OPTIONS)), { recursive: true });
copyFileSync(join(ROOT, 'tests/apply/snapshot', OPTIONS), join(dir, OPTIONS));
git('apply', `--include=${OPTIONS}`, `--include=${COMMAND}`, join(ROOT, 'patches/core/010-editor-text-direction.patch'));
const read = f => readFileSync(join(dir, f), 'utf8').replace(/\r\n/g, '\n');

/** يشغّل نصَّ TypeScript بوارداتٍ من `stubs`، ويردّ ما يسمّيه `names`. */
function run(source, stubs, names) {
	const js = stripTypeScriptTypes(source.replace(/@ICodeEditorService /g, ''), { mode: 'transform' })
		.replace(/^import \* as (\w+) from .*$/gm, 'const $1 = stubs.$1;')
		.replace(/^import \{(.*)\} from .*$/gm, 'const {$1} = stubs;')
		.replace(/^export /gm, '');
	return new Function('stubs', `${js}\nreturn { ${names.join(', ')} };`)(stubs);
}

const EditorOption = { textDirection: 'textDirection', textDirectionOverride: 'textDirectionOverride', effectiveTextDirection: 'effectiveTextDirection' };
const platform = { language: 'ar' };
const region = read(OPTIONS).match(/^\/\/#region effectiveTextDirection\n[^]*?^\/\/#endregion$/m)?.[0];
assert.ok(region, 'لا منطقةَ effectiveTextDirection في editorOptions.ts');
const { EffectiveTextDirection, resolveTextDirection } = run(
	`const { EditorOption, platform, ComputedEditorOption } = stubs;\n${region}`,
	{ EditorOption, platform, ComputedEditorOption: class { } }, ['EffectiveTextDirection', 'resolveTextDirection']);

let Action, Controller, controllerId, instantiation, spoken;
const localize = (_key, text) => text;
run(read(COMMAND), {
	EditorOption, resolveTextDirection,
	alert: text => { spoken = text; },
	nls: { localize, localize2: localize },
	Disposable: class { _register() { } },
	EditorAction: class { },
	EditorContributionInstantiation: { Eager: 'eager' }, MenuId: {}, MenuRegistry: { appendMenuItem() { } },
	registerEditorAction: c => { Action = c; },
	registerEditorContribution: (id, c, when) => { Controller = c; controllerId = id; instantiation = when; },
}, []);

class Service {
	props = new Map(); listeners = [];
	setTransientModelProperty(model, key, value) { if (this.getTransientModelProperty(model, key) === value) { return; } this.props.set(model, { ...this.props.get(model), [key]: value }); this.listeners.forEach(l => l()); }
	getTransientModelProperty(model, key) { return this.props.get(model)?.[key]; }
	onDidChangeTransientModelProperty(l) { this.listeners.push(l); }
}
class Editor {
	isSimpleWidget = false; options = { textDirectionOverride: 'inherit' };
	constructor(service, setting, model = {}) { this.options.textDirection = setting; this.model = model; this.service = service; this.controller = new Controller(this, service); }
	onDidChangeModel(l) { this.modelChanged = l; }
	setModel(model) { this.model = model; this.modelChanged?.(); }
	getContribution(id) { return id === controllerId ? this.controller : null; }
	getModel() { return this.model; }
	updateOptions(o) { Object.assign(this.options, o); }
	getOption(id) { return id === EditorOption.effectiveTextDirection ? new EffectiveTextDirection().compute(null, { get: o => this.options[o] }, 'ltr') : this.options[id]; }
	get direction() { return this.getOption(EditorOption.effectiveTextDirection); }
	press() { new Action().run({ get: () => this.service }, this); return this.direction; }
}
const OTHER = { ltr: 'rtl', rtl: 'ltr' };

// الضبطُ، ولغةُ الواجهة، والاتّجاهُ قبل أيّ ضغطة
for (const [setting, language, start] of [
	['rtl', 'ar', 'rtl'],
	['ltr', 'ar', 'ltr'],
	['auto', 'ar', 'ltr'],
	['uiLanguage', 'ar', 'rtl'],
	['uiLanguage', 'en', 'ltr'],
]) {
	test(`ملفٌّ ضبطُه ${setting} والواجهة ${language}: كلُّ ضغطةٍ تقلبه، وأوّلُها إلى ${OTHER[start]}`, () => {
		platform.language = language;
		const editor = new Editor(new Service(), setting);
		assert.equal(editor.direction, start);
		assert.deepEqual([1, 2, 3, 4].map(() => editor.press()), [OTHER[start], start, OTHER[start], start]);
	});
}

test('قارئُ الشاشة يسمع الاتّجاهَ الذي صار إليه الملفّ', () => {
	const editor = new Editor(new Service(), 'rtl');
	editor.press();
	assert.equal(spoken, 'This file is now laid out left-to-right');
	editor.press();
	assert.equal(spoken, 'This file is now laid out right-to-left');
});

for (const setting of ['rtl', 'uiLanguage', 'auto']) {
	test(`وحين يعود إلى ضبطه ${setting} يتبعه: تغييرُ الضبط بعدها يصل إليه`, () => {
		platform.language = 'ar';
		const editor = new Editor(new Service(), setting), start = editor.direction;
		editor.press();
		editor.press();
		editor.options.textDirection = OTHER[start];
		assert.equal(editor.direction, OTHER[start]);
	});
}

test('المحرّرُ نفسُه يفتح ملفًّا آخر: لا ينتقل إليه القلب، ويبقى للأوّل حين يعود', () => {
	assert.equal(instantiation, 'eager', 'المتحكّمُ يُنشأ مع المحرّر، وإلّا فاته أوّلُ ملفّ');
	const editor = new Editor(new Service(), 'rtl'), first = editor.model;
	editor.press();
	editor.setModel({});
	assert.equal(editor.direction, 'rtl');
	editor.setModel(first);
	assert.equal(editor.direction, 'ltr');
});

test('وضبطٌ يتغيّر والملفُّ مقلوب: الضغطةُ التالية تقلب ما يُرى كذلك', () => {
	const editor = new Editor(new Service(), 'rtl');
	assert.equal(editor.press(), 'ltr');
	editor.options.textDirection = 'ltr';
	assert.deepEqual([editor.press(), editor.press()], ['rtl', 'ltr']);
});

test('ملفٌّ في محرّرين ينقلب فيهما معًا، وملفٌّ آخر لا يتأثّر', () => {
	const service = new Service(), model = {};
	const [left, right, other] = [new Editor(service, 'rtl', model), new Editor(service, 'rtl', model), new Editor(service, 'rtl')];
	left.press();
	assert.deepEqual([left.direction, right.direction, other.direction], ['ltr', 'ltr', 'rtl']);
	right.press();
	assert.deepEqual([left.direction, right.direction, other.direction], ['rtl', 'rtl', 'rtl']);
});

for (const [what, change] of [
	['حقلُ إدخالٍ صغير', editor => { editor.isSimpleWidget = true; }],
	['محرّرٌ بلا ملفّ', editor => { editor.model = null; }],
	['محرّرٌ بلا المتحكّم، ككتلة شيفرةٍ في المحادثة', editor => { editor.controller = null; }],
]) {
	test(`${what}: لا يمسّه الأمرُ ولا ينطق بشيء`, () => {
		const editor = new Editor(new Service(), 'rtl');
		change(editor);
		spoken = undefined;
		assert.equal(editor.press(), 'rtl');
		assert.equal(spoken, undefined);
	});
}
