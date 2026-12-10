// node shot.js vistas.json  → PNG por vista. Sirve esta carpeta por http y renderiza con three.js en Chromium.
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const DIR = __dirname;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.stl': 'application/octet-stream' };
const srv = http.createServer((q, r) => {
  const f = path.join(DIR, decodeURIComponent(q.url.split('?')[0].split('#')[0]));
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); });
}).listen(0, async () => {
  const port = srv.address().port;
  const vistas = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1200, height: 800 }, deviceScaleFactor: 1 });
  for (const v of vistas) {
    const P = Object.assign({ K: vistas.K || 2.9522, w: 1200, h: 800 }, v);
    await page.setViewportSize({ width: P.w, height: P.h });
    await page.goto(`http://127.0.0.1:${port}/index.html?n=${Math.random()}#` + encodeURIComponent(JSON.stringify(P)));
    await page.waitForFunction('window.__done === true', null, { timeout: 120000 });
    await page.screenshot({ path: path.join(DIR, v.out) });
    console.log('ok', v.out);
  }
  await browser.close(); srv.close();
});
