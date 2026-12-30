// ‏[PHN-01 · T365] تشغيلُ الملفّ على الهاتف سلوكيًّا: ما يُشغَّل وأمرُه، وما يقال عنه، ولمسةُ زرٍّ تبدّل معناه.
// يشغّل patches/core/mihrabRun.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_run.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { canRun, commandFor, commandLine, duration, endOf, isCancelled, isRunning, keepOutput, KEEP, lastLine, outputHeight, outputWidth, plainOutput, RUN_TITLE_HEIGHT, runAction, SETTLE, SettledTap, spokenStatus, statusText, stripLabel } =
	await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabRun.ts')).href);
const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabRunView.css'), 'utf8');

const HOME = '/home/projects/app';

test('ما يُعرف تشغيلُه له زرّ، وما لا يُعرف لا زرَّ له', () => {
	for (const name of ['a.js', 'a.MJS', 'a.cjs', 'a.ts', 'a.sh', 'a.py', 'a.test.js']) {
		assert.ok(canRun(`${HOME}/${name}`, 'plaintext', false), name);
	}
	for (const name of ['a.md', 'a.json', 'js', '.js', 'a.constructor', 'dir.js/readme']) {
		assert.ok(!canRun(`${HOME}/${name}`, 'javascript', false), name);
	}
	assert.ok(!canRun(`${HOME}/a.alif`, 'alif', false) && !canRun('Untitled-1', 'alif', true), 'ملفّاتُ ألف تشغّلها إضافتُها');
	assert.ok(canRun('Untitled-1', 'python', true) && !canRun('Untitled-1', 'markdown', true) && !canRun('Untitled-1', undefined, true) && !canRun('a.js', 'plaintext', true), 'ما لم يُحفظ يُعرف بلغته وحدَها');
});

test('أمرُ الإضافة: التشغيلُ لا غيرُه، ولا أمرٌ معطَّل', () => {
	const pick = (...actions) => runAction(actions.map(([id, icon, enabled = true]) => ({ id, icon, enabled })), action => action.icon)?.id;
	assert.equal(pick(['run', 'play'], ['stop', 'debug-stop']), 'run');
	assert.equal(pick(['debug', 'debug-alt'], ['run', 'run']), 'run', '«صحِّح» يسبق «شغّل» في بعض الإضافات');
	assert.equal(pick(['reject', 'stop']) ?? pick(['stop', 'debug-stop']), undefined, '«أوقف» وحدَه ليس تشغيلًا');
	assert.equal(pick(['first', 'play'], ['second', 'play']), 'first');
	assert.equal(pick(['tests', 'run-all'], ['run', 'play']), 'run', 'شغّل الكلَّ غيرُ شغّل الملفّ');
	assert.equal(pick(['run', 'play', false], ['format', 'gear']), undefined, 'التشغيلُ معطَّل، فلا غيرُه مكانَه');
	assert.equal(pick(['old', 'play', false], ['run', 'play']), 'run');
	assert.equal(pick(['build', undefined], ['other', 'gear']), 'build', 'بلا أيقونةِ تشغيلٍ فأوّلُها');
	assert.equal(pick(['build', undefined, false], ['format', 'gear']), undefined, 'الأوّلُ معطَّل، فلا ما بعده');
	assert.equal(pick(), undefined);
});

test('الإلغاءُ ليس فشلًا، ولو لفّه مضيفُ الإضافات', () => {
	assert.ok(isCancelled(new Error('Canceled')), 'بقيت من الإلغاء رسالتُه وحدَها');
	assert.ok(!isCancelled(new Error('Canceled by server')) && !isCancelled('Canceled') && !isCancelled(undefined));
});

