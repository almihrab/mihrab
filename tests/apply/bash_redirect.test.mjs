// [T935] حلقةٌ أو كتلةٌ يُحوَّل ناتجُها إلى ملفٍّ في الطرفيّة لا يدخل ملفَّها شيءٌ من المحرّر.
//
// كان تكاملُ bash يكتب رموزَه (‏633;E وفيها الأمرُ ورمزُ الجلسة، ثمّ 633;C) في أوّل ملفّ المستخدم. فهذا الاختبار:
//   ١. يطبّق الرقعةَ 076 على ملفّ اللقطة نفسِه، ويشغّل bash التفاعليَّ به كما يشغّله المحرّر.
//   ٢. يقرأ الملفّاتِ حرفًا بحرف، ويقرأ الملفَّ نفسَه بلا الرقعة: فإن نظف وحدَه سقطت الحاجةُ إليها.
//   ٣. على لينكس يفتح طرفيّةً حقيقيّة (‏script)، ويتحقّق أنّ الرموزَ تصلها: عليها علاماتُ الأوامر.
//
// الاستعمال: node tests/apply/bash_redirect.test.mjs
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const SCRIPT = 'src/vs/workbench/contrib/terminal/common/scripts/shellIntegration-bash.sh';
const dir = mkdtempSync(join(tmpdir(), 'mihrab-bash-redirect-'));
after(() => rmSync(dir, { recursive: true, force: true }));

mkdirSync(join(dir, dirname(SCRIPT)), { recursive: true });
copyFileSync(join(HERE, 'snapshot', SCRIPT), join(dir, SCRIPT));
copyFileSync(join(HERE, 'snapshot', SCRIPT), join(dir, 'before.sh'));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
git('apply', join(ROOT, 'patches', 'core', '076-bash-redirect-sequences.patch'));
copyFileSync(join(dir, SCRIPT), join(dir, 'after.sh'));

const COMMANDS = {
	'loop.txt': ['for i in 1 2; do echo $i; done > loop.txt', '1\n2\n'],
	'group.txt': ['{ echo x; } > group.txt', 'x\n'],
	'while.txt': ['while read l; do echo $l; done < loop.txt > while.txt', '1\n2\n'],
	'if.txt': ['if true; then echo t; fi > if.txt', 't\n'],
	'both.txt': ['for i in 1; do echo a; echo b >&2; done &> both.txt', 'a\nb\n'],
	'plain.txt': ['echo y > plain.txt', 'y\n'],
	'status.txt': ['false\necho $? > status.txt', '1\n'],
};
const INPUT = Object.values(COMMANDS).map(([line]) => line).join('\n') + '\nexit\n';
const ENV = { PATH: process.env.PATH, SystemRoot: process.env.SystemRoot, HOME: dir, TERM: 'xterm-256color', VSCODE_NONCE: 'secret', VSCODE_STABLE: '1' };

/** يكتب الأوامرَ في bash فيه تكاملُ المحرّر، ويردّ ما في ملفّاتها وما خرج إلى الطرفيّة. */
function type(script, terminal) {
	const at = mkdtempSync(join(dir, 'run-')), init = `../${script}`;
	const [cmd, args] = terminal ? ['script', ['-qec', `bash --noprofile --init-file ${init} -i`, '/dev/null']] : ['bash', ['--noprofile', '--init-file', init, '-i']];
	const r = spawnSync(cmd, args, { cwd: at, env: ENV, input: INPUT, encoding: 'utf8', timeout: 180000 });
	assert.ifError(r.error);
	return { files: Object.fromEntries(Object.keys(COMMANDS).map(f => [f, readFileSync(join(at, f), 'utf8')])), out: r.stdout };
}
const wanted = Object.fromEntries(Object.entries(COMMANDS).map(([f, [, text]]) => [f, text]));

test('ملفُّ المستخدم فيه ناتجُ أمره وحدَه', () => assert.deepEqual(type('after.sh').files, wanted));

test('وبلا الرقعة تدخله رموزُ المحرّر ورمزُ الجلسة', () => {
	const { files } = type('before.sh');
	for (const f of ['loop.txt', 'group.txt', 'while.txt', 'if.txt', 'both.txt']) assert.match(files[f], /^\x1b\]633;E;.*;secret\x07\x1b\]633;C\x07/s, f);
	assert.equal(files['plain.txt'], 'y\n');
});

test('وفي طرفيّةٍ حقيقيّة تصلها رموزُ كلّ أمر، والملفّاتُ نظيفة', { skip: process.platform !== 'linux' && 'script على لينكس وحدَه' }, () => {
	const { files, out } = type('after.sh', true);
	assert.deepEqual(files, wanted);
	for (const [line] of Object.values(COMMANDS)) assert.ok(out.includes(`\x1b]633;E;${line.split('\n')[0].replaceAll(';', '\\x3b')};secret\x07\x1b]633;C\x07`), line);
});
