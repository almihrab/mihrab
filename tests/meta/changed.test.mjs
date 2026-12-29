// اختبارُ وحدةٍ لاختيار `mutation.mjs --changed` [TST-07] — node --test tests/meta/changed.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { coveredGuards, elsewhere, onlyHere } from "./mutants_spec.mjs";
import { FIELDS, byGuardFilter, changedPaths, guardScript, jsImports, mustStop, parseNameStatusZ, planChanged, selectChanged, specAt, parseShard, shardOf } from "./changed.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const PY = process.platform === "win32" ? "python" : "python3";

const mu = (id, o = {}) => ({ id, guardFile: "g.py", guard: "python g.py", file: "src.py", old: "a", new: "b",
  expect: "x", why: "y", ...o });
const pick = (args) => {
  const r = selectChanged({ depsOf: () => [], ...args });
  return { ids: r.picked.map(p => `${p.m.id}:${p.why}`), wholesale: Object.fromEntries(r.wholesale) };
};

test("‏-z: المسارُ العربيّ كما هو، وللنقل والنسخ الطرفان", () => {
  const got = parseNameStatusZ("M\0docs/اقتراحات/README.md\0R087\0a/old.py\0b/new.py\0C100\0x.js\0y.js\0D\0gone.txt\0");
  assert.deepEqual([...got].sort(), ["a/old.py", "b/new.py", "docs/اقتراحات/README.md", "gone.txt", "x.js", "y.js"].sort());
});

test("‏-z: حالةٌ مجهولة أو بلا مسار ترمي لا تنحرف", () => {
  assert.throws(() => parseNameStatusZ("M\0a.py\0zz\0b.py\0"), /حالةٌ مجهولة «zz»/);
  assert.throws(() => parseNameStatusZ("R100\0only-one.py\0"), /بلا مسار/);
  assert.equal(parseNameStatusZ("").size, 0);
});

test("المُصابُ نفسُه: جديد، أو أيُّ حقلٍ من FIELDS تغيّر — و`why` وحدَه لا", () => {
  const base = new Map([["k", mu("k")], ["w", mu("w")]]);
  const mutants = [mu("n"), mu("k"), mu("w", { why: "سببٌ آخر" })];
  assert.deepEqual(pick({ mutants, base, changed: new Set() }).ids, ["n:جديد"]);
  // القائمةُ مكتوبةٌ هنا لا مستورَدة: حقلٌ يسقط من FIELDS كان يسقط من الاختبار معه فيخضرّ.
  const fields = ["old", "new", "expect", "guard", "guardFile", "file", "sec", "requires", "platform"];
  assert.deepEqual([...FIELDS].sort(), [...fields].sort(), "FIELDS غيرُ الحقول المقيسة");
  for (const f of fields) {
    const m = mu("k", { [f]: f === "requires" ? [".upstream/x"] : "تغيّر" });
    assert.deepEqual(pick({ mutants: [m], base, changed: new Set() }).ids, ["k:تغيّر"], `الحقلُ ${f} لم يُرَ`);
  }
});

// ‏(‏elsewhere وcoveredGuards من mutants_spec.mjs، ولا ملفَّ اختبارٍ له: هنا لأنّ mutation.mjs يقرأ بهما ما يزرعه.)
test("مُصابُ منصّةٍ يُتخطّى في غيرها وحدَها [T196]", () => {
  assert.equal(elsewhere({ platform: "linux" }, "win32"), true, "لينكسيٌّ على ويندوز يُزرع");
  assert.equal(elsewhere({ platform: "linux" }, "linux"), false, "لينكسيٌّ على لينكس يُتخطّى");
  assert.equal(elsewhere({}, "win32"), false, "مُصابٌ بلا منصّة يُتخطّى");
});