test('الأمرُ ما يكتبه صاحبُه في الطرفيّة: من مجلّد المشروع، وبمسارٍ نسبيّ', () => {
	const at = (path, folder) => { const c = commandFor(path, folder); return [c.executable, c.args, c.cwd]; };
	assert.deepEqual(at(`${HOME}/src/a.js`, HOME), ['node', ['src/a.js'], HOME]);
	assert.deepEqual(at(`${HOME}/src/a.ts`, `${HOME}/`), ['node', ['src/a.ts'], HOME]);
	assert.deepEqual(at(`${HOME}/x.sh`, undefined), ['bash', ['x.sh'], HOME]);
	assert.deepEqual(at(`${HOME}-old/a.py`, HOME), ['python', ['a.py'], `${HOME}-old`], 'مجلّدٌ يبدأ اسمُه باسم المشروع ليس منه');
	assert.deepEqual(at('/a.js', '/'), ['node', ['a.js'], '/']);
	assert.deepEqual(at('/a.js', undefined), ['node', ['a.js'], '/']);
	assert.deepEqual(at(`${HOME}/-e.js`, HOME), ['node', ['./-e.js'], HOME], 'اسمٌ يبدأ بشرطةٍ يُحسب خيارًا');
	assert.equal(commandFor(`${HOME}/a.js`, HOME).path, `${HOME}/a.js`);
	assert.equal(commandFor(`${HOME}/a.md`, HOME), undefined);
	assert.ok(commandFor(`${HOME}/a.js`, HOME).missing, 'ما لم يبدأ يقال عنه شيء');
});

test('والسطرُ الأوّلُ يُنسخ إلى الطرفيّة فيعمل', () => {
	assert.equal(commandLine(commandFor(`${HOME}/src/a.js`, HOME)), 'node src/a.js');
	assert.equal(commandLine(commandFor(`${HOME}/برنامج.js`, HOME)), 'node برنامج.js');
	assert.equal(commandLine(commandFor(`${HOME}/my file.js`, HOME)), "node 'my file.js'");
	assert.equal(commandLine(commandFor(`${HOME}/it's;x.js`, HOME)), "node 'it'\\''s;x.js'");
});

test('كيف انتهى، وما يُكتب وما يُنطق', () => {
	assert.deepEqual([endOf('running', 0), endOf('running', 3), endOf('running', undefined)], ['ok', 'failed', 'lost']);
	assert.deepEqual([endOf('stopping', 0), endOf('stopping', 130), endOf('stopping', undefined)], ['stopped', 'stopped', 'stopped'], 'ما أوقفه صاحبُه ليس خطأ');
	assert.deepEqual([endOf('running', 130), endOf('running', 137)], ['stopped', 'failed'], '‏Ctrl+C من لوحة المفاتيح إيقاف، وما قتله النظامُ لم ينجح');
	assert.deepEqual(['running', 'stopping', 'ok', 'failed', 'stopped', 'lost'].filter(isRunning), ['running', 'stopping']);
	const both = result => [...statusText({ name: 'a.js', ...result }), spokenStatus({ name: 'a.js', ...result })];
	assert.deepEqual(both({ state: 'running' }), ['يعمل', '', 'a.js يعمل']);
	assert.deepEqual(both({ state: 'ok', exitCode: 0, ms: 82 }), ['نجح', '82 م.ث', 'نجح']);
	assert.deepEqual(both({ state: 'ok', exitCode: 0, ms: 82, silent: true }), ['نجح', 'بلا ناتج', 'نجح، ولم يطبع شيئًا']);
	assert.deepEqual(both({ state: 'failed', exitCode: 3, ms: 82 }), ['توقف بخطأ', 'رمز 3', 'توقف بخطأ، رمز الخروج 3']);
	assert.deepEqual(both({ state: 'failed', exitCode: 1, ms: 82, line: 14 }), ['توقف بخطأ', '82 م.ث', 'توقف بخطأ في السطر 14']);
	assert.deepEqual(both({ name: 'main.js', file: 'lib.js', state: 'failed', exitCode: 1, ms: 82, line: 3 }).at(-1), 'توقف بخطأ في السطر 3 من lib.js');
	assert.deepEqual(both({ name: 'main.js', file: 'main.js', state: 'failed', exitCode: 1, ms: 82, line: 3 }).at(-1), 'توقف بخطأ في السطر 3');
	assert.deepEqual(both({ state: 'stopped', ms: 9000 }), ['أوقفته', '', 'أوقفته']);
	assert.deepEqual(both({ state: 'lost' }), ['انقطع', '', 'انقطع البرنامج حين غاب محراب']);
	assert.deepEqual([82.4, 999, 1449, 59999, 125000].map(duration), ['82 م.ث', '999 م.ث', '1.4 ث', '59.9 ث', '2 د 5 ث']);
});

