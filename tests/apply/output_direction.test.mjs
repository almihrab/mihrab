// [T1156] السطرُ العربيّ في لوحة «المخرجات» يُعرض من اليمين، والإنجليزيُّ يبقى من اليسار: الوحدةُ من الرقعة 097 كما هي.
//
// تُشغَّل في محرّرٍ صغيرٍ على نموذج نصٍّ تتحرّك زخارفُه مع التعديل كما في المنبع. ويُعدّ ما تقرؤه من الأسطر: الناتجُ يتدفّق، فلا يُفحص إلّا ما تغيّر.
//
// الاستعمال: node --no-warnings tests/apply/output_direction.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const FOLDER = 'src/vs/workbench/contrib/output/browser';
const dir = mkdtempSync(join(tmpdir(), 'mihrab-output-direction-'));
after(() => rmSync(dir, { recursive: true, force: true }));
mkdirSync(join(dir, FOLDER), { recursive: true });
cpSync(join(HERE, 'snapshot', FOLDER, 'output.contribution.ts'), join(dir, FOLDER, 'output.contribution.ts'));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
// ورقعةُ 010 تكتب قبلها في الملفّ الذي يحسب اتّجاهَ الصفّ المعروض.
const VIEW = 'src/vs/editor/common/viewModel/viewModelImpl.ts';
mkdirSync(join(dir, dirname(VIEW)), { recursive: true });
cpSync(join(HERE, 'snapshot', VIEW), join(dir, VIEW));
git('apply', `--include=${VIEW}`, join(ROOT, 'patches', 'core', '010-editor-text-direction.patch'));
git('apply', join(ROOT, 'patches', 'core', '097-output-line-direction.patch'));
const read = path => readFileSync(path, 'utf8').replaceAll('\r\n', '\n');

// ‏containsRTL من المنبع نفسِه، فلا يُقاس ببديلٍ يعرف حروفًا غيرَ حروفه.
const strings = read(join(HERE, 'snapshot/src/vs/base/common/strings.ts'));
const rtlStart = strings.indexOf('let CONTAINS_RTL'), rtlBody = strings.indexOf('export function containsRTL('), rtlEnd = strings.indexOf('\n}\n', rtlBody);
assert.ok(rtlStart >= 0 && rtlBody > rtlStart && rtlEnd > rtlBody, 'لا containsRTL في strings.ts');
const containsRTL = new Function(`${stripTypeScriptTypes(strings.slice(rtlStart, rtlEnd + 3).replaceAll('export function', 'function'))}\nreturn containsRTL;`)();

class Disposable { kept = []; _register(d) { this.kept.push(d); return d; } dispose() { this.kept.forEach(d => d.dispose()); } }
const emitter = () => { const all = new Set(); return { event: f => { all.add(f); return { dispose: () => all.delete(f) }; }, fire: e => [...all].forEach(f => f(e)), all }; };
class Range {
	constructor(a, b, c, d) { Object.assign(this, { startLineNumber: a, startColumn: b, endLineNumber: c, endColumn: d }); }
	static compareRangesUsingEnds(a, b) { return a.endLineNumber - b.endLineNumber || a.endColumn - b.endColumn || a.startLineNumber - b.startLineNumber || a.startColumn - b.startColumn; }
}

const registered = [], options = new Set(), WRAPPING = 172;
const imports = {
	Disposable, Range, containsRTL, Schemas: { outputChannel: 'output' }, TextDirection: { LTR: 0, RTL: 1 }, EditorOption: { wrappingInfo: WRAPPING },
	ModelDecorationOptions: { register: o => { options.add(o); return o; } }, EditorContributionInstantiation: { Eager: 'Eager' },
	registerEditorContribution: (...args) => registered.push(args),
};
const source = read(join(dir, FOLDER, 'outputTextDirection.ts'));
const constructorBody = 'constructor(private readonly editor: ICodeEditor) {\n\t\tsuper();';
assert.ok(source.includes(constructorBody), 'تغيّر بناءُ الوحدة');
const { isRTLOutputLine, changedLines, OutputTextDirectionController } = new Function(...Object.keys(imports),
	`${stripTypeScriptTypes(source.replace(/^import .*$/gm, '').replace(/^export /gm, '').replace(constructorBody, 'constructor(editor) {\n\t\tsuper();\n\t\tthis.editor = editor;'))}\nreturn { isRTLOutputLine, changedLines, OutputTextDirectionController };`)(...Object.values(imports));

