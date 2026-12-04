// Prueba de la pantalla en un Chromium real, con three.js servido desde copias locales y una base de datos simulada. Ver LEEME.md.
const { chromium } = require('playwright'); const fs = require('fs');
const T = process.env.THREE_DIR, S = process.argv[2], URL = process.env.PAGE_URL || 'http://localhost:8765/test.html';
const CDN = { 'build/three.min.js': 'build/three.min.js', 'examples/js/controls/OrbitControls.js': 'examples/js/controls/OrbitControls.js', 'examples/js/loaders/STLLoader.js': 'examples/js/loaders/STLLoader.js' };
const fakeDb = `(() => { const docs = {}, subs = []; let n = 0;
  const snap = () => ({ docs: Object.entries(docs).map(([id, d]) => ({ id, data: () => d, exists: true })).sort((a,b)=>a.data().creada-b.data().creada), size: Object.keys(docs).length });
  const emit = () => subs.forEach(f => f(snap()));
  window.__db = docs;
  const coll = { orderBy: () => coll, onSnapshot: (f) => { subs.push(f); setTimeout(() => f(snap()), 0); return () => {}; },
    add: async d => { const id = 'o' + (++n); docs[id] = d; emit(); return { id }; },
    doc: id => ({ update: async p => { Object.assign(docs[id], p); emit(); }, delete: async () => { delete docs[id]; emit(); } }) };
  window.claude = { use: async name => name === 'db' ? { collection: () => coll } : null }; })();`;
(async () => {
  const b = await chromium.launch(); const errores = [];
  async function pagina(ancho, alto, conDb = true) {
    const ctx = await b.newContext({ viewport: { width: ancho, height: alto }, deviceScaleFactor: 1 }); const p = await ctx.newPage();
    p.on('pageerror', e => errores.push('pageerror: ' + e.message)); p.on('console', m => { if (m.type() === 'error') errores.push('console: ' + m.text()); });
    await p.route(/cdn\.jsdelivr\.net\/npm\/three@0\.128\.0\/(.*)/, r => r.fulfill({ path: T + r.request().url().split('0.128.0/')[1], contentType: 'application/javascript' }));
    await p.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
    if (conDb) await p.addInitScript(fakeDb);
    await p.goto(URL); await p.waitForFunction(() => document.querySelectorAll('.zona').length > 0, null, { timeout: 15000 });
    return p;
  }
  const r = {};
  let p = await pagina(1440, 900);
  r.zonas = await p.locator('.zona').count(); r.resumen = await p.locator('#resumen .ch').allTextContents(); r.sub = await p.locator('#sub').textContent();
  // Z02 (visera) debe tener celdas caducadas
  await p.locator('.zona[data-z="Z02"]').click(); await p.waitForTimeout(500);
  r.z02_fotos = await p.locator('.foto').count(); r.z02_det = (await p.locator('#det').innerText()).slice(0, 300);
  await p.locator('.foto[data-ev="F01"]').first().click(); await p.waitForTimeout(800);
  r.imgCargada = await p.evaluate(() => document.getElementById('img').naturalWidth);
  // modelo cargado
  await p.waitForFunction(() => window.T3 === undefined ? true : true); await p.waitForTimeout(1500);
  r.canvasPx = await p.evaluate(() => { const c = document.getElementById('cv'); return [c.width, c.height]; });
  r.bVistaHabilitado = await p.evaluate(() => !document.getElementById('bVista').disabled); r.msg3 = await p.locator('#msg3').innerText();
  await p.screenshot({ path: S + '/pant_libre.png' });
  await p.locator('#bVista').click(); await p.waitForTimeout(800); r.vista = await p.evaluate(() => S.vista3); r.supVisible = await p.evaluate(() => !document.getElementById('sup').hidden);
  r.aspect = await p.evaluate(() => document.getElementById('vista').style.aspectRatio);
  await p.screenshot({ path: S + '/pant_foto.png' });
  // marcar una zona
  await p.locator('#herr [data-h="rect"]').click(); const box = await p.locator('#sv').boundingBox();
  await p.mouse.move(box.x + box.width * .3, box.y + box.height * .2); await p.mouse.down(); await p.mouse.move(box.x + box.width * .6, box.y + box.height * .5, { steps: 5 }); await p.mouse.up();
  r.formVisible = await p.evaluate(() => !document.getElementById('form').hidden);
  await p.locator('#texto').fill('La visera se ve más corta que en la foto'); await p.locator('#guardar').click(); await p.waitForTimeout(300);
  r.obsGuardadas = await p.evaluate(() => Object.values(window.__db)); r.obsLista = await p.locator('#obs li').count();
  // escala + medida
  await p.locator('#herr [data-h="escala"]').click();
  const opt = await p.evaluate(() => [...document.querySelectorAll('#refcota option')].find(o => o.text.startsWith('Altura de planta')).value); await p.selectOption('#refcota', opt);
  const b1 = await p.locator('#sv').boundingBox(); await p.mouse.click(b1.x + b1.width * .5, b1.y + b1.height * .2); await p.mouse.click(b1.x + b1.width * .5, b1.y + b1.height * .4);
  r.escala = await p.evaluate(() => S.escala.F01 && Math.round(S.escala.F01.pxPorM * 10) / 10);
  await p.locator('#herr [data-h="medir"]').click(); const b2 = await p.locator('#sv').boundingBox(); await p.mouse.click(b2.x + b2.width * .3, b2.y + b2.height * .6); await p.mouse.click(b2.x + b2.width * .7, b2.y + b2.height * .6);
  r.medidaMsg = await p.locator('#msg').innerText(); r.formMedida = await p.locator('#texto').inputValue();
  await p.screenshot({ path: S + '/pant_marcas.png' });
  // medir en el modelo
  await p.locator('#bVista').click(); await p.locator('#bMed3').click(); await p.locator('#cv').scrollIntoViewIfNeeded(); const cv = await p.locator('#cv').boundingBox();
  await p.mouse.click(cv.x + cv.width * .5, cv.y + cv.height * .5); await p.mouse.click(cv.x + cv.width * .5, cv.y + cv.height * .4);
  r.lectura3 = await p.locator('#lect').innerText().catch(() => '(sin lectura)');
  // una zona sin foto en el paquete y una sin vínculos
  await p.locator('.zona[data-z="Z32"]').click(); await p.waitForTimeout(300); r.z32 = await p.locator('#zcab').innerText(); r.z32_fotos = await p.locator('.foto').count();
  await p.close();
  // móvil
  p = await pagina(390, 844); await p.screenshot({ path: S + '/pant_movil_zonas.png' });
  await p.locator('.zona[data-z="Z02"]').click(); await p.waitForTimeout(600); await p.screenshot({ path: S + '/pant_movil_foto.png' });
  r.movilDesbordaX = await p.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
  await p.locator('.tabs [data-v="modelo"]').click(); await p.waitForTimeout(800); await p.screenshot({ path: S + '/pant_movil_modelo.png' });
  await p.close();
  // sin base de datos
  p = await pagina(1200, 800, false); await p.locator('.zona[data-z="Z02"]').click(); await p.waitForTimeout(400); r.sinDb = await p.locator('#obs').innerText(); await p.close();
  r.errores = errores; console.log(JSON.stringify(r, null, 1)); await b.close();
})().catch(e => { console.error('FALLO', e); process.exit(1); });