test("‏--platform-only يختار مُصابَ هذه المنصّة بالاسم وحدَه [T196]", () => {
  assert.equal(onlyHere({ platform: "linux" }, "linux"), true, "لينكسيٌّ على لينكس لا يُختار");
  assert.equal(onlyHere({ platform: "linux" }, "win32"), false, "لينكسيٌّ على ويندوز يُختار");
  assert.equal(onlyHere({}, "linux"), false, "مُصابٌ بلا منصّة يُختار: يعيد ما قيس على ويندوز");
});

test("مُصابُ منصّةٍ لا يُغطّي حارسَه، في الملفّ وفي مجلّد الامتداد [T196]", () => {
  const lin = { platform: "linux" };
  const got = coveredGuards([
    { guardFile: "a.py" }, { guardFile: "a.py", ...lin }, { guardFile: "l.py", ...lin },
    { guardFile: "extensions/e/x.test.js", ...lin }, { guardFile: "extensions/f/y.test.js" },
  ], ["extensions/e", "extensions/f"]);
  assert.ok(got.has("a.py"), "حارسٌ له مُصابٌ بلا منصّة غيرُ مغطًّى");
  assert.ok(!got.has("l.py"), "حارسٌ كلُّ مُصاباته لينكسيّةٌ مغطًّى");
  assert.ok(!got.has("extensions/e"), "امتدادٌ مُصابُه لينكسيٌّ وحدَه مغطًّى");
  assert.ok(got.has("extensions/f"), "امتدادٌ له مُصابٌ بلا منصّة غيرُ مغطًّى");
});

test("ملفُّه في التغيير، وما لم يُمَسّ لا يُختار", () => {
  const base = new Map([["a", mu("a")], ["b", mu("b", { file: "other.py" })]]);
  const r = pick({ mutants: [mu("a"), mu("b", { file: "other.py" })], base, changed: new Set(["src.py"]) });
  assert.deepEqual(r.ids, ["a:ملفّه src.py"]);
  assert.deepEqual(r.wholesale, {});
});

test("حارسُه أو ما يستورده: كلُّ مُصاباته، معدودةً في wholesale", () => {
  const ms = [mu("a"), mu("b"), mu("c", { guardFile: "h.py", guard: "python h.py" })];
  const base = new Map(ms.map(m => [m.id, m]));
  const direct = pick({ mutants: ms, base, changed: new Set(["g.py"]) });
  assert.deepEqual(direct.ids, ["a:حارسه", "b:حارسه"]);
  assert.deepEqual(direct.wholesale, { "g.py": 2 });
  const viaDep = pick({ mutants: ms, base, changed: new Set(["lib/core.py"]),
    depsOf: gf => (gf === "h.py" ? ["lib/core.py"] : []) });
  assert.deepEqual(viaDep.ids, ["c:حارسه يستورد lib/core.py"]);
  assert.deepEqual(viaDep.wholesale, { "h.py": 1 });
});

test("أمرُ الحارس: سكربتٌ غيرُ ملفّه (‏--module) يختار مُصاباته كلَّها، وملفُّه وما يستورده كذلك", () => {
  const mod = (id, o = {}) => mu(id, { guardFile: "tests/static/lint_checks/m.py",
    guard: "python tests/static/lint_patchers.py --module m", ...o });
  const ms = [mod("a"), mod("b"), mu("c")];
  const base = new Map(ms.map(m => [m.id, m]));
  const viaScript = pick({ mutants: ms, base, changed: new Set(["tests/static/lint_patchers.py"]) });
  assert.deepEqual(viaScript.ids, ["a:أمرُ حارسه tests/static/lint_patchers.py", "b:أمرُ حارسه tests/static/lint_patchers.py"]);
  assert.deepEqual(viaScript.wholesale, { "tests/static/lint_checks/m.py": 2 });
  const viaFile = pick({ mutants: ms, base, changed: new Set(["tests/static/lint_checks/m.py"]) });
  assert.deepEqual(viaFile.ids, ["a:حارسه", "b:حارسه"], "ملفُّ الوحدة يسبق السكربت");
  const viaDep = pick({ mutants: ms, base, changed: new Set(["tests/static/lint_checks/_framework.py"]),
    depsOf: gf => (gf === "tests/static/lint_checks/m.py" ? ["tests/static/lint_checks/_framework.py"] : []) });
  assert.deepEqual(viaDep.ids, ["a:حارسه يستورد tests/static/lint_checks/_framework.py", "b:حارسه يستورد tests/static/lint_checks/_framework.py"]);
  assert.deepEqual(pick({ mutants: [mu("c")], base, changed: new Set(["python"]) }).ids, [], "اسمُ المفسّر ليس سكربتًا");
});

