// Prueba de «Faltan fotos», subida de fotos y escala con objetos, en un Chromium real con base de datos y almacén de archivos simulados.
// Uso: THREE_DIR=.../package/ PAGE_URL=http://localhost:8766/test.html node pantalla/prueba_subida.js DIR_CAPTURAS
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const T = process.env.THREE_DIR, OUT = process.argv[2], URL = process.env.PAGE_URL;
const fake = `(() => { const cols = {}; let n = 0;
  const C = name => { const docs = cols[name] ||= {}, subs = [];
    const snap = () => ({ docs: Object.entries(docs).map(([id, d]) => ({ id, data: () => d })).sort((a, b) => a.data().creada - b.data().creada) });
    const emit = () => subs.forEach(f => f(snap()));
    const c = { orderBy: () => c, onSnapshot: f => { subs.push(f); setTimeout(() => f(snap()), 0); return () => {}; },
      add: async d => { const id = name[0] + (++n); docs[id] = d; emit(); return { id }; },
      doc: id => ({ update: async p => { Object.assign(docs[id], p); emit(); }, delete: async () => { delete docs[id]; emit(); } }) };
    return c; };
  const colls = {}; window.__cols = cols;
  const db = { collection: name => (colls[name] ||= C(name)) };
  const assets = { upload: async blob => { const url = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(fr.result); fr.readAsDataURL(blob); }); return { id: 'a' + (++n), url, sizeBytes: blob.size, contentType: blob.type }; } };
  window.claude = { use: async name => name === 'db' ? db : name === 'assets' ? assets : null }; })();`;
(async () => {
  const b = await chromium.launch(); const errores = []; const r = {};
  const ctx = await b.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 }); const p = await ctx.newPage();
  p.on('pageerror', e => errores.push('pageerror: ' + e.message)); p.on('console', m => { if (m.type() === 'error') errores.push('console: ' + m.text()); });
  await p.route(/cdn\.jsdelivr\.net\/npm\/three@0\.128\.0\/(.*)/, rt => rt.fulfill({ path: T + rt.request().url().split('0.128.0/')[1], contentType: 'application/javascript' }));
  await p.route(/fonts\.(googleapis|gstatic)\.com/, rt => rt.abort());
  await p.addInitScript(fake); await p.goto(URL);
  await p.waitForFunction(() => document.querySelectorAll('#falta li').length > 0, null, { timeout: 15000 }); await p.waitForTimeout(1500);
  r.faltan = await p.locator('#falta li').count(); r.primera = (await p.locator('#falta li').first().innerText()).replace(/\n/g, ' | ');
  r.sub = await p.locator('#sub').textContent();
  await p.screenshot({ path: path.join(OUT, 'subida_1_faltan.png') });
  // subir una foto para la primera parte que falta
  const foto = path.join(OUT, '_prueba.png'); fs.writeFileSync(foto, Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64'));
  const [fc] = await Promise.all([p.waitForEvent('filechooser'), p.locator('#falta li button').first().click()]); await fc.setFiles(foto);
  await p.waitForFunction(() => document.querySelectorAll('#subidas figure').length > 0, null, { timeout: 5000 });
  r.subidas = await p.locator('#subidas figure').count(); r.msg = await p.locator('#msubir').textContent();
  r.fila = await p.evaluate(() => Object.values(window.__cols.fotos_subidas || {}).map(d => ({ para: d.para, zona: d.zona, asset: d.asset_id }))[0]);
  r.marca_ya = await p.locator('#falta li .ya').first().textContent().catch(() => null);
  // escala con objetos
  await p.locator('#herr button[data-h="escala"]').click();
  r.opciones_obj = await p.locator('#refcota optgroup[label="Objetos de tamaño conocido"] option').count();
  await p.selectOption('#refcota', 'obj:persona_adulta');
  const box = await p.locator('#sv').boundingBox();
  await p.mouse.click(box.x + box.width * 0.5, box.y + box.height * 0.60); await p.mouse.click(box.x + box.width * 0.5, box.y + box.height * 0.64);
  r.escala = await p.locator('#msg').textContent();
  await p.locator('#herr button[data-h="medir"]').click();
  await p.mouse.click(box.x + box.width * 0.5, box.y + box.height * 0.20); await p.mouse.click(box.x + box.width * 0.5, box.y + box.height * 0.60);
  r.medida = await p.locator('#msg').textContent();
  await p.screenshot({ path: path.join(OUT, 'subida_2_medida.png') });
  // móvil
  const m = await (await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 })).newPage();
  await m.route(/cdn\.jsdelivr\.net\/npm\/three@0\.128\.0\/(.*)/, rt => rt.fulfill({ path: T + rt.request().url().split('0.128.0/')[1], contentType: 'application/javascript' }));
  await m.route(/fonts\.(googleapis|gstatic)\.com/, rt => rt.abort()); await m.addInitScript(fake); await m.goto(URL);
  await m.waitForFunction(() => document.querySelectorAll('#falta li').length > 0, null, { timeout: 15000 });
  r.movil_desborde = await m.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  await m.screenshot({ path: path.join(OUT, 'subida_3_movil.png') });
  r.errores = errores; console.log(JSON.stringify(r, null, 1)); await b.close();
})();
