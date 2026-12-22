// لونُ نقاطٍ من لقطة BMP [T172]: node px.mjs <bmp> <pts.json> <عرضُ الشاشة بالنقاط> ← [{name, rgb}] (متوسّطُ مربّعٍ 5×5).
import { readFileSync } from 'node:fs';
const [bmp, ptsFile, sw] = process.argv.slice(2);
const b = readFileSync(bmp);
const off = b.readUInt32LE(10), w = b.readInt32LE(18), h0 = b.readInt32LE(22), bpp = b.readUInt16LE(28);
const h = Math.abs(h0), row = Math.ceil(w * bpp / 32) * 4, scale = w / Number(sw);
const px = (x, y) => { const yy = h0 > 0 ? h - 1 - y : y; const o = off + yy * row + x * (bpp / 8); return [b[o + 2], b[o + 1], b[o]]; };
const pts = JSON.parse(readFileSync(ptsFile, 'utf8')).pts;
console.log(JSON.stringify({ scale, w, h, bpp, at: pts.map(p => {
	const cx = Math.round(p.x * scale), cy = Math.round(p.y * scale); const acc = [0, 0, 0]; let n = 0;
	for (let dx = -2; dx <= 2; dx++) { for (let dy = -2; dy <= 2; dy++) { const c = px(cx + dx, cy + dy); acc[0] += c[0]; acc[1] += c[1]; acc[2] += c[2]; n++; } }
	return { name: p.name, rgb: acc.map(v => Math.round(v / n)) };
}) }));