test("guardScript: أوّلُ ملفِّ شيفرةٍ في الأمر، لا المفسّرُ ولا قيمةُ متغيّر", () => {
  const rows = [
    ["python tests/static/lint_patchers.py --module build.patch_floating_gap", "tests/static/lint_patchers.py"],
    ["python tests/static/lint_patchers.py --require-upstream", "tests/static/lint_patchers.py"],
    ["node tests/meta/changed.test.mjs", "tests/meta/changed.test.mjs"],
    ["MIHRAB_X=a.py python tests/t/g.py", "tests/t/g.py"],
    ["python tests\\static\\x.py", "tests/static/x.py"],
    ["python ./tests/x.py", "tests/x.py"],
    ["node --test", null],
    ["", null],
  ];
  for (const [g, want] of rows) assert.equal(guardScript(g), want, g);
  assert.equal(guardScript(undefined), null);
});

test("السببُ الأقربُ أوّلًا، وwholesale يعدّ كلَّ ما سيُشغَّل من الحارس بأيّ سبب", () => {
  const ms = [mu("n"), mu("k"), mu("z")];
  const r = pick({ mutants: ms, base: new Map([["k", mu("k")], ["z", mu("z", { file: "other.py" })]]),
    changed: new Set(["g.py", "src.py"]) });
  assert.deepEqual(r.ids, ["n:جديد", "k:ملفّه src.py", "z:تغيّر"]);
  assert.deepEqual(r.wholesale, {}, "لا مُصابَ اختير بسبب «حارسه»: لا توقّف");
  const w = pick({ mutants: [mu("n"), mu("q", { file: "q.py" })], base: new Map([["q", mu("q", { file: "q.py" })]]),
    changed: new Set(["g.py"]) });
  assert.deepEqual(w.ids, ["n:جديد", "q:حارسه"]);
  assert.deepEqual(w.wholesale, { "g.py": 2 }, "الجديدُ في الحارس نفسه يُشغَّل أيضًا فيُعَدّ");
});

test("mustStop: حارسٌ اختيرت كلُّ مُصاباته يوقف إلّا بإذن", () => {
  const w = new Map([["tests/static/lint_patchers.py", 704]]);
  assert.deepEqual(mustStop(w, false), [["tests/static/lint_patchers.py", 704]]);
  assert.equal(mustStop(w, true), null);
  assert.equal(mustStop(new Map(), false), null);
});

test("planChanged: ‏--guard يضيّق قبل التوقّف، ومرشِّحٌ لا يطابق شيئًا لا يُقرأ «لا تغيير»", () => {
  const ms = [mu("l1", { guardFile: "lint.py", guard: "python lint.py" }), mu("l2", { guardFile: "lint.py", guard: "python lint.py" }),
    mu("s1", { guardFile: "site.py", guard: "python site.py" })];
  const base = new Map(ms.map(m => [m.id, m]));
  const plan = guard => planChanged({ mutants: ms, guard, base, changed: new Set(["lint.py"]), depsFor: () => () => [], allowFull: false });
  assert.deepEqual(plan(null).stop, [["lint.py", 2]], "‏L0 تغيّر بلا --guard ⇒ توقّف");
  const narrowed = plan("site.py");
  assert.equal(narrowed.stop, null, "‏--guard site.py استبعد L0 فلا يوقفه");
  assert.deepEqual(narrowed.scoped.map(m => m.id), ["s1"]);
  assert.deepEqual(narrowed.picked, []);
  assert.deepEqual(plan("typo.py"), { noMatch: true }, "‏--guard لا يطابق شيئًا ⇒ noMatch لا قائمةٌ فارغة");
  assert.deepEqual(byGuardFilter(ms, "lint").map(m => m.id), ["l1", "l2"]);
});

