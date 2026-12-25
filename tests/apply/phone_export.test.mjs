// ‏[PHN-01 · T402] تصديرُ المشروع: ما يُكتب في ‏ZIP وما يُترك.
// يصرّف android/src/dev/mihrab/android/Export.java نفسَه (لا يستعمل إلّا JDK) ويكتب به ملفًّا حقيقيًّا ثمّ يقرؤه. يلزمه JDK 11 فأحدث:
//   node --experimental-strip-types tests/apply/phone_export.test.mjs
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { exportName, filesCount } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabShell.ts')).href);

const work = mkdtempSync(join(tmpdir(), 'mihrab-export-'));
after(() => rmSync(work, { recursive: true, force: true }));
const jdk = tool => process.env.JAVA_HOME ? join(process.env.JAVA_HOME, 'bin', tool) : tool;
const run = (tool, args, input) => {
	const r = spawnSync(jdk(tool), args, { encoding: 'utf8', input, env: { ...process.env, LC_ALL: 'C.UTF-8' } });
	assert.ok(!r.error, `${tool} غيرُ موجود: يلزم JDK في JAVA_HOME أو PATH`);
	return r;
};

const DRIVER = `package dev.mihrab.android;
import java.io.*; import java.nio.charset.StandardCharsets; import java.util.*; import java.util.zip.*;
class Driver { public static void main(String[] a) throws Exception {
	PrintStream say = new PrintStream(System.out, true, "UTF-8");
	a = new String(System.in.readAllBytes(), StandardCharsets.UTF_8).split("\\n"); // أسماءٌ عربيّة: سطرُ الأوامر على ويندوز يفسدها
	Export e = new Export(new File(a[0]));
	List<File> from = new ArrayList<>(); for (int i = 3; i < a.length; i++) from.add(new File(a[0], a[i]));
	try { e.write(from, a[2].equals("zip"), new FileOutputStream(a[1])); } catch (IOException x) { say.println("refused"); return; }
	say.println(e.files + " " + e.skipped);
	if (a[2].equals("zip")) try (ZipFile z = new ZipFile(a[1])) { for (ZipEntry n : Collections.list(z.entries())) say.println(n.getName() + "=" + new String(z.getInputStream(n).readAllBytes(), StandardCharsets.UTF_8)); }
} }`;

const home = join(work, 'home');
const put = (path, text) => { mkdirSync(dirname(join(home, path)), { recursive: true }); writeFileSync(join(home, path), text); };
put('projects/متجر/src/index.js', 'let a;');
put('projects/متجر/.git/HEAD', 'ref');
put('projects/متجر/node_modules/m/i.js', 'm');
put('projects/متجر/فاتورة.js', 'ف');
mkdirSync(join(home, 'projects/متجر/empty'));
put('projects/أخرى/src/index.js', 'let b;');
put('.npmrc', 'سرُّ npm');
writeFileSync(join(work, 'secret'), 'سرّ');
// ويندوز لا ينشئ رابطًا بلا إذن، وCI على لينكس.
const linked = (() => { try { symlinkSync('src/index.js', join(home, 'projects/متجر/link.js'), 'file'); symlinkSync(join(home, 'projects'), join(home, 'projects/متجر/up'), 'dir'); symlinkSync(join(work, 'secret'), join(home, 'projects/متجر/out'), 'file'); symlinkSync(join(home, '.npmrc'), join(home, 'projects/متجر/rc'), 'file'); return true; } catch { return false; } })();

mkdirSync(join(work, 'out'));
writeFileSync(join(work, 'Driver.java'), DRIVER);
const built = run('javac', ['-encoding', 'UTF-8', '--release', '11', '-d', join(work, 'out'), join(ROOT, 'android', 'src', 'dev', 'mihrab', 'android', 'Export.java'), join(work, 'Driver.java')]);
assert.equal(built.status, 0, built.stderr);
const write = (kind, ...from) => run('java', ['-cp', join(work, 'out'), 'dev.mihrab.android.Driver'], [home, join(work, 'made'), kind, ...from].join('\n')).stdout.trim().split(/\r?\n/);

test('المشروعُ كلُّه: ما أُخفي منه، وما نُزّل، والمجلّدُ الفارغ', () => {
	const [count, ...entries] = write('zip', 'projects/متجر');
	assert.deepEqual(entries.filter(e => !e.includes('link.js')), ['متجر/=', 'متجر/.git/=', 'متجر/.git/HEAD=ref', 'متجر/empty/=', 'متجر/node_modules/=', 'متجر/node_modules/m/=', 'متجر/node_modules/m/i.js=m',
		'متجر/src/=', 'متجر/src/index.js=let a;', 'متجر/فاتورة.js=ف']);
	assert.equal(count, linked ? '5 3' : '4 0');
});

test('الرابطُ إلى ملفٍّ ممّا يُصدَّر يُنسخ ما فيه، وإلى غيره أو إلى مجلّدٍ يُترك ويُعدّ', { skip: !linked && 'لا روابطَ على هذا النظام بلا إذن' }, () => {
	const entries = write('zip', 'projects/متجر');
	assert.ok(entries.includes('متجر/link.js=let a;'));
	assert.ok(!entries.some(e => e.includes('سرّ') || e.startsWith('متجر/up')), 'رابطٌ أخرج ما ليس في المشروع، أو دار على نفسه');
	assert.deepEqual(write('zip', 'projects/متجر/link.js'), ['0 1'], 'رابطٌ صُدّر وحدَه، وما يشير إليه لم يُطلب');
});

test('وما اتّفق اسمُه من مجلّدين يُكتب كلُّه', () => {
	assert.deepEqual(write('zip', 'projects/متجر/src/index.js', 'projects/أخرى/src/index.js'), ['2 0', 'index.js=let a;', 'index (2).js=let b;']);
	assert.deepEqual(write('zip', 'projects/متجر/src', 'projects/أخرى/src'), ['2 0', 'src/=', 'src/index.js=let a;', 'src (2)/=', 'src (2)/index.js=let b;']);
});

test('وملفٌّ واحدٌ كما هو، ولا يُكتب شيءٌ من خارج المشاريع', () => {
	assert.deepEqual(write('raw', 'projects/متجر/فاتورة.js'), ['1 0']);
	assert.equal(readFileSync(join(work, 'made'), 'utf8'), 'ف');
	assert.deepEqual(write('raw', '../secret'), ['refused']);
	assert.deepEqual(write('zip', 'projects/متجر', 'projects/../../secret'), ['refused']);
	assert.ok(existsSync(join(work, 'secret')));
});

test('اسمُ النسخة باسم المشروع ويومها، والعددُ كما يُقال', () => {
	assert.equal(exportName(['متجر'], true, '2026-12-26'), 'متجر-2026-12-26.zip');
	assert.equal(exportName(['a', 'b'], true, '2026-12-26'), 'mihrab-2026-12-26.zip');
	assert.equal(exportName(['a:b?.js'], false, '2026-12-26'), 'a_b_.js');
	assert.deepEqual([0, 1, 2, 3, 10, 11, 99, 100, 102, 103, 111].map(filesCount), ['0 ملفّ', 'ملفّ واحد', 'ملفّان', '3 ملفّات', '10 ملفّات', '11 ملفًّا', '99 ملفًّا', '100 ملفّ', '102 ملفّ', '103 ملفّات', '111 ملفًّا']);
});