/** نموذجُ نصٍّ صغير، تتحرّك زخارفُه مع التعديل كما في intervalTree.ts في المنبع (‏nodeAcceptEdit). */
class Model {
	text; decorations = new Map(); ids = 0; reads = 0; writes = 0; content = emitter();
	constructor(text, scheme = 'output') { this.text = text; this.uri = { scheme }; this.rtl = containsRTL(text); }
	get lines() { return this.text.split('\n'); }
	mightContainRTL() { return this.rtl; }
	getLineCount() { return this.lines.length; }
	getLineContent(n) { this.reads++; const line = this.lines[n - 1]; assert.ok(line !== undefined, `قُرئ السطر ${n} وليس في النصّ`); return line; }
	getLineMaxColumn(n) { return this.lines[n - 1].length + 1; }
	offset(line, column) { return this.lines.slice(0, line - 1).reduce((sum, l) => sum + l.length + 1, 0) + column - 1; }
	lineAt(offset) { return this.text.slice(0, offset).split('\n').length; }
	/** الخياراتُ غيرُ المسجّلة ينسخها المحرّر، فلا تُعرف بعدها. */
	delta(owner, old, added) {
		this.writes++;
		for (const id of old) { assert.ok(this.decorations.delete(id), 'حُذفت زخرفةٌ ليست موجودة'); }
		return added.map(({ range: r, options: o }) => {
			this.decorations.set(++this.ids, { owner, from: this.offset(r.startLineNumber, r.startColumn), to: this.offset(r.endLineNumber, r.endColumn), options: options.has(o) ? o : { ...o } });
			return this.ids;
		});
	}
	/** تعديلاتٌ بإحداثيّات النصّ قبلها: [سطر، عمود، سطر، عمود، النصّ]. والمحرّرُ يخبر بها من الأخير إلى الأوّل. */
	edit(...edits) {
		const changes = edits.map(([a, b, c, d, text]) => ({ range: new Range(a, b, c, d), text, from: this.offset(a, b), to: this.offset(c, d) })).sort((x, y) => y.to - x.to || y.from - x.from);
		for (const { from, to, text } of changes) {
			const cut = to - from, kept = Math.min(cut, text.length);
			const move = (at, grows) => at < from || (at === from && (cut > 0 || !grows)) ? at
				: kept > 0 && (at < from + kept || (at === from + kept && (cut > text.length || !grows))) ? at
					: at < to || (at === to && !grows) ? from + text.length : at + text.length - cut;
			this.text = this.text.slice(0, from) + text + this.text.slice(to);
			for (const d of this.decorations.values()) { d.from = move(d.from, false); d.to = Math.max(d.from, move(d.to, true)); }
			this.rtl ||= containsRTL(text);
		}
		this.content.fire({ isFlush: false, changes: changes.map(({ range, text }) => ({ range, text })) });
	}
	append(text) { const n = this.getLineCount(), c = this.getLineMaxColumn(n); this.edit([n, c, n, c, text]); }
	/** النصُّ كلُّه يُستبدل، وتذهب زخارفُه. */
	flush(text) {
		const last = this.getLineCount(), range = new Range(1, 1, last, this.getLineMaxColumn(last));
		this.text = text; this.decorations.clear(); this.rtl = containsRTL(text);
		this.content.fire({ isFlush: true, changes: [{ range, text }] });
	}
}