test("specAt: ملفٌّ لكلّ حارس، أو mutants.json القديم، ولا سجلَّ = خطأٌ لا قائمةٌ فارغة", () => {
  const opt = { dir: "tests/meta/mutants", meta: "_meta.json", legacy: "tests/meta/mutants.json" };
  const tree = { "mb:tests/meta/mutants/a.py.json": JSON.stringify([mu("a")]),
    "mb:tests/meta/mutants/_meta.json": JSON.stringify({ uncovered: [] }),
    "old:tests/meta/mutants.json": JSON.stringify({ mutants: [mu("o")] }) };
  const show = o => (o in tree ? tree[o] : null);
  const git = args => (args[4] === "mb" ? "tests/meta/mutants/_meta.json\0tests/meta/mutants/a.py.json\0" : "");
  assert.deepEqual(specAt(git, show, "mb", opt).map(m => m.id), ["a"]);
  assert.deepEqual(specAt(git, show, "old", opt).map(m => m.id), ["o"]);
  assert.throws(() => specAt(git, show, "none1234", opt), /لا سجلَّ مُصاباتٍ عند none123/);
});

test("changedPaths على مستودعٍ حقيقيّ: نقطةُ التفرّع، والمودَعُ وغيرُه، والنقلُ، والعربيّ، وغيرُ المتتبَّع", () => {
  const root = mkdtempSync(join(tmpdir(), "changed-git-"));
  // ‏git معزولٌ عن إعداد من يشغّل الاختبار (كـ`_GIT_ISOLATED` في lint_checks/_apply.py): توقيعٌ عامّ
  // ينتظر عبارةَ المرور فيعلق الاختبار، وGIT_DIR موروثٌ من خطّافٍ يوجّه الإيداعَ إلى المستودع الحقيقيّ. ومهلة.
  const devNull = process.platform === "win32" ? "nul" : "/dev/null"; // ‏لا os.devNull لـnode على Windows: git يرفضه
  // كلُّ `GIT_*` يسقط (‏GIT_DIR، وGIT_CONFIG_PARAMETERS من `git -c … rebase --exec`، وGIT_CONFIG_KEY_*…) ثمّ يُضبط ما نريد.
  const env = Object.fromEntries(Object.entries(process.env).filter(([k]) => !/^GIT_/i.test(k)));
  Object.assign(env, { GIT_CONFIG_GLOBAL: devNull, GIT_CONFIG_NOSYSTEM: "1" });
  const g = (...a) => {
    const out = spawnSync("git", ["-c", "commit.gpgsign=false", "-c", `core.hooksPath=${devNull}`, ...a],
      { cwd: root, encoding: "utf8", env, timeout: 30_000 });
    assert.equal(out.status, 0, `git ${a.join(" ")}: ${out.stderr}`);
    return out.stdout;
  };
  const w = (rel, text) => { mkdirSync(dirname(join(root, rel)), { recursive: true }); writeFileSync(join(root, rel), text); };
  try {
    g("init", "-q", "-b", "trunk");
    g("config", "user.email", "t@t"); g("config", "user.name", "t"); g("config", "core.autocrlf", "false");
    w("same.py", "x\n"); w("docs/عربي.md", "أ\n"); w("moved.py", "m\n".repeat(20)); w("later.py", "l\n");
    g("add", "-A"); g("commit", "-qm", "base");
    g("checkout", "-qb", "feat");
    w("committed.py", "c\n"); g("add", "-A"); g("commit", "-qm", "on branch");
    g("checkout", "-q", "trunk");
    w("later.py", "after the branch point\n"); g("commit", "-qam", "trunk moves on");
    g("checkout", "-q", "feat");
    w("docs/عربي.md", "ب\n");                       // معدَّلٌ غيرُ مودَع، ومسارٌ عربيّ
    g("mv", "moved.py", "renamed.py");               // نقلٌ في الفهرس
    w("fresh.py", "u\n");                            // غيرُ متتبَّع
    const { changed } = changedPaths(a => g(...a), "trunk");
    assert.deepEqual([...changed].sort(),
      ["committed.py", "docs/عربي.md", "fresh.py", "moved.py", "renamed.py"].sort(),
      "‏later.py تغيّر في trunk بعد التفرّع فليس تغييرَك؛ وsame.py لم يُمَسّ");
  } finally { rmSync(root, { recursive: true, force: true }); }
});

