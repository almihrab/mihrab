#!/bin/bash
# اختبارات PathGuard على الحاسوب، ثم طفرات: كل تعطيل لحد من الحدود يجب أن يفشل اختبارًا.
set -u; cd "$(dirname "$0")"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
swiftc App/PathGuard.swift GuardTests/main.swift -o "$T/guard" && "$T/guard" || exit 1
cat > "$T/m.py" <<'P'
import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
top = sys.argv[1]; src = open("App/PathGuard.swift", encoding="utf8").read()
M = [("under without slash", 'p.utf8.starts(with: (dir + "/").utf8)', 'p.utf8.starts(with: dir.utf8)'),
 ("no containment", 'guard p == base || Self.under(p, base) else', 'guard true else'),
 ("no folder name check", 'guard p.first == name, ', 'guard '),
 ("broken link allowed", 'guard let r = try? Self.real(e) else { throw BridgeError(code: "NoPermissions") }', 'guard let r = try? Self.real(e) else { return e }'),
 ("links not resolved", 'guard let s = Self.info(e), Self.kind(s) == S_IFLNK else { return e }', 'return e'),
 ("root can be deleted", 'guard let last = p.last else { throw BridgeError(code: "NoPermissions") }', 'guard let last = p.last else { return base }'),
 ("webview roots ignored", 'if let b = try? Self.real(target(root)), Self.under(r, b) { return r }', 'return r'),
 ("webview empty roots", 'throw BridgeError(code: "NoPermissions")\n    }\n\n    // MARK', 'return r\n    }\n\n    // MARK'),
 ("read follows links", 'O_RDONLY | O_NOFOLLOW_ANY', 'O_RDONLY'),
 ("delete always recursive", 'else if recursive {', 'else if true {'),
 ("write in place", 'try h.write(contentsOf: data); try h.synchronize(); try h.close(); beforeSwap()\n            guard Darwin.rename(tmp, to) == 0', 'try h.close(); unlink(tmp); try data.write(to: URL(fileURLWithPath: to))\n            guard true'),
 ("download replaces a file", 'UInt32(RENAME_EXCL)', '0'),
 ("download leaves the folder", 'wanted.utf8.split(separator: 0x2F).last.map { String(decoding: $0, as: UTF8.self) } ?? ""', 'wanted'),
 ("download name split by characters", 'wanted.utf8.split(separator: 0x2F).last.map { String(decoding: $0, as: UTF8.self) } ?? ""', 'wanted.split(separator: "/").last.map(String.init) ?? ""'),
 ("download named before it is whole", 'try h.write(contentsOf: data); try h.synchronize(); try h.close(); beforeName()', 'try data.write(to: URL(fileURLWithPath: dir + "/" + name)); beforeName(); unlink(tmp); if true { return name }'),
 ("folder and name split by characters", 'let u = p.utf8, i = u.index(after: u.lastIndex(of: 0x2F)!); return (String(decoding: u[..<i], as: UTF8.self), String(decoding: u[i...], as: UTF8.self))', 'let i = p.index(after: p.lastIndex(of: "/")!); return (String(p[..<i]), String(p[i...]))'),
 ("mode lost", 'fchmod(fd, old.st_mode & 0o7777);', '_ = old;'),
 ("same file not recognised", '!(sa.st_ino == sb.st_ino && sa.st_dev == sb.st_dev)', 'true'),
 ("overwrite not asked", 'guard overwrite else { throw BridgeError(code: "FileExists") }', ''),
 ("rename target unchecked", 'b = try entry(other)', 'b = String(base[..<base.lastIndex(of: "/")!]) + other'),
 ("read-only overwritten", 'if old != nil, access(to, W_OK) != 0', 'if false'),
 ("read-only not told", '&& access(at, W_OK) != 0', '&& false'),
 ("leftovers never removed", 'try? FileManager.default.removeItem(atPath: p)', '_ = p'),
 ("fresh leftover removed", '> day', '> -1'),
 ("leftover name not checked", ' && UUID(uuidString: String(name.dropFirst(mark.count))) != nil', ''),
 ("folder replaced without swap", 'guard renamex_np(a, b, UInt32(RENAME_SWAP))', 'guard Darwin.rename(a, b)'),
 ("leftover age from the file date", 's.st_ctimespec.tv_sec', 's.st_mtimespec.tv_sec'),
 ("replaced folder keeps the source name", 'do { try move(a, old) } catch { _ = renamex_np(a, b, UInt32(RENAME_SWAP)); throw error }', '_ = old'),
 ("failed replacement not undone", 'catch { _ = renamex_np(a, b, UInt32(RENAME_SWAP)); throw error }', 'catch { throw error }'),
 ("busy file waited for", 'DispatchWorkItem { c.cancel() }', 'DispatchWorkItem { }'),
 ("waits for ever", 'timeout: .now() + seconds', 'timeout: .distantFuture'),
 ("late answer kept", 'if tooLate { late(v) }', 'if tooLate { }'),
 ("dots allowed", 'Array($0.utf8) == [0x2E] || Array($0.utf8) == [0x2E, 0x2E] || ', '')]
def one(i):
    n, a, b = M[i]
    if src.count(a) != 1: return f"BROKEN mutation {n}: found {src.count(a)}"
    d = f"{top}/{i}"; os.mkdir(d); open(d + "/PathGuard.swift", "w", encoding="utf8").write(src.replace(a, b))
    c = subprocess.run(["swiftc", d + "/PathGuard.swift", "GuardTests/main.swift", "-o", d + "/g"], capture_output=True, text=True)
    if c.returncode: return f"BROKEN mutation {n}: {[l for l in c.stderr.splitlines() if 'error:' in l][:1]}"
    r = subprocess.run([d + "/g"], capture_output=True, text=True, timeout=60)
    f = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
    return f"caught {n}: {len(f)} ({f[0][5:60]})" if r.returncode and f else (f"caught {n}: stopped" if r.returncode else f"SURVIVED {n}")
with ThreadPoolExecutor(3) as x: out = list(x.map(one, range(len(M))))
print("\n".join(out)); sys.exit(any(not l.startswith("caught") for l in out))
P
python3 "$T/m.py" "$T"
