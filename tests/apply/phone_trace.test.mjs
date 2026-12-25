// ‏[PHN-01 · T403] الخطأُ من ناتج البرنامج: رسالتُه وملفُّه وسطرُه، على أثرٍ حقيقيٍّ محفوظ.
// ‏node.txt من Node 24.24.0 في تطبيق أندرويد نفسِه، وpython.txt من Python 3.12؛ وتبدّلت فيهما المسارات وحدَها إلى ‎/app‎.
// يشغّل patches/core/mihrabTrace.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_trace.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { errorIn } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabTrace.ts')).href);

const outputs = file => Object.fromEntries(readFileSync(join(HERE, 'phone_trace', file), 'utf8').replaceAll('\r\n', '\n').split(/^=== /m).slice(1)
	.map(part => { const [, name, output] = /^(.+)\n([^]*?)=> \d+\n$/.exec(part); return [name, output]; }));
const seen = output => { const e = errorIn(output, '/app'); return e && [e.message, e.path?.replace('/app/', ''), e.line, e.column]; };

const NODE = {
	'src/ref.js': ['yy is not defined', 'src/ref.js', 3, 33],
	'src/reject.js': ['فشل الاتّصال', 'src/reject.js', 3, 9],
	'src/syntax.js': ["Unexpected token ';'", 'src/syntax.js', 2, 12],
	'src/throwstr.js': ['نص خام', 'src/throwstr.js', 2, undefined],
	'src/null.js': ['null', 'src/null.js', 1, undefined],
	'src/obj.js': ['{ a: 1 }', 'src/obj.js', 1, undefined],
	'src/json.js': ["Expected property name or '}' in JSON at position 1 (line 1 column 2)", 'src/json.js', 2, 16],
	'src/imp.mjs': ["Cannot find module 'src/none.mjs'", 'src/imp.mjs', undefined, undefined],
	'src/named.mjs': ["The requested module './ok.mjs' does not provide an export named 'y'", 'src/named.mjs', 1, 10],
	'src/req.js': ["Cannot find module './nope'", 'src/req.js', 1, 11],
	'src/enum.ts': ['TypeScript enum is not supported in strip-only mode', 'src/enum.ts', 2, 1],
	'src/tserr.ts': ["Cannot read properties of null (reading 'length')", 'src/tserr.ts', 3, 15],
	'src/assert.js': ['Expected values to be strictly equal: 1 !== 2', 'src/assert.js', 2, 8],
	'src/enoent.js': ["ENOENT: no such file or directory, open 'missing.txt'", 'src/enoent.js', 1, 15],
	'src/custom.js': ['سبب', 'src/custom.js', 2, 11],
	'src/two.js': ['last', 'src/two.js', 3, 7],
	'src/port.js': ['listen EADDRINUSE: address already in use :::3000', 'src/port.js', 1, 87],
	'src/حساب الراتب.js': ['قيمة is not defined', 'src/حساب الراتب.js', 2, 19],
	'src/await.js': ["ENOENT: no such file or directory, open 'none.txt'", 'src/await.js', 3, 16],
	'src/await.mjs': ["ENOENT: no such file or directory, open 'none.txt'", 'src/await.mjs', 3, 14],
	'src/all.js': ["ENOENT: no such file or directory, open 'none.txt'", 'src/all.js', 4, 29],
	'src/any.js': ['All promises were rejected', undefined, undefined, undefined],
	'src/callback.js': ["ENOENT: no such file or directory, open 'none.txt'", 'src/callback.js', 3, undefined],
	'src/eval.js': ['zz is not defined', 'src/eval.js', 3, 10],
	'src/newfn.js': ['zz is not defined', 'src/newfn.js', 2, 28],
	'src/fetch.js': ['fetch failed: connect ECONNREFUSED 127.0.0.1:5999', undefined, undefined, undefined],
	'src/fetchname.mjs': ['fetch failed: getaddrinfo ENOTFOUND mihrab.invalid', undefined, undefined, undefined],
	'src/main.js': ["Cannot read properties of undefined (reading 'value')", 'src/lib.js', 3, 47],
	'src/rejectstr.js': ['لا اتّصال', undefined, undefined, undefined],
	'src/rethrow.js': ["Expected property name or '}' in JSON at position 1 (line 1 column 2)", 'src/rethrow.js', 3, 8],
	'src/exit.js': undefined,
	'src/ok.mjs': undefined,
	'src/a.sh': undefined,
};
const PYTHON = {
	'key.py': ["KeyError: 'name'", 'key.py', 2, undefined],
	'syn.py': ["SyntaxError: '(' was never closed", 'syn.py', 2, undefined],
	'impbad.py': ['IndentationError: unexpected indent', 'lib/bad.py', 3, undefined],
	'js.py': ['JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)', 'js.py', 2, undefined],
	'chain.py': ['ValueError: سطر', 'chain.py', 4, undefined],
	'nomod.py': ["ModuleNotFoundError: No module named 'nope'", 'nomod.py', 1, undefined],
	'rec.py': ['RecursionError: maximum recursion depth exceeded', 'rec.py', 1, undefined],
	'ki.py': ['KeyboardInterrupt', 'ki.py', 1, undefined],
	'ex.py': undefined,
};