test("changedPaths: الفرقُ من نقطة التفرّع إلى الشجرة العاملة، ومعه غيرُ المتتبَّع", () => {
  const calls = [];
  const git = args => {
    calls.push(args.join(" "));
    if (args[0] === "merge-base") return "mb123\n";
    if (args[0] === "diff") return args.includes("mb123") && !args.includes("HEAD") ? "M\0src.py\0" : "M\0wrong.py\0";
    if (args[0] === "ls-files") return "new/untracked.py\0";
    throw new Error("نداءٌ غيرُ متوقَّع: " + args.join(" "));
  };
  const { mb, changed } = changedPaths(git, "origin/main");
  assert.equal(mb, "mb123");
  assert.deepEqual([...changed].sort(), ["new/untracked.py", "src.py"]);
  assert.equal(calls[0], "merge-base HEAD origin/main");
  // والعربيُّ يحتاج `-z`. (‏`-M` لا يُقاس: النقلُ بطرفيه وD+A بلاه مجموعةٌ واحدة، فلا سلوكَ يتغيّر.)
  const diff = calls.find(c => c.startsWith("diff ")).split(" ");
  assert.ok(diff.includes("-z"), `diff بلا -z: ${diff.join(" ")}`);
});

test("jsImports: النسبيُّ وحده، بكلّ الصيغ", () => {
  const src = `import a from "./a.mjs";\nimport "./side.js";\nexport { x } from '../up/x.mjs';\n` +
    `const b = await import( "./dyn.mjs");\nconst c = require('./c');\nimport fs from "node:fs";\nimport y from "pkg";`;
  assert.deepEqual(jsImports(src).sort(), ["../up/x.mjs", "./a.mjs", "./c", "./dyn.mjs", "./side.js"].sort());
});

