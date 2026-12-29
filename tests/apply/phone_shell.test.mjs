// ‏[PHN-01 · T394] ما بين الصفحة وتطبيق أندرويد سلوكيًّا: الرسائل، ولوحةُ المفاتيح في المتصفّح، وترتيبُ الرجوع، وخطُّ النظام.
// يشغّل patches/core/mihrabShell.ts وmihrabPhone.ts أنفسَهما (بلا استيراد، فلا يلزمهما بناء):
//   node --experimental-strip-types tests/apply/phone_shell.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const load = name => import(pathToFileURL(join(ROOT, 'patches', 'core', name)).href);
const { BackActions, BackRank, BrowserBack, KeyboardGuess, KEYBOARD_CLASS, KEYBOARD_CONTEXT, opensDetachedWindow, parseShellMessage, SHELL_HELLO, TAP_MAX_MOVE, TAP_MAX_MS, TypingIntent } = await load('mihrabShell.ts');
const { PHONE_DEFAULTS, PhoneDefaults, phoneDefaults } = await load('mihrabPhone.ts');

test('الرسالة: ما اكتمل يُقرأ، وما نقص أو لم يُعرف لا يُخمَّن', () => {
	assert.deepEqual(parseShellMessage('{"type":"back"}'), { type: 'back' });
	assert.deepEqual(parseShellMessage('{"type":"clipboard","id":2,"text":""}'), { type: 'clipboard', id: 2, text: '' });
	assert.deepEqual(parseShellMessage('{"type":"state","keyboard":true,"fontScale":1.15,"more":1}'), { type: 'state', keyboard: true, fontScale: 1.15 });
	for (const bad of ['', 'null', '7', '{', '{"type":"exit"}', '{"type":"state","keyboard":true}', '{"type":"state","keyboard":1,"fontScale":1}', '{"type":"state","keyboard":true,"fontScale":0}', undefined]) {
		assert.equal(parseShellMessage(bad), undefined, `قُبلت: ${bad}`);
	}
});