test('الشريطُ المطويُّ ينطق اسمَ من شُغّل إن كان الظاهرُ غيرَه، ولا يكرّره', () => {
	const said = (state, other) => stripLabel({ name: 'ld.js', state, exitCode: 1, line: 2 }, other);
	assert.equal(said('failed', true), 'ld.js، توقف بخطأ في السطر 2. أظهر الناتج');
	assert.equal(said('failed', false), 'توقف بخطأ في السطر 2. أظهر الناتج');
	assert.equal(said('running', true), 'ld.js يعمل. أظهر الناتج');
});

test('آخرُ سطرٍ كما يقرؤه صاحبُه، بلا ألوانٍ ولا أوامر', () => {
	assert.equal(plainOutput('\x1b[31mخطأ\x1b[0m\r\n\x1b]0;title\x07b\x1b(B\x07'), 'خطأ\nb');
	assert.equal(lastLine('a\n  b  \n\n'), 'b');
	assert.equal(lastLine('x\n10%\r20%\r'), '20%', 'العدّادُ يُعاد في سطره');
	assert.equal(lastLine('\n \n'), '');
	assert.equal(lastLine(plainOutput('Listening on 3000\r\n')), 'Listening on 3000');
	assert.equal(lastLine('يعمل على 3000\n^C\n'), 'يعمل على 3000', 'صدى Ctrl+C ليس من كلامه');
});

test('ناتجٌ لا ينتهي لا يملأ الذاكرة، ويبقى آخرُه', () => {
	let kept = '';
	for (let i = 0; i < 40000; i++) {
		kept = keepOutput(kept, `line ${i}\n`);
		assert.ok(kept.length <= KEEP * 2);
	}
	assert.ok(kept.length >= KEEP && kept.endsWith('line 39999\n'));
});

test('لمستان متتاليتان على «شغّل» لا توقفانه، ولمسةُ «أوقف» المتأخّرةُ لا تشغّله', () => {
	const tap = new SettledTap();
	tap.means('run', 0);
	assert.ok(tap.allowed(1), 'أوّلُ لمسةٍ لا تنتظر');
	tap.means('stop', 1000);
	assert.ok(!tap.allowed(1000 + SETTLE - 1) && tap.allowed(1000 + SETTLE));
	tap.means('stop', 1400); // رُسم ثانيةً ولم يتبدّل
	assert.ok(tap.allowed(1000 + SETTLE));
	tap.means('run', 2000);
	assert.ok(!tap.allowed(2100));
});

test('الناتجُ نصفُ المحرّر تقريبًا، وكلُّه في نصف شاشةٍ قصير، وعنوانُه في الورقة كما في الشيفرة', () => {
	assert.equal(outputHeight(730, 411, 914), 336);
	assert.equal(outputHeight(300, 411, 400), 300);
	assert.equal(outputWidth(914 - 64), 395, 'الشيفرةُ ليست أعرضَ من الناتج كما في النموذج [T409]');
	assert.match(css, /\.mihrab-run-output\.beside \{\s*right: auto;\s*width: var\(--mihrab-phone-left\);/, 'الناتجُ بجانب الشيفرة بغير ما حُجز له [T409]');
	assert.ok(css.includes(`grid-template-rows: ${RUN_TITLE_HEIGHT}px auto 1fr;`));
	assert.match(css, /\.action \{\s*min-width: 48px;/, 'زرٌّ أضيقُ من إصبع');
	for (const file of ['mihrabRunView.css', 'mihrabSelectionStrip.css', 'mihrabKeyRow.css']) {
		const [, layer] = /z-index: (\d+);/.exec(readFileSync(join(ROOT, 'patches', 'core', file), 'utf8'));
		assert.ok(layer > 35 && layer < 40, `${file}: مقبضُ اللوحات (35) يعلو ما تلمسه الإصبع`); // ‏.monaco-sash، وقائمةُ الإكمال 40
	}
	assert.ok(!css.includes('--monaco-monospace-font'), 'خطُّ آلةٍ كاتبةٍ على أندرويد');
});