let owners = 0;
/** محرّرٌ يعرض نموذجًا، وفيه الوحدة. `wraps` هل تلتفّ الأسطرُ عند عرضه. */
class Editor {
	owner = ++owners; models = emitter(); config = emitter(); edits = emitter();
	onDidChangeModel = this.models.event; onDidChangeConfiguration = this.config.event; onDidChangeModelContent = this.edits.event;
	constructor(model, wraps = true) { this.wraps = wraps; this.attach(model); this.controller = new OutputTextDirectionController(this); }
	attach(model) { this.listener?.dispose(); this.model = model; this.listener = model?.content.event(e => this.edits.fire(e)); }
	/** المحرّرُ يزيل زخارفَه من النموذج الذي يتركه. */
	setModel(model) {
		for (const [id, d] of this.model?.decorations ?? []) { if (d.owner === this.owner) { this.model.decorations.delete(id); } }
		this.attach(model); this.models.fire({});
	}
	/** عرضُ المحرّر يتغيّر فيتغيّر معه حسابُ الالتفاف، وإن بقي الالتفافُ كما هو. */
	setWraps(wraps) { this.wraps = wraps; this.config.fire({ hasChanged: o => o === WRAPPING }); }
	getModel() { return this.model ?? null; }
	getOption(option) { assert.equal(option, WRAPPING); return { isViewportWrapping: this.wraps }; }
	getDecorationsInRange(r) {
		const m = this.model, from = m.offset(r.startLineNumber, r.startColumn), to = m.offset(r.endLineNumber, r.endColumn);
		return [...m.decorations].map(([id, d]) => ({ id, ...d })).filter(d => (!d.owner || d.owner === this.owner) && d.from <= to && d.to >= from);
	}
	changeDecorations(callback) { return callback({ deltaDecorations: (old, added) => this.model.delta(this.owner, old, added) }); }
	/** الأسطرُ المعروضةُ من اليمين، كلُّ سطرٍ بزخرفةٍ واحدةٍ تغطّيه كلَّه: الاتّجاهُ لكلّ صفٍّ يلتفّ إليه وحدَه. */
	get right() {
		return [...this.model.decorations.values()].filter(d => d.owner === this.owner && d.options.textDirection === 1).map(d => {
			const line = this.model.lineAt(d.from);
			assert.deepEqual([d.from, d.to], [this.model.offset(line, 1), this.model.offset(line, this.model.getLineMaxColumn(line))], `الزخرفةُ لا تغطّي السطرَ ${line} وحدَه كلَّه`);
			return line;
		}).sort((a, b) => a - b);
	}
}
const open = (text, wraps) => { const model = new Model(text); return { model, editor: new Editor(model, wraps) }; };
const expected = model => model.lines.flatMap((l, i) => isRTLOutputLine(l) ? [i + 1] : []);

test('أوّلُ حرفٍ في السطر يقرّر، والأرقامُ والعلاماتُ قبله لا تقرّر', () => {
	for (const line of ['تم الحفظ', '  ✔ تم', '٣ ملفات', '09:41:07 بدأ الخادم', '"اسم": x', 'שלום', '\u200fabc', '\u061cabc']) { assert.equal(isRTLOutputLine(line), true, line); }
	for (const line of ['', '   ', '123', '---', 'Done in 1.2s', '[info] تم الحفظ', 'main.alif: خطأ', '完成 تم', '\u200eتم']) { assert.equal(isRTLOutputLine(line), false, line); }
});

test('في «المخرجات» وحدَها، ومع كلّ قناةٍ تُفتح في اللوحة', () => {
	const editor = new Editor(new Model('مرحبا\nhello\nأهلًا'));
	assert.deepEqual(editor.right, [1, 3]);
	editor.setModel(new Model('مرحبا', 'file')); assert.deepEqual(editor.right, []);
	editor.model.append('\nأهلًا'); assert.deepEqual(editor.right, []);
	editor.setModel(new Model('hello\nمرحبا')); assert.deepEqual(editor.right, [2]);
	editor.setModel(undefined);
	editor.setModel(new Model('مرحبا')); assert.deepEqual(editor.right, [1]);
	assert.deepEqual(new Editor(undefined).getModel(), null);
});