for (const [name, file, want] of [['Node', 'node.txt', NODE], ['Python', 'python.txt', PYTHON]]) {
	test(`${name}: الرسالةُ والملفُّ والسطرُ لكلّ خطأٍ محفوظ`, () => {
		const all = outputs(file);
		assert.deepEqual(Object.keys(all).sort(), Object.keys(want).sort());
		for (const [program, output] of Object.entries(all)) {
			assert.deepEqual(seen(output), want[program], program);
		}
	});
}

test('الخطأُ في ملفٍّ مستورَدٍ لا فيمن استورده، وما في المكتبات لا يُنسب إلى المشروع', () => {
	const tail = '\n\nNode.js v24.24.0\n', caret = '\nx\n^\n\n';
	assert.deepEqual(seen(`/app/bad.js:2${caret}SyntaxError: Unexpected token\n    at wrapSafe (node:internal:1:1)\n    at Object.<anonymous> (/app/main.js:1:11)${tail}`), ['Unexpected token', 'bad.js', 2, 1]);
	assert.deepEqual(seen(`/app/node_modules/m/i.js:9${caret}Error: من المكتبة\n    at m (/app/node_modules/m/i.js:9:3)\n    at main (/app/main.js:4:2)${tail}`), ['من المكتبة', 'main.js', 4, 2]);
	assert.deepEqual(seen(`/other/a.js:9${caret}Error: بعيد\n    at m (/other/a.js:9:3)\n    at n (/app-old/b.js:1:1)${tail}`), ['بعيد', undefined, undefined, undefined]);
	assert.deepEqual(seen(`file:///app/%D8%A3%20b.mjs:1${caret}Error: س\n    at file:///app/%D8%A3%20b.mjs:1:7${tail}`), ['س', 'أ b.mjs', 1, 7]);
});

test('في أندرويد يفتح محراب ‎/data/user/0‎ ويقول البرنامجُ ‎/data/data‎، والمجلّدُ واحد', () => {
	const output = '/data/data/dev.m/projects/a.js:3\nx\n^\n\nReferenceError: x is not defined\n    at f (/data/data/dev.m/projects/a.js:3:1)\n\nNode.js v24.24.0\n';
	assert.deepEqual(errorIn(output, '/data/user/0/dev.m/projects'), { message: 'x is not defined', path: '/data/user/0/dev.m/projects/a.js', line: 3, column: 1 });
	assert.equal(errorIn(output, '/data/user/10/dev.m/projects').path, undefined);
});

test('ما طبعه البرنامجُ وأكمل ليس خطأَه', () => {
	assert.equal(errorIn('Error: x\n    at f (/app/a.js:1:1)\n', '/app'), undefined);
	assert.equal(errorIn('', '/app'), undefined);
	assert.equal(errorIn('File "a", line 1\nقال: Error: لا\n', '/app'), undefined);
});
