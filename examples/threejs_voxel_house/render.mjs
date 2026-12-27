// Render the Three.js voxel house example.
//
// Deterministic frame(t) screenshots from headless Chrome piped into
// ffmpeg, with a small synthesized music loop (no samples, no quota).
//
// Optimized settings (measured ~3.5x faster than full-res on
// software-rendered Chrome): the 3D layer renders at 540x960 and is
// CSS-upscaled under the full-resolution text overlay, shadow map
// 1024, 24 fps. See skills/code-shorts/references/threejs-episodes.md.
//
// Usage:
//   npm install
//   node render.mjs --preview   # 4 preview frames in output/
//   node render.mjs             # output/threejs_voxel_house.mp4
import puppeteer from 'puppeteer';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const FPS = 24, DUR = 10.0, TOTAL = FPS * DUR;
const dir = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.join(dir, 'output');
fs.mkdirSync(outDir, { recursive: true });

// --- tiny synthesized music loop (chord pad + pluck arpeggio) ---
function writeMusicWav(file) {
  const sr = 44100, secs = 16, n = sr * secs;
  const data = new Float32Array(n);
  const chords = [[261.63, 329.63, 392.0], [220.0, 261.63, 329.63],
                  [174.61, 220.0, 261.63], [196.0, 246.94, 293.66]];
  for (let i = 0; i < n; i++) {
    const t = i / sr;
    const chord = chords[Math.floor(t / 4) % 4];
    let v = 0;
    for (const f of chord) v += 0.05 * Math.sin(2 * Math.PI * f * t);
    const step = Math.floor(t * 2) % 6;
    const note = chord[step % 3] * (step >= 3 ? 2 : 1);
    const lt = t * 2 - Math.floor(t * 2);
    v += 0.09 * Math.sin(2 * Math.PI * note * t) * Math.exp(-lt * 6);
    data[i] = Math.max(-0.9, Math.min(0.9, v));
  }
  const buf = Buffer.alloc(44 + n * 2);
  buf.write('RIFF', 0); buf.writeUInt32LE(36 + n * 2, 4); buf.write('WAVE', 8);
  buf.write('fmt ', 12); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(1, 22); buf.writeUInt32LE(sr, 24);
  buf.writeUInt32LE(sr * 2, 28); buf.writeUInt16LE(2, 32); buf.writeUInt16LE(16, 34);
  buf.write('data', 36); buf.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) buf.writeInt16LE(Math.round(data[i] * 32767), 44 + i * 2);
  fs.writeFileSync(file, buf);
}
const music = path.join(outDir, 'music.wav');
if (!fs.existsSync(music)) writeMusicWav(music);

const browser = await puppeteer.launch({
  headless: true,
  args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader',
         '--allow-file-access-from-files'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
page.on('pageerror', (e) => { console.error('PAGE ERROR', e.message); process.exit(1); });
await page.goto('file://' + path.join(dir, 'scene.html') + '?res=540&shadow=1024',
                { waitUntil: 'load' });
await page.waitForFunction('window.__ready === true');

if (process.argv.includes('--preview')) {
  for (const t of [0.4, 3.0, 6.0, 9.4]) {
    await page.evaluate((tt) => window.renderFrame(tt), t);
    await page.screenshot({ path: path.join(outDir, `preview_${t}.png`) });
  }
  await browser.close();
  console.log('PREVIEW done');
  process.exit(0);
}

const out = path.join(outDir, 'threejs_voxel_house.mp4');
const ff = spawn('ffmpeg', ['-y',
  '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
  '-stream_loop', '-1', '-i', music,
  '-filter_complex', `[1:a]atrim=0:${DUR},volume=0.30,loudnorm=I=-16:TP=-1.5:LRA=11[a]`,
  '-map', '0:v', '-map', '[a]', '-t', String(DUR),
  '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19',
  '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
  '-movflags', '+faststart', out,
], { stdio: ['pipe', 'ignore', 'pipe'] });
let ffErr = '';
ff.stderr.on('data', (d) => { ffErr += d; });

const t0 = Date.now();
for (let i = 0; i < TOTAL; i++) {
  await page.evaluate((tt) => window.renderFrame(tt), i / FPS);
  const shot = await page.screenshot({ type: 'jpeg', quality: 88 });
  if (!ff.stdin.write(shot)) await new Promise((r) => ff.stdin.once('drain', r));
  if (i % 60 === 0) console.log(`frame ${i}/${TOTAL}`);
}
ff.stdin.end();
await browser.close();
await new Promise((resolve, reject) => ff.on('close', (code) =>
  code === 0 ? resolve() : reject(new Error('ffmpeg failed: ' + ffErr.slice(-1500)))));
console.log(`DONE ${out} (${fs.statSync(out).size.toLocaleString()} bytes, ` +
            `${((Date.now() - t0) / 1000).toFixed(1)}s render)`);
