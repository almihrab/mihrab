// ‏[PHN-01 · T391] وضعُ الهاتف سلوكيًّا: متى يعمل، وأيُّ افتراضٍ يغلب.
// يشغّل patches/core/mihrabPhone.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_mode.test.mjs
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { isPhone, PHONE_CLASS, PHONE_CONTEXT, PHONE_DEFAULTS, PHONE_SOURCE, PhoneDefaults } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabPhone.ts')).href);

const SCREENS = [
	['هاتف التجربة طولًا', true, 411, 914, true],
	['هاتف التجربة مُدارًا', true, 914, 411, true],
	['أصغر من الحدّ بواحد', true, 639, 1000, true],
	['عند الحدّ', true, 640, 1000, false],
	['جهاز لوحيّ', true, 800, 1280, false],
	['جهاز لوحيّ مُدارًا', true, 1280, 800, false],
	['هاتف مطويّ مفتوح', true, 720, 840, false],
	['نافذة حاسوب ضيّقة', false, 411, 914, false],
	['شاشة بلا مقاس', true, 0, 0, false],
];
for (const [name, mobile, width, height, expected] of SCREENS) {
	test(`${name} (${width}×${height}${mobile ? '، محمول' : ''}) ⇒ ${expected ? 'هاتف' : 'ليس هاتفًا'}`,
		() => assert.equal(isPhone(mobile, { width, height }), expected));
}

/** سجلٌّ بدلاليّة المنبع: القيمةُ لآخر مسجِّل، وحدثٌ واحدٌ لكلّ نداء، ومستمعُه ينادي keepLast كما في mihrabPhoneMode.ts.
 *  ولا يمثّل: الإزالةَ بالمصدر، ورايةَ defaultsOverrides، وذاكرةَ الافتراضات بين الجلسات. */
class FakeRegistry {
	list = []; events = 0; listener = () => { };
	getRegisteredDefaultConfigurations() { return this.list; }
	deltaConfiguration({ removedDefaults = [], addedDefaults = [] }) {
		this.list = this.list.filter(d => !removedDefaults.includes(d)).concat(addedDefaults);
		if (++this.events > 50) { throw new Error('حلقةٌ لا تنتهي'); }
		this.listener();
	}
	value(key) { return this.list.findLast(d => key in d.overrides)?.overrides[key]; }
}
function setup() {
	const registry = new FakeRegistry(), phone = new PhoneDefaults(registry);
	registry.listener = () => phone.keepLast();
	const extension = size => ({ overrides: { 'editor.fontSize': size } });
	return { registry, phone, extension };
}

test('افتراضُ الهاتف يغلب إضافةً سجّلت قبله', () => {
	const { registry, phone, extension } = setup();
	registry.deltaConfiguration({ addedDefaults: [extension(15)] });
	phone.set(true);
	assert.equal(registry.value('editor.fontSize'), 13);
});

test('ويغلب إضافةً سجّلت بعده، بتسجيلٍ واحدٍ له لا يتكرّر', () => {
	const { registry, phone, extension } = setup();
	phone.set(true);
	registry.deltaConfiguration({ addedDefaults: [extension(15)] });
	assert.equal(registry.value('editor.fontSize'), 13);
	assert.equal(registry.list.length, 2);
	assert.equal(registry.events, 3);
});

test('ويعود افتراضُ الإضافة حين يُغادَر الوضع، ولا يرجع بعدها وحدَه', () => {
	const { registry, phone, extension } = setup();
	phone.set(true);
	registry.deltaConfiguration({ addedDefaults: [extension(15)] });
	phone.set(false);
	assert.equal(registry.value('editor.fontSize'), 15);
	registry.deltaConfiguration({ addedDefaults: [extension(16)] });
	assert.equal(registry.value('editor.fontSize'), 16);
});

test('والقياسُ يتكرّر مع كلّ تخطيط: تسجيلٌ واحد، ومغادرةٌ واحدةٌ تكفي', () => {
	const { registry, phone, extension } = setup();
	registry.deltaConfiguration({ addedDefaults: [extension(15)] });
	phone.set(true);
	phone.set(true);
	assert.equal(registry.events, 2);
	assert.equal(registry.list.length, 2);
	phone.set(false);
	assert.equal(registry.value('editor.fontSize'), 15);
});

test('خارجَ الوضع لا يمسّ السجلَّ', () => {
	const { registry, phone } = setup();
	phone.set(false);
	phone.keepLast();
	assert.equal(registry.events, 0);
});

test('الافتراضاتُ المعتمدة وحدَها: خطُّ المحرّر 13 والطرفيّةُ بحجمه، وشاشةُ المحرّر [T362]', () =>
	assert.deepEqual(PHONE_DEFAULTS, {
		'editor.fontSize': 13, 'terminal.integrated.fontSize': 13,
		'editor.wordWrap': 'on', 'editor.wrappingIndent': 'indent', 'workbench.editor.showTabs': 'single', 'editor.glyphMargin': false, 'editor.folding': false,
		'editor.minimap.enabled': false,
		'workbench.layoutControl.enabled': false,
	}));

test('ولا يُخفي الوضعُ ما لم يظهر بديلُه بعد: شريطُ النشاط وشريطُ الحالة ومركزُ الأوامر [T362]', () => {
	const hiding = Object.keys(PHONE_DEFAULTS).filter(k => /^(workbench\.activityBar\.|workbench\.statusBar\.|window\.commandCenter)/.test(k));
	assert.deepEqual(hiding, [], 'مفتاحٌ يخفي جزءًا قبل التنقّل السفليّ');
});

test('ومصدرُها في صفحة الإعدادات «وضع الهاتف»', () => {
	const { registry, phone } = setup();
	phone.set(true);
	assert.equal(registry.list[0].source, 'وضع الهاتف');
	assert.equal(PHONE_SOURCE, 'وضع الهاتف');
});

test('والاسمان اللذان تبني عليهما الأوراقُ والشروط ثابتان', () =>
	assert.deepEqual([PHONE_CLASS, PHONE_CONTEXT], ['mihrab-phone', 'mihrabPhone']));