test('النافذةُ المستقلّةُ تُعرف قبل أن يُنقل إليها المحرّر، والرابطُ والمجلّدُ ليسا منها [T982]', () => {
	const service = readFileSync(join(HERE, 'snapshot/src/vs/workbench/services/auxiliaryWindow/browser/auxiliaryWindowService.ts'), 'utf8');
	assert.match(service, /const features = coalesce\(\[\s*'popup=yes',/, 'غيّر المنبعُ خصائصَ النافذة المستقلّة، فلا تُعرف');
	assert.match(service, /mainWindow\.open\([^;]*'about:blank'[^;]*, undefined, features\.join\(','\)\);/, 'غيّر المنبعُ فتحَ النافذة المستقلّة، فلا تُعرف');
	const upstream = 'popup=yes,left=0,top=0,width=800,height=600';
	for (const blank of ['about:blank', '', undefined]) {
		assert.equal(opensDetachedWindow(blank, upstream), true, `تُفتح ولا تظهر: ${blank}`);
	}
	assert.equal(opensDetachedWindow(undefined, undefined), false, 'نافذةُ الرابط رُفضت، فلا يُفتح رابط');
	assert.equal(opensDetachedWindow('about:blank', undefined), false);
	assert.equal(opensDetachedWindow('https://github.com/login', upstream), false, 'صفحةُ الدخول رُفضت');
	assert.equal(opensDetachedWindow('http://127.0.0.1:48627/?folder=/x', 'noopener'), false, 'المجلّدُ في نافذةٍ جديدةٍ رُفض');
});

test('لوحةُ المفاتيح في المتصفّح: فتحُها وإغلاقُها، وما يشبهها وليس إيّاها', () => {
	const g = new KeyboardGuess();
	assert.equal(g.update(411, 800, false), false);
	assert.equal(g.update(411, 800, true), false, 'المؤشّرُ في حقلٍ ولم يقصر شيء');
	assert.equal(g.update(411, 464, true), true, 'لم تُرَ مفتوحة');
	assert.equal(g.update(411, 464, false), false, 'النافذةُ قصيرةٌ ولا حقلَ يُكتب فيه');
	assert.equal(g.update(411, 744, true), false, 'شريطُ العنوان حُسب لوحةَ مفاتيح');
	assert.equal(g.update(914, 380, true), false, 'التدويرُ حُسب لوحةَ مفاتيح');
	assert.equal(g.update(914, 180, true), true, 'لم تُرَ مفتوحةً بالعرض');
	assert.equal(g.update(411, 464, true), false, 'أطولُ ما كان قبل التدوير لا يُقاس عليه');
	assert.equal(g.update(411, 800, true), false);
	assert.equal(g.update(411, 464, true), true);
});

test('لوحةُ المفاتيح لا تُفتح للنصّ إلّا لمن لمسه ليكتب، وحتّى يغلقها', () => {
	assert.deepEqual([TAP_MAX_MS, TAP_MAX_MOVE], [700, 30], 'حدّا اللمسة غيرُ حدَّي المنبع: ما ينقل المؤشّرَ لا يفتح اللوحة');
	const i = new TypingIntent();
	assert.equal(i.typing, false, 'فُتحت بعد أمرٍ أو فتحِ ملفّ');
	assert.equal(i.touched(TAP_MAX_MS + 200, 0, 0), false, 'ضغطٌ مطوّلٌ أو تمريرٌ حُسب كتابة');
	assert.equal(i.touched(80, 0, TAP_MAX_MOVE + 20), false, 'ضغطٌ مطوّلٌ أو تمريرٌ حُسب كتابة');
	assert.equal(i.typing, false, 'ضغطٌ مطوّلٌ أو تمريرٌ حُسب كتابة');
	i.keyboard(true, 'other'); // لوحةُ الأوامر
	assert.equal(i.typing, false, 'بقيت بعد لوحة الأوامر');
	assert.equal(i.touched(80, 3, 4), true);
	assert.equal(i.typing, true, 'لم تفتحها اللمسة');
	i.keyboard(true, 'text');
	assert.equal(i.typing, true, 'أُغلقت وصاحبُها يكتب');
	i.touched(TAP_MAX_MS + 200, 0, 0);
	i.keyboard(false, 'menu');
	assert.equal(i.typing, true, 'لم يعد إلى الكتابة بعد القائمة');
	i.keyboard(false, 'text');
	assert.equal(i.typing, false, 'أغلقها وعادت بلا لمسة');
	i.touched(80, 0, 0); // لوحةُ الناتج: تُلمس ولا تنفتح لها لوحة
	i.elsewhere();
	assert.equal(i.typing, false, 'لمسةٌ على ما لا يُكتب فيه فتحتها للملفّ التالي');
});

test('الرجوع: يغلق أعلى المفتوح رتبةً، ويخبر التطبيقَ حين يفرغ', () => {
	const told = [], closed = [], back = new BackActions(any => told.push(any));
	const low = back.add(1, () => { closed.push('low'); low.set(false); });
	const high = back.add(5, () => { closed.push('high'); high.set(false); });
	assert.equal(back.run(), false, 'لا شيءَ مفتوحًا وأُغلق شيء');
	low.set(true); high.set(true);
	assert.equal(back.any, true);
	assert.deepEqual(told, [true], 'لا يُخبَر إلّا بالتغيّر');
	assert.equal(back.run(), true);
	assert.deepEqual([closed, told], [['high'], [true]]);
	back.run();
	assert.deepEqual([closed, told], [['high', 'low'], [true, false]]);
});

test('والمسجَّلُ إذا تخلّص منه صاحبُه وهو مفتوحٌ لا يبقي التطبيقَ محبوسًا', () => {
	const told = [], back = new BackActions(any => told.push(any));
	const entry = back.add(1, () => assert.fail('أُغلق ما تُخلِّص منه'));
	entry.set(true);
	entry.dispose();
	entry.dispose();
	assert.deepEqual([told, back.run()], [[true, false], false]);
});

/** متصفّحٌ مزيّف: رجوعُه يصل من يسمعه ثمّ ينساه، وإلّا غادر الصفحة. */
const fakeBrowser = () => {
	const alive = [];
	const browser = { made: 0, create: () => { const w = { onclose: null, destroy: () => { if (alive.includes(w)) { alive.splice(alive.indexOf(w), 1); } } }; browser.made++; alive.push(w); return w; },
		back: () => { const w = alive.pop(); w?.onclose(); return !!w; } };
	return { browser, alive };
};

test('الرجوعُ في المتصفّح [T424]: يغلق المفتوحَ واحدًا بعد واحد، ثمّ يغادر', () => {
	const { browser, alive } = fakeBrowser(), closed = [];
	const back = new BackActions(any => page.set(any)), page = new BrowserBack(browser.create, () => back.run());
	const low = back.add(1, () => { closed.push('low'); low.set(false); }), high = back.add(5, () => { closed.push('high'); high.set(false); });
	assert.equal(browser.back(), false, 'لا شيءَ مفتوحًا ومُنع الرجوع');
	low.set(true); high.set(true);
	assert.equal(alive.length, 1, 'سمعه اثنان، فيغلق رجوعٌ واحدٌ شيئين');
	assert.deepEqual([browser.back(), closed], [true, ['high']]);
	assert.deepEqual([browser.back(), closed], [true, ['high', 'low']]);
	assert.deepEqual([browser.back(), alive.length], [false, 0], 'أُغلق كلُّ شيءٍ وبقي الزائرُ محبوسًا');
});

test('وسؤالٌ يليه سؤال: ما فُتح والرجوعُ يغلق ما قبله يسمعه واحد', () => {
	const { browser, alive } = fakeBrowser(), page = new BrowserBack(browser.create, () => { page.set(false); page.set(true); });
	page.set(true);
	browser.back();
	assert.equal(alive.length, 1, 'سمعه اثنان، فيبقى أحدُهما بعد أن يُغلق كلُّ شيء');
});

test('وما أُغلق بغير الرجوع لا يبقي أثرًا، وما لا يُغلق يبقى يسمعه، ومتصفّحٌ بلا الواجهة كما كان', () => {
	const { browser, alive } = fakeBrowser(), page = new BrowserBack(browser.create, () => { });
	page.set(true); page.set(false); page.set(false);
	assert.deepEqual([browser.back(), alive.length], [false, 0], 'أُغلق بلمسةٍ وبقي الرجوعُ محبوسًا');
	page.set(true);
	assert.deepEqual([browser.back(), browser.back(), alive.length], [true, true, 1], 'سؤالٌ لا يُلغى: الرجوعُ الثاني غادر');
	const none = new BrowserBack(() => undefined, () => assert.fail('أُغلق بلا رجوع'));
	none.set(true); none.set(false);
});

test('وإغلاقٌ أخفق لا يُسكت الرجوعَ بعده', () => {
	const { browser, alive } = fakeBrowser(), page = new BrowserBack(browser.create, () => { throw new Error('أخفق'); });
	page.set(true);
	assert.throws(() => browser.back(), /أخفق/);
	assert.equal(alive.length, 1, 'ما زال مفتوحًا والرجوعُ التالي يغادر');
});

test('القائمةُ تعلو لوحةَ الأوامر، ونافذةُ السؤال تعلوهما: كلٌّ تُفتح فوق ما قبلها', () => assert.ok(BackRank.Dialog > BackRank.Menu && BackRank.Menu > BackRank.QuickInput));
test('الرجوعُ يغلق القائمةَ، ثمّ لوحةَ الأوامر، ثمّ يزيل التحديد', () => assert.ok(BackRank.Menu > BackRank.QuickInput && BackRank.QuickInput > BackRank.Selection));
test('والشريطُ الجانبيّ واللوحةُ أدنى ما يُغلق: يُفتح غيرُهما فوقهما، واللوحةُ فوق الشريط [T400]', () =>
	assert.ok(BackRank.Sidebar < BackRank.Panel && BackRank.Panel < BackRank.QuickInput));

test('والناتجُ فوق المحرّر يُغلق قبل التحديد الذي تحته', () => assert.ok(BackRank.QuickInput > BackRank.Output && BackRank.Output > BackRank.Selection));

test('خطُّ النظام: يتبعه خطُّ المحرّر والطرفيّة بين حدّين، ولا يمسّ غيرَهما', () => {
	const sizes = s => [phoneDefaults(s)['editor.fontSize'], phoneDefaults(s)['terminal.integrated.fontSize']];
	assert.deepEqual(phoneDefaults(1), PHONE_DEFAULTS);
	assert.deepEqual([0.5, 0.85, 1.15, 1.3, 2].map(s => sizes(s)), [[11, 11], [11, 11], [15, 15], [17, 17], [17, 17]]);
	assert.deepEqual(Object.keys(phoneDefaults(2)), Object.keys(PHONE_DEFAULTS));
});

test('وتغييرُه والوضعُ يعمل تسجيلٌ واحد، وقبل عمله لا شيء، وما لم يغيّر حجمًا لا يُسجَّل', () => {
	const calls = [], defaults = new PhoneDefaults({ getRegisteredDefaultConfigurations: () => [], deltaConfiguration: d => calls.push(d) });
	const size = d => d?.map(x => x.overrides['editor.fontSize']);
	defaults.setFontScale(1.15);
	assert.equal(calls.length, 0);
	defaults.set(true);
	defaults.setFontScale(1.3);
	defaults.setFontScale(1.4);
	assert.deepEqual(calls.map(c => [size(c.removedDefaults), size(c.addedDefaults)]), [[undefined, [15]], [[15], [17]]]);
	assert.equal(calls[1].removedDefaults[0], calls[0].addedDefaults[0], 'يُسحب غيرُ ما سُجّل، فيبقى القديمُ في السجلّ');
	defaults.set(false);
	assert.equal(calls[2].removedDefaults[0], calls[1].addedDefaults[0]);
});

test('والتطبيقُ يقول ما تقرؤه الصفحة: التحيّةُ وأنواعُ الرسائل في الطرفين', () => {
	const java = readFileSync(join(ROOT, 'android', 'src', 'dev', 'mihrab', 'android', 'Shell.java'), 'utf8');
	const page = readFileSync(join(ROOT, 'patches', 'core', 'mihrabPhoneShell.ts'), 'utf8');
	assert.ok(java.includes(`new WebMessage("${SHELL_HELLO}", new WebMessagePort[]`), 'تحيّةُ التطبيق ليست ما تنتظره الصفحة');
	for (const [text, what] of [['put("type", "state").put("keyboard", keyboard).put("fontScale", ', 'الحالة'], ['put("type", "back")', 'الرجوع']]) {
		assert.ok(java.includes(text), `التطبيقُ لا يرسل ${what}`);
	}
	const sent = [...new Set([...page.matchAll(/send\(\{ type: '(\w+)'/g)].map(m => m[1]))].sort();
	const read = [...java.matchAll(/case "(\w+)":/g)].map(m => m[1]).sort();
	assert.deepEqual(sent, read, 'ما ترسله الصفحةُ ليس ما يقرؤه التطبيق');
	assert.ok(/send\(\{ type: 'back', any \}\)/.test(page) && java.includes('m.getBoolean("any")'));
	const window_ = readFileSync(join(ROOT, 'android', 'src', 'dev', 'mihrab', 'android', 'MainActivity.java'), 'utf8');
	assert.ok(window_.includes('shell.pageEnded(); root.removeView(web);') && /void pageEnded\(\) \{ page\+\+; [^}]*setAny\(false\); \}/.test(java),
		'صفحةٌ أُغلقت وفيها ما يُغلق: الرجوعُ يبقى لها فلا يخرج من التطبيق');
	assert.deepEqual([KEYBOARD_CLASS, KEYBOARD_CONTEXT], ['mihrab-keyboard', 'mihrabKeyboardOpen']);
});
