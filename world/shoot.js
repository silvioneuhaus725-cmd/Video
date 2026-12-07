// Rendert eine 3D-Welt Bild für Bild (headless Chromium + three.js, Software-WebGL).
// node world/shoot.js <welt.html> <timeline.json> <fps> <sekunden> <ausgabe-ordner>
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = __dirname;
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
(async () => {
  const [page, tlPath, fps, secs, out] = [process.argv[2], process.argv[3], +process.argv[4], +process.argv[5], process.argv[6]];
  const srv = http.createServer((q, s) => {
    const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
    fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); } else { s.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); s.end(d); } });
  }).listen(0);
  const port = srv.address().port;
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.error('PAGEERROR', e.message));
  await p.goto(`http://localhost:${port}/${page}`);
  await p.waitForFunction('window.ready === true', null, { timeout: 60000 });
  await p.evaluate(tl => window.setTimeline(tl), JSON.parse(fs.readFileSync(tlPath, 'utf8')));
  fs.mkdirSync(out, { recursive: true });
  const n = Math.round(fps * secs), t0 = Date.now();
  for (let i = 0; i < n; i++) {
    await p.evaluate(t => window.renderFrame(t), i / fps);
    await p.screenshot({ path: `${out}/${String(i).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 90 });
    if (i % 300 === 0) console.error(`3D ${i}/${n} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  await b.close(); srv.close();
})();