test("guard_deps.py: ما يستورده الحارسُ من المستودع، ومنه داخلَ دالّة — ولا المكتبةَ القياسيّة", () => {
  const root = mkdtempSync(join(tmpdir(), "guard-deps-"));
  try {
    const w = (rel, text) => { mkdirSync(dirname(join(root, rel)), { recursive: true }); writeFileSync(join(root, rel), text); };
    w("tests/t/g.py", "import os\nfrom pkg import core\nimport brand\nfrom sitegen import text\nimport gen_themes\ndef f():\n    import late\n");
    w("build/brand.py", "");                          // ما تضيفه حرّاسُنا بـsys.path: build وsite وmihrab-themes
    w("extensions/mihrab-themes/gen_themes.py", "");
    w("site/sitegen/__init__.py", ""); w("site/sitegen/text.py", "");
    w("tests/t/pkg/__init__.py", "");
    w("tests/t/pkg/core.py", "import shared\n");
    w("tests/t/late.py", "");
    w("build/lib/shared.py", "");
    w("tests/t/unused.py", "");
    const r = spawnSync(PY, ["-c", `import sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import guard_deps, json; ` +
      `print(json.dumps(guard_deps.deps("tests/t/g.py", ${JSON.stringify(root)})))`], { encoding: "utf8" });
    assert.equal(r.status, 0, r.stderr);
    assert.deepEqual(JSON.parse(r.stdout),
      ["build/brand.py", "build/lib/shared.py", "extensions/mihrab-themes/gen_themes.py", "site/sitegen/__init__.py", "site/sitegen/text.py",
        "tests/t/late.py", "tests/t/pkg/__init__.py", "tests/t/pkg/core.py"]);
    // ‏حارسٌ داخل حزمة (وحدةُ فحوصٍ تحت lint_checks/): يُحَلّ استيرادُها بالاسم المنقَّط من جذر الحزمة.
    w("tests/s/lc/__init__.py", ""); w("tests/s/lc/core.py", ""); w("tests/s/lc/sub/__init__.py", "");
    w("tests/s/lc/sub/mod.py", "from lc.core import x\nfrom lc import core\n");
    const pk = spawnSync(PY, ["-c", `import sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import guard_deps, json; ` +
      `print(json.dumps(guard_deps.deps("tests/s/lc/sub/mod.py", ${JSON.stringify(root)})))`], { encoding: "utf8" });
    assert.equal(pk.status, 0, pk.stderr);
    assert.deepEqual(JSON.parse(pk.stdout), ["tests/s/lc/__init__.py", "tests/s/lc/core.py", "tests/s/lc/sub/__init__.py"]);
    // ‏ومجلّدُ الوحدة آخرَ المسار لا أوّلَه: وحدةُ مرآةٍ تستورد سميَّها (‏`import mirr`) تجده في `build/` لا نفسَها.
    w("tests/s/lc/build/__init__.py", ""); w("tests/s/lc/build/mirr.py", "import mirr\nimport near\n"); w("build/mirr.py", "");
    w("tests/s/lc/build/near.py", "");   // ‏جارٌ لا سميَّ له خارجها: يُرى من مجلّده، آخرَ المسار
    const mi = spawnSync(PY, ["-c", `import sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import guard_deps, json; ` +
      `print(json.dumps(guard_deps.deps("tests/s/lc/build/mirr.py", ${JSON.stringify(root)})))`], { encoding: "utf8" });
    assert.equal(mi.status, 0, mi.stderr);
    assert.deepEqual(JSON.parse(mi.stdout), ["build/mirr.py", "tests/s/lc/__init__.py", "tests/s/lc/build/__init__.py", "tests/s/lc/build/near.py"]);
    // ‏شجرةٌ يكتشفها L0 بمشيها (‏DISCOVERS) لا يراها modulefinder: تُعَدّ كلُّها لنقطة الدخول ولمن يستوردها، بلا
    // ‏__pycache__ ولا غيرِ ‎.py‎، ولا يُعَدّ الحارسُ من مستورداته.
    w("tests/static/lint_patchers.py", "import os\n"); w("tests/static/test_x.py", "import lint_patchers\n");
    w("tests/static/other.py", "import os\n");   // ‏حارسٌ لا يحمّل L0: لا تُعَدّ له الشجرة
    w("tests/static/lint_checks/__init__.py", ""); w("tests/static/lint_checks/a.py", "import brand\n");
    w("tests/static/lint_checks/sub/__init__.py", ""); w("tests/static/lint_checks/sub/b.py", "");
    w("tests/static/lint_checks/__pycache__/c.py", ""); w("tests/static/lint_checks/notes.txt", "");
    w("tests/static/lint_checks/.hidden/d.py", "");
    // ‏وما تستورده وحدةٌ مكتشَفة (‏a.py ⇐ build/brand.py) يُعَدّ أيضًا.
    const tree = ["build/brand.py", "tests/static/lint_checks/__init__.py", "tests/static/lint_checks/a.py",
      "tests/static/lint_checks/sub/__init__.py", "tests/static/lint_checks/sub/b.py"];
    const dv = spawnSync(PY, ["-c", `import sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import guard_deps, json; ` +
      `print(json.dumps([guard_deps.deps(g, ${JSON.stringify(root)}) for g in ("tests/static/lint_patchers.py", "tests/static/test_x.py", "tests/static/other.py")]))`],
      { encoding: "utf8" });
    assert.equal(dv.status, 0, dv.stderr);
    assert.deepEqual(JSON.parse(dv.stdout), [tree, ["tests/static/lint_patchers.py", ...tree].sort(), []],
      "DISCOVERS: شجرةُ lint_checks/ وما تستورده تُعَدّ لنقطة الدخول ولمن يستوردها وحدهما، بلا __pycache__ ولا غيرِ .py");
    const bad = spawnSync(PY, [join(HERE, "guard_deps.py"), "tests/لا/يوجد.py"], { encoding: "utf8", env: { ...process.env, PYTHONIOENCODING: "utf-8" } });
    assert.equal(bad.status, 2, "حارسٌ غائبٌ يخرج بـ2 لا بأثرٍ مكدَّس");
    assert.match(bad.stderr, /لا حارسَ بهذا المسار/);
  } finally { rmSync(root, { recursive: true, force: true }); }
});

