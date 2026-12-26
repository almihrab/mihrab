// ‏[PHN-01 · T367] شريطُ الإيداع على الهاتف سلوكيًّا: ما يفعله الزرُّ الواحد، وما يقال حين ينقص شيء، والمشروعُ بلا سجلّ.
// يشغّل patches/core/mihrabCommit.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_commit.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const C = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabCommit.ts')).href);

// كما تكتبها إضافةُ git (‏actionButton.ts)، بالعربيّة وبلا ترجمة.
const button = (command, title = '', enabled = true) => ({ command, title, enabled });
const sync = (behind, ahead, enabled) => button('git.sync', `$(sync) Sync Changes${behind ? ` ${behind}$(arrow-down)` : ''}${ahead ? ` ${ahead}$(arrow-up)` : ''}`, enabled);
const idle = button('git.commit', '$(check) Commit', false);
const step = (now, online = true) => C.nextStep({ conflicts: 0, staged: 0, changed: 0, message: '', button: idle, ...now }, online);

test('زرٌّ واحد: يودع ما دام في المشروع تغيير، ثمّ يدفع أو يسحب أو ينشر، ثمّ لا زرّ', () => {
	for (const [now, does, label] of [
		[{ changed: 3, message: 'و' }, 'commit', 'إيداع'],
		[{ staged: 2, message: 'و' }, 'commit', 'إيداع'],
		[{ staged: 1, changed: 2, message: 'و' }, 'commit', 'إيداع المجهز: ملف واحد'],
		[{ staged: 2, changed: 2, message: 'و' }, 'commit', 'إيداع المجهز: ملفان'],
		[{ changed: 1, message: 'و', button: sync(1, 1) }, 'commit', 'إيداع'],
		[{ button: sync(0, 1) }, 'sync', 'دفع إيداع واحد'],
		[{ button: sync(2, 0) }, 'sync', 'سحب إيداعين'],
		[{ button: sync(3, 12) }, 'sync', 'سحب ودفع'],
		[{ button: button('git.publish', '$(cloud-upload) Publish Branch') }, 'publish', 'انشر على GitHub'],
		[{}, 'none', C.CLEAN], [{ button: undefined }, 'none', C.CLEAN],
	]) {
		const s = step(now);
		assert.deepEqual([s.step, s.label, s.missing], [does, label, undefined], JSON.stringify(now));
	}
});

// كما يكتبه المنبع (‏extHostCommands.ts: toInternal). والاختبارُ أعلاه يمرّر الاسمَ نفسَه، فمرّ والشريطُ على الهاتف لا يعرض النشرَ أبدًا.
test('زرُّ المنبع يصل باسمٍ مستعار، ويُعرف', () => {
	const id = '__vsc8f14e45f-ceea-467f-a8d1-1c9e0f2b7a33';
	assert.deepEqual(['git.publish /12', 'git.sync /3', 'git.commit /140'].map(a => C.commandName(id, [a])), ['git.publish', 'git.sync', 'git.commit']);
	assert.deepEqual([C.commandName('git.sync', undefined), C.commandName('git.sync', ['git.publish /1']), C.commandName(id, undefined), C.commandName(id, [7])], ['git.sync', 'git.sync', id, id]);
});

test('العددُ كما يُقال', () => {
	const said = n => step({ button: sync(0, n) }).label.replace('دفع ', '');
	assert.deepEqual([1, 2, 3, 10, 11, 99, 100, 101, 102, 103, 111].map(said),
		['إيداع واحد', 'إيداعين', '3 إيداعات', '10 إيداعات', '11 إيداعًا', '99 إيداعًا', '100 إيداع', '101 إيداع', '102 إيداع', '103 إيداعات', '111 إيداعًا']);
	assert.equal(step({ staged: 11, changed: 1, message: 'و' }).label, 'إيداع المجهز: 11 ملفًا');
});

test('ما ينقص يقال: وصفٌ، أو تعارضٌ لم يُحلّ، أو شبكة. ولا يمنع انقطاعُها الإيداع', () => {
	assert.equal(step({ changed: 1, message: ' \n' }).missing, C.NO_MESSAGE);
	assert.equal(step({ changed: 1, message: 'و' }, false).missing, undefined);
	assert.equal(step({ conflicts: 1, staged: 2, changed: 1, message: 'و' }).missing, C.CONFLICTS);
	for (const b of [sync(1, 0), sync(0, 1), sync(1, 1), button('git.publish')]) assert.equal(step({ button: b }, false).missing, C.OFFLINE);
});

test('دمجٌ حُلَّ بما كان عندك لا يغيّر ملفًّا، ويُودع', () => {
	assert.deepEqual([step({ button: button('git.commit', '$(check) Continue'), message: 'دمج' }).step, step({ button: button('git.commit', '$(check) Continue') }).missing], ['commit', C.NO_MESSAGE]);
});

test('ما بدأ من قائمة المنبع يُرى على الزرّ ولا يُبدأ ثانية', () => {
	assert.ok(step({ changed: 1, message: 'و', button: idle }).busy && step({ button: sync(0, 1, false) }).busy && step({ button: button('git.publish', '', false) }).busy);
	assert.ok(!step({ changed: 1, message: 'و', button: button('git.commit') }).busy && !step({}).busy, 'ولا شيءَ يُودع: زرُّ المنبع معطَّلٌ وليس يعمل');
	assert.deepEqual([sync(0, 1), sync(1, 0), sync(1, 1)].map(b => step({ button: b }).doing), ['يدفع…', 'يسحب…', 'يسحب ثم يدفع…']);
});

test('بعد المزامنة يقال ما وصل وإلى أين', () => {
	assert.deepEqual([sync(0, 2), sync(2, 0), sync(1, 1)].map(b => C.synced('sync', b.title)), [C.PUSHED, C.PULLED, C.PUSHED]);
	assert.equal(C.synced('publish', '$(cloud-upload) Publish Branch'), C.PUSHED, 'وأوّلُ دفعٍ لفرعٍ دفعٌ لا سحب');
});

test('مشروعٌ بلا سجلٍّ يبدؤه، ومجلّدُ المشاريع كلِّها لا', () => {
	const [mine, all] = [C.noRepository(true), C.noRepository(false)];
	assert.deepEqual(mine.buttons.map(b => b[0]), ['ابدأ السجل', 'استنسخ من GitHub']);
	assert.deepEqual(all.buttons.map(b => b[0]), ['افتح مشروعًا', 'استنسخ من GitHub']);
	assert.ok(!JSON.stringify(all).includes('phoneGit.init'), 'كانت تصير المشاريعُ كلُّها مستودعًا واحدًا');
});

test('ما يناديه الشريطُ من الأوامر مسجَّلٌ في إضافة الترحيب', () => {
	const { COMMANDS } = createRequire(import.meta.url)(join(ROOT, 'extensions', 'mihrab-welcome', 'phone-git.js'));
	const src = ['mihrabCommit.ts', 'mihrabCommitBar.ts'].map(f => readFileSync(join(ROOT, 'patches', 'core', f), 'utf8')).join('\n');
	assert.deepEqual([...new Set(src.match(/mihrab\.phoneGit\.\w+/g))].sort(), Object.values(COMMANDS).sort());
});