test('وحيث تلتفّ الأسطرُ عند عرض المحرّر وحدَه: بلا التفافٍ يبعد السطرُ القصيرُ عن الشاشة', () => {
	const { model, editor } = open('مرحبا\nhello', false);
	model.append('\nأهلًا'); assert.deepEqual(editor.right, []);
	editor.setWraps(true); assert.deepEqual(editor.right, [1, 3]);
	model.reads = 0;
	editor.setWraps(true); assert.equal(model.reads, 0, 'تغيّر العرضُ وحدَه فأُعيد فحصُ الناتج');
	editor.setWraps(false); assert.deepEqual(editor.right, []); assert.equal(model.decorations.size, 0);
});

test('والسطرُ يُكتب على دفعاتٍ فيتبع ما صار فيه', () => {
	const { model, editor } = open('');
	model.append('12:30 '); assert.deepEqual(editor.right, []);
	model.append('تم'); assert.deepEqual(editor.right, [1]);
	model.append(' الحفظ\nDone\nانتهى'); assert.deepEqual(editor.right, [1, 3]);
	model.edit([1, 1, 1, 1, 'ok ']); assert.deepEqual(editor.right, [3]);
});

test('وحذفُ أوّل الناتج ومسحُه واستبدالُه', () => {
	const { model, editor } = open('أ\nb\nج\nد');
	model.edit([1, 1, 3, 1, '']); assert.deepEqual(editor.right, [1, 2]);
	model.edit([1, 1, 2, 2, '']); assert.deepEqual(editor.right, []); assert.equal(model.decorations.size, 0);
	model.append('من جديد'); assert.deepEqual(editor.right, [1]);
	model.flush('a\nب\nc\nد'); assert.deepEqual(editor.right, [2, 4]);
});

test('وعدّةُ تعديلاتٍ معًا، كلٌّ بعد ما أزاحه الذي قبله', () => {
	const { model, editor } = open('a\nb\nc\nd\ne');
	model.edit([1, 1, 1, 1, 'ا\nb\n'], [3, 1, 4, 2, 'x\nج\nz'], [5, 1, 5, 2, 'هـ']);
	assert.equal(model.text, 'ا\nb\na\nb\nx\nج\nz\nهـ');
	assert.deepEqual(editor.right, [1, 6, 8]);
	const at = (a, b, text) => ({ range: new Range(a, 1, b, 1), text });
	assert.deepEqual(changedLines([at(9, 9, 'z'), at(4, 6, ''), at(1, 1, 'x\r\ny\rz\n')]), [{ start: 1, end: 4 }, { start: 7, end: 7 }, { start: 10, end: 10 }]);
	// إدراجٌ واستبدالٌ يبدآن من الموضع نفسِه
	const same = open('a\nb\nc');
	same.model.edit([1, 1, 1, 1, 'x\ny\n'], [1, 1, 3, 1, 'z\nتم\n']);
	assert.equal(same.model.text, 'x\ny\nz\nتم\nc');
	assert.deepEqual(same.editor.right, [4]);
});

test('وآلافُ التعديلات لا يبقى بعدها سطرٌ بغير اتّجاهه', () => {
	const { model, editor } = open('بدء'), texts = ['تم', 'ok', '[x] نعم', '', 'a\nب', '\n', 'س\n\nz'];
	let seed = 7;
	const next = n => (seed = (seed * 48271) % 2147483647) % n;
	for (let i = 0; i < 2000; i++) {
		const a = 1 + next(model.getLineCount()), b = Math.min(model.getLineCount(), a + next(3)), column = 1 + next(model.getLineMaxColumn(a));
		model.edit([a, column, b, Math.max(a === b ? column : 1, model.getLineMaxColumn(b)), texts[next(7)]]);
		if (model.getLineCount() < 12) { model.append(`\n${texts[next(7)]}`); }
		assert.deepEqual(editor.right, expected(model), `بعد التعديل ${i}`);
	}
});