test("الأعلام: ‏--allow-full-guard بلا --changed، و--changed مع --only، وبلا قيمة — تُرفَض قبل أيّ شيء", () => {
  // ‏مهلةٌ، و`--only __none__` مع العلم الوحيد: لو انكسر رفضُه لما زُرع السجلُّ كلُّه في وظيفة CI السريعة.
  const run = (...a) => spawnSync(process.execPath, [join(HERE, "mutation.mjs"), ...a], { encoding: "utf8", timeout: 60_000 });
  for (const [args, want] of [
    [["--allow-full-guard", "--only", "__none__"], "--allow-full-guard بلا --changed"],
    [["--changed", "origin/main", "--only", "x"], "--changed مع --only"],
    [["--changed", "--allow-full-guard"], "--changed بلا قيمة"],
    [["--changed", "a", "--allow-full-guard", "--allow-full-guard"], "--allow-full-guard مكرَّر"],
    [["--platform-only", "--only", "x"], "--platform-only مع --only"],
    [["--platform-only", "--platform-only"], "--platform-only مكرَّر"],
    [["--shard", "1/2", "--only", "__none__"], "--shard مع --only"],
    [["--shard", "3/2", "--guard", "__none__"], "--shard 3/2"],
  ]) {
    const r = run(...args);
    assert.equal(r.status, 2, `${args.join(" ")}: خرج ${r.status}`);
    assert.ok(r.stderr.includes(want), `${args.join(" ")}: ${r.stderr}`);
  }
});

test("‏--platform-only --dry-run يختار مُصاباتِ منصّة العدّاء وحدَها، بلا زرع [T196]", () => {
  // ‏test_linux_tar فيه مُصاباتٌ لينكسيّةٌ وغيرُها: على لينكس تُختار اللينكسيّةُ كلُّها وحدَها، وعلى غيرها لا شيء (خرج 2).
  const file = join(HERE, "mutants", "tests", "static", "test_linux_tar.py.json");
  const all = JSON.parse(readFileSync(file, "utf8"));
  const want = all.filter(m => m.platform === process.platform).map(m => m.id).sort();
  assert.ok(all.some(m => m.platform === "linux") && all.some(m => m.platform === undefined), "السجلُّ مزيجٌ كما يُفترض");
  const r = spawnSync(process.execPath, [join(HERE, "mutation.mjs"), "--platform-only", "--guard", "test_linux_tar", "--dry-run"],
    { encoding: "utf8", timeout: 120_000 });
  const got = [...r.stdout.matchAll(/^  · (\S+)$/gm)].map(x => x[1]).sort();
  if (want.length) {
    assert.equal(r.status, 0, r.stdout.slice(-300));
    assert.deepEqual(got, want);
  } else {
    assert.equal(r.status, 2, r.stdout.slice(-300));
    assert.deepEqual(got, []);
  }
  // وبلا ‎--platform-only‎ يُختار السجلُّ كلُّه: المرشِّحُ هو ما أنقصه.
  const r2 = spawnSync(process.execPath, [join(HERE, "mutation.mjs"), "--guard", "test_linux_tar", "--dry-run"],
    { encoding: "utf8", timeout: 120_000 });
  assert.equal([...r2.stdout.matchAll(/^  · (\S+)$/gm)].length, all.length, r2.stdout.slice(-300));
});

