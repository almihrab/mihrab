// File logger with the interface of @vscode/spdlog, without its glibc addon.
const fs = require('fs'), path = require('path');
const names = ['trace', 'debug', 'info', 'warn', 'error', 'critical', 'off'];
class Logger {
	constructor(type, name, file, maxSize) { this.level = 2; this.file = file; this.max = maxSize || 5e6; this.raw = false; fs.mkdirSync(path.dirname(file), { recursive: true }); }
	getLevel() { return this.level; } setLevel(l) { this.level = l; } setPattern() { } clearFormatters() { this.raw = true; } flush() { } drop() { }
	_w(l, m) {
		if (l < this.level) { return; }
		try {
			if (fs.existsSync(this.file) && fs.statSync(this.file).size > this.max) { fs.renameSync(this.file, this.file + '.1'); }
			fs.appendFileSync(this.file, this.raw ? m : `${new Date().toISOString()} [${names[l]}] ${m}\n`);
		} catch { /* a log line is never worth a crash */ }
	}
}
names.slice(0, 6).forEach((n, l) => Logger.prototype[n] = function (m) { this._w(l, m); });
const make = async (name, file, size, files) => new Logger('rotating', name, file, size, files);
// One assignment per name: Node reads these names statically when an ES module imports this file.
exports.version = 0;
exports.setLevel = () => { };
exports.setFlushOn = () => { };
exports.Logger = Logger;
exports.createRotatingLogger = make;
exports.createAsyncRotatingLogger = make;
