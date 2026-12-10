// Comprobación del visor STL del producto en el navegador: lista de modelos, datos en su unidad, corte, medir y separar.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const [SALIDA, CAPTURAS, PUERTO] = [process.argv[2], process.argv[3], process.argv[4] || '8767'];
const T160 = process.env.THREE160;
(async () => {
  const pagina = fs.readFileSync(path.join(SALIDA, 'visor_stl.html'), 'utf8');
  fs.writeFileSync(path.join(SALIDA, 'test.html'), '<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1"><style>body{margin:0;font:14px sans-serif}[hidden]{display:none!important}</style></head><body>' + pagina + '</body></html>');
  const b = await chromium.launch(); const res = { errores: [], fallos: [] }; const ok = (c, t) => { if (!c) res.fallos.push(t); };
  for (const [nombre, vp] of [['escritorio', { width: 1280, height: 800 }], ['movil', { width: 390, height: 844 }]]) {
    const p = await (await b.newContext({ viewport: vp, deviceScaleFactor: 1 })).newPage();
    p.on('console', m => { if (m.type() === 'error') res.errores.push(m.text()); }); p.on('pageerror', e => res.errores.push(String(e)));
    await p.route(/cdn\.jsdelivr\.net\/npm\/three@0\.160\.0\/(.*)/, r => { const f = path.join(T160, r.request().url().split('three@0.160.0/')[1]); r.fulfill({ body: fs.readFileSync(f), contentType: 'text/javascript' }); });
    await p.route(/fonts\.(googleapis|gstatic)\.com/, r => r.fulfill({ body: '', contentType: 'text/css' }));
    await p.goto(`http://localhost:${PUERTO}/test.html`);
    await p.waitForFunction(() => document.getElementById('dims').textContent.includes('×'), null, { timeout: 30000 });
    const opciones = await p.locator('#modelo option').allTextContents(); res[nombre] = { opciones, modelos: [] };
    ok(opciones.length >= 2, 'hay lista de modelos');
    for (let i = 0; i < opciones.length; i++) {
      await p.selectOption('#modelo', { index: i });
      await p.waitForFunction(n => document.getElementById('name').textContent.length > 0 && document.getElementById('hint').hidden, null, { timeout: 30000 });
      await p.waitForTimeout(400);
      const d = await p.evaluate(() => ({ dims: document.getElementById('dims').textContent, vol: document.getElementById('vol').textContent, cerrada: document.getElementById('closed').textContent,
        unidad: document.getElementById('unidad').value, sep: !document.getElementById('gsep').hidden, nombre: document.getElementById('name').textContent, nota: document.getElementById('nota').textContent }));
      res[nombre].modelos.push(d); ok(d.dims.endsWith(d.unidad), 'las medidas llevan su unidad: ' + opciones[i]); ok(d.cerrada.startsWith('sí'), 'malla cerrada: ' + opciones[i]);
      if (nombre === 'escritorio') await p.screenshot({ path: path.join(CAPTURAS, `stl_${i}.png`) });
    }
    // corte y medida en el último modelo
    await p.evaluate(() => { const c = document.getElementById('cut'); c.value = (Number(c.min) + Number(c.max)) / 2; c.dispatchEvent(new Event('input')); });
    ok((await p.locator('#cutval').textContent()).includes('Se ve hasta'), 'el corte dice hasta dónde se ve');
    const caja = await p.locator('#stage canvas').boundingBox();
    for (const [fx, fy] of [[0.45, 0.6], [0.55, 0.6]]) { await p.mouse.click(caja.x + caja.width * fx, caja.y + caja.height * fy); await p.waitForTimeout(150); }
    res[nombre].medidas = await p.locator('#meas li').allTextContents();
    res[nombre].desborda = await p.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
    ok(!res[nombre].desborda, 'no desborda a lo ancho en ' + nombre);
    await p.screenshot({ path: path.join(CAPTURAS, `stl_${nombre}_corte.png`) });
    await p.close();
  }
  fs.unlinkSync(path.join(SALIDA, 'test.html')); await b.close();
  console.log(JSON.stringify(res, null, 1)); process.exit(res.fallos.length || res.errores.length ? 1 : 0);
})();