test("‏--platform-only لا يطابق شيئًا ⇒ خرج 2 يسمّي المنصّة، لا أخضرُ لم يقِس شيئًا [T196]", () => {
  // ‏`--guard __none__` و`--dry-run`: لا يُزرَع شيءٌ على أيّ منصّة، ولا يُؤخذ القفلُ (‏يُشغَّل تحت المشغِّل حارسًا).
  const r = spawnSync(process.execPath, [join(HERE, "mutation.mjs"), "--platform-only", "--guard", "__none__", "--dry-run"],
    { encoding: "utf8", timeout: 120_000 });
  assert.equal(r.status, 2, `خرج ${r.status}: ${r.stdout.slice(-300)}`);
  assert.ok(r.stdout.includes(`--platform-only على ${process.platform}`), r.stdout.slice(-300));
});

test("‏--shard: الحصصُ معًا هي المختارُ كلُّه بلا تكرار، والصيغةُ الخاطئةُ تُرفَض [T901]", () => {
  const list = Array.from({ length: 11 }, (_, k) => `m${k}`);
  for (const n of [1, 2, 3, 8]) {
    const parts = Array.from({ length: n }, (_, k) => shardOf(list, parseShard(`${k + 1}/${n}`)));
    assert.deepEqual(parts.flat().sort(), [...list].sort(), `n=${n}`);
    assert.ok(Math.max(...parts.map(x => x.length)) - Math.min(...parts.map(x => x.length)) <= 1, `n=${n}: متقاربة`);
  }
  // بالتناوب: المتجاوران (حارسٌ واحدٌ وزمنٌ متقارب) في حصّتين.
  assert.deepEqual(shardOf(list, { i: 2, n: 3 }), ["m1", "m4", "m7", "m10"]);
  for (const bad of ["0/2", "3/2", "1", "1/0", "a/2", "1/2/3", " 1/2", "-1/2"]) assert.ok(parseShard(bad).error, bad);
});

test("‏mutation_shards.mjs: كلُّ حصّةٍ في نسختها، والمختارُ كلُّه مرّةً واحدة، وفشلُ حصّةٍ فشلُه [T901]", () => {
  // ‏--dry-run: لا زرعَ ولا قفل، فهو آمنٌ تحت المشغِّل. والحارسُ صغير، فتُملأ الحصّتان.
  const run = (...a) => spawnSync(process.execPath, [join(HERE, "mutation_shards.mjs"), ...a], { encoding: "utf8", timeout: 120_000 });
  const all = JSON.parse(readFileSync(join(HERE, "mutants", "tests", "static", "test_linux_tar.py.json"), "utf8")).map(m => m.id);
  const r = run("2", "--guard", "test_linux_tar", "--dry-run");
  assert.equal(r.status, 0, r.stdout.slice(-300) + r.stderr.slice(-300));
  const got = [...r.stdout.matchAll(/^\[([12])\/2\]   · (\S+)$/gm)];
  assert.deepEqual(got.map(x => x[2]).sort(), [...all].sort());
  assert.deepEqual([...new Set(got.map(x => x[1]))].sort(), ["1", "2"]);
  assert.match(r.stdout, /✅ الحصصُ الـ2 كلُّها خضراء/);
  // مرشِّحٌ لا يطابق شيئًا يخرج بـ2 في كلّ حصّة، فلا يُقرأ المجموعُ أخضر.
  const one = run("2", "--guard", "__none__", "--dry-run");
  assert.equal(one.status, 2, one.stdout.slice(-300));
  assert.match(one.stdout, /❌ حصصٌ لم تنجح: 1\/2 \(خرج 2\)، 2\/2 \(خرج 2\)/);
  for (const a of [[], ["1", "--platform-only"], ["9"], ["2", "--shard", "1/2"], ["2", "--dump-failures", "x"]])
    assert.equal(run(...a).status, 2, a.join(" "));
});