test('ولا تُمسّ زخارفُ غيرها: البحثُ والروابطُ ومحرّرٌ آخرُ على الناتج نفسِه', () => {
	const { model, editor } = open('تم'), other = new Editor(model);
	const mine = model.delta(editor.owner, [], [{ range: new Range(1, 1, 1, 2), options: { description: 'find' } }]);
	const shared = model.delta(0, [], [{ range: new Range(1, 1, 1, 2), options: { description: 'link' } }]);
	model.append(' الحفظ\nانتهى');
	assert.deepEqual([editor.right, other.right], [[1, 2], [1, 2]]);
	assert.ok(model.decorations.has(mine[0]) && model.decorations.has(shared[0]), 'حُذفت زخرفةٌ ليست لها');
});

test('والناتجُ المتدفّق لا يُفحص منه إلّا ما تغيّر، وما لا عربيّةَ فيه لا يُفحص', () => {
	const arabic = open('سطر\n'.repeat(2000)).model, latin = open('line\n'.repeat(2000)).model;
	arabic.reads = 0;
	arabic.append('سطر\n'.repeat(10)); assert.equal(arabic.reads, 11);
	arabic.edit([1, 1, 11, 1, '']); assert.equal(arabic.reads, 12);
	latin.append('line\n');
	assert.deepEqual([latin.reads, latin.writes], [0, 0]);
});

test('وسطرٌ أخفاه المرشّحُ لا يقلب الصفَّ الذي قبله', () => {
	const src = read(join(dir, VIEW)), from = src.indexOf('\tprivate _getTextDirection('), to = src.indexOf('\n\t}\n', from);
	assert.ok(from >= 0 && to > from, 'لا ‏_getTextDirection في viewModelImpl.ts');
	const { LTR, RTL } = imports.TextDirection, EFFECTIVE = 1;
	const direction = new Function('TextDirection', 'EditorOption', `return { ${stripTypeScriptTypes(`class C {${src.slice(from, to + 4)}}`).slice(9, -1)} };`)(imports.TextDirection, { effectiveTextDirection: EFFECTIVE });
	direction._configuration = { options: { get: () => 'ltr' } };
	/** زخرفةٌ كما تصل إلى الصفوف المعروضة: [صفّ، عمود، صفّ، عمود]. */
	const at = (a, b, c, d, textDirection = RTL) => ({ range: Object.assign(new Range(a, b, c, d), { isEmpty: () => a === c && b === d }), options: { textDirection } });
	// السطرُ المخفيُّ يقع في آخر الصفّ الظاهر قبله، بلا طول
	assert.equal(direction._getTextDirection(4, [at(4, 10, 4, 10)]), LTR);
	assert.equal(direction._getTextDirection(4, [at(4, 10, 4, 10, LTR), at(3, 1, 4, 10)]), RTL);
	// وسطرٌ عربيٌّ يلتفّ: كلُّ صفٍّ منه
	for (const row of [3, 4, 5]) { assert.equal(direction._getTextDirection(row, [at(3, 1, 5, 7)]), RTL); }
	assert.equal(direction._getTextDirection(6, [at(3, 1, 5, 7)]), LTR);
	// وزخرفةٌ على بعض النصّ من وسطه تقرّر كما في المنبع، وكذلك زخرفةُ سطرٍ فارغ
	assert.equal(direction._getTextDirection(4, [at(4, 3, 4, 10)]), RTL);
	assert.equal(direction._getTextDirection(2, [at(2, 1, 2, 1)]), RTL);
});

test('ومحرّرٌ أُغلق لا يُتابَع', () => {
	const { editor } = open('أ');
	editor.controller.dispose();
	assert.deepEqual([editor.models.all.size, editor.config.all.size, editor.edits.all.size], [0, 0, 0]);
});

test('والمنبعُ يحمّلها مع لوحة المخرجات، وتعمل مع كلّ محرّرٍ من أوّل رسمه', () => {
	assert.equal(read(join(dir, FOLDER, 'output.contribution.ts')).split("\nimport './outputTextDirection.js';\n").length, 2);
	assert.deepEqual(registered, [[OutputTextDirectionController.ID, OutputTextDirectionController, 'Eager']]);
});
